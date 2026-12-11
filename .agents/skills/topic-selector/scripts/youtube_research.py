#!/usr/bin/env python3
"""
youtube_research.py - Live YouTube Data API v3 saturation checker for topic-selector.

Runs 3 distinct keyword searches for the same topic, deduplicates matching videos by video_id,
and flags the topic as saturated ("decision": "DROP") if more than 2 videos already exist about it.

Loads the API key from:
  1. --api-key CLI argument
  2. Environment variable: YOUTUBE_API_KEY
  3. Local key files in CWD or repo root: YOUTUBE_API_KEY, YOUTUBE_API_KEY.txt, .env

If no API key is present, exits cleanly with JSON status "no_api_key" so the caller can fall back
to youtube_mcp:search + google:search using the same 3-keyword saturation rule.
"""
import argparse
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

KEY_ENV_NAMES = ("YOUTUBE_API_KEY",)
KEY_FILENAMES = (
    "YOUTUBE_API_KEY",
    "YOUTUBE_API_KEY.txt",
    ".env",
)
ISO_DUR_RE = re.compile(r"^PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?$")


def _extract_key_from_text(text: str) -> str | None:
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" in line:
            k, v = line.split("=", 1)
            if k.strip() in KEY_ENV_NAMES:
                val = v.strip().strip('"').strip("'")
                if val:
                    return val
        elif re.match(r"^[A-Za-z0-9_\-]{25,80}$", line):
            return line
    return None


def resolve_api_key(cli_key: str | None = None, config_dir: str | None = None) -> tuple[str | None, str]:
    if cli_key and cli_key.strip():
        return cli_key.strip(), "cli"
    for env_name in KEY_ENV_NAMES:
        val = os.environ.get(env_name, "").strip()
        if val:
            return val, f"env:{env_name}"

    repo_root = Path(__file__).resolve().parents[4]
    search_dirs: list[Path] = []
    if config_dir:
        search_dirs.append(Path(config_dir))
    search_dirs.extend([Path.cwd(), repo_root])

    seen = set()
    for d in search_dirs:
        key_d = str(d).lower()
        if key_d in seen or not d.exists():
            continue
        seen.add(key_d)
        for fname in KEY_FILENAMES:
            fpath = d / fname
            if fpath.is_file():
                try:
                    found = _extract_key_from_text(fpath.read_text(encoding="utf-8", errors="ignore"))
                    if found:
                        return found, f"file:{fpath}"
                except OSError:
                    continue
    return None, "missing"


def parse_iso_duration(iso_str: str) -> int:
    m = ISO_DUR_RE.match(iso_str or "")
    if not m:
        return 0
    h = int(m.group(1) or 0)
    mn = int(m.group(2) or 0)
    s = int(m.group(3) or 0)
    return h * 3600 + mn * 60 + s


def yt_get(endpoint: str, params: dict) -> dict:
    url = f"https://www.googleapis.com/youtube/v3/{endpoint}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="ignore")
        raise RuntimeError(f"YouTube API HTTP {exc.code}: {body[:400]}") from exc


def build_three_queries(queries: list[str]) -> list[str]:
    """Ensure exactly 3 distinct keyword queries about the same topic."""
    cleaned = [q.strip() for q in queries if q and q.strip()]
    if not cleaned:
        return []
    base = cleaned[0]
    out = list(dict.fromkeys(cleaned))
    fallbacks = [f"{base} shorts", f"{base} story", f"{base} explained"]
    for fb in fallbacks:
        if len(out) >= 3:
            break
        if fb not in out:
            out.append(fb)
    return out[:3]


def search_topic_multi(queries: list[str], api_key: str, max_results: int = 8) -> dict:
    """Run 3 keyword searches for the same topic, deduplicate video IDs, and drop if > 2 videos exist."""
    query_list = build_three_queries(queries)
    seen_ids: list[str] = []
    seen_set: set[str] = set()
    per_query_counts: dict[str, int] = {}

    for q in query_list:
        sr = yt_get(
            "search",
            {
                "part": "snippet",
                "q": q,
                "type": "video",
                "maxResults": min(max(1, max_results), 25),
                "order": "relevance",
                "key": api_key,
            },
        )
        ids = [
            item["id"]["videoId"]
            for item in sr.get("items", [])
            if isinstance(item.get("id"), dict) and item["id"].get("videoId")
        ]
        per_query_counts[q] = len(ids)
        for vid in ids:
            if vid not in seen_set:
                seen_set.add(vid)
                seen_ids.append(vid)

    if not seen_ids:
        return {
            "status": "ok",
            "queries": query_list,
            "per_query_counts": per_query_counts,
            "total_unique_videos": 0,
            "shorts_count": 0,
            "long_count": 0,
            "saturated": False,
            "decision": "PASS",
            "videos": [],
        }

    # Fetch metadata in chunks of 50
    items_all = []
    for i in range(0, len(seen_ids), 50):
        vr = yt_get(
            "videos",
            {
                "part": "snippet,statistics,contentDetails",
                "id": ",".join(seen_ids[i:i + 50]),
                "key": api_key,
            },
        )
        items_all.extend(vr.get("items", []))

    videos = []
    for item in items_all:
        snip = item.get("snippet", {})
        stats = item.get("statistics", {})
        cd = item.get("contentDetails", {})
        dur_s = parse_iso_duration(cd.get("duration", ""))
        views = int(stats.get("viewCount", 0) or 0)
        title = snip.get("title", "")
        desc = snip.get("description", "")
        is_short = (0 < dur_s <= 61) or (0 < dur_s <= 180 and "#short" in f"{title} {desc}".lower())
        videos.append({
            "video_id": item.get("id"),
            "title": title,
            "channel": snip.get("channelTitle", ""),
            "published_at": (snip.get("publishedAt") or "")[:10],
            "duration_s": dur_s,
            "format": "Short" if is_short else "Long",
            "views": views,
            "url": f"https://www.youtube.com/watch?v={item.get('id')}",
        })

    videos.sort(key=lambda x: x["views"], reverse=True)
    shorts = [v for v in videos if v["format"] == "Short"]
    longs = [v for v in videos if v["format"] == "Long"]
    saturated = len(videos) > 2

    return {
        "status": "ok",
        "queries": query_list,
        "per_query_counts": per_query_counts,
        "total_unique_videos": len(videos),
        "shorts_count": len(shorts),
        "long_count": len(longs),
        "saturated": saturated,
        "decision": "DROP" if saturated else "PASS",
        "videos": videos,
    }


def main():
    ap = argparse.ArgumentParser(
        description="Run 3 distinct keyword searches on YouTube Data API v3; drop topic if > 2 videos exist."
    )
    ap.add_argument("queries", nargs="+", help="1 to 3 keyword queries for the same topic (auto-expands to 3 if fewer given)")
    ap.add_argument("--max", type=int, default=8, help="Max results per query (default 8)")
    ap.add_argument("--api-key", default=None, help="Optional explicit YouTube Data API v3 key")
    ap.add_argument("--config-dir", default=None, help="Optional directory containing YOUTUBE_API_KEY")
    ap.add_argument("--out", default=None, help="Optional JSON output path")
    args = ap.parse_args()

    api_key, source = resolve_api_key(args.api_key, args.config_dir)
    if not api_key:
        fallback = {
            "status": "no_api_key",
            "queries": build_three_queries(args.queries),
            "fallback": "Run 3 different keyword searches via youtube_mcp:search + google:search; drop the topic if > 2 videos already exist.",
        }
        print(json.dumps(fallback, indent=2))
        return

    result = search_topic_multi(args.queries, api_key, max_results=args.max)
    result["key_source"] = source
    payload = json.dumps(result, indent=2)
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(payload)
        print(f"Saved YouTube saturation check ({result['total_unique_videos']} unique videos -> {result['decision']}) -> {args.out}")
    else:
        print(payload)


if __name__ == "__main__":
    main()
