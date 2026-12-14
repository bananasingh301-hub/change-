#!/usr/bin/env python3
"""
render.py - 2.5D programmatic video renderer for the Mixed-Media Photorealistic DSLR pipeline.

Features:
  - Auto subject-focused shallow-DoF background blur (plate_blur: "auto")
  - Permanent screen-space collar-welded Layer 2 heads (zero flying/detaching heads)
  - Zero flag-sway grounded character breathing (eval_grounded_breathing)
  - Unified N-frame full-body SPRITE_SHEET human actors + directional ground shadows
  - X_LATERAL / Z_PERSPECTIVE procedural 2D vehicle/object animation
  - Direct FFmpeg rgb24 pipe (zero temp PNGs) + frame-snapped events.json
"""
import argparse
import glob
import importlib.util
import json
import math
import os
import subprocess
import sys
import zlib

import cv2
import numpy as np

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from animlib import (
    LAYER_FACTOR,
    TRANSITIONS,
    apply_plate_fx,
    apply_tint_pm,
    blit,
    cam_at,
    cam_shake_offset,
    cam_state,
    chunk_params,
    derive_events,
    draw_bars,
    draw_disint,
    draw_glow,
    draw_puff,
    draw_rain,
    draw_shadow,
    draw_trail,
    eval_actor,
    hex2rgb,
    iter_subtitles,
    normalize_camera,
    premult,
    render_text,
    sample_plate,
    scene_windows,
    subtitle_pose,
    world_to_screen,
    xform,
)
from asset_qc import detect_neck_anchor
from chroma import is_paper_border, key_magenta, key_paper, magenta_score, read_rgb, read_unchanged, slice_sheet
import motion_cards as _mc_mod
from card_3d import install_3d_cards
install_3d_cards(_mc_mod)
from motion_cards import (
    derive_card_events,
    draw_comic_fx,
    draw_earthquake,
    draw_grid_multiply,
    draw_map_route,
    draw_motion_card,
    draw_paparazzi_flash,
    draw_particle_rain,
    draw_red_string,
    draw_shelf_deplete,
    draw_speed_lines,
    draw_stack_pile,
    draw_vignette_pulse,
)
from procedural_fx import (
    apply_living_mesh_warp,
    apply_subject_dof_blur,
    composite_directional_shadow,
    draw_ambient_motes,
    draw_compact_sweat_drops,
    draw_procedural_smoke_plume,
    draw_recoil_blast,
    draw_split_fracture,
    eval_grounded_breathing,
    handheld_camera_offset,
    render_articulated_fullbody,
)
from validate_blueprint import check_proportions_and_poses, lint


def compute_welded_collar_px(
    body_dst_rect: tuple[float, float, float, float],
    neck_uv: tuple[float, float],
    flip_x: bool = False,
    neck_pad_frac: float = 0.095,
) -> tuple[float, float]:
    """
    PERMANENT FLYING-HEAD FIX:
    Compute the exact screen-space collar pixel directly from the parent body's
    final rendered destination rect (after breathing, scale, flip, and camera projection).
    Layer 2 heads composite directly onto this pixel in the same frame pass.
    """
    x0, y0, bw, bh = body_dst_rect
    nu, nv = float(neck_uv[0]), float(neck_uv[1])
    if flip_x:
        nu = 1.0 - nu
    return (x0 + nu * bw, y0 + nv * bh + max(4.0, bh * float(neck_pad_frac)))


def load_custom_fx_module(blueprint_path, bp):
    cand = (bp.get("meta") or {}).get("custom_fx")
    bp_dir = os.path.dirname(os.path.abspath(blueprint_path))
    full = (cand if os.path.isabs(cand) else os.path.join(bp_dir, cand)) if cand else os.path.join(bp_dir, "custom_fx.py")
    if not os.path.exists(full):
        return None
    spec = importlib.util.spec_from_file_location("project_custom_fx", full)
    if spec is None or spec.loader is None:
        return None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load_rgba_sprite(full_path, key_mode="auto", crop=True):
    if not os.path.exists(full_path):
        raise FileNotFoundError(full_path)
    if key_mode == "paper":
        return key_paper(read_rgb(full_path), crop=crop)
    if key_mode == "force":
        return key_magenta(read_rgb(full_path), crop=crop)
    im = read_unchanged(full_path)
    if im.ndim == 3 and im.shape[2] == 4 and (im[:, :, 3] < 250).any():
        return cv2.cvtColor(im, cv2.COLOR_BGRA2RGBA)
    rgb = cv2.cvtColor(im[..., :3], cv2.COLOR_BGR2RGB) if im.ndim == 3 else cv2.cvtColor(im, cv2.COLOR_GRAY2RGB)
    return key_paper(rgb, crop=crop) if is_paper_border(rgb) else key_magenta(rgb, crop=crop)


def load_plate_mid(full_path, has_sky):
    if not has_sky:
        return read_rgb(full_path)
    im = read_unchanged(full_path)
    if im is not None and im.ndim == 3 and im.shape[2] == 4 and (im[:, :, 3] < 250).any():
        return premult(cv2.cvtColor(im, cv2.COLOR_BGRA2RGBA))
    rgb = read_rgb(full_path)
    if (magenta_score(rgb) > 40).any():
        return premult(key_magenta(rgb, crop=False))
    return premult(np.concatenate([rgb, np.full(rgb.shape[:2] + (1,), 255, dtype=np.uint8)], axis=-1))


def load_assets(bp, assets_dir):
    """Preload and premultiply all plates, sprites, and N-frame full-body SPRITE_SHEET directories."""
    plates = {}
    for pid, pl in bp.get("assets", {}).get("plates", {}).items():
        base_path = os.path.join(assets_dir, pl["path"]) if assets_dir else pl["path"]
        sky_img = None
        if pl.get("sky_path"):
            sp = os.path.join(assets_dir, pl["sky_path"]) if assets_dir else pl["sky_path"]
            sky_img = read_rgb(sp)
        plates[pid] = {"meta": pl, "mid": load_plate_mid(base_path, sky_img is not None), "sky": sky_img}

    sprites = {}
    for sid, sp in bp.get("assets", {}).get("sprites", {}).items():
        stype = str(sp.get("type") or "").lower()
        key_mode = sp.get("key", "auto")
        if stype == "sprite_sheet" and sp.get("dir"):
            sdir = os.path.join(assets_dir, sp["dir"]) if (assets_dir and not os.path.isabs(sp["dir"])) else sp["dir"]
            meta_p = os.path.join(sdir, "sheet_meta.json")
            if os.path.isfile(meta_p):
                smeta = json.loads(open(meta_p, "r", encoding="utf-8").read())
                fpaths = [os.path.join(sdir, fn) for fn in smeta.get("frames", [])]
                if "anchor" not in sp and smeta.get("anchor_uv"):
                    sp["anchor"] = smeta["anchor_uv"]
            else:
                fpaths = sorted(glob.glob(os.path.join(sdir, "frame_*.png")))
            frames = [premult(load_rgba_sprite(fp, key_mode="auto", crop=False)) for fp in fpaths if os.path.isfile(fp)]
            sp["frame_count"] = len(frames)
        elif stype == "sheet4" and sp.get("path"):
            full_path = os.path.join(assets_dir, sp["path"]) if assets_dir else sp["path"]
            frames = [premult(f) for f in slice_sheet(read_rgb(full_path), frames=4)]
            sp["frame_count"] = len(frames)
        else:
            full_path = os.path.join(assets_dir, sp["path"]) if assets_dir else sp["path"]
            frames = [premult(load_rgba_sprite(full_path, key_mode=key_mode))]
            sp["frame_count"] = len(frames)

        if frames:
            fh, fw = frames[0].shape[:2]
            sp.setdefault("aspect", round(fw / max(float(fh), 1.0), 4))
            if "neck_uv" not in sp and stype != "sprite_sheet":
                neck_info = detect_neck_anchor(frames[0])
                sp["neck_uv"] = [neck_info["neck_x"], neck_info["neck_y"]]
                sp.setdefault("shoulder_w_frac", neck_info.get("shoulder_w_frac", 0.72))
        sprites[sid] = {"meta": sp, "frames": frames}

    return plates, sprites


def resolve_disint_sprites(bp):
    formed, resolved = {}, {}
    for s in bp.get("scenes", []):
        smap = {}
        for a in s.get("actors", []):
            cls = a.get("class")
            if cls in ("FORMATION_ENTER", "FORMATION_DROP", "PROP_REACT") and a.get("sprite"):
                formed[a["id"]] = a["sprite"]
            elif cls == "POSE_SEQUENCE":
                psname = a.get("sprite") or ((a.get("poses") or [{}])[0].get("sprite"))
                if psname:
                    formed.setdefault(a["id"], psname)
            elif cls == "STATIC_WORLD" and a.get("sprite"):
                formed.setdefault(a["id"], a["sprite"])
            elif cls == "DISINTEGRATE":
                sname = a.get("sprite") or formed.get(a["id"])
                if sname:
                    smap[a["id"]] = sname
        resolved[s["id"]] = smap
    return resolved


def render_subtitles_on_frame(canvas, global_t, active_scenes, wins_by_id, subtitles, sub_cache, font_path, W, H):
    if not subtitles:
        return
    active_subs = [(idx, sub) for idx, sub in enumerate(subtitles) if sub["start"] <= global_t <= sub["end"]]
    if not active_subs:
        return

    scene_mood = active_scenes[0][0].get("mood_accent") if active_scenes else None
    vmode = active_scenes[0][0].get("visual_mode", "STAGE") if active_scenes else "STAGE"
    normal_frac = 0.050 if H > W else 0.048
    scene_sub_y = active_scenes[0][0].get("subtitle_y") if active_scenes else None
    default_y = float(scene_sub_y) if scene_sub_y is not None else (0.74 if H > W else 0.87)
    is_full_art = (vmode == "FULL_ART")

    for idx, sub in active_subs:
        dur = max(0.05, sub["end"] - sub["start"])
        pose = subtitle_pose(global_t - sub["start"], dur, style="normal")
        if pose is None:
            continue
        sc, alpha = pose
        words_list = sub.get("words") or []
        tokens = sub["text"].split()
        active_word_idx = None
        if words_list:
            for wi, w in enumerate(words_list):
                if w["start"] <= global_t <= w["end"]:
                    active_word_idx = wi
                    break
            if active_word_idx is None:
                for wi, w in enumerate(words_list):
                    if w["start"] <= global_t:
                        active_word_idx = wi
            if active_word_idx is None:
                active_word_idx = 0
        elif tokens:
            active_word_idx = int(max(0.0, min(0.999, (global_t - sub["start"]) / dur)) * len(tokens))

        cache_key = (idx, active_word_idx, is_full_art, scene_mood)
        if cache_key not in sub_cache:
            px = max(12, int(round(H * sub.get("size_frac", normal_frac))))
            sw_stroke = max(4, int(px * 0.16))
            sub_cache[cache_key] = render_text(
                sub["text"],
                sub.get("font") or font_path,
                px,
                color=sub.get("color") or (255, 255, 255, 255),
                accent_word=sub.get("accent_word"),
                accent=sub.get("accent") or scene_mood or "#C62828",
                active_color="#FFD166",
                active_stroke_fill=(16, 16, 16, 255),
                highlight_stroke_fill=(16, 16, 16, 255),
                chip=hex2rgb(sub["chip"]) + (225,) if isinstance(sub.get("chip"), str) else sub.get("chip"),
                active_idx=active_word_idx,
                highlight_words=sub.get("highlight_words"),
                stroke_fill=(16, 16, 16, 255),
                stroke_width=sw_stroke,
                highlight_scale=1.10,
            )
        simg = sub_cache[cache_key]
        sh, sw = simg.shape[:2]
        out_img, ax, ay = xform(simg, sw * sc, sh * sc, [0.5, 0.5])
        cx, cy = sub.get("pos") or [0.5, sub.get("y", default_y)]
        blit(canvas, out_img, cx * W - ax, cy * H - ay, alpha=alpha)


def _blit_cutout_shadow(canvas, img_pm, x, y, alpha=0.26, ox=10, oy=14, blur_k=19, clip_rect=None):
    if img_pm is None or img_pm.size == 0 or alpha <= 0.01:
        return
    a_ch = img_pm[:, :, 3]
    if a_ch.max() < 4:
        return
    k = blur_k if blur_k % 2 == 1 else blur_k + 1
    pad = k // 2 + 2
    blurred = cv2.GaussianBlur(cv2.copyMakeBorder(a_ch, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=0), (k, k), 0)
    sh = np.zeros((blurred.shape[0], blurred.shape[1], 4), dtype=np.uint8)
    sh[:, :, 3] = blurred
    blit(canvas, sh, x + ox - pad, y + oy - pad, alpha=alpha, clip_rect=clip_rect)


def render_scene_frame(
    scene, win, global_t, bp, plates, sprites, grid_cache, resolved_disint, W, H, font_path=None, custom_fx=None, fx_state=None
):
    local_t = max(0.0, global_t - win["vstart"])
    dur = max(win["vend"] - win["vstart"], 1e-3)
    keys = normalize_camera(scene.get("camera"), dur)
    z, px, py = cam_at(keys, local_t)
    sdx, sdy = cam_shake_offset((scene.get("camera") or {}).get("shakes") if isinstance(scene.get("camera"), dict) else None, local_t, H)
    px, py = px + sdx, py + sdy
    hdx, hdy, hdz = handheld_camera_offset(local_t, scene.get("handheld_camera"))
    px, py, z = px + hdx, py + hdy, max(0.5, z + hdz)

    cam0 = cam_state(z, px, py, LAYER_FACTOR[0])
    cam1 = cam_state(z, px, py, LAYER_FACTOR[1])
    cam2 = cam_state(z, px, py, LAYER_FACTOR[2])

    actors = scene.get("actors", [])
    actors_map = {a["id"]: a for a in actors}
    sprites_meta = {k: v["meta"] for k, v in sprites.items()}
    seed = bp["meta"].get("seed", 1)

    plate_ref = scene.get("plate")
    if isinstance(plate_ref, dict) and "solid" in plate_ref:
        base_rgb = np.array(hex2rgb(plate_ref["solid"]), dtype=np.float32)
        yy = np.linspace(-1.0, 1.0, H, dtype=np.float32)[:, None]
        xx = np.linspace(-1.0, 1.0, W, dtype=np.float32)[None, :]
        vig = np.clip(1.0 - 0.14 * (xx * xx + yy * yy), 0.72, 1.0)[..., None]
        canvas = np.clip(base_rgb[None, None, :] * vig, 0, 255).astype(np.uint8)
        plate_entry = {"meta": {"ground_y": float(plate_ref.get("ground_y", 0.80))}, "mid": canvas, "sky": None}
    else:
        plate_entry = plates[plate_ref]
        if plate_entry["sky"] is not None:
            canvas = sample_plate(plate_entry["sky"], cam0, W, H)
            blit(canvas, sample_plate(plate_entry["mid"], cam1, W, H), 0, 0, alpha=1.0)
        else:
            canvas = sample_plate(plate_entry["mid"], cam1, W, H)

    canvas = apply_plate_fx(canvas, scene.get("plate_fx"))
    # Auto shallow-DoF background blur when characters appear; 100% sharp DSLR when absent
    if not (isinstance(plate_ref, dict) and "solid" in plate_ref):
        canvas = apply_subject_dof_blur(canvas, scene, actors)
    if scene.get("living_plate"):
        canvas = apply_living_mesh_warp(canvas, local_t, scene.get("living_plate"))
    if scene.get("ambient_motes"):
        draw_ambient_motes(canvas, local_t, scene.get("ambient_motes"), seed=seed)

    cam_map = {0: cam0, 1: cam1, 2: cam2, 3: cam2}
    # Always sort unattached bodies before attached heads within each layer
    def _sort_key(a):
        return (1 if a.get("attach_to") else 0, a.get("z_index", 0), a.get("wy", 0.5))

    l1_actors = sorted([a for a in actors if a.get("layer", 1) == 1], key=_sort_key)
    l2_actors = sorted([a for a in actors if a.get("layer", 1) == 2], key=_sort_key)
    l3_actors = sorted([a for a in actors if a.get("layer", 1) == 3], key=_sort_key)

    collar_cache: dict[str, tuple[float, float]] = {}

    def _run_hook(hook_name):
        if custom_fx is not None and hook_name and hasattr(custom_fx, hook_name):
            getattr(custom_fx, hook_name)(canvas, local_t, dur, cam1, sprites, actors_map, scene, W, H, fx_state if fx_state is not None else {})

    chooks = scene.get("custom_hooks") or {}
    if isinstance(chooks, dict) and chooks.get("pre_actors"):
        _run_hook(chooks["pre_actors"])

    def _resolve_clip_rect(a_spec, st_cur):
        cr = st_cur.get("clip_rect") or a_spec.get("clip_rect")
        if cr and len(cr) == 4:
            return (float(cr[0]) * W, float(cr[1]) * H, float(cr[2]) * W, float(cr[3]) * H)
        return None

    def draw_actor_list(alist, cam_layer):
        for a in alist:
            st = eval_actor(a, local_t, actors_map, sprites_meta, H, W=W)
            ct_name = a.get("custom_transform")
            if custom_fx is not None and ct_name and hasattr(custom_fx, ct_name):
                getattr(custom_fx, ct_name)(st, local_t, dur, a, scene, W, H, fx_state if fx_state is not None else {})
            if not st["visible"]:
                continue
            sname = st.get("sprite_override") or a.get("sprite") or resolved_disint.get(scene["id"], {}).get(a["id"])
            if not sname or sname not in sprites:
                continue
            sp_entry = sprites[sname]
            sp_meta = sp_entry["meta"]
            frames = sp_entry["frames"]
            src = frames[st["frame"] % len(frames)]
            sh, sw = src.shape[:2]

            eff_cam = cam_map.get(st["cam_layer_override"], cam_layer) if st.get("cam_layer_override") is not None else cam_layer
            bx, by_ground = world_to_screen(st["wx"], st["wy"], eff_cam, W, H)
            th = float(a.get("world_h") or sp_meta.get("world_h") or 0.40) * st["scale"] * eff_cam[0] * H
            tw = th * (sw / max(sh, 1))

            # Optional articulated rig (standing_alive = zero flag sway; frontal_run = hip-pivot sealed)
            _rig = a.get("articulated_rig")
            if _rig:
                _rmode = _rig.get("mode", "standing_alive") if isinstance(_rig, dict) else "standing_alive"
                _shz = float(_rig.get("stride_hz", 2.6)) if isinstance(_rig, dict) else 2.6
                _hfrac = float(_rig.get("hip_frac", 0.56)) if isinstance(_rig, dict) else 0.56
                rect = render_articulated_fullbody(canvas, src, local_t, int(bx), int(by_ground), int(th), mode=_rmode, stride_hz=_shz, hip_frac=_hfrac, flip=bool(st["flip"]))
                if a.get("role") == "character" and "neck_uv" in sp_meta:
                    collar_cache[a["id"]] = compute_welded_collar_px(rect, sp_meta["neck_uv"], flip_x=bool(st["flip"]))
                continue

            role_live = a.get("role", "")
            att_live = a.get("attach_to")
            is_head_live = (role_live == "character_head") or (isinstance(att_live, dict) and bool(att_live.get("use_neck_uv")))
            has_speaking_cfg = bool(a.get("speaking", False)) or bool(a.get("speaking_windows"))

            # PERMANENT FLYING-HEAD FIX: weld Layer 2 head straight onto parent's live screen collar pixel
            if is_head_live and isinstance(att_live, dict) and att_live.get("id") in collar_cache:
                bx, by_ground = collar_cache[att_live["id"]]

            by = by_ground + st["yoff"] + st.get("rise_frac", 0.0) * th
            is_center = (a["class"] == "ROTATE_CENTER") or bool(a.get("orient_to_path"))
            default_anchor = [0.5, 0.5] if is_center else [0.5, 1.0]
            anchor = st.get("anchor_override") or a.get("anchor") or sp_meta.get("anchor") or default_anchor
            clip_rect = _resolve_clip_rect(a, st)

            # Living motion: ZERO flag sway on character bodies; grounded breathing + expressive head/eye/mouth acting
            live_angle = float(st["angle"])
            live_sx, live_sy = float(st["sx"]), float(st["sy"])
            ph_id = (zlib.crc32(a["id"].encode()) % 1000) / 100.0
            is_speaking = bool(a.get("speaking", False))
            if not is_speaking and a.get("speaking_windows"):
                is_speaking = any(float(w0) <= local_t <= float(w1) for w0, w1 in a["speaking_windows"])

            if (role_live in ("character", "character_head") or is_head_live or has_speaking_cfg) and not a.get("static", False):
                if is_head_live or has_speaking_cfg:
                    tilt_amp = 4.6 if is_speaking else 2.2
                    tilt_hz = 2.4 if is_speaking else 0.85
                    live_angle += tilt_amp * math.sin(2.0 * math.pi * tilt_hz * global_t + ph_id)
                elif role_live == "character" and a.get("class") != "SPRITE_SHEET":
                    # Grounded ribcage breathing ONLY (zero flag sway!)
                    _, b_sx, b_sy = eval_grounded_breathing(global_t, phase=ph_id)
                    live_sx *= b_sx
                    live_sy *= b_sy

            img, ax, ay = xform(src, tw, th, anchor, angle=live_angle, flip=st["flip"], sx=live_sx, sy=live_sy)

            if (is_head_live or has_speaking_cfg) and not a.get("static", False):
                if is_speaking:
                    talk_wave = abs(math.sin(2.0 * math.pi * 5.2 * global_t + ph_id))
                    old_h_t, old_w_t = img.shape[:2]
                    nh_t, nw_t = max(2, int(round(old_h_t * (1.0 + 0.055 * talk_wave)))), max(2, int(round(old_w_t * (1.0 - 0.022 * talk_wave))))
                    img = cv2.resize(img, (nw_t, nh_t), interpolation=cv2.INTER_LINEAR)
                    ay *= nh_t / max(1.0, float(old_h_t))
                    ax *= nw_t / max(1.0, float(old_w_t))
                    by -= 4.2 * (H / 1920.0) * talk_wave
                if is_head_live and a.get("blink", True):
                    blink_cyc = (global_t + (ph_id % 1.1)) % 2.1
                    if blink_cyc < 0.11:
                        b_k = math.sin(math.pi * (blink_cyc / 0.11))
                        old_h_b = img.shape[0]
                        nh_b = max(2, int(round(old_h_b * (1.0 - 0.065 * b_k))))
                        img = cv2.resize(img, (img.shape[1], nh_b), interpolation=cv2.INTER_LINEAR)
                        ay *= nh_b / max(1.0, float(old_h_b))

            if st.get("tint"):
                img = apply_tint_pm(img, st["tint"])

            # Store live screen-space collar weld coordinate for any character body
            dst_x0, dst_y0 = bx - ax, by - ay
            if role_live == "character" and a.get("class") != "SPRITE_SHEET" and "neck_uv" in sp_meta:
                collar_cache[a["id"]] = compute_welded_collar_px(
                    (dst_x0, dst_y0, float(img.shape[1]), float(img.shape[0])),
                    sp_meta["neck_uv"],
                    flip_x=bool(st["flip"]),
                )

            # Grounded shadows: directional cast shadow for SPRITE_SHEET humans; contact + cutout shadow for standard actors
            if a.get("class") == "SPRITE_SHEET" and a.get("cast_shadow", True):
                sdir = tuple(a.get("shadow_dir") or (0.85, 0.18))
                composite_directional_shadow(canvas, img, int(round(bx)), int(round(by_ground)), shadow_dir=sdir)
            else:
                plate_ground_y = float(plate_entry["meta"].get("ground_y", 0.80))
                y_bot_norm = st["wy"] + (1.0 - float(anchor[1])) * float(a.get("world_h") or sp_meta.get("world_h") or 0.40) * st["scale"]
                is_grounded = abs(y_bot_norm - plate_ground_y) <= 0.08
                allow_shadow = is_grounded and not bool(a.get("airborne")) and not bool(sp_meta.get("has_baked_shadow")) and (a["class"] != "ROTATE_CENTER") and not bool(a.get("orient_to_path"))
                if a.get("shadow", True) and allow_shadow and st["disint"] is None:
                    by_shadow = by_ground + (1.0 - float(anchor[1])) * th
                    draw_shadow(canvas, bx, by_shadow, tw * 0.34 * st["shadow_k"], max(2, th * 0.045 * st["shadow_k"]), 0.28 * st["alpha"] * st["shadow_k"])
                if a.get("cutout_shadow", True) and role_live in ("character", "character_head", "prop") and not bool(sp_meta.get("has_baked_shadow")) and st["disint"] is None:
                    _blit_cutout_shadow(canvas, img, dst_x0, dst_y0, alpha=0.25 * st["alpha"], ox=int(a.get("shadow_ox", 10)), oy=int(a.get("shadow_oy", 14)), blur_k=19, clip_rect=clip_rect)

            if a.get("reflect") and st["disint"] is None and not st.get("clip_ground"):
                blit(canvas, np.ascontiguousarray(img[::-1]), bx - ax, by_ground - (img.shape[0] - ay), alpha=0.22 * st["alpha"])

            if st["disint"] is not None and st["disint"]["t_rel"] >= 0:
                key = (scene["id"], a["id"])
                if key not in grid_cache:
                    grid_cache[key] = chunk_params(a, seed)
                draw_disint(canvas, img, ax, ay, bx, by, st["disint"]["t_rel"], grid_cache[key], H, W,
                            style=st["disint"].get("style", "shatter_fall"), fold_deg=st["disint"].get("fold_deg", 18.0),
                            seed=zlib.crc32(a["id"].encode()) + seed)
            else:
                plate_ground_y = float(plate_entry["meta"].get("ground_y", 0.80))
                y_bot_norm = st["wy"] + (1.0 - float(anchor[1])) * float(a.get("world_h") or sp_meta.get("world_h") or 0.40) * st["scale"]
                clip_y = by_ground if (st.get("clip_ground") and not bool(a.get("airborne")) and abs(y_bot_norm - plate_ground_y) <= 0.12) else None
                blit(canvas, img, dst_x0, dst_y0, alpha=st["alpha"], clip_bottom_y=clip_y, clip_rect=clip_rect)

            if st["land_t"] is not None:
                tau_puff = local_t - st["land_t"]
                if 0.0 <= tau_puff <= 0.55:
                    draw_puff(canvas, bx, by_ground, tau_puff / 0.55, size_px=max(14, tw * 0.22), seed=zlib.crc32(a["id"].encode()) + seed)

    draw_actor_list(l1_actors, cam1)
    draw_actor_list(l2_actors, cam2)

    eff_font = font_path or bp.get("meta", {}).get("font") or "Inter-ExtraBold.ttf"

    for idx, f in enumerate(scene.get("fx", [])):
        kind = f["kind"]
        if kind == "stack_pile":
            draw_stack_pile(canvas, f, local_t, sprites, cam2 if f.get("layer", 2) == 2 else cam1, W, H, seed=seed + idx)
            continue
        if not (f.get("start", 0.0) <= local_t <= f.get("end", dur)):
            continue
        if kind == "rain":
            draw_rain(canvas, global_t, f, seed=seed + idx)
        elif kind == "particle_rain":
            draw_particle_rain(canvas, f, local_t, sprites, W, H, seed=seed + idx)
        elif kind == "comic_fx":
            if str(f.get("effect") or "sweat_drops").lower() == "sweat_drops":
                draw_compact_sweat_drops(canvas, f, local_t, actors_map, sprites_meta, cam2, W, H, cam_layers=(cam1, cam2))
            else:
                draw_comic_fx(canvas, f, local_t, actors_map, sprites_meta, cam2, W, H, font_path=eff_font, cam_layers=(cam1, cam2))
        elif kind == "glow":
            gx, gy = world_to_screen(f.get("wx", 0.5), f.get("wy", 0.5), cam1, W, H)
            draw_glow(canvas, gx, gy, f.get("r_frac", 0.08) * H * cam1[0], hex2rgb(f.get("color", "#D97706")), f.get("alpha", 0.35))
        elif kind == "puff":
            px_w, py_w = world_to_screen(f.get("wx", 0.5), f.get("wy", 0.5), cam1, W, H)
            u = (local_t - f.get("start", 0.0)) / max(f.get("end", dur) - f.get("start", 0.0), 1e-3)
            draw_puff(canvas, px_w, py_w, u, f.get("size_frac", 0.06) * H, seed=seed + idx)
        elif kind == "trail":
            t_cam = cam2 if (f.get("actor_id") and actors_map.get(f["actor_id"], {}).get("layer", 1) == 2) else cam1
            draw_trail(canvas, f, local_t, t_cam, actors_map, sprites_meta, W, H)
        elif kind == "grid_multiply":
            draw_grid_multiply(canvas, f, local_t, sprites, cam1, W, H, seed=seed + idx)
        elif kind == "shelf_deplete":
            draw_shelf_deplete(canvas, f, local_t, sprites, cam1, W, H, seed=seed + idx)
        elif kind == "map_route":
            draw_map_route(canvas, f, local_t, sprites, cam1, W, H, seed=seed + idx)
        elif kind == "red_string":
            draw_red_string(canvas, f, local_t, actors_map, sprites_meta, cam2, W, H, cam_layers=(cam1, cam2))
        elif kind == "smoke_plume":
            draw_procedural_smoke_plume(canvas, f, local_t, W, H, seed=seed + idx)
        elif kind == "recoil_blast":
            draw_recoil_blast(canvas, f, local_t, W, H, seed=seed + idx)
        elif kind == "split_fracture":
            sp_ref = sprites.get(f.get("sprite"))
            if sp_ref and sp_ref.get("frames"):
                draw_split_fracture(canvas, sp_ref["frames"][0], f, local_t, W, H, seed=seed + idx)
        elif kind == "ambient_motes":
            draw_ambient_motes(canvas, local_t, f, seed=seed + idx)

    if scene.get("custom_hook"):
        _run_hook(scene["custom_hook"])
    if isinstance(chooks, dict) and chooks.get("post_actors"):
        _run_hook(chooks["post_actors"])

    draw_actor_list(l3_actors, cam2)
    for ch in scene.get("charts", []):
        draw_bars(canvas, ch, local_t)
    for card in scene.get("cards", []):
        draw_motion_card(canvas, card, local_t, eff_font, sprites, actors_map, sprites_meta, cam2, W, H, cam_layers=(cam1, cam2))

    for idx, f in enumerate(scene.get("fx", [])):
        kind = f["kind"]
        if not (f.get("start", 0.0) <= local_t <= f.get("end", dur)):
            continue
        if kind == "earthquake":
            draw_earthquake(canvas, f, local_t, W, H, seed=seed + idx)
        elif kind == "paparazzi_flash":
            draw_paparazzi_flash(canvas, f, local_t, W, H, seed=seed + idx)
        elif kind == "speed_lines":
            draw_speed_lines(canvas, f, local_t, W, H, seed=seed + idx)
        elif kind == "vignette_pulse":
            draw_vignette_pulse(canvas, f, local_t, W, H)

    if isinstance(chooks, dict) and chooks.get("post_cards"):
        _run_hook(chooks["post_cards"])
    return canvas


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("blueprint", help="path to animation_blueprint.json")
    ap.add_argument("--assets-dir", default="", help="base directory for relative asset paths")
    ap.add_argument("--out", default="silent.mp4", help="output video path")
    ap.add_argument("--events", help="optional path to write frame-snapped events.json")
    ap.add_argument("--scene", help="render only a single scene id (fast preview)")
    ap.add_argument("--scale", type=float, default=1.0, help="resolution multiplier")
    ap.add_argument("--font", default=None, help="TTF font path for subtitles/cards")
    ap.add_argument("--force", action="store_true", help="render even if validate_blueprint reports errors")
    a = ap.parse_args()

    with open(a.blueprint, "r", encoding="utf-8") as f:
        bp = json.load(f)

    eff_font = a.font or bp.get("meta", {}).get("font") or "Inter-ExtraBold.ttf"
    errors, warnings, stats = lint(bp, a.assets_dir or None, font_path=eff_font)
    for w in warnings:
        print("WARN ", w)
    for e in errors:
        print("ERROR", e)
    print("STATS", json.dumps(stats))
    if errors and not a.force:
        sys.exit(f"Aborting render: {len(errors)} validation error(s). Fix them or pass --force.")

    meta = bp["meta"]
    fps = int(meta["fps"])
    base_w, base_h = meta["size"]
    W = max(16, int(round(base_w * a.scale)) // 2 * 2)
    H = max(16, int(round(base_h * a.scale)) // 2 * 2)

    plates, sprites = load_assets(bp, a.assets_dir)
    _prop_errs, _prop_warns = check_proportions_and_poses(bp, loaded_sprites=sprites)
    for _pw in _prop_warns:
        print(f"[RENDER WARN] {_pw}", file=sys.stderr)
    for _pe in _prop_errs:
        print(f"[RENDER PROPORTION/POSE ERROR] {_pe}", file=sys.stderr)
    if _prop_errs and not a.force:
        sys.exit(f"Aborting render: {len(_prop_errs)} proportion/pose error(s). Fix them or pass --force.")

    wins = scene_windows(bp)
    scenes = bp["scenes"]
    tail_s = float(meta.get("tail_s", 0.20 if meta.get("format") == "A" else 0.0))
    if meta.get("format") == "A":
        tail_s = min(tail_s, 0.25)
    if wins and tail_s > 0:
        last_dur = wins[-1]["vend"] - wins[-1]["vstart"]
        eff_tail = min(tail_s, max(0.0, 2.0 - last_dur))
        wins[-1]["trans_start"] += eff_tail
        wins[-1]["vend"] += eff_tail

    total_runtime = wins[-1]["vend"] if wins else float(meta["runtime_s"])
    grid_cache = {}
    custom_fx = load_custom_fx_module(a.blueprint, bp)
    fx_state = {}
    resolved_disint = resolve_disint_sprites(bp)
    subtitles = list(iter_subtitles(bp, wins))
    wins_by_id = {w["id"]: w for w in wins}
    sub_cache = {}

    match_single = None
    if a.scene:
        match = [(s, w) for s, w in zip(scenes, wins) if s["id"] == a.scene]
        if not match:
            sys.exit(f"Scene '{a.scene}' not found in blueprint.")
        match_single = match[0]
        w_m = match_single[1]
        t_start = w_m["vstart"]
        t_end = w_m["trans_start"] if w_m["trans_start"] > w_m["vstart"] else w_m["vend"]
    else:
        t_start, t_end = 0.0, total_runtime

    n_frames = max(1, int(round((t_end - t_start) * fps)))
    log_path = os.path.splitext(a.out)[0] + "_ffmpeg.log"

    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{W}x{H}", "-r", str(fps), "-pix_fmt", "rgb24", "-i", "pipe:0",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart", a.out,
    ]
    with open(log_path, "w", encoding="utf-8") as logf:
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=logf)
        try:
            for f_idx in range(n_frames):
                global_t = t_start + f_idx / fps
                if match_single is not None:
                    active = [match_single]
                else:
                    active = [(s, w) for s, w in zip(scenes, wins) if w["vstart"] - 1e-6 <= global_t <= w["vend"] + 1e-6]
                    if not active:
                        active = [(scenes[-1], wins[-1])]
                if len(active) == 1:
                    s0, w0 = active[0]
                    frame = render_scene_frame(s0, w0, global_t, bp, plates, sprites, grid_cache, resolved_disint, W, H, font_path=eff_font, custom_fx=custom_fx, fx_state=fx_state)
                else:
                    (s_out, w_out), (s_in, w_in) = active[-2], active[-1]
                    u = max(0.0, min(1.0, (global_t - w_out["trans_start"]) / max(w_out["trans_dur"], 1e-6)))
                    img_a = render_scene_frame(s_out, w_out, global_t, bp, plates, sprites, grid_cache, resolved_disint, W, H, font_path=eff_font, custom_fx=custom_fx, fx_state=fx_state)
                    img_b = render_scene_frame(s_in, w_in, global_t, bp, plates, sprites, grid_cache, resolved_disint, W, H, font_path=eff_font, custom_fx=custom_fx, fx_state=fx_state)
                    frame = TRANSITIONS.get(w_out["type"], TRANSITIONS["crossfade"])(img_a, img_b, u)
                render_subtitles_on_frame(frame, global_t, active, wins_by_id, subtitles, sub_cache, eff_font, W, H)
                proc.stdin.write(frame.tobytes())
        finally:
            if proc.stdin:
                proc.stdin.close()
            if proc.wait() != 0:
                sys.exit(f"FFmpeg failed. Check {log_path}")

    print(f"Rendered {n_frames} frames ({W}x{H} @ {fps}fps) -> {a.out}")
    if a.events:
        ev = sorted(derive_events(bp) + derive_card_events(bp), key=lambda x: x["t"])
        with open(a.events, "w", encoding="utf-8") as ef:
            json.dump(ev, ef, indent=2)
        print(f"Exported {len(ev)} audio cues -> {a.events}")


if __name__ == "__main__":
    main()
