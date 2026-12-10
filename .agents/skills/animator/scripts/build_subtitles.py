#!/usr/bin/env python3
"""
build_subtitles.py - Deterministic zero-token subtitle compiler from words.json.

Eliminates LLM subtitle truncation and mid-video caption gaps by grouping 100% of
aligned spoken words from words.json into crisp, non-overlapping rhythmic subtitle cues
(default 1-2 words for fast-paced Format A Shorts, 3-4 words for Format B/C Long-form).

Usage:
  python .agents/skills/animator/scripts/build_subtitles.py projects/<slug>/words.json \
         --format A --out projects/<slug>/subtitles_seed.json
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


def build_cues(
    words: list[dict],
    portrait: bool = True,
    max_words: int = 2,
    max_chars: int = 16,
    pause_break_s: float = 0.45,
) -> list[dict]:
    if not words:
        return []
    size_frac = 0.052 if portrait else 0.048
    y_pos = 0.74 if portrait else 0.87

    chunks: list[list[dict]] = []
    cur: list[dict] = []
    for w in words:
        if cur:
            prev = cur[-1]
            gap = w["start"] - prev["end"]
            cur_text = " ".join(x["word"] for x in cur)
            cand_text = f"{cur_text} {w['word']}"
            should_break = (
                len(cur) >= max_words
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

    # Merge orphan 1-word trailing/mid chunks when safe
    merged: list[list[dict]] = []
    for ch in chunks:
        if (
            len(ch) == 1
            and merged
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
        if idx + 1 < len(merged):
            next_start = merged[idx + 1][0]["start"]
            if end > next_start - 0.01:
                end = max(start + 0.08, round(next_start - 0.01, 3))
        cues.append({
            "start": round(start, 3),
            "end": round(max(end, start + 0.12), 3),
            "text": " ".join(x["word"] for x in ch),
            "style": "normal",
            "size_frac": size_frac,
            "y": y_pos,
            "words": [
                {"word": x["word"], "start": x["start"], "end": min(x["end"], round(max(end, start + 0.12), 3))}
                for x in ch
            ],
        })
    return cues


def main():
    ap = argparse.ArgumentParser(description="Deterministically build 100%-coverage subtitles[] from words.json.")
    ap.add_argument("words_json", help="Path to aligned words.json")
    ap.add_argument("--format", choices=["A", "B", "C"], default="A", help="Video format (A=9:16 portrait, B/C=16:9 landscape)")
    ap.add_argument("--max-words", type=int, default=None, help="Max words per cue (default 2 for Format A Shorts, 4 for Format B/C)")
    ap.add_argument("--max-chars", type=int, default=None, help="Max characters per cue (default 16 for Format A, 36 for Format B/C)")
    ap.add_argument("--out", required=True, help="Output JSON path (or '-' for stdout)")
    args = ap.parse_args()

    portrait = args.format == "A"
    max_words = args.max_words if args.max_words is not None else (2 if portrait else 4)
    max_chars = args.max_chars if args.max_chars is not None else (16 if portrait else 36)
    words = load_words(args.words_json)
    cues = build_cues(words, portrait=portrait, max_words=max_words, max_chars=max_chars)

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
