#!/usr/bin/env python3
"""
asset_qc.py - Stage 7.5 2-Sheet Asset QC Builder, Magenta Keyer, Cropped-Bottom Detector,
and W2H Phone Screen Bezel Detector (v3.0 Baked-Head Pipeline).

Subcommands:
  build-sheets : Generates the 2 mandatory Stage 7.5 PNG verification sheets:
                   - qc_plates.png  (photorealistic DSLR plates + 4x bottom-right watermark crops)
                   - qc_cutouts.png (all keyed baked-head characters, animals, props, and W2H hands
                                     on dark checkerboard with [CROP_BOT] flags)
"""
import argparse
import glob
import json
import math
import os
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)


def _load_font(px: int = 18):
    for cand in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "/Library/Fonts/Arial Bold.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/segoeui.ttf",
    ):
        if os.path.isfile(cand):
            try:
                return ImageFont.truetype(cand, px)
            except OSError:
                pass
    try:
        return ImageFont.load_default(size=max(8, int(px)))
    except TypeError:
        return ImageFont.load_default()


def despill_magenta_rgba(bgr: np.ndarray, key_thresh: float = 42.0) -> np.ndarray:
    """Unified #FF00FF magenta chroma-keyer with border-connected flood-fill & clean edge despill."""
    b = bgr[:, :, 0].astype(np.float32)
    g = bgr[:, :, 1].astype(np.float32)
    r = bgr[:, :, 2].astype(np.float32)

    magenta_score = np.minimum(r, b) - g
    bg_cand = ((magenta_score > 20.0) & (r > 160.0) & (b > 160.0) & (g < 195.0)).astype(np.uint8)
    _, labels = cv2.connectedComponents(bg_cand, connectivity=4)
    border_lbls = np.unique(np.concatenate([labels[0, :], labels[-1, :], labels[:, 0], labels[:, -1]]))
    border_lbls = border_lbls[border_lbls > 0]
    bg_mask = np.isin(labels, border_lbls)
    edge_mask = cv2.dilate(bg_mask.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0

    alpha = np.ones_like(magenta_score, dtype=np.float32)
    alpha[bg_mask] = 0.0
    feather_zone = edge_mask & ~bg_mask
    if feather_zone.any():
        alpha[feather_zone] = np.clip(1.0 - (magenta_score[feather_zone] - key_thresh) / 55.0, 0.0, 1.0)

    alpha_u8 = (alpha * 255.0).astype(np.uint8)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    alpha_u8 = cv2.morphologyEx(alpha_u8, cv2.MORPH_OPEN, kernel)
    alpha_u8 = cv2.GaussianBlur(alpha_u8, (3, 3), 0.6)
    alpha_u8[~(bg_mask | edge_mask)] = 255

    avg_rb = 0.5 * (r + b)
    spill = np.maximum(0.0, avg_rb - g)
    fringe = ((alpha_u8 < 245) & edge_mask).astype(np.float32)
    r_clean = np.clip(r - spill * 0.88 * fringe, 0, 255)
    b_clean = np.clip(b - spill * 0.94 * fringe, 0, 255)

    return np.dstack([
        b_clean.astype(np.uint8),
        g.astype(np.uint8),
        r_clean.astype(np.uint8),
        alpha_u8,
    ])


def keep_main_subject(bgra: np.ndarray, min_area_ratio: float = 0.015) -> np.ndarray:
    """Keep largest connected subject; auto-strip corner sparkles / Flow UI bars."""
    mask = (bgra[:, :, 3] > 25).astype(np.uint8)
    num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    if num_labels <= 1:
        return bgra

    areas = stats[1:, cv2.CC_STAT_AREA]
    main_idx = int(np.argmax(areas)) + 1
    main_area = int(areas[main_idx - 1])
    h, w = mask.shape

    keep = np.zeros_like(mask)
    for idx in range(1, num_labels):
        area = int(stats[idx, cv2.CC_STAT_AREA])
        x, y, bw, bh, _ = stats[idx]
        in_bottom_right_ui = (x > w * 0.66 and y > h * 0.80)
        if idx == main_idx or (area >= main_area * min_area_ratio and not in_bottom_right_ui):
            keep[labels == idx] = 1

    keep_dil = cv2.dilate(keep, np.ones((5, 5), np.uint8), iterations=1)
    out = bgra.copy()
    out[:, :, 3] = (out[:, :, 3].astype(np.uint16) * keep_dil).astype(np.uint8)
    return out


def _as_rgba_array(rgba_or_path) -> np.ndarray:
    if isinstance(rgba_or_path, np.ndarray):
        return rgba_or_path
    if isinstance(rgba_or_path, Image.Image):
        return np.array(rgba_or_path.convert("RGBA"))
    return np.array(Image.open(rgba_or_path).convert("RGBA"))


def detect_cropped_bottom(rgba_or_path) -> dict:
    """Detect if a body/hand cutout is horizontally chopped at waist/thighs/wrist rather than showing full feet."""
    arr = _as_rgba_array(rgba_or_path)
    alpha = arr[..., 3] > 40
    ys, xs = np.where(alpha)
    if len(ys) < 20:
        return {"is_cropped_bottom": False, "bottom_span_frac": 0.0, "max_bottom_run_frac": 0.0}

    top_y, bot_y = int(ys.min()), int(ys.max())
    body_h = max(1, bot_y - top_y)
    body_w = max(1.0, float(np.percentile(xs, 98) - np.percentile(xs, 2)))

    band_y0 = max(top_y, bot_y - max(2, int(round(body_h * 0.025))))
    band = alpha[band_y0 : bot_y + 1, :]
    row_any = band.any(axis=0)
    b_xs = np.where(row_any)[0]
    if len(b_xs) == 0:
        return {"is_cropped_bottom": False, "bottom_span_frac": 0.0, "max_bottom_run_frac": 0.0}

    padded = np.concatenate([[0], row_any.astype(np.uint8), [0]])
    diffs = np.diff(padded)
    starts = np.where(diffs == 1)[0]
    ends = np.where(diffs == -1)[0]
    max_run = int((ends - starts).max()) if len(starts) else 0
    total_opaque_w = int(row_any.sum())

    max_run_frac = max_run / body_w
    bottom_span_frac = total_opaque_w / body_w
    is_cropped = (max_run_frac > 0.25) and (bottom_span_frac > 0.25)
    return {
        "is_cropped_bottom": bool(is_cropped),
        "bottom_span_frac": round(float(bottom_span_frac), 4),
        "max_bottom_run_frac": round(float(max_run_frac), 4),
    }


def detect_phone_screen_box(rgba_or_path) -> list[float] | None:
    """Detect the blank-white smartphone screen rectangle inside a W2H hand-holding-phone cutout."""
    arr = _as_rgba_array(rgba_or_path)
    h, w = arr.shape[:2]
    if h < 32 or w < 32:
        return None
    r = arr[..., 0].astype(np.int16)
    g = arr[..., 1].astype(np.int16)
    b = arr[..., 2].astype(np.int16)
    a = arr[..., 3]
    sat = np.maximum(np.maximum(r, g), b) - np.minimum(np.minimum(r, g), b)
    white_mask = ((a > 200) & (r > 205) & (g > 205) & (b > 205) & (sat < 36)).astype(np.uint8)
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
    white_mask = cv2.morphologyEx(white_mask, cv2.MORPH_OPEN, kernel)

    num_labels, _, stats, _ = cv2.connectedComponentsWithStats(white_mask, connectivity=8)
    if num_labels <= 1:
        return None
    best = None
    best_area = 0
    total_area = float(h * w)
    for idx in range(1, num_labels):
        x, y, bw, bh, area = stats[idx]
        if area < total_area * 0.04:
            continue
        fill_ratio = area / max(1.0, float(bw * bh))
        aspect = bh / max(1.0, float(bw))
        if fill_ratio >= 0.72 and 1.15 <= aspect <= 2.65 and area > best_area:
            best_area = area
            best = (x, y, bw, bh)
    if best is None:
        return None
    x, y, bw, bh = best
    pad_x = max(2, int(round(bw * 0.025)))
    pad_y = max(2, int(round(bh * 0.020)))
    u0 = max(0.0, (x + pad_x) / float(w))
    v0 = max(0.0, (y + pad_y) / float(h))
    u1 = min(1.0, (x + bw - pad_x) / float(w))
    v1 = min(1.0, (y + bh - pad_y) / float(h))
    if u1 <= u0 + 0.05 or v1 <= v0 + 0.05:
        return None
    return [round(u0, 4), round(v0, 4), round(u1, 4), round(v1, 4)]


def _corner_watermark_suspicion(rgb: np.ndarray) -> tuple[bool, float]:
    h, w = rgb.shape[:2]
    roi = rgb[int(h * 0.90):h, int(w * 0.88):w]
    if roi.size == 0:
        return False, 0.0
    gray = roi.mean(axis=2).astype(np.float32)
    med = cv2.medianBlur(np.clip(gray, 0, 255).astype(np.uint8), 15).astype(np.float32)
    peak = float(np.percentile(np.abs(gray - med), 99.5))
    return peak > 28.0, round(peak, 1)


def _paste_fit(canvas: Image.Image, img: Image.Image, box: tuple[int, int, int, int]):
    x0, y0, x1, y1 = box
    bw, bh = max(1, x1 - x0), max(1, y1 - y0)
    scale = min(bw / max(img.width, 1), bh / max(img.height, 1))
    nw, nh = max(1, int(img.width * scale)), max(1, int(img.height * scale))
    res = img.resize((nw, nh), Image.LANCZOS)
    px = x0 + (bw - nw) // 2
    py = y0 + (bh - nh) // 2
    if res.mode == "RGBA":
        canvas.alpha_composite(res, (px, py))
    else:
        canvas.paste(res, (px, py))
    return (px, py, nw, nh)


def _collect_phone_ui_sprite_ids(bp: dict) -> set[str]:
    """Collect sprite IDs targeted by phone_ui cards across scenes and split_screen panels (matches render.py)."""
    phone_ids: set[str] = set()

    def _scan_panel(p: dict, scene_cards: list | None = None):
        actors = p.get("actors") or []
        by_id = {a.get("id"): a for a in actors if isinstance(a, dict) and a.get("id")}
        for c in list(p.get("cards") or []) + list(scene_cards or []):
            if isinstance(c, dict) and c.get("kind") == "phone_ui":
                tid = c.get("fit_to_actor") or ((c.get("attach_to") or {}).get("id") if isinstance(c.get("attach_to"), dict) else None)
                if tid and tid in by_id and by_id[tid].get("sprite"):
                    phone_ids.add(by_id[tid]["sprite"])

    for s in (bp.get("scenes") or []):
        if not isinstance(s, dict):
            continue
        _scan_panel(s)
        ss = s.get("split_screen")
        if isinstance(ss, dict):
            sc_cards = s.get("cards") or []
            for k in ("top", "bottom", "left", "right"):
                if isinstance(ss.get(k), dict):
                    _scan_panel(ss[k], scene_cards=sc_cards)
            for p_item in (ss.get("panels") or []):
                if isinstance(p_item, dict):
                    _scan_panel(p_item, scene_cards=sc_cards)
    return phone_ids


def build_qc_sheets(blueprint_path: str, assets_dir: str, out_dir: str) -> dict:
    """Build the 2 mandatory v3.0 Stage 7.5 PNG verification sheets: qc_plates.png & qc_cutouts.png."""
    os.makedirs(out_dir, exist_ok=True)
    with open(blueprint_path, "r", encoding="utf-8") as f:
        bp = json.load(f)

    font = _load_font(18)
    font_sm = _load_font(14)
    keyed_dir = os.path.join(assets_dir, "keyed")
    plates_dir = os.path.join(assets_dir, "plates")

    # 1. qc_plates.png — All DSLR plates + 4x bottom-right corner watermark crops
    plate_paths = []
    seen_plates = set()
    for pid, pl in ((bp.get("assets") or {}).get("plates") or {}).items():
        rel = pl.get("path") if isinstance(pl, dict) else None
        if rel:
            fp = rel if os.path.isabs(rel) else os.path.join(assets_dir, rel)
            if os.path.isfile(fp) and os.path.abspath(fp) not in seen_plates:
                seen_plates.add(os.path.abspath(fp))
                plate_paths.append((pid, fp))
    for ext in ("*.png", "*.jpg", "*.jpeg", "*.webp"):
        for fp in sorted(glob.glob(os.path.join(plates_dir, ext))):
            if os.path.abspath(fp) not in seen_plates:
                seen_plates.add(os.path.abspath(fp))
                plate_paths.append((Path(fp).stem, fp))

    cols_p = min(3, max(1, len(plate_paths)))
    rows_p = max(1, (len(plate_paths) + cols_p - 1) // cols_p)
    pw_c, ph_c = 420, 260
    im_plates = Image.new("RGBA", (cols_p * pw_c + 20, rows_p * (ph_c + 34) + 52), (30, 32, 38, 255))
    dp = ImageDraw.Draw(im_plates)
    dp.text((14, 12), "QC PLATES: PHOTOREALISTIC DSLR PLATES & 4X WATERMARK AUDIT", font=font, fill=(255, 160, 140, 255))
    flagged_plates = []
    for i, (pid, pp) in enumerate(plate_paths):
        r, c = divmod(i, cols_p)
        x0, y0 = 10 + c * pw_c, 48 + r * (ph_c + 34)
        try:
            pi = Image.open(pp).convert("RGB")
            susp, score = _corner_watermark_suspicion(np.array(pi))
            if susp:
                flagged_plates.append({"plate": pid, "file": os.path.basename(pp), "corner_peak": score})
            _paste_fit(im_plates, pi.convert("RGBA"), (x0 + 6, y0 + 6, x0 + 230, y0 + ph_c - 6))
            cw_crop, ch_crop = max(40, int(pi.width * 0.14)), max(40, int(pi.height * 0.12))
            corner = pi.crop((pi.width - cw_crop, pi.height - ch_crop, pi.width, pi.height))
            _paste_fit(im_plates, corner.convert("RGBA"), (x0 + 236, y0 + 6, x0 + pw_c - 6, y0 + ph_c - 6))
            outline = (255, 70, 70, 255) if susp else (90, 200, 120, 255)
            dp.rectangle([x0 + 236, y0 + 6, x0 + pw_c - 6, y0 + ph_c - 6], outline=outline, width=3)
            dp.text((x0 + 8, y0 + ph_c + 2), f"{pid[:22]} [{'CHECK ' + str(score) if susp else 'OK'}]", font=font_sm, fill=outline)
        except Exception as e:
            print(f"[asset_qc] Failed to load plate {pid} ({pp}): {e}", file=sys.stderr)
    p_plates = os.path.join(out_dir, "qc_plates.png")
    im_plates.convert("RGB").save(p_plates)

    # 2. qc_cutouts.png — All keyed baked-head characters, animals, props, and W2H hands on dark checkerboard
    cutout_entries = []
    seen_cutouts = set()
    for sid, sp in ((bp.get("assets") or {}).get("sprites") or {}).items():
        sp_path = sp.get("path") if isinstance(sp, dict) else None
        if not sp_path:
            continue
        fp = sp_path if os.path.isabs(sp_path) else os.path.join(assets_dir, sp_path)
        if os.path.isfile(fp) and os.path.abspath(fp) not in seen_cutouts:
            seen_cutouts.add(os.path.abspath(fp))
            cutout_entries.append((sid, fp))
    for fp in sorted(glob.glob(os.path.join(keyed_dir, "*.png"))):
        if os.path.abspath(fp) not in seen_cutouts:
            seen_cutouts.add(os.path.abspath(fp))
            cutout_entries.append((Path(fp).stem, fp))

    p_cutouts = None
    cropped_cutouts = []
    phone_boxes = {}
    sprites_map = (bp.get("assets") or {}).get("sprites")
    if not isinstance(sprites_map, dict):
        sprites_map = {}
    phone_ids = _collect_phone_ui_sprite_ids(bp)
    if cutout_entries:
        cols_k = min(4, len(cutout_entries))
        rows_k = int(math.ceil(len(cutout_entries) / float(cols_k)))
        cw_k, ch_k = 360, 380
        header_h = 46
        im_k = Image.new("RGBA", (cols_k * cw_k, header_h + rows_k * ch_k), (32, 34, 38, 255))
        dk = ImageDraw.Draw(im_k)
        dk.text((14, 12), "QC CUTOUTS: BAKED-HEAD CHARACTERS, PROPS & W2H HANDS (CHROMA + [CROP_BOT])", font=font, fill=(130, 230, 170, 255))
        sq = 24
        for yy in range(header_h, header_h + rows_k * ch_k, sq):
            for xx in range(0, cols_k * cw_k, sq):
                if ((xx // sq) + ((yy - header_h) // sq)) % 2 == 0:
                    dk.rectangle([xx, yy, xx + sq - 1, yy + sq - 1], fill=(46, 48, 54, 255))
        for idx_k, (sid, fp) in enumerate(cutout_entries):
            rk, ck = divmod(idx_k, cols_k)
            x0, y0 = ck * cw_k, header_h + rk * ch_k
            dk.rectangle([x0, y0, x0 + cw_k - 1, y0 + ch_k - 1], outline=(100, 105, 115, 255), width=2)
            tag = sid
            is_crop = False
            try:
                sp_meta = sprites_map.get(sid)
                role = (sp_meta.get("role") or "").lower() if isinstance(sp_meta, dict) else ""
                if role in ("character", "hand"):
                    cb = detect_cropped_bottom(fp)
                    if cb.get("is_cropped_bottom"):
                        is_crop = True
                        cropped_cutouts.append(sid)
                        tag += " [CROP_BOT]"
                if sid in phone_ids or (isinstance(sp_meta, dict) and bool(sp_meta.get("is_phone_hand"))):
                    sb = detect_phone_screen_box(fp)
                    if sb is not None:
                        phone_boxes[sid] = sb
                        tag += " [PHONE_OK]"
                _paste_fit(im_k, Image.open(fp).convert("RGBA"), (x0 + 10, y0 + 30, x0 + cw_k - 10, y0 + ch_k - 10))
            except Exception as e:
                print(f"[asset_qc] Failed to load cutout {sid} ({fp}): {e}", file=sys.stderr)
            dk.rectangle([x0 + 2, y0 + 2, x0 + cw_k - 3, y0 + 26], fill=(18, 20, 24, 230))
            dk.text((x0 + 8, y0 + 6), tag[:38], fill=(255, 195, 110, 255) if is_crop else (240, 240, 245, 255), font=font_sm)
        p_cutouts = os.path.join(out_dir, "qc_cutouts.png")
        im_k.convert("RGB").save(p_cutouts)

    report = {
        "qc_plates": p_plates,
        "qc_cutouts": p_cutouts,
        "plates_count": len(plate_paths),
        "cutouts_count": len(cutout_entries),
        "cropped_cutouts": cropped_cutouts,
        "phone_screen_boxes": phone_boxes,
        "watermark_flagged_plates": flagged_plates,
    }
    with open(os.path.join(out_dir, "qc_report.json"), "w", encoding="utf-8") as rf:
        json.dump(report, rf, indent=2)
    return report


def main():
    ap = argparse.ArgumentParser(description="Stage 7.5 v3.0 2-Sheet Asset QC Builder (qc_plates.png & qc_cutouts.png).")
    sub = ap.add_subparsers(dest="cmd", required=True)

    bs = sub.add_parser("build-sheets", help="Build qc_plates.png and qc_cutouts.png verification sheets.")
    bs.add_argument("blueprint", help="Path to scene_blueprint.json")
    bs.add_argument("--assets-dir", required=True, help="Project assets/ directory")
    bs.add_argument("--out-dir", required=True, help="Output directory for qc_plates.png & qc_cutouts.png")

    args = ap.parse_args()
    if args.cmd == "build-sheets":
        rep = build_qc_sheets(args.blueprint, args.assets_dir, args.out_dir)
        print(json.dumps(rep, indent=2))


if __name__ == "__main__":
    main()
