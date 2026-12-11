#!/usr/bin/env python3
"""
merge_vo.py - FFmpeg WAV chunk stitcher & 48 kHz PCM normalizer.

Concatenates 1 or more downloaded voiceover .wav chunks in natural filename order,
trims dead leading silence on chunk 0 (<= 0.03s for Frame-0 action), trims trailing
silence gaps >0.25s between chunks (<= 0.10s on final chunk to prevent dead outro
tails), resamples to 48000 Hz PCM, and writes voiceover.wav.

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
    is_last: bool,
    sample_rate: int,
    channels: int,
    max_gap_s: float,
    final_tail_s: float,
    silence_db: float,
) -> None:
    """Trim dead leading silence (<=0.03s on chunk 0, <=0.08s on chunks >0) and trailing silence, resample to 48 kHz PCM."""
    keep_tail = min(final_tail_s if is_last else 0.15, max_gap_s)
    keep_lead = 0.03 if idx == 0 else 0.08
    filters = [
        # Trim dead leading silence (crisp 0.03s Frame-0 start on chunk 0; 0.08s breath on stitched chunks)
        f"silenceremove=start_periods=1:start_silence={keep_lead:.3f}:start_threshold={silence_db}dB",
        # Reverse -> trim silence beyond keep_tail -> reverse back so internal speech pauses are untouched
        f"areverse,silenceremove=start_periods=1:start_silence={keep_tail:.3f}:start_threshold={silence_db}dB,areverse",
    ]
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
        description="Concatenate voiceover .wav chunks, trim dead leading/trailing silence, and normalize to 48 kHz PCM."
    )
    ap.add_argument("inputs", nargs="+", type=Path, help="Directory of .wav chunks or explicit .wav files")
    ap.add_argument("--out", type=Path, default=Path("voiceover.wav"), help="Output master voiceover.wav path")
    ap.add_argument("--sr", type=int, default=48000, help="Output sample rate in Hz (default: 48000)")
    ap.add_argument("--channels", type=int, default=1, choices=[1, 2], help="1=mono (default), 2=stereo")
    ap.add_argument("--max-gap", type=float, default=0.25, help="Trim trailing silence longer than this between chunks (seconds)")
    ap.add_argument("--final-tail", type=float, default=0.10, help="Max trailing silence kept on the final chunk (seconds, default: 0.10)")
    ap.add_argument("--silence-db", type=float, default=-45.0, help="Silence threshold in dB (default: -45)")
    args = ap.parse_args()

    chunks = collect_chunks(args.inputs)
    args.out.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="merge_vo_") as tmpdir:
        tmp_path = Path(tmpdir)
        norm_files: list[Path] = []
        last_idx = len(chunks) - 1
        for idx, chunk in enumerate(chunks):
            dst = tmp_path / f"norm_{idx:04d}.wav"
            normalize_chunk(
                chunk, dst, idx, idx == last_idx,
                args.sr, args.channels, args.max_gap, args.final_tail, args.silence_db,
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

    print(f"Merged {len(chunks)} chunk(s) -> {args.out} ({args.sr} Hz, {args.channels}ch PCM)")


if __name__ == "__main__":
    main()
