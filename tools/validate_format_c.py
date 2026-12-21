#!/usr/bin/env python3
"""
validate_format_c.py - Deterministic Format C (8-10 min Long-Form) blueprint validator.

Enforces v3.0 Format C hard rules from GEMINI.md and docs/FORMAT_C_SPEC.md:
  1. Rejects retired Format B blueprints.
  2. Target runtime: 8-10 minutes (480-600s) at 1920x1080 (16:9).
  3. Pacing ceilings: standard scenes <= 4.0s; rich animated beats <= 4.5s (hold_ceiling_s <= 4.5).
  4. Max 3 uses per DSLR location/plate across the entire video (4th use = hard ERROR).
  5. Mandatory 1 hero video clip (min 3s, 360p, 1 take only, Omni 1.2 Flash) per minute of video,
     with at least 1 hero clip landing inside every 60-second bucket (including a final partial
     minute >= 30s).

Usage:
  python tools/validate_format_c.py projects/<slug>/animation_blueprint.json
"""
import argparse
import collections
import json
import math
import sys
from pathlib import Path

FORMAT_C_STD_CEILING_S = 4.0
FORMAT_C_RICH_CEILING_S = 4.5
FORMAT_C_MAX_PLATE_USES = 3
FORMAT_C_MIN_RUNTIME_S = 480.0
FORMAT_C_MAX_RUNTIME_S = 600.0
FORMAT_C_MIN_HERO_CLIP_S = 3.0


def _iter_panels(scene: dict) -> list[tuple[str, dict]]:
    sid = str(scene.get("id") or "scene")
    ss = scene.get("split_screen")
    if isinstance(ss, dict):
        out = []
        for k in ("top", "bottom", "left", "right"):
            if isinstance(ss.get(k), dict):
                out.append((f"{sid}:{k}", ss[k]))
        if not out:
            for i, p in enumerate(ss.get("panels") or []):
                if isinstance(p, dict):
                    out.append((f"{sid}:panel_{i}", p))
        return out
    return [(sid, scene)]


def _extract_hero_clip_meta(scene: dict) -> list[dict]:
    found: list[dict] = []
    for key in ("hero_clip", "video_clip"):
        val = scene.get(key)
        if val:
            found.append(val if isinstance(val, dict) else {"enabled": True})
    if not found and str(scene.get("kind") or "").lower() == "hero_clip":
        found.append({"enabled": True})
    for _, panel in _iter_panels(scene):
        for key in ("hero_clip", "video_clip"):
            val = panel.get(key)
            if val and val not in found:
                found.append(val if isinstance(val, dict) else {"enabled": True})
        for a in panel.get("actors") or []:
            if not isinstance(a, dict):
                continue
            for key in ("hero_clip", "video_clip"):
                val = a.get(key)
                if val:
                    found.append(val if isinstance(val, dict) else {"enabled": True})
            if str(a.get("kind") or "").lower() == "video_clip":
                found.append(a)
    return found


def _is_hero_clip_scene(scene: dict) -> bool:
    return bool(_extract_hero_clip_meta(scene))


def _has_rich_motion(scene: dict) -> bool:
    if _is_hero_clip_scene(scene):
        return True
    for _, panel in _iter_panels(scene):
        if panel.get("cards") or panel.get("living_plate"):
            return True
        for a in panel.get("actors") or []:
            if not isinstance(a, dict):
                continue
            cls = str(a.get("class") or "").upper()
            if cls in ("PATH_MOVE", "STEP_WALK", "DISINTEGRATE"):
                return True
            if cls == "KEYFRAME_TRACK" and len(a.get("keys") or []) >= 2:
                return True
            if cls == "POSE_SEQUENCE" and len(a.get("poses") or []) >= 2:
                return True
    return False


def validate_format_c(bp: dict, allow_short_runtime: bool = False) -> tuple[list[str], list[str], dict]:
    errors: list[str] = []
    warnings: list[str] = []
    meta = bp.get("meta") or {}
    fmt = str(meta.get("format") or "").upper()

    if fmt == "B":
        errors.append("[meta] Format B (Mid-Form) is retired; use Format A (Shorts) or Format C (8-10 min Long-Form)")
        return errors, warnings, {"format": fmt}
    if fmt != "C":
        warnings.append(f"[meta] validate_format_c.py is intended for Format C (got format='{fmt}')")

    size = meta.get("size") or []
    if len(size) == 2 and list(size) != [1920, 1080]:
        errors.append(f"[meta] Format C requires 1920x1080 (16:9), got {size}")

    hold_ceiling = float(meta.get("hold_ceiling_s", FORMAT_C_RICH_CEILING_S))
    if hold_ceiling > FORMAT_C_RICH_CEILING_S + 1e-6:
        errors.append(
            f"[meta] Format C hold_ceiling_s={hold_ceiling:.2f}s exceeds {FORMAT_C_RICH_CEILING_S:.1f}s hard ceiling"
        )

    scenes = bp.get("scenes") or []
    if not scenes:
        errors.append("[meta] blueprint has 0 scenes")
        return errors, warnings, {"format": fmt, "scenes": 0}

    runtime_s = float(meta.get("runtime_s") or max(float(s.get("end", 0.0)) for s in scenes))
    if runtime_s < FORMAT_C_MIN_RUNTIME_S or runtime_s > FORMAT_C_MAX_RUNTIME_S:
        msg = (
            f"[meta] Format C runtime {runtime_s / 60.0:.2f} min outside 8-10 min target "
            f"({FORMAT_C_MIN_RUNTIME_S:.0f}-{FORMAT_C_MAX_RUNTIME_S:.0f}s)"
        )
        if allow_short_runtime:
            warnings.append(msg)
        else:
            errors.append(msg)

    plate_uses: dict[str, list[str]] = collections.defaultdict(list)
    hero_clip_times: list[float] = []

    for idx, sc in enumerate(scenes):
        sid = str(sc.get("id") or f"s{idx + 1:02d}")
        t0 = float(sc.get("start", 0.0))
        t1 = float(sc.get("end", t0))
        dur = t1 - t0
        rich = _has_rich_motion(sc)

        if dur > FORMAT_C_RICH_CEILING_S + 1e-6:
            errors.append(
                f"[{sid}] Format C scene duration {dur:.2f}s exceeds {FORMAT_C_RICH_CEILING_S:.1f}s rich animated ceiling"
            )
        elif dur > FORMAT_C_STD_CEILING_S + 1e-6 and not rich:
            errors.append(
                f"[{sid}] Format C standard scene duration {dur:.2f}s exceeds {FORMAT_C_STD_CEILING_S:.1f}s standard ceiling without rich motion"
            )

        clip_metas = _extract_hero_clip_meta(sc)
        if clip_metas:
            hero_clip_times.append(t0)
            if dur + 1e-6 < FORMAT_C_MIN_HERO_CLIP_S:
                errors.append(
                    f"[{sid}] hero video clip scene duration {dur:.2f}s is below the {FORMAT_C_MIN_HERO_CLIP_S:.1f}s minimum"
                )
            for cm in clip_metas:
                res = str(cm.get("resolution") or "").lower().strip()
                if res and res != "360p":
                    errors.append(f"[{sid}] hero video clip resolution '{res}' violates 360p lock")
                takes = cm.get("takes")
                if takes is not None and int(takes) != 1:
                    errors.append(f"[{sid}] hero video clip takes={takes} violates '1 take only' lock")
                model = str(cm.get("model") or "").strip()
                if model and "omni 1.2 flash" not in model.lower():
                    errors.append(f"[{sid}] hero video clip model '{model}' violates 'Omni 1.2 Flash' lock")

        for p_lbl, panel in _iter_panels(sc):
            plate_ref = panel.get("plate")
            if isinstance(plate_ref, str) and plate_ref:
                plate_uses[plate_ref].append(p_lbl)

    for pid, occs in sorted(plate_uses.items()):
        if len(occs) > FORMAT_C_MAX_PLATE_USES:
            errors.append(
                f"[plate:{pid}] DSLR location '{pid}' used {len(occs)} times ({occs}); "
                f"Format C hard cap is max {FORMAT_C_MAX_PLATE_USES} uses across the entire video"
            )

    full_minutes = int(math.floor(runtime_s / 60.0))
    rem_s = runtime_s - full_minutes * 60.0
    expected_minutes = max(1, full_minutes + (1 if rem_s >= 30.0 else 0))

    if len(hero_clip_times) < expected_minutes:
        errors.append(
            f"[meta] Format C requires at least 1 hero video clip (3s, 360p, 1 take, Omni 1.2 Flash) per minute "
            f"(found {len(hero_clip_times)} for {runtime_s / 60.0:.1f} min; need >= {expected_minutes})"
        )
    else:
        covered_minutes = {int(t // 60.0) for t in hero_clip_times}
        missing_minutes = [m for m in range(expected_minutes) if m not in covered_minutes]
        if missing_minutes:
            errors.append(
                f"[meta] Format C hero video clips are unevenly spaced; missing a 3s hero clip in minute bucket(s): {missing_minutes}"
            )

    stats = {
        "format": fmt,
        "runtime_s": round(runtime_s, 2),
        "scenes": len(scenes),
        "unique_plates": len(plate_uses),
        "max_plate_uses": max((len(v) for v in plate_uses.values()), default=0),
        "hero_clips": len(hero_clip_times),
        "expected_minute_buckets": expected_minutes,
    }
    return errors, warnings, stats


def main() -> None:
    ap = argparse.ArgumentParser(description="Validate Format C (8-10m) pacing, max-3 DSLR plate cap, and 1-hero-clip/min cadence.")
    ap.add_argument("blueprint", help="Path to animation_blueprint.json or scene_blueprint.json")
    ap.add_argument("--allow-short-runtime", action="store_true", help="Downgrade out-of-range runtime (<480s or >600s) to warning for smoke tests")
    args = ap.parse_args()

    bp = json.loads(Path(args.blueprint).read_text(encoding="utf-8"))
    errors, warnings, stats = validate_format_c(bp, allow_short_runtime=args.allow_short_runtime)
    print(json.dumps({"stats": stats, "warnings": warnings, "errors": errors}, indent=2))
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
