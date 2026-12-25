#!/usr/bin/env python3
"""
chroma.py - #FF00FF and warm-paper keying for 2D sprites.

  magenta_score = min(R, B) - G          (255 on pure magenta, ~0 on ink, cream, white)
  key_magenta   = smoothstep alpha + soft pink/smoke despill + speck cleanup
  key_paper     = border-connected flood-fill against sampled corner paper RGB
                  (preserves interior white eyes/teeth inside closed ink outlines)
  slice         = horizontal sheet -> N tight RGBA frames on a shared baseline

CLI:
  python chroma.py key       in.png out.png
  python chroma.py key-paper in.png out.png
  python chroma.py slice     in.png outdir --frames 4
  python chroma.py check     in.png            # leak report before batch rendering
"""
import argparse, json, os, sys
import cv2
import numpy as np

MAGENTA = np.array([255, 0, 255], dtype=np.float32)


def magenta_score(rgb):
    r, g, b = (rgb[..., i].astype(np.int16) for i in range(3))
    return np.minimum(r, b) - g


def _strip_specks(alpha, h, w, min_area=None):
    if min_area is None:
        min_area = max(24, int(0.00002 * h * w))
    solid = (alpha > 0.5).astype(np.uint8)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(solid, connectivity=8)
    drop = np.zeros_like(solid)
    for i in range(1, n):
        if stats[i, cv2.CC_STAT_AREA] < min_area:
            drop[lab == i] = 1
    if drop.any():
        drop = cv2.dilate(drop, np.ones((3, 3), np.uint8))
        alpha[drop > 0] = 0
    return alpha


def _crop_rgba(rgba, alpha, h, w, pad=1):
    ys, xs = np.where(alpha > 0.02)
    if len(ys) == 0:
        raise ValueError("nothing left after keying (blank background?)")
    y0, y1 = max(ys.min() - pad, 0), min(ys.max() + 1 + pad, h)
    x0, x1 = max(xs.min() - pad, 0), min(xs.max() + 1 + pad, w)
    return rgba[y0:y1, x0:x1]


def key_magenta(rgb, lo=32, hi=185, min_area=None, crop=True, pad=1):
    """rgb uint8 HxWx3 -> RGBA uint8 (straight alpha), tight-cropped if crop."""
    h, w = rgb.shape[:2]
    s = magenta_score(rgb).astype(np.float32)

    # Border-connected flood-fill from image edges so interior pink/purple accents are never punched
    bg_cand = (s >= lo).astype(np.uint8)
    _, labels = cv2.connectedComponents(bg_cand, connectivity=4)
    edge_labels = np.unique(np.concatenate([
        labels[0, :], labels[-1, :], labels[:, 0], labels[:, -1]
    ]))
    edge_labels = edge_labels[edge_labels > 0]
    bg_connected = np.isin(labels, edge_labels)

    t = np.clip((s - lo) / float(hi - lo), 0, 1)
    alpha_raw = 1.0 - t * t * (3 - 2 * t)  # smoothstep, 1 = subject
    alpha = np.where(bg_connected, alpha_raw, 1.0).astype(np.float32)

    # Suppress soft pink/magenta tinted smoke/exhaust fringes adjacent to keyed background
    bg_zero = (alpha <= 0.15).astype(np.uint8)
    near_bg = cv2.dilate(bg_zero, np.ones((7, 7), np.uint8)) > 0
    soft_pink = near_bg & (s > 18.0) & (alpha < 0.96)
    if soft_pink.any():
        t_soft = np.clip((s[soft_pink] - 18.0) / float(max(lo - 18.0, 1.0)), 0.0, 1.0)
        alpha[soft_pink] = np.minimum(alpha[soft_pink], 1.0 - t_soft)

    alpha = _strip_specks(alpha, h, w, min_area=min_area)

    # despill: un-mix the magenta from partially transparent pixels & soft rim spillover
    c = rgb.astype(np.float32)
    edge = (alpha > 0.0) & (alpha < 0.98)
    a3 = np.maximum(alpha, 0.1)[..., None]
    unmixed = (c - (1 - a3) * MAGENTA) / a3
    out = c.copy()
    out[edge] = np.clip(unmixed[edge], 0, 255)
    # safety clamp inside edge + soft near-bg pink spill (protects warm rust/skin where R >> B)
    g = out[..., 1]
    cap = g + 10
    spill_zone = edge | (near_bg & (s > 18.0) & (out[..., 2] >= out[..., 0] - 25.0))
    for ch in (0, 2):
        band = spill_zone & (out[..., ch] > cap)
        out[..., ch][band] = cap[band]
    # Translucent-edge despill (wings, hair, foliage) using post-despill magenta score
    s_out = np.minimum(out[..., 0], out[..., 2]) - out[..., 1]
    translucent_pink = (alpha > 0.0) & (alpha < 0.85) & (s_out > 12.0) & (out[..., 2] >= out[..., 0] - 30.0)
    if translucent_pink.any():
        cap_tight = g + 6
        for ch in (0, 2):
            band = translucent_pink & (out[..., ch] > cap_tight)
            out[..., ch][band] = cap_tight[band]
        faint_halo = translucent_pink & (alpha < 0.55) & (s_out > 16.0)
        alpha[faint_halo] *= 0.45
    rgba = np.dstack([np.clip(out, 0, 255), alpha * 255.0]).astype(np.uint8)
    rgba[alpha <= 0.0, :3] = 0

    if crop:
        rgba = _crop_rgba(rgba, alpha, h, w, pad=pad)
    return rgba


def sample_paper_rgb(rgb):
    """Sample 4 outer corners + border pixels to measure exact background paper RGB."""
    h, w = rgb.shape[:2]
    c16 = max(2, min(16, h // 8, w // 8))
    corners = np.vstack([
        rgb[:c16, :c16].reshape(-1, 3),
        rgb[:c16, -c16:].reshape(-1, 3),
        rgb[-c16:, :c16].reshape(-1, 3),
        rgb[-c16:, -c16:].reshape(-1, 3),
    ])
    border = np.vstack([rgb[0, :], rgb[-1, :], rgb[:, 0], rgb[:, -1]])
    samples = np.vstack([corners, border]).astype(np.float32)
    lum = samples.mean(axis=1)
    bright = samples[lum >= np.percentile(lum, 25)]
    return np.median(bright, axis=0).astype(np.float32)


def key_paper(rgb, lo=30.0, hi=72.0, min_area=None, crop=True, pad=1, clean_floor_shadow=True):
    """Key warm-cream / off-white paper via border-connected flood-fill so interior white eyes/teeth stay opaque."""
    h, w = rgb.shape[:2]
    paper_rgb = sample_paper_rgb(rgb)
    c = rgb.astype(np.float32)
    dist = np.linalg.norm(c - paper_rgb, axis=-1)

    bg_cand = (dist <= lo).astype(np.uint8)
    _, labels = cv2.connectedComponents(bg_cand, connectivity=4)
    edge_labels = np.unique(np.concatenate([
        labels[0, :], labels[-1, :], labels[:, 0], labels[:, -1]
    ]))
    edge_labels = edge_labels[edge_labels > 0]
    bg_mask = np.isin(labels, edge_labels)

    if clean_floor_shadow and (~bg_mask).any():
        fg_ys = np.where(~bg_mask)[0]
        y_bot = fg_ys.min() + int(0.88 * max(1, fg_ys.max() - fg_ys.min()))
        chroma_span = c.max(axis=-1) - c.min(axis=-1)
        bright = c.max(axis=-1)
        grey_shadow = (chroma_span <= 28.0) & (bright >= 115.0) & (dist <= 135.0)
        grey_shadow[:y_bot, :] = False
        sh_cand = (bg_mask | grey_shadow).astype(np.uint8)
        _, sh_labels = cv2.connectedComponents(sh_cand, connectivity=4)
        sh_edge = np.unique(np.concatenate([
            sh_labels[0, :], sh_labels[-1, :], sh_labels[:, 0], sh_labels[:, -1]
        ]))
        sh_edge = sh_edge[sh_edge > 0]
        bg_mask = np.isin(sh_labels, sh_edge)

    alpha = np.ones((h, w), dtype=np.float32)
    alpha[bg_mask] = 0.0
    near_bg = cv2.dilate(bg_mask.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    edge_band = near_bg & (~bg_mask) & (dist < hi)
    if edge_band.any():
        t = np.clip((dist[edge_band] - lo) / float(max(hi - lo, 1e-3)), 0.0, 1.0)
        alpha[edge_band] = t * t * (3.0 - 2.0 * t)

    alpha = _strip_specks(alpha, h, w, min_area=min_area)
    solid = (alpha > 0.5).astype(np.uint8)
    near_solid = cv2.dilate(solid, np.ones((5, 5), np.uint8)) > 0
    alpha[~near_solid] = 0.0

    edge = (alpha > 0.0) & (alpha < 0.98)
    a3 = np.maximum(alpha, 0.1)[..., None]
    unmixed = (c - (1.0 - a3) * paper_rgb) / a3
    out = c.copy()
    out[edge] = np.clip(unmixed[edge], 0, 255)

    rgba = np.dstack([np.clip(out, 0, 255), alpha * 255.0]).astype(np.uint8)
    rgba[alpha <= 0.0, :3] = 0

    if crop:
        rgba = _crop_rgba(rgba, alpha, h, w, pad=pad)
    return rgba


def slice_sheet(rgb, frames=4, **kw):
    """Slice a horizontal strip into `frames` equal-size RGBA cutouts (shared baseline, centered)."""
    full = key_magenta(rgb, crop=False, **kw)
    a = full[..., 3] > 127
    cols = a.any(axis=0)
    runs, start = [], None
    for x, v in enumerate(cols):
        if v and start is None:
            start = x
        elif not v and start is not None:
            runs.append([start, x]); start = None
    if start is not None:
        runs.append([start, len(cols)])
    while len(runs) > frames:
        gaps = [runs[i + 1][0] - runs[i][1] for i in range(len(runs) - 1)]
        i = int(np.argmin(gaps))
        runs[i] = [runs[i][0], runs[i + 1][1]]
        del runs[i + 1]
    if len(runs) != frames:
        raise ValueError(f"found {len(runs)} sprite groups, expected {frames}: widen the #FF00FF gaps")
    rows = np.where(a.any(axis=1))[0]
    y0, y1 = rows.min(), rows.max() + 1
    cw = max(r[1] - r[0] for r in runs) + 2
    out = []
    for x0, x1 in runs:
        cell = np.zeros((y1 - y0, cw, 4), np.uint8)
        piece = full[y0:y1, x0:x1]
        ox = (cw - (x1 - x0)) // 2
        cell[:, ox:ox + (x1 - x0)] = piece
        out.append(cell)
    return out


def leak_report(rgb, **kw):
    """Check how much magenta survives in the keyed result before batch rendering."""
    rgba = key_magenta(rgb, crop=False, **kw)
    a = rgba[..., 3].astype(np.float32) / 255
    sc = magenta_score(rgba[..., :3]).astype(np.float32)
    solid = a > 0.9
    edge = (a > 0.05) & (a <= 0.9)
    leak_solid = float(((sc > 25) & solid).sum() / max(solid.sum(), 1))
    leak_edge = float(((sc > 25) & edge).sum() / max(edge.sum(), 1))
    return {"solid_leak_pct": round(100 * leak_solid, 3), "edge_leak_pct": round(100 * leak_edge, 3),
            "pass": leak_solid < 0.002 and leak_edge < 0.05}


def fringe_report(rgba):
    """Measure surviving magenta/pink rim fringe on an already-keyed RGBA cutout."""
    alpha = rgba[..., 3].astype(np.float32) / 255.0
    sc = magenta_score(rgba[..., :3])
    solid = alpha > 0.85
    edge = (alpha > 0.08) & (alpha <= 0.85)
    leak_solid = float(((sc > 45) & solid).sum() / max(solid.sum(), 1))
    leak_edge = float(((sc > 20) & edge).sum() / max(edge.sum(), 1))
    return {"solid_leak_pct": round(100 * leak_solid, 3), "edge_fringe_pct": round(100 * leak_edge, 3),
            "pass": leak_solid < 0.002 and leak_edge < 0.05}


def is_paper_border(rgb):
    """Detect whether an opaque sprite border is warm paper (True) vs magenta chroma (False)."""
    border = np.vstack([rgb[0, :], rgb[-1, :], rgb[:, 0], rgb[:, -1]])
    if float(np.median(magenta_score(border))) > 60.0:
        return False
    return float(np.median(border.mean(axis=1))) >= 180.0


def read_unchanged(path):
    if not os.path.exists(path):
        raise FileNotFoundError(path)
    buf = np.fromfile(path, dtype=np.uint8)
    im = cv2.imdecode(buf, cv2.IMREAD_UNCHANGED)
    if im is None:
        raise FileNotFoundError(path)
    return im


def read_rgb(path):
    im = read_unchanged(path)
    if im.ndim == 2:
        return cv2.cvtColor(im, cv2.COLOR_GRAY2RGB)
    return cv2.cvtColor(im[..., :3], cv2.COLOR_BGR2RGB)


def write_rgba(path, rgba):
    parent = os.path.dirname(os.path.abspath(path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    ok, buf = cv2.imencode(".png", cv2.cvtColor(rgba, cv2.COLOR_RGBA2BGRA))
    if not ok:
        raise RuntimeError(f"Failed to encode PNG: {path}")
    buf.tofile(path)


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    k = sp.add_parser("key"); k.add_argument("src"); k.add_argument("dst")
    kp = sp.add_parser("key-paper"); kp.add_argument("src"); kp.add_argument("dst")
    s = sp.add_parser("slice"); s.add_argument("src"); s.add_argument("outdir"); s.add_argument("--frames", type=int, default=4)
    c = sp.add_parser("check"); c.add_argument("src")
    a = ap.parse_args()
    if a.cmd == "key":
        write_rgba(a.dst, key_magenta(read_rgb(a.src)))
    elif a.cmd == "key-paper":
        write_rgba(a.dst, key_paper(read_rgb(a.src)))
    elif a.cmd == "slice":
        os.makedirs(a.outdir, exist_ok=True)
        for i, f in enumerate(slice_sheet(read_rgb(a.src), a.frames)):
            write_rgba(os.path.join(a.outdir, f"frame_{i}.png"), f)
    else:
        im_raw = read_unchanged(a.src)
        if im_raw.ndim == 3 and im_raw.shape[2] == 4:
            rgba = cv2.cvtColor(im_raw, cv2.COLOR_BGRA2RGBA)
            r = fringe_report(rgba)
        else:
            r = leak_report(read_rgb(a.src))
        print(json.dumps(r, indent=2))
        sys.exit(0 if r["pass"] else 1)


if __name__ == "__main__":
    main()
