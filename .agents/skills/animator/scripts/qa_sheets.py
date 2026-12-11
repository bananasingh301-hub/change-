#!/usr/bin/env python3
"""qa_sheets.py - Generate 6-frame contact sheet + onion-skin trail, or 4x3 --batch mega-contact-sheets."""
import argparse
import json
import os
import re
import cv2
import numpy as np

ONION_CLASSES = {"PATH_MOVE", "STEP_WALK", "DISINTEGRATE", "KEYFRAME_TRACK"}


def _read_frames(video_path, n_grid=6, n_onion=12, make_onion=True, fracs=None):
    cap = cv2.VideoCapture(video_path)
    try:
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        if total < 2:
            raise ValueError(f"Video too short for QA sheets ({total} frames): {video_path}")

        def read_at(idx):
            target = max(0, min(idx, total - 1))
            cap.set(cv2.CAP_PROP_POS_FRAMES, target)
            ok, frame = cap.read()
            while not ok and target > 0:
                target -= 1
                cap.set(cv2.CAP_PROP_POS_FRAMES, target)
                ok, frame = cap.read()
            if not ok or frame is None:
                raise RuntimeError(f"Failed to read frame {idx} from {video_path}")
            return frame

        if fracs is not None:
            idxs = [int(round(f * (total - 1))) for f in fracs]
        else:
            idxs = np.linspace(0, total - 1, n_grid, dtype=int)
        tiles = []
        for i in idxs:
            f = read_at(int(i)).copy()
            tiles.append((int(i), int(i) / fps, f))

        onion = None
        if make_onion:
            o_idxs = np.linspace(0, total - 1, n_onion, dtype=int)
            acc = None
            for i in o_idxs:
                f = read_at(int(i)).astype(np.float32)
                acc = f if acc is None else (acc + f)
            onion = np.clip(acc / len(o_idxs), 0, 255).astype(np.uint8)
        return tiles, onion
    finally:
        cap.release()


def _stamp_label(img, label):
    cv2.putText(img, label, (12, 32), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 4, cv2.LINE_AA)
    cv2.putText(img, label, (12, 32), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2, cv2.LINE_AA)
    return img


def build_qa_images(video_path, out_prefix, n_grid=6, n_onion=12, make_onion=True):
    """Read a preview MP4 and emit <out_prefix>_contact.png (and optionally <out_prefix>_onion.png)."""
    out_dir = os.path.dirname(out_prefix)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    raw_tiles, onion = _read_frames(video_path, n_grid=n_grid, n_onion=n_onion, make_onion=make_onion)
    tiles = [_stamp_label(f, f"t={ts:.2f}s (f{idx})") for idx, ts, f in raw_tiles]
    row1 = np.hstack(tiles[:3])
    row2 = np.hstack(tiles[3:6])
    cv2.imwrite(f"{out_prefix}_contact.png", np.vstack([row1, row2]))
    if onion is not None:
        cv2.imwrite(f"{out_prefix}_onion.png", onion)


def _scene_id_from_path(path, fallback_idx):
    m = re.search(r"(s\d+[a-z]?)", os.path.basename(path), re.I)
    return m.group(1) if m else f"s{fallback_idx:02d}"


def build_batch_qa(videos, out_prefix, blueprint_path=None):
    """Stitch up to 4 scenes onto a 4x3 mega-contact-sheet PNG (start/mid/end per scene) + selective onions."""
    if not videos:
        raise ValueError("No preview videos provided for --batch")

    onion_scenes = set()
    if blueprint_path and os.path.exists(blueprint_path):
        with open(blueprint_path, "r", encoding="utf-8") as bf:
            bp = json.load(bf)
        for s in bp.get("scenes", []):
            if any(a.get("class") in ONION_CLASSES for a in s.get("actors", [])):
                onion_scenes.add(s["id"].lower())

    out_dir = os.path.dirname(out_prefix)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    # Chunk into groups of 4 scenes -> 4x3 sheets
    chunks = [videos[i:i + 4] for i in range(0, len(videos), 4)]
    created = []
    for c_idx, chunk in enumerate(chunks):
        rows = []
        base_h, base_w = None, None
        for v_idx, vp in enumerate(chunk):
            sid = _scene_id_from_path(vp, c_idx * 4 + v_idx + 1)
            need_onion = (sid.lower() in onion_scenes) if blueprint_path else False
            raw_tiles, onion = _read_frames(vp, n_grid=3, n_onion=12, make_onion=need_onion, fracs=(0.12, 0.50, 0.88))
            row_imgs = []
            for _, ts, f in raw_tiles:
                if base_h is None:
                    base_h, base_w = f.shape[:2]
                elif f.shape[:2] != (base_h, base_w):
                    f = cv2.resize(f, (base_w, base_h), interpolation=cv2.INTER_AREA)
                row_imgs.append(_stamp_label(f, f"{sid} t={ts:.2f}s"))
            rows.append(np.hstack(row_imgs))
            if onion is not None:
                onion_path = os.path.join(out_dir or ".", f"qa_{sid}_onion.png")
                cv2.imwrite(onion_path, onion)
                created.append(onion_path)

        # Pad to 4 rows with warm paper border if < 4 scenes? Or stack actual rows (1..4 x 3)
        sheet = np.vstack(rows)
        if len(chunks) == 1:
            contact_path = f"{out_prefix}_contact.png" if not out_prefix.endswith(".png") else out_prefix
        else:
            stem = out_prefix[:-4] if out_prefix.endswith(".png") else out_prefix
            contact_path = f"{stem}_b{c_idx + 1:02d}_contact.png"
        cv2.imwrite(contact_path, sheet)
        created.append(contact_path)
    return created


def build_full_video_qa_sheets(video_path, blueprint_path, out_dir):
    """Extract 2 frames per scene (25% and 75%) across 100% of scenes into batched 4-column PNG sheets."""
    from PIL import Image, ImageDraw
    os.makedirs(out_dir, exist_ok=True)
    with open(blueprint_path, "r", encoding="utf-8") as f:
        scenes = json.load(f).get("scenes") or []
    cap = cv2.VideoCapture(video_path)
    try:
        if not cap.isOpened():
            raise RuntimeError(f"Cannot open video for QA sheets: {video_path}")
        fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        if fps <= 0.0 or total <= 0:
            raise RuntimeError(f"Invalid video metadata (fps={fps}, frames={total}): {video_path}")
        batch_sz = 10
        vw = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)) or 1080
        vh = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)) or 1920
        tw, th = (480, 270) if vw > vh else (270, 480)
        created = []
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
            out_p = os.path.join(out_dir, f"qa_100pct_batch_{b_idx // batch_sz + 1}.png")
            grid.save(out_p)
            created.append(out_p)
            print("Saved", out_p, f"({len(samples)} frames)")
        return created
    finally:
        cap.release()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Generate QA contact sheet (+ optional onion-skin trail) or 4x3 --batch sheets.")
    ap.add_argument("videos", nargs="+", help="one preview MP4 (single mode) or up to 4+ MP4s (--batch mode)")
    ap.add_argument("--out-prefix", default="qa", help="output prefix for _contact.png / _onion.png")
    ap.add_argument("--batch", action="store_true", help="stitch up to 4 scenes per 4x3 mega-contact-sheet PNG (start/mid/end)")
    ap.add_argument("--blueprint", help="optional animation_blueprint.json to emit _onion.png ONLY for PATH_MOVE/STEP_WALK/DISINTEGRATE")
    ap.add_argument("--skip-onion", action="store_true", help="skip _onion.png in single-scene mode")
    ap.add_argument("--full-video", action="store_true", help="extract 25%% and 75%% frames across 100%% of scenes from one full video")
    a = ap.parse_args()

    if a.full_video:
        if not a.blueprint:
            raise SystemExit("--full-video requires --blueprint <animation_blueprint.json>")
        build_full_video_qa_sheets(a.videos[0], a.blueprint, a.out_prefix)
    elif a.batch or len(a.videos) > 1:
        outs = build_batch_qa(a.videos, a.out_prefix, blueprint_path=a.blueprint)
        for p in outs:
            print(f"QA sheet -> {p}")
    else:
        build_qa_images(a.videos[0], a.out_prefix, make_onion=not a.skip_onion)
        print(f"QA sheet -> {a.out_prefix}_contact.png")
