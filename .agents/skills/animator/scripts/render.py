#!/usr/bin/env python3
"""
render.py - 2.5D programmatic video renderer for the Honey Badger Stickman pipeline.

Reads animation_blueprint.json, validates it via validate_blueprint.lint(), keys #FF00FF
sprites (including Google Flow PNG/JPG exports), composites Layer 0 / Layer 1 / Layer 2 +
Honey Badger + Rhubarb Lip Sync + procedural motion cards (doc_card, flip_counter,
comic_bubble) + particle_rain/stack_pile FX + crisp dark-outlined word-synced subtitles +
transitions, pipes raw RGB frames directly to FFmpeg (zero temp PNGs), and exports
frame-snapped events.json for audio-designer.

Usage:
  # Full production render + audio events export:
  python render.py animation_blueprint.json --assets-dir assets --out silent.mp4 --events events.json

  # Fast single-scene half-res preview:
  python render.py animation_blueprint.json --assets-dir assets --scene s01 --scale 0.5 --out preview_s01.mp4

Needs: opencv-python, numpy, pillow, ffmpeg on PATH.
"""
import argparse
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
    blink_times,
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
    load_mouth_cues,
    mouth_at,
    normalize_camera,
    premult,
    render_text,
    sample_plate,
    scene_windows,
    subtitle_pose,
    world_to_screen,
    xform,
)
from chroma import is_paper_border, key_magenta, key_paper, magenta_score, read_rgb, read_unchanged, slice_sheet
import motion_cards as _mc_mod
from card_3d import install_3d_cards
install_3d_cards(_mc_mod)
from motion_cards import (
    derive_card_events,
    draw_comic_fx,
    draw_paparazzi_flash,
    draw_earthquake,
    draw_red_string,
    draw_speed_lines,
    draw_vignette_pulse,
    draw_grid_multiply,
    draw_map_route,
    draw_motion_card,
    draw_particle_rain,
    draw_shelf_deplete,
    draw_stack_pile,
)
from validate_blueprint import lint


def load_custom_fx_module(blueprint_path, bp):
    """Optionally load a per-video custom_fx.py plugin for 1-2 bespoke hero gags.
    Looks for meta.custom_fx or a sibling custom_fx.py next to animation_blueprint.json."""
    cand = (bp.get("meta") or {}).get("custom_fx")
    bp_dir = os.path.dirname(os.path.abspath(blueprint_path))
    if cand:
        full = cand if os.path.isabs(cand) else os.path.join(bp_dir, cand)
    else:
        full = os.path.join(bp_dir, "custom_fx.py")
    if not os.path.exists(full):
        return None
    spec = importlib.util.spec_from_file_location("project_custom_fx", full)
    if spec is None or spec.loader is None:
        return None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load_rgba_sprite(full_path, key_mode="auto", crop=True):
    """Load a PNG/JPG/WEBP sprite as straight RGBA uint8 (auto-detecting alpha, paper, or #FF00FF)."""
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
    if is_paper_border(rgb):
        return key_paper(rgb, crop=crop)
    return key_magenta(rgb, crop=crop)


def load_plate_mid(full_path, has_sky):
    """Load Layer 1 plate; when Layer 0 sky exists, preserve alpha or key #FF00FF sky cutouts without cropping."""
    if not has_sky:
        return read_rgb(full_path)
    im = read_unchanged(full_path)
    if im is not None and im.ndim == 3 and im.shape[2] == 4 and (im[:, :, 3] < 250).any():
        rgba = cv2.cvtColor(im, cv2.COLOR_BGRA2RGBA)
        return premult(rgba)
    rgb = read_rgb(full_path)
    if (magenta_score(rgb) > 40).any():
        return premult(key_magenta(rgb, crop=False))
    alpha = np.full(rgb.shape[:2] + (1,), 255, dtype=np.uint8)
    return premult(np.concatenate([rgb, alpha], axis=-1))


def load_assets(bp, assets_dir):
    """Preload and premultiply all plates, sprites, 4-frame sheets, and Rhubarb mouths."""
    plates = {}
    for pid, pl in bp.get("assets", {}).get("plates", {}).items():
        base_path = os.path.join(assets_dir, pl["path"]) if assets_dir else pl["path"]
        sky_img = None
        if pl.get("sky_path"):
            sp = os.path.join(assets_dir, pl["sky_path"]) if assets_dir else pl["sky_path"]
            sky_img = read_rgb(sp)
        plates[pid] = {
            "meta": pl,
            "mid": load_plate_mid(base_path, sky_img is not None),
            "sky": sky_img,
        }

    sprites = {}
    for sid, sp in bp.get("assets", {}).get("sprites", {}).items():
        full_path = os.path.join(assets_dir, sp["path"]) if assets_dir else sp["path"]
        key_mode = sp.get("key", "auto")
        if sp.get("type") == "sheet4":
            rgb = read_rgb(full_path)
            raw_frames = slice_sheet(rgb, frames=4)
            frames = [premult(f) for f in raw_frames]
        else:
            rgba = load_rgba_sprite(full_path, key_mode=key_mode)
            frames = [premult(rgba)]
        if frames:
            fh, fw = frames[0].shape[:2]
            sp.setdefault("aspect", round(fw / max(float(fh), 1.0), 4))
            if "neck_uv" not in sp:
                # Torso-centered collar detection (immune to raised hands/props; matches asset_qc.detect_neck_anchor)
                a_ch = frames[0][:, :, 3] > 40
                ys, xs = np.where(a_ch)
                if len(ys) > 0:
                    top_y, bot_y = int(ys.min()), int(ys.max())
                    bh = max(1, bot_y - top_y)
                    ty0 = min(fh - 1, top_y + int(bh * 0.25))
                    ty1 = min(fh, top_y + max(ty0 - top_y + 6, int(bh * 0.55)))
                    _, torso_xs = np.where(a_ch[ty0:ty1, :])
                    torso_cx = float(np.median(torso_xs)) if len(torso_xs) else fw * 0.5
                    torso_w = float(np.percentile(torso_xs, 92) - np.percentile(torso_xs, 8)) if len(torso_xs) >= 10 else fw * 0.55
                    col_half = max(6, int(torso_w * 0.13))
                    cx0 = max(0, int(torso_cx) - col_half)
                    cx1 = min(fw, int(torso_cx) + col_half + 1)
                    center_ys, _ = np.where(a_ch[:, cx0:cx1])
                    if len(center_ys) >= 4:
                        collar_top = int(center_ys.min())
                        band_end = min(fh, collar_top + max(6, int(bh * 0.06)))
                        _, c_top_xs = np.where(a_ch[collar_top:band_end, cx0:cx1])
                        nx = (float(cx0 + np.median(c_top_xs)) if len(c_top_xs) else torso_cx) / max(float(fw), 1.0)
                        ny = float(collar_top + max(2, int(bh * 0.025))) / max(float(fh), 1.0)
                    else:
                        band_end = min(fh, top_y + max(6, int(bh * 0.06)))
                        _, top_xs = np.where(a_ch[top_y:band_end, :])
                        nx = (float(np.median(top_xs)) if len(top_xs) else fw * 0.5) / max(float(fw), 1.0)
                        ny = float(top_y + max(2, int(bh * 0.02))) / max(float(fh), 1.0)
                    sp["neck_uv"] = [round(nx, 4), round(ny, 4)]
        sprites[sid] = {"meta": sp, "frames": frames}

    mouths = {}
    for mset, mapping in bp.get("assets", {}).get("mouths", {}).items():
        mouths[mset] = {}
        for code, rel_path in mapping.items():
            full_path = os.path.join(assets_dir, rel_path) if assets_dir else rel_path
            mouths[mset][code] = premult(load_rgba_sprite(full_path, key_mode="auto"))

    return plates, sprites, mouths


def render_narrator(canvas, narr, local_t, global_t, cam2, sprites, mouths, cues, blinks, W, H):
    if not narr or not narr.get("present"):
        return
    pose_id = narr["pose"]
    for pc in sorted(narr.get("pose_changes", []), key=lambda x: x["at"]):
        if local_t >= pc["at"] and pc.get("pose"):
            pose_id = pc["pose"]

    # Deterministic blink swap (0.11s duration)
    blink_pose = narr.get("blink_pose")
    if blink_pose and blink_pose in sprites:
        for bt in blinks:
            if 0.0 <= global_t - bt <= 0.11:
                pose_id = blink_pose
                break

    sp_entry = sprites[pose_id]
    sp_meta = sp_entry["meta"]
    spr_img = sp_entry["frames"][0]
    sh, sw = spr_img.shape[:2]

    px_scale = H / 720.0
    breath_y = 3.0 * px_scale * math.sin(2 * math.pi * 0.45 * global_t)
    tilt_deg = 1.6 * math.sin(2 * math.pi * 0.28 * global_t)

    wx = narr.get("wx", 0.22)
    wy = narr.get("wy", 0.96)
    n_scale = narr.get("scale", 1.0)
    flip = bool(narr.get("flip", False))

    if narr.get("screen_locked", False):
        bx, by = wx * W, wy * H
        z_eff = 1.0
    else:
        bx, by = world_to_screen(wx, wy, cam2, W, H)
        z_eff = cam2[0]

    th = sp_meta["world_h"] * n_scale * z_eff * H
    tw = th * (sw / max(sh, 1))
    anchor = narr.get("anchor") or sp_meta.get("anchor") or [0.5, 1.0]

    # Contact shadow stays grounded under feet while body breathes (skip if pose has baked shadow)
    if not sp_meta.get("has_baked_shadow"):
        draw_shadow(canvas, bx, by, tw * 0.32, max(2, th * 0.04), 0.28)

    # Optional mad aura behind narrator
    mood_fx = narr.get("mood_fx")
    if mood_fx and mood_fx in sprites:
        fx_img = sprites[mood_fx]["frames"][0]
        fh, fw = fx_img.shape[:2]
        f_th = th * 1.18
        f_tw = f_th * (fw / max(fh, 1))
        pulse = 1.0 + 0.04 * math.sin(2 * math.pi * 6.0 * global_t)
        f_out, fax, fay = xform(fx_img, f_tw * pulse, f_th * pulse, [0.5, 0.95], angle=-tilt_deg * 0.5)
        from animlib import blit
        blit(canvas, f_out, bx - fax, by + breath_y - fay, alpha=0.92)

    body_out, bax, bay = xform(spr_img, tw, th, anchor, angle=tilt_deg, flip=flip)
    from animlib import blit
    blit(canvas, body_out, bx - bax, by + breath_y - bay, alpha=1.0)

    # Rhubarb Lip Sync mouth overlay ONLY when active pose explicitly has mouthless=true AND head anchor
    mset_name = narr.get("mouth_set")
    head = sp_meta.get("head")
    if sp_meta.get("mouthless") is True and mset_name and mset_name in mouths and head:
        phoneme = mouth_at(cues, global_t)
        m_dict = mouths[mset_name]
        m_img = m_dict.get(phoneme)
        if m_img is None:
            m_img = m_dict.get("X")
        if m_img is not None:
            mh, mw = m_img.shape[:2]
            hx = (1.0 - head["x"]) if flip else head["x"]
            hy = head["y"]
            dx = (hx - anchor[0]) * tw
            dy = (hy - anchor[1]) * th
            rad = math.radians(tilt_deg)
            rx = dx * math.cos(rad) - dy * math.sin(rad)
            ry = dx * math.sin(rad) + dy * math.cos(rad)

            target_mw = head.get("w", 0.22) * tw
            target_mh = target_mw * (mh / max(mw, 1))
            m_out, max_x, max_y = xform(m_img, target_mw, target_mh, [0.5, 0.5], angle=tilt_deg, flip=flip)
            blit(canvas, m_out, bx + rx - max_x, by + breath_y + ry - max_y, alpha=1.0)


def resolve_disint_sprites(bp):
    """Map (scene_id, actor_id) -> inherited sprite_id for DISINTEGRATE actors that omit sprite."""
    formed = {}
    resolved = {}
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
    """Render crisp, zero-fade word-synced subtitles[] with thick solid dark outline."""
    if not subtitles:
        return
    from animlib import blit

    active_subs = [
        (idx, sub) for idx, sub in enumerate(subtitles)
        if sub["start"] <= global_t <= sub["end"]
    ]
    if not active_subs:
        return

    scene_mood = None
    vmode = "STAGE"
    if active_scenes:
        s0 = active_scenes[0][0]
        scene_mood = s0.get("mood_accent")
        vmode = s0.get("visual_mode", "STAGE")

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
            frac = max(0.0, min(0.999, (global_t - sub["start"]) / dur))
            active_word_idx = int(frac * len(tokens))

        cache_key = (idx, active_word_idx, is_full_art, scene_mood)
        if cache_key not in sub_cache:
            px = max(12, int(round(H * sub.get("size_frac", normal_frac))))
            sw_stroke = max(4, int(px * 0.16))
            color = sub.get("color") or (255, 255, 255, 255)
            stroke_fill = (16, 16, 16, 255)
            accent = sub.get("accent") or scene_mood or "#C62828"
            active_color = "#FFD166"
            active_stroke_fill = (16, 16, 16, 255)
            sub_cache[cache_key] = render_text(
                sub["text"],
                sub.get("font") or font_path,
                px,
                color=color,
                accent_word=sub.get("accent_word"),
                accent=accent,
                active_color=active_color,
                active_stroke_fill=active_stroke_fill,
                highlight_stroke_fill=(16, 16, 16, 255),
                chip=hex2rgb(sub["chip"]) + (225,) if isinstance(sub.get("chip"), str) else sub.get("chip"),
                active_idx=active_word_idx,
                highlight_words=sub.get("highlight_words"),
                stroke_fill=stroke_fill,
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
    padded = cv2.copyMakeBorder(a_ch, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=0)
    blurred = cv2.GaussianBlur(padded, (k, k), 0)
    sh = np.zeros((blurred.shape[0], blurred.shape[1], 4), dtype=np.uint8)
    sh[:, :, 3] = blurred
    blit(canvas, sh, x + ox - pad, y + oy - pad, alpha=alpha, clip_rect=clip_rect)


def render_scene_frame(
    scene, win, global_t, bp, plates, sprites, mouths, cues, blinks, grid_cache, resolved_disint, W, H, font_path=None, custom_fx=None, fx_state=None
):
    from animlib import blit

    local_t = max(0.0, global_t - win["vstart"])
    dur = max(win["vend"] - win["vstart"], 1e-3)
    keys = normalize_camera(scene.get("camera"), dur)
    z, px, py = cam_at(keys, local_t)
    sdx, sdy = cam_shake_offset((scene.get("camera") or {}).get("shakes") if isinstance(scene.get("camera"), dict) else None, local_t, H)
    px, py = px + sdx, py + sdy

    cam0 = cam_state(z, px, py, LAYER_FACTOR[0])
    cam1 = cam_state(z, px, py, LAYER_FACTOR[1])
    cam2 = cam_state(z, px, py, LAYER_FACTOR[2])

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
            mid_rgba = sample_plate(plate_entry["mid"], cam1, W, H)
            blit(canvas, mid_rgba, 0, 0, alpha=1.0)
        else:
            canvas = sample_plate(plate_entry["mid"], cam1, W, H)
    canvas = apply_plate_fx(canvas, scene.get("plate_fx"))

    actors = scene.get("actors", [])
    actors_map = {a["id"]: a for a in actors}
    sprites_meta = {k: v["meta"] for k, v in sprites.items()}
    seed = bp["meta"].get("seed", 1)

    cam_map = {0: cam0, 1: cam1, 2: cam2, 3: cam2}
    l1_actors = sorted([a for a in actors if a.get("layer", 1) == 1], key=lambda a: (a.get("z_index", 0), a.get("wy", 0.5)))
    l2_actors = sorted([a for a in actors if a.get("layer", 1) == 2], key=lambda a: (a.get("z_index", 0), a.get("wy", 0.5)))
    l3_actors = sorted([a for a in actors if a.get("layer", 1) == 3], key=lambda a: (a.get("z_index", 0), a.get("wy", 0.5)))

    def _run_hook(hook_name):
        if custom_fx is not None and hook_name and hasattr(custom_fx, hook_name):
            fn = getattr(custom_fx, hook_name)
            fn(canvas, local_t, dur, cam1, sprites, actors_map, scene, W, H, fx_state if fx_state is not None else {})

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

            # Fix 40% head-neck parallax drift: attached actors inherit their parent's camera factor
            eff_cam = cam_map.get(st["cam_layer_override"], cam_layer) if st.get("cam_layer_override") is not None else cam_layer

            bx, by_ground = world_to_screen(st["wx"], st["wy"], eff_cam, W, H)
            th = sp_meta["world_h"] * st["scale"] * eff_cam[0] * H
            tw = th * (sw / max(sh, 1))
            by = by_ground + st["yoff"] + st.get("rise_frac", 0.0) * th
            is_center = (a["class"] == "ROTATE_CENTER") or bool(a.get("orient_to_path"))
            default_anchor = [0.5, 0.5] if is_center else [0.5, 1.0]
            anchor = st.get("anchor_override") or a.get("anchor") or sp_meta.get("anchor") or default_anchor
            clip_rect = _resolve_clip_rect(a, st)

            # Optional motion-blur ghost trail on fast moves (curiousmotionz cup lift / bell ring / pose burst)
            mg = a.get("motion_ghost")
            if mg and st["disint"] is None:
                mg_steps = int(mg.get("steps", 3)) if isinstance(mg, dict) else 3
                mg_dt = float(mg.get("dt", 0.04)) if isinstance(mg, dict) else 0.04
                mg_alpha = float(mg.get("alpha", 0.34)) if isinstance(mg, dict) else 0.34
                for gi in range(mg_steps, 0, -1):
                    gt = max(0.0, local_t - gi * mg_dt)
                    gst = eval_actor(a, gt, actors_map, sprites_meta, H, W=W)
                    if not gst["visible"]:
                        continue
                    g_cam = cam_map.get(gst["cam_layer_override"], cam_layer) if gst.get("cam_layer_override") is not None else cam_layer
                    gbx, gby_g = world_to_screen(gst["wx"], gst["wy"], g_cam, W, H)
                    gth = sp_meta["world_h"] * gst["scale"] * g_cam[0] * H
                    gtw = gth * (sw / max(sh, 1))
                    gby = gby_g + gst["yoff"] + gst.get("rise_frac", 0.0) * gth
                    gimg, gax, gay = xform(src, gtw, gth, anchor, angle=gst["angle"], flip=gst["flip"], sx=gst["sx"], sy=gst["sy"])
                    ga = mg_alpha * (1.0 - (gi - 1) / max(mg_steps, 1)) * gst["alpha"]
                    blit(canvas, gimg, gbx - gax, gby - gay, alpha=ga, clip_rect=clip_rect)

            img, ax, ay = xform(
                src, tw, th, anchor, angle=st["angle"], flip=st["flip"], sx=st["sx"], sy=st["sy"]
            )
            # Living secondary animation for characters & heads (prevents frozen cutout look)
            role_live = a.get("role", "")
            att_live = a.get("attach_to")
            is_head_live = (role_live == "character_head") or (isinstance(att_live, dict) and bool(att_live.get("use_neck_uv")))
            has_speaking_cfg = bool(a.get("speaking", False)) or bool(a.get("speaking_windows"))
            if (role_live in ("character", "character_head") or is_head_live or has_speaking_cfg) and not a.get("static", False):
                ph_id = (zlib.crc32(a["id"].encode()) % 1000) / 100.0
                # 1. Speaking jaw-bob / rhythmic mouth-talk animation when speaking=True or within speaking_windows
                is_speaking = bool(a.get("speaking", False))
                if not is_speaking and a.get("speaking_windows"):
                    is_speaking = any(float(w0) <= local_t <= float(w1) for w0, w1 in a["speaking_windows"])
                if (is_head_live or has_speaking_cfg) and is_speaking:
                    talk_wave = abs(math.sin(2.0 * math.pi * 4.8 * global_t + ph_id))
                    sy_talk = 1.0 + 0.045 * talk_wave
                    sx_talk = 1.0 - 0.018 * talk_wave
                    old_h_t, old_w_t = img.shape[:2]
                    nh_t = max(2, int(round(old_h_t * sy_talk)))
                    nw_t = max(2, int(round(old_w_t * sx_talk)))
                    img = cv2.resize(img, (nw_t, nh_t), interpolation=cv2.INTER_LINEAR)
                    ay = ay * (nh_t / max(1.0, float(old_h_t)))
                    ax = ax * (nw_t / max(1.0, float(old_w_t)))
                    by -= 3.5 * (H / 1920.0) * talk_wave
                # 2. Periodic natural eye-blink micro-squash on character_head every ~3.2s
                if is_head_live and a.get("blink", True):
                    blink_cyc = (global_t + ph_id) % 3.2
                    if blink_cyc < 0.09:
                        b_k = math.sin(math.pi * (blink_cyc / 0.09))
                        old_h_b = img.shape[0]
                        nh_b = max(2, int(round(old_h_b * (1.0 - 0.04 * b_k))))
                        img = cv2.resize(img, (img.shape[1], nh_b), interpolation=cv2.INTER_LINEAR)
                        ay = ay * (nh_b / max(1.0, float(old_h_b)))
                # 3. Synced living breath on character body AND attached head (prevents neck separation)
                if role_live == "character":
                    breath = math.sin(2.0 * math.pi * 0.55 * global_t + ph_id)
                    by += 2.2 * (H / 1920.0) * breath
                elif is_head_live and isinstance(att_live, dict) and att_live.get("id") in actors_map:
                    p_act_b = actors_map[att_live["id"]]
                    if p_act_b.get("role", "") == "character" and not p_act_b.get("static", False):
                        p_ph = (zlib.crc32(p_act_b["id"].encode()) % 1000) / 100.0
                        by += 2.2 * (H / 1920.0) * math.sin(2.0 * math.pi * 0.55 * global_t + p_ph)

            if st.get("tint"):
                img = apply_tint_pm(img, st["tint"])

            plate_ground_y = float(plate_entry["meta"].get("ground_y", 0.80))
            y_bot_norm = st["wy"] + (1.0 - float(anchor[1])) * sp_meta["world_h"] * st["scale"]
            is_grounded = abs(y_bot_norm - plate_ground_y) <= 0.08
            allow_shadow = (
                is_grounded
                and not bool(a.get("airborne"))
                and not bool(sp_meta.get("has_baked_shadow"))
                and (a["class"] != "ROTATE_CENTER")
                and not bool(a.get("orient_to_path"))
            )
            if a.get("shadow", True) and allow_shadow and st["disint"] is None:
                by_shadow = by_ground + (1.0 - float(anchor[1])) * th
                draw_shadow(
                    canvas,
                    bx,
                    by_shadow,
                    tw * 0.34 * st["shadow_k"],
                    max(2, th * 0.045 * st["shadow_k"]),
                    0.28 * st["alpha"] * st["shadow_k"],
                )

            role_cur = a.get("role", "")
            if a.get("cutout_shadow", True) and role_cur in ("character", "character_head", "prop") and not bool(sp_meta.get("has_baked_shadow")) and st["disint"] is None:
                _blit_cutout_shadow(canvas, img, bx - ax, by - ay, alpha=0.25 * st["alpha"], ox=int(a.get("shadow_ox", 10)), oy=int(a.get("shadow_oy", 14)), blur_k=19, clip_rect=clip_rect)

            if a.get("reflect") and st["disint"] is None and not st.get("clip_ground"):
                refl = np.ascontiguousarray(img[::-1])
                blit(canvas, refl, bx - ax, by_ground - (img.shape[0] - ay), alpha=0.22 * st["alpha"])

            if st["disint"] is not None and st["disint"]["t_rel"] >= 0:
                key = (scene["id"], a["id"])
                if key not in grid_cache:
                    grid_cache[key] = chunk_params(a, seed)
                draw_disint(
                    canvas,
                    img,
                    ax,
                    ay,
                    bx,
                    by,
                    st["disint"]["t_rel"],
                    grid_cache[key],
                    H,
                    W,
                    style=st["disint"].get("style", "shatter_fall"),
                    fold_deg=st["disint"].get("fold_deg", 18.0),
                    seed=zlib.crc32(a["id"].encode()) + seed,
                )
            else:
                clip_y = (
                    by_ground
                    if (st.get("clip_ground") and not bool(a.get("airborne")) and abs(y_bot_norm - plate_ground_y) <= 0.12)
                    else None
                )
                blit(
                    canvas,
                    img,
                    bx - ax,
                    by - ay,
                    alpha=st["alpha"],
                    clip_bottom_y=clip_y,
                    clip_rect=clip_rect,
                )

            if st["land_t"] is not None:
                tau_puff = local_t - st["land_t"]
                if 0.0 <= tau_puff <= 0.55:
                    p_seed = zlib.crc32(a["id"].encode()) + seed
                    draw_puff(canvas, bx, by_ground, tau_puff / 0.55, size_px=max(14, tw * 0.22), seed=p_seed)

    draw_actor_list(l1_actors, cam1)
    draw_actor_list(l2_actors, cam2)

    render_narrator(canvas, scene.get("narrator"), local_t, global_t, cam2, sprites, mouths, cues, blinks, W, H)

    eff_font = font_path or bp.get("meta", {}).get("font") or "Inter-ExtraBold.ttf"

    # Procedural FX (including comic_fx, particle_rain, and stack_pile)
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
            draw_comic_fx(canvas, f, local_t, actors_map, sprites_meta, cam2, W, H, font_path=eff_font, cam_layers=(cam1, cam2))
        elif kind == "glow":
            gx, gy = world_to_screen(f.get("wx", 0.5), f.get("wy", 0.5), cam1, W, H)
            draw_glow(
                canvas,
                gx,
                gy,
                f.get("r_frac", 0.08) * H * cam1[0],
                hex2rgb(f.get("color", "#D97706")),
                f.get("alpha", 0.35),
            )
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

    if scene.get("custom_hook"):
        _run_hook(scene["custom_hook"])
    if isinstance(chooks, dict) and chooks.get("post_actors"):
        _run_hook(chooks["post_actors"])

    # Layer 3 foreground occluders (tables, counters, monitors, bars, doors)
    draw_actor_list(l3_actors, cam2)

    # Growing bar charts
    for ch in scene.get("charts", []):
        draw_bars(canvas, ch, local_t)

    # Procedural story-native motion cards (doc_card, phone_ui, calendar_grid, vs_split, flip_counter, comic_bubble)
    for card in scene.get("cards", []):
        draw_motion_card(canvas, card, local_t, eff_font, sprites, actors_map, sprites_meta, cam2, W, H, cam_layers=(cam1, cam2))

    # Full-screen camera/post viral FX run AFTER Layer 3 occluders & cards so desks/bars shake and sit beneath flashes/vignette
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
    ap.add_argument("--events", help="optional path to write frame-snapped events.json for audio-designer")
    ap.add_argument("--scene", help="render only a single scene id (fast preview)")
    ap.add_argument("--scale", type=float, default=1.0, help="resolution multiplier (e.g. 0.5 for fast preview)")
    ap.add_argument("--font", default=None, help="TTF font path for subtitles/cards (overrides meta.font)")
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

    plates, sprites, mouths = load_assets(bp, a.assets_dir)
    rhubarb_path = meta.get("rhubarb_json")
    if rhubarb_path and not os.path.exists(rhubarb_path):
        bp_rel = os.path.join(os.path.dirname(os.path.abspath(a.blueprint)), rhubarb_path)
        if os.path.exists(bp_rel):
            rhubarb_path = bp_rel
        elif a.assets_dir:
            ad_rel = os.path.join(a.assets_dir, rhubarb_path)
            if os.path.exists(ad_rel):
                rhubarb_path = ad_rel
    cues = load_mouth_cues(rhubarb_path) if meta.get("lipsync") and rhubarb_path else None

    wins = scene_windows(bp)
    scenes = bp["scenes"]
    tail_s = float(meta.get("tail_s", 0.20 if meta.get("format") == "A" else 0.0))
    if wins and tail_s > 0:
        last_dur = wins[-1]["vend"] - wins[-1]["vstart"]
        eff_tail = min(tail_s, max(0.0, 2.0 - last_dur))
        wins[-1]["trans_start"] += eff_tail
        wins[-1]["vend"] += eff_tail

    total_runtime = wins[-1]["vend"] if wins else float(meta["runtime_s"])
    blinks = blink_times(meta.get("seed", 1), total_runtime + 1.0)
    grid_cache = {}
    custom_fx = load_custom_fx_module(a.blueprint, bp)
    fx_state = {}
    resolved_disint = resolve_disint_sprites(bp)
    subtitles = list(iter_subtitles(bp, wins))
    wins_by_id = {w["id"]: w for w in wins}
    sub_cache = {}
    sub_font = eff_font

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
        "ffmpeg",
        "-y",
        "-hide_banner",
        "-f",
        "rawvideo",
        "-vcodec",
        "rawvideo",
        "-s",
        f"{W}x{H}",
        "-r",
        str(fps),
        "-pix_fmt",
        "rgb24",
        "-i",
        "pipe:0",
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        a.out,
    ]

    with open(log_path, "w", encoding="utf-8") as logf:
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=logf)
        try:
            for f_idx in range(n_frames):
                global_t = t_start + f_idx / fps
                if match_single is not None:
                    active = [match_single]
                else:
                    active = [
                        (s, w)
                        for s, w in zip(scenes, wins)
                        if w["vstart"] - 1e-6 <= global_t <= w["vend"] + 1e-6
                    ]
                    if not active:
                        active = [(scenes[-1], wins[-1])]

                if len(active) == 1:
                    s0, w0 = active[0]
                    frame = render_scene_frame(
                        s0, w0, global_t, bp, plates, sprites, mouths, cues, blinks, grid_cache, resolved_disint, W, H, font_path=eff_font, custom_fx=custom_fx, fx_state=fx_state
                    )
                else:
                    (s_out, w_out), (s_in, w_in) = active[-2], active[-1]
                    u = (global_t - w_out["trans_start"]) / max(w_out["trans_dur"], 1e-6)
                    u = max(0.0, min(1.0, u))
                    img_a = render_scene_frame(
                        s_out, w_out, global_t, bp, plates, sprites, mouths, cues, blinks, grid_cache, resolved_disint, W, H, font_path=eff_font, custom_fx=custom_fx, fx_state=fx_state
                    )
                    img_b = render_scene_frame(
                        s_in, w_in, global_t, bp, plates, sprites, mouths, cues, blinks, grid_cache, resolved_disint, W, H, font_path=eff_font, custom_fx=custom_fx, fx_state=fx_state
                    )
                    tr_fn = TRANSITIONS.get(w_out["type"], TRANSITIONS["crossfade"])
                    frame = tr_fn(img_a, img_b, u)

                render_subtitles_on_frame(frame, global_t, active, wins_by_id, subtitles, sub_cache, sub_font, W, H)
                proc.stdin.write(frame.tobytes())
        finally:
            if proc.stdin:
                proc.stdin.close()
            rc = proc.wait()
            if rc != 0:
                sys.exit(f"FFmpeg failed with exit code {rc}. Check {log_path}")

    print(f"Rendered {n_frames} frames ({W}x{H} @ {fps}fps) -> {a.out}")

    if a.events:
        ev = sorted(derive_events(bp) + derive_card_events(bp), key=lambda x: x["t"])
        with open(a.events, "w", encoding="utf-8") as ef:
            json.dump(ev, ef, indent=2)
        print(f"Exported {len(ev)} audio cues -> {a.events}")


if __name__ == "__main__":
    main()
