#!/usr/bin/env python3
"""
spatial_engine.py - Deterministic zero-token spatial layout solver for scene_blueprint.json.

Reads scene_blueprint.json + actual plate/sprite PNGs and computes:
  - Plate ground_y via horizontal gradient/line detection restricted to the foreground ground band.
  - Low-clutter open-space coordinates via Canny + Gaussian saliency maps.
  - Semantic slot resolution ('left_third', 'center', 'right_third', 'far_left', 'far_right', 'top_center').
  - Automatic bounding-box collision resolution between characters and props
    (respecting explicit physical-contact 'interact_with' and 'attach_to' targets).
  - Exact Vision collar pinning (neck_pad_frac=0.0, preserving true chin_anchor) and cropped-body bottom pinning (wy >= 1.00).
  - Native 2-way split_screen panel solving.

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


def solve_scene(
    scene: dict,
    assets_dir: str,
    portrait: bool = True,
    neck_anchors: dict | None = None,
    canvas_w: int = 1080,
    canvas_h: int = 1920,
    sprites_meta: dict | None = None,
    plates_meta: dict | None = None,
    root_portrait: bool | None = None,
    panel_y_offset: float = 0.0,
    panel_y_scale: float = 1.0,
    is_split_bottom: bool = False,
) -> dict:
    eff_root_portrait = portrait if root_portrait is None else bool(root_portrait)

    # Native 2-way split_screen panel solving
    if isinstance(scene.get("split_screen"), dict):
        ss = scene["split_screen"]
        orient = str(ss.get("orientation", "horizontal" if eff_root_portrait else "vertical")).lower()
        ratio = float(max(0.25, min(0.75, float(ss.get("ratio", 0.5)))))
        if orient == "vertical":
            w_a, w_b = max(16, int(round(canvas_w * ratio))), max(16, canvas_w - int(round(canvas_w * ratio)))
            h_a, h_b = canvas_h, canvas_h
            y_off_a, y_sc_a, bot_a = 0.0, 1.0, False
            y_off_b, y_sc_b, bot_b = 0.0, 1.0, False
        else:
            w_a, w_b = canvas_w, canvas_w
            h_a, h_b = max(16, int(round(canvas_h * ratio))), max(16, canvas_h - int(round(canvas_h * ratio)))
            y_off_a, y_sc_a, bot_a = 0.0, ratio, False
            y_off_b, y_sc_b, bot_b = ratio, 1.0 - ratio, True

        p_a = ss.get("top") or ss.get("left") or ((ss.get("panels") or [None])[0])
        p_b = ss.get("bottom") or ss.get("right") or ((ss.get("panels") or [None, None])[1] if len(ss.get("panels") or []) > 1 else None)
        out_panels = {}
        if isinstance(p_a, dict):
            pa_copy = dict(p_a)
            pa_copy.setdefault("id", f"{scene.get('id', 's')}_panel_a")
            out_panels["top" if orient != "vertical" else "left"] = solve_scene(
                pa_copy, assets_dir, portrait=(h_a > w_a), neck_anchors=neck_anchors, canvas_w=w_a, canvas_h=h_a,
                sprites_meta=sprites_meta, plates_meta=plates_meta, root_portrait=eff_root_portrait,
                panel_y_offset=y_off_a, panel_y_scale=y_sc_a, is_split_bottom=bot_a,
            )
        if isinstance(p_b, dict):
            pb_copy = dict(p_b)
            pb_copy.setdefault("id", f"{scene.get('id', 's')}_panel_b")
            out_panels["bottom" if orient != "vertical" else "right"] = solve_scene(
                pb_copy, assets_dir, portrait=(h_b > w_b), neck_anchors=neck_anchors, canvas_w=w_b, canvas_h=h_b,
                sprites_meta=sprites_meta, plates_meta=plates_meta, root_portrait=eff_root_portrait,
                panel_y_offset=y_off_b, panel_y_scale=y_sc_b, is_split_bottom=bot_b,
            )
        return {
            "scene_id": scene.get("id", "split"),
            "split_screen": {"orientation": orient, "ratio": ratio, **out_panels},
        }

    plate_ref = scene.get("plate", "")
    plate_id = plate_ref if isinstance(plate_ref, str) else ""
    plate_rel = ((plates_meta or {}).get(plate_id) or {}).get("path") if plate_id else ""
    plate_cands = []
    if plate_rel:
        plate_cands.append(plate_rel if os.path.isabs(plate_rel) else os.path.join(assets_dir, plate_rel))
    if plate_id:
        plate_cands.append(os.path.join(assets_dir, "plates", f"{plate_id}.png"))
    plate_path = next((p for p in plate_cands if p and os.path.exists(p)), "")
    default_gy = 0.78 if eff_root_portrait else 0.82
    if plate_path and os.path.exists(plate_path):
        plate_rgb = read_rgb(plate_path)
        ground_y = detect_ground_y(plate_rgb, default_y=default_gy, portrait=portrait)
    else:
        plate_rgb = None
        ground_y = default_gy

    aspect_ratio_wh = float(canvas_h) / max(float(canvas_w), 1.0)
    placed: list[tuple[float, float]] = []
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
        sp_meta_entry = (sprites_meta or {}).get(spr_name) or {}
        sp_meta_rel = sp_meta_entry.get("path") or ""
        spr_cands = []
        if sp_meta_rel:
            spr_cands.append(sp_meta_rel if os.path.isabs(sp_meta_rel) else os.path.join(assets_dir, sp_meta_rel))
        spr_cands.append(os.path.join(assets_dir, "keyed", f"{spr_name}.png"))
        spr_cands.append(os.path.join(assets_dir, "sprites", f"{spr_name}.png"))
        spr_path = next((p for p in spr_cands if p and os.path.exists(p)), spr_cands[-1])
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
        na_self = (neck_anchors or {}).get(spr_name) or (neck_anchors or {}).get(os.path.splitext(spr_name)[0]) or {}
        framing = a.get("framing")
        is_cropped = (framing in ("waist_up", "thigh_up")) or bool(na_self.get("is_cropped_bottom"))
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
            wx, _ = open_space_point(plate_rgb, x_range=(0.18, 0.82), y_range=(0.22, 0.55))
        else:
            base_slots = [0.50, 0.28, 0.72, 0.84]
            wx = base_slots[idx % len(base_slots)]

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
            if is_cropped and role == "character" and wy < 1.00:
                wy = 1.00
        elif is_cropped and interact_target is None and not airborne:
            # Pin half-cut/cropped bodies flush to or below the bottom frame edge (wy >= 1.00)
            wy = 1.01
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
            wy = 0.44 if eff_root_portrait else 0.42
        elif hinge in ("left", "right"):
            wy = round(ground_y - 0.20, 3)
        else:
            wy = ground_y

        if not a.get("attach_to") and "wy" not in a and interact_target is None and not is_cropped:
            ay = float(anchor[1])
            top_margin = 0.04
            if is_split_bottom and eff_root_portrait:
                sub_safe_y = max(0.15, (0.74 - panel_y_offset) / max(panel_y_scale, 1e-6))
            elif panel_y_scale < 1.0 and eff_root_portrait:
                sub_safe_y = min(0.92, (0.68 - panel_y_offset) / max(panel_y_scale, 1e-6))
            else:
                sub_safe_y = 0.68 if eff_root_portrait else 0.79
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
            "layer": a.get("layer", 2 if (airborne or role == "character_head" or interact_target is not None) else 1),
        }
        if is_cropped:
            solved_entry["framing"] = framing or "thigh_up"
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

    # Exact Vision collar pinning (neck_pad_frac=0.0) without overriding detect_head_chin_anchor
    if neck_anchors:
        for a, solved_entry in zip(scene.get("actors", []), actors_out):
            att = a.get("attach_to")
            if not isinstance(att, dict) or att.get("id") not in solved_by_id:
                continue
            pid = att["id"]
            pinfo = solved_by_id[pid]
            pspr = pinfo.get("sprite", "")
            na = neck_anchors.get(pspr) or neck_anchors.get(os.path.splitext(pspr)[0])
            if not na or "neck_x" not in na or "neck_y" not in na:
                continue
            p_wh = float(pinfo["world_h"])
            p_asp = float(pinfo["aspect"])
            p_anc = pinfo["anchor"]
            off_x = (float(na["neck_x"]) - float(p_anc[0])) * p_wh * p_asp * aspect_ratio_wh
            off_y = (float(na["neck_y"]) - float(p_anc[1])) * p_wh
            solved_entry["attach_to"] = {
                "id": pid,
                "use_neck_uv": True,
                "lock_camera": True,
                "neck_pad_frac": 0.0,
                "offset": [round(off_x, 4), round(off_y, 4)],
            }
            solved_entry["wx"] = round(pinfo["wx"] + off_x * pinfo["scale"], 3)
            solved_entry["wy"] = round(pinfo["wy"] + off_y * pinfo["scale"], 3)
            # Preserve true chin_anchor from neck_anchors.json or let render.py auto-resolve it
            hspr = solved_by_id[a["id"]].get("sprite", "")
            h_na = neck_anchors.get(hspr) or neck_anchors.get(os.path.splitext(hspr)[0]) or {}
            if "anchor" not in a:
                if h_na.get("chin_anchor"):
                    solved_entry["anchor"] = h_na["chin_anchor"]
                else:
                    solved_entry.pop("anchor", None)
            if "world_h" not in a:
                h_asp = float(solved_by_id[a["id"]]["aspect"])
                rec_rel = float(na.get("recommended_head_width_rel_body") or (float(na.get("shoulder_w_frac", 0.72)) * 0.44))
                head_wh = rec_rel * p_wh * (p_asp / max(h_asp, 0.1))
                solved_entry["world_h"] = round(head_wh, 3)

    if plate_rgb is not None:
        ox, oy = open_space_point(plate_rgb, x_range=(0.20, 0.80), y_range=(0.12, 0.38))
    else:
        ox, oy = 0.50, 0.20

    return {
        "scene_id": scene["id"],
        "plate": plate_id,
        "ground_y": ground_y,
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

    sbp_assets = sbp.get("assets") or {}
    sprites_meta = sbp_assets.get("sprites") or {}
    plates_meta = sbp_assets.get("plates") or {}

    seeds = [
        solve_scene(
            s, args.assets_dir, portrait=portrait, neck_anchors=neck_anchors, canvas_w=w, canvas_h=h,
            sprites_meta=sprites_meta, plates_meta=plates_meta, root_portrait=portrait,
        )
        for s in sbp.get("scenes", [])
    ]
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(seeds, f, indent=2)
    print(f"Solved spatial layout for {len(seeds)} scene(s) -> {args.out}")


if __name__ == "__main__":
    main()
