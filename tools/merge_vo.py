#!/usr/bin/env python3
"""
merge_vo.py - FFmpeg WAV chunk stitcher & 48 kHz PCM normalizer.

Concatenates 1 or more downloaded voiceover .wav chunks in natural filename order,
trims trailing silence gaps >0.25s between chunks (and excess leading silence on
chunks 2..N), resamples to 48000 Hz PCM, and writes voiceover.wav.

Usage:
  python tools/merge_vo.py projects/<slug>/vo_chunks/ --out projects/<slug>/voiceover.wav
  python tools/merge_vo.py chunk_01.wav chunk_02.wav --out voiceover.wav --channels 2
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


def normalize_chunk(
    src: Path,
    dst: Path,
    idx: int,
    sample_rate: int,
    channels: int,
    max_gap_s: float,
    silence_db: float,
) -> None:
    """Trim trailing silence > max_gap_s (and excess leading silence on chunk >0), resample to 48 kHz PCM."""
    keep_tail = min(0.15, max_gap_s)
    filters = []
    if idx > 0:
        # Trim dead leading silence on stitched chunks while preserving a crisp 0.08s breath
        filters.append(f"silenceremove=start_periods=1:start_silence=0.08:start_threshold={silence_db}dB")
    # Reverse -> trim silence beyond keep_tail -> reverse back so internal speech pauses are untouched
    filters.append(
        f"areverse,silenceremove=start_periods=1:start_silence={keep_tail:.3f}:start_threshold={silence_db}dB,areverse"
    )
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
        description="Concatenate voiceover .wav chunks, trim >0.25s silence gaps, and normalize to 48 kHz PCM."
    )
    ap.add_argument("inputs", nargs="+", type=Path, help="Directory of .wav chunks or explicit .wav files")
    ap.add_argument("--out", type=Path, default=Path("voiceover.wav"), help="Output master voiceover.wav path")
    ap.add_argument("--sr", type=int, default=48000, help="Output sample rate in Hz (default: 48000)")
    ap.add_argument("--channels", type=int, default=1, choices=[1, 2], help="1=mono (default), 2=stereo")
    ap.add_argument("--max-gap", type=float, default=0.25, help="Trim trailing silence longer than this (seconds)")
    ap.add_argument("--silence-db", type=float, default=-45.0, help="Silence threshold in dB (default: -45)")
    args = ap.parse_args()

    chunks = collect_chunks(args.inputs)
    args.out.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="merge_vo_") as tmpdir:
        tmp_path = Path(tmpdir)
        norm_files: list[Path] = []
        for idx, chunk in enumerate(chunks):
            dst = tmp_path / f"norm_{idx:04d}.wav"
            normalize_chunk(chunk, dst, idx, args.sr, args.channels, args.max_gap, args.silence_db)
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

    print(f"Merged {len(chunks)} chunk(s) -> {args.out} ({args.sr} Hz, {args.channels}ch PCM)")


if __name__ == "__main__":
    main()
