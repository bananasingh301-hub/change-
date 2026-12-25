#!/usr/bin/env python3
"""
validate_blueprint.py - Deterministic pre-render guardrails for the Mixed-Media Photorealistic DSLR pipeline.

Enforces:
  - Full validation of both standard scenes AND native 2-way split_screen panels (zero bypasses)
  - Ban on floating half-cut/cropped bodies (wy >= 1.00) AND floating full-body characters
  - Top-edge clipping check, formation stagger/simultaneous drop caps, cards[] & fx[] reference integrity
  - Hard ban on 0:00-0:03 (t < 3.0s) top info/location boxes, cards, and pointer_label overlays
  - Mandatory cleaned_assets/ enforcement (blocks raw_assets/ paths on plates, sprites, AND .mp4 hero_clips)
  - Clean minimal all-white (#FFFFFF) subtitle validation (blocks flashing #FFD166 yellow pop-ins)
  - Closure of ping-pong reuse loophole (full camera choreography signature)
  - Active story-driven camera choreography (zoom 1.0-3.2x, focus_target) + 0-3s camera sub-beat support
  - Strict speaking_windows validation (non-empty, in-bounds, non-inverted) + >=2 baked-head pose/mouth variants
  - Format B retirement (hard error) and Format C v3.0 rules (8-10m runtime, 4.0s/4.5s pacing, max 3 DSLR plate uses, 1 3s Omni 1.2 Flash hero clip per minute)
"""
import argparse
import collections
import json
import math
import os
import re
import sys

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from animlib import (
    ANIMATED_CLASSES,
    CLASSES,
    DISINT_STYLES,
    ENTER_STYLES,
    LAYER_FACTOR,
    SURFACES_REFLECTIVE,
    TRANSITIONS as ANIM_TRANSITIONS,
    cam_state,
    disint_end,
    eval_actor,
    hex2rgb,
    iter_scene_panels,
    iter_subtitles,
    normalize_camera,
    render_text,
    resolve_camera_keys,
    scene_windows,
)
from asset_qc import detect_cropped_bottom
from motion_cards import CARD_KINDS

MAX_FOCAL_PROPS_PER_SCENE = 2
MAX_DIEGETIC_CARDS_FORMAT_A = 5
FORMAT_C_STD_CEILING_S = 4.0
FORMAT_C_RICH_CEILING_S = 4.5
FORMAT_C_MAX_PLATE_USES = 3
FORMAT_C_MIN_RUNTIME_S = 480.0
FORMAT_C_MAX_RUNTIME_S = 600.0
FORMAT_C_MIN_HERO_CLIP_S = 3.0
VALID_MOTION_AXES = {"X_LATERAL", "Z_PERSPECTIVE"}
STATIC_FORBIDDEN = (
    "enter_at", "p0", "p1", "t0", "t1", "deg_per_sec", "amp_deg",
    "start_at", "fps", "allow_reuse", "vx", "vy", "parent", "orient_to_path",
)
TRANSITIONS = {"cut", "smoke_wipe"} | set(ANIM_TRANSITIONS.keys())
SMOOTH_TRANSITIONS = {"smoke_wipe"} | set(ANIM_TRANSITIONS.keys())
MODES = {"formation", "simple", "disintegration"}
VISUAL_MODES = {"INTERACTIVE_SCENE", "STAGE", "FULL_ART"}
REACT_STYLES = {"bob", "beat_pop", "shake", "slide_in"}
VIRAL_FX_KINDS = {"paparazzi_flash", "earthquake", "red_string", "speed_lines", "vignette_pulse"}
PASSIVE_FX_KINDS = {"ambient_motes", "glow", "vignette_pulse"}
FX_KINDS = {
    "rain", "glow", "puff", "trail", "particle_rain", "stack_pile",
    "comic_fx", "grid_multiply", "shelf_deplete", "map_route",
    "smoke_plume", "recoil_blast", "split_fracture", "ambient_motes",
    "pointer_label", "spinning_clock", "target_reticle", "fire_aura",
} | VIRAL_FX_KINDS


def hexn(h):
    return h.upper() if h else h


def _is_raw_asset_path(rel_path: str | None) -> bool:
    if not rel_path or not isinstance(rel_path, str):
        return False
    norm = rel_path.replace("\\", "/").lower()
    return norm.startswith("raw_assets/") or "/raw_assets/" in norm


def _sprite_aspect(sp, assets_dir):
    if sp.get("aspect"):
        return float(sp["aspect"])
    if sp.get("size") and len(sp["size"]) == 2 and sp["size"][1] > 0:
        return sp["size"][0] / float(sp["size"][1])
    rel = sp.get("path") or sp.get("file") or ""
    if assets_dir and rel:
        p = rel if os.path.isabs(rel) else os.path.join(assets_dir, rel)
        if os.path.exists(p):
            try:
                from PIL import Image
                with Image.open(p) as im:
                    w, h = im.size
                    if h > 0:
                        return w / float(h)
            except Exception:
                pass
    return 0.55


def _bbox_norm(wx, wy, world_h, scale, anchor, aspect, Wpx, Hpx):
    nh = world_h * scale
    nw = nh * aspect * (Hpx / max(Wpx, 1))
    ax, ay = anchor[0], anchor[1]
    x0 = wx - ax * nw
    y0 = wy - ay * nh
    return x0, y0, x0 + nw, y0 + nh


def _overlap_frac(box_a, box_b):
    ix0, iy0 = max(box_a[0], box_b[0]), max(box_a[1], box_b[1])
    ix1, iy1 = min(box_a[2], box_b[2]), min(box_a[3], box_b[3])
    if ix1 <= ix0 or iy1 <= iy0:
        return 0.0
    inter = (ix1 - ix0) * (iy1 - iy0)
    area_b = max((box_b[2] - box_b[0]) * (box_b[3] - box_b[1]), 1e-9)
    return inter / area_b


def _extract_hero_clip_meta(scene: dict) -> list[dict]:
    found: list[dict] = []
    for key in ("hero_clip", "video_clip"):
        val = scene.get(key)
        if val:
            found.append(val if isinstance(val, dict) else {"enabled": True, "path": val} if isinstance(val, str) else {"enabled": True})
    if not found and str(scene.get("kind") or "").lower() == "hero_clip":
        found.append({"enabled": True})
    for _, panel in iter_scene_panels(scene, str(scene.get("id") or "scene")):
        if panel is not scene:
            for key in ("hero_clip", "video_clip"):
                val = panel.get(key)
                if val:
                    item = val if isinstance(val, dict) else {"enabled": True, "path": val} if isinstance(val, str) else {"enabled": True}
                    if item not in found:
                        found.append(item)
        # hero_clip/video_clip is scene/panel-level only (render.py ignores actor-level clips)
    return found


def _resolve_hero_clip_path(cm: dict, bp: dict) -> str | None:
    """Resolve hero_clip/video_clip file path using the same bucket lookup as render.py."""
    assets = bp.get("assets") if isinstance(bp.get("assets"), dict) else {}
    rel = cm.get("path") or cm.get("file")
    if not rel:
        clip_id = cm.get("id") or cm.get("clip")
        if clip_id:
            for bucket in ("video_clips", "hero_clips", "clips"):
                bdict = assets.get(bucket)
                if isinstance(bdict, dict) and clip_id in bdict:
                    entry = bdict[clip_id]
                    rel = entry.get("path") if isinstance(entry, dict) else entry
                    break
    if isinstance(rel, str):
        for bucket in ("video_clips", "hero_clips", "clips"):
            bdict = assets.get(bucket)
            if isinstance(bdict, dict) and rel in bdict:
                entry = bdict[rel]
                rel = entry.get("path") if isinstance(entry, dict) else entry
                break
    return rel if isinstance(rel, str) and rel else None


def _is_hero_clip_scene(scene: dict) -> bool:
    return bool(_extract_hero_clip_meta(scene))


def _panel_has_rich_motion(panel: dict) -> bool:
    if _is_hero_clip_scene(panel):
        return True
    if panel.get("cards") or panel.get("living_plate"):
        return True
    if any(f.get("kind") not in PASSIVE_FX_KINDS for f in (panel.get("fx") or [])):
        return True
    for a in (panel.get("actors") or []):
        cls = a.get("class")
        if cls in ("PATH_MOVE", "DISINTEGRATE"):
            return True
        if cls == "KEYFRAME_TRACK" and len(a.get("keys") or []) >= 2:
            return True
        if cls == "POSE_SEQUENCE" and len(a.get("poses") or []) >= 2:
            return True
        if a.get("articulated_rig"):
            return True
    return False


def _has_rich_animated_beat(scene: dict) -> bool:
    """Require genuine continuous animation/UI/FX (never pass static split_screen or passive glow/motes)."""
    if _is_hero_clip_scene(scene):
        return True
    if _panel_has_rich_motion(scene):
        return True
    if isinstance(scene.get("split_screen"), dict):
        return any(_panel_has_rich_motion(p) for _, p in iter_scene_panels(scene, scene.get("id", "split")))
    return False


def _has_lipsync_variants(actor: dict, sprites: dict) -> bool:
    pose_sprites = {p.get("sprite") for p in (actor.get("poses") or []) if p.get("sprite") in sprites}
    if len(pose_sprites) >= 2:
        return True
    mouth_sprites = {m for m in (actor.get("mouth_sprites") or []) if m in sprites}
    if len(mouth_sprites) >= 2:
        return True
    return False


def _validate_speaking_windows(sw_list, dur: float, panel_id: str, actor_id: str, err) -> bool:
    """Validate speaking_windows is a non-empty list of valid in-scene [t0, t1] intervals."""
    if not isinstance(sw_list, list) or len(sw_list) == 0:
        err(panel_id, f"actor '{actor_id}' speaking_windows must be a non-empty list of [t0, t1] pairs")
        return False
    ok = True
    for wi, win_pair in enumerate(sw_list):
        if not isinstance(win_pair, (list, tuple)) or len(win_pair) != 2:
            err(panel_id, f"actor '{actor_id}' speaking_windows[{wi}] must be a [t0, t1] pair")
            ok = False
            continue
        try:
            w0, w1 = float(win_pair[0]), float(win_pair[1])
        except (TypeError, ValueError):
            err(panel_id, f"actor '{actor_id}' speaking_windows[{wi}] must contain numeric timestamps")
            ok = False
            continue
        if w1 <= w0:
            err(panel_id, f"actor '{actor_id}' speaking_windows[{wi}] inverted/zero-length ([{w0:.2f}, {w1:.2f}])")
            ok = False
        if w0 < -0.01 or w1 > dur + 0.05:
            err(panel_id, f"actor '{actor_id}' speaking_windows[{wi}] ([{w0:.2f}, {w1:.2f}]) outside scene (0..{dur:.2f})")
            ok = False
    return ok


def _resolve_aspects(bp, loaded_sprites=None, assets_dir=None):
    aspects = {}
    if loaded_sprites:
        for sid, sp in loaded_sprites.items():
            frames = sp.get("frames") or []
            if frames:
                sh, sw = frames[0].shape[:2]
                if sh > 0:
                    aspects[sid] = float(sw) / float(sh)
        return aspects

    sprites = (bp.get("assets") or {}).get("sprites") or {}
    for sid, sp in sprites.items():
        aspects[sid] = _sprite_aspect(sp, assets_dir)
    return aspects


def check_proportions_and_poses(bp, loaded_sprites=None, assets_dir=None):
    errors, warnings = [], []
    meta = bp.get("meta") or {}
    fmt = str(meta.get("format") or "A").upper()
    sprites = (bp.get("assets") or {}).get("sprites") or {}
    scenes = bp.get("scenes") or []
    aspects = _resolve_aspects(bp, loaded_sprites=loaded_sprites, assets_dir=assets_dir)

    char_body_uses = collections.defaultdict(list)
    for s_idx, s in enumerate(scenes):
        base_sid = s.get("id", f"s{s_idx + 1}")
        for pid_lbl, panel in iter_scene_panels(s, base_sid):
            act_by_id = {a.get("id"): a for a in (panel.get("actors") or []) if isinstance(a, dict) and a.get("id")}
            for a in panel.get("actors") or []:
                if not isinstance(a, dict):
                    continue
                cls = a.get("class")
                sp_id = a.get("sprite") or ((a.get("poses") or [{}])[0].get("sprite") if cls == "POSE_SEQUENCE" else None)
                sp_m = sprites.get(sp_id, {}) if sp_id else {}
                if a.get("role") == "character":
                    pose_sprites = (
                        [p.get("sprite") for p in (a.get("poses") or []) if isinstance(p, dict) and p.get("sprite")]
                        if (cls == "POSE_SEQUENCE" or a.get("poses"))
                        else []
                    )
                    body_sprites_check = list(dict.fromkeys(([a["sprite"]] if a.get("sprite") else []) + pose_sprites))
                    if body_sprites_check and (cls != "POSE_SEQUENCE" or len(a.get("poses") or []) < 2):
                        for b_sp in body_sprites_check:
                            char_body_uses[b_sp].append((s_idx, pid_lbl))

                    for chk_sp in body_sprites_check:
                        chk_m = sprites.get(chk_sp, {})
                        is_cropped = bool(chk_m.get("is_cropped_bottom")) or (a.get("framing") in ("thigh_up", "waist_up"))
                        if not is_cropped and loaded_sprites and chk_sp in loaded_sprites and loaded_sprites[chk_sp].get("frames"):
                            is_cropped = detect_cropped_bottom(loaded_sprites[chk_sp]["frames"][0])["is_cropped_bottom"]
                        elif not is_cropped and assets_dir and chk_m.get("path"):
                            cand_p = chk_m["path"] if os.path.isabs(chk_m["path"]) else os.path.join(assets_dir, chk_m["path"])
                            if os.path.isfile(cand_p):
                                is_cropped = detect_cropped_bottom(cand_p)["is_cropped_bottom"]
                        if is_cropped:
                            wy_val = float(a.get("wy", 0.5))
                            anc_y = float((a.get("anchor") or chk_m.get("anchor") or [0.5, 1.0])[1])
                            if anc_y >= 0.90 and wy_val < 0.9999:
                                errors.append(
                                    f"[{pid_lbl}] half-cut/cropped body '{a.get('id')}' ('{chk_sp}') floats above frame bottom at wy={wy_val:.2f} "
                                    f"(pin wy >= 1.00 flush with bottom screen edge or use a full-body cutout)"
                                )
                                break


    for sp_id, uses in char_body_uses.items():
        if sprites.get(sp_id, {}).get("hero_pose"):
            continue
        for (i1, s1), (i2, s2) in zip(uses[:-1], uses[1:]):
            if (i2 - i1) <= 1 and s1.split(":")[0] != s2.split(":")[0]:
                errors.append(
                    f"[{s2}] character body cutout '{sp_id}' reused back-to-back ({s1} -> {s2}); "
                    f"use distinct poses, angle cutouts, or 3s hero video clips"
                )
            elif fmt == "A" and (i2 - i1) == 2 and len(uses) >= 3:
                warnings.append(
                    f"[{s2}] character body cutout '{sp_id}' reused 1 scene apart ({s1} -> {s2}) across {len(uses)} scenes"
                )
    # Hard Format A reuse caps + W2H/wide-character scale clash + live zoomed framing checks
    _fmt_u = str((bp.get("meta") or {}).get("format") or "A").upper()
    _char_sprite_scenes = collections.defaultdict(set)
    _prop_sprite_scenes = collections.defaultdict(set)
    for _si, _sc in enumerate(bp.get("scenes") or []):
        _sid = _sc.get("id", f"s{_si + 1}")
        for _pid, _pan in iter_scene_panels(_sc, _sid):
            _pactors = _pan.get("actors") or []
            _has_w2h = any(a.get("role") == "hand" or str(a.get("sprite", "")).startswith("w2h_") for a in _pactors)
            _has_wide_char = any(a.get("role") == "character" and not a.get("allow_w2h_overlap") for a in _pactors)
            if _has_w2h and _has_wide_char:
                errors.append(f"{_pid}: macro first-person W2H hand cannot share a scene with a wide-shot full-body character (scale clash)")
            for _a in _pactors:
                _role = _a.get("role", "")
                _snames = []
                if _a.get("sprite"):
                    _snames.append(_a["sprite"])
                for _p in (_a.get("poses") or []):
                    if _p.get("sprite"):
                        _snames.append(_p["sprite"])
                for _sn in set(_snames):
                    if _role == "character":
                        _char_sprite_scenes[_sn].add(_sid)
                    elif _role == "prop":
                        _prop_sprite_scenes[_sn].add(_sid)
    # Live zoomed side-edge slice & facial expression beat checks
    for _si, _sc in enumerate(bp.get("scenes") or []):
        _sid = _sc.get("id", f"s{_si + 1}")
        _sdur = float(_sc.get("end", 0.0)) - float(_sc.get("start", 0.0))
        for _pid, _pan in iter_scene_panels(_sc, _sid):
            _pactors = _pan.get("actors") or []
            _amap = {a["id"]: a for a in _pactors if "id" in a}
            _cam_keys = (_pan.get("camera") or {}).get("keys") or []
            _msz = (bp.get("meta") or {}).get("size") or ([1920, 1080] if _fmt_u == "C" else [1080, 1920])
            _pw, _ph = int(_msz[0]), int(_msz[1])
            if _sc.get("split_screen"):
                _ss = _sc["split_screen"]
                _sori = str(_ss.get("orientation") or "horizontal").lower()
                _srat = float(_ss.get("ratio", 0.5))
                _is_second = _pid.endswith(":bottom") or _pid.endswith(":right")
                _frac = (1.0 - _srat) if _is_second else _srat
                if _sori == "vertical":
                    _pw = max(1, int(round(_pw * _frac)))
                else:
                    _ph = max(1, int(round(_ph * _frac)))
            if _cam_keys and _amap:
                _res_keys = resolve_camera_keys(_cam_keys, _amap, sprites, _ph, W=_pw)
                for _rk in _res_keys:
                    _z = float(_rk.get("zoom", 1.0))
                    if _z <= 1.05:
                        continue
                    _cx, _cy = _rk.get("pan") or [0.5, 0.5]
                    _tk = float(_rk.get("t", 0.0))
                    for _a in _pactors:
                        if _a.get("role") != "character":
                            continue
                        _st = eval_actor(_a, _tk, _amap, sprites, _ph, W=_pw)
                        if not _st.get("visible", True):
                            continue
                        _sn = _st.get("sprite_override") or _a.get("sprite") or ((_a.get("poses") or [{}])[0].get("sprite"))
                        _spm = sprites.get(_sn, {})
                        _wh = float(_a.get("world_h") or _spm.get("world_h") or 0.45) * float(_st.get("scale", 1.0))
                        _asp = float(aspects.get(_sn, 0.75))
                        _ww = _wh * _asp * (_ph / float(_pw))
                        _anc = _st.get("anchor_override") or _a.get("anchor") or _spm.get("anchor") or [0.5, 1.0]
                        _layer = int(_a.get("layer", 1))
                        _eff_z, _eff_cx, _eff_cy = cam_state(_z, _cx, _cy, LAYER_FACTOR.get(_layer, 1.0))
                        _x0_w = float(_st["wx"]) - float(_anc[0]) * _ww
                        _x1_w = _x0_w + _ww
                        _sx0 = (_x0_w - _eff_cx) * _eff_z + 0.5
                        _sx1 = (_x1_w - _eff_cx) * _eff_z + 0.5
                        _sw = max(_sx1 - _sx0, 1e-4)
                        _clip_frac = (max(0.0, 0.0 - _sx0) + max(0.0, _sx1 - 1.0)) / _sw
                        if _clip_frac > 0.20 and not _a.get("allow_edge_crop"):
                            errors.append(f"{_pid}: zoomed camera key (t={_tk:.2f}s, zoom={_z:.2f}x) slices live character '{_a['id']}' horizontally ({_clip_frac*100:.0f}% width off-screen > 20%)")
                        _y0_w = float(_st["wy"]) - float(_anc[1]) * _wh
                        _sy0 = (_y0_w - _eff_cy) * _eff_z + 0.5
                        if _sy0 < -0.03 and not _a.get("allow_top_clip"):
                            errors.append(f"{_pid}: zoomed camera key (t={_tk:.2f}s, zoom={_z:.2f}x) chops top of live character '{_a['id']}' (sy0={_sy0:.2f} < -0.03)")
    if _fmt_u == "A":
        for _sn, _scset in _char_sprite_scenes.items():
            if len(_scset) > 3:
                errors.append(f"global: static character/animal cutout '{_sn}' reused in {len(_scset)} scenes (>3 Format A cap; generate distinct angle cutouts or 3s hero video clips)")
        for _sn, _scset in _prop_sprite_scenes.items():
            if len(_scset) > 4:
                errors.append(f"global: static inanimate prop '{_sn}' reused in {len(_scset)} scenes (>4 Format A cap)")
    # Kinetic Cold Open check on s01 (first scene)
    _scenes_all = bp.get("scenes") or []
    if _scenes_all:
        _sc0 = _scenes_all[0]
        _s0id = _sc0.get("id", "s01")
        _has_kinetic_0 = _is_hero_clip_scene(_sc0)
        for _pid0, _pan0 in iter_scene_panels(_sc0, _s0id):
            for _a0 in (_pan0.get("actors") or []):
                _cls0 = str(_a0.get("class") or "").upper()
                if _cls0 == "PATH_MOVE":
                    _t0_val = float(_a0.get("t0", _a0.get("enter_at", 0.0)))
                    if _t0_val <= 0.15:
                        _has_kinetic_0 = True
            _ck0 = (_pan0.get("camera") or {}).get("keys") or []
            if len(_ck0) >= 2:
                _k_first = _ck0[0]
                for _k_next in _ck0[1:]:
                    if float(_k_next.get("t", 99)) <= 0.5:
                        _z_diff = abs(float(_k_next.get("zoom", 1.0)) - float(_k_first.get("zoom", 1.0))) > 0.03
                        _p_diff = (_k_next.get("pan") != _k_first.get("pan")) or (_k_next.get("focus_target") != _k_first.get("focus_target"))
                        if _z_diff or _p_diff:
                            _has_kinetic_0 = True
                            break
        if not _has_kinetic_0:
            _msg0 = f"[{_s0id}] cold open lacks immediate kinetic motion in 0.0-0.5s (add PATH_MOVE/3s hero video clip starting <=0.15s or camera punch/reveal <=0.5s)"
            if _fmt_u == "A":
                errors.append(_msg0)
            else:
                warnings.append(_msg0)
    return errors, warnings


def lint(bp, assets_dir=None, font_path=None, allow_short_runtime=False):
    E, W = [], []
    err = lambda sid, m: E.append(f"[{sid}] {m}")
    warn = lambda sid, m: W.append(f"[{sid}] {m}")

    meta = bp.get("meta", {})
    for k in ("fps", "size", "runtime_s", "format"):
        if k not in meta:
            err("meta", f"missing meta.{k}")
    if E:
        return E, W, {}
    fmt, runtime, fps = str(meta["format"]).upper(), float(meta["runtime_s"]), meta["fps"]
    if fmt == "B":
        err("meta", "Format B (Mid-Form) is retired; use Format A (Shorts, 9:16) or Format C (8-10 min Long-Form, 16:9)")
        return E, W, {"format": fmt}
    Wpx, Hpx = meta["size"]
    portrait = Hpx > Wpx
    if fmt == "A" and not portrait:
        err("meta", f"Format A (35-42s sweet spot / <= 45s hard cap Short) MUST be vertical 9:16 portrait (got {Wpx}x{Hpx})")
    if fmt == "C" and (portrait or [int(Wpx), int(Hpx)] != [1920, 1080]):
        err("meta", f"Format C (8-10 min Long-Form) MUST be 1920x1080 (16:9), got {Wpx}x{Hpx}")
    if fmt == "A" and runtime > 45.5:
        err("meta", f"Format A Short runtime {runtime:.1f}s exceeds 45s hard cap (35-42s sweet spot / <= 45s hard cap)")
    elif fmt == "A" and runtime > 42.5:
        warn("meta", f"Format A Short runtime {runtime:.1f}s exceeds 42s sweet spot (35-42s sweet spot / <= 45s hard cap)")
    if fmt == "A" and runtime < 34.5:
        warn("meta", f"Format A Short runtime {runtime:.1f}s is below 35s target (35-42s sweet spot / <= 45s hard cap)")
    if fmt == "C" and (runtime < FORMAT_C_MIN_RUNTIME_S or runtime > FORMAT_C_MAX_RUNTIME_S):
        rt_msg = (
            f"Format C runtime {runtime / 60.0:.2f} min outside 8-10 min target "
            f"({FORMAT_C_MIN_RUNTIME_S:.0f}-{FORMAT_C_MAX_RUNTIME_S:.0f}s)"
        )
        if allow_short_runtime:
            warn("meta", rt_msg)
        else:
            err("meta", rt_msg)
    pacing_caps = {"A": (2.0, 3.5), "C": (FORMAT_C_STD_CEILING_S, FORMAT_C_RICH_CEILING_S)}
    std_ceiling, abs_ceiling = pacing_caps.get(fmt, (2.0, 3.5))
    ceiling = float(meta.get("hold_ceiling_s", abs_ceiling))
    if ceiling > abs_ceiling + 1e-6:
        err("meta", f"Format {fmt} hold_ceiling_s={ceiling:.2f}s exceeds {abs_ceiling:.1f}s absolute ceiling")

    sprites = bp.get("assets", {}).get("sprites", {})
    plates = bp.get("assets", {}).get("plates", {})
    scenes = bp.get("scenes", [])
    if not scenes:
        err("meta", "no scenes")
        return E, W, {}
    ids = [s.get("id", f"scene_{i}") for i, s in enumerate(scenes)]
    for i, s in enumerate(scenes):
        if not s.get("id"):
            err(f"scene_{i}", "scene missing required 'id'")
    if len(set(ids)) != len(ids):
        err("meta", "duplicate scene ids")

    def color_ok(sid, c, what):
        c = hexn(c)
        r, g, b = hex2rgb(c)
        if min(r, b) - g > 45:
            err(sid, f"{what} color {c} is magenta/pink/purple-like and will fight the #FF00FF key")

    aspects = {}
    for sid, sp in sprites.items():
        if "world_h" not in sp:
            err(f"asset:{sid}", "sprite needs world_h (fraction of frame height)")
        if "camera_angle" not in sp:
            warn(f"asset:{sid}", "no camera_angle: perspective match cannot be verified")
        if _is_raw_asset_path(sp.get("path")):
            err(f"asset:{sid}", f"sprite path '{sp['path']}' references raw_assets/ directly; run tools/watermark_remover.py into cleaned_assets/ first")
        if assets_dir and sp.get("path"):
            cand_p = sp["path"] if os.path.isabs(sp["path"]) else os.path.join(assets_dir, sp["path"])
            if not os.path.exists(cand_p):
                err(f"asset:{sid}", f"missing file {sp['path']}")
        aspects[sid] = _sprite_aspect(sp, assets_dir)

    for pid, pl in plates.items():
        if _is_raw_asset_path(pl.get("path")):
            err(f"plate:{pid}", f"plate path '{pl['path']}' references raw_assets/ directly; run tools/watermark_remover.py into cleaned_assets/ first")
        if assets_dir and pl.get("path"):
            cand_pl = pl["path"] if os.path.isabs(pl["path"]) else os.path.join(assets_dir, pl["path"])
            if not os.path.exists(cand_pl):
                err(f"plate:{pid}", f"missing file {pl['path']}")
        if pl.get("plate_motion_axis") and str(pl["plate_motion_axis"]).upper() not in VALID_MOTION_AXES:
            err(f"plate:{pid}", f"invalid plate_motion_axis '{pl['plate_motion_axis']}' (expected X_LATERAL or Z_PERSPECTIVE)")

    if meta.get("lipsync"):
        err("meta", "Rhubarb stickman lipsync is banned (zero stickman characters anywhere; use speaking_windows on baked-head characters or 3s hero video clips)")

    W_ = scene_windows(bp)
    all_subs = sorted(iter_subtitles(bp, W_), key=lambda x: (x["start"], x["end"]))
    if fmt == "A" and W_:
        _raw_tail = float(meta.get("tail_s", 0.20))
        if _raw_tail > 0.25 + 1e-6:
            err("meta", f"Format A meta.tail_s={_raw_tail:.2f}s exceeds 0.25s max")
        _eff_tail = 0.0 if abs(runtime - W_[-1]["vend"]) <= 1e-3 else min(max(0.0, _raw_tail), 0.25)
        if all_subs:
            _total_end = max(w["vend"] for w in W_) + _eff_tail
            _last_sub_end = max(float(x.get("end", 0.0)) for x in all_subs)
            if _total_end - _last_sub_end > 0.25 + 1e-6:
                err("meta", f"Format A dead outro tail {_total_end - _last_sub_end:.2f}s exceeds 0.25s max (snap-cut within 0.20-0.25s of last word)")

    used_sprites, formed = set(), {}
    char_signatures = {}
    seen_body_plate_cam = {}
    mode_time = {"formation": 0.0, "simple": 0.0, "disintegration": 0.0}
    narr_scene_count = 0
    total_formation_actors, drop_in_actors = 0, 0
    total_cards = 0
    speaking_cnt = 0
    heavy_scenes = 0
    hero_clip_times = []
    fallback_font = font_path or meta.get("font") or "Inter-ExtraBold.ttf"
    _HEAVY_FS_FX = {"speed_lines", "earthquake", "paparazzi_flash"}

    def _validate_cards_and_fx(panel_id, panel, dur, aid_map, y_offset=0.0, y_scale=1.0, scene_start_t=0.0):
        nonlocal total_cards
        has_motion = False
        cards = panel.get("cards") or []
        total_cards += len(cards)
        sub_safe_y = 0.68 if portrait else 0.80
        for ci, c in enumerate(cards):
            if not isinstance(c, dict):
                err(panel_id, f"cards[{ci}] must be an object")
                continue
            ckind = c.get("kind")
            if ckind not in CARD_KINDS:
                err(panel_id, f"cards[{ci}] invalid kind '{ckind}'")
                continue
            cat, cdur = float(c.get("at", 0.0)), float(c.get("dur", 1.5))
            if not (0.0 <= cat <= dur + 0.05) or cdur <= 0.0:
                err(panel_id, f"cards[{ci}] invalid timing (at={cat}, dur={cdur})")
            if scene_start_t + cat < 3.0 - 1e-6:
                err(panel_id, f"cards[{ci}] ('{ckind}') appears at t={scene_start_t + cat:.2f}s (< 3.0s); top info/location boxes and cards are banned during 0:00-0:03")
            cpos = c.get("pos")
            if isinstance(cpos, (list, tuple)) and len(cpos) == 2:
                full_y = y_offset + float(cpos[1]) * y_scale
                if full_y >= sub_safe_y:
                    err(panel_id, f"cards[{ci}] full-frame pos y={full_y:.2f} overlaps bottom subtitle zone (>= {sub_safe_y:.2f})")
            if str(c.get("enter") or "").strip().lower() == "slam":
                err(panel_id, f"cards[{ci}] enter='slam' is banned")
            if ckind == "price_tag" and c.get("stamp_text"):
                err(panel_id, f"cards[{ci}] price_tag stamp_text is banned")
            if ckind == "ink_markup" and str(c.get("shape") or "").strip().lower() == "rubber_stamp":
                err(panel_id, f"cards[{ci}] ink_markup rubber_stamp is banned")
            for ai, ann in enumerate(c.get("annotations") or []):
                if isinstance(ann, dict) and str(ann.get("type") or "").strip().lower() == "stamp":
                    err(panel_id, f"cards[{ci}] annotations[{ai}] type='stamp' is banned")
            c_att = c.get("attach_to")
            if isinstance(c_att, dict) and c_att.get("id") and c_att["id"] not in aid_map:
                err(panel_id, f"cards[{ci}] attach_to '{c_att['id']}' not found in scene actors")
            if c.get("fit_to_actor") and c["fit_to_actor"] not in aid_map:
                err(panel_id, f"cards[{ci}] fit_to_actor '{c['fit_to_actor']}' not found in scene actors")
            for ii, ic in enumerate(c.get("icons") or []):
                if isinstance(ic, dict) and ic.get("sprite"):
                    if ic["sprite"] not in sprites:
                        err(panel_id, f"cards[{ci}].icons[{ii}] unknown sprite '{ic['sprite']}'")
                    else:
                        used_sprites.add(ic["sprite"])
            has_motion = True

        fx = panel.get("fx") or []
        hcnt = 0
        for fi, f in enumerate(fx):
            if str(f.get("effect") or "").strip().lower() == "sweat_drops":
                err(panel_id, f"fx[{fi}] sweat_drops is retired")
                continue
            fkind = f.get("kind")
            if fkind not in FX_KINDS:
                err(panel_id, f"fx[{fi}] unknown fx kind '{fkind}'")
                continue
            if fkind == "pointer_label" and (scene_start_t + float(f.get("start", 0.0))) < 3.0 - 1e-6:
                err(panel_id, f"fx[{fi}] pointer_label appears at t={scene_start_t + float(f.get('start', 0.0)):.2f}s (< 3.0s); pointer_label overlays are banned during 0:00-0:03")
            if fkind in _HEAVY_FS_FX:
                hcnt += 1
            if fkind in ("particle_rain", "stack_pile", "shelf_deplete", "split_fracture"):
                fsp = f.get("sprite")
                if not fsp or fsp not in sprites:
                    err(panel_id, f"fx[{fi}] {fkind} requires registered sprite")
                else:
                    used_sprites.add(fsp)
                    has_motion = True
            if fkind == "trail" and f.get("actor_id") and f["actor_id"] not in aid_map:
                err(panel_id, f"fx[{fi}] {fkind} actor_id '{f['actor_id']}' not found in scene actors")
            if fkind == "target_reticle":
                rtgt = f.get("actor_id") or f.get("target") or (f.get("attach_to", {}).get("id") if isinstance(f.get("attach_to"), dict) else None)
                if rtgt and rtgt not in aid_map:
                    err(panel_id, f"fx[{fi}] target_reticle target '{rtgt}' not found in scene actors")
            if fkind == "comic_fx" and isinstance(f.get("attach_to"), dict) and f["attach_to"].get("id") and f["attach_to"]["id"] not in aid_map:
                err(panel_id, f"fx[{fi}] comic_fx attach_to '{f['attach_to']['id']}' not found in scene actors")
            if fkind == "red_string":
                for rk in ("from", "to", "from_actor", "to_actor"):
                    val = f.get(rk)
                    ref_id = val.get("id") if isinstance(val, dict) else (val if isinstance(val, str) else None)
                    if ref_id and ref_id not in aid_map:
                        err(panel_id, f"fx[{fi}] red_string {rk} '{ref_id}' not found in scene actors")
            if fkind in VIRAL_FX_KINDS or fkind in ("comic_fx", "grid_multiply", "map_route", "split_fracture", "recoil_blast", "smoke_plume", "pointer_label", "spinning_clock", "target_reticle", "fire_aura"):
                has_motion = True
            if f.get("color"):
                color_ok(panel_id, f["color"], "fx")
        pointer_cnt = sum(1 for f in (panel.get("fx") or []) if isinstance(f, dict) and f.get("kind") == "pointer_label")
        card_cnt = len(panel.get("cards") or [])
        if (card_cnt > 0 and pointer_cnt > 0) or pointer_cnt > 1:
            err(panel_id, f"text overlay overload: {card_cnt} card(s) + {pointer_cnt} pointer_label(s) (max 1 text overlay per scene on top of subtitles)")
        for fi, f in enumerate(panel.get("fx") or []):
            if isinstance(f, dict) and f.get("kind") == "smoke_plume" and isinstance(f.get("attach_to"), dict):
                sp_att_id = f["attach_to"].get("id")
                if sp_att_id and sp_att_id not in aid_map:
                    err(panel_id, f"fx[{fi}] smoke_plume attach_to '{sp_att_id}' not found in scene actors")
        if hcnt > 2:
            err(panel_id, f"{hcnt} heavy full-screen FX stacked in one scene/panel (max 2)")
        return has_motion, hcnt

    def _validate_panel(panel_id, panel, dur, solo, mode, vmode, is_split_sub=False, panel_W=Wpx, panel_H=Hpx, y_offset=0.0, y_scale=1.0, scene_start_t=0.0):
        nonlocal total_formation_actors, drop_in_actors, speaking_cnt

        plate_ref = panel.get("plate")
        if isinstance(plate_ref, dict) and "solid" in plate_ref:
            try:
                hex2rgb(plate_ref["solid"])
            except Exception:
                err(panel_id, f"invalid solid plate hex color '{plate_ref.get('solid')}'")
            plate = {"ground_y": float(plate_ref.get("ground_y", 0.78 if portrait else 0.82))}
        elif plate_ref is None and _is_hero_clip_scene(panel):
            plate = {}
        else:
            plate = plates.get(plate_ref)
            if not plate:
                err(panel_id, f"unknown plate '{plate_ref}'")
                plate = {}
        plate_ground_y = float(plate.get("ground_y", 0.78 if portrait else 0.82))
        plate_axis = panel.get("plate_motion_axis") or plate.get("plate_motion_axis")
        if plate_axis is not None:
            plate_axis = str(plate_axis).upper()
            if plate_axis not in VALID_MOTION_AXES:
                err(panel_id, f"invalid plate_motion_axis '{plate_axis}' (expected X_LATERAL or Z_PERSPECTIVE)")

        actors = panel.get("actors") or []
        aid = {}
        for ai_idx, a in enumerate(actors):
            a_id = a.get("id")
            if not a_id:
                err(panel_id, f"actors[{ai_idx}] missing required 'id'")
                a_id = f"_anon_{ai_idx}"
                a["id"] = a_id
            aid[a_id] = a
        if len(aid) != len(actors):
            err(panel_id, "duplicate actor ids in panel")

        focal_props = [
            a for a in actors
            if a.get("role") == "prop"
            and not a.get("ambient")
            and int(a.get("layer", 1)) != 3
            and not a.get("attach_to")
        ]
        if len(focal_props) > MAX_FOCAL_PROPS_PER_SCENE:
            err(panel_id, f"{len(focal_props)} focal props in scene/panel (max {MAX_FOCAL_PROPS_PER_SCENE})")

        raw_keys = normalize_camera(panel.get("camera"), dur)
        keys = resolve_camera_keys(raw_keys, aid, sprites, panel_H, W=panel_W)
        for k in keys:
            if not (1.0 <= float(k["zoom"]) <= 3.2):
                err(panel_id, f"camera zoom {k['zoom']} outside 1.0-3.2")

        has_char_in_scene = any(a.get("role") == "character" for a in actors)
        has_dominant_motion = any(a.get("class") == "PATH_MOVE" for a in actors)
        z_vals = [float(k["zoom"]) for k in keys]
        z_span = (max(z_vals) - min(z_vals)) if z_vals else 0.0
        pan_travel = sum(
            math.hypot(float(kb["pan"][0]) - float(ka["pan"][0]), float(kb["pan"][1]) - float(ka["pan"][1]))
            for ka, kb in zip(keys[:-1], keys[1:])
        )
        focus_targets = tuple(k.get("focus_target") for k in raw_keys if k.get("focus_target"))
        has_focus_target_shift = len(set(focus_targets)) >= 2 or (bool(focus_targets) and z_span >= 0.08)
        has_cam_motion = (z_span >= 0.08) or (pan_travel >= 0.06) or has_focus_target_shift

        if has_char_in_scene and solo >= 1.0 and not (bool(panel.get("static_camera")) and has_dominant_motion):
            if not has_cam_motion:
                err(
                    panel_id,
                    f"character scene ({solo:.2f}s) has dead-static camera (zoom span={z_span:.2f}, pan={pan_travel:.2f}); "
                    f"choreograph story-driven camera.keys[] (e.g. focus_target head/side/prop -> wide pull-out -> side focus)",
                )
        if has_char_in_scene and solo >= 2.0 and len(keys) < 3 and not has_dominant_motion and not is_split_sub:
            warn(
                panel_id,
                f"rich character scene ({solo:.2f}s) has only {len(keys)} camera keyframes; "
                f"use >= 3 story-driven camera.keys[]",
            )

        if fmt == "A" and isinstance(plate_ref, str):
            cam_choreo_sig = (
                round(min(z_vals), 1) if z_vals else 1.0,
                round(max(z_vals), 1) if z_vals else 1.0,
                focus_targets,
                round(pan_travel, 1),
            )
            for a in actors:
                if a.get("role") == "character":
                    if a.get("class") == "POSE_SEQUENCE":
                        p_sps = [p.get("sprite") for p in (a.get("poses") or []) if isinstance(p, dict) and p.get("sprite")]
                        cand_sps = list(dict.fromkeys(([a["sprite"]] if a.get("sprite") else []) + p_sps))
                    else:
                        cand_sps = [a["sprite"]] if a.get("sprite") else []
                    for cand_sp in cand_sps:
                        sig_bpc = (cand_sp, plate_ref, cam_choreo_sig)
                        if sig_bpc in seen_body_plate_cam:
                            prev_sid = seen_body_plate_cam[sig_bpc]
                            err(
                                panel_id,
                                f"ping-pong reuse: '{cand_sp}' on plate '{plate_ref}' repeats identical framing/camera move as {prev_sid} "
                                f"(use a new body pose / 3s hero video clip OR distinct camera focus_target / zoom framing)",
                            )
                        else:
                            seen_body_plate_cam[sig_bpc] = panel_id

        drops = []
        has_stage_actor_motion = False
        single_pose_seqs = []

        for a in actors:
            cls = a.get("class")
            if cls not in CLASSES:
                err(panel_id, f"actor {a.get('id')}: unknown class {cls}")
                continue
            if cls in ANIMATED_CLASSES and cls not in ("POSE_SEQUENCE", "KEYFRAME_TRACK"):
                has_stage_actor_motion = True
            # Strict speaking_windows validation across heads & speaking actors
            has_valid_sw = False
            if "speaking_windows" in a and a["speaking_windows"] is not None:
                has_valid_sw = _validate_speaking_windows(a["speaking_windows"], dur, panel_id, a["id"], err)

            if a.get("role") == "character":
                if (a.get("speaking") or a.get("is_speaking")) and not a.get("speaking_windows"):
                    err(
                        panel_id,
                        f"speaking character '{a['id']}' sets speaking=true without speaking_windows[] "
                        f"(bind lip-sync strictly to character TTS timestamps via speaking_windows: [[t0, t1]] so narrator audio never moves lips)",
                    )
                if has_valid_sw:
                    speaking_cnt += 1
                    if not _has_lipsync_variants(a, sprites):
                        err(
                            panel_id,
                            f"speaking character '{a['id']}' has only 1 frozen pose sprite; "
                            f"provide >= 2 distinct whole-character variants via poses[] or mouth_sprites[]",
                        )
            elif has_valid_sw:
                speaking_cnt += 1

            if a.get("role") == "character":
                if abs(float(a.get("body_sway_deg", 0.0))) > 0.5:
                    err(panel_id, f"character '{a['id']}' sets body_sway_deg={a.get('body_sway_deg')} (flag-like sway banned)")
                if abs(float(a.get("idle_sway", 0.0))) > 0.5:
                    err(panel_id, f"character '{a['id']}' sets idle_sway={a.get('idle_sway')} (flag-like sway banned)")

            actor_sprite_refs = ([a["sprite"]] if a.get("sprite") else [])
            if cls == "POSE_SEQUENCE":
                actor_sprite_refs.extend(p.get("sprite") for p in (a.get("poses") or []) if p.get("sprite"))
            for ref_sp in actor_sprite_refs:
                sp_ref_m = sprites.get(ref_sp, {})
                sp_ref_path = str(sp_ref_m.get("path", "")).replace("\\", "/")
                if (
                    sp_ref_m.get("type") == "narrator_pose"
                    or sp_ref_m.get("role") == "narrator"
                    or "narrator_poses/" in sp_ref_path
                    or "narrator/" in sp_ref_path
                ):
                    err(panel_id, f"actor '{a.get('id')}' uses banned stickman narrator asset '{ref_sp}'")

            if cls == "POSE_SEQUENCE":
                poses = a.get("poses") or []
                if not poses:
                    err(panel_id, f"POSE_SEQUENCE '{a['id']}' needs non-empty poses[]")
                    continue
                for pi, p in enumerate(poses):
                    ps = p.get("sprite")
                    if not ps or ps not in sprites:
                        err(panel_id, f"POSE_SEQUENCE '{a['id']}' pose[{pi}] unknown sprite '{ps}'")
                    else:
                        used_sprites.add(ps)
                    if not (0 <= float(p.get("at", 0.0)) <= dur + 0.01):
                        err(panel_id, f"POSE_SEQUENCE '{a['id']}' pose[{pi}] 'at' outside scene (0..{dur:.2f})")
                sname = a.get("sprite") or poses[0].get("sprite")
                if sname:
                    formed.setdefault(a["id"], sname)
                if len(poses) < 2:
                    single_pose_seqs.append(a["id"])
                else:
                    has_stage_actor_motion = True
            else:
                sname = a.get("sprite") or (formed.get(a["id"]) if cls == "DISINTEGRATE" else None)
                spr = sprites.get(sname)
                if not spr:
                    err(panel_id, f"actor {a['id']}: unknown sprite '{sname}'")
                    continue
                used_sprites.add(sname)

            layer = a.get("layer", 1)
            if layer not in (1, 2, 3):
                err(panel_id, f"actor '{a['id']}' invalid layer {layer} (expected 1, 2, or 3)")

            if cls == "STATIC_WORLD":
                bad = [k for k in STATIC_FORBIDDEN if k in a]
                if bad:
                    err(panel_id, f"STATIC_WORLD '{a['id']}' must not animate (found {bad})")
                if layer not in (1, 3):
                    err(panel_id, f"STATIC_WORLD '{a['id']}' belongs on layer 1 or 3")
                formed.setdefault(a["id"], a.get("sprite"))
            if cls == "PROP_REACT":
                rs = a.get("react_style", "bob")
                if rs not in REACT_STYLES:
                    err(panel_id, f"PROP_REACT '{a['id']}' unknown react_style '{rs}'")
                trig = float(a.get("trigger_at", a.get("enter_at", 0.0)))
                if not (0.0 <= trig <= dur + 0.01):
                    err(panel_id, f"PROP_REACT '{a['id']}' trigger_at outside scene")
                formed.setdefault(a["id"], a.get("sprite"))
            if a.get("role") == "hand" and a.get("sprite") in sprites:
                _h_sp = sprites[a["sprite"]]
                _h_crop = bool(_h_sp.get("is_cropped_bottom"))
                if not _h_crop and assets_dir and _h_sp.get("path"):
                    _hp = _h_sp["path"] if os.path.isabs(_h_sp["path"]) else os.path.join(assets_dir, _h_sp["path"])
                    if os.path.exists(_hp):
                        _h_crop = detect_cropped_bottom(_hp)["is_cropped_bottom"]
                if _h_crop:
                    _h_wys = [float(a.get("wy", 0.5))]
                    if isinstance(a.get("path"), list):
                        _h_wys = [float(pt.get("wy", 0.5)) for pt in a["path"] if isinstance(pt, dict)]
                    elif isinstance(a.get("p0"), (list, tuple)) and isinstance(a.get("p1"), (list, tuple)):
                        _h_wys = [float(a["p0"][1]), float(a["p1"][1])]
                    if any(w < 0.98 for w in _h_wys):
                        err(panel_id, f"W2H hand '{a['id']}' has a cropped bottom sleeve edge but floats at wy={min(_h_wys):.2f} (< 0.98; pin flush to bottom frame edge)")
            if cls == "SWAY_BOTTOM":
                if layer != 2:
                    err(panel_id, f"SWAY_BOTTOM '{a['id']}' must be layer 2 (foreground)")
                if a.get("amp_deg", 2) > 4:
                    err(panel_id, f"SWAY_BOTTOM '{a['id']}' amp_deg {a['amp_deg']} > 4")
            if cls == "ROTATE_CENTER":
                if abs(a.get("deg_per_sec", 90)) > 720:
                    err(panel_id, f"ROTATE_CENTER '{a['id']}' faster than 720 deg/s")
                if a.get("parent") and a["parent"]["id"] not in aid:
                    err(panel_id, f"ROTATE_CENTER '{a['id']}' parent '{a['parent']['id']}' not in this scene")

            if cls == "PATH_MOVE" and a.get("p0") and a.get("p1"):
                if "t0" not in a or "t1" not in a:
                    err(panel_id, f"actor '{a['id']}' PATH_MOVE requires 't0' and 't1'")
                    continue
                if not (0 <= float(a["t0"]) < float(a["t1"]) <= dur + 0.01):
                    err(panel_id, f"actor '{a['id']}' path times outside scene (0..{dur:.2f})")
                act_axis = str(a.get("motion_axis")).upper() if a.get("motion_axis") else None
                if act_axis and act_axis not in VALID_MOTION_AXES:
                    err(panel_id, f"actor '{a['id']}' invalid motion_axis '{act_axis}'")
                if plate_axis and act_axis and plate_axis != act_axis:
                    err(panel_id, f"actor '{a['id']}' motion_axis={act_axis} contradicts plate_motion_axis={plate_axis}")

                s0, s1 = float(a.get("s0", a.get("scale", 1))), float(a.get("s1", a.get("scale", 1)))
                dx_p = abs(float(a["p1"][0]) - float(a["p0"][0]))
                dy_p = abs(float(a["p1"][1]) - float(a["p0"][1]))
                if (act_axis == "X_LATERAL" or plate_axis == "X_LATERAL") and abs(s1 - s0) > 0.02:
                    err(panel_id, f"'{a['id']}' changes scale ({s0:.2f}->{s1:.2f}) on X_LATERAL broadside plate (keep s0 == s1)")
                if (act_axis == "Z_PERSPECTIVE" or plate_axis == "Z_PERSPECTIVE") and dx_p > 0.15 and dy_p < 0.06 and abs(s1 - s0) <= 0.02:
                    err(panel_id, f"'{a['id']}' slides flatly across a Z_PERSPECTIVE plate without depth scaling")

                v = plate.get("vanishing")
                if v and abs(s1 - s0) > 0.02:
                    dx, dy = a["p1"][0] - a["p0"][0], a["p1"][1] - a["p0"][1]
                    vx, vy = v[0] - a["p0"][0], v[1] - a["p0"][1]
                    n1, n2 = math.hypot(dx, dy), math.hypot(vx, vy)
                    if n1 > 1e-6 and n2 > 1e-6:
                        ang = math.degrees(math.acos(max(-1, min(1, (dx * vx + dy * vy) / (n1 * n2)))))
                        if min(ang, 180 - ang) > 15:
                            err(panel_id, f"'{a['id']}' path is {min(ang, 180 - ang):.0f} deg off vanishing line (max 15)")

            if cls in ("FORMATION_ENTER", "FORMATION_DROP"):
                if mode != "formation":
                    err(panel_id, f"{cls} '{a['id']}' only allowed in formation scenes")
                enter_at = float(a.get("enter_at", 0.0))
                if not (0 <= enter_at <= dur):
                    err(panel_id, f"formation '{a['id']}' enter_at outside scene")
                estyle = a.get("enter_style", "drop_in" if cls == "FORMATION_DROP" else "rise_up")
                if estyle not in ENTER_STYLES:
                    err(panel_id, f"{cls} '{a['id']}' invalid enter_style '{estyle}'")
                is_cropped_ent = (a.get("framing") in ("waist_up", "thigh_up")) or (float(a.get("wy", 0.0)) >= 0.95)
                if estyle == "rise_up" and not is_cropped_ent and (bool(a.get("airborne")) or ("wy" in a and abs(float(a["wy"]) - plate_ground_y) > 0.12)):
                    err(panel_id, f"{cls} '{a['id']}' uses enter_style='rise_up' while airborne/elevated")
                total_formation_actors += 1
                if estyle == "drop_in":
                    drop_in_actors += 1
                drops.append(enter_at)
                if a.get("sprite"):
                    formed[a["id"]] = a["sprite"]
                if a.get("reflect") and plate.get("surface") not in SURFACES_REFLECTIVE:
                    err(panel_id, f"reflection on '{a['id']}' requires water/ice/marble surface")

            if cls == "KEYFRAME_TRACK":
                kt_keys = a.get("keys") or []
                for ki, kobj in enumerate(kt_keys):
                    if "t" not in kobj:
                        err(panel_id, f"KEYFRAME_TRACK '{a['id']}' key[{ki}] missing required 't'")
                    elif not (0.0 <= float(kobj["t"]) <= dur + 0.05):
                        err(panel_id, f"KEYFRAME_TRACK '{a['id']}' key[{ki}] t outside scene")
                if len(kt_keys) >= 2:
                    has_stage_actor_motion = True
                if a.get("sprite"):
                    formed.setdefault(a["id"], a["sprite"])

            att_obj = a.get("attach_to")
            if att_obj is not None:
                if not isinstance(att_obj, dict) or not att_obj.get("id"):
                    err(panel_id, f"actor '{a['id']}' attach_to must be an object with 'id'")
                elif att_obj["id"] not in aid:
                    err(panel_id, f"actor '{a['id']}' attach_to target '{att_obj['id']}' not in this scene")
                elif att_obj["id"] == a["id"]:
                    err(panel_id, f"actor '{a['id']}' attach_to cannot reference itself")
                else:
                    seen_att, cur_att = {a["id"]}, att_obj["id"]
                    while cur_att in aid:
                        if cur_att in seen_att:
                            err(panel_id, f"circular attach_to chain detected involving '{a['id']}'")
                            break
                        seen_att.add(cur_att)
                        nxt = aid[cur_att].get("attach_to")
                        cur_att = nxt.get("id") if isinstance(nxt, dict) else None

            if cls == "DISINTEGRATE":
                if mode != "disintegration":
                    err(panel_id, f"DISINTEGRATE '{a['id']}' only allowed in disintegration scenes")
                if a["id"] not in formed:
                    err(panel_id, f"DISINTEGRATE '{a['id']}' was never formed earlier")
                if a.get("disint_style", "shatter_fall") not in DISINT_STYLES:
                    err(panel_id, f"DISINTEGRATE '{a['id']}' invalid disint_style")
                if "start_at" not in a:
                    err(panel_id, f"DISINTEGRATE '{a['id']}' missing required 'start_at'")

            if a.get("accent"):
                color_ok(panel_id, a["accent"], f"actor {a['id']} accent")

        if len(drops) >= 2:
            drops_sorted = sorted(drops)
            sim_count = 1
            for d0, d1 in zip(drops_sorted[:-1], drops_sorted[1:]):
                if (d1 - d0) < 0.095:
                    sim_count += 1
                    if sim_count > 3:
                        err(panel_id, f">3 simultaneous formation drops within 0.10s (stagger by >= 0.10s)")
                        break
                else:
                    sim_count = 1

        cf_motion, hcnt = _validate_cards_and_fx(panel_id, panel, dur, aid, y_offset=y_offset, y_scale=y_scale, scene_start_t=scene_start_t)
        if cf_motion:
            has_stage_actor_motion = True

        t_sample = min(solo * 0.5, max(0.0, dur * 0.5))
        char_boxes = []
        for a in actors:
            cid_lock = a.get("character_id")
            base_sname = a.get("sprite") or formed.get(a["id"])
            if cid_lock and base_sname and base_sname in sprites:
                spm_i = sprites[base_sname]
                sig = (spm_i.get("hoodie_color"), spm_i.get("outfit"), hexn(a.get("accent") or spm_i.get("accent") or ""))
                if cid_lock not in char_signatures:
                    char_signatures[cid_lock] = sig
                else:
                    for idx_k, lbl in enumerate(("hoodie_color", "outfit", "accent")):
                        if char_signatures[cid_lock][idx_k] and sig[idx_k] and char_signatures[cid_lock][idx_k] != sig[idx_k]:
                            err(panel_id, f"character_id '{cid_lock}' changed {lbl} mid-video")

            st = eval_actor(a, t_sample, aid, sprites, panel_H, W=panel_W)
            if not st["visible"]:
                continue
            sname = st.get("sprite_override") or base_sname
            sp_m = sprites.get(sname)
            if not sp_m:
                continue
            anc = st.get("anchor_override") or a.get("anchor") or sp_m.get("anchor") or [0.5, 1.0]
            wh_eff = float(a.get("world_h") or sp_m.get("world_h") or 0.40)
            box = _bbox_norm(st["wx"], st["wy"], wh_eff, st["scale"], anc, aspects.get(sname, 0.55), panel_W, panel_H)

            if box[1] < -0.03 and not bool(a.get("allow_top_clip")) and int(a.get("layer", 1)) != 3:
                err(panel_id, f"actor '{a['id']}' clips off top frame edge (y0={box[1]:.2f} < -0.03)")

            if a.get("role") == "character" and not bool(a.get("airborne")) and not bool(sp_m.get("is_cropped_bottom")) and a.get("framing") not in ("thigh_up", "waist_up"):
                if box[3] < plate_ground_y - 0.14:
                    err(panel_id, f"full-body character '{a['id']}' floats above ground plane (bot={box[3]:.2f} vs ground_y={plate_ground_y:.2f})")

            if bool(cid_lock) or a.get("role") == "character":
                char_boxes.append((a["id"], st["wx"], sp_m.get("facing"), st["flip"], box))

        for i_c in range(len(char_boxes)):
            id1, wx1, fac1, flp1, _ = char_boxes[i_c]
            if fac1 not in ("left", "right"):
                continue
            dir1 = (-1 if fac1 == "left" else 1) * (-1 if flp1 else 1)
            for j_c in range(i_c + 1, len(char_boxes)):
                id2, wx2, fac2, flp2, _ = char_boxes[j_c]
                if fac2 not in ("left", "right") or abs(wx1 - wx2) < 0.05:
                    continue
                dir2 = (-1 if fac2 == "left" else 1) * (-1 if flp2 else 1)
                if (wx1 < wx2 and dir1 < 0 and dir2 > 0) or (wx2 < wx1 and dir2 < 0 and dir1 > 0):
                    err(panel_id, f"interacting characters '{id1}' and '{id2}' face away from each other (adjust flip)")

        # Check inanimate props overlapping/occluding baked-head characters
        _body_chars = [a for a in actors if a.get("role") == "character"]
        for bc in _body_chars:
            _b_sp = sprites.get(bc.get("sprite", ""), {})
            _bwh = float(_b_sp.get("world_h", 0.38)) * float(bc.get("scale", 1.0))
            _bx, _by = float(bc.get("wx", 0.5)), float(bc.get("wy", 0.8))
            _b_layer = int(bc.get("layer", 1))
            _b_head_box = (_bx - _bwh * 0.42, _by - _bwh, _bx + _bwh * 0.42, _by - _bwh * 0.45)
            for p_act in focal_props:
                if p_act.get("occludes_character"):
                    continue
                _p_sp = sprites.get(p_act.get("sprite", ""), {})
                _pwh = float(_p_sp.get("world_h", 0.25)) * float(p_act.get("scale", 1.0))
                _px, _py = float(p_act.get("wx", 0.5)), float(p_act.get("wy", 0.8))
                _p_layer = int(p_act.get("layer", 1))
                _pbox = (_px - _pwh * 0.45, _py - _pwh, _px + _pwh * 0.45, _py)
                _draws_in_front = (_p_layer > _b_layer) or (_p_layer == _b_layer and _py >= _by)
                if _draws_in_front and _overlap_frac(_pbox, _b_head_box) > 0.25:
                    err(panel_id, f"prop '{p_act.get('id')}' draws in front of and buries character '{bc.get('id')}' head (>25% overlap; raise character layer/wy or separate wx)")

        for ps_id in single_pose_seqs:
            if vmode in ("STAGE", "INTERACTIVE_SCENE") and solo > 2.0 and not has_stage_actor_motion:
                err(panel_id, f"POSE_SEQUENCE '{ps_id}' has < 2 poses on {vmode} scene")

        chooks = panel.get("custom_hooks")
        if _is_hero_clip_scene(panel) or bool(panel.get("custom_hook") or (isinstance(chooks, dict) and any(chooks.values()))):
            has_stage_actor_motion = True
        if not is_split_sub and vmode in ("STAGE", "INTERACTIVE_SCENE") and solo > 1.5 and not has_stage_actor_motion and not (solo > 2.0 and single_pose_seqs):
            err(panel_id, f"{vmode} scene > 1.5s has zero animated actors")

        return has_cam_motion, hcnt, aid

    for idx_s, (s, w) in enumerate(zip(scenes, W_)):
        sid = s.get("id") or f"scene_{idx_s}"
        dur = w["vend"] - w["vstart"]
        solo = w["trans_start"] - w["vstart"]
        scene_start_t = float(s.get("start", w["vstart"]))

        # Frame-0 warmup & clutter gate (applies to BOTH normal scenes AND split_screen s01)
        if s is scenes[0]:
            _s0_actors = [a for _, p in iter_scene_panels(s, sid) for a in (p.get("actors") or [])]
            _s0_non_ambient = [a for a in _s0_actors if not a.get("ambient") and not a.get("attach_to")]
            if fmt == "A" and _s0_actors and not any(float(a.get("enter_at", 0.0)) <= 0.15 and float(a.get("t0", 0.0)) <= 0.15 for a in _s0_actors):
                err(sid, "Format A s01 Frame-0 empty warmup: all actors delay entry past 0.15s (start mid-action at t=0.0s)")
            max_s0 = 4 if isinstance(s.get("split_screen"), dict) else 3
            if len(_s0_non_ambient) > max_s0:
                err(sid, f"s01 Frame-0 clutter: {len(_s0_non_ambient)} independent actors (keep <= {max_s0} so eyes lock cleanly)")

        mode = s.get("mode", "simple")
        if mode not in MODES:
            err(sid, f"mode '{mode}' invalid")
            continue
        vmode = s.get("visual_mode") or "STAGE"
        narr = s.get("narrator") or {}
        if bool(narr.get("present")) or vmode in ("NARRATOR_CUT", "NARRATOR_BEAT"):
            narr_scene_count += 1
            err(sid, "stickman narrator is banned across ALL formats A/C (0 stickman characters anywhere)")
            vmode = "STAGE"
        elif vmode not in VISUAL_MODES:
            err(sid, f"visual_mode '{vmode}' invalid")
            vmode = "STAGE"

        tr = s.get("transition_out") or {}
        if tr.get("type", "cut") not in TRANSITIONS:
            err(sid, f"transition '{tr.get('type')}' invalid")
        if abs(tr.get("offset", 0)) > 1.0:
            err(sid, "transition offset beyond +/-1.0s")

        if s.get("overlays"):
            err(sid, "overlays[] is banned")
        if s.get("stamps"):
            err(sid, "stamps[] is banned")
        if s.get("widgets"):
            err(sid, "widgets[] is banned")

        mode_time[mode] += solo

        if isinstance(s.get("split_screen"), dict):
            panels = iter_scene_panels(s, sid)
            if len(panels) < 2:
                err(sid, "split_screen requires two panel dicts ('top'/'bottom' or 'left'/'right')")
                scene_cam_motion, scene_hcnt = False, 0
            else:
                ss = s["split_screen"]
                orient = str(ss.get("orientation", "horizontal" if portrait else "vertical")).lower()
                ratio = float(max(0.25, min(0.75, float(ss.get("ratio", 0.5)))))
                if orient == "vertical":
                    pw_a, pw_b = int(round(Wpx * ratio)), Wpx - int(round(Wpx * ratio))
                    cm_a, hc_a, aid_a = _validate_panel(panels[0][0], panels[0][1], dur, solo, mode, vmode, is_split_sub=True, panel_W=pw_a, panel_H=Hpx, y_offset=0.0, y_scale=1.0, scene_start_t=scene_start_t)
                    cm_b, hc_b, aid_b = _validate_panel(panels[1][0], panels[1][1], dur, solo, mode, vmode, is_split_sub=True, panel_W=pw_b, panel_H=Hpx, y_offset=0.0, y_scale=1.0, scene_start_t=scene_start_t)
                else:
                    ph_a, ph_b = int(round(Hpx * ratio)), Hpx - int(round(Hpx * ratio))
                    cm_a, hc_a, aid_a = _validate_panel(panels[0][0], panels[0][1], dur, solo, mode, vmode, is_split_sub=True, panel_W=Wpx, panel_H=ph_a, y_offset=0.0, y_scale=ratio, scene_start_t=scene_start_t)
                    cm_b, hc_b, aid_b = _validate_panel(panels[1][0], panels[1][1], dur, solo, mode, vmode, is_split_sub=True, panel_W=Wpx, panel_H=ph_b, y_offset=ratio, y_scale=1.0 - ratio, scene_start_t=scene_start_t)
                dups = sorted(set(aid_a).intersection(aid_b))
                if dups:
                    err(sid, f"duplicate actor ID(s) across split_screen panels: {dups} (use unique IDs per panel)")
                merged_aid = {**aid_a, **aid_b}
                _, hc_top = _validate_cards_and_fx(sid, s, dur, merged_aid, y_offset=0.0, y_scale=1.0, scene_start_t=scene_start_t)
                ss_parts = (panels[0][1], panels[1][1], s)
                ss_card_cnt = sum(len(part.get("cards") or []) for part in ss_parts)
                ss_pointer_cnt = sum(
                    1
                    for part in ss_parts
                    for f in (part.get("fx") or [])
                    if isinstance(f, dict) and f.get("kind") == "pointer_label"
                )
                if (ss_card_cnt > 0 and ss_pointer_cnt > 0) or ss_pointer_cnt > 1:
                    err(sid, f"split_screen text overlay overload: {ss_card_cnt} card(s) + {ss_pointer_cnt} pointer_label(s) across panels + parent (max 1 text overlay per scene on top of subtitles)")
                scene_cam_motion = cm_a or cm_b
                scene_hcnt = hc_a + hc_b + hc_top
                if scene_hcnt > 2:
                    err(sid, f"{scene_hcnt} total heavy full-screen FX stacked across split_screen scene + panels (max 2)")
        else:
            scene_cam_motion, scene_hcnt, _ = _validate_panel(sid, s, dur, solo, mode, vmode, is_split_sub=False, scene_start_t=scene_start_t)

        if scene_hcnt > 0:
            heavy_scenes += 1

        if isinstance(s.get("split_screen"), dict):
            if any(s.get(k) for k in ("hero_clip", "video_clip")) or str(s.get("kind") or "").lower() == "hero_clip":
                err(sid, "scene-level hero_clip/video_clip on split_screen scene is rejected (place hero_clip on individual panels instead)")

        clip_metas = _extract_hero_clip_meta(s)
        if clip_metas:
            hero_clip_times.append(float(s.get("start", w["vstart"])))
            if any(bool(cm.get("speaking") or cm.get("is_speaking")) for cm in clip_metas):
                speaking_cnt += 1
            sc_dur_clip = float(s.get("end", w["vend"])) - float(s.get("start", w["vstart"]))
            if sc_dur_clip + 1e-6 < FORMAT_C_MIN_HERO_CLIP_S:
                err(sid, f"hero video clip scene duration {sc_dur_clip:.2f}s is below the {FORMAT_C_MIN_HERO_CLIP_S:.1f}s minimum")
            _assets_vc = bp.get("assets") if isinstance(bp.get("assets"), dict) else {}
            for cm in clip_metas:
                _ref = cm.get("id") or cm.get("clip") or cm.get("path") or cm.get("file")
                if isinstance(_ref, str):
                    for _bkt in ("video_clips", "hero_clips", "clips"):
                        _bd = _assets_vc.get(_bkt)
                        if isinstance(_bd, dict) and isinstance(_bd.get(_ref), dict):
                            cm = {**_bd[_ref], **cm}
                            break
                res = str(cm.get("resolution") or "").lower().strip()
                if not res:
                    err(sid, "hero video clip missing required resolution ('360p')")
                elif res != "360p":
                    err(sid, f"hero video clip resolution '{res}' violates 360p lock")
                takes = cm.get("takes")
                if takes is None or str(takes).strip() == "":
                    err(sid, "hero video clip missing required takes (1)")
                elif int(takes) != 1:
                    err(sid, f"hero video clip takes={takes} violates '1 take only' lock")
                model = str(cm.get("model") or "").strip()
                if not model:
                    err(sid, "hero video clip missing required model ('Omni 1.2 Flash')")
                elif "omni 1.2 flash" not in model.lower():
                    err(sid, f"hero video clip model '{model}' violates 'Omni 1.2 Flash' lock")
                cpath = _resolve_hero_clip_path(cm, bp)
                if _is_raw_asset_path(cpath):
                    err(sid, f"hero video clip path '{cpath}' references raw_assets/ directly; run tools/watermark_remover.py into cleaned_assets/ first")
                if assets_dir and cpath:
                    full_cp = cpath if os.path.isabs(cpath) else os.path.join(assets_dir, cpath)
                    if not os.path.isfile(full_cp):
                        err(sid, f"hero video clip file not found: '{cpath}'")

        rich_beat = _has_rich_animated_beat(s)
        if solo > ceiling + 1e-6:
            err(sid, f"Format {fmt} scene duration {solo:.2f}s exceeds hold_ceiling_s ({ceiling:.2f}s)")
        elif solo > std_ceiling + 1e-6 and not rich_beat:
            err(sid, f"Format {fmt} scene duration {solo:.2f}s exceeds {std_ceiling:.1f}s standard ceiling with no rich continuous animation/UI beat")
        elif solo < 0.20 - 1e-6:
            err(sid, f"Format {fmt} scene duration {solo:.2f}s below 0.20s minimum")
        elif float(s.get("start", 0.0)) < 3.0 - 1e-6 and solo > 0.55 + 1e-6 and not (rich_beat or bool(s.get("handheld_camera")) or scene_cam_motion):
            err(sid, f"Opening 0-3s scene {sid} is {solo:.2f}s with no internal kinetic/camera sub-beats")

    # Hero-plate & camera-angle hold tracking across BOTH standard scenes AND split_screen panels
    plate_scenes = collections.defaultdict(list)
    angle_run_s, prev_cam_sig = 0.0, None
    for idx, (s, w) in enumerate(zip(scenes, W_)):
        dur_s = float(w["vend"] - w["vstart"])
        if isinstance(s.get("split_screen"), dict):
            panel_sigs = []
            cam_changed_any = False
            for p_lbl, panel in iter_scene_panels(s, s["id"]):
                pid = panel.get("plate")
                if isinstance(pid, str) and pid:
                    plate_scenes[pid].append((idx, p_lbl))
                ck = normalize_camera(panel.get("camera"), dur_s)
                z0, z1 = float(ck[0]["zoom"]), float(ck[-1]["zoom"])
                p0, p1 = ck[0].get("pan") or [0.5, 0.5], ck[-1].get("pan") or [0.5, 0.5]
                fts = tuple(k.get("focus_target") for k in ck if k.get("focus_target"))
                if (abs(z1 - z0) >= 0.35) or (math.hypot(p1[0] - p0[0], p1[1] - p0[1]) >= 0.18) or len(set(fts)) >= 2:
                    cam_changed_any = True
                panel_sigs.append((pid, (plates.get(pid) or {}).get("camera_angle") if isinstance(pid, str) else None, round(z0 * 2.5) / 2.5, fts))
            cam_sig = ("split", tuple(panel_sigs))
            if cam_sig == prev_cam_sig and not cam_changed_any:
                angle_run_s += dur_s
                if angle_run_s > abs_ceiling + 1e-6:
                    err(s["id"], f"same split_screen camera angle held for {angle_run_s:.2f}s (> {abs_ceiling:.1f}s max)")
            else:
                prev_cam_sig = cam_sig
                angle_run_s = dur_s if not cam_changed_any else 0.0
            continue

        pid = s.get("plate")
        if isinstance(pid, str) and pid:
            plate_scenes[pid].append((idx, s["id"]))
        ck = normalize_camera(s.get("camera"), dur_s)
        z0 = float(ck[0]["zoom"])
        p0 = ck[0].get("pan") or [0.5, 0.5]
        z1 = float(ck[-1]["zoom"])
        p1 = ck[-1].get("pan") or [0.5, 0.5]
        _p_angle = (plates.get(pid) or {}).get("camera_angle") if isinstance(pid, str) else None
        fts = tuple(k.get("focus_target") for k in ck if k.get("focus_target"))
        cam_changed_inside = (abs(z1 - z0) >= 0.35) or (math.hypot(p1[0] - p0[0], p1[1] - p0[1]) >= 0.18) or len(set(fts)) >= 2
        cam_sig = (pid, _p_angle, round(z0 * 2.5) / 2.5, fts)
        if cam_sig == prev_cam_sig and not cam_changed_inside:
            angle_run_s += dur_s
            if angle_run_s > abs_ceiling + 1e-6:
                err(s["id"], f"same camera angle held for {angle_run_s:.2f}s (> {abs_ceiling:.1f}s max)")
        else:
            prev_cam_sig = cam_sig
            angle_run_s = dur_s if not cam_changed_inside else 0.0

    hero_plates_used = [pid for pid in plate_scenes if bool((plates.get(pid) or {}).get("hero_plate"))]
    if fmt == "A" and len(hero_plates_used) > 1:
        err("meta", f"{len(hero_plates_used)} plates marked hero_plate=true (max 1 in Format A)")
    for pid, occs in sorted(plate_scenes.items()):
        if bool((plates.get(pid) or {}).get("hero_plate")) and fmt == "A" and len(occs) > 2:
            err("meta", f"hero_plate '{pid}' spammed across {len(occs)} scenes/panels (max 2 in Format A)")
        if fmt == "C" and len(occs) > FORMAT_C_MAX_PLATE_USES:
            err(
                f"plate:{pid}",
                f"DSLR location '{pid}' used {len(occs)} times ({[o[1] for o in occs]}); "
                f"Format C hard cap is max {FORMAT_C_MAX_PLATE_USES} uses across the entire video",
            )

    expected_minutes = 0
    if fmt == "C":
        full_minutes = int(math.floor(runtime / 60.0))
        rem_s = runtime - full_minutes * 60.0
        expected_minutes = max(1, full_minutes + (1 if rem_s >= 30.0 else 0))
        if len(hero_clip_times) < expected_minutes:
            err(
                "meta",
                f"Format C requires at least 1 hero video clip (3s, 360p, 1 take, Omni 1.2 Flash) per minute "
                f"(found {len(hero_clip_times)} for {runtime / 60.0:.1f} min; need >= {expected_minutes})",
            )
        else:
            covered_minutes = {int(t // 60.0) for t in hero_clip_times}
            missing_minutes = [m for m in range(expected_minutes) if m not in covered_minutes]
            if missing_minutes:
                err(
                    "meta",
                    f"Format C hero video clips are unevenly spaced; missing a 3s hero clip in minute bucket(s): {missing_minutes}",
                )

    max_cards = MAX_DIEGETIC_CARDS_FORMAT_A if fmt == "A" else 50
    if total_cards > max_cards:
        err("meta", f"Format {fmt} uses {total_cards} diegetic cards/bubbles (max {max_cards})")

    if runtime >= 8.0 and speaking_cnt == 0:
        err("meta", f"Format {fmt} has 0 speaking character actors (mandatory multi-voice TTS requires valid speaking_windows[] or speaking 3s hero video clip)")

    if len(scenes) >= 4 and (heavy_scenes / len(scenes)) > 0.45:
        err("meta", f"heavy full-screen FX used in {heavy_scenes}/{len(scenes)} scenes (max 45%)")

    p_errs, p_warns = check_proportions_and_poses(bp, assets_dir=assets_dir)
    E.extend(p_errs)
    W.extend(p_warns)

    normal_frac = 0.042 if portrait else 0.040
    default_y = 0.74 if portrait else 0.87
    if not all_subs and runtime > 2.0:
        err("subtitles", f"no subtitles[] cues found for {runtime:.1f}s video")
    elif all_subs:
        tail_s = float(meta.get("tail_s", 0.20 if fmt == "A" else 0.0))
        if fmt != "A" and max(0.0, runtime - tail_s) - max(float(sub["end"]) for sub in all_subs) > 1.5:
            err("subtitles", "subtitles end early (>1.5s uncaptioned before spoken end)")
    for prev_sub, curr_sub in zip(all_subs[:-1], all_subs[1:]):
        if prev_sub["end"] > curr_sub["start"] + 0.02:
            err(curr_sub.get("scene_id", "subtitles"), f"subtitles overlap at {curr_sub['start']:.2f}s")
        if float(curr_sub["start"]) - float(prev_sub["end"]) > 2.0:
            err(curr_sub.get("scene_id", "subtitles"), "subtitle gap > 2.0s")
    for sub in all_subs:
        st_txt = sub.get("text", "").strip()
        if not st_txt:
            err("subtitles", "empty subtitle text")
            continue
        sub_id = sub.get("scene_id", "subtitles")
        if (sub.get("style") or "normal") != "normal":
            err(sub_id, f"subtitle '{st_txt}' must use style='normal'")
            continue
        if str(sub.get("active_color") or "").strip().upper() == "#FFD166":
            err(sub_id, f"subtitle '{st_txt}' uses banned flashing #FFD166 yellow highlight (use clean minimal all-white #FFFFFF subtitles)")
        size_frac = sub.get("size_frac", normal_frac)
        if portrait and size_frac > 0.048:
            err(sub_id, f"subtitle '{st_txt}' size_frac={size_frac:.3f} > 0.048 max (keep clean minimal captions <= 0.042)")
        if not sub.get("words"):
            err(sub_id, f"subtitle '{st_txt}' omits required non-empty words[]")
        px_sub = max(12, int(round(Hpx * size_frac)))
        cue_y = sub.get("y")
        y_s = float(cue_y) if cue_y is not None else default_y
        cx_s, cy_s = sub.get("pos") or [0.5, y_s]
        raw_col = sub.get("color")
        sub_col = tuple(raw_col) if isinstance(raw_col, (list, tuple)) else (raw_col or (255, 255, 255, 255))
        sw_sub = max(2, int(round(px_sub * float(sub.get("stroke_width_frac", 0.07)))))
        simg = render_text(
            st_txt, sub.get("font") or fallback_font, px_sub,
            color=sub_col, accent_word=sub.get("accent_word"),
            accent=sub.get("accent") or "#FFFFFF", active_color=sub.get("active_color") or "#FFFFFF",
            highlight_words=sub.get("highlight_words"),
            stroke_fill=(16, 16, 16, 200), stroke_width=sw_sub,
            highlight_scale=float(sub.get("highlight_scale", 1.0)),
        )
        sh_s, sw_s = simg.shape[:2]
        if cx_s * Wpx - sw_s * 0.525 < 0 or cx_s * Wpx + sw_s * 0.525 > Wpx:
            err(sub_id, f"subtitle '{st_txt}' overflows horizontal edges")
        if cy_s * Hpx - sh_s * 0.525 < 0 or cy_s * Hpx + sh_s * 0.525 > Hpx:
            err(sub_id, f"subtitle '{st_txt}' overflows vertical edges")

    if not meta.get("topic_research_verified"):
        warn("meta", "meta.topic_research_verified is not set (run youtube_research.py 3-keyword check)")

    total = max(sum(mode_time.values()), 1e-6)
    share = {k: v / total for k, v in mode_time.items()}
    if share["disintegration"] > 0.11:
        err("meta", f"disintegration is {share['disintegration']:.0%} of runtime (max 10%)")
    if narr_scene_count > 0:
        err("meta", f"Format {fmt} has {narr_scene_count} stickman narrator scene(s) (strictly 0 allowed)")

    stats = {
        "mode_share": {k: round(v, 3) for k, v in share.items()},
        "unique_sprites": len(used_sprites),
        "unique_plates": len(plate_scenes),
        "max_plate_uses": max((len(v) for v in plate_scenes.values()), default=0),
        "hero_clips": len(hero_clip_times),
        "expected_minute_buckets": expected_minutes,
        "scenes": len(scenes),
        "diegetic_cards": total_cards,
        "drop_in_share": round(drop_in_actors / max(total_formation_actors, 1), 3),
    }
    return E, W, stats


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("blueprint")
    ap.add_argument("--assets-dir")
    ap.add_argument(
        "--allow-short-runtime",
        action="store_true",
        help="Downgrade Format C out-of-range runtime (<480s or >600s) to a warning for smoke tests",
    )
    a = ap.parse_args()
    with open(a.blueprint, "r", encoding="utf-8") as f:
        bp = json.load(f)
    E, W, stats = lint(bp, a.assets_dir, allow_short_runtime=a.allow_short_runtime)
    for w in W:
        print("WARN ", w)
    for e in E:
        print("ERROR", e)
    print(json.dumps(stats))
    print(f"{len(E)} error(s), {len(W)} warning(s)")
    sys.exit(1 if E else 0)


if __name__ == "__main__":
    main()
