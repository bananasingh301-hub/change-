#!/usr/bin/env python3
"""
validate_blueprint.py - Deterministic pre-render guardrails for the Mixed-Media Photorealistic DSLR pipeline.

Enforces:
  - Ban on floating half-cut/cropped bodies (must pin wy >= 1.00 flush with bottom screen edge)
  - Closure of ping-pong (body_sprite, plate, zoom_bucket) reuse loophole across Format A Shorts
  - Active story-driven camera choreography (zoom up to 3.2x for mouth/eye/prop focus -> wide -> side)
  - Guaranteed lip-sync & facial-acting sprite availability on speaking character heads
  - Native 2-way split_screen validation + cinematic FX (pointer_label, spinning_clock, target_reticle, fire_aura, smoke_wipe)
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
    SURFACES_REFLECTIVE,
    TRANSITIONS as ANIM_TRANSITIONS,
    camera_resets,
    disint_end,
    eval_actor,
    hex2rgb,
    iter_subtitles,
    normalize_camera,
    render_text,
    resolve_camera_keys,
    scene_windows,
)
from asset_qc import EXPRESSION_STATES_16, detect_cropped_bottom
from motion_cards import CARD_KINDS

MAX_FOCAL_PROPS_PER_SCENE = 2
MAX_DIEGETIC_CARDS_FORMAT_A = 5
VALID_MOTION_AXES = {"X_LATERAL", "Z_PERSPECTIVE"}
NEUTRAL = {"#111111", "#2E2E2E", "#FFFFFF", "#F4EFE6", "#C89B3C"}
STATIC_FORBIDDEN = (
    "enter_at", "p0", "p1", "t0", "t1", "deg_per_sec", "amp_deg",
    "start_at", "fps", "sprite_fps", "vx", "vy", "parent", "orient_to_path",
)
TRANSITIONS = {"cut", "smoke_wipe"} | set(ANIM_TRANSITIONS.keys())
SMOOTH_TRANSITIONS = {"smoke_wipe"} | set(ANIM_TRANSITIONS.keys())
MODES = {"formation", "simple", "disintegration"}
VISUAL_MODES = {"INTERACTIVE_SCENE", "NARRATOR_BEAT", "STAGE", "FULL_ART", "NARRATOR_CUT"}
REACT_STYLES = {"bob", "beat_pop", "shake", "slide_in"}
VIRAL_FX_KINDS = {"paparazzi_flash", "earthquake", "red_string", "speed_lines", "vignette_pulse"}
SHOCK_FX_KINDS = VIRAL_FX_KINDS | {"comic_fx", "particle_rain", "stack_pile", "split_fracture", "recoil_blast"}
FX_KINDS = {
    "rain", "glow", "puff", "trail", "particle_rain", "stack_pile",
    "comic_fx", "grid_multiply", "shelf_deplete", "map_route",
    "smoke_plume", "recoil_blast", "split_fracture", "ambient_motes",
    "pointer_label", "spinning_clock", "target_reticle", "fire_aura",
} | VIRAL_FX_KINDS


def hexn(h):
    return h.upper() if h else h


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


def _has_rich_animated_beat(scene: dict) -> bool:
    if scene.get("cards") or scene.get("fx") or scene.get("living_plate") or scene.get("split_screen"):
        return True
    for a in (scene.get("actors") or []):
        cls = a.get("class")
        if cls in ("SPRITE_SHEET", "PATH_MOVE", "STEP_WALK", "KEYFRAME_TRACK", "DISINTEGRATE"):
            return True
        if cls == "POSE_SEQUENCE" and len(a.get("poses") or []) >= 2:
            return True
        if a.get("articulated_rig"):
            return True
    return False


def _has_lipsync_variants(actor: dict, sprites: dict) -> bool:
    pose_sprites = {p.get("sprite") for p in (actor.get("poses") or []) if p.get("sprite") in sprites}
    if len(pose_sprites) >= 2:
        return True
    mouth_sprites = {m for m in (actor.get("mouth_sprites") or []) if m in sprites}
    if len(mouth_sprites) >= 2:
        return True
    base = actor.get("sprite") or next(iter(pose_sprites), "")
    if not base:
        return False
    prefix = base
    for st in sorted(EXPRESSION_STATES_16, key=len, reverse=True):
        if base.endswith("_" + st):
            prefix = base[: -len(st) - 1]
            break
    else:
        if "_" in base:
            prefix = base.rsplit("_", 1)[0]
    found = {
        cand for cand in (
            f"{prefix}_neutral_listen", f"{prefix}_neutral", f"{prefix}_closed",
            f"{prefix}_talk_open_mid", f"{prefix}_talk_mid", f"{prefix}_open", f"{prefix}_talk",
            f"{prefix}_talk_open_wide", f"{prefix}_talk_wide", f"{prefix}_wide",
        )
        if cand in sprites
    }
    return len(found) >= 2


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
        sid = s.get("id", f"s{s_idx + 1}")
        act_by_id = {a.get("id"): a for a in (s.get("actors") or []) if isinstance(a, dict) and a.get("id")}
        for a in s.get("actors") or []:
            if not isinstance(a, dict):
                continue
            cls = a.get("class")
            sp_id = a.get("sprite")
            sp_m = sprites.get(sp_id, {}) if sp_id else {}
            if a.get("role") == "character" and sp_id and cls not in ("POSE_SEQUENCE", "SPRITE_SHEET"):
                char_body_uses[sp_id].append((s_idx, sid))

                is_cropped = bool(sp_m.get("is_cropped_bottom")) or (a.get("framing") in ("thigh_up", "waist_up"))
                if not is_cropped and loaded_sprites and sp_id in loaded_sprites and loaded_sprites[sp_id].get("frames"):
                    is_cropped = detect_cropped_bottom(loaded_sprites[sp_id]["frames"][0])["is_cropped_bottom"]
                elif not is_cropped and assets_dir and sp_m.get("path"):
                    cand_p = sp_m["path"] if os.path.isabs(sp_m["path"]) else os.path.join(assets_dir, sp_m["path"])
                    if os.path.isfile(cand_p):
                        is_cropped = detect_cropped_bottom(cand_p)["is_cropped_bottom"]
                if is_cropped:
                    wy_val = float(a.get("wy", 0.5))
                    anc_y = float((a.get("anchor") or sp_m.get("anchor") or [0.5, 1.0])[1])
                    if anc_y >= 0.90 and wy_val < 0.995:
                        errors.append(
                            f"[{sid}] half-cut/cropped body '{a.get('id')}' ('{sp_id}') floats above frame bottom at wy={wy_val:.2f} "
                            f"(pin wy >= 1.00 flush with bottom screen edge or use a full-body cutout)"
                        )

            att = a.get("attach_to")
            if a.get("role") == "character_head" and isinstance(att, dict) and att.get("id") in act_by_id:
                body_a = act_by_id[att["id"]]
                if body_a.get("class") == "SPRITE_SHEET":
                    errors.append(
                        f"[{sid}] do not attach detached Layer 2 head '{a.get('id')}' onto full-body SPRITE_SHEET '{body_a.get('id')}'"
                    )
                    continue
                b_sp_id = body_a.get("sprite") or ((body_a.get("poses") or [{}])[0].get("sprite") or "")
                b_sp = sprites.get(b_sp_id, {})
                h_wh = float(a.get("world_h") or sp_m.get("world_h") or 0.0)
                b_wh = float(body_a.get("world_h") or b_sp.get("world_h") or 0.0)
                if h_wh > 0.0 and b_wh > 0.0:
                    h_asp = aspects.get(sp_id, 1.0)
                    b_asp = aspects.get(b_sp_id, 0.55)
                    sh_frac = float(b_sp.get("shoulder_w_frac", 0.72))
                    head_w_n = h_wh * float(a.get("scale", 1.0)) * h_asp
                    sh_w_n = b_wh * float(body_a.get("scale", 1.0)) * b_asp * sh_frac
                    if sh_w_n > 1e-6:
                        ratio = head_w_n / sh_w_n
                        if ratio > 0.64:
                            errors.append(
                                f"[{sid}] head '{a.get('id')}' oversized vs body shoulders "
                                f"(head_w/shoulder_w={ratio:.2f} > 0.64; target 0.36-0.54)"
                            )
                        elif ratio > 0.56:
                            warnings.append(
                                f"[{sid}] head '{a.get('id')}' slightly large vs shoulders (ratio={ratio:.2f}; ideal 0.36-0.54)"
                            )

    for sp_id, uses in char_body_uses.items():
        if sprites.get(sp_id, {}).get("hero_pose"):
            continue
        for (i1, s1), (i2, s2) in zip(uses[:-1], uses[1:]):
            if (i2 - i1) <= 1:
                errors.append(
                    f"[{s2}] character body cutout '{sp_id}' reused back-to-back ({s1} -> {s2}); "
                    f"use distinct poses, POSE_SEQUENCE, or SPRITE_SHEET"
                )
            elif fmt == "A" and (i2 - i1) == 2 and len(uses) >= 3:
                warnings.append(
                    f"[{s2}] character body cutout '{sp_id}' reused 1 scene apart ({s1} -> {s2}) across {len(uses)} scenes"
                )
    return errors, warnings


def lint(bp, assets_dir=None, font_path=None):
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
    Wpx, Hpx = meta["size"]
    portrait = Hpx > Wpx
    if fmt == "A" and not portrait:
        err("meta", f"Format A (35-45s Short) MUST be vertical 9:16 portrait (got {Wpx}x{Hpx})")
    if fmt in ("B", "C") and portrait:
        err("meta", f"Format {fmt} (16:9 Mid/Long-form) MUST be horizontal 16:9 landscape (got {Wpx}x{Hpx})")
    if fmt == "A" and runtime > 45.5:
        err("meta", f"Format A Short runtime {runtime:.1f}s exceeds 45s max (strictly 35-45s)")
    if fmt == "A" and runtime < 34.5:
        warn("meta", f"Format A Short runtime {runtime:.1f}s is below 35s target (strictly 35-45s)")
    if fmt == "C" and (runtime < 540 or runtime > 660):
        warn("meta", f"Format C Long-form runtime {runtime / 60:.1f} min deviates from 10-min target (9-11 min ideal)")
    ceiling = float(meta.get("hold_ceiling_s", 3.5))
    if ceiling > 3.5 + 1e-6:
        err("meta", f"hold_ceiling_s={ceiling:.2f}s exceeds 3.5s absolute ceiling")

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
        if "camera_angle" not in sp and str(sp.get("type") or "").lower() != "sprite_sheet":
            warn(f"asset:{sid}", "no camera_angle: perspective match cannot be verified")
        stype = str(sp.get("type") or "").lower()
        if assets_dir:
            if stype == "sprite_sheet":
                sdir = sp.get("dir") or ""
                cand_d = sdir if os.path.isabs(sdir) else os.path.join(assets_dir, sdir)
                if not sdir or not os.path.isdir(cand_d):
                    err(f"asset:{sid}", f"SPRITE_SHEET directory missing: '{sdir}'")
            elif sp.get("path"):
                cand_p = sp["path"] if os.path.isabs(sp["path"]) else os.path.join(assets_dir, sp["path"])
                if not os.path.exists(cand_p):
                    err(f"asset:{sid}", f"missing file {sp['path']}")
        aspects[sid] = _sprite_aspect(sp, assets_dir)

    for pid, pl in plates.items():
        if assets_dir and pl.get("path"):
            cand_pl = pl["path"] if os.path.isabs(pl["path"]) else os.path.join(assets_dir, pl["path"])
            if not os.path.exists(cand_pl):
                err(f"plate:{pid}", f"missing file {pl['path']}")
        if pl.get("plate_motion_axis") and str(pl["plate_motion_axis"]).upper() not in VALID_MOTION_AXES:
            err(f"plate:{pid}", f"invalid plate_motion_axis '{pl['plate_motion_axis']}' (expected X_LATERAL or Z_PERSPECTIVE)")

    if meta.get("lipsync"):
        err("meta", "Rhubarb stickman lipsync is banned (zero stickman characters anywhere; use speaking_windows on character heads or SPRITE_SHEET)")

    W_ = scene_windows(bp)
    all_subs = sorted(iter_subtitles(bp, W_), key=lambda x: (x["start"], x["end"]))
    if fmt == "A" and all_subs and W_:
        _total_end = max(w["vend"] for w in W_)
        _last_sub_end = max(float(x.get("end", 0.0)) for x in all_subs)
        if _total_end - _last_sub_end > 0.25 + 1e-6:
            err("meta", f"Format A dead outro tail {_total_end - _last_sub_end:.2f}s exceeds 0.25s max (snap-cut within 0.20-0.25s of last word)")

    used_sprites, formed = set(), {}
    char_signatures = {}
    seen_body_plate_zoom = {}
    mode_time = {"formation": 0.0, "simple": 0.0, "disintegration": 0.0}
    narr_total, narr_scene_count = 0.0, 0
    total_formation_actors, drop_in_actors = 0, 0
    fallback_font = font_path or meta.get("font") or "Inter-ExtraBold.ttf"

    for idx_s, (s, w) in enumerate(zip(scenes, W_)):
        sid = s.get("id") or f"scene_{idx_s}"
        dur = w["vend"] - w["vstart"]
        solo = w["trans_start"] - w["vstart"]

        if s is scenes[0] and not s.get("split_screen"):
            _s0_actors = s.get("actors") or []
            _s0_non_ambient = [a for a in _s0_actors if not a.get("ambient") and not a.get("attach_to")]
            if fmt == "A" and _s0_actors and not any(float(a.get("enter_at", 0.0)) <= 0.15 and float(a.get("t0", 0.0)) <= 0.15 for a in _s0_actors):
                err(sid, "Format A s01 Frame-0 empty warmup: all actors delay entry past 0.15s (start mid-action at t=0.0s)")
            if len(_s0_non_ambient) > 3:
                err(sid, f"s01 Frame-0 clutter: {len(_s0_non_ambient)} independent actors (keep <= 3 so eyes lock cleanly onto main subject)")

        rich_beat = _has_rich_animated_beat(s)
        if solo > 3.5 + 1e-6:
            err(sid, f"Format {fmt} scene duration {solo:.2f}s exceeds 3.5s absolute ceiling")
        elif solo > 2.0 + 1e-6 and not rich_beat:
            err(sid, f"Format {fmt} scene duration {solo:.2f}s exceeds 2.0s standard ceiling with no rich continuous animation/UI beat")
        elif solo < 0.20 - 1e-6:
            err(sid, f"Format {fmt} scene duration {solo:.2f}s below 0.20s minimum")
        elif float(s.get("start", 0.0)) < 3.0 - 1e-6 and solo > 0.55 + 1e-6 and not (rich_beat or bool(s.get("handheld_camera"))):
            err(sid, f"Opening 0-3s scene {sid} is {solo:.2f}s with no internal kinetic beats")

        mode = s.get("mode", "simple")
        if mode not in MODES:
            err(sid, f"mode '{mode}' invalid")
            continue
        vmode = s.get("visual_mode") or "STAGE"
        if vmode not in VISUAL_MODES:
            err(sid, f"visual_mode '{vmode}' invalid")
            vmode = "STAGE"

        mode_time[mode] += solo

        # Native split_screen validation (two sub-panels)
        if isinstance(s.get("split_screen"), dict):
            ss = s["split_screen"]
            p_a = ss.get("top") or ss.get("left") or ((ss.get("panels") or [None])[0])
            p_b = ss.get("bottom") or ss.get("right") or ((ss.get("panels") or [None, None])[1] if len(ss.get("panels") or []) > 1 else None)
            if not isinstance(p_a, dict) or not isinstance(p_b, dict):
                err(sid, "split_screen requires two panel dicts ('top'/'bottom' or 'left'/'right')")
            else:
                for p_lbl, p_cfg in (("panel_a", p_a), ("panel_b", p_b)):
                    pr = p_cfg.get("plate")
                    if not (isinstance(pr, dict) and "solid" in pr) and pr not in plates:
                        err(sid, f"split_screen.{p_lbl} unknown plate '{pr}'")
                    for pa in (p_cfg.get("actors") or []):
                        if pa.get("sprite") and pa["sprite"] in sprites:
                            used_sprites.add(pa["sprite"])
                        elif pa.get("sprite"):
                            err(sid, f"split_screen.{p_lbl} actor '{pa.get('id')}' unknown sprite '{pa.get('sprite')}'")
            tr = s.get("transition_out") or {}
            if tr.get("type", "cut") not in TRANSITIONS:
                err(sid, f"transition '{tr.get('type')}' invalid")
            continue

        plate_ref = s.get("plate")
        if isinstance(plate_ref, dict) and "solid" in plate_ref:
            try:
                hex2rgb(plate_ref["solid"])
            except Exception:
                err(sid, f"invalid solid plate hex color '{plate_ref.get('solid')}'")
            plate = {"ground_y": float(plate_ref.get("ground_y", 0.78 if portrait else 0.82))}
        else:
            plate = plates.get(plate_ref)
            if not plate:
                err(sid, f"unknown plate '{plate_ref}'")
                plate = {}
        plate_ground_y = float(plate.get("ground_y", 0.78 if portrait else 0.82))
        plate_axis = s.get("plate_motion_axis") or plate.get("plate_motion_axis")
        if plate_axis is not None:
            plate_axis = str(plate_axis).upper()
            if plate_axis not in VALID_MOTION_AXES:
                err(sid, f"invalid plate_motion_axis '{plate_axis}' (expected X_LATERAL or Z_PERSPECTIVE)")

        actors = s.get("actors") or []
        aid = {}
        for ai_idx, a in enumerate(actors):
            a_id = a.get("id")
            if not a_id:
                err(sid, f"actors[{ai_idx}] missing required 'id'")
                a_id = f"_anon_{ai_idx}"
                a["id"] = a_id
            aid[a_id] = a
        if len(aid) != len(actors):
            err(sid, "duplicate actor ids in scene")

        narr = s.get("narrator") or {}
        if bool(narr.get("present")) or vmode in ("NARRATOR_CUT", "NARRATOR_BEAT"):
            narr_scene_count += 1
            narr_total += solo
            err(sid, "stickman narrator is banned across ALL formats A/B/C (0 stickman characters anywhere)")

        tr = s.get("transition_out") or {}
        if tr.get("type", "cut") not in TRANSITIONS:
            err(sid, f"transition '{tr.get('type')}' invalid")
        if abs(tr.get("offset", 0)) > 1.0:
            err(sid, "transition offset beyond +/-1.0s")

        focal_props = [
            a for a in actors
            if a.get("role") == "prop"
            and not a.get("ambient")
            and int(a.get("layer", 1)) != 3
            and not a.get("attach_to")
        ]
        if len(focal_props) > MAX_FOCAL_PROPS_PER_SCENE:
            err(sid, f"{len(focal_props)} focal props in scene (max {MAX_FOCAL_PROPS_PER_SCENE})")

        raw_keys = normalize_camera(s.get("camera"), dur)
        keys = resolve_camera_keys(raw_keys, aid, sprites, Hpx, W=Wpx)
        for k in keys:
            if not (1.0 <= float(k["zoom"]) <= 3.2):
                err(sid, f"camera zoom {k['zoom']} outside 1.0-3.2")

        has_char_in_scene = any(a.get("role") in ("character", "character_head") for a in actors)
        has_dominant_motion = any(a.get("class") in ("SPRITE_SHEET", "PATH_MOVE") for a in actors)
        z_vals = [float(k["zoom"]) for k in keys]
        z_span = (max(z_vals) - min(z_vals)) if z_vals else 0.0
        pan_travel = sum(
            math.hypot(float(kb["pan"][0]) - float(ka["pan"][0]), float(kb["pan"][1]) - float(ka["pan"][1]))
            for ka, kb in zip(keys[:-1], keys[1:])
        )
        has_focus_target_shift = len({k.get("focus_target") for k in raw_keys if k.get("focus_target")}) >= 2 or (
            any(k.get("focus_target") for k in raw_keys) and z_span >= 0.08
        )
        if has_char_in_scene and solo >= 1.0 and not (bool(s.get("static_camera")) and has_dominant_motion):
            if z_span < 0.08 and pan_travel < 0.06 and not has_focus_target_shift:
                err(
                    sid,
                    f"character scene ({solo:.2f}s) has dead-static camera (zoom span={z_span:.2f}, pan={pan_travel:.2f}); "
                    f"choreograph story-driven camera.keys[] (e.g. focus_target mouth/eyes/prop -> wide pull-out -> side focus)",
                )
        if has_char_in_scene and solo >= 2.0 and len(keys) < 3 and not has_dominant_motion:
            warn(
                sid,
                f"rich character scene ({solo:.2f}s) has only {len(keys)} camera keyframes; "
                f"use >= 3 story-driven camera.keys[] (e.g. tight mouth/prop focus -> wide reveal -> side focus)",
            )

        z0_scene = float(keys[0]["zoom"]) if keys else 1.0
        zoom_bucket = int(round(z0_scene / 0.35))
        if fmt == "A" and isinstance(plate_ref, str):
            for a in actors:
                if a.get("role") == "character" and a.get("class") not in ("SPRITE_SHEET", "POSE_SEQUENCE") and a.get("sprite"):
                    sig_bpz = (a["sprite"], plate_ref, zoom_bucket)
                    if sig_bpz in seen_body_plate_zoom and z_span < 0.35:
                        prev_sid = seen_body_plate_zoom[sig_bpz]
                        err(
                            sid,
                            f"ping-pong reuse: '{a['sprite']}' on plate '{plate_ref}' repeats the same framing as {prev_sid} "
                            f"(use a new body pose / SPRITE_SHEET OR shift camera zoom by >= 0.35x / new focus_target)",
                        )
                    else:
                        seen_body_plate_zoom[sig_bpz] = sid

        drops, dis_actors, anim_windows, formation_windows = [], [], [], []
        has_stage_actor_motion = False
        single_pose_seqs = []

        for a in actors:
            cls = a.get("class")
            if cls not in CLASSES:
                err(sid, f"actor {a.get('id')}: unknown class {cls}")
                continue
            if cls in ANIMATED_CLASSES and cls not in ("POSE_SEQUENCE", "KEYFRAME_TRACK"):
                has_stage_actor_motion = True

            if a.get("role") == "character":
                if abs(float(a.get("body_sway_deg", 0.0))) > 0.5:
                    err(sid, f"character '{a['id']}' sets body_sway_deg={a.get('body_sway_deg')} (flag-like sway banned)")
                if abs(float(a.get("idle_sway", 0.0))) > 0.5:
                    err(sid, f"character '{a['id']}' sets idle_sway={a.get('idle_sway')} (flag-like sway banned)")

            if a.get("role") == "character_head" and (a.get("speaking") or a.get("speaking_windows")):
                if not _has_lipsync_variants(a, sprites):
                    err(
                        sid,
                        f"speaking head '{a['id']}' has only 1 frozen face sprite (zero lip-sync/expression variants); "
                        f"provide >= 2 distinct sprites via poses[], mouth_sprites[], or <prefix>_talk_open_mid/wide siblings",
                    )

            actor_sprite_refs = ([a["sprite"]] if a.get("sprite") else [])
            if cls == "POSE_SEQUENCE":
                actor_sprite_refs.extend(p.get("sprite") for p in (a.get("poses") or []) if p.get("sprite"))
            elif cls == "STEP_WALK":
                actor_sprite_refs.extend(wsp for wsp in (a.get("walk_sprites") or []) if wsp)
            for ref_sp in actor_sprite_refs:
                sp_ref_m = sprites.get(ref_sp, {})
                sp_ref_path = str(sp_ref_m.get("path", "")).replace("\\", "/")
                if (
                    sp_ref_m.get("type") == "narrator_pose"
                    or sp_ref_m.get("role") == "narrator"
                    or "narrator_poses/" in sp_ref_path
                    or "narrator/" in sp_ref_path
                ):
                    err(sid, f"actor '{a.get('id')}' uses banned stickman narrator asset '{ref_sp}'")

            if cls == "POSE_SEQUENCE":
                poses = a.get("poses") or []
                if not poses:
                    err(sid, f"POSE_SEQUENCE '{a['id']}' needs non-empty poses[]")
                    continue
                for pi, p in enumerate(poses):
                    ps = p.get("sprite")
                    if not ps or ps not in sprites:
                        err(sid, f"POSE_SEQUENCE '{a['id']}' pose[{pi}] unknown sprite '{ps}'")
                    else:
                        used_sprites.add(ps)
                    if not (0 <= float(p.get("at", 0.0)) <= dur + 0.01):
                        err(sid, f"POSE_SEQUENCE '{a['id']}' pose[{pi}] 'at' outside scene (0..{dur:.2f})")
                sname = a.get("sprite") or poses[0].get("sprite")
                spr = sprites.get(sname, {})
                if sname:
                    formed.setdefault(a["id"], sname)
                if len(poses) < 2:
                    single_pose_seqs.append(a["id"])
                else:
                    has_stage_actor_motion = True
                    anim_windows.append((0.0, dur, a["id"]))
            elif cls == "STEP_WALK":
                ws = a.get("walk_sprites") or []
                if len(set(ws)) < 2:
                    err(sid, f"STEP_WALK '{a['id']}' requires >= 2 distinct sprites in walk_sprites[] (or use SPRITE_SHEET)")
                for wi, wsp in enumerate(ws):
                    if wsp not in sprites:
                        err(sid, f"STEP_WALK '{a['id']}' walk_sprites[{wi}] unknown sprite '{wsp}'")
                    else:
                        used_sprites.add(wsp)
                sname = a.get("sprite") or (ws[0] if ws else None)
                spr = sprites.get(sname, {}) if sname else {}
                if not a.get("p0") or not a.get("p1"):
                    err(sid, f"STEP_WALK '{a['id']}' needs p0 and p1")
                elif "t0" in a and "t1" in a:
                    if not (0 <= float(a["t0"]) < float(a["t1"]) <= dur + 0.01):
                        err(sid, f"STEP_WALK '{a['id']}' t0..t1 outside scene (0..{dur:.2f})")
                    anim_windows.append((float(a["t0"]), float(a["t1"]), a["id"]))
            elif cls == "SPRITE_SHEET":
                sname = a.get("sprite")
                spr = sprites.get(sname)
                if not spr:
                    err(sid, f"SPRITE_SHEET '{a['id']}': unknown sprite '{sname}'")
                    continue
                used_sprites.add(sname)
                if str(spr.get("type") or "").lower() != "sprite_sheet":
                    err(sid, f"SPRITE_SHEET '{a['id']}' requires asset '{sname}' with type='sprite_sheet'")
                fps_s = float(a.get("sprite_fps", a.get("fps", 9.0)))
                if not (1.0 <= fps_s <= 30.0):
                    warn(sid, f"SPRITE_SHEET '{a['id']}' sprite_fps={fps_s} outside typical 2-24 range")
                if a.get("p0") and a.get("p1"):
                    if "t0" not in a or "t1" not in a:
                        err(sid, f"SPRITE_SHEET '{a['id']}' with p0/p1 requires t0 and t1")
                    elif not (0 <= float(a["t0"]) < float(a["t1"]) <= dur + 0.01):
                        err(sid, f"SPRITE_SHEET '{a['id']}' t0..t1 outside scene (0..{dur:.2f})")
                    else:
                        anim_windows.append((float(a["t0"]), float(a["t1"]), a["id"]))
                else:
                    anim_windows.append((0.0, dur, a["id"]))
                formed.setdefault(a["id"], sname)
            else:
                sname = a.get("sprite") or (formed.get(a["id"]) if cls == "DISINTEGRATE" else None)
                spr = sprites.get(sname)
                if not spr:
                    err(sid, f"actor {a['id']}: unknown sprite '{sname}'")
                    continue
                used_sprites.add(sname)

            layer = a.get("layer", 1)
            if layer not in (1, 2, 3):
                err(sid, f"actor '{a['id']}' invalid layer {layer} (expected 1, 2, or 3)")

            if cls == "STATIC_WORLD":
                bad = [k for k in STATIC_FORBIDDEN if k in a]
                if bad:
                    err(sid, f"STATIC_WORLD '{a['id']}' must not animate (found {bad})")
                if layer not in (1, 3):
                    err(sid, f"STATIC_WORLD '{a['id']}' belongs on layer 1 or 3")
                formed.setdefault(a["id"], a.get("sprite"))
            if cls == "PROP_REACT":
                rs = a.get("react_style", "bob")
                if rs not in REACT_STYLES:
                    err(sid, f"PROP_REACT '{a['id']}' unknown react_style '{rs}'")
                trig = float(a.get("trigger_at", a.get("enter_at", 0.0)))
                if not (0.0 <= trig <= dur + 0.01):
                    err(sid, f"PROP_REACT '{a['id']}' trigger_at outside scene")
                formed.setdefault(a["id"], a.get("sprite"))
                anim_windows.append((0.0 if rs == "bob" else trig, dur, ("ambient:" if a.get("ambient") else "") + a["id"]))
            if cls == "SWAY_BOTTOM":
                if layer != 2:
                    err(sid, f"SWAY_BOTTOM '{a['id']}' must be layer 2 (foreground)")
                if a.get("amp_deg", 2) > 4:
                    err(sid, f"SWAY_BOTTOM '{a['id']}' amp_deg {a['amp_deg']} > 4")
                anim_windows.append((0, dur, "ambient:" + a["id"]))
            if cls == "ROTATE_CENTER":
                if abs(a.get("deg_per_sec", 90)) > 720:
                    err(sid, f"ROTATE_CENTER '{a['id']}' faster than 720 deg/s")
                if a.get("parent") and a["parent"]["id"] not in aid:
                    err(sid, f"ROTATE_CENTER '{a['id']}' parent '{a['parent']['id']}' not in this scene")
                if not a.get("parent"):
                    anim_windows.append((0, dur, ("ambient:" if a.get("ambient") else "") + a["id"]))

            if cls == "PATH_MOVE" and a.get("p0") and a.get("p1"):
                if "t0" not in a or "t1" not in a:
                    err(sid, f"actor '{a['id']}' PATH_MOVE requires 't0' and 't1'")
                    continue
                if not (0 <= float(a["t0"]) < float(a["t1"]) <= dur + 0.01):
                    err(sid, f"actor '{a['id']}' path times outside scene (0..{dur:.2f})")
                act_axis = str(a.get("motion_axis")).upper() if a.get("motion_axis") else None
                if act_axis and act_axis not in VALID_MOTION_AXES:
                    err(sid, f"actor '{a['id']}' invalid motion_axis '{act_axis}'")
                if plate_axis and act_axis and plate_axis != act_axis:
                    err(sid, f"actor '{a['id']}' motion_axis={act_axis} contradicts plate_motion_axis={plate_axis}")

                s0, s1 = float(a.get("s0", a.get("scale", 1))), float(a.get("s1", a.get("scale", 1)))
                dx_p = abs(float(a["p1"][0]) - float(a["p0"][0]))
                dy_p = abs(float(a["p1"][1]) - float(a["p0"][1]))
                if (act_axis == "X_LATERAL" or plate_axis == "X_LATERAL") and abs(s1 - s0) > 0.02:
                    err(sid, f"'{a['id']}' changes scale ({s0:.2f}->{s1:.2f}) on X_LATERAL broadside plate (keep s0 == s1)")
                if (act_axis == "Z_PERSPECTIVE" or plate_axis == "Z_PERSPECTIVE") and dx_p > 0.15 and dy_p < 0.06 and abs(s1 - s0) <= 0.02:
                    err(sid, f"'{a['id']}' slides flatly across a Z_PERSPECTIVE plate without depth scaling")

                v = plate.get("vanishing")
                if v and abs(s1 - s0) > 0.02:
                    dx, dy = a["p1"][0] - a["p0"][0], a["p1"][1] - a["p0"][1]
                    vx, vy = v[0] - a["p0"][0], v[1] - a["p0"][1]
                    n1, n2 = math.hypot(dx, dy), math.hypot(vx, vy)
                    if n1 > 1e-6 and n2 > 1e-6:
                        ang = math.degrees(math.acos(max(-1, min(1, (dx * vx + dy * vy) / (n1 * n2)))))
                        if min(ang, 180 - ang) > 15:
                            err(sid, f"'{a['id']}' path is {min(ang, 180 - ang):.0f} deg off vanishing line (max 15)")
                anim_windows.append((float(a["t0"]), float(a["t1"]), a["id"]))

            if cls in ("FORMATION_ENTER", "FORMATION_DROP"):
                if mode != "formation":
                    err(sid, f"{cls} '{a['id']}' only allowed in formation scenes")
                enter_at = float(a.get("enter_at", 0.0))
                if not (0 <= enter_at <= dur):
                    err(sid, f"formation '{a['id']}' enter_at outside scene")
                edur = float(a.get("drop_dur", a.get("enter_dur", 0.35)))
                estyle = a.get("enter_style", "drop_in" if cls == "FORMATION_DROP" else "rise_up")
                if estyle not in ENTER_STYLES:
                    err(sid, f"{cls} '{a['id']}' invalid enter_style '{estyle}'")
                is_cropped_ent = (a.get("framing") in ("waist_up", "thigh_up")) or (float(a.get("wy", 0.0)) >= 0.95)
                if estyle == "rise_up" and not is_cropped_ent and (bool(a.get("airborne")) or ("wy" in a and abs(float(a["wy"]) - plate_ground_y) > 0.12)):
                    err(sid, f"{cls} '{a['id']}' uses enter_style='rise_up' while airborne/elevated")
                total_formation_actors += 1
                if estyle == "drop_in":
                    drop_in_actors += 1
                drops.append(a)
                formation_windows.append((enter_at, enter_at + edur + 0.45))
                if a.get("sprite"):
                    formed[a["id"]] = a["sprite"]
                if a.get("reflect") and plate.get("surface") not in SURFACES_REFLECTIVE:
                    err(sid, f"reflection on '{a['id']}' requires water/ice/marble surface")

            if cls == "KEYFRAME_TRACK":
                kt_keys = a.get("keys") or []
                for ki, kobj in enumerate(kt_keys):
                    if "t" not in kobj:
                        err(sid, f"KEYFRAME_TRACK '{a['id']}' key[{ki}] missing required 't'")
                    elif not (0.0 <= float(kobj["t"]) <= dur + 0.05):
                        err(sid, f"KEYFRAME_TRACK '{a['id']}' key[{ki}] t outside scene")
                kt_sorted = sorted(kt_keys, key=lambda k: float(k.get("t", 0.0)))
                if len(kt_sorted) >= 2:
                    has_stage_actor_motion = True
                    anim_windows.append((float(kt_sorted[0].get("t", 0.0)), max(float(kt_sorted[-1].get("t", dur)), dur if a.get("idle_bob") else 0.0), a["id"]))
                if a.get("sprite"):
                    formed.setdefault(a["id"], a["sprite"])

            att_obj = a.get("attach_to")
            if att_obj is not None:
                if not isinstance(att_obj, dict) or not att_obj.get("id"):
                    err(sid, f"actor '{a['id']}' attach_to must be an object with 'id'")
                elif att_obj["id"] not in aid:
                    err(sid, f"actor '{a['id']}' attach_to target '{att_obj['id']}' not in this scene")
                elif att_obj["id"] == a["id"]:
                    err(sid, f"actor '{a['id']}' attach_to cannot reference itself")
                else:
                    seen_att, cur_att = {a["id"]}, att_obj["id"]
                    while cur_att in aid:
                        if cur_att in seen_att:
                            err(sid, f"circular attach_to chain detected involving '{a['id']}'")
                            break
                        seen_att.add(cur_att)
                        nxt = aid[cur_att].get("attach_to")
                        cur_att = nxt.get("id") if isinstance(nxt, dict) else None
                    if a.get("role") == "character_head":
                        parent_a = aid[att_obj["id"]]
                        if parent_a.get("class") == "SPRITE_SHEET":
                            err(sid, f"detached head '{a['id']}' cannot attach to full-body SPRITE_SHEET '{parent_a['id']}'")
                        if att_obj.get("lock_camera") is False:
                            err(sid, f"head '{a['id']}' must keep lock_camera=true to prevent parallax flying-head drift")

            if cls == "DISINTEGRATE":
                if mode != "disintegration":
                    err(sid, f"DISINTEGRATE '{a['id']}' only allowed in disintegration scenes")
                if a["id"] not in formed:
                    err(sid, f"DISINTEGRATE '{a['id']}' was never formed earlier")
                if a.get("disint_style", "shatter_fall") not in DISINT_STYLES:
                    err(sid, f"DISINTEGRATE '{a['id']}' invalid disint_style")
                if "start_at" not in a:
                    err(sid, f"DISINTEGRATE '{a['id']}' missing required 'start_at'")
                    continue
                dis_actors.append(a)
                anim_windows.append((float(a["start_at"]), min(dur, disint_end(a)), a["id"]))

            if a.get("accent"):
                color_ok(sid, a["accent"], f"actor {a['id']} accent")

        cards = s.get("cards") or []
        sub_safe_y = 0.68 if portrait else 0.80
        for ci, c in enumerate(cards):
            if not isinstance(c, dict):
                err(sid, f"cards[{ci}] must be an object")
                continue
            ckind = c.get("kind")
            if ckind not in CARD_KINDS:
                err(sid, f"cards[{ci}] invalid kind '{ckind}'")
                continue
            cat, cdur = float(c.get("at", 0.0)), float(c.get("dur", 1.5))
            if not (0.0 <= cat <= dur + 0.05) or cdur <= 0.0:
                err(sid, f"cards[{ci}] invalid timing (at={cat}, dur={cdur})")
            cpos = c.get("pos")
            if isinstance(cpos, (list, tuple)) and len(cpos) == 2 and float(cpos[1]) >= sub_safe_y:
                err(sid, f"cards[{ci}] pos y={float(cpos[1]):.2f} overlaps bottom subtitle zone (>= {sub_safe_y:.2f})")
            if str(c.get("enter") or "").strip().lower() == "slam":
                err(sid, f"cards[{ci}] enter='slam' is banned")
            if ckind == "price_tag" and c.get("stamp_text"):
                err(sid, f"cards[{ci}] price_tag stamp_text is banned")
            if ckind == "ink_markup" and str(c.get("shape") or "").strip().lower() == "rubber_stamp":
                err(sid, f"cards[{ci}] ink_markup rubber_stamp is banned")
            for ai, ann in enumerate(c.get("annotations") or []):
                if isinstance(ann, dict) and str(ann.get("type") or "").strip().lower() == "stamp":
                    err(sid, f"cards[{ci}] annotations[{ai}] type='stamp' is banned")
            has_stage_actor_motion = True

        for ps_id in single_pose_seqs:
            if vmode in ("STAGE", "INTERACTIVE_SCENE") and solo > 2.0 and not has_stage_actor_motion:
                err(sid, f"POSE_SEQUENCE '{ps_id}' has < 2 poses on {vmode} scene")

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
                            err(sid, f"character_id '{cid_lock}' changed {lbl} mid-video")

            st = eval_actor(a, t_sample, aid, sprites, Hpx, W=Wpx)
            if not st["visible"]:
                continue
            sname = st.get("sprite_override") or base_sname
            sp_m = sprites.get(sname)
            if not sp_m:
                continue
            anc = st.get("anchor_override") or a.get("anchor") or sp_m.get("anchor") or [0.5, 1.0]
            wh_eff = float(a.get("world_h") or sp_m.get("world_h") or 0.40)
            box = _bbox_norm(st["wx"], st["wy"], wh_eff, st["scale"], anc, aspects.get(sname, 0.55), Wpx, Hpx)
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
                    err(sid, f"interacting characters '{id1}' and '{id2}' face away from each other (adjust flip)")

        fx = s.get("fx") or []
        for f in fx:
            fkind = f.get("kind")
            if fkind not in FX_KINDS:
                err(sid, f"unknown fx kind '{fkind}'")
            if fkind in ("particle_rain", "stack_pile", "shelf_deplete"):
                fsp = f.get("sprite")
                if not fsp or fsp not in sprites:
                    err(sid, f"{fkind} fx requires registered sprite")
                else:
                    used_sprites.add(fsp)
                    has_stage_actor_motion = True
            if fkind in VIRAL_FX_KINDS or fkind in ("comic_fx", "grid_multiply", "map_route", "split_fracture", "recoil_blast", "smoke_plume", "pointer_label", "spinning_clock", "target_reticle", "fire_aura"):
                has_stage_actor_motion = True
            if f.get("color"):
                color_ok(sid, f["color"], "fx")

        if s.get("overlays"):
            err(sid, "overlays[] is banned")
        if s.get("stamps"):
            err(sid, "stamps[] is banned")
        if s.get("widgets"):
            err(sid, "widgets[] is banned")

        chooks = s.get("custom_hooks")
        if bool(s.get("custom_hook") or (isinstance(chooks, dict) and any(chooks.values()))):
            has_stage_actor_motion = True
        if vmode in ("STAGE", "INTERACTIVE_SCENE") and solo > 1.5 and not has_stage_actor_motion and not (solo > 2.0 and single_pose_seqs):
            err(sid, f"{vmode} scene > 1.5s has zero animated actors")

    plate_scenes = collections.defaultdict(list)
    angle_run_s, prev_cam_sig = 0.0, None
    for idx, (s, w) in enumerate(zip(scenes, W_)):
        if isinstance(s.get("split_screen"), dict):
            prev_cam_sig = None
            angle_run_s = 0.0
            continue
        pid = s.get("plate")
        if isinstance(pid, str) and pid:
            plate_scenes[pid].append((idx, s["id"]))
        dur_s = float(w["vend"] - w["vstart"])
        ck = normalize_camera(s.get("camera"), dur_s)
        z0 = float(ck[0]["zoom"])
        p0 = ck[0].get("pan") or [0.5, 0.5]
        z1 = float(ck[-1]["zoom"])
        p1 = ck[-1].get("pan") or [0.5, 0.5]
        _p_angle = (plates.get(pid) or {}).get("camera_angle") if isinstance(pid, str) else None
        cam_changed_inside = (abs(z1 - z0) >= 0.35) or (math.hypot(p1[0] - p0[0], p1[1] - p0[1]) >= 0.18) or any(k.get("focus_target") for k in ck)
        cam_sig = (pid, _p_angle, round(z0 * 2.5) / 2.5)
        if cam_sig == prev_cam_sig and not cam_changed_inside:
            angle_run_s += dur_s
            if angle_run_s > 3.5 + 1e-6:
                err(s["id"], f"same camera angle held for {angle_run_s:.2f}s (> 3.5s max)")
        else:
            prev_cam_sig = cam_sig
            angle_run_s = dur_s if not cam_changed_inside else 0.0

    hero_plates_used = [pid for pid in plate_scenes if bool((plates.get(pid) or {}).get("hero_plate"))]
    if fmt == "A" and len(hero_plates_used) > 1:
        err("meta", f"{len(hero_plates_used)} plates marked hero_plate=true (max 1 in Format A)")
    for pid, occs in plate_scenes.items():
        if bool((plates.get(pid) or {}).get("hero_plate")) and fmt == "A" and len(occs) > 2:
            err("meta", f"hero_plate '{pid}' spammed across {len(occs)} scenes (max 2 in Format A)")

    total_cards = sum(len(s.get("cards") or []) for s in scenes)
    if fmt == "A" and total_cards > MAX_DIEGETIC_CARDS_FORMAT_A:
        err("meta", f"Format A Short uses {total_cards} diegetic cards/bubbles (max {MAX_DIEGETIC_CARDS_FORMAT_A})")

    if len(scenes) >= 6:
        smooth_cnt = sum(1 for s in scenes[:-1] if (s.get("transition_out") or {}).get("type", "cut") in SMOOTH_TRANSITIONS)
        if smooth_cnt / max(len(scenes) - 1, 1) < 0.15:
            warn("meta", f"only {smooth_cnt}/{len(scenes) - 1} transitions are smooth")

    if runtime >= 8.0:
        speaking_cnt = sum(
            1 for s in scenes for a in (s.get("actors") or [])
            if a.get("speaking") or a.get("speaking_windows") or (a.get("class") == "SPRITE_SHEET" and a.get("is_speaking"))
        )
        if speaking_cnt == 0:
            err("meta", f"Format {fmt} has 0 speaking character actors (mandatory multi-voice TTS requires speaking_windows / is_speaking=true)")

    _HEAVY_FS_FX = {"speed_lines", "earthquake", "paparazzi_flash"}
    _heavy_scenes = 0
    for s in scenes:
        _hcnt = sum(1 for f in (s.get("fx") or []) if f.get("kind") in _HEAVY_FS_FX)
        if _hcnt > 2:
            err(s["id"], f"{_hcnt} heavy full-screen FX stacked in one scene (max 2)")
        if _hcnt > 0:
            _heavy_scenes += 1
    if len(scenes) >= 4 and (_heavy_scenes / len(scenes)) > 0.45:
        err("meta", f"heavy full-screen FX used in {_heavy_scenes}/{len(scenes)} scenes (max 45%)")

    for s in scenes:
        _heads = [a for a in (s.get("actors") or []) if a.get("role") == "character_head"]
        _props = [a for a in (s.get("actors") or []) if a.get("role") == "prop" and not a.get("attach_to")]
        for h in _heads:
            _hsp = sprites.get(h.get("sprite") or "", {})
            _hwh = float(h.get("world_h") or _hsp.get("world_h") or 0.16)
            _hx, _hy = float(h.get("wx", 0.5)), float(h.get("wy", 0.45))
            _att = h.get("attach_to")
            if isinstance(_att, dict) and _att.get("id"):
                _par = next((x for x in (s.get("actors") or []) if x.get("id") == _att["id"]), None)
                if _par:
                    _psp = sprites.get(_par.get("sprite") or "", {})
                    _pwh = float(_par.get("world_h") or _psp.get("world_h") or 0.45)
                    _hx, _hy = float(_par.get("wx", 0.5)), float(_par.get("wy", 0.95)) - _pwh
            _hbox = (_hx - _hwh * 0.45, _hy - _hwh, _hx + _hwh * 0.45, _hy)
            for p in _props:
                _psp = sprites.get(p.get("sprite") or "", {})
                _pwh = float(p.get("world_h") or _psp.get("world_h") or 0.20)
                if p.get("class") == "PATH_MOVE" and p.get("p0") and p.get("p1"):
                    _px, _py = (p["p0"][0] + p["p1"][0]) * 0.5, (p["p0"][1] + p["p1"][1]) * 0.5
                else:
                    _px, _py = float(p.get("wx", 0.5)), float(p.get("wy", 0.5))
                if _overlap_frac((_px - _pwh * 0.45, _py - _pwh * 0.45, _px + _pwh * 0.45, _py + _pwh * 0.45), _hbox) > 0.35:
                    err(s["id"], f"prop '{p.get('id')}' collides with character head '{h.get('id')}' (>35% overlap)")

    p_errs, p_warns = check_proportions_and_poses(bp, assets_dir=assets_dir)
    E.extend(p_errs)
    W.extend(p_warns)

    normal_frac = 0.050 if portrait else 0.048
    default_y = 0.74 if portrait else 0.87
    if not all_subs and runtime > 2.0:
        err("subtitles", f"no subtitles[] cues found for {runtime:.1f}s video")
    elif all_subs:
        tail_s = float(meta.get("tail_s", 0.20 if fmt == "A" else 0.0))
        if max(0.0, runtime - tail_s) - max(float(sub["end"]) for sub in all_subs) > 1.5:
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
        size_frac = sub.get("size_frac", normal_frac)
        if portrait and size_frac > 0.062:
            err(sub_id, f"subtitle '{st_txt}' size_frac={size_frac:.3f} > 0.062 max")
        if not sub.get("words"):
            err(sub_id, f"subtitle '{st_txt}' omits required non-empty words[]")
        px_sub = max(12, int(round(Hpx * size_frac)))
        cx_s, cy_s = sub.get("pos") or [0.5, sub.get("y", default_y)]
        simg = render_text(
            st_txt, sub.get("font") or fallback_font, px_sub,
            color=sub.get("color") or (255, 255, 255, 255), accent_word=sub.get("accent_word"),
            accent=sub.get("accent") or "#C62828", highlight_words=sub.get("highlight_words"),
            stroke_fill=(16, 16, 16, 255), stroke_width=max(4, int(px_sub * 0.16)), highlight_scale=1.10,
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
    if narr_scene_count > 0 or narr_total > 0.0:
        err("meta", f"Format {fmt} has {narr_scene_count} stickman narrator scene(s) (strictly 0 allowed)")

    stats = {
        "mode_share": {k: round(v, 3) for k, v in share.items()},
        "unique_sprites": len(used_sprites),
        "scenes": len(scenes),
        "diegetic_cards": total_cards,
        "drop_in_share": round(drop_in_actors / max(total_formation_actors, 1), 3),
    }
    return E, W, stats


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("blueprint")
    ap.add_argument("--assets-dir")
    a = ap.parse_args()
    with open(a.blueprint, "r", encoding="utf-8") as f:
        bp = json.load(f)
    E, W, stats = lint(bp, a.assets_dir)
    for w in W:
        print("WARN ", w)
    for e in E:
        print("ERROR", e)
    print(json.dumps(stats))
    print(f"{len(E)} error(s), {len(W)} warning(s)")
    sys.exit(1 if E else 0)


if __name__ == "__main__":
    main()
