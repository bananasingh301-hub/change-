#!/usr/bin/env python3
"""
spatial_engine.py - Deterministic zero-token spatial layout solver for scene_blueprint.json.

Reads scene_blueprint.json + actual plate/sprite PNGs and computes:
  - Plate ground_y via horizontal gradient/line detection restricted to the foreground ground band.
  - Low-clutter open-space coordinates via Canny + Gaussian saliency maps.
  - Semantic slot resolution ('left_third', 'center', 'right_third', 'far_left', 'far_right', 'top_center').
  - Automatic bounding-box collision resolution between narrator, characters, and props
    (respecting explicit physical-contact 'interact_with' and 'attach_to' targets).
  - Auto-anchor calibration (feet, hinge_left, hinge_right, center) + universal frame-boundary clamping.

Usage:
  python .agents/skills/animator/scripts/spatial_engine.py projects/<slug>/scene_blueprint.json \
         --assets-dir projects/<slug>/assets --out projects/<slug>/spatial_seed.json
"""
import argparse
import json
import os
import sys
import cv2
import numpy as np

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from chroma import read_rgb, read_unchanged

SLOT_X = {
    "far_left": 0.16,
    "left_third": 0.28,
    "center_left": 0.38,
    "center": 0.50,
    "center_right": 0.62,
    "right_third": 0.72,
    "far_right": 0.84,
}


def detect_ground_y(plate_rgb: np.ndarray, default_y: float = 0.80, portrait: bool = False) -> float:
    """Detect dominant horizontal foreground ground line (restricted to lower floor band so hills/horizons never float actors)."""
    h, w = plate_rgb.shape[:2]
    gray = cv2.cvtColor(plate_rgb, cv2.COLOR_RGB2GRAY)
    y_lo_frac = 0.70 if portrait else 0.74
    y_hi_frac = 0.88 if portrait else 0.90
    y_lo, y_hi = int(h * y_lo_frac), int(h * y_hi_frac)
    if y_hi <= y_lo:
        return default_y
    band = gray[y_lo:y_hi, :]
    gy = np.abs(cv2.Sobel(band, cv2.CV_32F, 0, 1, ksize=3))
    row_energy = gy.mean(axis=1)
    if row_energy.max() < 6.0:
        return default_y
    best_row = int(np.argmax(row_energy))
    detected = float(y_lo + best_row) / h
    return round(min(y_hi_frac, max(y_lo_frac, detected)), 3)


def open_space_point(plate_rgb: np.ndarray, x_range=(0.18, 0.82), y_range=(0.25, 0.78)) -> tuple[float, float]:
    """Find the lowest-clutter (wx, wy) inside the requested normalized region using edge saliency."""
    h, w = plate_rgb.shape[:2]
    small = cv2.resize(plate_rgb, (320, max(16, int(320 * h / max(w, 1)))), interpolation=cv2.INTER_AREA)
    sh, sw = small.shape[:2]
    edges = cv2.Canny(cv2.cvtColor(small, cv2.COLOR_RGB2GRAY), 60, 140).astype(np.float32)
    density = cv2.GaussianBlur(edges, (31, 31), 0)

    x0, x1 = max(0, int(x_range[0] * sw)), min(sw, int(x_range[1] * sw))
    y0, y1 = max(0, int(y_range[0] * sh)), min(sh, int(y_range[1] * sh))
    if x1 <= x0 or y1 <= y0:
        return (0.5 * (x_range[0] + x_range[1]), 0.5 * (y_range[0] + y_range[1]))
    sub = density[y0:y1, x0:x1]
    iy, ix = np.unravel_index(int(np.argmin(sub)), sub.shape)
    return round((x0 + ix) / sw, 3), round((y0 + iy) / sh, 3)


def measure_sprite_meta(path: str, hinge_edge: str | None = None, is_center: bool = False) -> dict:
    """Measure aspect ratio and anchor from actual sprite file."""
    anchor = [0.5, 0.5] if is_center else [0.5, 1.0]
    if hinge_edge == "left":
        anchor = [0.0, 0.5]
    elif hinge_edge == "right":
        anchor = [1.0, 0.5]
    elif hinge_edge == "bottom":
        anchor = [0.5, 1.0]
    elif hinge_edge == "top":
        anchor = [0.5, 0.0]

    aspect = 0.65
    if path and os.path.exists(path):
        im = read_unchanged(path)
        if im is not None:
            h, w = im.shape[:2]
            aspect = round(w / max(h, 1), 3)
    return {"aspect": aspect, "anchor": anchor}


def solve_scene(scene: dict, assets_dir: str, portrait: bool = True, neck_anchors: dict | None = None, canvas_w: int = 1080, canvas_h: int = 1920) -> dict:
    plate_ref = scene.get("plate", "")
    plate_id = plate_ref if isinstance(plate_ref, str) else ""
    plate_path = os.path.join(assets_dir, "plates", f"{plate_id}.png") if plate_id else ""
    default_gy = 0.78 if portrait else 0.82
    if plate_path and os.path.exists(plate_path):
        plate_rgb = read_rgb(plate_path)
        ground_y = detect_ground_y(plate_rgb, default_y=default_gy, portrait=portrait)
    else:
        plate_rgb = None
        ground_y = default_gy

    narr = scene.get("narrator") or {}
    narr_present = bool(narr.get("present"))
    narr_slot = narr.get("slot", "left_third" if not portrait else "far_left")
    narr_wx = narr.get("wx", SLOT_X.get(narr_slot, 0.22))
    narr_wy = narr.get("wy", 0.84 if portrait else 0.94)

    aspect_ratio_wh = float(canvas_h) / max(float(canvas_w), 1.0)
    narr_half_w = 0.5 * 0.38 * 0.65 * aspect_ratio_wh
    placed = [(narr_wx, narr_half_w)] if narr_present else []
    solved_by_id: dict[str, dict] = {}
    actors_out = []
    for idx, a in enumerate(scene.get("actors", [])):
        role = a.get("role", "prop")
        slot = a.get("slot")
        airborne = bool(a.get("airborne", False))
        hinge = a.get("hinge_edge")
        interact = a.get("interact_with") if isinstance(a.get("interact_with"), dict) else None
        interact_target = solved_by_id.get(interact.get("target")) if interact else None

        spr_name = (
            a.get("sprite")
            or ((a.get("poses") or [{}])[0].get("sprite"))
            or ((a.get("walk_sprites") or [""])[0])
            or ""
        )
        spr_path = os.path.join(assets_dir, "keyed", f"{spr_name}.png")
        if not os.path.exists(spr_path):
            spr_path = os.path.join(assets_dir, "sprites", f"{spr_name}.png")
        smeta = measure_sprite_meta(
            spr_path,
            hinge_edge=hinge,
            is_center=(
                airborne
                or (interact_target is not None)
                or a.get("motion") == "ROTATE_CENTER"
                or a.get("class") == "ROTATE_CENTER"
            ),
        )
        framing = a.get("framing")
        default_wh = 0.40 if framing == "waist_up" else (0.44 if framing == "thigh_up" else 0.34)
        world_h_val = float(a.get("world_h", default_wh))
        scale_val = float(a.get("scale", 1.0))
        est_wh = world_h_val * scale_val
        half_w = min(0.45, max(0.06, 0.5 * est_wh * smeta["aspect"] * aspect_ratio_wh))

        if "wx" in a:
            wx = float(a["wx"])
        elif interact_target is not None:
            rel = str(interact.get("relation", "facing_contact"))
            off = interact.get("offset")
            if isinstance(off, (list, tuple)) and len(off) == 2:
                wx = interact_target["wx"] + float(off[0])
            elif rel == "at_nozzle":
                wx = interact_target["wx"] + 0.85 * interact_target["half_w"] + 0.35 * half_w
            elif rel in ("on_top", "inside"):
                wx = interact_target["wx"]
            else:
                wx = interact_target["wx"] + 0.75 * (interact_target["half_w"] + half_w)
            wx = min(0.90, max(0.10, wx))
        elif slot in SLOT_X:
            wx = SLOT_X[slot]
        elif plate_rgb is not None and airborne:
            x_band = (0.45, 0.85) if narr_present and narr_wx < 0.45 else (0.18, 0.82)
            wx, _ = open_space_point(plate_rgb, x_range=x_band, y_range=(0.22, 0.55))
        else:
            # Spread evenly avoiding narrator side
            base_slots = [0.62, 0.36, 0.78, 0.24] if (narr_present and narr_wx < 0.45) else [0.50, 0.28, 0.72, 0.84]
            wx = base_slots[idx % len(base_slots)]

        # Bounding-box horizontal separation pass (skipped for attach_to, hinge, explicit wx, and interact_with contact props)
        if not a.get("attach_to") and not hinge and "wx" not in a and interact_target is None:
            def _overlaps(cx):
                return any(abs(cx - px) < max(0.14, 0.95 * (half_w + phw)) for px, phw in placed)
            if _overlaps(wx):
                cands = [wx + 0.22, wx - 0.22, 0.24, 0.38, 0.50, 0.62, 0.76, 0.86, 0.16]
                valid = [min(0.88, max(0.14, c)) for c in cands]
                clear = [c for c in valid if not _overlaps(c)]
                if clear:
                    wx = clear[0]
                elif placed:
                    wx = max(valid, key=lambda c: min(abs(c - px) - 0.95 * (half_w + phw) for px, phw in placed))
        if not a.get("attach_to") and interact_target is None:
            placed.append((wx, half_w))

        anchor = a.get("anchor") or smeta["anchor"]
        if "wy" in a:
            wy = float(a["wy"])
        elif framing in ("waist_up", "thigh_up") and interact_target is None and not airborne:
            wy = 1.02
        elif interact_target is not None:
            rel = str(interact.get("relation", "facing_contact"))
            off = interact.get("offset")
            t_cy = interact_target["wy"] - (interact_target["anchor"][1] - 0.5) * interact_target["est_wh"]
            if isinstance(off, (list, tuple)) and len(off) == 2:
                wy = interact_target["wy"] + float(off[1])
            elif rel == "on_top":
                wy = interact_target["wy"] - interact_target["anchor"][1] * interact_target["est_wh"]
            elif rel in ("at_nozzle", "inside", "facing_contact"):
                wy = t_cy
            else:
                wy = interact_target["wy"]
        elif airborne:
            wy = 0.44 if portrait else 0.42
        elif hinge in ("left", "right"):
            wy = round(ground_y - 0.20, 3)
        else:
            wy = ground_y

        # Universal vertical frame-boundary clamping (prevents top-edge clipping & subtitle collision across all motions)
        if not a.get("attach_to") and "wy" not in a and interact_target is None and framing not in ("waist_up", "thigh_up"):
            ay = float(anchor[1])
            top_margin = 0.04
            sub_safe_y = 0.68 if portrait else 0.79
            if airborne:
                min_wy = top_margin + ay * est_wh
                max_wy = sub_safe_y - (1.0 - ay) * est_wh
                if max_wy >= min_wy:
                    wy = min(max_wy, max(min_wy, wy))
                else:
                    wy = 0.5 * (top_margin + sub_safe_y) + (ay - 0.5) * est_wh
            elif est_wh < 0.85:
                min_wy = top_margin + ay * est_wh
                if wy < min_wy:
                    wy = min(0.92, min_wy)

        solved_entry = {
            "id": a["id"],
            "wx": round(wx, 3),
            "wy": round(wy, 3),
            "anchor": anchor,
            "airborne": airborne,
            "layer": a.get("layer", 2 if (airborne or role == "character" or interact_target is not None) else 1),
        }
        if framing in ("waist_up", "thigh_up"):
            solved_entry["framing"] = framing
            solved_entry["world_h"] = round(world_h_val, 3)
        actors_out.append(solved_entry)
        solved_by_id[a["id"]] = {
            **solved_entry,
            "half_w": half_w,
            "est_wh": est_wh,
            "world_h": world_h_val,
            "scale": scale_val,
            "aspect": smeta["aspect"],
            "sprite": spr_name,
        }

    # Auto-compute exact attach_to offset for Layer 2 heads from neck_anchors.json
    if neck_anchors:
        for a, solved_entry in zip(scene.get("actors", []), actors_out):
            att = a.get("attach_to")
            if not isinstance(att, dict) or att.get("id") not in solved_by_id:
                continue
            pid = att["id"]
            pinfo = solved_by_id[pid]
            pspr = pinfo.get("sprite", "")
            na = neck_anchors.get(pspr) or neck_anchors.get(os.path.splitext(pspr)[0])
            if not na:
                continue
            p_wh = float(pinfo["world_h"])
            p_asp = float(pinfo["aspect"])
            p_anc = pinfo["anchor"]
            off_x = (float(na["neck_x"]) - float(p_anc[0])) * p_wh * p_asp * aspect_ratio_wh
            neck_pad = max(0.036, 0.095 * p_wh)
            off_y = (float(na["neck_y"]) - float(p_anc[1])) * p_wh + neck_pad
            solved_entry["attach_to"] = {"id": pid, "use_neck_uv": True, "lock_camera": True, "neck_pad": round(neck_pad, 4), "offset": [round(off_x, 4), round(off_y, 4)]}
            solved_entry["wx"] = round(pinfo["wx"] + off_x * pinfo["scale"], 3)
            solved_entry["wy"] = round(pinfo["wy"] + off_y * pinfo["scale"], 3)
            if "anchor" not in a:
                solved_entry["anchor"] = [0.5, 0.92]
            if "world_h" not in a:
                h_asp = float(solved_by_id[a["id"]]["aspect"])
                rec_rel = float(na.get("recommended_head_width_rel_body") or (float(na.get("shoulder_w_frac", 0.7)) * 0.40))
                head_wh = rec_rel * p_wh * (p_asp / max(h_asp, 0.1))
                solved_entry["world_h"] = round(head_wh, 3)

    # Safe overlay / speech-bubble anchor from saliency map
    if plate_rgb is not None:
        ox, oy = open_space_point(plate_rgb, x_range=(0.20, 0.80), y_range=(0.12, 0.38))
    else:
        ox, oy = 0.50, 0.20

    return {
        "scene_id": scene["id"],
        "plate": plate_id,
        "ground_y": ground_y,
        "narrator": {"wx": round(narr_wx, 3), "wy": round(narr_wy, 3)} if narr_present else None,
        "actors": actors_out,
        "safe_overlay_pos": [ox, oy],
    }


def main():
    ap = argparse.ArgumentParser(description="Zero-token local spatial solver for scene_blueprint.json.")
    ap.add_argument("scene_blueprint", help="Path to scene_blueprint.json")
    ap.add_argument("--assets-dir", required=True, help="Project assets directory (contains plates/, keyed/, sprites/)")
    ap.add_argument("--out", required=True, help="Output spatial_seed.json path")
    args = ap.parse_args()

    with open(args.scene_blueprint, "r", encoding="utf-8") as f:
        sbp = json.load(f)

    meta = sbp.get("meta") or {}
    fmt = str(meta.get("format") or "").upper()
    default_size = [1920, 1080] if fmt in ("B", "C") else [1080, 1920]
    meta_size = meta.get("resolution") or meta.get("size") or default_size
    w = int(sbp.get("width", meta_size[0]))
    h = int(sbp.get("height", meta_size[1]))
    if fmt == "A" and w >= h:
        w, h = 1080, 1920
    elif fmt in ("B", "C") and h > w:
        w, h = 1920, 1080
    portrait = h > w

    neck_path = os.path.join(os.path.dirname(os.path.abspath(args.scene_blueprint)), "neck_anchors.json")
    neck_anchors = None
    if os.path.isfile(neck_path):
        with open(neck_path, "r", encoding="utf-8") as nf:
            neck_anchors = json.load(nf)

    seeds = [solve_scene(s, args.assets_dir, portrait=portrait, neck_anchors=neck_anchors, canvas_w=w, canvas_h=h) for s in sbp.get("scenes", [])]
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(seeds, f, indent=2)
    print(f"Solved spatial layout for {len(seeds)} scene(s) -> {args.out}")


if __name__ == "__main__":
    main()
