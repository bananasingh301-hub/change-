#!/usr/bin/env python3
"""
index_narrator.py - Key and index Sep 30 - 13_12 strictly as the Narrator Pose Library (global_assets/narrator_poses/).

Scans --src (default: "Sep 30 - 13_12"), keys warm cream paper backgrounds via
chroma.key_paper(clean_floor_shadow=True), saves transparent RGBA PNGs into
global_assets/narrator_poses/keyed/, tags every entry with role="narrator",
mouthless=false (baked-in drawn expressions), hoodie_color, emotion, action,
has_baked_shadow, and facing="unverified" (unless explicit in filename), and writes
global_assets/narrator_poses/manifest.json.

Usage:
  python .agents/skills/animator/scripts/index_narrator.py
  python .agents/skills/animator/scripts/index_narrator.py --src "E:\\google vids\\Sep 30 - 13_12" --out global_assets/narrator_poses
"""
import argparse
import collections
import json
import os
import re
import sys

import cv2
import numpy as np

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from chroma import key_paper, read_rgb, read_unchanged, write_rgba

COLOR_ALIAS = {
    "teal": "teal",
    "turquoise": "teal",
    "cyan": "cyan",
    "blue": "blue",
    "royal_blue": "blue",
    "red": "red",
    "scarlet": "red",
    "crimson": "red",
    "vermilion": "red",
    "maroon": "maroon",
    "burgundy": "maroon",
    "amber": "amber",
    "orange": "amber",
    "peach": "amber",
    "terracotta": "amber",
    "golden": "amber",
    "yellow": "yellow",
    "olive": "olive",
    "green": "olive",
    "neon": "olive",
    "purple": "purple",
    "magenta": "purple",
    "pink": "purple",
    "dark": "dark",
}

EMOTION_KEYWORDS = [
    ("annoyed", ("annoyed", "rolling_eyes", "tapping_foot", "frustration", "inflating")),
    ("bored", ("bored", "sighing", "yawning", "sleeping", "waiting", "leaning_forward_bored")),
    ("nervous", ("nervous", "nervously", "sweating", "biting_nails", "hesitating", "fidgeting", "guilty", "shivering", "hyperventilating", "paranoid")),
    ("angry", ("angry", "rage", "fury", "furiously", "glaring", "growling", "snarling", "stomping", "clenching", "roaring", "punching", "kicking", "burning", "meltdown", "tearing")),
    ("shocked", ("shocked", "shock", "surprise", "gasping", "disbelief", "wide_eyes", "spooked", "head_exploding", "spitting_out_drink", "screaming", "terrified", "fright", "panic", "panicked", "dread")),
    ("happy", ("happy", "smiling", "grin", "joyful", "celebrating", "laughing", "chuckling", "clapping", "excitement", "thumbs_up", "merrily", "skipping", "bouncing", "fist_pump", "chef_kiss", "lovesick", "adoringly")),
    ("thinking", ("thinking", "deliberating", "debating", "observing", "reading", "counting", "adjusting_glasses", "plotting", "planning", "lightbulb", "magnifying", "writing", "squinting", "asking")),
    ("sad", ("crying", "slumped", "despair", "melting", "exhaust", "sinking", "defeated", "bandaged", "rain", "soul_leaving", "hanging_upside")),
    ("crouching", ("crouching", "squatting", "ducking", "crawling", "sneaking", "curled")),
    ("hunched", ("hunched", "slouching", "peeking", "hiding")),
    ("confident", ("smirking", "flexing", "hero_pose", "keynote", "lecturing", "saluting", "struts", "sunglasses", "waving", "finger_gun", "nodding", "explaining", "giving_advice", "casual_recap")),
    ("action", ("running", "sprinting", "walking", "marching", "jogging", "leaping", "jumping", "diving", "blocking", "dodging", "charging", "backflip", "cartwheel", "vaulting", "skidding", "sliding")),
]

ACTION_PATTERNS = [
    "tapping_foot", "biting_nails", "biting", "sweating", "blocking", "pointing", "walking",
    "running", "sprinting", "jogging", "marching", "power_walking", "sneaking", "pacing",
    "standing", "sitting", "crouching", "squatting", "ducking", "crawling", "hunched", "slumped",
    "leaning", "jumping", "leaping", "diving", "dodging", "charging", "punching", "kicking",
    "slashing", "catching", "throwing", "tossing", "holding", "reading", "writing", "typing",
    "sipping", "drinking", "eating", "laughing", "crying", "screaming", "roaring", "snarling",
    "growling", "smiling", "smirking", "glaring", "squinting", "staring", "peeking", "waving",
    "shrugging", "nodding", "shaking_head", "clapping", "flexing", "facepalm", "whispering",
    "explaining", "lecturing", "debating", "deliberating", "counting", "calling_out",
    "announcing", "asking", "confessing", "celebrating", "falling", "tripping", "skidding",
    "sliding", "spinning", "swaying", "bouncing", "saluting", "waiting",
]


def slugify(stem):
    s = stem.lower().replace("…", "")
    s = re.sub(r"[^a-z0-9]+", "_", s).strip("_")
    return s


def parse_filename(fname):
    stem = os.path.splitext(fname)[0]
    m_hash = re.search(r"_([0-9a-f]{6,10})$", stem.lower())
    short_hash = m_hash.group(1) if m_hash else ""
    base_no_hash = stem[:m_hash.start()] if m_hash else stem
    clean_slug = slugify(base_no_hash)
    low = base_no_hash.lower().replace("…", "_")

    fn_color = None
    m_col = re.search(r"(?:in|wearing)_([a-z_]+?)_ho", low)
    if m_col:
        raw_c = m_col.group(1)
        for k, v in COLOR_ALIAS.items():
            if k in raw_c:
                fn_color = v
                break

    emotion = "neutral"
    for emo, kws in EMOTION_KEYWORDS:
        if any(kw in low for kw in kws):
            emotion = emo
            break

    action = "posing"
    low_sp = low.replace("_", " ")
    for act in ACTION_PATTERNS:
        if re.search(rf"\b{re.escape(act.replace('_', ' '))}\b", low_sp):
            action = act
            break
    if action == "posing":
        trimmed = re.sub(r"^(?:annoyed|bored|crouching|hunched|nervous|slumped|terrified)?_?stickman_(?:character_)?", "", low)
        trimmed = re.sub(r"_(?:in|wearing)_[a-z_]*hoodie.*$", "", trimmed)
        trimmed = re.sub(r"_illustration.*$", "", trimmed).strip("_")
        if trimmed:
            action = "_".join(trimmed.split("_")[:3])

    return clean_slug, short_hash, fn_color, emotion, action


def classify_hoodie_hsv(rgba):
    """Classify dominant interior hoodie chroma from torso region [0.28..0.68] Y, [0.20..0.80] X."""
    h, w = rgba.shape[:2]
    torso = rgba[int(h * 0.28):int(h * 0.68), int(w * 0.20):int(w * 0.80)]
    opaque = torso[..., 3] > 200
    if not opaque.any():
        return "dark"
    pts = torso[..., :3][opaque]
    hsv = cv2.cvtColor(pts.reshape(-1, 1, 3), cv2.COLOR_RGB2HSV).reshape(-1, 3)
    H, S, V = hsv[:, 0], hsv[:, 1], hsv[:, 2]
    colored = (S >= 40) & (V >= 45)
    if colored.sum() < max(40, int(0.08 * len(pts))):
        return "dark"
    mh = float(np.median(H[colored]))
    ms = float(np.median(S[colored]))
    mv = float(np.median(V[colored]))

    if ms < 42 or mv < 68:
        return "dark"
    if mh <= 10 or mh >= 172:
        return "maroon" if mv < 102 else "red"
    if 10 < mh <= 20:
        return "amber"
    if 20 < mh <= 33:
        return "yellow" if mv >= 170 else "olive"
    if 33 < mh <= 80:
        return "olive"
    if 80 < mh <= 95:
        return "teal"
    if 95 < mh <= 103:
        return "cyan" if mv >= 175 else "teal"
    if 103 < mh <= 128:
        return "blue"
    if 128 < mh <= 160:
        return "purple"
    return "maroon"


def measure_anchor(rgba):
    """Measure tight feet anchor [ax, 0.99] from bottom 8% of keyed alpha mask."""
    h, w = rgba.shape[:2]
    y0 = max(0, int(h * 0.92))
    mask = rgba[y0:, :, 3] > 127
    if not mask.any():
        mask = rgba[..., 3] > 127
    if not mask.any():
        return [0.5, 0.99]
    xs = np.where(mask)[1]
    ax = float(np.median(xs)) / max(w, 1)
    ax = min(0.88, max(0.12, ax))
    return [round(ax, 3), 0.99]


def detect_baked_shadow(rgba):
    """Check whether residual soft grey floor-shadow pixels remain in bottom 8% of the keyed sprite."""
    h, _ = rgba.shape[:2]
    y0 = max(0, int(h * 0.92))
    bot = rgba[y0:]
    a = (bot[..., 3] > 20) & (bot[..., 3] < 180)
    if int(a.sum()) < 250:
        return False
    pts = bot[..., :3][a].astype(np.int16)
    chroma_span = pts.max(axis=1) - pts.min(axis=1)
    bright = pts.max(axis=1)
    grey = (chroma_span <= 28) & (bright >= 115) & (bright <= 235)
    return int(grey.sum()) >= 250 and (float(grey.sum()) / max(bot.shape[0] * bot.shape[1], 1)) >= 0.015


def parse_explicit_facing(fname_low):
    """Do NOT guess facing from alpha masks; return 'unverified' unless explicitly named in filename."""
    if any(k in fname_low for k in ("facing_left", "left_profile")):
        return "left"
    if any(k in fname_low for k in ("facing_right", "right_profile")):
        return "right"
    if any(k in fname_low for k in ("at_camera", "at_viewer", "taunting_viewer", "looking_through_viewer", "facing_front")):
        return "front"
    return "unverified"


def main():
    ap = argparse.ArgumentParser(description="Key and index Sep 30 - 13_12 strictly as the Narrator Pose Library.")
    ap.add_argument("--src", default="Sep 30 - 13_12", help="Source directory of raw narrator pose PNGs")
    ap.add_argument("--out", default=os.path.join("global_assets", "narrator_poses"), help="Output directory for manifest.json & keyed/")
    ap.add_argument("--skip-existing", action="store_true", help="Skip re-keying if keyed PNG already exists")
    args = ap.parse_args()

    if not os.path.isdir(args.src):
        sys.exit(f"Source directory not found: {args.src}")

    keyed_dir = os.path.join(args.out, "keyed")
    os.makedirs(keyed_dir, exist_ok=True)

    files = sorted(f for f in os.listdir(args.src) if f.lower().endswith(".png"))
    if not files:
        sys.exit(f"No PNG files found in {args.src}")

    used_ids = {}
    entries = []
    for fname in files:
        src_abs = os.path.join(args.src, fname)
        clean_slug, short_hash, fn_color, emotion, action = parse_filename(fname)
        sid = clean_slug
        if sid in used_ids:
            used_ids[sid] += 1
            sid = f"{clean_slug}_{short_hash or used_ids[sid]}"
        else:
            used_ids[sid] = 1

        keyed_rel = os.path.join(args.out, "keyed", f"{sid}.png").replace("\\", "/")
        keyed_abs = os.path.join(keyed_dir, f"{sid}.png")

        if args.skip_existing and os.path.exists(keyed_abs):
            im = read_unchanged(keyed_abs)
            rgba = cv2.cvtColor(im, cv2.COLOR_BGRA2RGBA)
        else:
            rgb = read_rgb(src_abs)
            rgba = key_paper(rgb, clean_floor_shadow=True)
            write_rgba(keyed_abs, rgba)

        hoodie_color = fn_color or classify_hoodie_hsv(rgba)
        anchor = measure_anchor(rgba)
        facing = parse_explicit_facing(fname.lower())
        has_baked_shadow = detect_baked_shadow(rgba)

        src_rel = os.path.relpath(src_abs, os.getcwd()).replace("\\", "/")
        if src_rel.startswith(".."):
            src_rel = src_abs.replace("\\", "/")

        entries.append({
            "id": sid,
            "role": "narrator",
            "mouthless": False,
            "src_path": src_rel,
            "keyed_path": keyed_rel,
            "emotion": emotion,
            "action": action,
            "hoodie_color": hoodie_color,
            "has_baked_shadow": has_baked_shadow,
            "anchor": anchor,
            "facing": facing,
            "world_h": 0.38,
            "size": [int(rgba.shape[1]), int(rgba.shape[0])],
        })

    manifest = {
        "source_dir": args.src.replace("\\", "/"),
        "role": "narrator",
        "count": len(entries),
        "by_hoodie_color": dict(sorted(collections.Counter(e["hoodie_color"] for e in entries).items())),
        "by_emotion": dict(sorted(collections.Counter(e["emotion"] for e in entries).items())),
        "poses": entries,
    }

    manifest_path = os.path.join(args.out, "manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as mf:
        json.dump(manifest, mf, indent=2)

    baked_cnt = sum(1 for e in entries if e["has_baked_shadow"])
    print(f"Indexed {len(entries)} narrator poses -> {manifest_path} (role=narrator, mouthless=false, baked_shadow={baked_cnt})")
    print("\n--- Narrator Poses by hoodie_color (Retention Palette) ---")
    by_col = collections.defaultdict(list)
    for e in entries:
        by_col[e["hoodie_color"]].append(e)
    for col in sorted(by_col, key=lambda k: -len(by_col[k])):
        emos = collections.Counter(x["emotion"] for x in by_col[col])
        top_emo = ", ".join(f"{ek}:{ev}" for ek, ev in emos.most_common(5))
        print(f"  {col:10s} : {len(by_col[col]):3d}  ({top_emo})")

    print("\n--- Narrator Poses by emotion ---")
    by_emo = collections.Counter(e["emotion"] for e in entries)
    for emo, cnt in by_emo.most_common():
        print(f"  {emo:12s} : {cnt:3d}")


if __name__ == "__main__":
    main()
