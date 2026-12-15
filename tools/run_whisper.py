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


def extract_words_faster_whisper(audio_path: str, model_name: str, language: str | None, device: str) -> dict:
    from faster_whisper import WhisperModel  # type: ignore

    dev = "cpu" if device == "auto" else device
    compute_type = "int8" if dev == "cpu" else "float16"
    model = WhisperModel(model_name, device=dev, compute_type=compute_type)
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
        "words": words,
    }


def extract_words_openai_whisper(audio_path: str, model_name: str, language: str | None, device: str) -> dict:
    import whisper  # type: ignore

    kw = {} if device == "auto" else {"device": device}
    model = whisper.load_model(model_name, **kw)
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
        "words": words,
    }


def extract_words_cli(audio_path: str, model_name: str, language: str | None, device: str) -> dict:
    with tempfile.TemporaryDirectory(prefix="whisper_cli_") as tmpdir:
        cmd = [
            "whisper",
            audio_path,
            "--model", model_name,
            "--word_timestamps", "True",
            "--output_format", "json",
            "--output_dir", tmpdir,
        ]
        if language:
            cmd.extend(["--language", language])
        if device != "auto":
            cmd.extend(["--device", device])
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
            "words": words,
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
        except ImportError as exc:
            errors.append(f"{b}: {exc}")
        except FileNotFoundError as exc:
            errors.append(f"{b}: {exc}")
    raise RuntimeError(
        "No Whisper backend available (install `faster-whisper` or `openai-whisper`, or add `whisper` to PATH). "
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
