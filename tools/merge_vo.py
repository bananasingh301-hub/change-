#!/usr/bin/env python3
"""
merge_vo.py - Multi-Voice FFmpeg WAV chunk stitcher & 48 kHz LUFS normalizer.

Concatenates 1 or more voiceover .wav chunks (including multi-speaker narrator +
character TTS chunks such as Puck, Fenrir, Charon, Kore, Aoede) in natural filename
order, trims dead leading silence on chunk 0 (<= 0.03s for Frame-0 action), trims
trailing silence gaps between speaker handoffs (<= 0.10s on final chunk to prevent
dead outro tails), loudness-matches every speaker chunk to -15.0 LUFS by default so
multi-voice transitions sound seamless, resamples to 48000 Hz PCM, and writes voiceover.wav.

Usage:
  python tools/merge_vo.py projects/<slug>/vo_chunks/ --out projects/<slug>/voiceover.wav
  python tools/merge_vo.py 01_puck.wav 02_fenrir.wav 03_puck.wav --out voiceover.wav --lufs -15.0
"""

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def natural_key(path: Path):
    return [int(tok) if tok.isdigit() else tok.lower() for tok in re.split(r"(\d+)", path.name)]


def collect_chunks(inputs: list[Path]) -> list[Path]:
    chunks: list[Path] = []
    for p in inputs:
        if p.is_dir():
            chunks.extend(sorted((f for f in p.iterdir() if f.is_file() and f.suffix.lower() == ".wav"), key=natural_key))
        elif p.is_file():
            chunks.append(p)
        else:
            raise FileNotFoundError(f"Input not found: {p}")
    if not chunks:
        raise RuntimeError("No .wav chunks found to merge.")
    return chunks


def _probe_duration_s(src: Path) -> float:
    res = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(src)],
        capture_output=True, text=True,
    )
    try:
        return float((res.stdout or "").strip())
    except ValueError:
        return 3.0


def _measure_loudnorm(src: Path, pre_af: str, target_lufs: float) -> dict | None:
    import json, re
    af = f"{pre_af},loudnorm=I={target_lufs:.1f}:TP=-1.0:LRA=7:print_format=json"
    res = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(src), "-af", af, "-f", "null", "-"],
        capture_output=True, text=True,
    )
    m = re.search(r'\{[\s\S]*?"input_i"[\s\S]*?\}', res.stderr or "")
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except Exception:
        return None


def normalize_chunk(
    src: Path,
    dst: Path,
    idx: int,
    is_last: bool,
    sample_rate: int,
    channels: int,
    max_gap_s: float,
    final_tail_s: float,
    inter_lead_s: float,
    silence_db: float,
    target_lufs: float | None,
) -> None:
    """Trim dead leading/trailing silence, match loudness per speaker chunk, and resample to 48 kHz PCM."""
    keep_tail = final_tail_s if is_last else max_gap_s
    keep_lead = 0.03 if idx == 0 else inter_lead_s
    filters = [
        # Trim dead leading silence (crisp 0.03s Frame-0 start on chunk 0; snappy handoff on speaker switches)
        f"silenceremove=start_periods=1:start_silence={keep_lead:.3f}:start_threshold={silence_db}dB",
        # Reverse -> trim silence beyond keep_tail -> reverse back so internal speech pauses are untouched
        f"areverse,silenceremove=start_periods=1:start_silence={keep_tail:.3f}:start_threshold={silence_db}dB,areverse",
    ]
    if target_lufs is not None:
        # Use two-pass linear loudnorm on short (< 3s) clips so secondary character voices never pump
        if _probe_duration_s(src) < 3.0:
            meas = _measure_loudnorm(src, ",".join(filters), target_lufs)
            if meas and meas.get("input_i") not in (None, "-inf"):
                filters.append(
                    f"loudnorm=I={target_lufs:.1f}:TP=-1.0:LRA=7:linear=true"
                    f":measured_I={meas['input_i']}:measured_TP={meas['input_tp']}"
                    f":measured_LRA={meas['input_lra']}:measured_thresh={meas['input_thresh']}"
                    f":offset={meas.get('target_offset', '0.0')}"
                )
            else:
                filters.append(f"loudnorm=I={target_lufs:.1f}:TP=-1.0:LRA=7")
        else:
            filters.append(f"loudnorm=I={target_lufs:.1f}:TP=-1.0:LRA=7")
    af = ",".join(filters)

    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-v", "error",
        "-i", str(src),
        "-af", af,
        "-ar", str(sample_rate),
        "-ac", str(channels),
        "-c:a", "pcm_s16le",
        str(dst),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg failed on {src}: {res.stderr}")


def main() -> None:
    ap = argparse.ArgumentParser(
        description="Concatenate multi-voice .wav chunks, trim dead leading/trailing silence, match LUFS per chunk, and normalize to 48 kHz PCM."
    )
    ap.add_argument("inputs", nargs="+", type=Path, help="Directory of .wav chunks or explicit .wav files")
    ap.add_argument("--out", type=Path, default=Path("voiceover.wav"), help="Output master voiceover.wav path")
    ap.add_argument("--sr", type=int, default=48000, help="Output sample rate in Hz (default: 48000)")
    ap.add_argument("--channels", type=int, default=1, choices=[1, 2], help="1=mono (default), 2=stereo")
    ap.add_argument("--max-gap", type=float, default=0.20, help="Trim trailing silence longer than this between chunks (seconds, default: 0.20)")
    ap.add_argument("--inter-lead", type=float, default=0.06, help="Leading silence kept on speaker chunks after chunk 0 (seconds, default: 0.06)")
    ap.add_argument("--final-tail", type=float, default=0.10, help="Max trailing silence kept on the final chunk (seconds, default: 0.10)")
    ap.add_argument("--silence-db", type=float, default=-45.0, help="Silence threshold in dB (default: -45)")
    ap.add_argument("--lufs", type=float, default=-15.0, help="Per-chunk target loudness in LUFS for multi-voice matching (default: -15.0)")
    ap.add_argument("--no-loudnorm", action="store_true", help="Disable per-chunk loudnorm loudness matching")
    args = ap.parse_args()

    chunks = collect_chunks(args.inputs)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    target_lufs = None if args.no_loudnorm else args.lufs

    with tempfile.TemporaryDirectory(prefix="merge_vo_") as tmpdir:
        tmp_path = Path(tmpdir)
        norm_files: list[Path] = []
        last_idx = len(chunks) - 1
        for idx, chunk in enumerate(chunks):
            dst = tmp_path / f"norm_{idx:04d}.wav"
            normalize_chunk(
                chunk, dst, idx, idx == last_idx,
                args.sr, args.channels, args.max_gap, args.final_tail,
                args.inter_lead, args.silence_db, target_lufs,
            )
            norm_files.append(dst)

        if len(norm_files) == 1:
            shutil.move(str(norm_files[0]), str(args.out))
        else:
            list_file = tmp_path / "concat.txt"
            lines = [f"file '{p.as_posix()}'" for p in norm_files]
            list_file.write_text("\n".join(lines) + "\n", encoding="utf-8")

            cmd = [
                "ffmpeg", "-y", "-hide_banner", "-v", "error",
                "-f", "concat", "-safe", "0",
                "-i", str(list_file),
                "-ar", str(args.sr),
                "-ac", str(args.channels),
                "-c:a", "pcm_s16le",
                str(args.out),
            ]
            res = subprocess.run(cmd, capture_output=True, text=True)
            if res.returncode != 0:
                sys.exit(f"FFmpeg concat failed: {res.stderr}")

    lufs_note = "no loudnorm" if target_lufs is None else f"{target_lufs:.1f} LUFS/chunk"
    print(f"Merged {len(chunks)} chunk(s) -> {args.out} ({args.sr} Hz, {args.channels}ch PCM, {lufs_note})")


if __name__ == "__main__":
    main()
