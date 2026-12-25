#!/usr/bin/env python3
"""
run_whisper.py - Stage 4 Whisper word-timestamp extractor.

Wraps `faster-whisper` (preferred) or `openai-whisper` / `whisper` CLI to produce
`words_raw.json` in the canonical format consumed by `animlib.py align-words` and
`build_subtitles.py`:

  {
    "language": "en",
    "text": "...",
    "words": [
      {"word": "First", "start": 0.03, "end": 0.31},
      ...
    ]
  }

Usage:
  python tools/run_whisper.py projects/<slug>/voiceover.wav --out projects/<slug>/words_raw.json
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


def _is_cuda_available(backend: str = "auto") -> bool:
    """Probe CUDA safely without raising if torch/ctranslate2/drivers are missing."""
    if backend in ("auto", "faster-whisper"):
        try:
            import ctranslate2  # type: ignore

            if int(ctranslate2.get_cuda_device_count()) > 0:
                return True
        except Exception:
            pass
    if backend in ("auto", "whisper", "cli"):
        try:
            import torch  # type: ignore

            if bool(torch.cuda.is_available()):
                return True
        except Exception:
            pass
    return False


def _resolve_device(device: str, backend: str = "auto") -> str:
    req = (device or "auto").lower()
    if req == "cpu":
        return "cpu"
    if req in ("auto", "cuda"):
        if _is_cuda_available(backend):
            return "cuda"
        if req == "cuda":
            print("Warning: CUDA requested but unavailable; falling back to cpu.", file=sys.stderr)
        return "cpu"
    return "cpu"


def _normalize_word_timestamps(words: list[dict]) -> list[dict]:
    """Enforce monotonic timestamps: end >= start and next.start >= prev.end."""
    out: list[dict] = []
    prev_end = 0.0
    for w in words:
        tok = str(w.get("word", "")).strip()
        if not tok:
            continue
        t0 = max(prev_end, float(w.get("start", 0.0) or 0.0))
        t1 = max(t0, float(w.get("end", t0) if w.get("end") is not None else t0))
        t0_r = round(t0, 3)
        t1_r = round(max(t0_r, t1), 3)
        out.append({"word": tok, "start": t0_r, "end": t1_r})
        prev_end = t1_r
    return out


def extract_words_faster_whisper(audio_path: str, model_name: str, language: str | None, device: str) -> dict:
    from faster_whisper import WhisperModel  # type: ignore

    dev = _resolve_device(device, backend="faster-whisper")
    try:
        compute_type = "int8" if dev == "cpu" else "float16"
        model = WhisperModel(model_name, device=dev, compute_type=compute_type)
        segments, info = model.transcribe(
            audio_path,
            word_timestamps=True,
            language=language or None,
        )
    except RuntimeError as exc:
        if dev == "cpu":
            raise
        print(f"Warning: faster-whisper failed on {dev} ({exc}); retrying on cpu.", file=sys.stderr)
        dev = "cpu"
        model = WhisperModel(model_name, device="cpu", compute_type="int8")
        segments, info = model.transcribe(
            audio_path,
            word_timestamps=True,
            language=language or None,
        )

    words = []
    texts = []
    for seg in segments:
        if getattr(seg, "text", None):
            texts.append(seg.text.strip())
        for w in (getattr(seg, "words", None) or []):
            tok = str(getattr(w, "word", "")).strip()
            if not tok:
                continue
            t0 = round(float(getattr(w, "start", 0.0) or 0.0), 3)
            t1 = round(max(t0 + 0.02, float(getattr(w, "end", None) or (t0 + 0.12))), 3)
            words.append({"word": tok, "start": t0, "end": t1})
    return {
        "language": getattr(info, "language", language or "en"),
        "text": " ".join(texts).strip(),
        "words": _normalize_word_timestamps(words),
    }


def extract_words_openai_whisper(audio_path: str, model_name: str, language: str | None, device: str) -> dict:
    import whisper  # type: ignore

    dev = _resolve_device(device, backend="whisper")
    try:
        model = whisper.load_model(model_name, device=dev)
        res = model.transcribe(
            audio_path,
            word_timestamps=True,
            language=language or None,
        )
    except RuntimeError as exc:
        if dev == "cpu":
            raise
        print(f"Warning: openai-whisper failed on {dev} ({exc}); retrying on cpu.", file=sys.stderr)
        model = whisper.load_model(model_name, device="cpu")
        res = model.transcribe(
            audio_path,
            word_timestamps=True,
            language=language or None,
        )

    words = []
    for seg in (res.get("segments") or []):
        for w in (seg.get("words") or []):
            tok = str(w.get("word") or w.get("text") or "").strip()
            if not tok:
                continue
            t0 = round(float(w.get("start") or 0.0), 3)
            t1 = round(max(t0 + 0.02, float(w.get("end") if w.get("end") is not None else (t0 + 0.12))), 3)
            words.append({"word": tok, "start": t0, "end": t1})
    return {
        "language": res.get("language", language or "en"),
        "text": str(res.get("text") or "").strip(),
        "words": _normalize_word_timestamps(words),
    }


def extract_words_cli(audio_path: str, model_name: str, language: str | None, device: str) -> dict:
    dev = _resolve_device(device, backend="cli")
    with tempfile.TemporaryDirectory(prefix="whisper_cli_") as tmpdir:
        cmd = [
            "whisper",
            audio_path,
            "--model", model_name,
            "--word_timestamps", "True",
            "--output_format", "json",
            "--output_dir", tmpdir,
            "--device", dev,
        ]
        if language:
            cmd.extend(["--language", language])
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0:
            raise RuntimeError(f"whisper CLI failed: {proc.stderr.strip() or proc.stdout.strip()}")
        stem = Path(audio_path).stem
        out_json = Path(tmpdir) / f"{stem}.json"
        if not out_json.is_file():
            cands = list(Path(tmpdir).glob("*.json"))
            if not cands:
                raise RuntimeError("whisper CLI produced no JSON output")
            out_json = cands[0]
        raw = json.loads(out_json.read_text(encoding="utf-8"))
        words = []
        for seg in (raw.get("segments") or []):
            for w in (seg.get("words") or []):
                tok = str(w.get("word") or w.get("text") or "").strip()
                if not tok:
                    continue
                t0 = round(float(w.get("start", 0.0)), 3)
                t1 = round(max(t0 + 0.02, float(w.get("end", t0 + 0.12))), 3)
                words.append({"word": tok, "start": t0, "end": t1})
        return {
            "language": raw.get("language", language or "en"),
            "text": str(raw.get("text") or "").strip(),
            "words": _normalize_word_timestamps(words),
        }


def transcribe_words(
    audio_path: str,
    model_name: str = "base",
    language: str | None = "en",
    device: str = "auto",
    backend: str = "auto",
) -> dict:
    if not os.path.isfile(audio_path):
        raise FileNotFoundError(f"Audio file not found: {audio_path}")

    backends = (
        ["faster-whisper", "whisper", "cli"]
        if backend == "auto"
        else [backend]
    )
    errors = []
    for b in backends:
        try:
            if b == "faster-whisper":
                return extract_words_faster_whisper(audio_path, model_name, language, device)
            if b == "whisper":
                return extract_words_openai_whisper(audio_path, model_name, language, device)
            if b == "cli":
                return extract_words_cli(audio_path, model_name, language, device)
        except (ImportError, FileNotFoundError, RuntimeError) as exc:
            errors.append(f"{b}: {exc}")
    raise RuntimeError(
        "No Whisper backend available or all failed (install `faster-whisper` or `openai-whisper`, or add `whisper` to PATH). "
        + "; ".join(errors)
    )


def main() -> None:
    ap = argparse.ArgumentParser(description="Extract word-level timestamps into words_raw.json for Stage 4 alignment.")
    ap.add_argument("audio", help="Input voiceover WAV/MP3 path")
    ap.add_argument("--out", default="words_raw.json", help="Output words_raw.json path")
    ap.add_argument("--model", default="base", help="Whisper model size (tiny, base, small, medium, large-v3)")
    ap.add_argument("--language", default="en", help="Spoken language code (default: en, pass '' for auto-detect)")
    ap.add_argument("--device", default="auto", help="Compute device: auto, cpu, or cuda")
    ap.add_argument("--backend", choices=["auto", "faster-whisper", "whisper", "cli"], default="auto")
    args = ap.parse_args()

    payload = transcribe_words(
        args.audio,
        model_name=args.model,
        language=args.language or None,
        device=args.device,
        backend=args.backend,
    )
    out_p = Path(args.out)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Extracted {len(payload['words'])} word timestamps -> {out_p}")


if __name__ == "__main__":
    main()
