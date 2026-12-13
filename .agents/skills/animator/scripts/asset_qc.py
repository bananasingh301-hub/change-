#!/usr/bin/env python3
"""
asset_qc.py - Stage 7.5 PNG Sheet Slicer, OpenCV Neck-Rig Calibrator & Cross-Verification Sheet Builder.

Eliminates inconsistent faces, double-collar seams, stiff T-pose bodies, and surviving watermarks
BEFORE Stage 8 renders a single frame.

Subcommands:
  1. slice-grid   : Slices a 2x2 or 3x2 #FF00FF character expression PNG sheet into width-normalized
                    straight RGBA head sprites (optional bottom-collar trim).
  2. detect-neck  : Scans keyed waist-up/thigh-up photo body PNGs with OpenCV to compute exact
                    collar center (neck_x, neck_y), shoulder width, and ideal Layer 2 head scale.
  3. build-sheets : Generates 3 mandatory PNG cross-verification sheets for asset-qc-director:
                      - qc_01_heads_grid.png        (all character heads grouped side-by-side)
                      - qc_02_rig_mounts.png        (every photo body with mounted 2D head preview)
                      - qc_03_plates_watermarks.png (every plate + 4x zoomed bottom-right corner crop)

Zero extra dependencies (OpenCV, NumPy, PIL, chroma).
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

from chroma import key_magenta, read_rgb


def _load_font(px: int = 18):
    for cand in (
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/segoeui.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ):
        if os.path.isfile(cand):
            try:
                return ImageFont.truetype(cand, px)
            except OSError:
                pass
    return ImageFont.load_default()


def slice_grid_sheet(
    in_path: str,
    out_dir: str,
    prefix: str,
    cols: int = 2,
    rows: int = 2,
    names: list[str] | None = None,
    target_w: int = 512,
    trim_bottom_frac: float = 0.0,
) -> list[dict]:
    """Slice a cols x rows #FF00FF expression sheet into uniform-scale tight-cropped RGBA heads."""
    rgb = read_rgb(in_path)
    h, w = rgb.shape[:2]
    cw = w // cols
    ch = h // rows
    os.makedirs(out_dir, exist_ok=True)

    results = []
    idx = 0
    for r in range(rows):
        for c in range(cols):
            y0, y1 = r * ch, (r + 1) * ch if r < rows - 1 else h
            x0, x1 = c * cw, (c + 1) * cw if c < cols - 1 else w
            cell = rgb[y0:y1, x0:x1]
            try:
                rgba = key_magenta(cell, crop=True, pad=2)
            except ValueError:
                idx += 1
                continue
            if rgba.size == 0 or rgba.shape[0] < 8 or rgba.shape[1] < 8:
                idx += 1
                continue

            if 0.0 < trim_bottom_frac < 0.35:
                cut_h = max(8, int(round(rgba.shape[0] * (1.0 - trim_bottom_frac))))
                rgba = rgba[:cut_h, :, :]

            # Normalize width so all expressions of the same character render at identical head size
            sh, sw = rgba.shape[:2]
            if target_w > 0 and sw != target_w:
                new_h = max(8, int(round(sh * (target_w / float(sw)))))
                rgba = cv2.resize(rgba, (target_w, new_h), interpolation=cv2.INTER_AREA if sw > target_w else cv2.INTER_CUBIC)

            expr = names[idx] if (names and idx < len(names)) else f"expr_{idx:02d}"
            out_name = f"{prefix}_{expr}.png"
            out_path = os.path.join(out_dir, out_name)
            Image.fromarray(rgba, "RGBA").save(out_path)
            results.append({
                "id": f"{prefix}_{expr}",
                "expression": expr,
                "path": out_path,
                "size": [int(rgba.shape[1]), int(rgba.shape[0])],
            })
            idx += 1
    return results


def detect_neck_anchor(rgba_path) -> dict:
    """Detect exact collar center (neck_x, neck_y) and shoulder width on a keyed photo body PNG or RGBA array."""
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
        return {"neck_x": 0.5, "neck_y": 0.05, "shoulder_w_frac": 0.7, "recommended_head_width_rel_body": 0.28}

    top_y = int(ys.min())
    bot_y = int(ys.max())
    body_h = max(1, bot_y - top_y)

    # Compute torso horizontal center from mid-torso (25%-55% height) so raised hands/props cannot hijack collar detection
    torso_y0 = min(h - 1, top_y + int(body_h * 0.25))
    torso_y1 = min(h, top_y + max(torso_y0 - top_y + 6, int(body_h * 0.55)))
    _, torso_xs = np.where(alpha[torso_y0:torso_y1, :])
    torso_cx = float(np.median(torso_xs)) if len(torso_xs) else w * 0.5
    torso_w = float(np.percentile(torso_xs, 92) - np.percentile(torso_xs, 8)) if len(torso_xs) >= 10 else w * 0.55

    # Scan central 26% column around torso_cx to locate true collar top (ignoring raised arms/hats/props off-center)
    col_half = max(6, int(torso_w * 0.13))
    cx0 = max(0, int(torso_cx) - col_half)
    cx1 = min(w, int(torso_cx) + col_half + 1)
    center_ys, center_xs = np.where(alpha[:, cx0:cx1])
    if len(center_ys) >= 4:
        collar_top = int(center_ys.min())
        band_end = min(h, collar_top + max(6, int(body_h * 0.06)))
        _, c_top_xs = np.where(alpha[collar_top:band_end, cx0:cx1])
        neck_x_px = float(cx0 + np.median(c_top_xs)) if len(c_top_xs) else torso_cx
        neck_y_px = float(collar_top + max(2, int(body_h * 0.025)))
    else:
        band_top_end = min(h, top_y + max(6, int(body_h * 0.06)))
        _, top_xs = np.where(alpha[top_y:band_top_end, :])
        neck_x_px = float(np.median(top_xs)) if len(top_xs) else w * 0.5
        neck_y_px = float(top_y + max(2, int(body_h * 0.02)))

    # Measure shoulder span around 12%-24% down from top_y
    sh_y0 = min(h - 1, top_y + int(body_h * 0.12))
    sh_y1 = min(h, top_y + max(sh_y0 - top_y + 4, int(body_h * 0.24)))
    sh_band = alpha[sh_y0:sh_y1, :]
    _, sh_xs = np.where(sh_band)
    if len(sh_xs) >= 4:
        shoulder_w_px = float(np.percentile(sh_xs, 97) - np.percentile(sh_xs, 3))
    else:
        shoulder_w_px = float(w * 0.72)

    shoulder_w_frac = max(0.25, min(1.0, shoulder_w_px / float(max(w, 1))))
    # CuriousMotions ratio: cartoon head width ~ 0.36-0.44x shoulder width
    head_w_rel_body = round(shoulder_w_frac * 0.40, 3)

    return {
        "file": fname,
        "size": [int(w), int(h)],
        "neck_x": round(neck_x_px / float(max(w, 1)), 4),
        "neck_y": round(neck_y_px / float(max(h, 1)), 4),
        "shoulder_w_frac": round(shoulder_w_frac, 4),
        "recommended_head_width_rel_body": head_w_rel_body,
    }


def _corner_watermark_suspicion(rgb: np.ndarray) -> tuple[bool, float]:
    """Quick heuristic check on bottom-right 10%x8% corner for residual star/AI-badge spikes."""
    h, w = rgb.shape[:2]
    roi = rgb[int(h * 0.90):h, int(w * 0.88):w]
    if roi.size == 0:
        return False, 0.0
    gray = roi.mean(axis=2).astype(np.float32)
    med = cv2.medianBlur(np.clip(gray, 0, 255).astype(np.uint8), 15).astype(np.float32)
    diff = np.abs(gray - med)
    peak = float(np.percentile(diff, 99.5))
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


def build_qc_sheets(blueprint_path: str, assets_dir: str, out_dir: str, neck_anchors_path: str | None = None) -> dict:
    """Build the 3 mandatory Stage 7.5 PNG verification sheets."""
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

    # 1. qc_01_heads_grid.png — Collect all character_head sprites from blueprint + keyed fallback
    bp_head_paths = []
    seen_hp = set()
    for sc in bp.get("scenes", []):
        for a in sc.get("actors", []):
            if a.get("role") == "character_head" or (isinstance(a.get("attach_to"), dict) and "head" in str(a.get("id", "")).lower()):
                sids = []
                if a.get("sprite"):
                    sids.append(a["sprite"])
                for po in a.get("poses") or []:
                    if po.get("sprite"):
                        sids.append(po["sprite"])
                for sid_h in sids:
                    hp = _resolve_sprite_path(sid_h)
                    if os.path.isfile(hp) and hp not in seen_hp:
                        seen_hp.add(hp)
                        bp_head_paths.append(hp)
    head_files = sorted(bp_head_paths)
    if not head_files:
        head_files = sorted(
            p for p in glob.glob(os.path.join(keyed_dir, "*.png"))
            if not os.path.basename(p).lower().startswith(("body_", "prop_", "occ_", "bg_"))
        )[:36]

    cols_h = min(6, max(1, len(head_files)))
    rows_h = max(1, (len(head_files) + cols_h - 1) // cols_h)
    cell_s = 240
    im_heads = Image.new("RGBA", (cols_h * cell_s + 20, rows_h * (cell_s + 32) + 52), (38, 40, 46, 255))
    dh = ImageDraw.Draw(im_heads)
    dh.text((14, 12), "QC 01: CHARACTER HEADS CONSISTENCY & CHIN-UP COLLAR CHECK", font=font, fill=(255, 220, 100, 255))
    for i, hp in enumerate(head_files):
        r, c = divmod(i, cols_h)
        x0, y0 = 10 + c * cell_s, 48 + r * (cell_s + 32)
        dh.rectangle([x0 + 4, y0 + 4, x0 + cell_s - 4, y0 + cell_s - 4], fill=(225, 228, 232, 255), outline=(80, 84, 92, 255), width=2)
        try:
            hi = Image.open(hp).convert("RGBA")
            _paste_fit(im_heads, hi, (x0 + 12, y0 + 12, x0 + cell_s - 12, y0 + cell_s - 12))
        except Exception:
            pass
        dh.text((x0 + 8, y0 + cell_s + 2), os.path.basename(hp)[:26], font=font_sm, fill=(240, 240, 240, 255))
    p1 = os.path.join(out_dir, "qc_01_heads_grid.png")
    im_heads.convert("RGB").save(p1)

    # 2. qc_02_rig_mounts.png — Preview every body + attached head from blueprint
    rig_pairs = []
    seen_pairs = set()
    for sc in bp.get("scenes", []):
        by_id = {a.get("id"): a for a in sc.get("actors", []) if isinstance(a, dict) and a.get("id")}
        for a in sc.get("actors", []):
            att = a.get("attach_to")
            if isinstance(att, dict) and att.get("id") in by_id:
                parent = by_id[att["id"]]
                b_sp = parent.get("sprite") or ((parent.get("poses") or [{}])[0].get("sprite"))
                h_sp = a.get("sprite") or ((a.get("poses") or [{}])[0].get("sprite"))
                if b_sp and h_sp and (b_sp, h_sp) not in seen_pairs:
                    seen_pairs.add((b_sp, h_sp))
                    rig_pairs.append((b_sp, h_sp))

    cols_r = min(4, max(1, len(rig_pairs)))
    rows_r = max(1, (len(rig_pairs) + cols_r - 1) // cols_r)
    rw_c, rh_c = 300, 380
    im_rigs = Image.new("RGBA", (cols_r * rw_c + 20, rows_r * (rh_c + 34) + 52), (34, 36, 42, 255))
    dr = ImageDraw.Draw(im_rigs)
    dr.text((14, 12), "QC 02: NECK SEAM, HEAD-TO-SHOULDER RATIO & GESTURE CHECK", font=font, fill=(130, 230, 170, 255))
    for i, (b_sp, h_sp) in enumerate(rig_pairs):
        r, c = divmod(i, cols_r)
        x0, y0 = 10 + c * rw_c, 48 + r * (rh_c + 34)
        dr.rectangle([x0 + 4, y0 + 4, x0 + rw_c - 4, y0 + rh_c - 4], fill=(215, 222, 230, 255), outline=(80, 84, 92, 255), width=2)
        bp_png = _resolve_sprite_path(b_sp)
        hp_png = _resolve_sprite_path(h_sp)
        if os.path.isfile(bp_png) and os.path.isfile(hp_png):
            bi = Image.open(bp_png).convert("RGBA")
            hi = Image.open(hp_png).convert("RGBA")
            b_meta = sprites_meta.get(b_sp) or {}
            h_meta = sprites_meta.get(h_sp) or {}
            info = anchors.get(b_sp) or detect_neck_anchor(bp_png)
            b_wh = float(b_meta.get("world_h") or 0.40)
            h_wh = float(h_meta.get("world_h") or 0.0)
            if h_wh > 0.0:
                target_hh = max(24, int(round(bi.height * (h_wh / max(b_wh, 0.05)))))
                target_hw = max(24, int(round(hi.width * (target_hh / max(hi.height, 1)))))
            else:
                target_hw = max(24, int(bi.width * float(info.get("recommended_head_width_rel_body", 0.36))))
                target_hh = max(24, int(hi.height * (target_hw / max(hi.width, 1))))
            hi_r = hi.resize((target_hw, target_hh), Image.LANCZOS)
            pad_top = int(target_hh * 1.10)
            comp = Image.new("RGBA", (bi.width, bi.height + pad_top), (0, 0, 0, 0))
            comp.alpha_composite(bi, (0, pad_top))
            nuv = b_meta.get("neck_uv")
            nx_f = float(nuv[0]) if (isinstance(nuv, (list, tuple)) and len(nuv) == 2) else float(info.get("neck_x", 0.5))
            ny_f = float(nuv[1]) if (isinstance(nuv, (list, tuple)) and len(nuv) == 2) else float(info.get("neck_y", 0.04))
            nx = int(bi.width * nx_f)
            neck_pad_px = int(round(bi.height * 0.095))
            ny = pad_top + int(bi.height * ny_f) + neck_pad_px
            h_anc_y = float((h_meta.get("anchor") or [0.5, 0.90])[1])
            dx = nx - target_hw // 2
            dy = ny - int(target_hh * h_anc_y)
            if dx < comp.width and dy < comp.height and dx + hi_r.width > 0 and dy + hi_r.height > 0:
                comp.alpha_composite(hi_r, dest=(max(0, dx), max(0, dy)), source=(max(0, -dx), max(0, -dy)))
            _paste_fit(im_rigs, comp, (x0 + 10, y0 + 10, x0 + rw_c - 10, y0 + rh_c - 10))
        dr.text((x0 + 8, y0 + rh_c + 2), f"{b_sp[:14]} + {h_sp[:14]}", font=font_sm, fill=(240, 240, 240, 255))
    p2 = os.path.join(out_dir, "qc_02_rig_mounts.png")
    im_rigs.convert("RGB").save(p2)

    # 3. qc_03_plates_watermarks.png — Every plate + 4x zoomed bottom-right corner crop
    plate_files = sorted(
        p for ext in ("*.png", "*.jpg", "*.jpeg", "*.webp")
        for p in glob.glob(os.path.join(plates_dir, ext))
    )
    cols_p = min(3, max(1, len(plate_files)))
    rows_p = max(1, (len(plate_files) + cols_p - 1) // cols_p)
    pw_c, ph_c = 420, 260
    im_plates = Image.new("RGBA", (cols_p * pw_c + 20, rows_p * (ph_c + 34) + 52), (30, 32, 38, 255))
    dp = ImageDraw.Draw(im_plates)
    dp.text((14, 12), "QC 03: EDITORIAL PLATES & 4X BOTTOM-RIGHT WATERMARK CORNER AUDIT", font=font, fill=(255, 160, 140, 255))
    flagged_plates = []
    for i, pp in enumerate(plate_files):
        r, c = divmod(i, cols_p)
        x0, y0 = 10 + c * pw_c, 48 + r * (ph_c + 34)
        try:
            pi = Image.open(pp).convert("RGB")
            rgb_arr = np.array(pi)
            susp, score = _corner_watermark_suspicion(rgb_arr)
            if susp:
                flagged_plates.append({"plate": os.path.basename(pp), "corner_peak": score})
            # Left: full plate; Right: 4x zoomed bottom-right corner
            _paste_fit(im_plates, pi.convert("RGBA"), (x0 + 6, y0 + 6, x0 + 230, y0 + ph_c - 6))
            cw_crop = max(40, int(pi.width * 0.14))
            ch_crop = max(40, int(pi.height * 0.12))
            corner = pi.crop((pi.width - cw_crop, pi.height - ch_crop, pi.width, pi.height))
            _paste_fit(im_plates, corner.convert("RGBA"), (x0 + 236, y0 + 6, x0 + pw_c - 6, y0 + ph_c - 6))
            outline = (255, 70, 70, 255) if susp else (90, 200, 120, 255)
            dp.rectangle([x0 + 236, y0 + 6, x0 + pw_c - 6, y0 + ph_c - 6], outline=outline, width=3)
            tag = f"{os.path.basename(pp)[:22]} [{'CHECK ' + str(score) if susp else 'OK'}]"
            dp.text((x0 + 8, y0 + ph_c + 2), tag, font=font_sm, fill=outline)
        except Exception:
            pass
    p3 = os.path.join(out_dir, "qc_03_plates_watermarks.png")
    im_plates.convert("RGB").save(p3)

    report = {
        "qc_01_heads_grid": p1,
        "qc_02_rig_mounts": p2,
        "qc_03_plates_watermarks": p3,
        "heads_count": len(head_files),
        "rigs_count": len(rig_pairs),
        "plates_count": len(plate_files),
        "watermark_flagged_plates": flagged_plates,
    }
    with open(os.path.join(out_dir, "qc_report.json"), "w", encoding="utf-8") as rf:
        json.dump(report, rf, indent=2)
    return report


def main():
    ap = argparse.ArgumentParser(description="Stage 7.5 PNG Sheet Slicer, Neck Calibrator & QC Sheet Builder.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sg = sub.add_parser("slice-grid", help="Slice a cols x rows #FF00FF head expression sheet into normalized PNGs.")
    sg.add_argument("input", help="Path to raw #FF00FF expression sheet PNG")
    sg.add_argument("out_dir", help="Output directory (e.g., assets/keyed)")
    sg.add_argument("--prefix", required=True, help="Character ID prefix (e.g., protagonist)")
    sg.add_argument("--cols", type=int, default=2)
    sg.add_argument("--rows", type=int, default=2)
    sg.add_argument("--names", default=None, help="Comma-separated expression names (e.g., neutral,shock,angry,happy)")
    sg.add_argument("--target-w", type=int, default=512, help="Normalized output head width in pixels")
    sg.add_argument("--trim-bottom", type=float, default=0.0, help="Optional bottom fraction to trim stray collars (0.0-0.25)")

    dn = sub.add_parser("detect-neck", help="Detect collar anchors and shoulder widths on keyed photo body PNGs.")
    dn.add_argument("keyed_dir", help="Directory containing keyed body PNGs")
    dn.add_argument("--out", required=True, help="Output neck_anchors.json path")

    bs = sub.add_parser("build-sheets", help="Build the 3 mandatory Stage 7.5 PNG cross-verification sheets.")
    bs.add_argument("blueprint", help="Path to scene_blueprint.json")
    bs.add_argument("--assets-dir", required=True, help="Project assets/ directory")
    bs.add_argument("--neck-anchors", default=None, help="Optional neck_anchors.json from detect-neck")
    bs.add_argument("--out-dir", required=True, help="Output directory for qc_01/qc_02/qc_03 PNG sheets")

    args = ap.parse_args()
    if args.cmd == "slice-grid":
        names = [n.strip() for n in args.names.split(",")] if args.names else None
        res = slice_grid_sheet(args.input, args.out_dir, args.prefix, args.cols, args.rows, names, args.target_w, args.trim_bottom)
        print(json.dumps(res, indent=2))
    elif args.cmd == "detect-neck":
        out = {}
        for p in sorted(glob.glob(os.path.join(args.keyed_dir, "*.png"))):
            stem = Path(p).stem
            out[stem] = detect_neck_anchor(p)
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(out, f, indent=2)
        print(f"Calibrated {len(out)} sprites -> {args.out}")
    elif args.cmd == "build-sheets":
        rep = build_qc_sheets(args.blueprint, args.assets_dir, args.out_dir, args.neck_anchors)
        print(json.dumps(rep, indent=2))


if __name__ == "__main__":
    main()
