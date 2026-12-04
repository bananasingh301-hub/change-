#!/usr/bin/env python3
"""
prepare_mouthless_narrator.py - Erase baked-in mouths from cartoon narrator poses
and measure exact head {x, y, w} anchors for Rhubarb Lip Sync (A-H, X).

Skips any pose where hands, props, or masks intrude into the lower face.

Usage:
  python tools/prepare_mouthless_narrator.py --src global_assets/narrator_poses/keyed --out global_assets/narrator
  python tools/prepare_mouthless_narrator.py --src global_assets/narrator_poses/keyed --out global_assets/narrator --lock-hoodie-rgb 55,62,72
"""
import argparse
import json
from pathlib import Path
import cv2
import numpy as np


def find_head_circle(rgba: np.ndarray):
    """Find the largest bright white circular region in the top 50% of the sprite."""
    h, w = rgba.shape[:2]
    top_h = int(h * 0.50)
    top = rgba[:top_h, :]
    a = top[..., 3] > 200
    rgb = top[..., :3].astype(np.int16)
    is_white = a & (rgb.min(axis=-1) >= 200) & ((rgb.max(axis=-1) - rgb.min(axis=-1)) <= 32)
    mask = cv2.morphologyEx(is_white.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))

    n_lbl, labels, stats, centroids = cv2.connectedComponentsWithStats(mask, connectivity=8)
    best = None
    for i in range(1, n_lbl):
        x, y, bw, bh, area = stats[i]
        if area < (h * w * 0.015):
            continue
        aspect = bw / max(bh, 1)
        # Reject masked/zipped-up upper eye slits (aspect > 1.05) and hand-merged tall shapes (aspect < 0.70 or bh > 0.20*h)
        if 0.70 <= aspect <= 1.05 and bh <= h * 0.20 and bw <= w * 0.48:
            if best is None or area > best[0]:
                comp_mask = np.zeros((top_h, w), dtype=np.uint8)
                comp_mask[labels == i] = 255
                best = (area, int(x), int(y), int(bw), int(bh), float(centroids[i][0]), float(centroids[i][1]), comp_mask)
    return best


def normalize_hoodie_color(rgba: np.ndarray, target_rgb: tuple[int, int, int]) -> np.ndarray:
    """Shift colored hoodie pixels (S >= 42, V >= 48) across hood + torso to one unified hoodie color."""
    out = rgba.copy()
    h, w = out.shape[:2]
    y0, y1 = 0, int(h * 0.85)
    body = out[y0:y1, :]
    opaque = body[..., 3] > 180
    hsv = cv2.cvtColor(body[..., :3], cv2.COLOR_RGB2HSV)
    colored = opaque & (hsv[..., 1] >= 42) & (hsv[..., 2] >= 48)
    if not colored.any():
        return out
    t_hsv = cv2.cvtColor(np.uint8([[list(target_rgb)]]), cv2.COLOR_RGB2HSV)[0, 0]
    hsv[..., 0][colored] = t_hsv[0]
    hsv[..., 1][colored] = np.clip(
        hsv[..., 1][colored].astype(np.float32) * (t_hsv[1] / max(float(np.median(hsv[..., 1][colored])), 1.0)),
        10,
        220,
    ).astype(np.uint8)
    hsv[..., 2][colored] = np.clip(
        hsv[..., 2][colored].astype(np.float32) * (t_hsv[2] / max(float(np.median(hsv[..., 2][colored])), 1.0)),
        35,
        220,
    ).astype(np.uint8)
    out[y0:y1, :, :3] = cv2.cvtColor(hsv, cv2.COLOR_HSV2RGB)
    return out


def remove_alpha_specks(rgba: np.ndarray) -> np.ndarray:
    """Remove disconnected opaque alpha islands smaller than max(36, 0.00015 * h * w)."""
    out = rgba.copy()
    h, w = out.shape[:2]
    min_area = max(36, int(0.00015 * h * w))
    alpha_mask = (out[..., 3] > 20).astype(np.uint8)
    n_lbl, labels, stats, _ = cv2.connectedComponentsWithStats(alpha_mask, connectivity=8)
    for i in range(1, n_lbl):
        if stats[i, cv2.CC_STAT_AREA] < min_area:
            out[labels == i] = 0
    return out


def erase_mouth(rgba: np.ndarray, head_info):
    """Erase lower-face mouth ink inside the detected white head interior. Returns (clean_rgba, head_dict) or (None, reason)."""
    _, x, y, bw, bh, cx, cy, comp_mask = head_info
    h, w = rgba.shape[:2]

    # Fill interior holes of the white head component, then erode away the outer cheek/chin outline
    cnts, _ = cv2.findContours(comp_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    face_fill = np.zeros_like(comp_mask)
    cv2.drawContours(face_fill, cnts, -1, 255, -1)
    erode_px = max(4, int(round(bw * 0.045)))
    safe_face = cv2.erode(face_fill, np.ones((erode_px * 2 + 1, erode_px * 2 + 1), np.uint8)) > 0

    # Lower-face search zone inside the eroded head interior (excludes forehead/eyes above 0.56*bh)
    mx0 = max(0, int(x + bw * 0.10))
    mx1 = min(w, int(x + bw * 0.90))
    my0 = int(y + bh * 0.56)
    my1 = min(comp_mask.shape[0], int(y + bh * 0.94))
    if mx1 <= mx0 + 4 or my1 <= my0 + 4:
        return None, "head box too small"

    zone_safe = safe_face[my0:my1, mx0:mx1]
    if not zone_safe.any():
        return None, "no safe face interior in lower head"

    zone = rgba[my0:my1, mx0:mx1]
    z_rgb = zone[..., :3].astype(np.int16)
    z_a = zone[..., 3] > 200

    # Reject if colored pixels (hands, props, face mask) intrude into the mouth zone (allow small dark-red tongue)
    chroma = z_rgb.max(axis=-1) - z_rgb.min(axis=-1)
    is_tongue = (z_rgb[..., 0] > z_rgb[..., 1] + 20) & (z_rgb[..., 0] > z_rgb[..., 2] + 20) & (z_rgb[..., 0] < 160)
    non_red_chroma = (chroma > 40) & (~is_tongue)
    colored_frac = float((non_red_chroma & z_a & zone_safe).sum()) / max(int(zone_safe.sum()), 1)
    if colored_frac > 0.08:
        return None, f"colored obstruction in mouth zone ({colored_frac:.1%})"

    # Dark ink OR dark/red mouth interior strictly inside eroded face interior
    mouth_cand = zone_safe & z_a & ((z_rgb.max(axis=-1) < 175) | (z_rgb.min(axis=-1) < 155))
    n_lbl, labels, stats, _ = cv2.connectedComponentsWithStats(mouth_cand.astype(np.uint8), connectivity=8)
    zw = mx1 - mx0
    zh = my1 - my0
    erase_mask = np.zeros((zh, zw), dtype=np.uint8)
    erased = 0
    for i in range(1, n_lbl):
        lx, ly, lbw, lbh, larea = stats[i]
        # Skip lower-eyelid fragments touching top of zone in the left/right eye halves
        if ly == 0 and (lx + lbw < zw * 0.45 or lx > zw * 0.55) and lbh < zh * 0.35:
            continue
        if larea >= 4:
            erase_mask[labels == i] = 255
            erased += 1

    if erased == 0:
        return None, "no mouth ink found in lower face"

    # Dilate slightly inside safe_face and Telea-inpaint so warm-cream shading blends seamlessly
    erase_mask = cv2.dilate(erase_mask, np.ones((3, 3), np.uint8))
    erase_mask[~zone_safe] = 0
    clean = rgba.copy()
    zone_rgb_u8 = clean[my0:my1, mx0:mx1, :3].copy()
    inpainted = cv2.inpaint(zone_rgb_u8, erase_mask, 3, cv2.INPAINT_TELEA)
    clean[my0:my1, mx0:mx1, :3] = inpainted
    clean[my0:my1, mx0:mx1, 3][erase_mask > 0] = 255

    # Anchor mouth center at the erased mouth position blended with head midline
    eys, exs = np.where(erase_mask > 0)
    mouth_cx = mx0 + float(np.median(exs)) if len(exs) else (x + bw * 0.5)
    mouth_cy = my0 + float(np.median(eys)) if len(eys) else (y + bh * 0.74)
    head_dict = {
        "x": round((0.5 * (x + bw * 0.5) + 0.5 * mouth_cx) / w, 3),
        "y": round((0.4 * (y + bh * 0.74) + 0.6 * mouth_cy) / h, 3),
        "w": round(float(bw * 0.48) / w, 3),
    }
    return clean, head_dict


def main():
    ap = argparse.ArgumentParser(description="Create mouthless narrator poses + calibrated Rhubarb head anchors.")
    ap.add_argument("--src", required=True, help="Directory of keyed narrator PNGs (e.g. global_assets/narrator_poses/keyed)")
    ap.add_argument("--out", default="global_assets/narrator", help="Output directory for mouthless poses & manifest.json")
    ap.add_argument("--lock-hoodie-rgb", default=None, help="Optional R,G,B to unify hoodie color (e.g. 58,68,78)")
    args = ap.parse_args()

    src_dir = Path(args.src)
    out_dir = Path(args.out)
    poses_out = out_dir / "poses"
    poses_out.mkdir(parents=True, exist_ok=True)

    lock_rgb = None
    if args.lock_hoodie_rgb:
        parts = [int(v.strip()) for v in args.lock_hoodie_rgb.split(",")]
        if len(parts) != 3 or any(not (0 <= v <= 255) for v in parts):
            raise ValueError(f"--lock-hoodie-rgb must be R,G,B in 0..255 (got {args.lock_hoodie_rgb!r})")
        lock_rgb = tuple(parts)

    entries, skipped = [], []
    for p in sorted(src_dir.glob("*.png")):
        buf = np.fromfile(str(p), dtype=np.uint8)
        im = cv2.imdecode(buf, cv2.IMREAD_UNCHANGED)
        if im is None or im.ndim != 3 or im.shape[2] != 4:
            skipped.append((p.name, "not RGBA"))
            continue
        rgba = cv2.cvtColor(im, cv2.COLOR_BGRA2RGBA)
        head_info = find_head_circle(rgba)
        if head_info is None:
            skipped.append((p.name, "white head circle not found"))
            continue
        clean, res = erase_mouth(rgba, head_info)
        if clean is None:
            skipped.append((p.name, res))
            continue
        if lock_rgb is not None:
            clean = normalize_hoodie_color(clean, lock_rgb)
        clean = remove_alpha_specks(clean)

        out_path = poses_out / p.name
        ok, enc = cv2.imencode(".png", cv2.cvtColor(clean, cv2.COLOR_RGBA2BGRA))
        if ok:
            enc.tofile(str(out_path))

        # Measure feet anchor
        h, w = clean.shape[:2]
        mask_bot = clean[int(h * 0.92):, :, 3] > 127
        ax = float(np.median(np.where(mask_bot)[1])) / max(w, 1) if mask_bot.any() else 0.5
        entries.append({
            "id": p.stem,
            "role": "narrator",
            "mouthless": True,
            "path": f"narrator/poses/{p.name}",
            "head": res,
            "anchor": [round(min(0.88, max(0.12, ax)), 3), 0.99],
            "world_h": 0.38,
            "size": [int(w), int(h)],
        })

    manifest = {"count": len(entries), "skipped": len(skipped), "poses": entries}
    with open(out_dir / "manifest.json", "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    print(f"Prepared {len(entries)} mouthless narrator poses -> {out_dir / 'manifest.json'} (skipped {len(skipped)})")


if __name__ == "__main__":
    main()
