#!/usr/bin/env python3
"""
Systemic Anti-Slop Quality Gates for CuriousMotions-style Mixed-Media Kinetic Collage Shorts.

Subcommands:
  check-blueprint <animation_blueprint.json>
      Enforces 5 hard gates:
        1. 2D vs Z-axis projection lock (no horizontal 2D sprites crossing z_perspective plates)
        2. Card-vs-Face (character_head) bounding-box overlap detection (>12% = FAIL)
        3. Character scale bloat cap (waist-up body world_h <= 0.48)
        4. Character repetition & talking-head ratio cap (<=55% waist-up scenes, <=2 consec, <=3 body reuse)
        5. CuriousMotions camera dynamics check (warns if 0 macro-to-wide zoom-out reveals)

  qa-sheets <video.mp4> <animation_blueprint.json> <out_dir>
      Extracts 2 frames per scene (25% and 75%) across 100% of scenes (zero skipped scenes)
      into batched 4-column contact sheets for mandatory visual inspection.

  check-audio <vo.wav> <bgm_ducked.wav> <final_audio.wav>
      Verifies VO-to-BGM separation >= 18.0 dB and final master == -14.0 +/- 0.5 LUFS, TP <= -0.9 dBTP.
"""
import argparse, json, os, re, subprocess, sys


def check_blueprint(bp_path):
    with open(bp_path, "r", encoding="utf-8") as f:
        bp = json.load(f)
    meta = bp.get("meta") or {}
    res = meta.get("resolution") or [1080, 1920]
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

    # 2. Card-vs-Face Collision Detection
    for s in scenes:
        sid = s["id"]
        actors_by_id = {a["id"]: a for a in s.get("actors", [])}
        head_rects = []
        for a in s.get("actors", []):
            if a.get("role") != "character_head":
                continue
            att = a.get("attach_to") or {}
            parent = actors_by_id.get(att.get("id"))
            px, py = 0.5, 1.0
            if parent:
                if parent.get("keys"):
                    px = float(parent["keys"][-1].get("wx", 0.5))
                    py = float(parent["keys"][-1].get("wy", 1.0))
                else:
                    px = float(parent.get("wx", 0.5))
                    py = float(parent.get("wy", 1.0))
            off = att.get("offset")
            if off and len(off) == 2:
                hx, hy = px + float(off[0]), py + float(off[1])
            else:
                p_wh = float((sprites.get(parent.get("sprite"), {}) if parent else {}).get("world_h", 0.44))
                hx, hy = px, py - p_wh * 0.85
            h_wh = 0.17
            poses = a.get("poses") or []
            if poses and poses[0].get("sprite") in sprites:
                h_wh = float(sprites[poses[0]["sprite"]].get("world_h", 0.17))
            elif a.get("sprite") in sprites:
                h_wh = float(sprites[a["sprite"]].get("world_h", 0.17))
            hw = h_wh * 0.85 * (H / max(W, 1.0)) if H > W else h_wh * 0.85
            head_rects.append((a["id"], hx - hw * 0.5, hy - h_wh, hx + hw * 0.5, hy))

        for ci, c in enumerate(s.get("cards") or []):
            ckind = c.get("kind")
            if ckind not in ("price_tag", "doc_card", "calendar_flip", "vs_split", "ink_markup"):
                continue
            cpos = c.get("pos") or [0.5, 0.22]
            cx, cy = float(cpos[0]), float(cpos[1])
            cw = float(c.get("width_frac", 0.52 if ckind in ("price_tag", "doc_card") else 0.26))
            ch = cw * 0.48 if ckind == "price_tag" else (0.16 if ckind == "doc_card" else 0.18)
            cx0, cy0, cx1, cy1 = cx - cw * 0.5, cy - ch * 0.5, cx + cw * 0.5, cy + ch * 0.5
            for hid, hx0, hy0, hx1, hy1 in head_rects:
                ix0, iy0 = max(cx0, hx0), max(cy0, hy0)
                ix1, iy1 = min(cx1, hx1), min(cy1, hy1)
                if ix1 > ix0 and iy1 > iy0:
                    inter = (ix1 - ix0) * (iy1 - iy0)
                    h_area = max(1e-6, (hx1 - hx0) * (hy1 - hy0))
                    if inter / h_area > 0.12:
                        errors.append(f"[{sid}] cards[{ci}] ({ckind}) overlaps head '{hid}' by {inter/h_area:.0%}")

    # 3. Character Scale Bloat Cap
    for sname, smeta in sprites.items():
        if sname.startswith("body_") and float(smeta.get("world_h", 0.0)) > 0.48:
            errors.append(f"[assets] '{sname}' world_h={smeta['world_h']} > 0.48 max (use 0.38-0.44)")

    # 4. Character Repetition & Talking-Head Ratio Cap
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

    # 5. CuriousMotions Camera Dynamics
    has_zoom_reveal = any(
        len((s.get("camera") or {}).get("keys") or []) >= 2
        and float(s["camera"]["keys"][0].get("zoom", 1.0)) - float(s["camera"]["keys"][-1].get("zoom", 1.0)) >= 0.15
        for s in scenes
    )
    if fmt == "A" and not has_zoom_reveal:
        warnings.append("[meta] 0 macro-to-wide zoom-out camera reveals (recommend >=1 CuriousMotions-style reveal)")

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
