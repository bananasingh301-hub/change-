#!/usr/bin/env python3
"""
asset_qc.py - Stage 7.5 Sheet Slicer (16-state heads + full-body SPRITE_SHEET),
True Chin-Locked Head Anchor Detector, Cropped-Bottom Body Detector,
Phone Screen Bezel Detector, Normalized Collar Grid Builder & QC Sheet Generator.
"""
import argparse
import glob
import json
import os
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from animlib import iter_scene_panels
from chroma import read_rgb

EXPRESSION_STATES_16 = (
    "neutral_listen",
    "talk_open_mid",
    "talk_open_wide",
    "cute_sparkly",
    "bloodshot_unhinged",
    "tired_exhausted",
    "angry_yell",
    "side_eye_left",
    "side_eye_right",
    "shock_bug_eyed",
    "smug_scheme",
    "nervous_sweat",
    "crying_devastated",
    "confused_squint",
    "greedy_starry",
    "eyes_closed_blink",
)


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
    """Detect if a body cutout is horizontally chopped at waist/thighs rather than showing full feet/shoes."""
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


def detect_head_chin_anchor(rgba_or_path) -> dict:
    """Measure the exact lowest opaque chin pixel (chin_x, chin_y) and mid-face width."""
    arr = _as_rgba_array(rgba_or_path)
    h, w = arr.shape[:2]
    alpha = arr[..., 3] > 40
    ys, xs = np.where(alpha)
    if len(ys) == 0:
        return {"chin_anchor": [0.5, 0.96], "face_w_frac": 0.82}

    top_y, bot_y = int(ys.min()), int(ys.max())
    head_h = max(1, bot_y - top_y)

    chin_band_y0 = max(top_y, bot_y - max(3, int(round(head_h * 0.08))))
    _, chin_xs = np.where(alpha[chin_band_y0 : bot_y + 1, :])
    chin_x_px = float(np.median(chin_xs)) if len(chin_xs) >= 3 else float(np.median(xs))
    chin_y_px = float(bot_y) - max(1.0, head_h * 0.015)

    fy0 = min(h - 1, top_y + int(head_h * 0.48))
    fy1 = min(h, top_y + max(fy0 - top_y + 4, int(head_h * 0.76)))
    _, face_xs = np.where(alpha[fy0:fy1, :])
    face_w_px = float(np.percentile(face_xs, 96) - np.percentile(face_xs, 4)) if len(face_xs) >= 6 else float(w * 0.82)

    return {
        "chin_anchor": [
            round(float(np.clip(chin_x_px / max(w, 1), 0.15, 0.85)), 4),
            round(float(np.clip(chin_y_px / max(h, 1), 0.80, 0.995)), 4),
        ],
        "face_w_frac": round(float(np.clip(face_w_px / max(w, 1), 0.35, 1.0)), 4),
    }


def slice_action_sheet(
    sheet_path: str,
    out_dir: str,
    cols: int = 4,
    rows: int = 3,
    skip_cells: list[int] | None = None,
    mode: str = "full_body",
    flip_x: bool = False,
) -> dict:
    """Slice a Google Flow 3x3 / 4x3 / 4x4 sprite sheet into stabilized transparent PNGs."""
    skip = set(skip_cells or [])
    buf = np.fromfile(sheet_path, dtype=np.uint8)
    img = cv2.imdecode(buf, cv2.IMREAD_COLOR)
    if img is None:
        raise FileNotFoundError(f"Could not read sprite sheet: {sheet_path}")

    H, W = img.shape[:2]
    cell_w, cell_h = W / float(cols), H / float(rows)
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    raw_frames, heights = [], []
    idx = 0
    for r in range(rows):
        for c in range(cols):
            if idx in skip:
                idx += 1
                continue
            y0_c = max(2 if r == 0 else 0, int(round(r * cell_h)))
            y1_c = min(H - 6 if r == rows - 1 else H, int(round((r + 1) * cell_h)))
            x0_c = max(2 if c == 0 else 0, int(round(c * cell_w)))
            x1_c = min(W - 16 if c == cols - 1 else W, int(round((c + 1) * cell_w)))
            crop = img[y0_c:y1_c, x0_c:x1_c]
            bgra = keep_main_subject(despill_magenta_rgba(crop))
            ys, xs = np.where(bgra[:, :, 3] > 30)
            if len(xs) < 160:
                idx += 1
                continue
            y0, y1 = int(ys.min()), int(ys.max()) + 1
            x0, x1 = int(xs.min()), int(xs.max()) + 1
            sub = bgra[y0:y1, x0:x1]
            if flip_x:
                sub = cv2.flip(sub, 1)
            sh, sw = sub.shape[:2]

            torso = sub[int(sh * 0.14) : max(int(sh * 0.44), 2), :, 3] > 30
            txs = np.where(torso)[1]
            torso_cx = float(np.median(txs)) if len(txs) > 10 else sw * 0.5

            raw_frames.append({"idx": idx, "bgra": sub, "h": sh, "w": sw, "torso_cx": torso_cx})
            heights.append(sh)
            idx += 1

    if not raw_frames:
        raise ValueError(f"No valid sprite cells extracted from {sheet_path}")

    med_h = float(np.median(heights))
    if mode == "full_body":
        filtered = [f for f in raw_frames if f["h"] >= med_h * 0.78]
        if filtered:
            raw_frames = filtered

    pad = max(8, int(med_h * 0.10))
    max_half_w = max(
        int(round(max(f["torso_cx"], f["w"] - f["torso_cx"]) * (med_h / max(f["h"], 1))))
        for f in raw_frames
    )
    canvas_w = max_half_w * 2 + pad * 2
    canvas_h = int(round(med_h * 1.06)) + pad * 2
    foot_y = canvas_h - pad
    center_x = canvas_w // 2

    saved_files = []
    for out_i, f in enumerate(raw_frames):
        raw_ratio = med_h / max(float(f["h"]), 1.0)
        scale = float(np.clip(raw_ratio, 0.96, 1.04)) if abs(1.0 - raw_ratio) < 0.08 else raw_ratio
        nh = max(2, int(round(f["h"] * scale)))
        nw = max(2, int(round(f["w"] * scale)))
        resized = cv2.resize(
            f["bgra"], (nw, nh), interpolation=cv2.INTER_AREA if scale < 1.0 else cv2.INTER_LANCZOS4
        )
        canvas = np.zeros((canvas_h, canvas_w, 4), dtype=np.uint8)
        cx_scaled = int(round(f["torso_cx"] * scale))
        px = int(np.clip(center_x - cx_scaled, 0, max(0, canvas_w - nw)))
        py = int(np.clip(foot_y - nh if mode == "full_body" else (canvas_h - nh) // 2, 0, max(0, canvas_h - nh)))
        canvas[py : py + nh, px : px + nw] = resized

        fname = f"frame_{out_i:02d}.png"
        ok, enc = cv2.imencode(".png", canvas)
        if not ok:
            raise RuntimeError(f"Failed encoding {fname}")
        enc.tofile(str(out_path / fname))
        saved_files.append(fname)

    meta = {
        "source": str(sheet_path),
        "mode": mode,
        "frame_count": len(saved_files),
        "canvas_size": [int(canvas_w), int(canvas_h)],
        "anchor_uv": [0.5, round(float(foot_y) / max(canvas_h, 1), 4)] if mode == "full_body" else [0.5, 0.5],
        "frames": saved_files,
    }
    (out_path / "sheet_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta


def slice_grid_sheet(
    in_path: str,
    out_dir: str,
    prefix: str,
    cols: int = 4,
    rows: int = 4,
    names: list[str] | None = None,
    target_w: int = 512,
    trim_bottom_frac: float = 0.0,
) -> list[dict]:
    """Slice a cols x rows #FF00FF head expression sheet using the unified despill_magenta_rgba keyer."""
    rgb = read_rgb(in_path)
    h, w = rgb.shape[:2]
    cw = w // cols
    ch = h // rows
    os.makedirs(out_dir, exist_ok=True)
    n_cells = cols * rows
    if names is None and n_cells == 16:
        default_names = list(EXPRESSION_STATES_16)
    elif names is None and n_cells >= 12:
        print(
            f"[WARN] slice-grid called with {cols}x{rows} ({n_cells} cells < 16); "
            f"cell 16 (eyes_closed_blink) will be omitted unless --names is supplied or a 4x4 sheet is used.",
            file=sys.stderr,
        )
        default_names = list(EXPRESSION_STATES_16[:n_cells])
    else:
        default_names = names

    results = []
    idx = 0
    for r in range(rows):
        for c in range(cols):
            y0, y1 = r * ch, (r + 1) * ch if r < rows - 1 else h
            x0, x1 = c * cw, (c + 1) * cw if c < cols - 1 else w
            cell_bgr = cv2.cvtColor(rgb[y0:y1, x0:x1], cv2.COLOR_RGB2BGR)
            bgra = keep_main_subject(despill_magenta_rgba(cell_bgr))
            ys, xs = np.where(bgra[:, :, 3] > 25)
            if len(xs) < 64:
                idx += 1
                continue
            cy0 = max(0, int(ys.min()) - 2)
            cy1 = min(bgra.shape[0], int(ys.max()) + 3)
            cx0 = max(0, int(xs.min()) - 2)
            cx1 = min(bgra.shape[1], int(xs.max()) + 3)
            rgba = cv2.cvtColor(bgra[cy0:cy1, cx0:cx1], cv2.COLOR_BGRA2RGBA)

            if 0.0 < trim_bottom_frac < 0.35:
                cut_h = max(8, int(round(rgba.shape[0] * (1.0 - trim_bottom_frac))))
                rgba = rgba[:cut_h, :, :]

            sh, sw = rgba.shape[:2]
            if target_w > 0 and sw != target_w:
                new_h = max(8, int(round(sh * (target_w / float(sw)))))
                rgba = cv2.resize(
                    rgba, (target_w, new_h), interpolation=cv2.INTER_AREA if sw > target_w else cv2.INTER_CUBIC
                )

            chin_info = detect_head_chin_anchor(rgba)
            expr = default_names[idx] if (default_names and idx < len(default_names)) else f"expr_{idx:02d}"
            out_name = f"{prefix}_{expr}.png"
            out_path = os.path.join(out_dir, out_name)
            Image.fromarray(rgba, "RGBA").save(out_path)
            results.append({
                "id": f"{prefix}_{expr}",
                "expression": expr,
                "path": out_path,
                "size": [int(rgba.shape[1]), int(rgba.shape[0])],
                "chin_anchor": chin_info["chin_anchor"],
                "face_w_frac": chin_info["face_w_frac"],
            })
            idx += 1
    return results


def detect_neck_anchor(rgba_path) -> dict:
    """Initial collar seed (neck_x, neck_y), shoulder width, and cropped-bottom flag on a keyed photo body."""
    if isinstance(rgba_path, np.ndarray):
        arr = rgba_path
        fname = "<ndarray>"
    else:
        im = Image.open(rgba_path).convert("RGBA")
        arr = np.array(im)
        fname = os.path.basename(str(rgba_path))
    h, w = arr.shape[:2]
    alpha = arr[..., 3] > 40

    ys, xs = np.where(alpha)
    if len(ys) == 0:
        return {"neck_x": 0.5, "neck_y": 0.03, "shoulder_w_frac": 0.7, "recommended_head_width_rel_body": 0.30, "is_cropped_bottom": False}

    top_y = int(ys.min())
    bot_y = int(ys.max())
    body_h = max(1, bot_y - top_y)

    torso_y0 = min(h - 1, top_y + int(body_h * 0.32))
    torso_y1 = min(h, top_y + max(torso_y0 - top_y + 6, int(body_h * 0.58)))
    _, torso_xs = np.where(alpha[torso_y0:torso_y1, :])
    torso_cx = float(np.median(torso_xs)) if len(torso_xs) else w * 0.5
    torso_w = float(np.percentile(torso_xs, 90) - np.percentile(torso_xs, 10)) if len(torso_xs) >= 10 else w * 0.52

    col_half = max(6, int(torso_w * 0.12))
    cx0 = max(0, int(torso_cx) - col_half)
    cx1 = min(w, int(torso_cx) + col_half + 1)
    center_ys, _ = np.where(alpha[:, cx0:cx1])
    if len(center_ys) >= 4:
        collar_top = int(center_ys.min())
        band_end = min(h, collar_top + max(4, int(body_h * 0.04)))
        _, c_top_xs = np.where(alpha[collar_top:band_end, cx0:cx1])
        neck_x_px = float(cx0 + np.median(c_top_xs)) if len(c_top_xs) else torso_cx
        neck_y_px = float(collar_top + max(1, int(body_h * 0.008)))
    else:
        band_top_end = min(h, top_y + max(4, int(body_h * 0.04)))
        _, top_xs = np.where(alpha[top_y:band_top_end, :])
        neck_x_px = float(np.median(top_xs)) if len(top_xs) else w * 0.5
        neck_y_px = float(top_y + max(1, int(body_h * 0.008)))

    sh_y0 = min(h - 1, top_y + int(body_h * 0.12))
    sh_y1 = min(h, top_y + max(sh_y0 - top_y + 4, int(body_h * 0.24)))
    _, sh_xs = np.where(alpha[sh_y0:sh_y1, :])
    shoulder_w_px = float(np.percentile(sh_xs, 96) - np.percentile(sh_xs, 4)) if len(sh_xs) >= 4 else float(w * 0.72)

    shoulder_w_frac = max(0.25, min(1.0, shoulder_w_px / float(max(w, 1))))
    head_w_rel_body = round(shoulder_w_frac * 0.44, 3)
    crop_info = detect_cropped_bottom(arr)

    return {
        "file": fname,
        "size": [int(w), int(h)],
        "neck_x": round(neck_x_px / float(max(w, 1)), 4),
        "neck_y": round(neck_y_px / float(max(h, 1)), 4),
        "shoulder_w_frac": round(shoulder_w_frac, 4),
        "recommended_head_width_rel_body": head_w_rel_body,
        "is_cropped_bottom": crop_info["is_cropped_bottom"],
        "bottom_span_frac": crop_info["bottom_span_frac"],
    }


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


def build_collar_grid_sheet(body_entries: list[tuple[str, str, dict]], out_path: str) -> str:
    """Build qc_00_collar_grid.png with 0.00-1.00 grid and 2.5x zoomed collar inset (0.02 precision)."""
    font = _load_font(18)
    font_sm = _load_font(13)
    font_xs = _load_font(11)
    tile_w, tile_h = 680, 420
    cols = min(2, max(1, len(body_entries)))
    rows = max(1, (len(body_entries) + cols - 1) // cols)
    im = Image.new("RGBA", (cols * tile_w + 20, rows * (tile_h + 30) + 56), (26, 28, 34, 255))
    d = ImageDraw.Draw(im)
    d.text((14, 14), "QC 00: NORMALIZED COLLAR COORDINATE GRID (READ EXACT neck_x, neck_y FOR neck_anchors.json)", font=font, fill=(255, 225, 95, 255))

    for i, (b_id, b_path, info) in enumerate(body_entries):
        r, c = divmod(i, cols)
        tx0, ty0 = 10 + c * tile_w, 52 + r * (tile_h + 30)
        d.rectangle([tx0 + 4, ty0 + 4, tx0 + tile_w - 4, ty0 + tile_h - 4], fill=(210, 216, 224, 255), outline=(90, 96, 110, 255), width=2)
        if not os.path.isfile(b_path):
            d.text((tx0 + 16, ty0 + 16), f"MISSING: {b_id}", font=font_sm, fill=(220, 40, 40, 255))
            continue

        bi = Image.open(b_path).convert("RGBA")
        nx_f = float(info.get("neck_x", 0.5))
        ny_f = float(info.get("neck_y", 0.03))
        sh_f = float(info.get("shoulder_w_frac", 0.70))
        crop_tag = " [CROPPED: PIN wy>=1.0]" if info.get("is_cropped_bottom") else ""

        px, py, nw, nh = _paste_fit(im, bi, (tx0 + 28, ty0 + 24, tx0 + 340, ty0 + tile_h - 24))
        for step in range(0, 11):
            frac = step / 10.0
            gx = px + int(round(nw * frac))
            gy = py + int(round(nh * frac))
            d.line([(gx, py), (gx, py + nh)], fill=(40, 120, 210, 110), width=1)
            d.line([(px, gy), (px + nw, gy)], fill=(40, 120, 210, 110), width=1)
            if step % 2 == 0:
                d.text((gx - 10, py - 14), f"{frac:.1f}", font=font_xs, fill=(20, 35, 70, 255))
                d.text((px - 24, gy - 6), f"{frac:.1f}", font=font_xs, fill=(20, 35, 70, 255))

        cx_full = px + int(round(nw * nx_f))
        cy_full = py + int(round(nh * ny_f))
        d.line([(cx_full - 12, cy_full), (cx_full + 12, cy_full)], fill=(235, 25, 25, 255), width=2)
        d.line([(cx_full, cy_full - 12), (cx_full, cy_full + 12)], fill=(235, 25, 25, 255))
        d.ellipse([cx_full - 4, cy_full - 4, cx_full + 4, cy_full + 4], outline=(235, 25, 25, 255), width=2)

        x_lo, x_hi, y_lo, y_hi = 0.10, 0.90, 0.00, 0.38
        crop_box = (
            int(bi.width * x_lo), int(bi.height * y_lo),
            max(int(bi.width * x_lo) + 4, int(bi.width * x_hi)),
            max(int(bi.height * y_lo) + 4, int(bi.height * y_hi)),
        )
        inset = bi.crop(crop_box)
        ix, iy, inw, inh = _paste_fit(im, inset, (tx0 + 372, ty0 + 32, tx0 + tile_w - 18, ty0 + tile_h - 46))
        d.rectangle([ix, iy, ix + inw, iy + inh], outline=(35, 40, 50, 255), width=2)

        for k in range(int(x_lo * 50), int(x_hi * 50) + 1):
            xv = k * 0.02
            gx = ix + int(round(((xv - x_lo) / (x_hi - x_lo)) * inw))
            is_major = (k % 5 == 0)
            d.line([(gx, iy), (gx, iy + inh)], fill=(20, 110, 200, 150 if is_major else 65), width=1)
            if is_major:
                d.text((gx - 12, iy - 15), f"{xv:.2f}", font=font_xs, fill=(15, 30, 65, 255))
        for k in range(int(y_lo * 50), int(y_hi * 50) + 1):
            yv = k * 0.02
            gy = iy + int(round(((yv - y_lo) / (y_hi - y_lo)) * inh))
            is_major = (k % 2 == 0)
            d.line([(ix, gy), (ix + inw, gy)], fill=(20, 110, 200, 145 if is_major else 60), width=1)
            if is_major:
                d.text((ix - 28, gy - 6), f"{yv:.2f}", font=font_xs, fill=(15, 30, 65, 255))

        if x_lo <= nx_f <= x_hi and y_lo <= ny_f <= y_hi:
            cx_in = ix + int(round(((nx_f - x_lo) / (x_hi - x_lo)) * inw))
            cy_in = iy + int(round(((ny_f - y_lo) / (y_hi - y_lo)) * inh))
            d.line([(cx_in - 14, cy_in), (cx_in + 14, cy_in)], fill=(235, 20, 20, 255), width=2)
            d.line([(cx_in, cy_in - 14), (cx_in, cy_in + 14)], fill=(235, 20, 20, 255))
            d.ellipse([cx_in - 5, cy_in - 5, cx_in + 5, cy_in + 5], outline=(235, 20, 20, 255), width=2)

        d.text(
            (tx0 + 10, ty0 + tile_h + 2),
            f"{b_id} | neck_uv=({nx_f:.3f},{ny_f:.3f}) sh={sh_f:.2f}{crop_tag}",
            font=font_sm,
            fill=(255, 195, 110, 255) if crop_tag else (240, 240, 240, 255),
        )

    im.convert("RGB").save(out_path)
    return out_path


def build_qc_sheets(blueprint_path: str, assets_dir: str, out_dir: str, neck_anchors_path: str | None = None) -> dict:
    """Build Stage 7.5 PNG verification sheets across BOTH normal scenes and split_screen panels."""
    os.makedirs(out_dir, exist_ok=True)
    with open(blueprint_path, "r", encoding="utf-8") as f:
        bp = json.load(f)

    anchors = {}
    if neck_anchors_path and os.path.isfile(neck_anchors_path):
        with open(neck_anchors_path, "r", encoding="utf-8") as f:
            anchors = json.load(f)

    font = _load_font(18)
    font_sm = _load_font(14)
    keyed_dir = os.path.join(assets_dir, "keyed")
    plates_dir = os.path.join(assets_dir, "plates")
    sprites_meta = (bp.get("assets") or {}).get("sprites") or {}

    def _resolve_sprite_path(sp_id: str) -> str:
        sp_entry = sprites_meta.get(sp_id) or {}
        rel = sp_entry.get("path")
        if rel:
            cand = rel if os.path.isabs(rel) else os.path.join(assets_dir, rel)
            if os.path.isfile(cand):
                return cand
            bp_cand = os.path.join(os.path.dirname(os.path.abspath(blueprint_path)), rel)
            if os.path.isfile(bp_cand):
                return bp_cand
        return os.path.join(keyed_dir, f"{sp_id}.png")

    rig_pairs, seen_pairs = [], set()
    unique_bodies, seen_bodies = [], set()
    bp_head_paths, seen_hp = [], set()

    for sc in bp.get("scenes", []):
        for _, panel in iter_scene_panels(sc, sc.get("id", "scene")):
            p_actors = panel.get("actors") or []
            by_id = {a.get("id"): a for a in p_actors if isinstance(a, dict) and a.get("id")}
            for a in p_actors:
                if not isinstance(a, dict):
                    continue
                att = a.get("attach_to")
                if isinstance(att, dict) and att.get("id") in by_id:
                    parent = by_id[att["id"]]
                    b_sp = parent.get("sprite") or ((parent.get("poses") or [{}])[0].get("sprite"))
                    h_sp = a.get("sprite") or ((a.get("poses") or [{}])[0].get("sprite"))
                    if b_sp and b_sp not in seen_bodies:
                        seen_bodies.add(b_sp)
                        b_png = _resolve_sprite_path(b_sp)
                        b_meta = sprites_meta.get(b_sp) or {}
                        info = dict(anchors.get(b_sp) or (detect_neck_anchor(b_png) if os.path.isfile(b_png) else {}))
                        if isinstance(b_meta.get("neck_uv"), (list, tuple)) and len(b_meta["neck_uv"]) == 2:
                            info["neck_x"], info["neck_y"] = float(b_meta["neck_uv"][0]), float(b_meta["neck_uv"][1])
                        unique_bodies.append((b_sp, b_png, info))
                    if b_sp and h_sp and (b_sp, h_sp) not in seen_pairs:
                        seen_pairs.add((b_sp, h_sp))
                        rig_pairs.append((b_sp, h_sp))
                if a.get("role") == "character_head" or (isinstance(att, dict) and "head" in str(a.get("id", "")).lower()):
                    sids = ([a["sprite"]] if a.get("sprite") else []) + [
                        po["sprite"] for po in (a.get("poses") or []) if isinstance(po, dict) and po.get("sprite")
                    ]
                    for sid_h in sids:
                        hp = _resolve_sprite_path(sid_h)
                        if os.path.isfile(hp) and hp not in seen_hp:
                            seen_hp.add(hp)
                            bp_head_paths.append(hp)

    p0 = build_collar_grid_sheet(unique_bodies, os.path.join(out_dir, "qc_00_collar_grid.png")) if unique_bodies else None

    head_files = sorted(bp_head_paths) or sorted(
        p for p in glob.glob(os.path.join(keyed_dir, "*.png"))
        if any(Path(p).stem.endswith("_" + st) for st in EXPRESSION_STATES_16)
    )[:36]

    cols_h = min(6, max(1, len(head_files)))
    rows_h = max(1, (len(head_files) + cols_h - 1) // cols_h)
    cell_s = 240
    im_heads = Image.new("RGBA", (cols_h * cell_s + 20, rows_h * (cell_s + 32) + 52), (38, 40, 46, 255))
    dh = ImageDraw.Draw(im_heads)
    dh.text((14, 12), "QC 01: 16-STATE EXPRESSION HEADS & TRUE CHIN ANCHOR CHECK", font=font, fill=(255, 220, 100, 255))
    for i, hp in enumerate(head_files):
        r, c = divmod(i, cols_h)
        x0, y0 = 10 + c * cell_s, 48 + r * (cell_s + 32)
        dh.rectangle([x0 + 4, y0 + 4, x0 + cell_s - 4, y0 + cell_s - 4], fill=(225, 228, 232, 255), outline=(80, 84, 92, 255), width=2)
        try:
            hi = Image.open(hp).convert("RGBA")
            px, py, nw, nh = _paste_fit(im_heads, hi, (x0 + 12, y0 + 12, x0 + cell_s - 12, y0 + cell_s - 12))
            ca = detect_head_chin_anchor(hi)["chin_anchor"]
            cx_c, cy_c = px + int(round(nw * ca[0])), py + int(round(nh * ca[1]))
            dh.ellipse([cx_c - 4, cy_c - 4, cx_c + 4, cy_c + 4], fill=(235, 35, 35, 255))
        except Exception:
            pass
        dh.text((x0 + 8, y0 + cell_s + 2), os.path.basename(hp)[:26], font=font_sm, fill=(240, 240, 240, 255))
    p1 = os.path.join(out_dir, "qc_01_heads_grid.png")
    im_heads.convert("RGB").save(p1)

    cols_r = min(4, max(1, len(rig_pairs)))
    rows_r = max(1, (len(rig_pairs) + cols_r - 1) // cols_r)
    rw_c, rh_c = 300, 380
    im_rigs = Image.new("RGBA", (cols_r * rw_c + 20, rows_r * (rh_c + 34) + 52), (34, 36, 42, 255))
    dr = ImageDraw.Draw(im_rigs)
    dr.text((14, 12), "QC 02: 1:1 COLLAR WELD & TRUE CHIN-LOCKED MOUNT CHECK", font=font, fill=(130, 230, 170, 255))
    for i, (b_sp, h_sp) in enumerate(rig_pairs):
        r, c = divmod(i, cols_r)
        x0, y0 = 10 + c * rw_c, 48 + r * (rh_c + 34)
        dr.rectangle([x0 + 4, y0 + 4, x0 + rw_c - 4, y0 + rh_c - 4], fill=(215, 222, 230, 255), outline=(80, 84, 92, 255), width=2)
        bp_png, hp_png = _resolve_sprite_path(b_sp), _resolve_sprite_path(h_sp)
        if os.path.isfile(bp_png) and os.path.isfile(hp_png):
            bi = Image.open(bp_png).convert("RGBA")
            hi = Image.open(hp_png).convert("RGBA")
            b_meta, h_meta = sprites_meta.get(b_sp) or {}, sprites_meta.get(h_sp) or {}
            info = anchors.get(b_sp) or detect_neck_anchor(bp_png)
            b_wh, h_wh = float(b_meta.get("world_h") or 0.40), float(h_meta.get("world_h") or 0.0)
            if h_wh > 0.0:
                target_hh = max(24, int(round(bi.height * (h_wh / max(b_wh, 0.05)))))
                target_hw = max(24, int(round(hi.width * (target_hh / max(hi.height, 1)))))
            else:
                target_hw = max(24, int(bi.width * float(info.get("recommended_head_width_rel_body", 0.34))))
                target_hh = max(24, int(hi.height * (target_hw / max(hi.width, 1))))
            hi_r = hi.resize((target_hw, target_hh), Image.LANCZOS)
            pad_top = int(target_hh * 1.15)
            comp = Image.new("RGBA", (bi.width, bi.height + pad_top), (0, 0, 0, 0))
            comp.alpha_composite(bi, (0, pad_top))
            nuv = b_meta.get("neck_uv")
            nx_f = float(nuv[0]) if (isinstance(nuv, (list, tuple)) and len(nuv) == 2) else float(info.get("neck_x", 0.5))
            ny_f = float(nuv[1]) if (isinstance(nuv, (list, tuple)) and len(nuv) == 2) else float(info.get("neck_y", 0.03))
            nx = int(round(bi.width * nx_f))
            ny = pad_top + int(round(bi.height * ny_f))
            chin_anc = h_meta.get("anchor") or h_meta.get("chin_anchor") or detect_head_chin_anchor(hi)["chin_anchor"]
            dx = nx - int(round(target_hw * float(chin_anc[0])))
            dy = ny - int(round(target_hh * float(chin_anc[1])))
            if dx < comp.width and dy < comp.height and dx + hi_r.width > 0 and dy + hi_r.height > 0:
                comp.alpha_composite(hi_r, dest=(max(0, dx), max(0, dy)), source=(max(0, -dx), max(0, -dy)))
            _paste_fit(im_rigs, comp, (x0 + 10, y0 + 10, x0 + rw_c - 10, y0 + rh_c - 10))
        dr.text((x0 + 8, y0 + rh_c + 2), f"{b_sp[:14]} + {h_sp[:14]}", font=font_sm, fill=(240, 240, 240, 255))
    p2 = os.path.join(out_dir, "qc_02_rig_mounts.png")
    im_rigs.convert("RGB").save(p2)

    plate_files = sorted(
        p for ext in ("*.png", "*.jpg", "*.jpeg", "*.webp")
        for p in glob.glob(os.path.join(plates_dir, ext))
    )
    cols_p = min(3, max(1, len(plate_files)))
    rows_p = max(1, (len(plate_files) + cols_p - 1) // cols_p)
    pw_c, ph_c = 420, 260
    im_plates = Image.new("RGBA", (cols_p * pw_c + 20, rows_p * (ph_c + 34) + 52), (30, 32, 38, 255))
    dp = ImageDraw.Draw(im_plates)
    dp.text((14, 12), "QC 03: PHOTOREALISTIC DSLR PLATES & 4X WATERMARK AUDIT", font=font, fill=(255, 160, 140, 255))
    flagged_plates = []
    for i, pp in enumerate(plate_files):
        r, c = divmod(i, cols_p)
        x0, y0 = 10 + c * pw_c, 48 + r * (ph_c + 34)
        try:
            pi = Image.open(pp).convert("RGB")
            susp, score = _corner_watermark_suspicion(np.array(pi))
            if susp:
                flagged_plates.append({"plate": os.path.basename(pp), "corner_peak": score})
            _paste_fit(im_plates, pi.convert("RGBA"), (x0 + 6, y0 + 6, x0 + 230, y0 + ph_c - 6))
            cw_crop, ch_crop = max(40, int(pi.width * 0.14)), max(40, int(pi.height * 0.12))
            corner = pi.crop((pi.width - cw_crop, pi.height - ch_crop, pi.width, pi.height))
            _paste_fit(im_plates, corner.convert("RGBA"), (x0 + 236, y0 + 6, x0 + pw_c - 6, y0 + ph_c - 6))
            outline = (255, 70, 70, 255) if susp else (90, 200, 120, 255)
            dp.rectangle([x0 + 236, y0 + 6, x0 + pw_c - 6, y0 + ph_c - 6], outline=outline, width=3)
            dp.text((x0 + 8, y0 + ph_c + 2), f"{os.path.basename(pp)[:22]} [{'CHECK ' + str(score) if susp else 'OK'}]", font=font_sm, fill=outline)
        except Exception:
            pass
    p3 = os.path.join(out_dir, "qc_03_plates_watermarks.png")
    im_plates.convert("RGB").save(p3)

    sheet_dirs = sorted(glob.glob(os.path.join(assets_dir, "sheets", "*")))
    p4 = None
    if sheet_dirs:
        row_h, cell_w_s, max_cols_s = 220, 160, 8
        im_s = Image.new("RGBA", (max_cols_s * cell_w_s + 20, len(sheet_dirs) * (row_h + 30) + 52), (32, 34, 40, 255))
        ds = ImageDraw.Draw(im_s)
        ds.text((14, 12), "QC 04: FULL-BODY SPRITE_SHEET FOOT-BASELINE & CHROMA AUDIT", font=font, fill=(140, 210, 255, 255))
        for ri, sdir in enumerate(sheet_dirs):
            frames = sorted(glob.glob(os.path.join(sdir, "frame_*.png")))[:max_cols_s]
            y0 = 48 + ri * (row_h + 30)
            ds.text((12, y0), f"{os.path.basename(sdir)} ({len(frames)} shown)", font=font_sm, fill=(240, 240, 240, 255))
            base_line_y = y0 + row_h - 14
            ds.line([(10, base_line_y), (max_cols_s * cell_w_s, base_line_y)], fill=(60, 220, 120, 255), width=2)
            for ci, fp in enumerate(frames):
                x0 = 10 + ci * cell_w_s
                try:
                    _paste_fit(im_s, Image.open(fp).convert("RGBA"), (x0 + 4, y0 + 20, x0 + cell_w_s - 4, base_line_y))
                except Exception:
                    pass
        p4 = os.path.join(out_dir, "qc_04_sprite_sheets.png")
        im_s.convert("RGB").save(p4)

    # 5. qc_05_keyed_cutouts.png — single keyed characters/animals/props/W2H hands on dark checkerboard
    p5 = None
    head_path_set = {os.path.abspath(h[1]) for h in head_files}
    body_path_set = {os.path.abspath(b[1]) for b in unique_bodies}
    cutout_entries = []
    for sid, sp in (bp.get("assets", {}).get("sprites") or {}).items():
        if sp.get("type") == "sprite_sheet":
            continue
        sp_path = sp.get("path")
        if not sp_path:
            continue
        fp = sp_path if os.path.isabs(sp_path) else os.path.join(assets_dir, sp_path)
        if not os.path.exists(fp):
            continue
        if os.path.abspath(fp) in head_path_set or os.path.abspath(fp) in body_path_set:
            continue
        cutout_entries.append((sid, fp))
    if cutout_entries:
        cols_k = min(4, len(cutout_entries))
        rows_k = int(math.ceil(len(cutout_entries) / float(cols_k)))
        cw_k, ch_k = 360, 380
        im_k = Image.new("RGBA", (cols_k * cw_k, rows_k * ch_k), (32, 34, 38, 255))
        dk = ImageDraw.Draw(im_k)
        fk = _load_font(16)
        # Checkerboard background so magenta holes and cropped edges pop clearly
        sq = 24
        for yy in range(0, rows_k * ch_k, sq):
            for xx in range(0, cols_k * cw_k, sq):
                if ((xx // sq) + (yy // sq)) % 2 == 0:
                    dk.rectangle([xx, yy, xx + sq - 1, yy + sq - 1], fill=(46, 48, 54, 255))
        for idx_k, (sid, fp) in enumerate(cutout_entries):
            rk, ck = divmod(idx_k, cols_k)
            x0, y0 = ck * cw_k, rk * ch_k
            dk.rectangle([x0, y0, x0 + cw_k - 1, y0 + ch_k - 1], outline=(100, 105, 115, 255), width=2)
            tag = sid
            try:
                cb = detect_cropped_bottom(fp)
                if cb.get("is_cropped_bottom"):
                    tag += " [CROP_BOT]"
                _paste_fit(im_k, Image.open(fp).convert("RGBA"), (x0 + 10, y0 + 30, x0 + cw_k - 10, y0 + ch_k - 10))
            except Exception:
                pass
            dk.rectangle([x0 + 2, y0 + 2, x0 + cw_k - 3, y0 + 26], fill=(18, 20, 24, 230))
            dk.text((x0 + 8, y0 + 6), tag[:36], fill=(240, 240, 245, 255), font=fk)
        p5 = os.path.join(out_dir, "qc_05_keyed_cutouts.png")
        im_k.convert("RGB").save(p5)

    report = {
        "qc_00_collar_grid": p0,
        "qc_01_heads_grid": p1,
        "qc_02_rig_mounts": p2,
        "qc_03_plates_watermarks": p3,
        "qc_04_sprite_sheets": p4,
        "qc_05_keyed_cutouts": p5,
        "bodies_count": len(unique_bodies),
        "heads_count": len(head_files),
        "rigs_count": len(rig_pairs),
        "plates_count": len(plate_files),
        "sprite_sheets_count": len(sheet_dirs),
        "watermark_flagged_plates": flagged_plates,
    }
    with open(os.path.join(out_dir, "qc_report.json"), "w", encoding="utf-8") as rf:
        json.dump(report, rf, indent=2)
    return report


def main():
    ap = argparse.ArgumentParser(description="Stage 7.5 Sheet Slicer, Collar Grid Calibrator & QC Sheet Builder.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sg = sub.add_parser("slice-grid", help="Slice a cols x rows #FF00FF head expression sheet into normalized PNGs.")
    sg.add_argument("input", help="Path to raw #FF00FF expression sheet PNG")
    sg.add_argument("out_dir", help="Output directory (e.g., assets/keyed)")
    sg.add_argument("--prefix", required=True, help="Character ID prefix (e.g., protagonist)")
    sg.add_argument("--cols", type=int, default=4)
    sg.add_argument("--rows", type=int, default=4)
    sg.add_argument("--names", default=None, help="Comma-separated expression names (defaults to 16-state library)")
    sg.add_argument("--target-w", type=int, default=512, help="Normalized output head width in pixels")
    sg.add_argument("--trim-bottom", type=float, default=0.0, help="Optional bottom fraction to trim stray collars")

    sa = sub.add_parser("slice-action-sheet", help="Slice a 3x3 or 4x3 full-body Google Flow sprite sheet.")
    sa.add_argument("input", help="Path to raw #FF00FF sprite sheet image")
    sa.add_argument("out_dir", help="Output directory for frame_XX.png + sheet_meta.json")
    sa.add_argument("--cols", type=int, default=4)
    sa.add_argument("--rows", type=int, default=3)
    sa.add_argument("--skip", default="", help="Comma-separated 0-based cell indices to skip (e.g. 11)")
    sa.add_argument("--mode", choices=["full_body", "head_grid"], default="full_body")
    sa.add_argument("--flip-x", action="store_true", help="Mirror sprites horizontally")

    dn = sub.add_parser("detect-neck", help="Role-scoped calibration of collar seeds, chin anchors, cropped-bottom & phone screen boxes.")
    dn.add_argument("keyed_dir", help="Directory containing keyed body/head/hand PNGs")
    dn.add_argument("--out", required=True, help="Output neck_anchors.json path")
    dn.add_argument("--blueprint", default=None, help="Optional scene_blueprint.json for exact role scoping")

    cg = sub.add_parser("collar-grid", help="Build qc_00_collar_grid.png directly from a keyed body directory.")
    cg.add_argument("keyed_dir", help="Directory containing keyed body PNGs")
    cg.add_argument("--neck-anchors", default=None, help="Optional neck_anchors.json to overlay")
    cg.add_argument("--out", required=True, help="Output PNG path (e.g. qc_sheets/qc_00_collar_grid.png)")

    bs = sub.add_parser("build-sheets", help="Build Stage 7.5 PNG cross-verification sheets.")
    bs.add_argument("blueprint", help="Path to scene_blueprint.json")
    bs.add_argument("--assets-dir", required=True, help="Project assets/ directory")
    bs.add_argument("--neck-anchors", default=None, help="Optional neck_anchors.json from detect-neck / Vision pinning")
    bs.add_argument("--out-dir", required=True, help="Output directory for qc_00..04 PNG sheets")

    args = ap.parse_args()
    if args.cmd == "slice-grid":
        names = [n.strip() for n in args.names.split(",")] if args.names else None
        res = slice_grid_sheet(args.input, args.out_dir, args.prefix, args.cols, args.rows, names, args.target_w, args.trim_bottom)
        print(json.dumps(res, indent=2))
    elif args.cmd == "slice-action-sheet":
        skip = [int(x.strip()) for x in args.skip.split(",") if x.strip()]
        res = slice_action_sheet(args.input, args.out_dir, args.cols, args.rows, skip_cells=skip, mode=args.mode, flip_x=args.flip_x)
        print(json.dumps(res, indent=2))
    elif args.cmd == "detect-neck":
        bp_bodies, bp_heads, bp_phones = set(), set(), set()
        if args.blueprint and os.path.isfile(args.blueprint):
            bp = json.loads(open(args.blueprint, "r", encoding="utf-8").read())
            for sc in bp.get("scenes", []):
                sc_cards = sc.get("cards") or []
                is_split_sc = isinstance(sc.get("split_screen"), dict)
                for _, panel in iter_scene_panels(sc, sc.get("id", "scene")):
                    p_acts = panel.get("actors") or []
                    by_id = {a.get("id"): a for a in p_acts if isinstance(a, dict) and a.get("id")}
                    cards_to_scan = list(panel.get("cards") or []) + (list(sc_cards) if is_split_sc else [])
                    for c in cards_to_scan:
                        if isinstance(c, dict) and c.get("kind") == "phone_ui":
                            tid = c.get("fit_to_actor") or ((c.get("attach_to") or {}).get("id") if isinstance(c.get("attach_to"), dict) else None)
                            if tid and tid in by_id and by_id[tid].get("sprite"):
                                bp_phones.add(by_id[tid]["sprite"])
                    for a in p_acts:
                        if not isinstance(a, dict):
                            continue
                        sids = ([a["sprite"]] if a.get("sprite") else []) + [
                            po["sprite"] for po in (a.get("poses") or []) if isinstance(po, dict) and po.get("sprite")
                        ]
                        if a.get("role") == "character" and a.get("class") != "SPRITE_SHEET":
                            bp_bodies.update(sids)
                        elif a.get("role") == "character_head" or (isinstance(a.get("attach_to"), dict) and a["attach_to"].get("use_neck_uv")):
                            bp_heads.update(sids)
        has_bp_roles = bool(bp_bodies or bp_heads or bp_phones)
        out = {}
        for p in sorted(glob.glob(os.path.join(args.keyed_dir, "*.png"))):
            stem = Path(p).stem
            low = stem.lower()
            is_head = (stem in bp_heads) if has_bp_roles else any(low.endswith("_" + st) for st in EXPRESSION_STATES_16)
            is_phone = (stem in bp_phones) if has_bp_roles else ("phone_hand" in low or "hand_phone" in low or "w2h" in low)
            is_body = (stem in bp_bodies) if has_bp_roles else (not is_head and not low.startswith(("prop_", "occ_", "bg_")))
            entry = {"file": os.path.basename(p)}
            if is_body:
                entry.update(detect_neck_anchor(p))
            if is_head:
                entry.update(detect_head_chin_anchor(p))
            if is_phone:
                sb = detect_phone_screen_box(p)
                if sb is not None:
                    entry["screen_box"] = sb
            if len(entry) > 1:
                out[stem] = entry
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(out, f, indent=2)
        print(f"Calibrated {len(out)} role-scoped sprites -> {args.out}")
    elif args.cmd == "collar-grid":
        anchors = json.loads(open(args.neck_anchors, "r", encoding="utf-8").read()) if (args.neck_anchors and os.path.isfile(args.neck_anchors)) else {}
        entries = []
        for p in sorted(glob.glob(os.path.join(args.keyed_dir, "*.png"))):
            stem = Path(p).stem
            entries.append((stem, p, anchors.get(stem) or detect_neck_anchor(p)))
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        build_collar_grid_sheet(entries, args.out)
        print(f"Collar grid ({len(entries)} sprites) -> {args.out}")
    elif args.cmd == "build-sheets":
        rep = build_qc_sheets(args.blueprint, args.assets_dir, args.out_dir, args.neck_anchors)
        print(json.dumps(rep, indent=2))


if __name__ == "__main__":
    main()
