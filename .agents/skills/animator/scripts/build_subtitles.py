#!/usr/bin/env python3
"""
build_subtitles.py - Deterministic zero-token subtitle compiler from words.json.

Eliminates LLM subtitle truncation, mid-video caption gaps, and cross-scene subtitle
bleed by grouping 100% of aligned spoken words from words.json into crisp, non-overlapping
rhythmic subtitle cues that hard-break cleanly at scene cut boundaries when --scenes is given.

Usage:
  python .agents/skills/animator/scripts/build_subtitles.py projects/<slug>/words.json \
         --format A --scenes projects/<slug>/animation_blueprint.json \
         --out projects/<slug>/subtitles_seed.json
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


def load_scene_bounds(path: str) -> list[tuple[float, float]]:
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    raw = data.get("scenes") if isinstance(data, dict) else data
    bounds = []
    for s in (raw or []):
        if isinstance(s, dict) and "start" in s and "end" in s:
            bounds.append((float(s["start"]), float(s["end"])))
    bounds.sort(key=lambda x: x[0])
    return bounds


def _scene_index_for_word(w: dict, scene_bounds: list[tuple[float, float]]) -> int:
    if not scene_bounds:
        return 0
    mid = 0.5 * (w["start"] + w["end"])
    for idx, (s0, s1) in enumerate(scene_bounds):
        if s0 - 0.001 <= mid < s1:
            return idx
    best_i = 0
    best_d = 1e9
    for idx, (s0, s1) in enumerate(scene_bounds):
        d = min(abs(mid - s0), abs(mid - s1))
        if d < best_d:
            best_d = d
            best_i = idx
    return best_i


def build_cues(
    words: list[dict],
    portrait: bool = True,
    max_words: int = 2,
    max_chars: int = 16,
    pause_break_s: float = 0.45,
    scene_bounds: list[tuple[float, float]] | None = None,
) -> list[dict]:
    if not words:
        return []
    size_frac = 0.052 if portrait else 0.048
    y_pos = 0.74 if portrait else 0.87
    sbounds = scene_bounds or []

    tagged = [dict(w, _sidx=_scene_index_for_word(w, sbounds)) for w in words]

    chunks: list[list[dict]] = []
    cur: list[dict] = []
    for w in tagged:
        if cur:
            prev = cur[-1]
            gap = w["start"] - prev["end"]
            cur_text = " ".join(x["word"] for x in cur)
            cand_text = f"{cur_text} {w['word']}"
            scene_changed = bool(sbounds) and (w["_sidx"] != prev["_sidx"])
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
        cur.append(w)
    if cur:
        chunks.append(cur)

    # Merge orphan 1-word trailing/mid chunks when safe (NEVER across a scene cut)
    merged: list[list[dict]] = []
    for ch in chunks:
        same_scene = (not sbounds) or (merged and ch[0]["_sidx"] == merged[-1][-1]["_sidx"])
        if (
            len(ch) == 1
            and merged
            and same_scene
            and len(merged[-1]) < max_words
            and (ch[0]["start"] - merged[-1][-1]["end"]) < 0.35
            and len(" ".join(x["word"] for x in merged[-1] + ch)) <= max_chars + 2
            and not re.search(r"[.!?]$", merged[-1][-1]["word"])
        ):
            merged[-1].extend(ch)
        else:
            merged.append(ch)

    cues: list[dict] = []
    for idx, ch in enumerate(merged):
        start = ch[0]["start"]
        end = ch[-1]["end"]
        sidx = ch[0]["_sidx"]
        if sbounds and 0 <= sidx < len(sbounds):
            sc_start, sc_end = sbounds[sidx]
            if start < sc_start:
                start = sc_start
            if end > sc_end - 0.01:
                end = max(start + 0.08, round(sc_end - 0.01, 3))
        if idx + 1 < len(merged):
            next_start = merged[idx + 1][0]["start"]
            if end > next_start - 0.01:
                end = max(start + 0.08, round(next_start - 0.01, 3))
        cue_end = round(max(end, start + 0.08), 3)
        cues.append({
            "start": round(start, 3),
            "end": cue_end,
            "text": " ".join(x["word"] for x in ch),
            "style": "normal",
            "size_frac": size_frac,
            "y": y_pos,
            "words": [
                {"word": x["word"], "start": max(round(start, 3), x["start"]), "end": min(x["end"], cue_end)}
                for x in ch
            ],
        })
    return cues


def main():
    ap = argparse.ArgumentParser(description="Deterministically build 100%-coverage, scene-locked subtitles[] from words.json.")
    ap.add_argument("words_json", help="Path to aligned words.json")
    ap.add_argument("--format", choices=["A", "B", "C"], default="A", help="Video format (A=9:16 portrait, B/C=16:9 landscape)")
    ap.add_argument("--max-words", type=int, default=None, help="Max words per cue (default 2 for Format A Shorts, 4 for Format B/C)")
    ap.add_argument("--max-chars", type=int, default=None, help="Max characters per cue (default 16 for Format A, 36 for Format B/C)")
    ap.add_argument("--scenes", default=None, help="Optional blueprint or scenes.json path to hard-break cues at scene boundaries")
    ap.add_argument("--out", required=True, help="Output JSON path (or '-' for stdout)")
    args = ap.parse_args()

    portrait = args.format == "A"
    max_words = args.max_words if args.max_words is not None else (2 if portrait else 4)
    max_chars = args.max_chars if args.max_chars is not None else (16 if portrait else 36)
    words = load_words(args.words_json)
    scene_bounds = load_scene_bounds(args.scenes) if args.scenes else None
    cues = build_cues(words, portrait=portrait, max_words=max_words, max_chars=max_chars, scene_bounds=scene_bounds)

    if args.out == "-":
        print(json.dumps(cues, indent=2))
    else:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(cues, f, indent=2)
        end_t = cues[-1]["end"] if cues else 0.0
        extra = f" (scene-locked across {len(scene_bounds)} scenes)" if scene_bounds else ""
        print(f"Built {len(cues)} subtitle cues covering {len(words)} words (0.00s..{end_t:.2f}s){extra} -> {args.out}")


if __name__ == "__main__":
    main()
