#!/usr/bin/env python3
"""
prepare_mouthless_narrator.py - Erase baked-in mouths from cartoon narrator poses,
strip baked dark/faint horizontal floor scribbles beneath shoes, and measure exact
head {x, y, w} anchors for Rhubarb Lip Sync (A-H, X).

Skips any pose where hands, props, or masks intrude into the lower face.

Usage:
  python tools/prepare_mouthless_narrator.py --src global_assets/narrator_poses/keyed --out global_assets/narrator --lock-hoodie-rgb 55,62,72
  python tools/prepare_mouthless_narrator.py --clean-existing global_assets/narrator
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


def strip_floor_scribbles_and_crop(rgba: np.ndarray, head_dict: dict) -> tuple[np.ndarray, dict]:
    """Strip dark or faint grey horizontal floor scribbles in the bottom 8% strip, tight-crop, and recompute head anchor."""
    out = rgba.copy()
    orig_h, orig_w = out.shape[:2]
    opaque_ys, _ = np.where(out[..., 3] > 25)
    if len(opaque_ys) == 0:
        return out, head_dict

    y_top, y_bot = int(opaque_ys.min()), int(opaque_ys.max())
    bbox_h = max(1, y_bot - y_top + 1)
    strip_h = max(10, int(round(0.08 * bbox_h)))
    y_strip = max(0, y_bot - strip_h + 1)

    strip = out[y_strip:y_bot + 1, :]
    s_opaque = strip[..., 3] > 18
    s_rgb = strip[..., :3].astype(np.int16)
    s_gray = s_rgb.mean(axis=-1)
    s_chroma = s_rgb.max(axis=-1) - s_rgb.min(axis=-1)
    # Catch both dark ink and faint neutral-grey floor lines/shadows beneath shoes
    ink_or_shadow = (s_opaque & (s_gray < 215) & (s_chroma < 38)).astype(np.uint8)

    n_lbl, labels, stats, _ = cv2.connectedComponentsWithStats(ink_or_shadow, connectivity=8)
    max_stroke_h = max(8, int(round(0.022 * bbox_h)))
    for i in range(1, n_lbl):
        lx, ly, bw, bh, area = stats[i]
        # Skip tall components attached to shoe bodies touching the top of the strip
        if ly == 0 and bh > max_stroke_h:
            continue
        if bh <= max_stroke_h and bw >= 2.0 * bh:
            out[y_strip:y_bot + 1, :][labels == i] = 0
        elif ly > 0 and bh <= max_stroke_h + 4 and area < 0.004 * orig_h * orig_w:
            out[y_strip:y_bot + 1, :][labels == i] = 0

    # Zero thin horizontal floor-line tails extending outside the shoe sole width in bottom 5%
    sub_h = max(6, int(round(0.05 * bbox_h)))
    y_sub = max(y_strip, y_bot - sub_h + 1)
    rem_sub = out[y_sub:y_bot + 1, :, 3] > 18
    col_counts = rem_sub.sum(axis=0)
    thin_cols = (col_counts > 0) & (col_counts <= max(6, int(round(0.016 * bbox_h))))
    if thin_cols.any():
        out[y_sub:y_bot + 1, thin_cols] = 0

    # Tight-crop to remaining opaque pixels (pad=1) and remap head {x, y, w}
    ys, xs = np.where(out[..., 3] > 20)
    if len(ys) == 0:
        return out, head_dict
    cy0 = max(0, int(ys.min()) - 1)
    cy1 = min(orig_h, int(ys.max()) + 2)
    cx0 = max(0, int(xs.min()) - 1)
    cx1 = min(orig_w, int(xs.max()) + 2)
    cropped = out[cy0:cy1, cx0:cx1].copy()
    nh, nw = cropped.shape[:2]

    hx_px = head_dict["x"] * orig_w
    hy_px = head_dict["y"] * orig_h
    hw_px = head_dict["w"] * orig_w
    new_head = {
        "x": round((hx_px - cx0) / max(nw, 1), 3),
        "y": round((hy_px - cy0) / max(nh, 1), 3),
        "w": round(hw_px / max(nw, 1), 3),
    }
    return cropped, new_head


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


def clean_existing_library(narrator_dir: Path) -> None:
    """Re-clean floor scribbles across all existing mouthless poses and update manifest.json in place."""
    manifest_path = narrator_dir / "manifest.json"
    poses_dir = narrator_dir / "poses"
    if not manifest_path.exists():
        raise FileNotFoundError(f"Missing manifest.json at {manifest_path}")
    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    cleaned = 0
    for entry in manifest.get("poses", []):
        p = poses_dir / f"{entry['id']}.png"
        if not p.exists():
            continue
        buf = np.fromfile(str(p), dtype=np.uint8)
        im = cv2.imdecode(buf, cv2.IMREAD_UNCHANGED)
        if im is None or im.ndim != 3 or im.shape[2] != 4:
            continue
        rgba = cv2.cvtColor(im, cv2.COLOR_BGRA2RGBA)
        rgba = remove_alpha_specks(rgba)
        rgba, new_head = strip_floor_scribbles_and_crop(rgba, entry["head"])
        ok, enc = cv2.imencode(".png", cv2.cvtColor(rgba, cv2.COLOR_RGBA2BGRA))
        if ok:
            enc.tofile(str(p))
        h, w = rgba.shape[:2]
        mask_bot = rgba[int(h * 0.92):, :, 3] > 127
        ax = float(np.median(np.where(mask_bot)[1])) / max(w, 1) if mask_bot.any() else 0.5
        entry["head"] = new_head
        entry["anchor"] = [round(min(0.88, max(0.12, ax)), 3), 0.99]
        entry["size"] = [int(w), int(h)]
        cleaned += 1

    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"Re-cleaned floor scribbles across {cleaned} existing narrator poses -> {manifest_path}")


def main():
    ap = argparse.ArgumentParser(description="Create or re-clean mouthless narrator poses + calibrated Rhubarb head anchors.")
    ap.add_argument("--src", default=None, help="Directory of keyed narrator PNGs (e.g. global_assets/narrator_poses/keyed)")
    ap.add_argument("--out", default="global_assets/narrator", help="Output directory for mouthless poses & manifest.json")
    ap.add_argument("--lock-hoodie-rgb", default=None, help="Optional R,G,B to unify hoodie color (e.g. 58,68,78)")
    ap.add_argument("--clean-existing", default=None, help="Re-clean floor scribbles in place for an existing mouthless narrator directory")
    args = ap.parse_args()

    if args.clean_existing:
        clean_existing_library(Path(args.clean_existing))
        return

    if not args.src:
        ap.error("--src is required unless --clean-existing is provided")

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
        clean, res = strip_floor_scribbles_and_crop(clean, res)

        out_path = poses_out / p.name
        ok, enc = cv2.imencode(".png", cv2.cvtColor(clean, cv2.COLOR_RGBA2BGRA))
        if ok:
            enc.tofile(str(out_path))

        # Measure feet anchor on final tight-cropped sprite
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
