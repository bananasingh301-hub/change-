#!/usr/bin/env python3
"""
build_subtitles.py - Deterministic zero-token subtitle compiler from words.json.

Groups 100% of aligned spoken words from words.json into clean, minimal all-white (#FFFFFF)
non-overlapping rhythmic subtitle cues (default 1-2 words / <=13 chars, size_frac=0.042 at y=0.74
for Format A 9:16 Shorts; default 3-4 words / <=36 chars, size_frac=0.040 for Format C 16:9 Long-Form).
Pass --blueprint to lock every cue strictly inside its scene's [start, end] window so
zero words ever bleed across scene cuts.

Usage:
  python .agents/skills/animator/scripts/build_subtitles.py projects/<slug>/words.json \
         --blueprint projects/<slug>/animation_blueprint.json --format A --out projects/<slug>/subtitles_seed.json
"""
import argparse
import json
import os
import re

CLAUSE_END_RE = re.compile(r"[.!?…,;:—–-]$")


def load_words(path: str) -> list[dict]:
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    raw = data["words"] if isinstance(data, dict) and "words" in data else data
    words = []
    for item in raw:
        w = str(item.get("word") or item.get("text") or "").strip()
        if not w:
            continue
        t0 = float(item.get("start", item.get("t0", 0.0)))
        t1 = float(item.get("end", item.get("t1", t0 + 0.15)))
        if t1 <= t0:
            t1 = t0 + 0.08
        words.append({"word": w, "start": round(t0, 3), "end": round(t1, 3)})
    words.sort(key=lambda x: (x["start"], x["end"]))
    return words


def load_scene_windows(bp_path: str | None) -> list[tuple[float, float]]:
    if not bp_path or not os.path.isfile(bp_path):
        return []
    with open(bp_path, "r", encoding="utf-8") as f:
        bp = json.load(f)
    wins = []
    for s in bp.get("scenes") or []:
        if "start" in s and "end" in s:
            wins.append((float(s["start"]), float(s["end"])))
    wins.sort()
    return wins


def _scene_idx_for(t: float, windows: list[tuple[float, float]]) -> int:
    for i, (s0, s1) in enumerate(windows):
        if s0 - 1e-4 <= t < s1 - 1e-4:
            return i
    if windows and t >= windows[-1][0]:
        return len(windows) - 1
    return -1


def build_cues(
    words: list[dict],
    portrait: bool = True,
    max_words: int = 2,
    max_chars: int = 13,
    pause_break_s: float = 0.45,
    scene_windows: list[tuple[float, float]] | None = None,
) -> list[dict]:
    if not words:
        return []
    size_frac = 0.042 if portrait else 0.040
    windows = scene_windows or []

    chunks: list[list[dict]] = []
    cur: list[dict] = []
    cur_scene = -1
    for w in words:
        w_mid = 0.5 * (w["start"] + w["end"])
        w_scene = _scene_idx_for(w_mid, windows) if windows else -1
        if cur:
            prev = cur[-1]
            gap = w["start"] - prev["end"]
            cur_text = " ".join(x["word"] for x in cur)
            cand_text = f"{cur_text} {w['word']}"
            scene_changed = bool(windows) and (w_scene != cur_scene)
            should_break = (
                scene_changed
                or len(cur) >= max_words
                or len(cand_text) > max_chars
                or gap >= pause_break_s
                or bool(CLAUSE_END_RE.search(prev["word"]))
            )
            if should_break:
                chunks.append(cur)
                cur = []
        if not cur:
            cur_scene = w_scene
        cur.append(w)
    if cur:
        chunks.append(cur)

    # Merge orphan 1-word chunks only within the same scene window and max_chars ceiling
    merged: list[list[dict]] = []
    for ch in chunks:
        same_scene = True
        if windows and merged:
            s_prev = _scene_idx_for(0.5 * (merged[-1][-1]["start"] + merged[-1][-1]["end"]), windows)
            s_cur = _scene_idx_for(0.5 * (ch[0]["start"] + ch[0]["end"]), windows)
            same_scene = (s_prev == s_cur)
        if (
            same_scene
            and len(ch) == 1
            and merged
            and len(merged[-1]) < max_words
            and (ch[0]["start"] - merged[-1][-1]["end"]) < 0.35
            and len(" ".join(x["word"] for x in merged[-1] + ch)) <= max_chars
            and not re.search(r"[.!?]$", merged[-1][-1]["word"])
        ):
            merged[-1].extend(ch)
        else:
            merged.append(ch)

    cues: list[dict] = []
    for idx, ch in enumerate(merged):
        start = ch[0]["start"]
        end = max(ch[-1]["end"], start + 0.12)
        win_bounds = None
        if windows:
            si = _scene_idx_for(0.5 * (ch[0]["start"] + ch[0]["end"]), windows)
            if 0 <= si < len(windows):
                s0, s1 = windows[si]
                win_bounds = (s0, s1)
                start = max(start, s0)
                end = min(end, s1 - 0.01)
        if cues:
            start = max(start, cues[-1]["end"] + 0.01)
        if idx + 1 < len(merged):
            next_start = merged[idx + 1][0]["start"]
            if end > next_start - 0.01:
                end = max(start + 0.02, round(next_start - 0.01, 3))
        end = round(max(end, start + 0.02), 3)
        if win_bounds is not None:
            s0, s1 = win_bounds
            end = round(min(end, s1 - 0.01), 3)
            start = min(start, max(s0, end - 0.02))
            if cues:
                start = max(start, cues[-1]["end"] + 0.01)
            end = round(max(end, start + 0.02), 3)
        start = round(start, 3)
        cue = {
            "start": start,
            "end": end,
            "text": " ".join(x["word"] for x in ch),
            "style": "normal",
            "size_frac": size_frac,
            "color": [255, 255, 255, 255],
            "active_color": "#FFFFFF",
            "accent": "#FFFFFF",
            "highlight_scale": 1.0,
            "stroke_width_frac": 0.07,
            "words": [
                {
                    "word": x["word"],
                    "start": round(max(start, min(x["start"], end - 0.02)), 3),
                    "end": round(max(start + 0.02, min(x["end"], end)), 3),
                }
                for x in ch
            ],
        }
        explicit_y = next((x.get("y") for x in ch if x.get("y") is not None), None)
        if explicit_y is not None:
            cue["y"] = float(explicit_y)
        cues.append(cue)
    return cues


def main():
    ap = argparse.ArgumentParser(description="Deterministically build 100%-coverage clean minimal all-white subtitles[] from words.json.")
    ap.add_argument("words_json", help="Path to aligned words.json")
    ap.add_argument("--blueprint", default=None, help="Optional animation_blueprint.json to lock cues inside scene windows")
    ap.add_argument("--format", choices=["A", "C"], default="A", help="Video format (A=9:16 portrait Short, C=16:9 landscape Long-Form)")
    ap.add_argument("--max-words", type=int, default=None, help="Max words per cue (default 2 for Format A Shorts, 4 for Format C)")
    ap.add_argument("--max-chars", type=int, default=None, help="Max characters per cue (default 13 for Format A, 36 for Format C)")
    ap.add_argument("--out", required=True, help="Output JSON path (or '-' for stdout)")
    args = ap.parse_args()

    portrait = args.format == "A"
    max_words = args.max_words if args.max_words is not None else (2 if portrait else 4)
    max_chars = args.max_chars if args.max_chars is not None else (13 if portrait else 36)
    words = load_words(args.words_json)
    windows = load_scene_windows(args.blueprint)
    cues = build_cues(words, portrait=portrait, max_words=max_words, max_chars=max_chars, scene_windows=windows)

    if args.out == "-":
        print(json.dumps(cues, indent=2))
    else:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(cues, f, indent=2)
        end_t = cues[-1]["end"] if cues else 0.0
        print(f"Built {len(cues)} subtitle cues covering {len(words)} words (0.00s..{end_t:.2f}s) -> {args.out}")


if __name__ == "__main__":
    main()
