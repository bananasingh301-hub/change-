#!/usr/bin/env python3
"""
mix_audio.py - render audio_plan.json (+ voiceover .wav) into a mastered track.

All levels in the plan are in dB RELATIVE TO THE VOICEOVER:
  music/ambience are RMS-matched to the VO's speech RMS, SFX are peak-matched to the VO peak,
  then the plan's gain_db / bed_db / open_db offsets are applied.
Mastering is one FFmpeg two-pass loudnorm (-14 LUFS, -1.0 dBTP) at the very end.

Usage:
  python mix_audio.py audio_plan.json --vo voiceover.wav --out final_audio.wav
  python mix_audio.py audio_plan.json --vo voiceover.wav --out final_audio.wav \
         --video silent.mp4 --out-video final.mp4

Needs: numpy, scipy, soundfile, ffmpeg on PATH.
"""
import argparse
import json
import math
import os
import re
import subprocess
import sys
import tempfile
from fractions import Fraction

import numpy as np
import soundfile as sf
from scipy import signal

SR = 48000
TARGET_I = -14.0
TARGET_TP = -1.0


# ---------- helpers ----------
def db2g(db):
    return 10 ** (db / 20.0)


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def _resolve_audio_path(path):
    """Resolve audio paths across sound_design/ <-> audio_library/ and trailing-space filename variants."""
    p = str(path)
    if os.path.exists(p):
        return p
    cands = []
    if p.startswith("sound_design/"):
        cands.append("audio_library/" + p[len("sound_design/"):])
    elif p.startswith("audio_library/"):
        cands.append("sound_design/" + p[len("audio_library/"):])
    base, ext = os.path.splitext(p)
    if base.endswith(" "):
        cands.append(base.rstrip() + ext)
    else:
        cands.append(base + " " + ext)
    for c in list(cands):
        cb, ce = os.path.splitext(c)
        if cb.endswith(" "):
            cands.append(cb.rstrip() + ce)
    for c in list(cands) + [p]:
        d_c, f_c = os.path.split(c)
        if "-" in f_c:
            cands.append(os.path.join(d_c, f_c.replace("-", "_")))
        if "_" in f_c:
            cands.append(os.path.join(d_c, f_c.replace("_", "-")))
    for c in cands:
        if os.path.exists(c):
            return c
    return p


def load(path):
    path = _resolve_audio_path(path)
    try:
        x, sr = sf.read(path, always_2d=True, dtype="float32")
    except Exception:
        fd, tmp = tempfile.mkstemp(suffix=".wav")
        os.close(fd)
        try:
            r = run(["ffmpeg", "-y", "-v", "error", "-i", path, "-ar", str(SR), "-c:a", "pcm_f32le", tmp])
            if r.returncode:
                raise RuntimeError(f"cannot decode {path}: {r.stderr}")
            x, sr = sf.read(tmp, always_2d=True, dtype="float32")
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)
    if x.shape[1] == 1:
        x = np.repeat(x, 2, axis=1)
    elif x.shape[1] > 2:
        x = x[:, :2]
    if sr != SR:
        f = Fraction(SR, sr).limit_denominator(1000)
        x = signal.resample_poly(x, f.numerator, f.denominator, axis=0).astype("float32")
    return x


def active_rms_db(x):
    """Stereo-power RMS (dB) over the active frames only, matching music_under_vo_db_rel_vo math."""
    if len(x) == 0:
        return -60.0
    x64 = x.astype(np.float64)
    if x64.ndim == 1:
        x64 = x64[:, None]
    hop = int(0.05 * SR)
    n = len(x64) // hop
    if n == 0:
        rms = float(np.sqrt(np.mean(x64 ** 2)))
        return float(20.0 * math.log10(rms + 1e-9))
    frames = x64[: n * hop].reshape(n, hop, x64.shape[1])
    p = np.mean(frames ** 2, axis=(1, 2)) + 1e-12
    db = 10.0 * np.log10(p)
    sel = p[db > db.max() - 35.0]
    if len(sel) == 0:
        return -60.0
    return float(10.0 * np.log10(sel.mean()))


def hp(x, f, order=2):
    if len(x) == 0:
        return x
    sos = signal.butter(order, f, "highpass", fs=SR, output="sos")
    return signal.sosfilt(sos, x, axis=0).astype("float32")


def lp(x, f, order=2):
    if len(x) == 0:
        return x
    sos = signal.butter(order, f, "lowpass", fs=SR, output="sos")
    return signal.sosfilt(sos, x, axis=0).astype("float32")


def peaking(x, f0, gain_db, q):
    if len(x) == 0:
        return x
    A = 10 ** (gain_db / 40)
    w0 = 2 * math.pi * f0 / SR
    alpha = math.sin(w0) / (2 * q)
    b = [1 + alpha * A, -2 * math.cos(w0), 1 - alpha * A]
    a = [1 + alpha / A, -2 * math.cos(w0), 1 - alpha / A]
    return signal.lfilter(b, a, x, axis=0).astype("float32")


def loop_to(x, n, xfade=1.5):
    if n <= 0 or len(x) == 0:
        return np.zeros((max(0, n), 2), dtype="float32")
    if len(x) >= n:
        return x[:n]
    xf = max(1, min(int(xfade * SR), len(x) // 2))
    out = x.copy()
    while len(out) < n:
        fo = np.linspace(1, 0, xf, dtype="float32")[:, None]
        out[-xf:] = out[-xf:] * fo + x[:xf] * (1 - fo)
        out = np.concatenate([out, x[xf:]])
    return out[:n]


def fade(x, fin, fout):
    if len(x) == 0:
        return x
    x = x.copy()
    a = min(int(fin * SR), len(x))
    b = min(int(fout * SR), len(x))
    if a > 0:
        x[:a] *= np.linspace(0, 1, a, dtype="float32")[:, None]
    if b > 0:
        x[-b:] *= np.linspace(1, 0, b, dtype="float32")[:, None]
    return x


def place(bus, x, start):
    if len(x) == 0:
        return
    s = int(round(start * SR))
    if s < 0:
        x = x[-s:]
        s = 0
    e = min(len(bus), s + len(x))
    if e > s:
        bus[s:e] += x[: e - s]


# ---------- ducking and silence drops ----------
def duck_curve(vo, n_total, attack=0.08, release=0.40, merge_gap=0.35, pad=0.05):
    """1.0 while the voiceover is speaking, 0.0 in pauses, smoothed (fast attack, slow release)."""
    mono = vo.mean(axis=1)
    hop = int(0.01 * SR)
    n = len(mono) // hop
    if n == 0:
        return np.zeros(n_total, dtype="float32")
    p = (mono[: n * hop].reshape(n, hop) ** 2).mean(axis=1) + 1e-12
    act = 10 * np.log10(p) > (active_rms_db(vo) - 22)
    idx = np.flatnonzero(act)
    gap = int(merge_gap / 0.01)
    merged = act.copy()
    for a, b in zip(idx[:-1], idx[1:]):
        if 1 < b - a <= gap:
            merged[a:b] = True
    pf = int(pad / 0.01)
    merged = np.convolve(merged.astype(float), np.ones(2 * pf + 1), "same") > 0
    ca = 1 - math.exp(-0.01 / attack)
    cr = 1 - math.exp(-0.01 / release)
    y, env = 0.0, np.zeros(n)
    for i, v in enumerate(merged):
        c = ca if v > y else cr
        y += c * (float(v) - y)
        env[i] = y
    t = (np.arange(n) + 0.5) * hop
    return np.interp(np.arange(n_total), t, env).astype("float32")


def drop_env(n, drops, ramp=0.015, release=0.08):
    """Hard silence drop: music/ambience go dead (15 ms ramp) and return after t_end."""
    env = np.ones(n, dtype="float32")
    r = int(ramp * SR)
    for d in drops:
        t_start = float(d.get("start", d.get("t_start", 0.0)))
        t_end = float(d.get("end", d.get("t_end", 0.0)))
        a = min(n, max(0, int(t_start * SR)))
        b = min(n, max(0, int(t_end * SR)))
        if b <= a:
            continue
        a0 = max(0, a - r)
        if a > a0:
            env[a0:a] = np.minimum(env[a0:a], np.linspace(1, 0, a - a0, endpoint=False, dtype="float32"))
        env[a:b] = 0
        b1 = min(n, b + int(d.get("release", release) * SR))
        if b1 > b:
            env[b:b1] = np.minimum(env[b:b1], np.linspace(0, 1, b1 - b, dtype="float32"))
    return env


# ---------- renderers ----------
def render_music(items, n, duck, vo_rms_db):
    bus = np.zeros((n, 2), dtype="float32")
    for m in items:
        dur_n = int(round((m["end"] - m["start"]) * SR))
        if dur_n <= 0:
            continue
        x = load(m["file"])
        x = x * db2g(vo_rms_db - active_rms_db(x))
        off = int(m.get("src_offset", 0) * SR)
        x = x[off:] if 0 < off < len(x) else x
        x = loop_to(x, dur_n, m.get("loop_xfade", 1.5))
        x = fade(x, m.get("in_fade", 0.5), m.get("out_fade", 1.0))
        x = hp(x, 35)
        x = peaking(x, 2200, m.get("eq_dip_db", -2.8), 0.8)

        start_s = m["start"]
        s = int(round(start_s * SR))
        if s < 0:
            x = x[-s:]
            s = 0
            start_s = 0.0
        if s >= n or len(x) == 0:
            continue
        avail = min(len(x), n - s)
        x = x[:avail]
        bed, opn = m.get("bed_db", -11.5), m.get("open_db", -8.0)
        d = duck[s: s + avail] if m.get("duck", True) else np.zeros(avail, dtype="float32")
        gain = 10 ** ((opn + (bed - opn) * d) / 20.0)
        place(bus, x * gain[:, None], start_s)
    return bus


def render_ambience(items, n, vo_rms_db):
    bus = np.zeros((n, 2), dtype="float32")
    for a in items:
        dur_n = int(round((a["end"] - a["start"]) * SR))
        if dur_n <= 0:
            continue
        x = load(a["file"])
        x = x * db2g(vo_rms_db - active_rms_db(x) + a.get("gain_db", -24.0))
        x = loop_to(x, dur_n, a.get("loop_xfade", 2.0))
        x = fade(x, a.get("in_fade", 1.5), a.get("out_fade", 1.5))
        x = hp(x, 40)
        if a.get("lowpass_hz"):
            x = lp(x, a["lowpass_hz"])
        place(bus, x, a["start"])
    return bus


def make_ir(length=0.45, seed=7):
    rng = np.random.default_rng(seed)
    n_ir = max(1, int(length * SR))
    t = np.arange(n_ir) / SR
    ir = rng.standard_normal(len(t)) * np.exp(-t / max(length / 5.0, 1e-4))
    return (ir / (np.abs(ir).max() + 1e-9)).astype("float32")


def render_sfx(items, n, vo_peak, seed=1):
    rng = np.random.default_rng(seed)
    ir_cache = {}
    bus = np.zeros((n, 2), dtype="float32")
    for s in items:
        x = load(s["file"])
        if len(x) == 0:
            continue
        pitch = float(s.get("pitch_pct", 0.0))
        if s.get("pitch_jitter_pct"):
            pitch += rng.uniform(-s["pitch_jitter_pct"], s["pitch_jitter_pct"])
        if pitch:
            ratio = max(0.25, min(4.0, 1.0 / max(0.1, 1.0 + pitch / 100.0)))
            f = Fraction(ratio).limit_denominator(1000)
            x = signal.resample_poly(x, f.numerator, f.denominator, axis=0).astype("float32")
        if s.get("max_len_s") and len(x) > int(s["max_len_s"] * SR):
            x = fade(x[: int(s["max_len_s"] * SR)], 0, 0.05)
        x = hp(x, 40)
        if s.get("lowpass_hz"):
            x = lp(x, s["lowpass_hz"])
        x = x * (vo_peak / (np.abs(x).max() + 1e-9)) * db2g(s.get("gain_db", -6.0))
        wet = float(s.get("reverb", 0.0))
        if wet > 0:
            rev_len = float(s.get("reverb_len_s", 0.45))
            if rev_len not in ir_cache:
                ir_cache[rev_len] = make_ir(rev_len)
            ir = ir_cache[rev_len]
            out_len = len(x) + int(rev_len * SR)
            chans = []
            for ch in range(x.shape[1]):
                sig_c = x[:, ch]
                tail_c = signal.fftconvolve(sig_c, ir)[:out_len]
                dry_c = np.pad(sig_c, (0, len(tail_c) - len(sig_c)))
                chans.append(dry_c + wet * tail_c * 0.35)
            x = np.stack(chans, axis=1).astype("float32")
        if "pan" in s:
            pan = float(np.clip(s["pan"], -1.0, 1.0))
            if abs(pan) >= 1e-4:
                # Constant-power stereo balance: preserves stereo reverb width and 0 dB center gain
                ang = (pan + 1.0) * math.pi / 4.0
                g_l = min(1.0, math.cos(ang) * math.sqrt(2.0))
                g_r = min(1.0, math.sin(ang) * math.sqrt(2.0))
                x = np.stack([x[:, 0] * g_l, x[:, 1] * g_r], axis=1).astype("float32")
        align = s.get("align", "start")
        t = float(s["t"])
        if align == "peak":
            t -= int(np.abs(x).max(axis=1).argmax()) / SR
        elif align == "end":
            t -= len(x) / SR
        place(bus, x, t)
    return bus


# ---------- mastering ----------
def loudnorm_measure(path, i=TARGET_I, tp=TARGET_TP):
    r = run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af",
             f"loudnorm=I={i}:TP={tp}:LRA=11:print_format=json", "-f", "null", "-"])
    blocks = re.findall(r"\{.*?\}", r.stderr, re.S)
    if not blocks:
        raise RuntimeError("loudnorm measurement failed:\n" + r.stderr[-800:])
    return json.loads(blocks[-1])


def master(pre, out, tp=TARGET_TP):
    m = loudnorm_measure(pre, i=TARGET_I, tp=tp)
    af = (f"loudnorm=I={TARGET_I}:TP={tp}:LRA=11:measured_I={m['input_i']}:"
          f"measured_LRA={m['input_lra']}:measured_TP={m['input_tp']}:"
          f"measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    r = run(["ffmpeg", "-y", "-hide_banner", "-v", "error", "-i", pre, "-af", af,
             "-ar", str(SR), "-c:a", "pcm_s24le", out])
    if r.returncode:
        raise RuntimeError(r.stderr)
    f = loudnorm_measure(out, i=TARGET_I, tp=tp)
    integrated_lufs = float(f["input_i"])
    true_peak_dbtp = float(f["input_tp"])
    lra = float(f["input_lra"])
    master_warnings = []
    if abs(integrated_lufs - TARGET_I) > 0.5:
        master_warnings.append(
            f"integrated_lufs={integrated_lufs:.2f} outside {TARGET_I:.1f}±0.5 LUFS target"
        )
    if true_peak_dbtp > TARGET_TP + 1e-6:
        master_warnings.append(
            f"true_peak_dbtp={true_peak_dbtp:.2f} exceeds {TARGET_TP:.1f} dBTP cap"
        )
    return {
        "integrated_lufs": integrated_lufs,
        "true_peak_dbtp": true_peak_dbtp,
        "lra": lra,
        "master_ok": len(master_warnings) == 0,
        "master_warnings": master_warnings,
    }


def check_manifest_assets(manifest_path: str = "audio_library/manifest.json", plan_path: str | None = None) -> list[str]:
    """Return missing audio file descriptors from audio_library/manifest.json (and optional audio_plan.json)."""
    missing = []
    if os.path.isfile(manifest_path):
        with open(manifest_path, "r", encoding="utf-8-sig") as f:
            entries = json.load(f)
        if isinstance(entries, list):
            for e in entries:
                if not isinstance(e, dict):
                    continue
                fpath = e.get("path")
                if not fpath or not os.path.exists(_resolve_audio_path(fpath)):
                    missing.append(f"manifest:{e.get('id', '?')}: {fpath}")
    else:
        missing.append(f"manifest: missing {manifest_path}")

    if plan_path and os.path.isfile(plan_path):
        with open(plan_path, "r", encoding="utf-8") as f:
            plan = json.load(f)
        for grp_name in ("music", "ambience", "sfx"):
            for it in (plan.get(grp_name) or []):
                fpath = it.get("file") if isinstance(it, dict) else None
                if not fpath or not os.path.exists(_resolve_audio_path(fpath)):
                    missing.append(f"{grp_name}: {fpath}")
    return missing


# ---------- main ----------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("plan", nargs="?", help="path to audio_plan.json")
    ap.add_argument("--vo", help="voiceover wav (overrides plan meta.vo_path)")
    ap.add_argument("--out", default="final_audio.wav")
    ap.add_argument("--premaster", default=None, help="optional path to keep premaster WAV (defaults to temporary directory)")
    ap.add_argument("--no-vo-process", action="store_true", help="skip 80 Hz high-pass + 3:1 compression")
    ap.add_argument("--allow-vo-only", action="store_true", help="allow rendering even if music or sfx lists are empty")
    ap.add_argument("--check-assets", action="store_true", help="preflight check: list missing audio_library/ files from manifest.json and exit")
    ap.add_argument("--manifest", default="audio_library/manifest.json", help="manifest.json path for --check-assets")
    ap.add_argument("--video")
    ap.add_argument("--out-video", default="final.mp4")
    ap.add_argument("--tp", type=float, default=TARGET_TP, help="loudnorm target true peak dBTP")
    a = ap.parse_args()

    if a.check_assets:
        missing = check_manifest_assets(a.manifest, a.plan)
        if missing:
            print("MISSING AUDIO ASSETS:")
            for m in missing:
                print(" -", m)
            sys.exit(1)
        print(f"All audio assets verified present ({a.manifest}).")
        return

    if not a.plan:
        ap.error("the following arguments are required: plan (unless --check-assets is passed)")

    with open(a.plan, "r", encoding="utf-8") as f:
        plan = json.load(f)
    meta = plan.get("meta", {})
    vo_path = a.vo or meta.get("vo_path")
    if not vo_path:
        sys.exit("need --vo or meta.vo_path")
    if not os.path.exists(vo_path):
        sys.exit(f"missing voiceover file: {vo_path}")

    music_items = plan.get("music") or []
    amb_items = plan.get("ambience") or []
    sfx_items = plan.get("sfx") or []
    if not a.allow_vo_only:
        if not music_items:
            sys.exit("ERROR: audio_plan.json 'music' is empty (pass --allow-vo-only to override).")
        if not sfx_items:
            sys.exit("ERROR: audio_plan.json 'sfx' is empty (pass --allow-vo-only to override).")

    missing_files = []
    for grp_name, grp in (("music", music_items), ("ambience", amb_items), ("sfx", sfx_items)):
        for it in grp:
            fpath = it.get("file")
            if not fpath or not os.path.exists(_resolve_audio_path(fpath)):
                missing_files.append(f"{grp_name}: {fpath}")
    if missing_files:
        sys.exit("ERROR: missing audio file(s) referenced in audio_plan.json:\n  " + "\n  ".join(missing_files))

    raw_vo = load(vo_path)
    vo_thresh = 10.0 ** (-45.0 / 20.0)
    active_samples = np.flatnonzero(np.abs(raw_vo).max(axis=1) > vo_thresh)
    if len(active_samples) > 0:
        vo_trailing_silence_s = max(0.0, (len(raw_vo) - int(active_samples[-1]) - 1) / float(SR))
    else:
        vo_trailing_silence_s = len(raw_vo) / float(SR)

    fmt = str(meta.get("format", "")).upper()
    tail_s = round(float(meta.get("tail_s", 0.20 if fmt == "A" else 0.0)), 3)
    vo_tail_ok = vo_trailing_silence_s <= 0.25 + 1e-6
    if fmt == "A" and (tail_s > 0.25 + 1e-6 or not vo_tail_ok):
        raise ValueError(
            f"Format A outro tail exceeds hard 0.25s cap (tail_s={tail_s:.2f}s, vo_trailing_silence_s={vo_trailing_silence_s:.2f}s)"
        )

    if not a.no_vo_process:
        fd, tmp = tempfile.mkstemp(suffix=".wav")
        os.close(fd)
        try:
            r = run(["ffmpeg", "-y", "-v", "error", "-i", vo_path, "-af",
                     "highpass=f=80,acompressor=threshold=-20dB:ratio=3:attack=10:release=150:makeup=2",
                     "-ar", str(SR), "-c:a", "pcm_f32le", tmp])
            if r.returncode:
                sys.exit(r.stderr)
            vo = load(tmp)
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)
    else:
        vo = raw_vo

    vo_rms_db = active_rms_db(vo)
    vo_peak = float(np.abs(vo).max())
    vo_dur = len(vo) / float(SR)
    meta_runtime = float(meta.get("runtime_s", 0) or 0)
    meta_tail = float(meta.get("tail_s", 0) or 0)
    if meta.get("tail_included") or (meta_tail > 0 and meta_runtime >= vo_dur + meta_tail - 0.05):
        target_runtime = meta_runtime
    else:
        target_runtime = meta_runtime + meta_tail
    ends = [m["end"] for m in plan.get("music", [])] + [x["end"] for x in plan.get("ambience", [])]
    runtime = max([vo_dur, target_runtime] + ends)
    n = max(1, int(round(runtime * SR)))

    duck = duck_curve(vo, n)
    dropenv = drop_env(n, plan.get("silence_drops", []))
    music = render_music(plan.get("music", []), n, duck, vo_rms_db) * dropenv[:, None]
    amb = render_ambience(plan.get("ambience", []), n, vo_rms_db) * dropenv[:, None]
    sfx = render_sfx(plan.get("sfx", []), n, vo_peak, meta.get("seed", 1))

    mix = music + amb + sfx
    n_vo = min(len(vo), n)
    mix[:n_vo] += vo[:n_vo]
    peak = float(np.abs(mix).max())
    if peak > 0.98:
        mix *= 0.98 / peak
    if a.premaster:
        sf.write(a.premaster, mix, SR, subtype="FLOAT")
        result = master(a.premaster, a.out, tp=a.tp)
    else:
        with tempfile.TemporaryDirectory() as premaster_dir:
            premaster_path = os.path.join(premaster_dir, "premaster.wav")
            sf.write(premaster_path, mix, SR, subtype="FLOAT")
            result = master(premaster_path, a.out, tp=a.tp)
    speaking = duck > 0.95
    if speaking.any() and music.any():
        pw = (music[speaking] ** 2).mean() + 1e-12
        result["music_under_vo_db_rel_vo"] = round(float(10 * math.log10(pw)) - vo_rms_db, 1)
    music_items = plan.get("music") or []
    first_m = music_items[0] if music_items else {}
    warnings = list(result.pop("master_warnings", []))
    bgm_count = len(music_items)
    if fmt == "A" and not (1 <= bgm_count <= 2):
        warnings.append(f"Format A expects 1-2 BGM tracks (got {bgm_count})")
    elif fmt == "C" and not (4 <= bgm_count <= 6):
        warnings.append(f"Format C expects 4-6 BGM tracks (got {bgm_count})")
    result.update({
        "open_db": float(first_m.get("open_db", -8.0)) if music_items else None,
        "bed_db": float(first_m.get("bed_db", -11.5)) if music_items else None,
        "eq_dip_db": float(first_m.get("eq_dip_db", -2.8)) if music_items else None,
        "tail_s": tail_s,
        "vo_trailing_silence_s": round(vo_trailing_silence_s, 3),
        "tail_ok": (tail_s <= 0.25 + 1e-6 and vo_tail_ok) if fmt == "A" else True,
        "bgm_count": bgm_count,
        "warnings": warnings,
        "sfx_count": len(plan.get("sfx", [])),
        "silence_drops": len(plan.get("silence_drops", [])),
        "premaster_peak": round(peak, 3),
        "duration_s": round(runtime, 2),
    })

    creds = []
    for grp in ("music", "sfx", "ambience"):
        for it in plan.get(grp, []):
            if it.get("attribution") and it["attribution"] not in creds:
                creds.append(it["attribution"])
    creds += [c for c in plan.get("credits", []) if c not in creds]
    if creds:
        with open(os.path.splitext(a.out)[0] + "_credits.txt", "w", encoding="utf-8") as f:
            f.write("\n".join(creds) + "\n")

    with open(os.path.splitext(a.out)[0] + "_report.json", "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2)
    print(json.dumps(result, indent=2))

    if a.video:
        r = run(["ffmpeg", "-y", "-v", "error", "-i", a.video, "-i", a.out, "-map", "0:v", "-map", "1:a",
                 "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", a.out_video])
        if r.returncode:
            sys.exit(r.stderr)
        print("muxed ->", a.out_video)


if __name__ == "__main__":
    main()
