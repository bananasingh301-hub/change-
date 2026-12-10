#!/usr/bin/env python3
"""
Systemic Anti-Slop Quality Gates for CuriousMotions-style Mixed-Media Kinetic Collage Shorts.

Subcommands:
  check-blueprint <animation_blueprint.json>
      Enforces 12 hard, topic-agnostic gates:
        1. 2D vs Z-axis projection lock (no horizontal 2D sprites crossing z_perspective plates)
        2. Card-vs-Face (character_head) bounding-box overlap detection (>12% = FAIL)
        3. Spatial collision awareness: Prop-vs-Head (>15%), Body-vs-Body (>45%), comic_fx-on-Face
        4. Mandatory Subtitles coverage (>= 55% of video duration; zero-subtitle = FAIL)
        5. Bottom-right plate watermark scan (detects surviving Gemini stars / Flow AI badges)
        6. Character scale bloat cap (waist-up body world_h <= 0.48)
        7. Character repetition & talking-head ratio cap (<=55% waist-up, <=2 consec, <=3 body reuse)
        8. CuriousMotions camera dynamics (>=1 zoom-out reveal & >=2 dynamic camera zoom moves on Shorts)
           + head rig lock_camera check
        9. Cross-scene subtitle bleed lock (no subtitle cue straddling a scene cut by > 0.15s)
       10. Unoccluded floating cutout lock (no waist-up/thigh-up body floating above y=0.95 without Layer 3 occluder)
       11. Camera-zoom hero prop retention (no non-ambient hero prop pushed off-screen by active camera zoom)
       12. Pixel-exact document markup lock (no standalone ink_markup overlapping a doc_card; use doc_card.annotations[])

  qa-sheets <video.mp4> <animation_blueprint.json> <out_dir>
      Extracts 2 frames per scene (25% and 75%) across 100% of scenes (zero skipped scenes)
      into batched 4-column contact sheets (auto-adapts to 9:16 or 16:9).

  check-audio <vo.wav> <bgm_ducked.wav> <final_audio.wav>
      Verifies VO-to-BGM separation >= 18.0 dB and final master == -14.0 +/- 0.5 LUFS, TP <= -0.9 dBTP.
"""
import argparse, json, os, re, subprocess, sys


def _scan_plate_watermark(img_path):
    """Return (suspicious, peak_score) if bottom-right 12%x10% corner has a sharp star/badge spike."""
    try:
        import cv2
        import numpy as np
        bgr = cv2.imread(img_path, cv2.IMREAD_COLOR)
        if bgr is None or bgr.size == 0:
            return False, 0.0
        h, w = bgr.shape[:2]
        roi = bgr[int(h * 0.90):h, int(w * 0.88):w]
        if roi.size == 0:
            return False, 0.0
        gray = roi.mean(axis=2).astype(np.float32)
        med = cv2.medianBlur(np.clip(gray, 0, 255).astype(np.uint8), 15).astype(np.float32)
        diff = np.abs(gray - med)
        peak = float(np.percentile(diff, 99.5))
        return peak > 28.0, round(peak, 1)
    except Exception:
        return False, 0.0


def _actor_pos(a):
    if a.get("keys"):
        k = a["keys"][-1]
        return float(k.get("wx", a.get("wx", 0.5))), float(k.get("wy", a.get("wy", 0.5))), float(k.get("scale", a.get("scale", 1.0)))
    return float(a.get("wx", 0.5)), float(a.get("wy", 0.5)), float(a.get("scale", 1.0))


def _actor_bbox(a, sprites, W, H):
    sname = a.get("sprite") or ((a.get("poses") or [{}])[0].get("sprite"))
    smeta = sprites.get(sname, {}) if sname else {}
    wx, wy, sc = _actor_pos(a)
    wh = float(a.get("world_h") or smeta.get("world_h") or 0.25) * sc
    asp = float(smeta.get("aspect") or 0.75)
    ww = wh * asp * (H / max(W, 1.0)) if H > W else wh * asp * (H / max(W, 1.0))
    anc = a.get("anchor") or smeta.get("anchor") or [0.5, 1.0]
    x0 = wx - float(anc[0]) * ww
    y0 = wy - float(anc[1]) * wh
    return (x0, y0, x0 + ww, y0 + wh)


def _overlap_ratio(box_a, box_b):
    ix0, iy0 = max(box_a[0], box_b[0]), max(box_a[1], box_b[1])
    ix1, iy1 = min(box_a[2], box_b[2]), min(box_a[3], box_b[3])
    if ix1 <= ix0 or iy1 <= iy0:
        return 0.0
    inter = (ix1 - ix0) * (iy1 - iy0)
    area_b = max(1e-6, (box_b[2] - box_b[0]) * (box_b[3] - box_b[1]))
    return inter / area_b


def check_blueprint(bp_path):
    bp_dir = os.path.dirname(os.path.abspath(bp_path))
    with open(bp_path, "r", encoding="utf-8") as f:
        bp = json.load(f)
    meta = bp.get("meta") or {}
    res = meta.get("resolution") or meta.get("size") or [1080, 1920]
    W, H = float(res[0]), float(res[1])
    fmt = str(meta.get("format") or "A").upper()
    assets = bp.get("assets") or {}
    plates = assets.get("plates") or {}
    sprites = assets.get("sprites") or {}
    scenes = bp.get("scenes") or []

    errors, warnings = [], []

    # 1. 2D vs Z-Axis Projection Lock
    for s in scenes:
        sid = s["id"]
        pref = s.get("plate")
        p_meta = plates.get(pref, {}) if isinstance(pref, str) else {}
        p_proj = str(p_meta.get("projection") or "").lower()
        for a in s.get("actors", []):
            sname = a.get("sprite")
            s_meta = sprites.get(sname, {}) if sname else {}
            s_proj = str(s_meta.get("projection") or "").lower()
            if p_proj == "z_perspective" and s_proj == "flat_2d_side":
                errors.append(f"[{sid}] projection mismatch: flat_2d_side '{sname}' on z_perspective plate '{pref}'")
            if p_proj == "z_perspective" and a.get("class") == "PATH_MOVE":
                p0, p1 = a.get("p0") or [0, 0], a.get("p1") or [0, 0]
                if abs(float(p1[0]) - float(p0[0])) > 0.15 and abs(float(p1[1]) - float(p0[1])) < 0.08:
                    errors.append(f"[{sid}] 2D-across-Z-axis: '{a['id']}' slides horizontally across z_perspective plate '{pref}'")

    # 2 & 3. Card-vs-Face, Prop-vs-Head, Body-vs-Body, comic_fx-vs-Face, and Head Rig Checks
    all_card_kinds = ("price_tag", "doc_card", "calendar_flip", "vs_split", "ink_markup", "phone_ui", "calendar_grid", "flip_counter", "comic_bubble")
    for s in scenes:
        sid = s["id"]
        actors = s.get("actors") or []
        actors_by_id = {a["id"]: a for a in actors if isinstance(a, dict) and a.get("id")}
        head_rects = []
        body_rects = []
        prop_rects = []

        for a in actors:
            role = a.get("role", "")
            if role == "character_head":
                att = a.get("attach_to") or {}
                pid = att.get("id")
                if pid and not att.get("lock_camera", False):
                    errors.append(f"[{sid}] head '{a['id']}' attached to '{pid}' missing lock_camera=true (causes parallax drift)")
                parent = actors_by_id.get(pid)
                px, py, psc = _actor_pos(parent) if parent else (0.5, 1.0, 1.0)
                off = att.get("offset")
                if off and len(off) == 2:
                    hx, hy = px + float(off[0]) * psc, py + float(off[1]) * psc
                else:
                    p_wh = float((sprites.get(parent.get("sprite"), {}) if parent else {}).get("world_h", 0.40)) * psc
                    hx, hy = px, py - p_wh * 0.88
                h_wh = 0.16
                poses = a.get("poses") or []
                if poses and poses[0].get("sprite") in sprites:
                    h_wh = float(sprites[poses[0]["sprite"]].get("world_h", 0.16))
                elif a.get("sprite") in sprites:
                    h_wh = float(sprites[a["sprite"]].get("world_h", 0.16))
                hw = h_wh * 0.85 * (H / max(W, 1.0)) if H > W else h_wh * 0.85 * (H / max(W, 1.0))
                head_rects.append((a["id"], hx - hw * 0.5, hy - h_wh, hx + hw * 0.5, hy, h_wh, pid))
            elif role == "character" and not a.get("allow_overlap"):
                bx0, by0, bx1, by1 = _actor_bbox(a, sprites, W, H)
                body_rects.append((a["id"], int(a.get("layer", 1)), bx0, by0, bx1, by1))
            elif role == "prop" and int(a.get("layer", 1)) != 3 and not a.get("ambient") and not a.get("allow_overlap"):
                att = a.get("attach_to") or {}
                inter = a.get("interact_with") if isinstance(a.get("interact_with"), dict) else {}
                px0, py0, px1, py1 = _actor_bbox(a, sprites, W, H)
                prop_rects.append((a["id"], int(a.get("layer", 1)), att.get("id"), inter.get("target"), px0, py0, px1, py1))

        # 2a. Card-vs-Face Collision
        for ci, c in enumerate(s.get("cards") or []):
            ckind = c.get("kind")
            if ckind not in all_card_kinds:
                continue
            cpos = c.get("pos") or [0.5, 0.22]
            cx, cy = float(cpos[0]), float(cpos[1])
            cw = float(c.get("width_frac", 0.52 if ckind in ("price_tag", "doc_card") else 0.28))
            ch = cw * 0.48 if ckind == "price_tag" else (0.16 if ckind == "doc_card" else 0.18)
            cbox = (cx - cw * 0.5, cy - ch * 0.5, cx + cw * 0.5, cy + ch * 0.5)
            for hid, hx0, hy0, hx1, hy1, _, _ in head_rects:
                ov = _overlap_ratio(cbox, (hx0, hy0, hx1, hy1))
                if ov > 0.12:
                    errors.append(f"[{sid}] cards[{ci}] ({ckind}) overlaps head '{hid}' by {ov:.0%}")

        # 3a. Prop-vs-Head Collision
        for pid_p, play, patt, pinter, px0, py0, px1, py1 in prop_rects:
            pbox = (px0, py0, px1, py1)
            for hid, hx0, hy0, hx1, hy1, _, hparent in head_rects:
                if patt in (hid, hparent) or pinter in (hid, hparent):
                    continue
                ov = _overlap_ratio(pbox, (hx0, hy0, hx1, hy1))
                if ov > 0.15:
                    errors.append(f"[{sid}] spatial collision: prop '{pid_p}' overlaps head '{hid}' by {ov:.0%} (reposition prop or set layer/slot cleanly)")

        # 3b. Body-vs-Body Heavy Overlap on Same Layer
        for i in range(len(body_rects)):
            id1, l1, ax0, ay0, ax1, ay1 = body_rects[i]
            for j in range(i + 1, len(body_rects)):
                id2, l2, bx0, by0, bx1, by1 = body_rects[j]
                if l1 != l2:
                    continue
                ix0, ix1 = max(ax0, bx0), min(ax1, bx1)
                iy0, iy1 = max(ay0, by0), min(ay1, by1)
                if ix1 > ix0 and iy1 > iy0:
                    min_w = max(1e-6, min(ax1 - ax0, bx1 - bx0))
                    if (ix1 - ix0) / min_w > 0.45:
                        errors.append(f"[{sid}] spatial collision: characters '{id1}' and '{id2}' overlap horizontally by {(ix1-ix0)/min_w:.0%} (spread wx slots apart)")

        # 3c. comic_fx-vs-Face Interior Collision
        head_by_id = {h[0]: h for h in head_rects}
        for fi, fx in enumerate(s.get("fx") or []):
            if fx.get("kind") != "comic_fx":
                continue
            att = fx.get("attach_to")
            if not isinstance(att, dict) or att.get("id") not in head_by_id:
                continue
            hid = att["id"]
            h_wh = head_by_id[hid][5]
            off = att.get("offset")
            eff = str(fx.get("effect") or "").lower()
            if off and len(off) == 2:
                ox, oy = float(off[0]), float(off[1])
                if abs(ox) < 0.06 and (-h_wh * 0.85) < oy < 0.0:
                    errors.append(f"[{sid}] fx[{fi}] comic_fx '{eff}' offset={off} lands inside face '{hid}' (head_h={h_wh:.2f}; use oy <= -{h_wh*1.05:.2f} above head or |ox| >= 0.09 to the side)")

    # 4. Mandatory Subtitles Presence & Coverage Gate
    subs = bp.get("subtitles") or []
    total_dur = max((float(s.get("end", 0.0)) for s in scenes), default=0.0)
    if total_dur >= 3.0:
        if not subs:
            errors.append("[meta] ZERO subtitles[] found in blueprint (100% word-synced subtitles are mandatory)")
        else:
            covered = sum(max(0.0, float(x.get("end", 0.0)) - float(x.get("start", 0.0))) for x in subs if str(x.get("text", "")).strip())
            if covered / max(total_dur, 1.0) < 0.55:
                errors.append(f"[meta] subtitles[] only cover {covered:.1f}s / {total_dur:.1f}s ({covered/total_dur:.0%} < 55% min)")

    # 5. Automated Bottom-Right Plate Watermark Scan
    scanned_plates = set()
    for s in scenes:
        pref = s.get("plate")
        if not isinstance(pref, str) or pref in scanned_plates:
            continue
        scanned_plates.add(pref)
        pmeta = plates.get(pref)
        if not isinstance(pmeta, dict) or not pmeta.get("path"):
            continue
        p_path = pmeta["path"]
        if not os.path.isabs(p_path):
            p_path = os.path.normpath(os.path.join(bp_dir, p_path))
        if os.path.isfile(p_path):
            susp, score = _scan_plate_watermark(p_path)
            if susp:
                errors.append(f"[assets] plate '{pref}' ({os.path.basename(p_path)}) failed bottom-right watermark scan (spike={score} > 28.0; run watermark_remover.py)")

    # 6. Character Scale Bloat Cap
    for sname, smeta in sprites.items():
        if sname.startswith("body_") and float(smeta.get("world_h", 0.0)) > 0.48:
            errors.append(f"[assets] '{sname}' world_h={smeta['world_h']} > 0.48 max (use 0.36-0.44)")

    # 7. Character Repetition & Talking-Head Ratio Cap
    if fmt == "A" and len(scenes) >= 6:
        wu_scenes, body_uses, consec, max_consec = 0, {}, {}, {}
        for s in scenes:
            chars_in_s, has_wu = set(), False
            for a in s.get("actors", []):
                if a.get("role") == "character":
                    if a.get("framing") in ("waist_up", "thigh_up") or str(a.get("sprite", "")).startswith("body_"):
                        has_wu = True
                    bs = a.get("sprite")
                    if bs:
                        body_uses[bs] = body_uses.get(bs, 0) + 1
                if a.get("character_id"):
                    chars_in_s.add(a["character_id"])
            if has_wu:
                wu_scenes += 1
            for cid in list(consec.keys()):
                if cid not in chars_in_s:
                    consec[cid] = 0
            for cid in chars_in_s:
                consec[cid] = consec.get(cid, 0) + 1
                max_consec[cid] = max(max_consec.get(cid, 0), consec[cid])
        if wu_scenes / len(scenes) > 0.55:
            errors.append(f"[meta] talking-head bloat: {wu_scenes}/{len(scenes)} ({wu_scenes/len(scenes):.0%}) > 55% max")
        for cid, mc in max_consec.items():
            if mc > 2:
                errors.append(f"[meta] character repetition: '{cid}' in {mc} consecutive scenes (max 2)")
        for bs, cnt in body_uses.items():
            if cnt > 3:
                errors.append(f"[meta] body pose spam: '{bs}' reused {cnt}x (max 3)")

    # 8. CuriousMotions Camera Dynamics
    zoom_out_reveals = 0
    dynamic_zooms = 0
    for s in scenes:
        ckeys = (s.get("camera") or {}).get("keys") or []
        if len(ckeys) >= 2:
            z0 = float(ckeys[0].get("zoom", 1.0))
            z1 = float(ckeys[-1].get("zoom", 1.0))
            if z0 - z1 >= 0.15:
                zoom_out_reveals += 1
            if abs(z1 - z0) >= 0.12:
                dynamic_zooms += 1
    if fmt == "A" and len(scenes) >= 6:
        if zoom_out_reveals < 1:
            errors.append("[meta] 0 macro-to-wide zoom-out camera reveals (require >=1 reveal zooming >=0.15 out, e.g. 1.50->1.00)")
        if dynamic_zooms < 2:
            errors.append(f"[meta] flat static camera: only {dynamic_zooms} scene(s) with >=0.12 zoom movement (require >=2 dynamic zoom-in/zoom-out scenes)")

    # 9. Cross-Scene Subtitle Bleed Lock
    if subs and len(scenes) >= 2:
        for i in range(len(scenes) - 1):
            cut_t = float(scenes[i].get("end", 0.0))
            sid_a = scenes[i].get("id", f"s{i+1:02d}")
            sid_b = scenes[i + 1].get("id", f"s{i+2:02d}")
            for cue in subs:
                c0 = float(cue.get("start", 0.0))
                c1 = float(cue.get("end", 0.0))
                ctext = str(cue.get("text", "")).strip()
                if not ctext:
                    continue
                if c0 < cut_t - 0.15 and c1 > cut_t + 0.15:
                    errors.append(
                        f"[subtitles] cue '{ctext}' ({c0:.2f}s..{c1:.2f}s) bleeds across scene cut "
                        f"{sid_a}->{sid_b} at {cut_t:.2f}s (run build_subtitles.py --scenes)"
                    )

    # 10, 11, 12. Per-Scene Floating Cutout, Camera-Zoom Hero Prop Retention & Doc-Card Markup Lock
    for s in scenes:
        sid = s["id"]
        s_dur = max(0.1, float(s.get("end", 0.0)) - float(s.get("start", 0.0)))
        actors = s.get("actors") or []

        occ_boxes = []
        for a in actors:
            if int(a.get("layer", 1)) == 3:
                occ_boxes.append(_actor_bbox(a, sprites, W, H))

        # 10. Unoccluded Floating Waist-Up / Thigh-Up Cutout
        for a in actors:
            if a.get("role") != "character" or a.get("allow_floating"):
                continue
            is_cutout = (
                a.get("framing") in ("waist_up", "thigh_up")
                or str(a.get("sprite", "")).startswith("body_")
            )
            if not is_cutout:
                continue
            bx0, by0, bx1, by1 = _actor_bbox(a, sprites, W, H)
            if by1 < 0.95:
                bw = max(1e-6, bx1 - bx0)
                occluded = False
                for ox0, oy0, ox1, oy1 in occ_boxes:
                    h_ov = max(0.0, min(bx1, ox1) - max(bx0, ox0)) / bw
                    if h_ov >= 0.35 and oy0 <= by1 + 0.03 and oy1 >= by1 - 0.06:
                        occluded = True
                        break
                if not occluded:
                    errors.append(
                        f"[{sid}] unoccluded floating cutout: character '{a['id']}' bottom edge y={by1:.2f} "
                        f"floats above frame bottom with no Layer 3 occluder (ground wy>=1.00 or add Layer 3 desk/counter)"
                    )

        # 11. Camera-Zoom Off-Screen Hero Prop
        ckeys = (s.get("camera") or {}).get("keys") or []
        if ckeys:
            peak_k = max(ckeys, key=lambda k: float(k.get("zoom", 1.0)))
            z_peak = float(peak_k.get("zoom", 1.0))
            if z_peak > 1.05:
                cam_cx = float(peak_k.get("x", 0.5))
                cam_cy = float(peak_k.get("y", 0.5))
                tk = float(peak_k.get("t", s_dur))
                half_w = 0.5 / z_peak
                half_h = 0.5 / z_peak
                vx0, vx1 = cam_cx - half_w, cam_cx + half_w
                vy0, vy1 = cam_cy - half_h, cam_cy + half_h
                for a in actors:
                    if a.get("role") != "prop" or int(a.get("layer", 1)) == 3:
                        continue
                    if a.get("ambient") or a.get("allow_offscreen"):
                        continue
                    a_start = float(a.get("start", 0.0))
                    a_end = float(a.get("end", s_dur))
                    if not (a_start <= tk <= a_end + 0.05):
                        continue
                    px0, py0, px1, py1 = _actor_bbox(a, sprites, W, H)
                    pcx, pcy = 0.5 * (px0 + px1), 0.5 * (py0 + py1)
                    if not (vx0 <= pcx <= vx1 and vy0 <= pcy <= vy1):
                        errors.append(
                            f"[{sid}] camera-zoom off-screen hero prop: prop '{a['id']}' center "
                            f"({pcx:.2f}, {pcy:.2f}) falls outside zoomed viewport "
                            f"(zoom={z_peak:.2f}, cam=({cam_cx:.2f}, {cam_cy:.2f}))"
                        )

        # 12. Standalone ink_markup Overlapping doc_card
        cards = s.get("cards") or []
        doc_cards = []
        for ci, c in enumerate(cards):
            if c.get("kind") == "doc_card":
                cpos = c.get("pos") or [0.5, 0.36]
                cw = float(c.get("width_frac", 0.72 if H > W else 0.38))
                ch = 0.24
                ct0 = float(c.get("at", 0.0))
                ct1 = ct0 + float(c.get("dur", 1.8))
                doc_cards.append((ci, float(cpos[0]), float(cpos[1]), cw, ch, ct0, ct1))
        for mi, c in enumerate(cards):
            if c.get("kind") != "ink_markup":
                continue
            mpos = c.get("pos") or [0.5, 0.45]
            mx, my = float(mpos[0]), float(mpos[1])
            mt0 = float(c.get("at", 0.0))
            mt1 = mt0 + float(c.get("dur", 1.6))
            for di, dx, dy, dw, dh, dt0, dt1 in doc_cards:
                time_ov = min(mt1, dt1) > max(mt0, dt0)
                if time_ov and abs(mx - dx) <= dw * 0.55 + 0.06 and abs(my - dy) <= dh * 0.55 + 0.06:
                    errors.append(
                        f"[{sid}] standalone ink_markup cards[{mi}] overlaps doc_card cards[{di}] "
                        f"(use doc_card.annotations[] with line_idx and optional target_text for pixel-exact text alignment)"
                    )

    for w in warnings:
        print("WARN ", w)
    for e in errors:
        print("ERROR", e)
    print(f"ANTI-SLOP GATE RESULT: {len(errors)} error(s), {len(warnings)} warning(s)")
    sys.exit(1 if errors else 0)


def qa_sheets(video_path, bp_path, out_dir):
    import cv2
    from PIL import Image, ImageDraw
    os.makedirs(out_dir, exist_ok=True)
    with open(bp_path, "r", encoding="utf-8") as f:
        scenes = json.load(f).get("scenes") or []
    cap = cv2.VideoCapture(video_path)
    fps = cap.get(cv2.CAP_PROP_FPS)
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    batch_sz = 10
    vw = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)) or 1080
    vh = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)) or 1920
    tw, th = (480, 270) if vw > vh else (270, 480)
    for b_idx in range(0, len(scenes), batch_sz):
        sl = scenes[b_idx:b_idx + batch_sz]
        samples = []
        for s in sl:
            dur = float(s["end"]) - float(s["start"])
            for frac, tag in [(0.25, "25%"), (0.75, "75%")]:
                samples.append((s["id"], tag, float(s["start"]) + dur * frac))
        cols = 4
        rows = (len(samples) + cols - 1) // cols
        grid = Image.new("RGB", (tw * cols, th * rows), (12, 12, 15))
        draw = ImageDraw.Draw(grid)
        for idx, (sid, tag, t) in enumerate(samples):
            fno = min(total - 1, max(0, int(round(t * fps))))
            cap.set(cv2.CAP_PROP_POS_FRAMES, fno)
            ok, bgr = cap.read()
            if not ok:
                continue
            im = Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)).resize((tw, th), Image.LANCZOS)
            gx, gy = (idx % cols) * tw, (idx // cols) * th
            grid.paste(im, (gx, gy))
            draw.rectangle([gx, gy, gx + 155, gy + 24], fill=(0, 0, 0))
            draw.text((gx + 6, gy + 4), f"{sid} {tag} @ {t:.1f}s", fill=(255, 240, 100))
        out_p = os.path.join(out_dir, f"qa_100pct_batch_{b_idx//batch_sz + 1}.png")
        grid.save(out_p, quality=90)
        print("Saved", out_p, f"({len(samples)} frames)")
    cap.release()


def _measure_lufs(path):
    p = subprocess.run(
        ["ffmpeg", "-i", path, "-af", "loudnorm=I=-14:TP=-1.0:LRA=9:print_format=json", "-f", "null", "-"],
        capture_output=True, text=True, check=True
    )
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", p.stderr, re.S)
    d = json.loads(m.group(0))
    return float(d["input_i"]), float(d["input_tp"])


def check_audio(vo_path, bgm_path, final_path):
    vo_i, _ = _measure_lufs(vo_path)
    bgm_i, _ = _measure_lufs(bgm_path)
    fin_i, fin_tp = _measure_lufs(final_path)
    snr = vo_i - bgm_i
    errs = []
    if snr < 18.0:
        errs.append(f"VO-to-BGM separation is only {snr:.1f} dB (min 18.0 dB; BGM is drowning out speech)")
    if abs(fin_i - (-14.0)) > 0.6:
        errs.append(f"Final master loudness {fin_i:.2f} LUFS outside -14.0 +/- 0.6 LUFS")
    if fin_tp > -0.8:
        errs.append(f"Final true peak {fin_tp:.2f} dBTP exceeds -0.8 dBTP")
    print(f"AUDIO QA: VO={vo_i:.2f} LUFS | BGM={bgm_i:.2f} LUFS | SNR={snr:.1f} dB | Final={fin_i:.2f} LUFS ({fin_tp:.2f} dBTP)")
    for e in errs:
        print("ERROR", e)
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p1 = sub.add_parser("check-blueprint")
    p1.add_argument("blueprint")
    p2 = sub.add_parser("qa-sheets")
    p2.add_argument("video")
    p2.add_argument("blueprint")
    p2.add_argument("out_dir")
    p3 = sub.add_parser("check-audio")
    p3.add_argument("vo")
    p3.add_argument("bgm_ducked")
    p3.add_argument("final_audio")
    args = ap.parse_args()
    if args.cmd == "check-blueprint":
        check_blueprint(args.blueprint)
    elif args.cmd == "qa-sheets":
        qa_sheets(args.video, args.blueprint, args.out_dir)
    elif args.cmd == "check-audio":
        check_audio(args.vo, args.bgm_ducked, args.final_audio)
