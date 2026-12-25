#!/usr/bin/env python3
"""
youtube_research.py - Live YouTube Data API v3 saturation, proven-demand outlier & covered-topic checker for topic-selector.

Rules:
  1. Checks covered_topics.md first: if the topic was already covered, immediately returns decision="DROP" (already_covered).
  2. Runs 3 distinct keyword searches for the same topic and deduplicates by video_id.
  3. Drops the topic (decision="DROP") if EITHER:
     - More than 2 (> 2) animated/explainer Shorts on that exact topic were published within the last 6 months (183 days), OR
     - 5 or more (>= 5) all-time animated/explainer videos already exist on that exact topic (all-time cliché cap).
  4. Flags proven_demand_outlier=True ("[PROVEN DEMAND: 1M+ OUTLIER]") when a non-saturated topic has
     1 to 2 dedicated video(s) with >= 1,000,000 views, signaling proven unconsumed demand.

Loads the API key from:
  1. --api-key CLI argument
  2. Environment variable: YOUTUBE_API_KEY
  3. Local key files in CWD or repo root: YOUTUBE_API_KEY, YOUTUBE_API_KEY.txt, .env
"""
import argparse
import datetime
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
ANIMATED_EXPLAINER_HINTS = (
    "animat",
    "animated explainer",
    "explainer video",
    "motion graphics",
    "stickman",
    "stick figure",
    "2d animation",
    "3d animation",
    "cartoon",
    "collage",
    "kurzgesagt",
    "infographics",
    "infographic show",
    "sketch animation",
    "doodle animation",
)
STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "about", "into", "over",
    "when", "what", "how", "why", "who", "did", "was", "were", "are", "shorts",
    "short", "story", "explained", "video", "youtube", "true", "absurd",
}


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


def _tokens(text: str) -> set[str]:
    return {
        w for w in re.findall(r"[a-z0-9]+", (text or "").lower())
        if len(w) >= 3 and w not in STOPWORDS
    }


def check_covered_topics(queries: list[str], covered_path: Path | None = None) -> str | None:
    """Return matching line from covered_topics.md if this topic was already PRODUCED."""
    if covered_path is None:
        repo_root = Path(__file__).resolve().parents[4]
        covered_path = repo_root / "covered_topics.md"
    if not covered_path.is_file():
        return None
    q_tokens = _tokens(" ".join(queries))
    if not q_tokens:
        return None
    generic_noise = {"produced", "short", "shorts", "video", "story", "secret", "hidden", "world", "people", "history", "format"}
    q_core = q_tokens - generic_noise
    if not q_core:
        q_core = q_tokens
    q_slug = "_".join(sorted(q_core))
    for raw in covered_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw.strip()
        if "PRODUCED" not in line.upper():
            continue
        l_tokens = _tokens(line) - generic_noise
        if not l_tokens:
            continue
        overlap = q_core & l_tokens
        if (len(q_core) == 1 and q_core <= l_tokens) or (len(overlap) >= 2 and len(overlap) / max(1, min(len(q_core), len(l_tokens))) >= 0.5) or (q_slug and q_slug in line.lower()):
            return line
    return None


def parse_iso_duration(iso_str: str) -> int:
    m = ISO_DUR_RE.match(iso_str or "")
    if not m:
        return 0
    h = int(m.group(1) or 0)
    mn = int(m.group(2) or 0)
    s = int(m.group(3) or 0)
    return h * 3600 + mn * 60 + s


def is_recent_date(published_at: str, max_age_days: int = 183, today: datetime.date | None = None) -> bool:
    """Return True if published_at (YYYY-MM-DD...) is within max_age_days (default 6 months)."""
    if not published_at or len(published_at) < 10:
        return False
    try:
        pub = datetime.date.fromisoformat(published_at[:10])
    except ValueError:
        return False
    ref = today or datetime.date.today()
    age_days = max(0, (ref - pub).days)
    return age_days <= max_age_days


def is_animated_explainer(title: str, desc: str, channel: str) -> bool:
    blob = f"{title} {desc} {channel}".lower()
    return any(hint in blob for hint in ANIMATED_EXPLAINER_HINTS)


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
    fallbacks = [f"{base} animated shorts", f"{base} hidden secret shorts", f"{base} explained shorts"]
    for fb in fallbacks:
        if len(out) >= 3:
            break
        if fb not in out:
            out.append(fb)
    return out[:3]


def evaluate_videos(videos: list[dict], max_age_days: int = 183, today: datetime.date | None = None) -> dict:
    """Apply dual saturation gate and detect proven-demand 1M+ single-video outliers."""
    recent_animated_shorts = []
    for v in videos:
        recent = is_recent_date(v.get("published_at", ""), max_age_days=max_age_days, today=today)
        anim = is_animated_explainer(v.get("title", ""), v.get("description", ""), v.get("channel", ""))
        v["is_recent_6m"] = recent
        v["is_animated_explainer"] = anim
        if v.get("format") == "Short" and recent and anim:
            recent_animated_shorts.append(v)

    all_time_animated = [v for v in videos if v.get("is_animated_explainer")]
    saturated = (len(recent_animated_shorts) > 2) or (len(all_time_animated) >= 5)
    million_view_videos = [v for v in videos if int(v.get("views", 0) or 0) >= 1_000_000]
    proven_demand_outlier = (not saturated) and (1 <= len(million_view_videos) <= 2)

    if saturated:
        reason = (
            f"{len(recent_animated_shorts)} recent animated Shorts (> 2 limit) or "
            f"{len(all_time_animated)} all-time animated explainers (>= 5 cliché cap)"
        )
    elif proven_demand_outlier:
        reason = (
            f"[PROVEN DEMAND: 1M+ OUTLIER] {len(million_view_videos)} lone 1M+ view video(s) with low saturation "
            f"({len(recent_animated_shorts)} <= 2 recent animated Shorts AND {len(all_time_animated)} < 5 all-time animated explainers)"
        )
    else:
        reason = (
            f"Within saturation threshold ({len(recent_animated_shorts)} <= 2 recent animated Shorts in last 6 months "
            f"AND {len(all_time_animated)} < 5 all-time animated explainers)"
        )

    return {
        "total_unique_videos": len(videos),
        "shorts_count": sum(1 for v in videos if v.get("format") == "Short"),
        "long_count": sum(1 for v in videos if v.get("format") == "Long"),
        "recent_animated_shorts_count": len(recent_animated_shorts),
        "all_time_animated_explainers_count": len(all_time_animated),
        "million_view_videos_count": len(million_view_videos),
        "proven_demand_outlier": proven_demand_outlier,
        "max_age_days": max_age_days,
        "saturated": saturated,
        "decision": "DROP" if saturated else "PASS",
        "reason": reason,
    }


def search_topic_multi(queries: list[str], api_key: str, max_results: int = 8, max_age_days: int = 183) -> dict:
    """Run 3 keyword searches for the same topic, deduplicate video IDs, and apply dual saturation gate."""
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

    # Dedicated 6-month Shorts saturation API request so recent Shorts aren't crowded out by old hits
    published_after = (
        datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=max(1, int(max_age_days)))
    ).strftime("%Y-%m-%dT%H:%M:%SZ")
    sr_recent = yt_get(
        "search",
        {
            "part": "snippet",
            "q": f"{query_list[0]} shorts",
            "type": "video",
            "videoDuration": "short",
            "publishedAfter": published_after,
            "maxResults": min(max(1, max_results), 25),
            "order": "relevance",
            "key": api_key,
        },
    )
    recent_ids = [
        item["id"]["videoId"]
        for item in sr_recent.get("items", [])
        if isinstance(item.get("id"), dict) and item["id"].get("videoId")
    ]
    per_query_counts[f"{query_list[0]} [recent_6m_shorts]"] = len(recent_ids)
    for vid in recent_ids:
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
            "recent_animated_shorts_count": 0,
            "all_time_animated_explainers_count": 0,
            "million_view_videos_count": 0,
            "proven_demand_outlier": False,
            "max_age_days": max_age_days,
            "saturated": False,
            "decision": "PASS",
            "reason": "No matching videos found",
            "videos": [],
        }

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
            "description": desc[:300],
            "channel": snip.get("channelTitle", ""),
            "published_at": (snip.get("publishedAt") or "")[:10],
            "duration_s": dur_s,
            "format": "Short" if is_short else "Long",
            "views": views,
            "url": f"https://www.youtube.com/watch?v={item.get('id')}",
        })

    videos.sort(key=lambda x: x["views"], reverse=True)
    summary = evaluate_videos(videos, max_age_days=max_age_days)
    return {
        "status": "ok",
        "queries": query_list,
        "per_query_counts": per_query_counts,
        **summary,
        "videos": videos,
    }


def main():
    ap = argparse.ArgumentParser(
        description="Check covered_topics.md and run 3 keyword searches on YouTube Data API v3; drop if > 2 recent (<= 6 mo) animated Shorts OR >= 5 all-time animated explainers exist."
    )
    ap.add_argument("queries", nargs="+", help="1 to 3 keyword queries for the same topic (auto-expands to 3 if fewer given)")
    ap.add_argument("--max", type=int, default=8, help="Max results per query (default 8)")
    ap.add_argument("--months", type=float, default=6.0, help="Recency window in months (default 6.0 = 183 days)")
    ap.add_argument("--format", choices=["A", "C"], default="A", help="Video format preset: A (Shorts, default) or C (Long-form)")
    ap.add_argument("--covered-file", default=None, help="Optional path to covered_topics.md")
    ap.add_argument("--api-key", default=None, help="Optional explicit YouTube Data API v3 key")
    ap.add_argument("--config-dir", default=None, help="Optional directory containing YOUTUBE_API_KEY")
    ap.add_argument("--out", default=None, help="Optional JSON output path")
    args = ap.parse_args()

    def _emit(data: dict, summary: str | None = None) -> None:
        payload_data = dict(data)
        payload_data.setdefault("target_format", args.format)
        payload = json.dumps(payload_data, indent=2)
        if args.out:
            os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
            with open(args.out, "w", encoding="utf-8") as f:
                f.write(payload)
            print(summary or f"Saved YouTube check ({data.get('decision', data.get('status'))}) -> {args.out}")
        else:
            print(payload)

    covered_hit = check_covered_topics(args.queries, Path(args.covered_file) if args.covered_file else None)
    if covered_hit:
        _emit({
            "status": "ok",
            "queries": build_three_queries(args.queries),
            "decision": "DROP",
            "reason": f"already_covered: {covered_hit}",
            "saturated": True,
        }, f"Saved YouTube saturation check (already_covered -> DROP) -> {args.out}")
        return

    api_key, source = resolve_api_key(args.api_key, args.config_dir)
    max_age_days = max(1, int(round(args.months * 30.5)))
    if not api_key:
        _emit({
            "status": "no_api_key",
            "queries": build_three_queries(args.queries),
            "max_age_days": max_age_days,
            "fallback": "Run 3 different keyword searches via youtube_mcp:search + google:search; drop if > 2 animated/explainer Shorts were posted in the last 6 months OR >= 5 all-time animated explainers exist; prioritize if 1-2 lone video(s) hit 1M+ views.",
        }, f"Saved YouTube fallback check (no_api_key) -> {args.out}")
        return

    result = search_topic_multi(args.queries, api_key, max_results=args.max, max_age_days=max_age_days)
    result["key_source"] = source
    outlier_tag = " [PROVEN DEMAND: 1M+ OUTLIER]" if result.get("proven_demand_outlier") else ""
    _emit(
        result,
        f"Saved YouTube saturation check ({result['recent_animated_shorts_count']} recent animated Shorts, "
        f"{result['all_time_animated_explainers_count']} all-time animated explainers -> {result['decision']}{outlier_tag}) -> {args.out}",
    )


if __name__ == "__main__":
    main()
