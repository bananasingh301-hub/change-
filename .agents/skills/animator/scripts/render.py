#!/usr/bin/env python3
"""
render.py - 2.5D programmatic video renderer for the Mixed-Media Photorealistic DSLR pipeline.

Features:
  - Auto subject-focused shallow-DoF background blur (plate_blur: "auto")
  - Story-driven subject-targeted camera choreography (focus_target: "actor:head|side|prop")
  - Native 2-way split_screen compositing with full scene-level phone_ui bezel-fit, FX, charts & custom_hooks
  - 3-second Omni 1.2 Flash hero video clip decoding and compositing (hero_clip / video_clip)
  - Strict speaking_windows word-synced lip-sync + opt-in drawn-sprite blinking (blink_times[]) on baked-head characters
  - Diegetic cinematic FX: pointer_label, spinning_clock, target_reticle, fire_aura, smoke_wipe
  - Auto-fitted phone_ui compositing strictly inside W2H smartphone screen bezels (zero overhang, zero hijacking)
  - Zero flag-sway grounded character breathing
  - Clean minimal all-white (#FFFFFF) sans-serif subtitles with subtle thin dark outline (no flashing #FFD166 yellow pop-ins)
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
    iter_scene_panels,
    iter_subtitles,
    normalize_camera,
    premult,
    render_text,
    resolve_camera_keys,
    sample_plate,
    scene_windows,
    subtitle_pose,
    world_to_screen,
    xform,
)
from asset_qc import (
    detect_cropped_bottom,
    detect_phone_screen_box,
)
from chroma import is_paper_border, key_magenta, key_paper, magenta_score, read_rgb, read_unchanged
from cinematic_fx import (
    draw_fire_aura,
    draw_pointer_label,
    draw_spinning_clock,
    draw_target_reticle,
    tr_smoke_wipe,
)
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
    draw_procedural_smoke_plume,
    draw_recoil_blast,
    draw_split_fracture,
    eval_grounded_breathing,
    handheld_camera_offset,
    render_articulated_fullbody,
)
from validate_blueprint import check_proportions_and_poses, lint

TRANSITIONS["smoke_wipe"] = tr_smoke_wipe

class VideoClipReader:
    """OpenCV frame reader for 3-second Omni 1.2 Flash hero video clips with sequential fast-path."""

    def __init__(self, path: str):
        if not os.path.isfile(path):
            raise FileNotFoundError(f"Hero video clip not found: {path}")
        self.path = path
        self._cap = cv2.VideoCapture(path)
        if not self._cap.isOpened():
            raise RuntimeError(f"Failed to open hero video clip: {path}")
        fps = float(self._cap.get(cv2.CAP_PROP_FPS) or 0.0)
        self.fps = fps if (math.isfinite(fps) and fps > 1.0) else 30.0
        n_frames = int(self._cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        self.frame_count = max(0, n_frames)
        self._last_idx = -1
        self._last_rgb: np.ndarray | None = None

    def read_frame_at(self, local_t: float, start_offset: float = 0.0, loop: bool = False) -> np.ndarray:
        t_clip = max(0.0, float(local_t) + float(start_offset))
        idx = int(math.floor(t_clip * self.fps + 1e-6))
        if self.frame_count > 0:
            idx = (idx % self.frame_count) if loop else min(idx, self.frame_count - 1)
        if idx == self._last_idx and self._last_rgb is not None:
            return self._last_rgb
        if idx != self._last_idx + 1:
            self._cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
        ok, bgr = self._cap.read()
        if not ok or bgr is None:
            if self._last_rgb is not None:
                return self._last_rgb
            self._cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            ok, bgr = self._cap.read()
            if not ok or bgr is None:
                raise RuntimeError(f"Unable to decode frame {idx} from hero video clip: {self.path}")
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        self._last_idx = idx
        self._last_rgb = rgb
        return rgb

    def close(self) -> None:
        if self._cap is not None:
            self._cap.release()
            self._cap = None


_VIDEO_CLIP_CACHE: dict[str, VideoClipReader] = {}


def close_video_clip_cache() -> None:
    for reader in list(_VIDEO_CLIP_CACHE.values()):
        try:
            reader.close()
        except Exception:
            pass
    _VIDEO_CLIP_CACHE.clear()


def _resolve_hero_clip_spec(scene: dict, bp: dict, assets_dir: str = "") -> tuple[str | None, dict]:
    """Resolve scene hero_clip / video_clip file path and config dict (if present)."""
    raw = scene.get("hero_clip") or scene.get("video_clip")
    if not raw:
        return None, {}
    cfg = dict(raw) if isinstance(raw, dict) else ({"path": raw} if isinstance(raw, str) else {})
    rel = cfg.get("path") or cfg.get("file")
    if not rel:
        clip_id = cfg.get("id") or cfg.get("clip")
        assets = bp.get("assets") or {}
        for bucket in ("video_clips", "hero_clips", "clips"):
            bdict = assets.get(bucket) or {}
            if clip_id and clip_id in bdict:
                entry = bdict[clip_id]
                rel = entry.get("path") if isinstance(entry, dict) else entry
                break
    if isinstance(rel, str):
        assets = bp.get("assets") or {}
        for bucket in ("video_clips", "hero_clips", "clips"):
            bdict = assets.get(bucket) or {}
            if rel in bdict:
                entry = bdict[rel]
                rel = entry.get("path") if isinstance(entry, dict) else entry
                break
    if not rel or not isinstance(rel, str):
        return None, cfg
    base_dir = assets_dir or bp.get("_assets_dir") or ""
    full_path = rel if os.path.isabs(rel) else (os.path.join(base_dir, rel) if base_dir else rel)
    return full_path, cfg


def _fit_video_frame(rgb: np.ndarray, W: int, H: int, fit: str = "cover") -> np.ndarray:
    """Scale and composite a decoded video clip frame onto a (H, W, 3) RGB canvas."""
    fh, fw = rgb.shape[:2]
    if fw == W and fh == H:
        return rgb.copy()
    mode = str(fit or "cover").lower()
    if mode == "stretch":
        return cv2.resize(rgb, (W, H), interpolation=cv2.INTER_LINEAR)
    if mode == "contain":
        sc = min(W / max(float(fw), 1.0), H / max(float(fh), 1.0))
        nw, nh = max(1, int(round(fw * sc))), max(1, int(round(fh * sc)))
        resized = cv2.resize(rgb, (nw, nh), interpolation=cv2.INTER_LINEAR if sc >= 1.0 else cv2.INTER_AREA)
        out = np.zeros((H, W, 3), dtype=np.uint8)
        x0, y0 = (W - nw) // 2, (H - nh) // 2
        out[y0:y0 + nh, x0:x0 + nw] = resized
        return out
    sc = max(W / max(float(fw), 1.0), H / max(float(fh), 1.0))
    nw, nh = max(W, int(round(fw * sc))), max(H, int(round(fh * sc)))
    resized = cv2.resize(rgb, (nw, nh), interpolation=cv2.INTER_LINEAR if sc >= 1.0 else cv2.INTER_AREA)
    x0, y0 = (nw - W) // 2, (nh - H) // 2
    return np.ascontiguousarray(resized[y0:y0 + H, x0:x0 + W])


def _is_word_active(global_t: float, word_intervals: list[tuple[float, float]]) -> bool:
    if not word_intervals:
        return True
    for w0, w1 in word_intervals:
        if w0 - 0.02 <= global_t <= w1 + 0.02:
            return True
    return False


def _resolve_lipsync_sprite(
    base_sname: str,
    actor: dict,
    is_speaking: bool,
    local_t: float,
    global_t: float,
    ph_id: float,
    sprites: dict,
    word_intervals: list[tuple[float, float]],
) -> str:
    """Strict drawn-sprite resolver for intentional blinks (blink_times[]) and baked-head speaking-window lip-sync."""
    blink_times_cfg = actor.get("blink_times") or []
    if blink_times_cfg:
        blink_dur = max(0.05, float(actor.get("blink_dur", 0.11)))
        blink_sp = actor.get("blink_sprite") if (actor.get("blink_sprite") in sprites) else None
        if blink_sp:
            for bt in blink_times_cfg:
                bt_f = float(bt)
                if bt_f <= local_t <= bt_f + blink_dur:
                    return blink_sp

    if not is_speaking:
        return base_sname

    explicit_mouths = [m for m in (actor.get("mouth_sprites") or []) if m in sprites]
    if len(set(explicit_mouths)) >= 2:
        cycle = explicit_mouths
        closed_sp = explicit_mouths[0]
    else:
        pose_sprites = [p.get("sprite") for p in (actor.get("poses") or []) if isinstance(p, dict) and p.get("sprite") in sprites]
        if len(set(pose_sprites)) >= 2:
            cycle = pose_sprites
            closed_sp = pose_sprites[0]
        else:
            return base_sname

    if _is_word_active(global_t, word_intervals):
        idx = int(math.floor(global_t * 7.5 + ph_id)) % len(cycle)
        return cycle[idx]
    return closed_sp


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


def _collect_sprite_roles(bp: dict) -> tuple[set[str], set[str]]:
    """Collect sprite IDs used as baked-head characters or phone-UI targets across all scenes & split panels."""
    body_ids, phone_ids = set(), set()

    def _scan_panel(p: dict, scene_cards: list | None = None):
        actors = p.get("actors") or []
        by_id = {a.get("id"): a for a in actors if isinstance(a, dict) and a.get("id")}
        for c in list(p.get("cards") or []) + list(scene_cards or []):
            if isinstance(c, dict) and c.get("kind") == "phone_ui":
                tid = c.get("fit_to_actor") or ((c.get("attach_to") or {}).get("id") if isinstance(c.get("attach_to"), dict) else None)
                if tid and tid in by_id and by_id[tid].get("sprite"):
                    phone_ids.add(by_id[tid]["sprite"])
        for a in actors:
            if not isinstance(a, dict):
                continue
            sids = ([a["sprite"]] if a.get("sprite") else []) + [
                po["sprite"] for po in (a.get("poses") or []) if isinstance(po, dict) and po.get("sprite")
            ]
            if a.get("role", "") == "character":
                body_ids.update(sids)

    for s in bp.get("scenes", []):
        _scan_panel(s)
        if isinstance(s.get("split_screen"), dict):
            ss = s["split_screen"]
            sc_cards = s.get("cards") or []
            for k in ("top", "bottom", "left", "right"):
                if isinstance(ss.get(k), dict):
                    _scan_panel(ss[k], scene_cards=sc_cards)
            for p_item in (ss.get("panels") or []):
                if isinstance(p_item, dict):
                    _scan_panel(p_item, scene_cards=sc_cards)
    return body_ids, phone_ids


def load_assets(bp, assets_dir):
    """Preload and premultiply all plates and sprites."""
    if assets_dir:
        bp["_assets_dir"] = assets_dir
    plates = {}
    for pid, pl in bp.get("assets", {}).get("plates", {}).items():
        base_path = os.path.join(assets_dir, pl["path"]) if assets_dir else pl["path"]
        sky_img = None
        if pl.get("sky_path"):
            sp = os.path.join(assets_dir, pl["sky_path"]) if assets_dir else pl["sky_path"]
            sky_img = read_rgb(sp)
        plates[pid] = {"meta": pl, "mid": load_plate_mid(base_path, sky_img is not None), "sky": sky_img}

    body_ids, phone_ids = _collect_sprite_roles(bp)
    sprites = {}
    for sid, sp in bp.get("assets", {}).get("sprites", {}).items():
        key_mode = sp.get("key", "auto")
        full_path = os.path.join(assets_dir, sp["path"]) if assets_dir else sp["path"]
        raw_first = load_rgba_sprite(full_path, key_mode=key_mode)
        frames = [premult(raw_first)]
        sp["frame_count"] = len(frames)

        if frames:
            fh, fw = frames[0].shape[:2]
            sp.setdefault("aspect", round(fw / max(float(fh), 1.0), 4))
            if raw_first is not None:
                if sid in body_ids and "is_cropped_bottom" not in sp:
                    sp["is_cropped_bottom"] = detect_cropped_bottom(raw_first)["is_cropped_bottom"]
                # Strictly scoped to explicit phone_ui targets or is_phone_hand=true (no substring false positives)
                if "screen_box" not in sp and (sid in phone_ids or bool(sp.get("is_phone_hand"))):
                    sb = detect_phone_screen_box(raw_first)
                    if sb is not None:
                        sp["screen_box"] = sb
        sprites[sid] = {"meta": sp, "frames": frames}

    return plates, sprites


def resolve_disint_sprites(bp):
    formed, resolved = {}, {}
    for s in bp.get("scenes", []):
        sid = s["id"]
        scene_smap = {}
        is_split = isinstance(s.get("split_screen"), dict)
        for p_idx, (p_sid, panel) in enumerate(iter_scene_panels(s, sid)):
            p_smap = {}
            for a in (panel.get("actors") or []):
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
                        p_smap[a["id"]] = sname
                        scene_smap[a["id"]] = sname
            if is_split:
                resolved[p_sid] = p_smap
                if panel.get("id"):
                    resolved[panel["id"]] = p_smap
                if p_idx < 2:
                    resolved[f"{sid}_panel_{'a' if p_idx == 0 else 'b'}"] = p_smap
        resolved[sid] = scene_smap
    return resolved


def render_subtitles_on_frame(canvas, global_t, active_scenes, wins_by_id, subtitles, sub_cache, font_path, W, H):
    if not subtitles:
        return
    active_subs = [(idx, sub) for idx, sub in enumerate(subtitles) if sub["start"] <= global_t <= sub["end"]]
    if not active_subs:
        return

    scene_mood = active_scenes[0][0].get("mood_accent") if active_scenes else None
    vmode = active_scenes[0][0].get("visual_mode", "STAGE") if active_scenes else "STAGE"
    normal_frac = 0.042 if H > W else 0.040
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
            stroke_frac = float(sub.get("stroke_width_frac", 0.07))
            sw_stroke = max(2, int(round(px * stroke_frac)))
            raw_color = sub.get("color")
            text_color = tuple(raw_color) if isinstance(raw_color, (list, tuple)) else (raw_color or (255, 255, 255, 255))
            sub_cache[cache_key] = render_text(
                sub["text"],
                sub.get("font") or font_path,
                px,
                color=text_color,
                accent_word=sub.get("accent_word"),
                accent=sub.get("accent") or "#FFFFFF",
                active_color=sub.get("active_color") or "#FFFFFF",
                active_stroke_fill=(16, 16, 16, 200),
                highlight_stroke_fill=(16, 16, 16, 200),
                chip=hex2rgb(sub["chip"]) + (225,) if isinstance(sub.get("chip"), str) else sub.get("chip"),
                active_idx=active_word_idx,
                highlight_words=sub.get("highlight_words"),
                stroke_fill=(16, 16, 16, 200),
                stroke_width=sw_stroke,
                highlight_scale=float(sub.get("highlight_scale", 1.0)),
            )
        simg = sub_cache[cache_key]
        sh, sw = simg.shape[:2]
        out_img, ax, ay = xform(simg, sw * sc, sh * sc, [0.5, 0.5])
        cue_y = sub.get("y")
        y_pos = float(cue_y) if cue_y is not None else default_y
        cx, cy = sub.get("pos") or [0.5, y_pos]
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


def _draw_bezel_fitted_phone_ui(canvas, card, local_t, eff_font, sprites, actors_map, sprites_meta, cam_layer, W, H, cam_layers, actor_rect_cache):
    """Composite phone_ui strictly inside its target W2H bezel without hijacking unrelated actors."""
    target_id = card.get("fit_to_actor") or ((card.get("attach_to") or {}).get("id") if isinstance(card.get("attach_to"), dict) else None)
    hit = None
    if target_id:
        # Strict match: if fit_to_actor was named, never hijack a different actor
        if target_id in actor_rect_cache and actor_rect_cache[target_id][4].get("screen_box"):
            hit = actor_rect_cache[target_id]
    else:
        for _, entry in actor_rect_cache.items():
            if entry[4].get("screen_box"):
                hit = entry
                break

    if hit is None:
        draw_motion_card(canvas, card, local_t, eff_font, sprites, actors_map, sprites_meta, cam_layer, W, H, cam_layers=cam_layers)
        return

    dx0, dy0, dw, dh, sp_meta = hit
    u0, v0, u1, v1 = sp_meta["screen_box"]
    sx0 = max(0, int(round(dx0 + u0 * dw)))
    sy0 = max(0, int(round(dy0 + v0 * dh)))
    sx1 = min(W, int(round(dx0 + u1 * dw)))
    sy1 = min(H, int(round(dy0 + v1 * dh)))
    sw, sh = sx1 - sx0, sy1 - sy0
    if sw < 24 or sh < 24:
        draw_motion_card(canvas, card, local_t, eff_font, sprites, actors_map, sprites_meta, cam_layer, W, H, cam_layers=cam_layers)
        return

    fitted = dict(card)
    fitted["pos"] = [((sx0 + sx1) * 0.5) / float(W), ((sy0 + sy1) * 0.5) / float(H)]
    fitted["width_frac"] = (sw * 0.96) / float(W)
    fitted["effect_3d"] = False

    tmp = np.zeros((H, W, 4), dtype=np.uint8)
    draw_motion_card(tmp, fitted, local_t, eff_font, sprites, actors_map, sprites_meta, cam_layer, W, H, cam_layers=cam_layers)
    ys, xs = np.where(tmp[..., 3] > 10)
    if len(xs) > 10:
        ui_crop = tmp[int(ys.min()) : int(ys.max()) + 1, int(xs.min()) : int(xs.max()) + 1]
        uh, uw = ui_crop.shape[:2]
        sc = min(sw / max(1.0, float(uw)), sh / max(1.0, float(uh)))
        nw, nh = max(2, int(round(uw * sc))), max(2, int(round(uh * sc)))
        ui_fit = cv2.resize(ui_crop, (nw, nh), interpolation=cv2.INTER_AREA if sc < 1.0 else cv2.INTER_LINEAR)
        px = sx0 + (sw - nw) // 2
        py = sy0 + (sh - nh) // 2
        blit(canvas, ui_fit, px, py, alpha=1.0, clip_rect=(sx0, sy0, sx1, sy1))


def _dispatch_stage_fx(canvas, fx_list, local_t, dur, sprites, actors_map, sprites_meta, cam1, cam2, W, H, seed):
    """Dispatch stage/world-anchored FX (used by both standard scenes and split_screen scenes)."""
    for idx, f in enumerate(fx_list or []):
        kind = f["kind"]
        if kind == "stack_pile":
            draw_stack_pile(canvas, f, local_t, sprites, cam2 if f.get("layer", 2) == 2 else cam1, W, H, seed=seed + idx)
            continue
        if not (f.get("start", 0.0) <= local_t <= f.get("end", dur)):
            continue
        if kind == "glow":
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
            _sp_orig = None
            _sp_att = f.get("attach_to")
            if isinstance(_sp_att, dict) and _sp_att.get("id") in actors_map:
                _ta = actors_map[_sp_att["id"]]
                _st = eval_actor(_ta, local_t, actors_map, sprites_meta, H, W=W)
                _tcam = cam2 if _ta.get("layer", 1) == 2 else cam1
                _sx, _sy = world_to_screen(_st["wx"], _st["wy"], _tcam, W, H)
                _sp_k = _st.get("sprite_override") or _st.get("sprite") or _ta.get("sprite") or ((_ta.get("poses") or [{}])[0].get("sprite", ""))
                _sp_m = sprites_meta.get(_sp_k, {})
                _sp_e = sprites.get(_sp_k, {})
                _wh = float(_ta.get("world_h") or _sp_m.get("world_h") or 0.35) * float(_st.get("scale", 1.0)) * float(_tcam[0] if isinstance(_tcam, (list, tuple)) else _tcam.get("zoom", 1.0)) * H
                if _sp_e and _sp_e.get("frames"):
                    _fh, _fw = _sp_e["frames"][0].shape[:2]
                    _ww = _wh * (_fw / max(_fh, 1.0))
                else:
                    _ww = _wh
                _anc = _st.get("anchor_override") or _ta.get("anchor") or _sp_m.get("anchor") or [0.5, 1.0]
                _ax0 = _sx - float(_anc[0]) * _ww
                _ay0 = _sy - float(_anc[1]) * _wh
                _uv = _sp_att.get("uv") or [0.5, 0.5]
                _u = (1.0 - float(_uv[0])) if _st.get("flip") else float(_uv[0])
                _sp_orig = (_ax0 + _u * _ww, _ay0 + float(_uv[1]) * _wh)
            draw_procedural_smoke_plume(canvas, f, local_t, W, H, seed=seed + idx, screen_origin=_sp_orig)
        elif kind == "recoil_blast":
            draw_recoil_blast(canvas, f, local_t, W, H, seed=seed + idx, cam_layer=cam2 if f.get("layer", 2) == 2 else cam1)
        elif kind == "split_fracture":
            sp_ref = sprites.get(f.get("sprite"))
            if sp_ref and sp_ref.get("frames"):
                draw_split_fracture(canvas, sp_ref["frames"][0], f, local_t, W, H, seed=seed + idx, cam_layer=cam2 if f.get("layer", 2) == 2 else cam1)
        elif kind == "ambient_motes":
            draw_ambient_motes(canvas, local_t, f, seed=seed + idx)


def _dispatch_post_fx(canvas, fx_list, local_t, global_t, dur, eff_font, sprites, actors_map, sprites_meta, cam1, cam2, W, H, seed):
    """Dispatch full-frame overlay FX (used by both standard scenes and split_screen scenes)."""
    for idx, f in enumerate(fx_list or []):
        kind = f.get("kind")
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
        elif kind == "pointer_label":
            draw_pointer_label(canvas, f, local_t, eff_font, W, H)
        elif kind == "spinning_clock":
            draw_spinning_clock(canvas, f, local_t, W, H)
        elif kind == "target_reticle":
            tgt_id = (
                f.get("actor_id")
                or f.get("target")
                or (f.get("attach_to", {}).get("id") if isinstance(f.get("attach_to"), dict) else None)
            )
            tgt_actor = actors_map.get(tgt_id) if tgt_id else None
            tgt_att = (tgt_actor or {}).get("attach_to")
            if isinstance(tgt_att, dict) and tgt_att.get("id") in actors_map and tgt_att.get("lock_camera", True):
                tgt_layer = int(actors_map[tgt_att["id"]].get("layer", 1))
            else:
                tgt_layer = int((tgt_actor or {}).get("layer", 1))
            reticle_cam = cam1 if tgt_layer == 1 else cam2
            draw_target_reticle(canvas, f, local_t, actors_map, sprites_meta, reticle_cam, W, H)
        elif kind == "fire_aura":
            draw_fire_aura(canvas, f, local_t, W, H, seed=seed + idx)
        elif kind == "rain":
            draw_rain(canvas, global_t, f, seed=seed + idx)
        elif kind == "particle_rain":
            draw_particle_rain(canvas, f, local_t, sprites, W, H, seed=seed + idx)
        elif kind == "comic_fx":
            if str(f.get("effect") or "").lower() == "sweat_drops":
                continue
            draw_comic_fx(canvas, f, local_t, actors_map, sprites_meta, cam2, W, H, font_path=eff_font, cam_layers=(cam1, cam2))


def render_split_screen_frame(
    scene, win, global_t, bp, plates, sprites, grid_cache, resolved_disint, W, H,
    font_path=None, custom_fx=None, fx_state=None, word_intervals=None,
):
    """Native 2-way split-screen compositor with full bezel-fitted phone_ui, actor-tracked FX, and custom_hooks."""
    ss = scene["split_screen"]
    orient = str(ss.get("orientation", "horizontal" if H >= W else "vertical")).lower()
    ratio = float(np.clip(float(ss.get("ratio", 0.5)), 0.25, 0.75))
    div_px = max(0, int(ss.get("divider_px", 8)))
    div_col = hex2rgb(ss.get("divider_color", "#111111"))

    p_a = dict(ss.get("top") or ss.get("left") or (ss.get("panels") or [{}])[0])
    p_b = dict(ss.get("bottom") or ss.get("right") or ((ss.get("panels") or [{}, {}])[1] if len(ss.get("panels") or []) > 1 else {}))
    p_a.setdefault("id", f"{scene['id']}_panel_a")
    p_b.setdefault("id", f"{scene['id']}_panel_b")
    p_a.setdefault("plate_blur", scene.get("plate_blur", "auto"))
    p_b.setdefault("plate_blur", scene.get("plate_blur", "auto"))

    rect_a, rect_b = {}, {}
    canvas = np.zeros((H, W, 3), dtype=np.uint8)
    if orient == "vertical":
        w1 = max(16, int(round(W * ratio)))
        w2 = max(16, W - w1)
        fa = render_scene_frame(p_a, win, global_t, bp, plates, sprites, grid_cache, resolved_disint, w1, H,
                                font_path=font_path, custom_fx=custom_fx, fx_state=fx_state, word_intervals=word_intervals,
                                out_rect_cache=rect_a)
        fb = render_scene_frame(p_b, win, global_t, bp, plates, sprites, grid_cache, resolved_disint, w2, H,
                                font_path=font_path, custom_fx=custom_fx, fx_state=fx_state, word_intervals=word_intervals,
                                out_rect_cache=rect_b)
        canvas[:, :w1] = fa
        canvas[:, w1:] = fb
        if div_px > 0:
            x0 = max(0, w1 - div_px // 2)
            canvas[:, x0 : min(W, x0 + div_px)] = div_col
        off_b = (float(w1), 0.0)
    else:
        h1 = max(16, int(round(H * ratio)))
        h2 = max(16, H - h1)
        fa = render_scene_frame(p_a, win, global_t, bp, plates, sprites, grid_cache, resolved_disint, W, h1,
                                font_path=font_path, custom_fx=custom_fx, fx_state=fx_state, word_intervals=word_intervals,
                                out_rect_cache=rect_a)
        fb = render_scene_frame(p_b, win, global_t, bp, plates, sprites, grid_cache, resolved_disint, W, h2,
                                font_path=font_path, custom_fx=custom_fx, fx_state=fx_state, word_intervals=word_intervals,
                                out_rect_cache=rect_b)
        canvas[:h1, :] = fa
        canvas[h1:, :] = fb
        if div_px > 0:
            y0 = max(0, h1 - div_px // 2)
            canvas[y0 : min(H, y0 + div_px), :] = div_col
        off_b = (0.0, float(h1))

    # Merge both panels' live rendered rects into full-frame coordinates & preserve actor metadata without ID clobbering
    pk_a = "left" if orient == "vertical" else "top"
    pk_b = "right" if orient == "vertical" else "bottom"
    panel_rects: dict[tuple[str, str], tuple] = {}
    for aid_a, r_a in rect_a.items():
        panel_rects[(pk_a, aid_a)] = r_a
    for aid_b, (rx, ry, rw, rh, sm) in rect_b.items():
        panel_rects[(pk_b, aid_b)] = (rx + off_b[0], ry + off_b[1], rw, rh, sm)

    panel_actor_lookup = {
        (pk_a, a.get("id")): a for a in (p_a.get("actors") or []) if isinstance(a, dict) and a.get("id")
    }
    panel_actor_lookup.update({
        (pk_b, a.get("id")): a for a in (p_b.get("actors") or []) if isinstance(a, dict) and a.get("id")
    })
    dup_aids = set(rect_a.keys()).intersection(rect_b.keys())

    merged_rects = {}
    merged_actors_map = {}
    for (pkey, aid_m), (rx, ry, rw, rh, sm) in panel_rects.items():
        orig_a = panel_actor_lookup.get((pkey, aid_m)) or {}
        orig_role = orig_a.get("role", "")
        orig_sprite = orig_a.get("sprite") or ((orig_a.get("poses") or [{}])[0].get("sprite") if orig_a.get("poses") else None)
        orig_anc = list(
            orig_a.get("anchor")
            or sm.get("anchor")
            or [0.5, 1.0]
        )
        orig_layer = int(orig_a.get("layer", 1))
        entry_actor = {
            "id": aid_m,
            "class": "STATIC_WORLD",
            "wx": (rx + rw * float(orig_anc[0])) / max(float(W), 1.0),
            "wy": (ry + rh * float(orig_anc[1])) / max(float(H), 1.0),
            "world_h": rh / max(float(H), 1.0),
            "scale": 1.0,
            "anchor": orig_anc,
            "layer": orig_layer,
        }
        if orig_role:
            entry_actor["role"] = orig_role
        if orig_sprite:
            entry_actor["sprite"] = orig_sprite

        if aid_m in dup_aids:
            pref_id = f"{pkey}:{aid_m}"
            merged_rects[pref_id] = (rx, ry, rw, rh, sm)
            merged_actors_map[pref_id] = {**entry_actor, "id": pref_id}
        else:
            merged_rects[aid_m] = (rx, ry, rw, rh, sm)
            merged_actors_map[aid_m] = entry_actor

    local_t = max(0.0, global_t - win["vstart"])
    dur = max(win["vend"] - win["vstart"], 1e-3)
    eff_font = font_path or bp.get("meta", {}).get("font") or "Inter-ExtraBold.ttf"
    sprites_meta = {k: v["meta"] for k, v in sprites.items()}
    cam_id = cam_state(1.0, 0.5, 0.5, 1.0)
    seed = bp["meta"].get("seed", 1)

    def _run_hook(hook_name):
        if custom_fx is not None and hook_name and hasattr(custom_fx, hook_name):
            getattr(custom_fx, hook_name)(canvas, local_t, dur, cam_id, sprites, merged_actors_map, scene, W, H, fx_state if fx_state is not None else {})

    chooks = scene.get("custom_hooks") or {}
    if scene.get("custom_hook"):
        _run_hook(scene["custom_hook"])
    if isinstance(chooks, dict) and chooks.get("post_actors"):
        _run_hook(chooks["post_actors"])

    _dispatch_stage_fx(canvas, scene.get("fx"), local_t, dur, sprites, merged_actors_map, sprites_meta, cam_id, cam_id, W, H, seed)

    for ch in scene.get("charts", []):
        draw_bars(canvas, ch, local_t)
    for card in scene.get("cards", []):
        if card.get("kind") == "phone_ui":
            _draw_bezel_fitted_phone_ui(canvas, card, local_t, eff_font, sprites, merged_actors_map, sprites_meta, cam_id, W, H, (cam_id, cam_id), merged_rects)
        else:
            draw_motion_card(canvas, card, local_t, eff_font, sprites, merged_actors_map, sprites_meta, cam_id, W, H, cam_layers=(cam_id, cam_id))
    _dispatch_post_fx(canvas, scene.get("fx"), local_t, global_t, dur, eff_font, sprites, merged_actors_map, sprites_meta, cam_id, cam_id, W, H, seed)

    if isinstance(chooks, dict) and chooks.get("post_cards"):
        _run_hook(chooks["post_cards"])
    return canvas


def render_scene_frame(
    scene, win, global_t, bp, plates, sprites, grid_cache, resolved_disint, W, H,
    font_path=None, custom_fx=None, fx_state=None, word_intervals=None, out_rect_cache=None,
):
    if isinstance(scene.get("split_screen"), dict):
        return render_split_screen_frame(
            scene, win, global_t, bp, plates, sprites, grid_cache, resolved_disint, W, H,
            font_path=font_path, custom_fx=custom_fx, fx_state=fx_state, word_intervals=word_intervals,
        )

    local_t = max(0.0, global_t - win["vstart"])
    dur = max(win["vend"] - win["vstart"], 1e-3)
    actors = scene.get("actors", [])
    actors_map = {a["id"]: a for a in actors}
    sprites_meta = {k: v["meta"] for k, v in sprites.items()}
    seed = bp["meta"].get("seed", 1)

    keys = resolve_camera_keys(normalize_camera(scene.get("camera"), dur), actors_map, sprites_meta, H, W=W)
    z, px, py = cam_at(keys, local_t)
    sdx, sdy = cam_shake_offset((scene.get("camera") or {}).get("shakes") if isinstance(scene.get("camera"), dict) else None, local_t, H)
    px, py = px + sdx, py + sdy
    hdx, hdy, hdz = handheld_camera_offset(local_t, scene.get("handheld_camera"))
    px, py, z = px + hdx, py + hdy, max(0.5, z + hdz)

    cam0 = cam_state(z, px, py, LAYER_FACTOR[0])
    cam1 = cam_state(z, px, py, LAYER_FACTOR[1])
    cam2 = cam_state(z, px, py, LAYER_FACTOR[2])

    hero_clip_path, hero_clip_cfg = _resolve_hero_clip_spec(scene, bp)
    plate_ref = scene.get("plate")
    is_hero_video = bool(hero_clip_path)
    if is_hero_video:
        clip_key = os.path.abspath(hero_clip_path)
        reader = _VIDEO_CLIP_CACHE.get(clip_key)
        if reader is None:
            reader = VideoClipReader(hero_clip_path)
            _VIDEO_CLIP_CACHE[clip_key] = reader
        raw_vid_rgb = reader.read_frame_at(
            local_t,
            start_offset=float(hero_clip_cfg.get("start_offset", 0.0)),
            loop=bool(hero_clip_cfg.get("loop", False)),
        )
        fitted = _fit_video_frame(raw_vid_rgb, W, H, fit=str(hero_clip_cfg.get("fit", "cover")))
        if abs(cam1[0] - 1.0) > 1e-4 or abs(cam1[1] - 0.5) > 1e-4 or abs(cam1[2] - 0.5) > 1e-4:
            canvas = sample_plate(fitted, cam1, W, H)
        else:
            canvas = fitted
        plate_entry = {"meta": {"ground_y": float(hero_clip_cfg.get("ground_y", 0.80))}, "mid": canvas, "sky": None}
    elif isinstance(plate_ref, dict) and "solid" in plate_ref:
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
    if not (isinstance(plate_ref, dict) and "solid" in plate_ref) and (not is_hero_video or scene.get("plate_blur", "auto") != "auto"):
        visible_actors = [a for a in actors if eval_actor(a, local_t, actors_map, sprites_meta, H, W=W).get("visible", True)]
        canvas = apply_subject_dof_blur(canvas, scene, visible_actors)
    if scene.get("living_plate"):
        canvas = apply_living_mesh_warp(canvas, local_t, scene.get("living_plate"))
    if scene.get("ambient_motes"):
        draw_ambient_motes(canvas, local_t, scene.get("ambient_motes"), seed=seed)

    cam_map = {0: cam0, 1: cam1, 2: cam2, 3: cam2}

    def _sort_key(a):
        return (1 if a.get("attach_to") else 0, a.get("z_index", 0), a.get("wy", 0.5))

    l1_actors = sorted([a for a in actors if a.get("layer", 1) == 1], key=_sort_key)
    l2_actors = sorted([a for a in actors if a.get("layer", 1) == 2], key=_sort_key)
    l3_actors = sorted([a for a in actors if a.get("layer", 1) == 3], key=_sort_key)

    actor_rect_cache: dict[str, tuple[float, float, float, float, dict]] = {}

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

            role_live = a.get("role", "")
            has_speaking_cfg = bool(a.get("speaking_windows")) or bool(a.get("blink_times"))
            ph_id = (zlib.crc32(a["id"].encode()) % 1000) / 100.0

            # Strict speaking_windows enforcement on baked-head characters (never leak narrator audio onto lips)
            if a.get("speaking_windows"):
                is_speaking = any(float(w0) <= local_t <= float(w1) for w0, w1 in a["speaking_windows"])
            else:
                is_speaking = False

            sname = st.get("sprite_override") or a.get("sprite") or resolved_disint.get(scene["id"], {}).get(a["id"])
            if not sname or sname not in sprites:
                continue

            if has_speaking_cfg and not a.get("static", False):
                sname = _resolve_lipsync_sprite(
                    sname, a, is_speaking, local_t, global_t, ph_id, sprites, word_intervals or [],
                )

            sp_entry = sprites[sname]
            sp_meta = sp_entry["meta"]
            frames = sp_entry["frames"]
            src = frames[st["frame"] % len(frames)]
            sh, sw = src.shape[:2]

            eff_cam = cam_map.get(st["cam_layer_override"], cam_layer) if st.get("cam_layer_override") is not None else cam_layer
            bx, by_ground = world_to_screen(st["wx"], st["wy"], eff_cam, W, H)
            th = float(a.get("world_h") or sp_meta.get("world_h") or 0.40) * st["scale"] * eff_cam[0] * H
            tw = th * (sw / max(sh, 1))

            _rig = a.get("articulated_rig")
            if _rig:
                _rmode = _rig.get("mode", "standing_alive") if isinstance(_rig, dict) else "standing_alive"
                _shz = float(_rig.get("stride_hz", 2.6)) if isinstance(_rig, dict) else 2.6
                _hfrac = float(_rig.get("hip_frac", 0.56)) if isinstance(_rig, dict) else 0.56
                clip_rect_rig = _resolve_clip_rect(a, st)
                by_rig = by_ground + st["yoff"] + st.get("rise_frac", 0.0) * th
                est_w = max(32, int(round(tw * 1.6)))
                est_h = max(32, int(round(th * 1.4)))
                bx_loc = est_w // 2
                by_loc = int(round(est_h * 0.85))
                rig_buf = np.zeros((est_h, est_w, 4), dtype=np.uint8)
                rx0_l, ry0_l, rw_r, rh_r = render_articulated_fullbody(
                    rig_buf, src, local_t, bx_loc, by_loc, int(round(th)),
                    mode=_rmode, stride_hz=_shz, hip_frac=_hfrac, flip=bool(st["flip"]), draw_shadow=False,
                )
                if a.get("shadow", True) and not st.get("clip_ground") and st["alpha"] > 0.01:
                    spr_sh = cv2.resize(src, (max(16, int(round(tw))), max(16, int(round(th)))), interpolation=cv2.INTER_AREA)
                    if st["flip"]:
                        spr_sh = cv2.flip(spr_sh, 1)
                    composite_directional_shadow(canvas, spr_sh, int(round(bx)), int(round(by_ground)), opacity=0.34 * st["alpha"] * st["shadow_k"])
                ys_r, xs_r = np.where(rig_buf[..., 3] > 0)
                if len(xs_r) > 0:
                    cx0_r, cy0_r = int(xs_r.min()), int(ys_r.min())
                    cx1_r, cy1_r = int(xs_r.max()) + 1, int(ys_r.max()) + 1
                    crop_pm = rig_buf[cy0_r:cy1_r, cx0_r:cx1_r]
                    cw_r, ch_r = crop_pm.shape[1], crop_pm.shape[0]
                    rig_anc = [(bx_loc - cx0_r) / max(float(cw_r), 1.0), (by_loc - cy0_r) / max(float(ch_r), 1.0)]
                    img_rig, ax_r, ay_r = xform(crop_pm, cw_r, ch_r, rig_anc, angle=float(st["angle"]), flip=False, sx=float(st["sx"]), sy=float(st["sy"]))
                    if st.get("tint"):
                        img_rig = apply_tint_pm(img_rig, st["tint"])
                    plate_ground_y_r = float(plate_entry["meta"].get("ground_y", 0.80))
                    y_bot_norm_r = st["wy"]
                    clip_y_rig = by_ground if (st.get("clip_ground") and not bool(a.get("airborne")) and abs(y_bot_norm_r - plate_ground_y_r) <= 0.12) else None
                    blit(canvas, img_rig, bx - ax_r, by_rig - ay_r, alpha=st["alpha"], clip_bottom_y=clip_y_rig, clip_rect=clip_rect_rig)
                    new_w = rw_r * float(st["sx"])
                    new_h = rh_r * float(st["sy"])
                    new_x0 = bx - (bx_loc - rx0_l) * float(st["sx"])
                    new_y0 = by_rig - (by_loc - ry0_l) * float(st["sy"])
                    final_rect = (new_x0, new_y0, new_w, new_h)
                    rect_cache_entry = (
                        (bx - ax_r, by_rig - ay_r, float(img_rig.shape[1]), float(img_rig.shape[0]), sp_meta)
                        if abs(float(st["angle"])) > 0.01
                        else (final_rect[0], final_rect[1], final_rect[2], final_rect[3], sp_meta)
                    )
                else:
                    final_rect = (bx - (bx_loc - rx0_l), by_rig - (by_loc - ry0_l), float(rw_r), float(rh_r))
                    rect_cache_entry = (final_rect[0], final_rect[1], final_rect[2], final_rect[3], sp_meta)
                actor_rect_cache[a["id"]] = rect_cache_entry
                continue

            by = by_ground + st["yoff"] + st.get("rise_frac", 0.0) * th
            is_center = (a["class"] == "ROTATE_CENTER") or bool(a.get("orient_to_path"))
            default_anchor = [0.5, 0.5] if is_center else [0.5, 1.0]
            anchor = st.get("anchor_override") or a.get("anchor") or sp_meta.get("anchor") or default_anchor
            clip_rect = _resolve_clip_rect(a, st)

            live_angle = float(st["angle"])
            live_sx, live_sy = float(st["sx"]), float(st["sy"])

            if role_live == "character" and not a.get("static", False):
                _, b_sx, b_sy = eval_grounded_breathing(global_t, phase=ph_id)
                live_sx *= b_sx
                live_sy *= b_sy

            img, ax, ay = xform(src, tw, th, anchor, angle=live_angle, flip=st["flip"], sx=live_sx, sy=live_sy)

            if st.get("tint"):
                img = apply_tint_pm(img, st["tint"])

            dst_x0, dst_y0 = bx - ax, by - ay
            actor_rect_cache[a["id"]] = (dst_x0, dst_y0, float(img.shape[1]), float(img.shape[0]), sp_meta)

            plate_ground_y = float(plate_entry["meta"].get("ground_y", 0.80))
            y_bot_norm = st["wy"] + (1.0 - float(anchor[1])) * float(a.get("world_h") or sp_meta.get("world_h") or 0.40) * st["scale"]
            is_grounded = abs(y_bot_norm - plate_ground_y) <= 0.08
            allow_shadow = is_grounded and not bool(a.get("airborne")) and not bool(sp_meta.get("has_baked_shadow")) and (a["class"] != "ROTATE_CENTER") and not bool(a.get("orient_to_path"))
            if a.get("shadow", True) and allow_shadow and st["disint"] is None:
                by_shadow = by_ground + (1.0 - float(anchor[1])) * th
                draw_shadow(canvas, bx, by_shadow, tw * 0.34 * st["shadow_k"], max(2, th * 0.045 * st["shadow_k"]), 0.28 * st["alpha"] * st["shadow_k"])
            if a.get("cutout_shadow", True) and role_live in ("character", "prop") and not bool(sp_meta.get("has_baked_shadow")) and st["disint"] is None:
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

    _dispatch_stage_fx(canvas, scene.get("fx"), local_t, dur, sprites, actors_map, sprites_meta, cam1, cam2, W, H, seed)

    if scene.get("custom_hook"):
        _run_hook(scene["custom_hook"])
    if isinstance(chooks, dict) and chooks.get("post_actors"):
        _run_hook(chooks["post_actors"])

    draw_actor_list(l3_actors, cam2)
    if out_rect_cache is not None:
        out_rect_cache.update(actor_rect_cache)

    for ch in scene.get("charts", []):
        draw_bars(canvas, ch, local_t)
    for card in scene.get("cards", []):
        if card.get("kind") == "phone_ui":
            _draw_bezel_fitted_phone_ui(canvas, card, local_t, eff_font, sprites, actors_map, sprites_meta, cam2, W, H, (cam1, cam2), actor_rect_cache)
        else:
            draw_motion_card(canvas, card, local_t, eff_font, sprites, actors_map, sprites_meta, cam2, W, H, cam_layers=(cam1, cam2))

    _dispatch_post_fx(canvas, scene.get("fx"), local_t, global_t, dur, eff_font, sprites, actors_map, sprites_meta, cam1, cam2, W, H, seed)

    if isinstance(chooks, dict) and chooks.get("post_cards"):
        _run_hook(chooks["post_cards"])
    return canvas


def compute_effective_windows(bp: dict) -> tuple[list[dict], float]:
    """Compute scene windows with single-source-of-truth tail_s (never double-adding tail_s)."""
    meta = bp.get("meta") or {}
    wins = scene_windows(bp)
    if wins:
        raw_tail = float(meta.get("tail_s", 0.20 if meta.get("format") == "A" else 0.0))
        eff_tail = min(max(0.0, raw_tail), 0.25)
        if "runtime_s" in meta and abs(float(meta["runtime_s"]) - wins[-1]["vend"]) <= 1e-3:
            eff_tail = 0.0
        if eff_tail > 0.0:
            wins[-1]["trans_start"] += eff_tail
            wins[-1]["vend"] += eff_tail
        total_runtime = wins[-1]["vend"]
    else:
        total_runtime = float(meta.get("runtime_s", 0.0))
    return wins, total_runtime


def select_active_scenes(scenes: list[dict], wins: list[dict], global_t: float) -> list[tuple[dict, dict]]:
    """Select active scene(s) at global_t using half-open intervals on non-final scenes (zero cut double-render)."""
    active = []
    for idx_w, (sc, w) in enumerate(zip(scenes, wins)):
        is_last = (idx_w == len(wins) - 1)
        if w["vstart"] - 1e-6 <= global_t and (global_t < w["vend"] - 1e-6 or (is_last and global_t <= w["vend"] + 1e-6)):
            active.append((sc, w))
    if not active:
        active = [(scenes[-1], wins[-1])]
    if len(active) >= 2 and (active[-2][1].get("type") == "cut" or float(active[-2][1].get("trans_dur", 0.0)) <= 1e-6):
        active = [active[-1]]
    return active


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

    scenes = bp["scenes"]
    wins, total_runtime = compute_effective_windows(bp)
    grid_cache = {}
    custom_fx = load_custom_fx_module(a.blueprint, bp)
    fx_state = {}
    resolved_disint = resolve_disint_sprites(bp)
    subtitles = list(iter_subtitles(bp, wins))
    word_intervals = [
        (float(w["start"]), float(w["end"]))
        for sub in subtitles
        for w in (sub.get("words") or [])
        if "start" in w and "end" in w
    ]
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
    if os.path.exists(a.out):
        os.remove(a.out)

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
                    active = select_active_scenes(scenes, wins, global_t)
                if len(active) == 1:
                    s0, w0 = active[0]
                    frame = render_scene_frame(
                        s0, w0, global_t, bp, plates, sprites, grid_cache, resolved_disint, W, H,
                        font_path=eff_font, custom_fx=custom_fx, fx_state=fx_state, word_intervals=word_intervals,
                    )
                else:
                    (s_out, w_out), (s_in, w_in) = active[-2], active[-1]
                    u = max(0.0, min(1.0, (global_t - w_out["trans_start"]) / max(w_out["trans_dur"], 1e-6)))
                    img_a = render_scene_frame(
                        s_out, w_out, global_t, bp, plates, sprites, grid_cache, resolved_disint, W, H,
                        font_path=eff_font, custom_fx=custom_fx, fx_state=fx_state, word_intervals=word_intervals,
                    )
                    img_b = render_scene_frame(
                        s_in, w_in, global_t, bp, plates, sprites, grid_cache, resolved_disint, W, H,
                        font_path=eff_font, custom_fx=custom_fx, fx_state=fx_state, word_intervals=word_intervals,
                    )
                    frame = TRANSITIONS.get(w_out["type"], TRANSITIONS["crossfade"])(img_a, img_b, u)
                render_subtitles_on_frame(frame, global_t, active, wins_by_id, subtitles, sub_cache, eff_font, W, H)
                proc.stdin.write(frame.tobytes())
            _render_completed = True
        finally:
            close_video_clip_cache()
            if proc.stdin:
                proc.stdin.close()
            _rc = proc.wait()
            if locals().get("_render_completed") and _rc != 0:
                sys.exit(f"FFmpeg failed. Check {log_path}")

    # Verify rendered container & H.264 stream integrity (catches duplicated MOOV / corrupt NAL units)
    verify = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", a.out, "-f", "null", "-"],
        capture_output=True, text=True,
    )
    if verify.returncode != 0 or verify.stderr.strip():
        sys.exit(f"Rendered stream integrity check FAILED for {a.out}:\n{verify.stderr.strip()[:600]}")

    print(f"Rendered {n_frames} frames ({W}x{H} @ {fps}fps) -> {a.out}")
    if a.events:
        ev = sorted(derive_events(bp) + derive_card_events(bp), key=lambda x: x["t"])
        with open(a.events, "w", encoding="utf-8") as ef:
            json.dump(ev, ef, indent=2)
        print(f"Exported {len(ev)} audio cues -> {a.events}")


if __name__ == "__main__":
    main()
