#!/usr/bin/env python3
"""
validate_blueprint.py - the animator's guardrails, as code.

  python validate_blueprint.py animation_blueprint.json [--assets-dir DIR]

Exit code 1 if any ERROR. Warnings are reported but allowed (justify them in the report).
The renderer refuses to run on a blueprint with errors unless --force is given.
"""
import argparse, collections, json, math, os, re, sys
_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)
from animlib import (ANIMATED_CLASSES, CLASSES, DISINT_STYLES, ENTER_STYLES, SURFACES_REFLECTIVE,
                     TRANSITIONS as ANIM_TRANSITIONS,
                     camera_resets, disint_end, eval_actor, hex2rgb, iter_subtitles,
                     normalize_camera, render_text, scene_windows)
from motion_cards import CARD_KINDS

NEUTRAL = {"#111111", "#2E2E2E", "#FFFFFF", "#F4EFE6", "#C89B3C"}
STATIC_FORBIDDEN = ("enter_at", "p0", "p1", "t0", "t1", "deg_per_sec", "amp_deg", "start_at", "fps", "parent", "orient_to_path")
TRANSITIONS = {"cut"} | set(ANIM_TRANSITIONS.keys())
SMOOTH_TRANSITIONS = set(ANIM_TRANSITIONS.keys())
MODES = {"formation", "simple", "disintegration"}
VISUAL_MODES = {"INTERACTIVE_SCENE", "NARRATOR_BEAT", "STAGE", "FULL_ART", "NARRATOR_CUT"}
REACT_STYLES = {"bob", "beat_pop", "shake", "slide_in"}
VIRAL_FX_KINDS = {"paparazzi_flash", "earthquake", "red_string", "speed_lines", "vignette_pulse"}
SHOCK_FX_KINDS = VIRAL_FX_KINDS | {"comic_fx", "particle_rain", "stack_pile"}
FX_KINDS = {"rain", "glow", "puff", "trail", "particle_rain", "stack_pile", "comic_fx", "grid_multiply", "shelf_deplete", "map_route", "smoke_plume", "recoil_blast", "split_fracture", "ambient_motes"} | VIRAL_FX_KINDS


def hexn(h):
    return h.upper() if h else h


def _sprite_aspect(sp, assets_dir):
    """Best-effort width/height aspect ratio for bounding-box overlap checks."""
    if sp.get("size") and len(sp["size"]) == 2 and sp["size"][1] > 0:
        return sp["size"][0] / float(sp["size"][1])
    if assets_dir and sp.get("path"):
        p = os.path.join(assets_dir, sp["path"])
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
    """Fraction of box_b's area covered by box_a."""
    ix0, iy0 = max(box_a[0], box_b[0]), max(box_a[1], box_b[1])
    ix1, iy1 = min(box_a[2], box_b[2]), min(box_a[3], box_b[3])
    if ix1 <= ix0 or iy1 <= iy0:
        return 0.0
    inter = (ix1 - ix0) * (iy1 - iy0)
    area_b = max((box_b[2] - box_b[0]) * (box_b[3] - box_b[1]), 1e-9)
    return inter / area_b


def _sample_times_for_actor(a, dur, solo):
    """Return sorted sample timestamps covering an actor's full active window (not just midpoint)."""
    cls_a = a.get("class")
    t_start, t_end = 0.0, max(0.0, min(dur, solo))
    if cls_a in ("FORMATION_ENTER", "FORMATION_DROP"):
        edur_a = a.get("drop_dur", a.get("enter_dur", 0.35))
        t_start = min(dur, a.get("enter_at", 0.0) + edur_a + 0.05)
    elif cls_a in ("PATH_MOVE", "STEP_WALK", "SPRITE_SHEET_4") and "t0" in a and "t1" in a:
        t_start, t_end = max(0.0, float(a["t0"])), min(dur, float(a["t1"]))
    elif cls_a == "DISINTEGRATE":
        t_end = max(0.0, float(a.get("start_at", 0.0)) - 0.05)
    pts = {round(t_start, 3), round(t_end, 3), round(0.5 * (t_start + t_end), 3)}
    if t_end > t_start:
        pts.add(round(t_start + 0.25 * (t_end - t_start), 3))
        pts.add(round(t_start + 0.75 * (t_end - t_start), 3))
    if cls_a == "KEYFRAME_TRACK" and a.get("keys"):
        for kobj in a["keys"]:
            if "t" in kobj:
                pts.add(round(min(dur, max(0.0, float(kobj["t"]))), 3))
    return sorted(pts)


def lint(bp, assets_dir=None, font_path=None):
    E, W = [], []
    err = lambda sid, m: E.append(f"[{sid}] {m}")
    warn = lambda sid, m: W.append(f"[{sid}] {m}")

    # ---- structure
    meta = bp.get("meta", {})
    for k in ("fps", "size", "runtime_s", "format"):
        if k not in meta:
            err("meta", f"missing meta.{k}")
    if E:
        return E, W, {}
    fmt, runtime, fps = meta["format"], meta["runtime_s"], meta["fps"]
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
        warn("meta", f"Format C Long-form runtime {runtime/60:.1f} min deviates from 10-min target (9-11 min ideal)")
    ceiling = float(meta.get("hold_ceiling_s", 2.0))
    if ceiling > 2.0 + 1e-6:
        err("meta", f"hold_ceiling_s={ceiling:.2f}s exceeds 2.0s hard visual ceiling (visuals > 2.0s are forbidden)")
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

    # ---- assets
    aspects = {}
    for sid, sp in sprites.items():
        if "world_h" not in sp:
            err(f"asset:{sid}", "sprite needs world_h (fraction of frame height)")
        if "camera_angle" not in sp:
            warn(f"asset:{sid}", "no camera_angle: perspective match cannot be verified")
        if assets_dir and sp.get("path") and not os.path.exists(os.path.join(assets_dir, sp["path"])):
            err(f"asset:{sid}", f"missing file {sp['path']}")
        aspects[sid] = _sprite_aspect(sp, assets_dir)
    for pid, pl in plates.items():
        if assets_dir and pl.get("path") and not os.path.exists(os.path.join(assets_dir, pl["path"])):
            err(f"plate:{pid}", f"missing file {pl['path']}")
    if meta.get("lipsync"):
        err("meta", "Rhubarb stickman lipsync is banned (zero stickman characters anywhere; use speaking=true on editorial character heads)")

    W_ = scene_windows(bp)
    all_subs = sorted(iter_subtitles(bp, W_), key=lambda x: (x["start"], x["end"]))
    if fmt == "A" and all_subs and W_:
        _total_end = max(w["vend"] for w in W_)
        _last_sub_end = max(float(x.get("end", 0.0)) for x in all_subs)
        if _total_end - _last_sub_end > 0.25 + 1e-6:
            err("meta", f"Format A dead outro tail {_total_end - _last_sub_end:.2f}s exceeds 0.25s max (snap-cut within 0.20-0.25s of last word)")

    used_sprites, formed = set(), {}
    char_signatures = {}
    untagged_char_scenes = {}
    mode_time = {"formation": 0.0, "simple": 0.0, "disintegration": 0.0}
    narr_total = 0.0
    narr_scene_count = 0
    prev_narr = None
    prev_narr_present = False
    prev_narr_vmode = False
    total_formation_actors = 0
    drop_in_actors = 0
    fallback_font = font_path or meta.get("font") or "Inter-ExtraBold.ttf"

    for idx_s, (s, w) in enumerate(zip(scenes, W_)):
        sid = s.get("id") or f"scene_{idx_s}"
        dur = w["vend"] - w["vstart"]
        solo = w["trans_start"] - w["vstart"]
        if s is scenes[0]:
            _s0_actors = s.get("actors") or []
            _s0_non_ambient = [a for a in _s0_actors if not a.get("ambient") and not a.get("attach_to")]
            if fmt == "A" and _s0_actors and not any(float(a.get("enter_at", 0.0)) <= 0.15 and float(a.get("t0", 0.0)) <= 0.15 for a in _s0_actors):
                err(sid, "Format A s01 Frame-0 empty warmup: all actors delay entry past 0.15s (start mid-action at t=0.0s)")
            if len(_s0_non_ambient) > 3:
                err(sid, f"s01 Frame-0 clutter: {len(_s0_non_ambient)} independent actors (keep <= 3 so eyes lock cleanly onto main subject)")
        if solo > 2.0 + 1e-6:
            err(sid, f"Format {fmt} scene duration {solo:.2f}s exceeds 2.0s hard visual ceiling (visuals > 2.0s are forbidden)")
        elif solo < 0.20 - 1e-6:
            err(sid, f"Format {fmt} scene duration {solo:.2f}s below 0.20s minimum")
        elif float(s.get("start", 0.0)) < 3.0 - 1e-6 and solo > 0.55 + 1e-6:
            # Cohesive 1-camera shot up to 2.0s is ALLOWED in 0-3s if kinetic sub-beats (action/FX/camera) fire inside it
            _s_fx = s.get("fx") or []
            _s_acts = s.get("actors") or []
            _has_internal_beats = bool(_s_fx) or any(a.get("class") in ("PATH_MOVE", "ROTATE_CENTER", "KEYFRAME_TRACK", "DISINTEGRATE") or a.get("articulated_rig") for a in _s_acts) or bool(s.get("handheld_camera")) or bool(s.get("living_plate"))
            if not _has_internal_beats:
                err(sid, f"Opening 0-3s scene {sid} is {solo:.2f}s with no internal kinetic beats (add 0.25-0.50s physical action, procedural FX, or camera beat)")
        mode = s.get("mode", "simple")
        if mode not in MODES:
            err(sid, f"mode '{mode}' invalid")
            continue
        vmode = s.get("visual_mode")
        if vmode is None:
            warn(sid, "missing visual_mode (expected 'INTERACTIVE_SCENE', 'NARRATOR_BEAT', 'STAGE', 'FULL_ART', or 'NARRATOR_CUT'; defaulting to 'STAGE')")
            vmode = "STAGE"
        elif vmode not in VISUAL_MODES:
            err(sid, f"visual_mode '{vmode}' invalid (must be one of {sorted(VISUAL_MODES)})")
            vmode = "STAGE"

        mode_time[mode] += solo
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
        present = bool(narr.get("present"))

        # ---- visual_mode rules
        is_narr_vmode = vmode in ("NARRATOR_CUT", "NARRATOR_BEAT")
        if is_narr_vmode and prev_narr_vmode:
            err(sid, f"consecutive {vmode} scenes are forbidden (never chain 2+ narrator-only scenes in a row)")
        prev_narr_vmode = is_narr_vmode
        if present:
            narr_scene_count += 1
            if prev_narr_present:
                err(sid, "consecutive stickman narrator scenes are forbidden (zero consecutive narrator scenes)")
        prev_narr_present = present

        if vmode == "FULL_ART":
            if actors:
                warn(sid, f"visual_mode='FULL_ART' normally uses actors=[] (found {len(actors)} actors)")
            if present:
                warn(sid, "visual_mode='FULL_ART' normally uses narrator.present=false")
        elif is_narr_vmode:
            if not present:
                err(sid, f"visual_mode='{vmode}' requires narrator.present=true")

        tr = s.get("transition_out") or {}
        if tr.get("type", "cut") not in TRANSITIONS:
            err(sid, f"transition '{tr.get('type')}' invalid")
        if abs(tr.get("offset", 0)) > 1.0:
            err(sid, "transition offset beyond +/-1.0s (J/L cuts are 0.3-1.0s)")
        if tr.get("type") == "wipe" and abs(tr.get("dur", 0.14) - 0.14) > 0.05:
            warn(sid, "wipe duration should be about 0.14s")
        if tr.get("type") == "crossfade" and abs(tr.get("dur", 0.35) - 0.35) > 0.1:
            warn(sid, "crossfade duration should be about 0.35s")

        # ---- actors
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

            actor_sprite_refs = []
            if a.get("sprite"):
                actor_sprite_refs.append(a["sprite"])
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
                    err(sid, f"actor '{a.get('id')}' uses narrator pose '{ref_sp}' from narrator_poses/: narrator library is strictly for scene.narrator")

            if cls == "POSE_SEQUENCE":
                poses = a.get("poses") or []
                if not poses:
                    err(sid, f"POSE_SEQUENCE '{a['id']}' needs non-empty poses[]")
                    continue
                hoodie_colors = set()
                outfits = set()
                pose_accents = set()
                for pi, p in enumerate(poses):
                    ps = p.get("sprite")
                    if not ps or ps not in sprites:
                        err(sid, f"POSE_SEQUENCE '{a['id']}' pose[{pi}] unknown sprite '{ps}'")
                    else:
                        used_sprites.add(ps)
                        if sprites[ps].get("hoodie_color"):
                            hoodie_colors.add(sprites[ps]["hoodie_color"])
                        if sprites[ps].get("outfit"):
                            outfits.add(sprites[ps]["outfit"])
                        if sprites[ps].get("accent"):
                            pose_accents.add(hexn(sprites[ps]["accent"]))
                    if not (0 <= p.get("at", 0.0) <= dur + 0.01):
                        err(sid, f"POSE_SEQUENCE '{a['id']}' pose[{pi}] 'at' outside scene (0..{dur:.2f})")
                if len(hoodie_colors) > 1 or len(outfits) > 1 or len(pose_accents) > 1:
                    err(sid, f"POSE_SEQUENCE '{a['id']}' changes outfit/accent/hoodie color mid-sequence (hoodie={sorted(hoodie_colors)}, outfit={sorted(outfits)}, accent={sorted(pose_accents)})")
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
                if not ws:
                    err(sid, f"STEP_WALK '{a['id']}' needs non-empty walk_sprites[]")
                    continue
                ws_outfits = set()
                ws_accents = set()
                ws_hoodies = set()
                for wi, wsp in enumerate(ws):
                    if wsp not in sprites:
                        err(sid, f"STEP_WALK '{a['id']}' walk_sprites[{wi}] unknown sprite '{wsp}'")
                    else:
                        used_sprites.add(wsp)
                        wsp_m = sprites[wsp]
                        if wsp_m.get("outfit"):
                            ws_outfits.add(wsp_m["outfit"])
                        if wsp_m.get("accent"):
                            ws_accents.add(hexn(wsp_m["accent"]))
                        if wsp_m.get("hoodie_color"):
                            ws_hoodies.add(wsp_m["hoodie_color"])
                if len(set(ws)) < 2:
                    err(sid, f"STEP_WALK '{a['id']}' requires >= 2 distinct walk/run poses in walk_sprites[]; use FORMATION_ENTER (slide_in) + POSE_SEQUENCE instead")
                if len(ws_outfits) > 1 or len(ws_accents) > 1 or len(ws_hoodies) > 1:
                    err(sid, f"STEP_WALK '{a['id']}' mixes outfit/accent/hoodie_color in walk_sprites[] (outfit={sorted(ws_outfits)}, accent={sorted(ws_accents)}, hoodie={sorted(ws_hoodies)})")
                sname = a.get("sprite") or ws[0]
                spr = sprites.get(sname, {})
                if not a.get("p0") or not a.get("p1"):
                    err(sid, f"STEP_WALK '{a['id']}' needs p0 and p1")
                else:
                    if not (0 <= a.get("t0", 0) < a.get("t1", 0) <= dur + 0.01):
                        err(sid, f"STEP_WALK '{a['id']}' t0..t1 outside scene (0..{dur:.2f})")
                    anim_windows.append((a.get("t0", 0), a.get("t1", dur), a["id"]))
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
                    err(sid, f"STATIC_WORLD '{a['id']}' must not animate (found {bad}). Rigid architecture only moves with the camera")
                if layer not in (1, 3):
                    err(sid, f"STATIC_WORLD '{a['id']}' belongs on layer 1 or 3")
                formed.setdefault(a["id"], a["sprite"])
            if cls == "PROP_REACT":
                rs = a.get("react_style", "bob")
                if rs not in REACT_STYLES:
                    err(sid, f"PROP_REACT '{a['id']}' unknown react_style '{rs}' (expected {sorted(REACT_STYLES)})")
                trig = float(a.get("trigger_at", a.get("enter_at", 0.0)))
                if not 0.0 <= trig <= dur + 0.01:
                    err(sid, f"PROP_REACT '{a['id']}' trigger_at outside scene")
                formed.setdefault(a["id"], a.get("sprite"))
                prefix = "ambient:" if a.get("ambient") else ""
                anim_windows.append((0.0 if rs == "bob" else trig, dur, prefix + a["id"]))
            if cls == "SWAY_BOTTOM":
                if layer != 2:
                    err(sid, f"SWAY_BOTTOM '{a['id']}' must be layer 2 (foreground)")
                if a.get("amp_deg", 2) > 4:
                    err(sid, f"SWAY_BOTTOM '{a['id']}' amp_deg {a['amp_deg']} > 4")
                if not 0.3 <= a.get("freq", 0.4) <= 0.6:
                    warn(sid, f"SWAY_BOTTOM '{a['id']}' freq outside 0.3-0.6 Hz")
                anim_windows.append((0, dur, "ambient:" + a["id"]))
            if cls == "ROTATE_CENTER":
                if abs(a.get("deg_per_sec", 90)) > 720:
                    err(sid, f"ROTATE_CENTER '{a['id']}' faster than 720 deg/s (strobing)")
                if a.get("parent") and a["parent"]["id"] not in aid:
                    err(sid, f"ROTATE_CENTER '{a['id']}' parent '{a['parent']['id']}' not in this scene")
                if not a.get("parent"):
                    prefix = "ambient:" if a.get("ambient") else ""
                    anim_windows.append((0, dur, prefix + a["id"]))
            if cls == "SPRITE_SHEET_4":
                if spr.get("type") != "sheet4":
                    err(sid, f"SPRITE_SHEET_4 '{a['id']}' needs a sprite of type 'sheet4'")
                if not 7.0 <= a.get("fps", 8) <= 8.5:
                    warn(sid, f"sheet '{a['id']}' fps {a.get('fps')} outside 7.5-8")
            if cls in ("PATH_MOVE", "SPRITE_SHEET_4", "STEP_WALK") and a.get("p0") and a.get("p1"):
                if "t0" not in a or "t1" not in a:
                    err(sid, f"actor '{a['id']}' {cls} with p0/p1 requires 't0' and 't1'")
                    continue
                if not (0 <= float(a["t0"]) < float(a["t1"]) <= dur + 0.01):
                    err(sid, f"actor '{a['id']}' path times outside scene (0..{dur:.2f})")
                s0, s1 = a.get("s0", a.get("scale", 1)), a.get("s1", a.get("scale", 1))
                persp = plate.get("perspective", "side")
                if abs(s1 - s0) > 0.02 and persp == "side":
                    err(sid, f"'{a['id']}' changes scale on a side-profile plate: keep s0 == s1 unless the plate has a vanishing line")
                if abs(s1 - s0) > 0.02 and not plate.get("vanishing"):
                    err(sid, f"'{a['id']}' scales along a path but plate '{s['plate']}' has no vanishing point")
                v = plate.get("vanishing")
                if v and abs(s1 - s0) > 0.02:
                    dx, dy = a["p1"][0] - a["p0"][0], a["p1"][1] - a["p0"][1]
                    vx, vy = v[0] - a["p0"][0], v[1] - a["p0"][1]
                    n1, n2 = math.hypot(dx, dy), math.hypot(vx, vy)
                    if n1 > 1e-6 and n2 > 1e-6:
                        ang = math.degrees(math.acos(max(-1, min(1, (dx * vx + dy * vy) / (n1 * n2)))))
                        if min(ang, 180 - ang) > 15:
                            err(sid, f"'{a['id']}' path is {min(ang, 180-ang):.0f} deg off the plate's vanishing line (max 15)")
                if spr.get("camera_angle") and plate.get("camera_angle") and spr["camera_angle"] != plate["camera_angle"]:
                    err(sid, f"camera-angle mismatch: sprite '{sname}' is {spr['camera_angle']} but plate is {plate['camera_angle']}")
                if cls != "STEP_WALK":
                    prefix = "ambient:" if (cls == "SPRITE_SHEET_4" and a.get("ambient")) else ""
                    anim_windows.append((a["t0"], a["t1"], prefix + a["id"]))
            elif cls == "SPRITE_SHEET_4":
                prefix = "ambient:" if a.get("ambient") else ""
                anim_windows.append((0, dur, prefix + a["id"]))

            if cls in ("FORMATION_ENTER", "FORMATION_DROP"):
                if mode != "formation":
                    err(sid, f"{cls} '{a['id']}' only allowed in formation scenes (mode={mode})")
                enter_at = a.get("enter_at", 0.0)
                if not 0 <= enter_at <= dur:
                    err(sid, f"formation '{a['id']}' enter_at outside scene")
                edur = a.get("drop_dur", a.get("enter_dur", 0.35))
                if not 0.25 <= edur <= 0.60:
                    warn(sid, f"formation '{a['id']}' enter duration {edur}s outside 0.25-0.60s")
                estyle = a.get("enter_style", "drop_in" if cls == "FORMATION_DROP" else "rise_up")
                if estyle not in ENTER_STYLES:
                    err(sid, f"{cls} '{a['id']}' invalid enter_style '{estyle}'")
                is_cropped_ent = (a.get("framing") in ("waist_up", "thigh_up")) or (float(a.get("wy", 0.0)) >= 0.95)
                if estyle == "rise_up" and not is_cropped_ent and (bool(a.get("airborne")) or ("wy" in a and abs(float(a["wy"]) - plate_ground_y) > 0.12)):
                    err(
                        sid,
                        f"{cls} '{a['id']}' uses enter_style='rise_up' while airborne/elevated (slices sprite in half mid-air); "
                        f"use 'pop_scale', 'slide_in', 'drop_in', or 'paper_unfold'",
                    )
                total_formation_actors += 1
                if estyle == "drop_in":
                    drop_in_actors += 1
                drops.append(a)
                formation_windows.append((enter_at, enter_at + edur + 0.45))
                if a.get("sprite"):
                    formed[a["id"]] = a["sprite"]
                if a.get("reflect") and plate.get("surface") not in SURFACES_REFLECTIVE:
                    err(sid, f"reflection on '{a['id']}' but plate surface is '{plate.get('surface')}' (only water/ice/marble)")
                if spr.get("camera_angle") and plate.get("camera_angle") and spr["camera_angle"] != plate["camera_angle"]:
                    err(sid, f"camera-angle mismatch: sprite '{a['sprite']}' is {spr['camera_angle']} but plate is {plate['camera_angle']}")

            if cls == "KEYFRAME_TRACK":
                kt_keys = a.get("keys") or []
                for ki, kobj in enumerate(kt_keys):
                    if "t" not in kobj:
                        err(sid, f"KEYFRAME_TRACK '{a['id']}' key[{ki}] missing required 't'")
                    else:
                        kt_t = float(kobj["t"])
                        if not (0.0 <= kt_t <= dur + 0.05):
                            err(sid, f"KEYFRAME_TRACK '{a['id']}' key[{ki}] t={kt_t:.2f} outside scene (0..{dur + 0.05:.2f})")
                kt_sorted = sorted(kt_keys, key=lambda k: float(k.get("t", 0.0)))
                if len(kt_sorted) >= 2:
                    has_stage_actor_motion = True
                    t_k0 = float(kt_sorted[0].get("t", 0.0))
                    t_k1 = float(kt_sorted[-1].get("t", dur))
                    anim_windows.append((t_k0, max(t_k1, dur if (a.get("idle_bob") or a.get("idle_sway")) else t_k1), a["id"]))
                elif a.get("idle_bob") or a.get("idle_sway"):
                    anim_windows.append((0.0, dur, "ambient:" + a["id"]))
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
                    seen_att = {a["id"]}
                    cur_att = att_obj["id"]
                    while cur_att in aid:
                        if cur_att in seen_att:
                            err(sid, f"circular attach_to chain detected involving '{a['id']}'")
                            break
                        seen_att.add(cur_att)
                        nxt = aid[cur_att].get("attach_to")
                        cur_att = nxt.get("id") if isinstance(nxt, dict) else None
            if cls == "DISINTEGRATE":
                if mode != "disintegration":
                    err(sid, f"DISINTEGRATE '{a['id']}' only allowed in disintegration scenes")
                if a["id"] not in formed:
                    err(sid, f"DISINTEGRATE '{a['id']}' was never formed earlier: never destroy a brand-new one-off sprite")
                elif a.get("sprite") and a["sprite"] != formed[a["id"]]:
                    err(sid, f"DISINTEGRATE '{a['id']}' uses a different sprite than it was formed with")
                dstyle = a.get("disint_style", "shatter_fall")
                if dstyle not in DISINT_STYLES:
                    err(sid, f"DISINTEGRATE '{a['id']}' invalid disint_style '{dstyle}'")
                if "start_at" not in a:
                    err(sid, f"DISINTEGRATE '{a['id']}' missing required 'start_at'")
                    continue
                dis_actors.append(a)
                anim_windows.append((float(a["start_at"]), min(dur, disint_end(a)), a["id"]))
            if a.get("accent"):
                color_ok(sid, a["accent"], f"actor {a['id']} accent")

        # ---- procedural story-native motion cards[] validation
        cards = s.get("cards") or []
        sub_safe_y = 0.68 if portrait else 0.80
        for ci, c in enumerate(cards):
            if not isinstance(c, dict):
                err(sid, f"cards[{ci}] must be an object")
                continue
            ckind = c.get("kind")
            if ckind not in CARD_KINDS:
                err(sid, f"cards[{ci}] invalid kind '{ckind}' (must be one of {sorted(CARD_KINDS)})")
                continue
            cat = float(c.get("at", 0.0))
            cdur = float(c.get("dur", 1.5))
            if not (0.0 <= cat <= dur + 0.05):
                err(sid, f"cards[{ci}] 'at'={cat:.2f} outside scene (0..{dur:.2f})")
            if cdur <= 0.0:
                err(sid, f"cards[{ci}] 'dur' must be > 0")
            cpos = c.get("pos")
            if cpos is not None:
                if not isinstance(cpos, (list, tuple)) or len(cpos) != 2:
                    err(sid, f"cards[{ci}] pos must be [x, y]")
                elif float(cpos[1]) >= sub_safe_y:
                    err(sid, f"cards[{ci}] pos y={float(cpos[1]):.2f} overlaps bottom subtitle zone (>= {sub_safe_y:.2f})")
            if ckind == "comic_bubble":
                catt = c.get("attach_to")
                if isinstance(catt, dict) and catt.get("id") and catt["id"] not in aid:
                    err(sid, f"cards[{ci}] comic_bubble attach_to target '{catt['id']}' not in this scene")
                for ic in (c.get("icons") or []):
                    if isinstance(ic, dict) and ic.get("sprite") and ic["sprite"] not in sprites:
                        err(sid, f"cards[{ci}] comic_bubble icon sprite '{ic['sprite']}' not in assets.sprites")
                    elif isinstance(ic, dict) and ic.get("sprite"):
                        used_sprites.add(ic["sprite"])
            if str(c.get("enter") or "").strip().lower() == "slam":
                err(sid, f"cards[{ci}] enter='slam' is banned (use 'pop' or 'slide_up')")
            for ck in ("accent", "bg_color", "text_color"):
                if c.get(ck):
                    color_ok(sid, c[ck], f"cards[{ci}] {ck}")
            for ai, ann in enumerate(c.get("annotations") or []):
                if not isinstance(ann, dict):
                    err(sid, f"cards[{ci}] annotations[{ai}] must be an object")
                    continue
                if str(ann.get("type") or "").strip().lower() == "stamp":
                    err(sid, f"cards[{ci}] annotations[{ai}] type='stamp' is banned (use 'underline', 'circle', or 'strikethrough')")
                if ann.get("color"):
                    color_ok(sid, ann["color"], f"cards[{ci}] annotation")
            if ckind == "price_tag" and c.get("stamp_text"):
                err(sid, f"cards[{ci}] price_tag stamp_text is banned (matching doc_card stamp ban)")
            if ckind == "ink_markup" and str(c.get("shape") or "").strip().lower() == "rubber_stamp":
                err(sid, f"cards[{ci}] ink_markup shape='rubber_stamp' is banned (use 'circle', 'underline', 'arrow', or 'cross_out')")
            # Do not let fake text-box cards[] spoof living actor/prop motion

        for ps_id in single_pose_seqs:
            if vmode in ("STAGE", "INTERACTIVE_SCENE") and solo > 2.0 and not has_stage_actor_motion:
                err(sid, f"POSE_SEQUENCE '{ps_id}' has < 2 poses on {vmode} scene > 2.0s with no other animated actors (cannot spoof non-frozen gate with a 1-pose sticker)")
            else:
                warn(sid, f"POSE_SEQUENCE '{ps_id}' has < 2 poses (add >= 2 poses for visible acting)")

        if mode == "disintegration":
            if len(dis_actors) < 3:
                warn(sid, f"disintegration scene has only {len(dis_actors)} DISINTEGRATE actor(s) (recommend >= 3 staggered 0.06-0.15s)")
            if len(actors) > 10:
                warn(sid, "more than 10 pieces disintegrating at once is visual noise")
            ds_dis = sorted(dis_actors, key=lambda x: x["start_at"])
            for da, db in zip(ds_dis[:-1], ds_dis[1:]):
                dgap = db["start_at"] - da["start_at"]
                if dgap < 0.04:
                    warn(sid, f"DISINTEGRATE '{da['id']}' and '{db['id']}' only {dgap:.2f}s apart (target 0.06-0.15s stagger)")

        # ---- formation stagger + simultaneous drops
        ds = sorted(drops, key=lambda a: a.get("enter_at", 0.0))
        for a, b in zip(ds[:-1], ds[1:]):
            gap = b.get("enter_at", 0.0) - a.get("enter_at", 0.0)
            if gap < 0.10:
                err(sid, f"formations '{a['id']}' and '{b['id']}' only {gap:.2f}s apart (min 0.12s stagger)")
            elif gap < 0.12:
                warn(sid, f"formations '{a['id']}' and '{b['id']}' {gap:.2f}s apart (target 0.12-0.25s)")
            elif gap > 0.6:
                warn(sid, f"formations '{a['id']}' and '{b['id']}' {gap:.2f}s apart: formation will feel slow")
        for a in ds:
            edur = a.get("drop_dur", a.get("enter_dur", 0.35))
            t_mid = a.get("enter_at", 0.0) + edur * 0.5
            n = sum(1 for b in ds if b.get("enter_at", 0.0) <= t_mid < b.get("enter_at", 0.0) + b.get("drop_dur", b.get("enter_dur", 0.35)) + 0.25)
            if n > 3:
                err(sid, f"{n} formation entries in flight at once (max 3)")
                break

        # ---- restraint (anti-clutter), sampled every 0.1 s
        max_anim = 6 if mode == "formation" else 5
        worst, wt = 0, 0
        t = 0.0
        while t < solo:
            n = sum(1 for (a0, a1, i) in anim_windows if a0 <= t <= a1 and not i.startswith("ambient:"))
            if mode == "formation":
                n += sum(1 for d in ds if d.get("enter_at", 0.0) <= t < d.get("enter_at", 0.0) + d.get("drop_dur", d.get("enter_dur", 0.35)) + 0.4)
            if n > worst:
                worst, wt = n, t
            t += 0.1
        if mode != "disintegration" and worst > max_anim:
            err(sid, f"{worst} simultaneous foreground animations at t={wt:.1f}s (max {max_anim} in {mode} scenes)")
        if sum(1 for a in actors if a["class"] == "SWAY_BOTTOM") > 3:
            warn(sid, "more than 3 swaying foreground props")
        onscreen = len(actors)
        if onscreen > 12:
            warn(sid, f"{onscreen} sprites in one scene (visual clutter)")

        # ---- zero-token geometry checks
        t_sample = min(solo * 0.5, max(0.0, dur * 0.5))
        char_boxes = []
        prop_boxes = []
        for a in actors:
            cid_lock = a.get("character_id")
            base_sname = a.get("sprite") or formed.get(a["id"])
            seq_snames = []
            if a.get("class") == "POSE_SEQUENCE":
                seq_snames = [p.get("sprite") for p in (a.get("poses") or []) if p.get("sprite")]
                if not base_sname and seq_snames:
                    base_sname = seq_snames[0]
            elif a.get("class") == "STEP_WALK":
                seq_snames = [wsp for wsp in (a.get("walk_sprites") or []) if wsp]
                if not base_sname and seq_snames:
                    base_sname = seq_snames[0]
            if base_sname and base_sname not in seq_snames:
                seq_snames = [base_sname] + seq_snames
            base_spm = sprites.get(base_sname, {}) if base_sname else {}
            if cid_lock and (seq_snames or base_spm):
                for sname_i in (seq_snames or [base_sname]):
                    spm_i = sprites.get(sname_i, {})
                    if not spm_i:
                        continue
                    sig = (
                        spm_i.get("hoodie_color"),
                        spm_i.get("outfit"),
                        hexn(a.get("accent") or spm_i.get("accent") or ""),
                    )
                    if cid_lock not in char_signatures:
                        char_signatures[cid_lock] = sig
                    else:
                        prev_sig = char_signatures[cid_lock]
                        for idx_k, lbl in enumerate(("hoodie_color", "outfit", "accent")):
                            if prev_sig[idx_k] and sig[idx_k] and prev_sig[idx_k] != sig[idx_k]:
                                err(sid, f"character_id '{cid_lock}' changed {lbl} mid-video ('{prev_sig[idx_k]}' -> '{sig[idx_k]}')")
            elif base_spm.get("type") in ("stickman", "story_stickman") or a.get("class") in ("POSE_SEQUENCE", "STEP_WALK"):
                norm_aid = re.sub(r"^s\d+_", "", str(a["id"]))
                untagged_char_scenes.setdefault(norm_aid, set()).add(sid)

            if not a.get("ambient") and not a.get("attach_to"):
                worst_clip = None
                for t_chk in _sample_times_for_actor(a, dur, solo):
                    st_chk = eval_actor(a, t_chk, aid, sprites, Hpx, W=Wpx)
                    if not st_chk["visible"]:
                        continue
                    sn_chk = st_chk.get("sprite_override") or base_sname
                    spm_chk = sprites.get(sn_chk)
                    if not spm_chk:
                        continue
                    anc_chk = st_chk.get("anchor_override") or a.get("anchor") or spm_chk.get("anchor") or [0.5, 1.0]
                    _, by0, _, by1 = _bbox_norm(
                        st_chk["wx"], st_chk["wy"], spm_chk["world_h"], st_chk["scale"],
                        anc_chk, aspects.get(sn_chk, 0.55), Wpx, Hpx,
                    )
                    if (by1 - by0) < 0.85 and by0 < -0.03:
                        if worst_clip is None or by0 < worst_clip[0]:
                            worst_clip = (by0, t_chk, st_chk["wy"], anc_chk, spm_chk["world_h"])
                if worst_clip is not None:
                    by0, t_chk, wy_chk, anc_chk, wh_chk = worst_clip
                    err(
                        sid,
                        f"actor '{a['id']}' clips off top edge at t={t_chk:.2f}s (y_top={by0:.2f}, wy={wy_chk:.2f}, anchor={anc_chk}, world_h={wh_chk:.2f}); "
                        f"for airborne/mid-frame sprites use anchor=[0.5, 0.5] and wy around 0.42-0.46",
                    )

            t_eval = t_sample
            st = eval_actor(a, t_eval, aid, sprites, Hpx, W=Wpx)
            if not st["visible"]:
                cls_a = a.get("class")
                if cls_a in ("FORMATION_ENTER", "FORMATION_DROP"):
                    edur_a = a.get("drop_dur", a.get("enter_dur", 0.35))
                    t_eval = min(dur, a.get("enter_at", 0.0) + edur_a + 0.05)
                elif cls_a in ("PATH_MOVE", "STEP_WALK", "SPRITE_SHEET_4") and "t0" in a and "t1" in a:
                    t_eval = 0.5 * (a["t0"] + a["t1"])
                elif cls_a == "DISINTEGRATE":
                    t_eval = max(0.0, a.get("start_at", 0.0) - 0.05)
                elif cls_a == "KEYFRAME_TRACK" and a.get("keys"):
                    kt_s = sorted(a["keys"], key=lambda k: k["t"])
                    t_eval = min(dur, float(kt_s[0]["t"]) + 0.05)
                st = eval_actor(a, t_eval, aid, sprites, Hpx, W=Wpx)
            if not st["visible"]:
                continue
            sname = st.get("sprite_override") or base_sname
            sp_m = sprites.get(sname)
            if not sp_m:
                continue
            is_char = bool(cid_lock) or (sp_m.get("type") in ("stickman", "story_stickman")) or (
                sp_m.get("world_h", 0.0) >= 0.26 and sp_m.get("facing") in ("left", "right", "front", "unverified")
            )
            anc = st.get("anchor_override") or a.get("anchor") or sp_m.get("anchor") or [0.5, 1.0]
            box = _bbox_norm(st["wx"], st["wy"], sp_m["world_h"], st["scale"], anc, aspects.get(sname, 0.55), Wpx, Hpx)

            is_airborne = bool(a.get("airborne", False))
            is_cropped_framing = (a.get("framing") in ("waist_up", "thigh_up")) or (float(st["wy"]) >= 0.95)
            _, _, _, by1_box = box
            elevated_off_ground = abs(by1_box - plate_ground_y) > 0.10
            if a.get("shadow") is True and (is_airborne or elevated_off_ground) and not is_cropped_framing:
                err(
                    sid,
                    f"actor '{a['id']}' sets shadow=true while floating (airborne={is_airborne}, y_bot={by1_box:.2f}, ground_y={plate_ground_y:.2f}); "
                    f"ground it at wy={plate_ground_y:.2f} or set shadow=false",
                )
            if (
                not is_airborne
                and not is_cropped_framing
                and not a.get("ambient")
                and not a.get("attach_to")
                and not a.get("hinge_edge")
                and a.get("class") not in ("ROTATE_CENTER", "SWAY_BOTTOM")
                and anc[1] >= 0.85
                and by1_box < plate_ground_y - 0.07
            ):
                if is_char:
                    err(
                        sid,
                        f"grounded character '{a['id']}' floats above floor at y_bot={by1_box:.2f} (plate ground_y={plate_ground_y:.2f}, max 0.07 offset); "
                        f"set wy near ground_y or explicitly mark airborne=true with anchor=[0.5, 0.5]",
                    )
                elif by1_box < plate_ground_y - 0.14:
                    warn(
                        sid,
                        f"non-airborne prop '{a['id']}' sits at y_bot={by1_box:.2f} far above ground_y={plate_ground_y:.2f} "
                        f"(ground it at ground_y or mark airborne=true with anchor=[0.5, 0.5])",
                    )

            if not is_char:
                if not a.get("ambient"):
                    prop_boxes.append((a["id"], box))
                continue
            if sp_m.get("facing") == "unverified":
                warn(sid, f"actor '{a['id']}' sprite '{sname}' has facing='unverified': confirm facing from keyed PNG pixels")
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
                    err(sid, f"interacting characters '{id1}' and '{id2}' face away from each other (back-to-back); adjust flip")

        # ---- narrator
        keys = normalize_camera(s.get("camera"), dur)
        resets = camera_resets(keys)
        if present or vmode in ("NARRATOR_CUT", "NARRATOR_BEAT"):
            narr_total += solo
            err(sid, "stickman narrator is banned across ALL formats A/B/C (zero stickman characters anywhere; use editorial cutouts)")
        prev_narr = None

        # ---- camera
        for k in keys:
            if not 1.0 <= k["zoom"] <= 2.4:
                err(sid, f"camera zoom {k['zoom']} outside 1.0-2.4")
            hh = 0.5 / k["zoom"]
            if not (hh - 0.01 <= k["pan"][0] <= 1 - hh + 0.01 and hh - 0.01 <= k["pan"][1] <= 1 - hh + 0.01):
                warn(sid, f"camera pan {k['pan']} at zoom {k['zoom']} is outside the clamp [{hh:.2f},{1-hh:.2f}] and will be clamped")

        # ---- frozen frames & FX validation
        fx = s.get("fx") or []
        for f in fx:
            fkind = f.get("kind")
            if fkind not in FX_KINDS:
                err(sid, f"unknown fx kind '{fkind}' (expected {sorted(FX_KINDS)})")
            if fkind == "trail" and f.get("actor_id") and f["actor_id"] not in aid:
                err(sid, f"trail fx actor_id '{f['actor_id']}' not in this scene")
            if fkind == "comic_fx":
                has_stage_actor_motion = True
                fatt = f.get("attach_to")
                if isinstance(fatt, dict) and fatt.get("id") and fatt["id"] not in aid:
                    err(sid, f"comic_fx attach_to target '{fatt['id']}' not in this scene")
            if fkind in ("particle_rain", "stack_pile", "shelf_deplete"):
                fsp = f.get("sprite")
                if not fsp or fsp not in sprites:
                    err(sid, f"{fkind} fx requires registered sprite in assets.sprites (got '{fsp}')")
                else:
                    used_sprites.add(fsp)
                    has_stage_actor_motion = True
            if fkind in VIRAL_FX_KINDS:
                has_stage_actor_motion = True
            if fkind in ("grid_multiply", "map_route"):
                has_stage_actor_motion = True
                fsp = f.get("sprite")
                if fsp:
                    if fsp not in sprites:
                        err(sid, f"{fkind} fx sprite '{fsp}' not in assets.sprites")
                    else:
                        used_sprites.add(fsp)
            if f.get("color"):
                color_ok(sid, f["color"], "fx")

        moving_cam = any(abs(b["zoom"] - a["zoom"]) > 0.015 or abs(b["pan"][0] - a["pan"][0]) > 0.008 or abs(b["pan"][1] - a["pan"][1]) > 0.008
                         for a, b in zip(keys[:-1], keys[1:]))
        stamps = s.get("stamps") or []
        overlays = s.get("overlays") or []
        charts = s.get("charts") or []
        widgets = s.get("widgets") or []
        if overlays:
            err(sid, f"overlays[] is banned (found {len(overlays)} top banner/overlay entries; use kinetic sprites or viral FX instead)")
        if stamps:
            err(sid, f"stamps[] is banned (found {len(stamps)} top banner/stamp entries; use kinetic sprites or inline subtitle highlight_words[] instead)")
        if widgets:
            err(sid, f"widgets[] is banned (found {len(widgets)} procedural gauge/meter entries; use real animated sprites or viral FX instead)")

        chooks = s.get("custom_hooks")
        has_custom_hook = bool(s.get("custom_hook") or (isinstance(chooks, dict) and any(chooks.values())))
        if has_custom_hook:
            has_stage_actor_motion = True
        if vmode in ("STAGE", "INTERACTIVE_SCENE") and solo > 1.5 and not has_stage_actor_motion and not (solo > 2.0 and single_pose_seqs):
            err(sid, f"{vmode} scene > 1.5s has zero animated actors (camera drift or cards[] alone is forbidden; use KEYFRAME_TRACK, POSE_SEQUENCE, STEP_WALK, PROP_REACT, PATH_MOVE, FORMATION_ENTER, or viral FX)")
        cam_counts_as_motion = moving_cam and (vmode not in ("STAGE", "INTERACTIVE_SCENE"))
        narr_counts_as_motion = False
        run, longest, t = 0.0, 0.0, 0.0
        while t < solo:
            active = has_custom_hook or cam_counts_as_motion or narr_counts_as_motion or any(a0 <= t <= a1 for a0, a1, _ in anim_windows) or any(
                f0 <= t <= f1 for f0, f1 in formation_windows) or any(
                f.get("start", 0) <= t <= f.get("end", dur) for f in fx) or any(
                float(c.get("at", 0.0)) <= t <= float(c.get("at", 0.0)) + float(c.get("dur", 1)) + float(c.get("hold", 2)) for c in charts)
            run = 0.0 if active else run + 0.25
            longest = max(longest, run)
            t += 0.25
        if longest > 2.0:
            err(sid, f"frozen frame: {longest:.1f}s with no actor motion/FX (max 2s)")

        if fmt == "A" and solo > 1.2 + 1e-6:
            beat_windows = []
            beat_points = []
            if present:
                beat_windows.append((0.0, solo))
            for a in actors:
                cls_b = a.get("class")
                if cls_b in ("FORMATION_ENTER", "FORMATION_DROP"):
                    eat_b = float(a.get("enter_at", 0.0))
                    edur_b = float(a.get("drop_dur", a.get("enter_dur", 0.35)))
                    beat_windows.append((eat_b, eat_b + edur_b + 0.35))
                elif cls_b in ("PATH_MOVE", "STEP_WALK", "SPRITE_SHEET_4"):
                    if "t0" in a and "t1" in a:
                        beat_windows.append((float(a["t0"]), float(a["t1"])))
                    elif cls_b == "SPRITE_SHEET_4":
                        beat_windows.append((0.0, dur))
                elif cls_b == "DISINTEGRATE":
                    beat_windows.append((float(a.get("start_at", 0.0)), min(dur, disint_end(a))))
                elif cls_b == "PROP_REACT":
                    trig_b = float(a.get("trigger_at", a.get("enter_at", 0.0)))
                    beat_windows.append((trig_b, min(dur, trig_b + 0.8)))
                elif cls_b == "KEYFRAME_TRACK":
                    kt_s = sorted(a.get("keys") or [], key=lambda k: float(k.get("t", 0.0)))
                    for k0, k1 in zip(kt_s[:-1], kt_s[1:]):
                        if any(k0.get(prop) != k1.get(prop) for prop in ("wx", "wy", "scale", "rot", "sx", "sy")):
                            beat_windows.append((float(k0.get("t", 0.0)), float(k1.get("t", 0.0))))
                elif cls_b == "POSE_SEQUENCE":
                    for p in (a.get("poses") or []):
                        beat_points.append(float(p.get("at", 0.0)))
            for f in fx:
                beat_windows.append((float(f.get("start", 0.0)), float(f.get("end", dur))))
            for c in charts:
                c_at = float(c.get("at", 0.0))
                beat_windows.append((c_at, c_at + float(c.get("dur", 1.0))))
            for k0, k1 in zip(keys[:-1], keys[1:]):
                if abs(k1["zoom"] - k0["zoom"]) >= 0.08 or math.hypot(k1["pan"][0] - k0["pan"][0], k1["pan"][1] - k0["pan"][1]) >= 0.04:
                    beat_windows.append((float(k0["t"]), float(k1["t"])))

            dead_run, max_dead, t_chk = 0.0, 0.0, 0.0
            while t_chk <= solo + 1e-6:
                beat_active = any(b0 - 1e-6 <= t_chk <= b1 + 1e-6 for b0, b1 in beat_windows) or any(
                    abs(t_chk - bp_t) <= 0.15 for bp_t in beat_points
                )
                dead_run = 0.0 if beat_active else dead_run + 0.1
                max_dead = max(max_dead, dead_run)
                t_chk += 0.1
            if max_dead > 1.2 + 1e-6:
                err(sid, f"Format A micro-beat velocity violation: {max_dead:.2f}s static/dead window (> 1.2s) without actor trajectory motion, pose swap, viral/comic_fx, or camera punch-in")

        # ---- charts / accent
        spans = []
        for ci_c, c in enumerate(charts):
            if "at" not in c:
                err(sid, f"charts[{ci_c}] missing required 'at'")
                continue
            spans.append((float(c["at"]), float(c["at"]) + float(c.get("dur", 1)) + float(c.get("hold", 2)), "chart"))
            for col in (c.get("color", "#111111"), c.get("accent")):
                if col:
                    color_ok(sid, col, "chart")
        spans.sort()
        for (a0, a1, n1), (b0, b1, n2) in zip(spans[:-1], spans[1:]):
            if b0 < a1:
                err(sid, f"'{n1}' and '{n2}' overlap: one kinetic overlay at a time")
        accents = {hexn(a["accent"]) for a in actors if a.get("accent")}
        accents |= {hexn(c["accent"]) for c in charts if c.get("accent")} | {hexn(f["color"]) for f in fx if f.get("color")}
        for sub in all_subs:
            sub_mid = 0.5 * (sub["start"] + sub["end"])
            if (sub.get("highlight_words") or sub.get("accent_word")) and (w["vstart"] <= sub_mid <= w["vend"]):
                sub_acc = sub.get("accent") or s.get("mood_accent")
                if sub_acc:
                    accents.add(hexn(sub_acc))
                else:
                    accents.add("#C62828")
        accents -= NEUTRAL
        if len(accents) > 1:
            err(sid, f"{len(accents)} mood accent colors on screen ({sorted(accents)}): one at a time")
        if narr.get("mood_fx") and narr["mood_fx"] not in sprites:
            err(sid, "mood_fx sprite not registered")

    # ---- cast consistency lock
    for aid_untagged, sc_set in untagged_char_scenes.items():
        if len(sc_set) >= 2:
            err("meta", f"recurring story character '{aid_untagged}' appears in {sorted(sc_set)} without 'character_id' lock")

    # ---- plate and prop reuse caps
    plate_scenes = collections.defaultdict(list)
    for idx, s in enumerate(scenes):
        pid = s.get("plate")
        if isinstance(pid, str) and pid:
            plate_scenes[pid].append((idx, s["id"]))

    max_plate_uses = 1
    # Check 3-second same-camera-angle hold rule across consecutive scenes (using normalized camera pan/zoom)
    angle_run_s = 0.0
    prev_cam_sig = None
    for s, w in zip(scenes, W_):
        dur_s = float(w["vend"] - w["vstart"])
        ck = normalize_camera(s.get("camera"), dur_s)
        z0, p0 = float(ck[0]["zoom"]), ck[0]["pan"]
        z1, p1 = float(ck[-1]["zoom"]), ck[-1]["pan"]
        _p_angle = (plates.get(s.get("plate")) or {}).get("camera_angle") if isinstance(s.get("plate"), str) else None
        cam_changed_inside = (abs(z1 - z0) >= 0.35) or (math.hypot(p1[0] - p0[0], p1[1] - p0[1]) >= 0.18)
        cam_sig = (s.get("plate"), _p_angle, round(z0 * 2.5) / 2.5)
        if cam_sig == prev_cam_sig and not cam_changed_inside:
            angle_run_s += dur_s
            if angle_run_s > 3.0 + 1e-6:
                err(s["id"], f"same camera angle held for {angle_run_s:.2f}s (> 3.0s max — change camera angle, zoom >= 0.12, or reframe)")
        else:
            prev_cam_sig = cam_sig
            angle_run_s = dur_s if not cam_changed_inside else 0.0
    hero_plates_used = [pid for pid in plate_scenes if bool((plates.get(pid) or {}).get("hero_plate"))]
    if fmt == "A" and len(hero_plates_used) > 1:
        err("meta", f"{len(hero_plates_used)} plates marked hero_plate=true ({hero_plates_used}); max 1 hero_plate allowed in Format A")
    for pid, occs in plate_scenes.items():
        is_hero_plate = bool((plates.get(pid) or {}).get("hero_plate"))
        if not is_hero_plate and len(occs) > max_plate_uses:
            err("meta", f"plate '{pid}' spammed across {len(occs)} scenes (max {max_plate_uses} for Format {fmt}; mark hero_plate=true only for main topic setting)")
        elif is_hero_plate and fmt == "A" and len(occs) > 2:
            err("meta", f"hero_plate '{pid}' spammed across {len(occs)} scenes (max 2 in Format A — vary angles/plates instead of recycling the same background)")
        for (i1, sid1), (i2, sid2) in zip(occs[:-1], occs[1:]):
            if i2 == i1 + 1:
                s2 = scenes[i2]
                ck2 = normalize_camera(s2.get("camera"), max(0.1, float(s2.get("end", 1.0)) - float(s2.get("start", 0.0))))
                has_cam_move2 = abs(ck2[-1]["zoom"] - ck2[0]["zoom"]) >= 0.10 or math.hypot(ck2[-1]["pan"][0] - ck2[0]["pan"][0], ck2[-1]["pan"][1] - ck2[0]["pan"][1]) >= 0.05
                if not s2.get("plate_fx") and not has_cam_move2:
                    warn(sid2, f"plate '{pid}' reused back-to-back from {sid1} without plate_fx (blur/tint) or camera reframe")

    prop_times = collections.defaultdict(list)
    for idx, (s, w) in enumerate(zip(scenes, W_)):
        seen_in_scene = set()
        for a in s.get("actors", []):
            cls = a.get("class")
            if cls == "DISINTEGRATE" or a.get("character_id") or a.get("hero_prop") or a.get("is_main_topic"):
                continue
            actor_refs = []
            if a.get("sprite"):
                actor_refs.append(a["sprite"])
            if cls == "POSE_SEQUENCE":
                actor_refs.extend(p.get("sprite") for p in (a.get("poses") or []) if p.get("sprite"))
            elif cls == "STEP_WALK":
                actor_refs.extend(wsp for wsp in (a.get("walk_sprites") or []) if wsp)
            for sp_id in actor_refs:
                if sp_id and sp_id not in seen_in_scene and sprites.get(sp_id, {}).get("type") not in ("narrator_pose", "mouth_set", "fx_overlay", "story_stickman", "stickman"):
                    seen_in_scene.add(sp_id)
                    prop_times[sp_id].append((idx, s["id"], w["vstart"]))
    for sp_id, uses in prop_times.items():
        if fmt == "A" and len(uses) > 1:
            err("meta", f"filler prop/pic '{sp_id}' repeated across {len(uses)} scenes in Format A Short (only main topic, character_id, or hero_prop=true may repeat)")
        for (i1, s1, t1), (i2, s2, t2) in zip(uses[:-1], uses[1:]):
            if i2 == i1 + 1:
                err(s2, f"prop/gag '{sp_id}' spammed in consecutive scenes ({s1} -> {s2})")
            elif fmt in ("B", "C") and (t2 - t1) < 60.0 and len(uses) > 2:
                err(s2, f"prop/gag '{sp_id}' reused after only {t2 - t1:.0f}s (need >= 60s cooldown for callbacks in Format {fmt})")

    # ---- Photo 3 #1: Fake 2D/3D text box restraint (hard ERROR > 1 on Format A)
    total_cards = sum(len(s.get("cards") or []) for s in scenes)
    if fmt == "A" and total_cards > 1:
        err("meta", f"Format A Short uses {total_cards} overlay cards[] (max 1; fake 2D/3D text boxes are banned except for the single most important beat)")
    elif fmt in ("B", "C") and total_cards > max(1, int(runtime / 45.0)):
        warn("meta", f"Format {fmt} uses {total_cards} overlay cards[] (keep <= 1 per 45s; avoid text-box spam)")

    # ---- Photo 3 #7: Smooth transitions enforcement across ALL formats (prevent 100% jittery bare cuts)
    if len(scenes) >= 6:
        smooth_cnt = sum(1 for s in scenes[:-1] if (s.get("transition_out") or {}).get("type", "cut") in SMOOTH_TRANSITIONS)
        smooth_ratio = smooth_cnt / max(len(scenes) - 1, 1)
        if smooth_ratio < 0.25:
            err("meta", f"only {smooth_cnt}/{len(scenes) - 1} ({smooth_ratio:.0%}) transitions are smooth (need >= 25% across all formats using zoom_in/zoom_out/whip_pan/whip_blur/flash_cut/paper_rip/blur_cut)")

    # ---- Photo 4: Shock gag / viral FX (min + max readability cap) + multi-voice sync + hero_prop/body spam caps
    if runtime >= 8.0:
        shock_fx_cnt = sum(1 for s in scenes for f in (s.get("fx") or []) if f.get("kind") in SHOCK_FX_KINDS)
        if shock_fx_cnt == 0:
            err("meta", f"Format {fmt} has 0 viral/shock FX (add >= 1 procedural/shock FX beat)")
        speaking_cnt = sum(1 for s in scenes for a in (s.get("actors") or []) if a.get("speaking") or a.get("speaking_windows"))
        if speaking_cnt == 0:
            err("meta", f"Format {fmt} has 0 speaking character actors (set speaking=true or speaking_windows on character heads for mandatory multi-voice TTS cuts)")
    # Heavy full-screen FX readability cap (never turn the whole video into sensory noise)
    _HEAVY_FS_FX = {"speed_lines", "earthquake", "paparazzi_flash"}
    _heavy_scenes = 0
    for s in scenes:
        _hcnt = sum(1 for f in (s.get("fx") or []) if f.get("kind") in _HEAVY_FS_FX)
        if _hcnt > 2:
            err(s["id"], f"{_hcnt} heavy full-screen FX stacked in one scene (max 2 for readability)")
        if _hcnt > 0:
            _heavy_scenes += 1
    if len(scenes) >= 4 and (_heavy_scenes / len(scenes)) > 0.45:
        err("meta", f"heavy full-screen FX (speed_lines/earthquake/paparazzi_flash) used in {_heavy_scenes}/{len(scenes)} scenes (max 45% so shots stay readable)")
    # Cap hero_prop & identical body sprite reuse so same cutouts are never recycled nonstop
    _hero_prop_uses = collections.defaultdict(int)
    _body_runs = collections.defaultdict(int)
    _prev_bodies = set()
    for s in scenes:
        _cur_bodies = set()
        for a in (s.get("actors") or []):
            sp_id = a.get("sprite")
            if not sp_id:
                continue
            if a.get("hero_prop"):
                _hero_prop_uses[sp_id] += 1
            if a.get("character_id") and a.get("role") == "character":
                _cur_bodies.add(sp_id)
        for b in _cur_bodies:
            _body_runs[b] = (_body_runs[b] + 1) if b in _prev_bodies else 1
            if _body_runs[b] > 2:
                err(s["id"], f"identical character body cutout '{b}' repeated {_body_runs[b]} scenes in a row (max 2 consecutive; vary pose/angle)")
        _prev_bodies = _cur_bodies
    _max_hero_prop = 2 if runtime <= 15.0 else 3
    for sp_id, cnt in _hero_prop_uses.items():
        if fmt == "A" and cnt > _max_hero_prop:
            err("meta", f"hero_prop '{sp_id}' spammed across {cnt} scenes (max {_max_hero_prop} for Format A)")
    # Prop-vs-character_head collision check (prevent props piling onto faces)
    for s in scenes:
        _heads = [a for a in (s.get("actors") or []) if a.get("role") == "character_head"]
        _props = [a for a in (s.get("actors") or []) if a.get("role") == "prop" and not a.get("attach_to")]
        for h in _heads:
            _hsp = sprites.get(h.get("sprite") or "", {})
            _hwh = float(h.get("world_h") or _hsp.get("world_h") or 0.16)
            # Approximate head position from parent body if attached
            _hx, _hy = float(h.get("wx", 0.5)), float(h.get("wy", 0.45))
            _att = h.get("attach_to")
            if isinstance(_att, dict) and _att.get("id"):
                _par = next((x for x in (s.get("actors") or []) if x.get("id") == _att["id"]), None)
                if _par:
                    _psp = sprites.get(_par.get("sprite") or "", {})
                    _pwh = float(_par.get("world_h") or _psp.get("world_h") or 0.45)
                    _hx = float(_par.get("wx", 0.5))
                    _hy = float(_par.get("wy", 0.95)) - _pwh
            _hbox = (_hx - _hwh * 0.45, _hy - _hwh, _hx + _hwh * 0.45, _hy)
            for p in _props:
                _psp = sprites.get(p.get("sprite") or "", {})
                _pwh = float(p.get("world_h") or _psp.get("world_h") or 0.20)
                _pts = []
                if p.get("class") == "PATH_MOVE" and p.get("p0") and p.get("p1"):
                    p0, p1 = p["p0"], p["p1"]
                    _pts = [((p0[0] + p1[0]) * 0.5, (p0[1] + p1[1]) * 0.5)]
                else:
                    _pts = [(float(p.get("wx", 0.5)), float(p.get("wy", 0.5)))]
                for _px, _py in _pts:
                    _pbox = (_px - _pwh * 0.45, _py - _pwh * 0.45, _px + _pwh * 0.45, _py + _pwh * 0.45)
                    if _overlap_frac(_pbox, _hbox) > 0.35:
                        err(s["id"], f"prop '{p.get('id')}' collides with character head '{h.get('id')}' (>35% overlap — move prop path clear of face)")
    if not meta.get("topic_research_verified"):
        warn("meta", "meta.topic_research_verified is not set (run youtube_research.py 3-keyword saturation check before rendering)")

    # ---- Photo 3: 25% / 50% / 75% rapid-burst pacing curve check
    if runtime >= 20.0:
        for pct in (0.25, 0.50, 0.75):
            target_t = runtime * pct
            near_burst = any(
                (w["vstart"] <= target_t + 1.5 and w["vend"] >= target_t - 1.5) and (w["trans_start"] - w["vstart"]) <= 1.55 + 1e-6
                for w in W_
            )
            if not near_burst:
                (err if fmt == "A" else warn)("meta", f"no <= 1.5s rapid-burst scene near {int(pct * 100)}% mark ({target_t:.1f}s); add 1.5s bursts for 2-3s at 25%, 50%, 75%")

    # ---- Photo 3 #3: Prop density check (flag bare/empty videos)
    stage_scenes = [s for s in scenes if (s.get("visual_mode") or "STAGE") in ("STAGE", "INTERACTIVE_SCENE")]
    if len(stage_scenes) >= 4:
        sparse_cnt = sum(1 for s in stage_scenes if len(s.get("actors") or []) <= 1 and not (s.get("fx") or []))
        if sparse_cnt / len(stage_scenes) > 0.50:
            (err if fmt == "A" else warn)("meta", f"{sparse_cnt}/{len(stage_scenes)} stage scenes have <= 1 actor/prop and no FX (add relatable animated props so video does not look empty)")

    # ---- unified subtitles[] validation
    normal_frac = 0.050 if portrait else 0.048
    default_y = 0.74 if portrait else 0.87
    if not all_subs and runtime > 2.0:
        err("subtitles", f"no subtitles[] cues found for {runtime:.1f}s video")
    elif all_subs:
        tail_s = float(meta.get("tail_s", 0.20 if fmt == "A" else 0.0))
        spoken_end = max(0.0, float(runtime) - tail_s)
        last_sub_end = max(float(sub["end"]) for sub in all_subs)
        tail_gap = spoken_end - last_sub_end
        if tail_gap > 1.5:
            err(
                "subtitles",
                f"subtitles end early at {last_sub_end:.2f}s ({tail_gap:.2f}s uncaptioned before spoken end {spoken_end:.2f}s / runtime {runtime:.2f}s)",
            )
        first_sub_start = min(float(sub["start"]) for sub in all_subs)
        if first_sub_start > 2.5:
            warn("subtitles", f"first subtitle starts late at {first_sub_start:.2f}s (expected near 0.0s)")

    for prev_sub, curr_sub in zip(all_subs[:-1], all_subs[1:]):
        if prev_sub["end"] > curr_sub["start"] + 0.02:
            err(
                curr_sub.get("scene_id", "subtitles"),
                f"subtitles overlap: '{prev_sub.get('text', '')}' ({prev_sub['start']:.2f}..{prev_sub['end']:.2f}s) overlaps '{curr_sub.get('text', '')}' ({curr_sub['start']:.2f}..{curr_sub['end']:.2f}s)",
            )
        gap_s = float(curr_sub["start"]) - float(prev_sub["end"])
        if gap_s > 2.0:
            err(
                curr_sub.get("scene_id", "subtitles"),
                f"subtitle gap of {gap_s:.2f}s between {prev_sub['end']:.2f}s and {curr_sub['start']:.2f}s (max 2.0s; missing captions for spoken audio)",
            )

    for sub in all_subs:
        st_txt = sub.get("text", "").strip()
        if not st_txt:
            err("subtitles", "empty subtitle text")
            continue
        sub_id = sub.get("scene_id", "subtitles")
        style = sub.get("style") or "normal"
        if style != "normal":
            err(sub_id, f"subtitle '{st_txt}' uses forbidden style '{style}' (only 'normal' with inline highlight_words is allowed)")
            continue
        size_frac = sub.get("size_frac", normal_frac)
        if portrait and size_frac > 0.062:
            err(sub_id, f"subtitle '{st_txt}' size_frac={size_frac:.3f} exceeds 0.062 max on 9:16 Shorts")
        px_sub = max(12, int(round(Hpx * size_frac)))
        cx_s, cy_s = sub.get("pos") or [0.5, sub.get("y", default_y)]
        if portrait and not 0.10 <= cy_s <= 0.82:
            warn(sub_id, f"subtitle '{st_txt}' y={cy_s:.2f} sits outside Shorts safe zone (0.10..0.82)")
        if not sub.get("words"):
            err(sub_id, f"subtitle '{st_txt}' omits required non-empty words[] (frame-locked word highlighting requires words[] from words.json)")
        if sub.get("accent"):
            color_ok(sub_id, sub["accent"], "subtitle accent")
        simg = render_text(
            st_txt,
            sub.get("font") or fallback_font,
            px_sub,
            color=sub.get("color") or (255, 255, 255, 255),
            accent_word=sub.get("accent_word"),
            accent=sub.get("accent") or "#C62828",
            chip=hex2rgb(sub["chip"]) + (225,) if isinstance(sub.get("chip"), str) else sub.get("chip"),
            highlight_words=sub.get("highlight_words"),
            stroke_fill=(16, 16, 16, 255),
            stroke_width=max(4, int(px_sub * 0.16)),
            highlight_scale=1.10,
        )
        sh_s, sw_s = simg.shape[:2]
        sw_pop, sh_pop = sw_s * 1.05, sh_s * 1.05
        x0_s, x1_s = cx_s * Wpx - sw_pop / 2.0, cx_s * Wpx + sw_pop / 2.0
        y0_s, y1_s = cy_s * Hpx - sh_pop / 2.0, cy_s * Hpx + sh_pop / 2.0
        if x0_s < 0 or x1_s > Wpx:
            err(sub_id, f"subtitle '{st_txt}' overflows horizontal edges at 1.05x pop (x={x0_s:.0f}..{x1_s:.0f}, width={Wpx})")
        if y0_s < 0 or y1_s > Hpx:
            err(sub_id, f"subtitle '{st_txt}' overflows vertical edges at 1.05x pop (y={y0_s:.0f}..{y1_s:.0f}, height={Hpx})")

    if total_formation_actors > 0:
        drop_ratio = drop_in_actors / float(total_formation_actors)
        if drop_ratio > 0.40:
            warn("meta", f"formation uses 'drop_in' for {drop_ratio:.0%} of formation actors ({drop_in_actors}/{total_formation_actors}, max 40%): mix rise_up, paper_unfold, slide_in, pop_scale")

    has_full_art = any(s.get("visual_mode") == "FULL_ART" for s in scenes)
    nonnarr = {u for u in used_sprites if sprites.get(u, {}).get("type") not in ("narrator_pose", "mouth_set", "fx_overlay")}
    total = max(sum(mode_time.values()), 1e-6)
    share = {k: v / total for k, v in mode_time.items()}
    if share["disintegration"] > 0.11:
        err("meta", f"disintegration is {share['disintegration']:.0%} of runtime (max 10%)")
    pres = narr_total / total
    if narr_scene_count > 0 or pres > 0.0:
        err("meta", f"Format {fmt} has {narr_scene_count} stickman narrator scene(s) (strictly 0 stickman narrator scenes allowed across ALL formats A/B/C)")
    stats = {"mode_share": {k: round(v, 3) for k, v in share.items()}, "narrator_presence": round(pres, 3),
             "unique_sprites": len(nonnarr), "scenes": len(scenes),
             "drop_in_share": round(drop_in_actors / max(total_formation_actors, 1), 3),
             "has_full_art": has_full_art}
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
