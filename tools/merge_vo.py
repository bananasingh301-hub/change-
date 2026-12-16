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
import json
import re
import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

KNOWN_SPEAKERS = ("puck", "fenrir", "charon", "kore", "aoede", "zephyr", "leda", "orus", "narrator")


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


def _measure_loudnorm_stream(src: Path, af_prefix: str, target_lufs: float) -> dict | None:
    af_str = f"{af_prefix},loudnorm=I={target_lufs:.1f}:TP=-1.0:LRA=7:print_format=json" if af_prefix else f"loudnorm=I={target_lufs:.1f}:TP=-1.0:LRA=7:print_format=json"
    res = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(src), "-af", af_str, "-f", "null", "-"],
        capture_output=True, text=True,
    )
    m = re.search(r'\{[\s\S]*?"input_i"[\s\S]*?\}', res.stderr or "")
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except Exception:
        return None


def _wav_sample_count_and_dur(wav_path: Path) -> tuple[int, float]:
    try:
        with wave.open(str(wav_path), "rb") as wf:
            frames = wf.getnframes()
            rate = max(wf.getframerate(), 1)
            return frames, frames / float(rate)
    except wave.Error:
        res = subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "a:0",
             "-show_entries", "stream=sample_rate,duration", "-of", "json", str(wav_path)],
            capture_output=True, text=True, check=True,
        )
        info = (json.loads(res.stdout).get("streams") or [{}])[0]
        rate = max(int(float(info.get("sample_rate", 48000))), 1)
        dur = float(info.get("duration", 0.0))
        return int(round(dur * rate)), dur


def _wav_duration_s(wav_path: Path) -> float:
    return _wav_sample_count_and_dur(wav_path)[1]


def _infer_speaker(chunk_path: Path) -> str:
    stem_low = chunk_path.stem.lower()
    toks = [t for t in re.split(r"[^a-z0-9]+", stem_low) if t]
    for sp in KNOWN_SPEAKERS:
        if sp in toks:
            return sp.capitalize()
    stripped = re.sub(r"^(?:chunk[_\-]?)?\d+[_\-\s]*", "", chunk_path.stem, flags=re.IGNORECASE).strip("_- ")
    return stripped or chunk_path.stem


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
    trim_af = ",".join([
        # Trim dead leading silence (crisp 0.03s Frame-0 start on chunk 0; snappy handoff on speaker switches)
        f"silenceremove=start_periods=1:start_silence={keep_lead:.3f}:start_threshold={silence_db}dB",
        # Reverse -> trim silence beyond keep_tail -> reverse back so internal speech pauses are untouched
        f"areverse,silenceremove=start_periods=1:start_silence={keep_tail:.3f}:start_threshold={silence_db}dB,areverse",
    ])

    trim_wav = dst.with_name(f"._{dst.stem}_trim.wav")
    try:
        res_trim = subprocess.run([
            "ffmpeg", "-y", "-hide_banner", "-v", "error",
            "-i", str(src), "-af", trim_af,
            "-ar", str(sample_rate), "-ac", str(channels), "-c:a", "pcm_s24le",
            str(trim_wav),
        ], capture_output=True, text=True)
        if res_trim.returncode != 0:
            raise RuntimeError(f"FFmpeg silence trim failed on {src}: {res_trim.stderr}")

        trimmed_n, trimmed_dur = _wav_sample_count_and_dur(trim_wav)
        if target_lufs is None or trimmed_n == 0:
            res = subprocess.run([
                "ffmpeg", "-y", "-hide_banner", "-v", "error",
                "-i", str(trim_wav), "-ar", str(sample_rate), "-ac", str(channels), "-c:a", "pcm_s16le",
                str(dst),
            ], capture_output=True, text=True)
            if res.returncode != 0:
                raise RuntimeError(f"FFmpeg failed on {src}: {res.stderr}")
            return

        if trimmed_dur < 3.0:
            # Loop short (< 3s) clips identically in BOTH Pass 1 and Pass 2 (>= 3.5s) then trim back to exact sample count
            # so FFmpeg loudnorm never falls into dynamic/peak-slam overboost on < 0.45s clips.
            loop_size = max(trimmed_n + 1, sample_rate * 10)
            loop_prefix = f"aloop=loop=-1:size={loop_size},atrim=0:3.5"
            meas = _measure_loudnorm_stream(trim_wav, loop_prefix, target_lufs)
            if meas and meas.get("input_i") not in (None, "-inf"):
                af = (
                    f"{loop_prefix},loudnorm=I={target_lufs:.1f}:TP=-1.0:LRA=7:linear=true"
                    f":measured_I={meas['input_i']}:measured_TP={meas['input_tp']}"
                    f":measured_LRA={meas['input_lra']}:measured_thresh={meas['input_thresh']}"
                    f":offset={meas.get('target_offset', '0.0')},"
                    f"aresample={sample_rate},atrim=end_sample={trimmed_n}"
                )
            else:
                af = f"loudnorm=I={target_lufs:.1f}:TP=-1.0:LRA=7"
        else:
            af = f"loudnorm=I={target_lufs:.1f}:TP=-1.0:LRA=7"

        cmd = [
            "ffmpeg", "-y", "-hide_banner", "-v", "error",
            "-i", str(trim_wav),
            "-af", af,
            "-ar", str(sample_rate),
            "-ac", str(channels),
            "-c:a", "pcm_s16le",
            str(dst),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0:
            raise RuntimeError(f"FFmpeg failed on {src}: {res.stderr}")
    finally:
        if trim_wav.exists():
            trim_wav.unlink()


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
    ap.add_argument("--manifest-out", type=Path, default=None, help="Optional path for vo_manifest.json (defaults alongside --out)")
    args = ap.parse_args()

    chunks = collect_chunks(args.inputs)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    target_lufs = None if args.no_loudnorm else args.lufs
    manifest_entries: list[dict] = []

    with tempfile.TemporaryDirectory(prefix="merge_vo_") as tmpdir:
        tmp_path = Path(tmpdir)
        norm_files: list[Path] = []
        last_idx = len(chunks) - 1
        cur_t = 0.0
        for idx, chunk in enumerate(chunks):
            dst = tmp_path / f"norm_{idx:04d}.wav"
            normalize_chunk(
                chunk, dst, idx, idx == last_idx,
                args.sr, args.channels, args.max_gap, args.final_tail,
                args.inter_lead, args.silence_db, target_lufs,
            )
            dur_s = _wav_duration_s(dst)
            manifest_entries.append({
                "index": idx,
                "file": chunk.name,
                "speaker": _infer_speaker(chunk),
                "start_s": round(cur_t, 3),
                "end_s": round(cur_t + dur_s, 3),
                "dur_s": round(dur_s, 3),
            })
            cur_t += dur_s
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

    manifest_path = args.manifest_out or (args.out.parent / "vo_manifest.json")
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest_entries, indent=2) + "\n", encoding="utf-8")

    lufs_note = "no loudnorm" if target_lufs is None else f"{target_lufs:.1f} LUFS/chunk"
    print(f"Merged {len(chunks)} chunk(s) -> {args.out} ({args.sr} Hz, {args.channels}ch PCM, {lufs_note}) + {manifest_path}")


if __name__ == "__main__":
    main()
