---
name: audio-designer
description: Standalone 100% local-only audio engine for Mixed-Media Photorealistic DSLR videos (Format A Shorts & Format C 8-10m Long-Form; Format B retired). Indexes and reads audio_library/manifest.json alongside scene_blueprint.json/events.json, voiceover .wav, and word timestamps, then renders background music (-11.5 dB bed, -8.0 dB open, -2.8 dB vocal pocket), punchy/expressive SFX synced to physical beats & v3.0 cinematic FX, stereo-preserving reverb, comedic silence drops, <= 0.25s Shorts outro tail, and -14.0 LUFS master.
---
# Audio Designer

Turns the visual blueprint into a broadcast-clean, voice-first sound mix with punchy physical/comedic SFX and crystal-clear speech, strictly following `GEMINI.md` (Single Source of Truth).

## 1. Sound Library (100% Local-Only)
- Operate strictly from local audio files in `audio_library/manifest.json` (`index_library.py`).
- Never synthesize fallback audio or leave `music` or `sfx` empty. Use `pitch_pct`, `pitch_jitter_pct`, `lowpass_hz`, `max_len_s`, and stereo-preserving `reverb` for creative variation.

## 2. Priority Hierarchy & Levels
| Layer | Target | Rules |
|---|---|---|
| Voiceover (`voiceover.wav`) | `-15.0 LUFS` | 48 kHz mono, 100% dry, Frame-0 lead `<= 0.03s` |
| Music under speech (`bed_db`) | **`-11.5 dB`** | ducked by VO (80 ms attack, 400 ms release); HPF 35 Hz; **`-2.8 dB` dip at `2.2 kHz`** (`Q = 0.8`) |
| Music open (`open_db`) | **`-8.0 dB`** | ramps smoothly via ducking envelope |
| Impact / absurd / shock SFX | `-8 to -4 dB` | high-pass 40 Hz, stereo-preserving reverb (`0.2–0.4`) |
| Transition / UI / FX SFX | `-12 to -8 dB` | `lowpass_hz: 6000` if harsh |
| Ambience | `-26 to -22 dB` | high-pass 40 Hz, `1.5s` crossfades |
| Master | **`-14.0 ± 0.5 LUFS`, `<= -1.0 dBTP`** | single two-pass `loudnorm` at the end |

## 3. Pacing, SFX & Pattern-Interrupt Rules
- **Frame-0 Audio Punch:** Start BGM immediately (`in_fade: 0.0–0.05s`) paired with crisp impact SFX synced to the `0.25–0.50s` internal kinetic sub-beats inside the opening 0–3s hook.
- **Expressive & Diegetic SFX:** Sync punchy SFX to physical impacts, shock gags (`paparazzi_flash`, `earthquake`, `speed_lines`), smooth transitions (including `smoke_wipe`), and v3.0 `events.json` cues (`clock_tick`, `reticle_lock`, `fire_loop`, `radiation_hum`, `stamp`) while keeping VO effortlessly intelligible.
- **Dynamic Mood-Matched BGM Switching:** Switch BGM tracks with a `0.30–0.40s` crossfade or after a `silence_drops` beat whenever the emotional act or chapter pivots (**1–2 tracks Format A, 4–6 tracks Format C**; Format B is retired).
- **Mandatory Silence Drop:** Include 1–2 hard `silence_drops` (`0.3–0.8s`) before the midpoint twist or final punchline.
- **Hard Outro Tail Cap:** Format A Shorts cut cleanly within **`<= 0.25s`** (`tail_s: 0.20`, `out_fade: 0.15–0.20s`).

## 4. `audio_plan.json` Schema & Verification
```json
{
  "meta": {"vo_path": "voiceover.wav", "runtime_s": 42.20, "tail_s": 0.20, "seed": 1, "format": "A"},
  "music": [{"file": "audio_library/music/<selected_bed_track>.mp3", "start": 0.0, "end": 42.20, "bed_db": -11.5, "open_db": -8.0, "eq_dip_db": -2.8, "in_fade": 0.04, "out_fade": 0.18}],
  "ambience": [],
  "silence_drops": [{"start": 21.4, "end": 22.0}],
  "sfx": [{"t": 0.10, "file": "audio_library/sfx/<selected_impact_sfx>.mp3", "gain_db": -8, "align": "peak", "pan": 0.0, "pitch_jitter_pct": 5, "event_ref": "s01_frame0_hit"}]
}
```
Run `python .agents/skills/audio-designer/scripts/mix_audio.py audio_plan.json --vo voiceover.wav --out final_audio.wav --video silent.mp4 --out-video final.mp4` and verify `final_audio_report.json` (`-14.0 ± 0.5 LUFS`, `<= -1.0 dBTP`, zero clipping, `tail_s <= 0.25s`).
