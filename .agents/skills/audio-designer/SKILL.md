---
name: audio-designer
description: Standalone 100% local-only audio engine for Mixed-Media Kinetic Collage explainer videos. Indexes and reads audio_library/manifest.json alongside scene_blueprint.json/events.json, voiceover .wav, and word timestamps, then plans and renders background music, sound effects, ambience, Frame-0 opening punch, mandatory comedic silence drops, LUFS-normalized ducking (-11.5 dB audible bed under speech, -8 dB open) + dynamic mood-matched BGM track switching, hard <= 0.25s Shorts outro tail cap, and the final -14 LUFS master strictly from local assets. Outputs audio_plan.json, a mastered final_audio.wav, and final_audio_report.json.
---

# Audio Designer

Turns the visual blueprint into a broadcast-clean, voice-first sound mix with real comedic timing. Pipeline position: `script-writer` -> TTS voiceover (`.wav` + word timestamps) -> `designer` (`scene_blueprint.json`) -> `animator` (`silent.mp4` + `events.json`) -> `audio-designer` (`final_audio.wav` + `final.mp4`) -> Stage 9.5 Mute-Test Audit.

## Scope

- **In scope:** local library indexing (`index_library.py`), choosing and placing local music/SFX/ambience from `audio_library/manifest.json`, creative pitch/filter/reverb variation, Frame-0 audio punch, comedic silence drops, LUFS-normalized ducking, levels, mastering, hard Shorts tail cap (`<= 0.25s`), and loudness verification (`final_audio_report.json`).
- **Out of scope:** writing the script, designing scenes or prompts, generating the voiceover, fetching external APIs, or synthesizing fallback audio.

## Inputs and Outputs

| Input | Notes |
| :--- | :--- |
| `scene_blueprint.json` / `events.json` | Reads `meta`, `scenes[]`, and frame-snapped `events[]`. |
| Voiceover `.wav` | The locked take, the same one used for animation. |
| Word timestamps | `[{word, start, end}]`. Used to place punchlines and SFX cleanly in speech gaps. |
| `audio_library/manifest.json` | 100% local sound library indexed by `index_library.py` (fetched from Google Drive `Video_Pipeline/audio_library/` in cloud runs). |

**Outputs:** `audio_plan.json`, `final_audio.wav` (`-14.0 ± 0.5 LUFS`, `<= -1.0 dBTP`), `final_audio_report.json`, and muxed `final.mp4`.

## 1. Sound Library (100% Local-Only)

Operate **strictly from local audio files** cataloged in `audio_library/manifest.json`. Run `index_library.py` whenever new `.mp3`, `.wav`, `.ogg`, `.flac`, or `.m4a` files are added to `audio_library/sfx/`, `audio_library/music/`, or `audio_library/ambience/`:

```bash
python .agents/skills/audio-designer/scripts/index_library.py
```

Local library rules:
- **Strictly local only:** Never call external APIs, download tracks from the web, or synthesize procedural fallback audio (`source: "synth"`).
- **Never leave `music` or `sfx` empty:** Pick the closest matching local asset by tag overlap, intensity, duration fit, and least-recently-used rotation (`last_used_video`).
- **Creative variation:** Reuse local assets naturally using `pitch_pct`, `pitch_jitter_pct`, `lowpass_hz`, `max_len_s`, and `reverb` in `mix_audio.py` so repeated pops/hits never sound identical.
- Prefer instrumental music beds (`type == "music"`, `has_vocals: false`, `reviewed: true`). Carve a **`-2.8 dB` vocal pocket at `2.2 kHz`** (default in `mix_audio.py`) so music never fights speech clarity.
- **Vocal SFX (`vocal_sfx`):** Place laughs, gasps, or screams cleanly on reaction beats and speech pauses — never overlapping active narration syllables.
- Intra-video cooldown: avoid repeating the exact same unvaried SFX file within 20 seconds when another variant exists.

## 2. Priority Hierarchy

1. Voiceover, always effortlessly intelligible over the clearly audible `-11.5 dB` BGM bed (`-2.8 dB` vocal pocket at `2.2 kHz`).
2. Story SFX tied to on-screen physical action.
3. Background music (supporting bed, never competing with speech).
4. Ambience.

## 3. Event to Cue Mapping

| Visual Event | Cue | Timing | Level (vs VO) |
| :--- | :--- | :--- | :--- |
| `s01` Frame-0 action (`0.0–0.2s`) | crisp impact, pop, or foley hit | hits within `0.0–0.2s` synced to opening motion | -10 to -8 dB |
| `whip_blur` / `wipe` transition | short whoosh | peak centered on the cut (`align: "peak"`) | -10 dB |
| `cut` with J-cut / L-cut | ambience/music bridge | 0.3–1.0s across visual cut | per bed levels |
| `punch_in` / zoom-out reveal | subtle riser or comic pop | ends cleanly on the visual beat | -10 dB |
| `crossfade` / `chapter_break` | music swap (0.35s crossfade) | new track fades in 0.5–1.5s early | bed |
| `card_pop` / `ink_markup` / `price_tag` / `comic_bubble` | crisp UI pop or stamp hit | frame-exact on pop start | -12 to -8 dB |
| `key_number` / midpoint twist / deadpan punchline | **mandatory silence drop (`0.3–0.8s`)** + optional low thud in gap | thud lands before the word, never on syllable | -8 to -6 dB |
| `prop_move` (vehicle, door, crowd) | foley/whoosh scaled to motion | pan from `wx`, soften highs if far | -14 to -8 dB |
| plain cut | silence | none | n/a |

## 4. Music, Ducking & Pattern-Interrupt Rules

- **LUFS-Normalized Before Ducking:** `mix_audio.py` RMS-matches BGM to VO speech RMS first, then applies `bed_db` and `open_db`—never apply a blind fixed dB gain to an un-normalized hot track.
- **Frame-0 Audio Punch (Format A Shorts):** Start BGM at full ducked energy immediately (`in_fade: 0.0` to `0.05s` max — **hard ban on slow `0.5–1.0s` music fade-ins**), paired with a crisp SFX hit in `0.0–0.2s` synced to the Frame-0 mid-action visual.
- **Mandatory Audible Bed & Open Levels:**
  - **`bed_db: -11.5`** under active speech (default in `mix_audio.py`, carved with `-2.8 dB` vocal pocket at `2.2 kHz` so BGM is clearly audible on phone speakers without competing with speech).
  - **`open_db: -8.0`** during pauses, intro, and outro.
  - **Vocal EQ Pocket:** **`-2.8 dB` at `2.2 kHz`** (`Q = 0.8`), plus `35 Hz` high-pass.
- **Dynamic Mood-Matched BGM Switching (Compulsory):** Never blindly let one BGM track drone unchanged across conflicting story moods. Always pick the best-fitting local track(s) from `audio_library/manifest.json` by narrative mood (e.g., intrigue/betrayal setup -> revenge/reveal/climax escalation) and **switch tracks with a `0.30–0.40s` crossfade or cleanly right after a `silence_drops` beat whenever the story's emotional act pivots** (Format A Shorts: **1–2 tracks**—switch at the midpoint twist/revenge pivot when the mood shifts; Format B: **2–3 tracks**; Format C: **1 per chapter, 4–6 tracks**).
- **Mandatory Comedic Silence Drop (Pattern Interrupt):** On every Format A Short, include **1–2 hard `silence_drops` (`0.3–0.8s`, 15 ms ramp in, 80 ms release, at least 8s apart)** right before the midpoint twist or final deadpan punchline so the video has real comedic peaks and valleys instead of a flatline music bed. Never place SFX inside a `silence_drops` window.
- **Hard Outro Tail Cap (Retention Lock):** Format A Shorts MUST cut cleanly within **`0.20–0.25s` of the last spoken word** (`tail_s: 0.20`, strict ceiling `<= 0.25s`, `out_fade: 0.15–0.20s` — **hard ban on 1–2s trailing BGM/silence tails** that bleed AVD and kill loops). Format B/C use `1.5–3.0s` tail.

## 5. SFX & Ambience Rules

- **Anti-Clutter Restraint:** Plain cuts stay silent. At least 40% of cuts have no SFX. Keep SFX density around **~1 SFX per 2.0–2.5s** in Format A (1 per 3s in B/C) with `>= 1.5s` between transition whooshes.
- **Never Step on Key Words:** Never drop sharp/high-frequency SFX on a stressed syllable; shift into the preceding gap or soften with `lowpass_hz: 6000` and `-6 dB`.
- **Variation & Space:** Add `pitch_jitter_pct: 5` on repeated SFX; pan from `wx` (`pan = 2 * wx - 1`, clipped to `-0.8..0.8`). Add `reverb: 0.2–0.4` on impacts/stamps; keep UI ticks dry.
- **Ambience:** One subtle bed per environment around **`-26 to -22 dB`** relative to VO RMS, bridged smoothly across scene cuts with `1.5s` fades (never hard-cut).

## 6. Levels and Mix Chain

| Layer | Level (vs VO) | Processing |
| :--- | :--- | :--- |
| Voiceover | `0 dB` anchor | high-pass 80 Hz, gentle 3:1 compression |
| Music under speech (`bed_db`) | **`-11.5 dB`** | ducked by VO activity (80 ms attack, 400 ms release); HPF 35 Hz; **`-2.8 dB` dip at `2.2 kHz`** |
| Music in pauses / intro / outro (`open_db`) | **`-8.0 dB`** | ramps smoothly via ducking envelope |
| Impact / story SFX | `-8 to -4 dB` | high-pass 40 Hz |
| Transition / UI SFX | `-12 to -8 dB` | soft highs (`lowpass_hz` if harsh) |
| Ambience | `-26 to -22 dB` | high-pass 40 Hz |
| Master | **`-14.0 ± 0.5 LUFS`, `<= -1.0 dBTP`** | single two-pass `loudnorm` at the end, never per layer |

## 7. `audio_plan.json` Schema

```json
{
  "meta": {
    "vo_path": "voiceover.wav",
    "runtime_s": 50.0,
    "tail_s": 0.20,
    "seed": 1,
    "format": "A",
    "timestamps_estimated": false
  },
  "music": [
    {
      "file": "audio_library/music/quirky_bed.mp3",
      "start": 0.0,
      "end": 50.20,
      "bed_db": -11.5,
      "open_db": -8.0,
      "eq_dip_db": -2.8,
      "in_fade": 0.04,
      "out_fade": 0.18,
      "src_offset": 0.0
    }
  ],
  "ambience": [],
  "silence_drops": [
    {"start": 23.4, "end": 24.0}
  ],
  "sfx": [
    {
      "t": 0.10,
      "file": "audio_library/sfx/comic_pop.mp3",
      "gain_db": -9,
      "align": "peak",
      "pan": 0.0,
      "pitch_jitter_pct": 5,
      "event_ref": "s01_frame0_hit"
    },
    {
      "t": 2.80,
      "file": "audio_library/sfx/simple_whoosh.mp3",
      "gain_db": -10,
      "align": "peak",
      "pan": 0.0,
      "pitch_jitter_pct": 5,
      "event_ref": "s02_cut"
    }
  ]
}
```

## 8. Workflow & Loudness Audit

1. Run `index_library.py` if new audio files were added, then plan `audio_plan.json` strictly from `audio_library/manifest.json`.
2. Render and mux via `mix_audio.py`:
   ```bash
   python .agents/skills/audio-designer/scripts/mix_audio.py audio_plan.json --vo voiceover.wav --out final_audio.wav --video silent.mp4 --out-video final.mp4
   ```
3. Verify loudness and mix metrics in `final_audio_report.json`:
   - **Master `-14.0 ± 0.5 LUFS`**, **True Peak `<= -1.0 dBTP`**, zero clipping.
   - Frame-0 audio punch (`in_fade <= 0.05s` + opening SFX in `0.0–0.2s`), hard Format A outro tail `<= 0.25s`, at least 1 comedic silence drop on Format A Shorts, zero SFX inside `silence_drops`, `>= 40%` silent cuts, no SFX stepping on stressed syllables.
