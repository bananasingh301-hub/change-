#!/usr/bin/env python3
"""
youtube_research.py - Live YouTube Data API v3 demand, outlier-ratio & format-gap checker for topic-selector.

Automatically loads the API key from:
  1. --api-key CLI argument
  2. Environment variables: YOUTUBE_API_KEY_shivansh or YOUTUBE_API_KEY
  3. Local key files in CWD, repo root, or E:\\google vids:
     YOUTUBE_API_KEY_shivansh, YOUTUBE_API_KEY_shivansh.txt, YOUTUBE_API_KEY, .env

If no API key is present (e.g., cloud sandbox), exits cleanly with JSON status "no_api_key"
so the caller can fall back to youtube_mcp:search + google:search.
"""
import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

KEY_ENV_NAMES = ("YOUTUBE_API_KEY_shivansh", "YOUTUBE_API_KEY")
KEY_FILENAMES = (
    "YOUTUBE_API_KEY_shivansh",
    "YOUTUBE_API_KEY_shivansh.txt",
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
    search_dirs.extend([
        Path.cwd(),
        repo_root,
        Path(r"E:\google vids"),
    ])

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


def search_topic(query: str, api_key: str, max_results: int = 10) -> dict:
    sr = yt_get(
        "search",
        {
            "part": "snippet",
            "q": query,
            "type": "video",
            "maxResults": min(max(1, max_results), 25),
            "order": "relevance",
            "key": api_key,
        },
    )
    video_ids = [
        item["id"]["videoId"]
        for item in sr.get("items", [])
        if isinstance(item.get("id"), dict) and item["id"].get("videoId")
    ]
    if not video_ids:
        return {
            "status": "ok",
            "query": query,
            "total_checked": 0,
            "shorts_count": 0,
            "long_count": 0,
            "max_short_views": 0,
            "max_long_views": 0,
            "max_outlier_ratio": 0.0,
            "shorts_saturated": False,
            "videos": [],
        }

    vr = yt_get(
        "videos",
        {
            "part": "snippet,statistics,contentDetails",
            "id": ",".join(video_ids),
            "key": api_key,
        },
    )

    # Fetch channel subscriber counts to compute true Outlier Ratio (views / subscribers)
    channel_ids = sorted({
        item.get("snippet", {}).get("channelId", "")
        for item in vr.get("items", [])
        if item.get("snippet", {}).get("channelId")
    })
    subs_map: dict[str, int] = {}
    if channel_ids:
        cr = yt_get(
            "channels",
            {
                "part": "statistics",
                "id": ",".join(channel_ids),
                "key": api_key,
            },
        )
        for ch in cr.get("items", []):
            cid = ch.get("id")
            sc = int(ch.get("statistics", {}).get("subscriberCount", 0) or 0)
            if cid:
                subs_map[cid] = sc

    videos = []
    for item in vr.get("items", []):
        snip = item.get("snippet", {})
        stats = item.get("statistics", {})
        cd = item.get("contentDetails", {})
        dur_s = parse_iso_duration(cd.get("duration", ""))
        views = int(stats.get("viewCount", 0) or 0)
        title = snip.get("title", "")
        desc = snip.get("description", "")
        cid = snip.get("channelId", "")
        subs = subs_map.get(cid, 0)
        outlier_ratio = round(views / max(subs, 1), 2) if subs > 0 else 0.0

        # Modern YouTube Shorts support up to 180s; classify <=61s OR <=180s tagged #short
        is_short = (0 < dur_s <= 61) or (0 < dur_s <= 180 and "#short" in f"{title} {desc}".lower())
        videos.append({
            "video_id": item.get("id"),
            "title": title,
            "channel": snip.get("channelTitle", ""),
            "subscribers": subs,
            "published_at": (snip.get("publishedAt") or "")[:10],
            "duration_s": dur_s,
            "format": "Short" if is_short else "Long",
            "views": views,
            "outlier_ratio": outlier_ratio,
            "url": f"https://www.youtube.com/watch?v={item.get('id')}",
        })

    videos.sort(key=lambda x: x["views"], reverse=True)
    shorts = [v for v in videos if v["format"] == "Short"]
    longs = [v for v in videos if v["format"] == "Long"]
    high_view_shorts = [v for v in shorts if v["views"] >= 500_000]
    best_outlier = max(videos, key=lambda v: v["outlier_ratio"], default=None)

    return {
        "status": "ok",
        "query": query,
        "total_checked": len(videos),
        "shorts_count": len(shorts),
        "long_count": len(longs),
        "max_short_views": max((v["views"] for v in shorts), default=0),
        "max_long_views": max((v["views"] for v in longs), default=0),
        "max_outlier_ratio": best_outlier["outlier_ratio"] if best_outlier else 0.0,
        "best_outlier_title": best_outlier["title"] if best_outlier else "",
        "shorts_saturated": len(high_view_shorts) >= 2,
        "videos": videos,
    }


def main():
    ap = argparse.ArgumentParser(description="Check YouTube demand, outlier ratio & Shorts/Long format gaps via Data API v3.")
    ap.add_argument("query", help="Topic search query")
    ap.add_argument("--max", type=int, default=10, help="Max results to fetch (default 10)")
    ap.add_argument("--api-key", default=None, help="Optional explicit YouTube Data API v3 key")
    ap.add_argument("--config-dir", default=None, help="Optional directory containing YOUTUBE_API_KEY_shivansh")
    ap.add_argument("--out", default=None, help="Optional JSON output path")
    args = ap.parse_args()

    api_key, source = resolve_api_key(args.api_key, args.config_dir)
    if not api_key:
        fallback = {
            "status": "no_api_key",
            "query": args.query,
            "fallback": "Use youtube_mcp:search + google:search for live Shorts saturation and web demand verification.",
        }
        print(json.dumps(fallback, indent=2))
        return

    result = search_topic(args.query, api_key, max_results=args.max)
    result["key_source"] = source
    payload = json.dumps(result, indent=2)
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(payload)
        print(f"Saved YouTube research for '{args.query}' ({result['total_checked']} videos) -> {args.out}")
    else:
        print(payload)


if __name__ == "__main__":
    main()
