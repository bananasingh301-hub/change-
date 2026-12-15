#!/usr/bin/env python3
"""
index_library.py - Index local audio assets into audio_library/manifest.json.

Scans audio_library/sfx/, audio_library/music/, and audio_library/ambience/
(plus sound_design/ if present in the workspace) for .mp3, .wav, .ogg, .flac,
and .m4a files, measures exact duration_s via soundfile or ffprobe, infers
type, descriptive tags, and intensity (1-3), preserves existing custom tags and
last_used_video values, and writes audio_library/manifest.json.

Usage:
  python .agents/skills/audio-designer/scripts/index_library.py
  python .agents/skills/audio-designer/scripts/index_library.py --lib audio_library --extra sound_design
"""
import argparse
import json
import os
import re
import subprocess
from pathlib import Path

import soundfile as sf

AUDIO_EXTS = {".mp3", ".wav", ".ogg", ".flac", ".m4a"}
STOP_WORDS = {
    "a", "an", "and", "at", "by", "common", "effect", "for", "from", "in",
    "into", "like", "no", "of", "on", "sound", "sounds", "the", "to", "too",
    "very", "with",
}

TAG_SYNONYMS = {
    "whoosh": ["whoosh", "transition"],
    "swoosh": ["whoosh", "transition"],
    "pass": ["whoosh", "transition"],
    "riser": ["riser", "tension", "transition"],
    "boom": ["impact", "thud", "boom", "heavy"],
    "impact": ["impact", "thud"],
    "thud": ["impact", "thud"],
    "hit": ["impact", "hit"],
    "punch": ["impact", "hit"],
    "slap": ["impact", "slap"],
    "smash": ["impact", "heavy", "smash"],
    "slam": ["impact", "heavy", "slam"],
    "explosion": ["impact", "heavy", "explosion", "collapse"],
    "blast": ["impact", "heavy", "explosion"],
    "shatter": ["debris", "collapse", "glass"],
    "glass": ["debris", "glass"],
    "rip": ["debris", "paper"],
    "ripping": ["debris", "paper"],
    "tear": ["debris", "paper"],
    "tearing": ["debris", "paper"],
    "pop": ["ui", "pop"],
    "bubble": ["ui", "pop"],
    "click": ["ui", "tick"],
    "ding": ["ui", "idea", "pop"],
    "sparkle": ["ui", "reveal"],
    "wink": ["ui", "comic"],
    "buzzer": ["ui", "error", "banter"],
    "error": ["ui", "error"],
    "stamp": ["stamp", "paper"],
    "paper": ["paper", "foley"],
    "page": ["paper", "foley"],
    "pages": ["paper", "foley"],
    "rustle": ["paper", "foley"],
    "suspense": ["tension", "suspense", "dark"],
    "suspenseful": ["tension", "suspense", "dark"],
    "thriller": ["tension", "dark"],
    "mystery": ["tension", "mystery"],
    "danger": ["tension", "dark", "danger"],
    "dark": ["dark", "tension"],
    "warning": ["tension", "warning"],
    "braam": ["rumble", "tension", "impact"],
    "rumble": ["rumble", "tension"],
    "comedy": ["upbeat", "comic", "banter"],
    "meme": ["comic", "banter"],
    "funny": ["comic", "banter"],
    "whistle": ["comic", "slide"],
    "scratch": ["comic", "scratch", "transition"],
    "failhorn": ["comic", "fail", "banter"],
    "sucess": ["upbeat", "success", "payoff"],
    "success": ["upbeat", "success", "payoff"],
    "hiphop": ["upbeat", "groove"],
    "sad": ["sad", "emotional"],
    "crying": ["sad", "emotional"],
    "educational": ["neutral", "bed", "minimal"],
    "presentation": ["neutral", "bed"],
    "study": ["neutral", "minimal", "bed"],
    "normal": ["neutral", "bed"],
    "ambient": ["ambience", "bed"],
    "background": ["ambience", "bed"],
    "fire": ["ambience", "fire"],
    "crackling": ["ambience", "fire"],
    "cicadas": ["ambience", "night"],
    "clock": ["tick", "tension"],
    "ticking": ["tick", "tension"],
    "heartbeat": ["tension", "heartbeat"],
    "heart": ["tension", "heartbeat"],
    "gavel": ["legal", "stamp", "impact"],
    "cash": ["money", "ui"],
    "coin": ["money", "ui"],
    "bank": ["money", "foley"],
    "footsteps": ["foley", "footsteps"],
    "running": ["foley", "footsteps"],
    "walking": ["foley", "footsteps"],
    "door": ["foley", "door"],
    "laugh": ["vocal", "comic"],
    "laughter": ["vocal", "comic"],
    "gasp": ["vocal", "shock"],
    "shock": ["tension", "shock"],
    "yell": ["vocal", "angry"],
    "scream": ["vocal", "angry"],
    "screaming": ["vocal", "angry"],
}

SUBSTRING_SYNONYMS = {
    "explosion": ["explosion", "impact", "heavy", "collapse"],
    "bomb": ["explosion", "impact", "heavy", "collapse"],
    "blast": ["explosion", "impact", "heavy", "collapse"],
    "boomlong": ["boom", "impact", "heavy", "long"],
    "groundthud": ["thud", "impact", "heavy"],
    "heartbeat": ["heartbeat", "tension"],
}

HIGH_INTENSITY = {
    "heavy", "loud", "explosion", "bomb", "blast", "boom", "smash", "slam",
    "shatter", "scream", "screaming", "yell", "climax", "danger", "trailer",
    "dramatic", "braam", "shock", "electric", "shotgun", "failhorn", "demonic",
    "angry", "crazy", "police", "siren",
}
LOW_INTENSITY = {
    "light", "soft", "simple", "small", "single", "click", "tick", "pop",
    "bubble", "paper", "page", "pages", "rustle", "inhale", "exhale", "calm",
    "normal", "study", "sad", "educational", "ambient", "background", "cicadas",
    "fire", "crackling", "walking", "cloth", "searching", "wink", "satisfied",
}
AMBIENCE_KEYWORDS = {
    "ambient", "background", "cicadas", "crackling", "fire", "rain", "wind",
    "room", "city", "river", "suspense", "thriller", "mystery",
}


def probe_duration(path):
    """Measure exact duration in seconds using soundfile, falling back to ffprobe."""
    try:
        info = sf.info(path)
        if info.duration and info.duration > 0:
            return round(float(info.duration), 2)
    except Exception:
        pass
    try:
        r = subprocess.run(
            [
                "ffprobe", "-v", "error", "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1", path,
            ],
            capture_output=True,
            text=True,
            timeout=15,
        )
        if r.returncode == 0 and r.stdout.strip():
            return round(float(r.stdout.strip()), 2)
    except Exception:
        pass
    return 0.0


def infer_type(root_kind, subfolder, tokens, dur, stem_low=""):
    """Infer 'sfx', 'music', or 'ambience' from subfolder and asset characteristics."""
    sub = subfolder.lower()
    is_heartbeat_sfx = ("heartbeat" in stem_low or "flatline" in stem_low or ("heart" in tokens and "beat" in tokens))
    if root_kind == "music" or sub == "music":
        if dur < 20.0 or is_heartbeat_sfx:
            return "sfx"
        return "music"
    if sub == "ambience":
        return "ambience"
    if sub == "ambience_and_story":
        if dur >= 8.0 and (tokens & AMBIENCE_KEYWORDS):
            return "ambience"
        return "sfx"
    if dur >= 15.0 and (tokens & {"cicadas", "rain", "wind", "fire", "ambient"}):
        return "ambience"
    if root_kind in ("sfx", "ambience"):
        return root_kind
    return "sfx"


def infer_tags(atype, subfolder, stem, dur):
    """Infer descriptive tags from subfolder, filename tokens, and duration."""
    stem_low = stem.lower()
    words = [
        w for w in re.split(r"[^a-z0-9]+", stem_low)
        if w and not w.isdigit() and w not in STOP_WORDS
    ]
    tags = []
    sub_clean = subfolder.lower()
    if sub_clean in ("whooshes",):
        tags.extend(["whoosh", "transition"])
    elif sub_clean in ("impacts",):
        if not any(k in stem_low for k in ("squeak", "whiteboard", "marker")):
            tags.extend(["impact", "thud"])
    elif sub_clean in ("ui",):
        tags.append("ui")
    elif sub_clean in ("foley",):
        tags.append("foley")
    elif sub_clean in ("vocals",):
        tags.extend(["vocal", "vocal_sfx"])
    elif sub_clean in ("music",):
        tags.append("music")
    elif sub_clean in ("ambience", "ambience_and_story"):
        tags.append(atype)

    for w in words:
        tags.append(w)
        tags.extend(TAG_SYNONYMS.get(w, []))
    for sub_kw, extra_tags in SUBSTRING_SYNONYMS.items():
        if sub_kw in stem_low:
            tags.extend(extra_tags)

    if atype == "sfx":
        if "whoosh" in tags or "swoosh" in tags:
            tags.append("short" if dur <= 1.2 else "long")
        if ("impact" in tags or "thud" in tags) and "heavy" not in tags and "light" not in tags:
            tags.append("heavy" if dur >= 1.5 else "light")
    elif atype == "music" and "sad" not in tags and "tension" not in tags and "upbeat" not in tags:
        tags.append("neutral")

    return list(dict.fromkeys(tags))


def infer_intensity(tokens, stem_low, dur, atype):
    """Infer intensity 1 (low), 2 (medium), or 3 (high) from filename and duration."""
    if (tokens & HIGH_INTENSITY) or any(k in stem_low for k in ("explosion", "bomb", "blast", "boom")):
        return 3
    if tokens & LOW_INTENSITY:
        return 1
    if atype == "sfx" and dur >= 2.5 and ("riser" in tokens):
        return 3
    return 2


def make_id(rel_path, used_ids):
    """Create a deterministic unique ID from filename stem (disambiguating collisions)."""
    stem = os.path.splitext(os.path.basename(rel_path))[0].lower()
    slug = re.sub(r"[^a-z0-9]+", "_", stem).strip("_") or "asset"
    if slug not in used_ids:
        used_ids.add(slug)
        return slug
    parent = os.path.basename(os.path.dirname(rel_path)).lower()
    pslug = re.sub(r"[^a-z0-9]+", "_", f"{parent}_{slug}").strip("_")
    cand = pslug
    n = 2
    while cand in used_ids:
        cand = f"{pslug}_{n}"
        n += 1
    used_ids.add(cand)
    return cand


def collect_audio_files(lib_dir, extra_dirs):
    """Collect (rel_path, abs_path, root_kind, subfolder) tuples sorted deterministically across all subfolders."""
    found = []
    seen_abs = set()
    lib_path = Path(lib_dir).resolve()
    repo_root = lib_path.parent

    def _infer_root_kind(sub_name: str):
        s = sub_name.lower()
        if s == "music":
            return "music"
        if s in ("ambience", "ambience_and_story"):
            return "ambience"
        if s in ("foley", "impacts", "ui", "vocals", "whooshes", "sfx"):
            return "sfx"
        return None

    if lib_path.is_dir():
        for p in sorted(lib_path.rglob("*"), key=lambda x: str(x).lower()):
            if not p.is_file() or p.suffix.lower() not in AUDIO_EXTS:
                continue
            ap = os.path.abspath(str(p))
            if ap in seen_abs:
                continue
            seen_abs.add(ap)
            rel_to_lib = p.resolve().relative_to(lib_path)
            subfolder = rel_to_lib.parts[0] if len(rel_to_lib.parts) > 1 else ""
            root_kind = _infer_root_kind(subfolder)
            try:
                rel = os.path.relpath(ap, str(repo_root)).replace("\\", "/")
            except ValueError:
                rel = os.path.relpath(ap, str(lib_path)).replace("\\", "/")
            found.append((rel, ap, root_kind, subfolder))

    for ed in extra_dirs:
        if not os.path.isdir(ed):
            continue
        for dp, _, fns in os.walk(ed):
            for fn in sorted(fns):
                if os.path.splitext(fn)[1].lower() not in AUDIO_EXTS:
                    continue
                ap = os.path.abspath(os.path.join(dp, fn))
                if ap in seen_abs:
                    continue
                seen_abs.add(ap)
                try:
                    rel = os.path.relpath(ap, str(repo_root)).replace("\\", "/")
                except ValueError:
                    rel = os.path.relpath(ap, os.path.abspath(ed)).replace("\\", "/")
                rel_to_ed = os.path.relpath(dp, ed).replace("\\", "/")
                subfolder = rel_to_ed.split("/")[0] if rel_to_ed != "." else os.path.basename(ed)
                found.append((rel, ap, None, subfolder))

    found.sort(key=lambda item: item[0].lower())
    return found


def index_library(lib_dir="audio_library", extra_dirs=None):
    lib_abs = os.path.abspath(lib_dir)
    os.makedirs(lib_abs, exist_ok=True)
    if not any(p.is_dir() and p.name != "licenses" for p in Path(lib_abs).iterdir()):
        for kind in ("sfx", "music", "ambience"):
            os.makedirs(os.path.join(lib_abs, kind), exist_ok=True)

    if extra_dirs is None:
        default_extra = os.path.join(os.path.dirname(lib_abs), "sound_design")
        extra_dirs = [default_extra] if os.path.isdir(default_extra) else []

    mpath = os.path.join(lib_abs, "manifest.json")
    existing = []
    if os.path.exists(mpath):
        with open(mpath, "r", encoding="utf-8-sig") as f:
            raw = json.load(f)
            if isinstance(raw, list):
                existing = raw

    by_path = {e.get("path", "").replace("\\", "/"): e for e in existing if isinstance(e, dict)}
    files = collect_audio_files(lib_abs, extra_dirs)
    used_ids = set()
    entries = []

    for rel, ap, root_kind, subfolder in files:
        prev = by_path.get(rel, {})
        stem = os.path.splitext(os.path.basename(rel))[0]
        if stem != stem.rstrip():
            print(f"WARN: trailing space before extension in audio filename (preserved exact path): {rel}")
        stem_low = stem.lower()
        tokens = {w for w in re.split(r"[^a-z0-9]+", stem_low) if w}
        dur = probe_duration(ap)
        atype = infer_type(root_kind, subfolder, tokens, dur, stem_low=stem_low)
        inferred_tags = infer_tags(atype, subfolder, stem, dur)
        prev_tags = prev.get("tags") if isinstance(prev.get("tags"), list) else []
        if any(k in stem_low for k in ("squeak", "whiteboard", "marker")):
            prev_tags = [t for t in prev_tags if t not in ("impact", "thud", "heavy")]
        merged_tags = list(dict.fromkeys(list(prev_tags) + inferred_tags))
        intensity = infer_intensity(tokens, stem_low, dur, atype)

        prev_id = prev.get("id")
        if prev_id and prev_id not in used_ids:
            aid = prev_id
            used_ids.add(aid)
        else:
            aid = make_id(rel, used_ids)

        loopable = prev.get("loopable")
        if loopable is None:
            loopable = atype in ("music", "ambience")

        entries.append({
            "id": aid,
            "path": rel,
            "type": atype,
            "tags": merged_tags,
            "intensity": intensity,
            "duration_s": dur,
            "source": "local",
            "license": "local",
            "reviewed": True,
            "has_vocals": prev["has_vocals"] if isinstance(prev.get("has_vocals"), bool) else bool(subfolder.lower() == "vocals" or "vocal" in merged_tags or "vocal_sfx" in merged_tags),
            "loopable": loopable,
            "last_used_video": prev.get("last_used_video"),
        })

    with open(mpath, "w", encoding="utf-8") as f:
        json.dump(entries, f, indent=2)

    return mpath, entries


def print_table(entries):
    if not entries:
        print("(no audio files found)")
        return
    headers = ("id", "type", "path", "duration_s", "tags", "intensity")
    rows = [
        (
            e["id"],
            e["type"],
            e["path"],
            f"{e['duration_s']:.2f}",
            ",".join(e["tags"]),
            str(e["intensity"]),
        )
        for e in entries
    ]
    widths = [max(len(h), *(len(r[i]) for r in rows)) for i, h in enumerate(headers)]
    fmt = " | ".join(f"{{:<{w}}}" for w in widths)
    print(fmt.format(*headers))
    print("-+-".join("-" * w for w in widths))
    for r in rows:
        print(fmt.format(*r))


def main():
    ap = argparse.ArgumentParser(description="Index local audio files into audio_library/manifest.json.")
    ap.add_argument("--lib", default="audio_library", help="path to audio_library directory")
    ap.add_argument("--extra", nargs="*", default=None, help="optional extra local audio folders to scan")
    a = ap.parse_args()
    mpath, entries = index_library(a.lib, extra_dirs=a.extra)
    print_table(entries)
    print(f"\nIndexed {len(entries)} local audio file(s) -> {mpath}")


if __name__ == "__main__":
    main()
