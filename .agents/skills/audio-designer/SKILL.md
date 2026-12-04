---
name: audio-designer
description: Standalone 100% local-only audio engine for stickman explainer videos. Indexes and reads audio_library/manifest.json alongside scene_blueprint.json/events.json, voiceover .wav, and word timestamps, then plans and renders background music, sound effects, ambience, silence drops, ducking, and the final -14 LUFS master strictly from local assets. Outputs audio_plan.json, a mastered final_audio.wav, and final_audio_report.json. Use whenever the user wants SFX, BGM, music, sound design, ambience, audio mixing, ducking, loudness mastering, or to add sound to a finished scene blueprint. Does NOT write scripts, design visuals, fetch external audio, synthesize fallback cues, or generate the TTS voiceover.
---

# Audio Designer

Turns the designer's visual plan into sound. Pipeline position: `script-writer` -> TTS voiceover (`.wav` + word timestamps) -> `designer` (`scene_blueprint.json`) -> `audio-designer` -> renderer mux.

## Scope

- **In scope:** local library indexing (`index_library.py`), choosing and placing local music/SFX/ambience from `audio_library/manifest.json`, creative pitch/filter/reverb variation, silence drops, ducking, levels, mastering, and audio audit.
- **Out of scope:** writing the script, designing scenes or prompts, generating the voiceover, lip sync, fetching external APIs, or synthesizing fallback audio. If the blueprint is missing or lacks timestamps, ask the designer step to supply them; do not invent visuals.

## Inputs and Outputs

| Input | Notes |
| :--- | :--- |
| `scene_blueprint.json` / `events.json` | Reads `meta`, `scenes[]`, and frame-snapped `events[]`. If `events.json` is missing, derive events (see Section 9). |
| Voiceover `.wav` | The locked take, the same one the designer used. |
| Word timestamps | `[{word, start, end}]`. Needed to find key words (numbers, punchlines) and gaps. If missing, estimate and flag `timestamps_estimated: true`. |
| `audio_library/manifest.json` | 100% local sound library indexed by `index_library.py` (see Section 1). |

**Outputs:** `audio_plan.json`, `final_audio.wav` (-14 LUFS, -1.0 dBTP), `final_audio_report.json`, and optionally the muxed video.

## 1. Sound Library (100% Local-Only)

Operate **strictly from local audio files** cataloged in `audio_library/manifest.json`. Always run `index_library.py` first whenever new `.mp3`, `.wav`, `.ogg`, `.flac`, or `.m4a` files are dropped into `audio_library/sfx/`, `audio_library/music/`, `audio_library/ambience/` (or `sound_design/`):

```bash
python .agents/skills/audio-designer/scripts/index_library.py
```

`index_library.py` measures exact `duration_s`, infers `type`, `tags`, and `intensity` (`1`, `2`, `3`), sets `"source": "local"`, `"license": "local"`, `"reviewed": true`, `"has_vocals": false`, and preserves any existing custom `tags` and `last_used_video`.

Manifest entry schema:

```json
{
  "id": "simple_whoosh",
  "path": "audio_library/sfx/simple-whoosh.mp3",
  "type": "sfx",
  "tags": ["whoosh", "transition", "simple", "short"],
  "intensity": 1,
  "duration_s": 0.58,
  "source": "local",
  "license": "local",
  "reviewed": true,
  "has_vocals": false,
  "loopable": false,
  "last_used_video": null
}
```

Local library rules:

- **Strictly local only:** Never call external APIs, never download tracks from the web, and never synthesize procedural fallback audio (`source: "synth"`).
- **Never leave `music` or `sfx` empty:** If an exact tag name is missing from `audio_library/manifest.json`, select the closest matching available local SFX, whoosh, ambience, and BGM using tag overlap, intensity, duration fit, and least-recently-used rotation (`last_used_video`).
- **Creative variation on local assets:** Re-use existing local files naturally across scenes using `pitch_pct`, `pitch_jitter_pct`, `lowpass_hz`, `max_len_s`, and `reverb` in `mix_audio.py` so repeated drops, stamps, or hits never sound robotic or identical.
- Prefer instrumental music beds (`type == "music"`, `has_vocals: false`, `reviewed: true`): ambient pads, minimal plucks, rhythmic bass, and lo-fi grooves. Carve 2 kHz (-3 dB default in `mix_audio.py`) so music never fights the voice.
- **Vocal SFX (`vocal_sfx`):** Short reaction clips in `sound_design/vocals/` are indexed as `"type": "sfx"` (`"has_vocals": false`) with tag `"vocal_sfx"`. Place laughs, gasps, or screams cleanly on reaction beats and speech pauses — never overlapping active narration syllables.
- Intra-video cooldown: avoid repeating the exact same unvaried SFX file within 20 seconds when another local variant exists; when reusing the same file, apply `pitch_pct` / `pitch_jitter_pct` / `lowpass_hz` variation.
- Cross-video rotation: record the video ID in `last_used_video` when planning, and prefer primary BGM tracks not used in the last 3 videos (or least-recently-used if fewer tracks exist).

## 2. Priority Hierarchy

1. Voiceover, always intelligible.
2. Story SFX tied to on-screen action.
3. Background music.
4. Ambience.

The lower element always yields: duck it, carve it with EQ, or remove it.

## 3. Event to Cue Mapping

The designer specifies what happens and when; this engine picks the sound. Timings follow the designer's cut table.

| Designer Event | Cue | Timing | Level (vs VO) |
| :--- | :--- | :--- | :--- |
| `wipe` (0.14s, cold open) | short whoosh | peak centered on the cut (`align: "peak"`) | -10 dB |
| `cut` with J-cut | next scene's ambience/music enters early | 0.3-1.0s before the visual cut | per bed levels |
| `cut` with L-cut / `punch_in` | tension riser (1-2s, ends on cut) or comic pop | riser ends exactly on the visual frame | -10 dB |
| `crossfade` / `chapter_break` | music swap: new track fades in 0.5-1.5s early, old fades out over crossfade | overlap with 0.35s crossfade | bed |
| `formation_drop` | pop (scale < 0.5), thud (0.5-1.0), heavy thud + sub layer (> 1.0) | peak on the landing frame, up to 1 frame early | -6 to -3 dB |
| `disintegration_start` -> `_end` | low rumble + debris scatter building across the collapse | start at first chunk detach | -8 dB |
| `disintegration_end` | silence drop 0.4-0.8s on music and ambience | right after the last chunk lands | n/a |
| `stamp` | UI pop or stamp hit | frame-exact on pop start | -12 to -8 dB |
| `key_number` / shock banter | silence drop (music dead 0.2s before the word), then low thud in the gap | thud lands before the word, never on the syllable | -6 dB |
| `narrator_enter` | tiny comic pop, optional | at entry, max one per 20s | -12 dB |
| `mood_switch` (mad) | short tension hit or low drone | at the switch | -10 dB |
| `prop_move` (vehicle, boat) | foley loop for the move's duration | pan from `wx`, volume and low-pass fall as scale shrinks | -14 to -8 dB |
| plain cut | silence | none | n/a |

Layering for weight (intensity 3 only): sub-bass layer (40-80 Hz) + mid thud + high texture. Sound size follows scale: bigger objects get lower pitch (negative `pitch_pct`) and a sub layer; smaller ones get higher pitch and thinner weight.

## 4. Music Rules

- Choose by chapter, not by video. Format A: one track. Format B: one or two. Format C: one per chapter (4-6), allowed to return for callbacks. Change track at `chapter_break` or a clear mood shift, never mid-arc.
- Intensity by beat: `HOOK` 2-3, `STORY_70` 1-2, `BANTER_30` 2 (lighter, more playful), `MINI_REVEAL` swell, `FINAL_PAYOFF` 2 then resolve.
- Hook entry variety: default to entering at 0:00 (at `open_db` -8 dB if there is a lead-in gap over 0.3s, then ducking when VO starts). For Absurd Scientific Verdict or Impossible Premise hooks, allow a dry VO cold-open (0.5-1.5s of solo voice) where BGM drops in right on the contradiction or reveal word so consecutive videos do not share the exact same opening shape.
- Silence drop: cut music and ambience dead (15 ms ramp), hold for the drop, return with an 80 ms release. Use only for `key_number`, banter punchlines, and collapse endings. Cap at one per 40s and at least 8s apart, otherwise the effect disappears. Never place any SFX inside a `silence_drops` window.
- Outro: Format B/C get a 1.5-3.0s tail after the last word (`meta.tail_s`): music swells to open level then fades with `out_fade` 2-3s. Tell the user the renderer must hold the last frame for the tail. Format A (Shorts) uses a short breathing tail (`tail_s: 0.45`, matching `render.py`) with a loopable track and a smooth `0.3s` `out_fade`.
- Beat sync (optional): if `librosa` is installed, find the track's downbeats and set `src_offset` so a downbeat lands on the first major cut or chapter break. Otherwise skip.
- Loops: tracks shorter than their slot loop with a 1.5s crossfade (handled by the mixer). Prefer tracks tagged `loopable`.

## 5. SFX Rules

- **Anti-clutter & Restraint:** Plain cuts stay silent. Skip SFX on routine `"normal"` subtitles — place hits strictly on inline `highlight_words[]` beats inside `"style": "normal"` subtitles (`stamp` / `key_number`), world composition (`formation_drop`), disintegration (`disintegration_start` / `_end`), and non-cut transitions (`wipe`, `pan`, `chapter_break`). At least 40% of cuts have no SFX. Enforce a ceiling of **~1 SFX per 2.0–2.5s** on average in Format A (1 per 3s in B and C), with at least 1.5s between transition SFX so the mix breathes cleanly.
- **No SFX inside `silence_drops`:** Never schedule any SFX inside a `silence_drops` window (`t_start <= t <= t_end`).
- **Never step on key words:** Do not put sharp, loud, or high-frequency SFX on the syllable of a stressed word. Use the word timestamps to move the hit into the gap before it, or soften it with `lowpass_hz: 6000` and an extra -6 dB.
- **Variation:** Repeated SFX (a row of formation drops or stamps) get `pitch_jitter_pct: 5` and a different file when the library has one.
- **Space:** Set `pan` from `wx` (`pan = 2 * wx - 1`, clipped to `-0.8..0.8`). For receding objects, lower `gain_db` and `lowpass_hz` as scale falls (for example, scale 0.44 -> 0.20 means about -6 dB and a low-pass around 3 kHz).
- **Tails:** Hits, stamps, and drops get `reverb: 0.2-0.4`. UI ticks stay dry.
- **Recurring signatures:** Keep the same disintegration recipe every time (rumble, scatter, silence drop) so the audience learns it, and a consistent pop/thud family with pitch variation for formation drops.
- **Mood sounds:** Keep a small fixed palette per narrator mood (`mad` = low tension hit, `bored` = single deadpan sound, `talking` = none).

## 6. Ambience

Use one bed per scene environment (rain, river, city, room tone) with `gain_db` around -24 relative to VO RMS. Never hard-cut at scene boundaries: the incoming bed starts 1-2s early (J-cut) or the outgoing one extends 1-2s (L-cut), with 1.5s fades. Formation scenes can crossfade the bed as the world assembles. Ambience goes silent during a silence drop.

## 7. Levels and Mix Chain

All plan levels are dB relative to the voiceover. The mixer RMS-matches music and ambience to the VO's speech RMS, peak-matches SFX to the VO peak, then applies your offsets, so the plan stays valid for any voiceover loudness.

| Layer | Level | Processing |
| :--- | :--- | :--- |
| Voiceover | 0 dB anchor | high-pass 80 Hz, gentle 3:1 compression |
| Music under speech (`bed_db`) | -16 dB (range -14 to -18) | ducked by VO activity (80 ms attack, 400 ms release); high-pass 35 Hz; -3 dB dip at 2 kHz |
| Music in pauses, intro, outro (`open_db`) | -8 dB | ramps up and down automatically with the ducking |
| Impact / story SFX | -6 to -3 dB | high-pass 40 Hz |
| Transition / UI SFX | -12 to -8 dB | keep highs soft (low-pass if harsh) |
| Ambience | -26 to -22 dB | high-pass 40 Hz, optional low-pass |
| Master | -14 LUFS, -1.0 dBTP | single two-pass `loudnorm` at the end, never per layer |

Do not normalize layers separately and do not stack extra limiters. Run one `loudnorm` pass on the final mix.

## 8. `audio_plan.json` Schema

```json
{
  "meta": {
    "vo_path": "voiceover.wav",
    "runtime_s": 180.0,
    "tail_s": 2.0,
    "seed": 1,
    "format": "B",
    "timestamps_estimated": false
  },
  "music": [
    {
      "file": "audio_library/music/normal_bgm.mp3",
      "start": 0.0,
      "end": 92.0,
      "bed_db": -16,
      "open_db": -8,
      "in_fade": 0.3,
      "out_fade": 1.5,
      "src_offset": 0.0
    }
  ],
  "ambience": [
    {
      "file": "audio_library/ambience/rain.mp3",
      "start": 0.0,
      "end": 30.0,
      "gain_db": -24,
      "in_fade": 1.5,
      "out_fade": 1.5
    }
  ],
  "silence_drops": [
    {
      "t_start": 41.3,
      "t_end": 41.9,
      "reason": "key_number $440M"
    }
  ],
  "sfx": [
    {
      "t": 4.20,
      "file": "audio_library/sfx/simple_whoosh.mp3",
      "gain_db": -10,
      "align": "peak",
      "pan": 0.2,
      "pitch_jitter_pct": 5,
      "event_ref": "s02_cut"
    },
    {
      "t": 0.62,
      "file": "audio_library/sfx/heavy_impact.mp3",
      "gain_db": -4,
      "align": "peak",
      "pan": 0.0,
      "pitch_pct": -12,
      "reverb": 0.3,
      "event_ref": "bridge_drop"
    }
  ]
}
```

`align` is `start`, `peak` (default for hits and whooshes), or `end`. Optional SFX fields: `pitch_pct`, `pitch_jitter_pct`, `lowpass_hz`, `max_len_s`, `reverb`, `reverb_len_s`.

## 9. Workflow

1. Run `index_library.py` first if any new files were added to `audio_library/` (or `sound_design/`), then load `events.json` / `scene_blueprint.json`, word timestamps, and `audio_library/manifest.json`. Read `meta.format` and every scene's mode.
2. Derive events if `events.json` is missing: formation scenes -> one `formation_drop` per sprite `enter.at`; `transition_out` -> `wipe`/`crossfade`/`cut`; inline `highlight_words[]` subtitles -> `stamp`; `highlight_words[]` with a number or currency and `MINI_REVEAL` beats -> `key_number` (anchor `key_number` silence drops to the highlighted word's aligned timestamp or spoken phonetic span, because `script-writer` spells numbers out phonetically without digits); narrator presence changes -> `narrator_enter`; `disintegration` mode -> start/end events; chapter changes -> `chapter_break`.
3. Plan music (tracks per chapter, least-recently-used cross-video rotation, silence drops, tail), then ambience, then SFX using Sections 3 through 6.
4. Pick strictly from `audio_library/manifest.json`. Match tags, intensity, and duration; never leave `music` or `sfx` empty because an exact tag name wasn't found—pick the closest fitting local asset and shape it with `pitch_pct`, `pitch_jitter_pct`, `lowpass_hz`, `max_len_s`, and `reverb`.
5. Write `audio_plan.json` and run the Section 10 audit on the plan before rendering.
6. Render using `scripts/mix_audio.py` (requires `numpy`, `scipy`, `soundfile`, `ffmpeg`; enforces non-empty `music` and `sfx` plus file existence unless `--allow-vo-only` is passed):

```bash
python .agents/skills/audio-designer/scripts/mix_audio.py audio_plan.json --vo voiceover.wav --out final_audio.wav
# optional mux into the silent render:
python .agents/skills/audio-designer/scripts/mix_audio.py audio_plan.json --vo voiceover.wav --out final_audio.wav \
       --video silent.mp4 --out-video final.mp4
```

7. Read `final_audio_report.json`, fix anything failing the audit, re-render, and update `last_used_video` in `audio_library/manifest.json`.

## 10. Audit (Pass/Fail, Report Every Line)

1. **Loudness:** master within -14 +/- 1 LUFS, true peak at or below -1.0 dBTP, no clipping.
2. **Voice first:** `music_under_vo_db_rel_vo` in the report is -14 or lower. No SFX peak rises above the VO during speech.
3. **Local Library Integrity:** every asset is a local file present in `audio_library/manifest.json` and on disk, `music` and `sfx` are both non-empty, `reviewed: true`, `has_vocals: false` on all `type == "music"` tracks (`vocal_sfx` entries are `"type": "sfx"`), and `last_used_video` rotation is respected.
4. **Anti-clutter:** SFX density within limits, at least 40% of cuts silent, 1.5s minimum between transition SFX, no whoosh on plain cuts.
5. **Key words:** no sharp SFX lands on a stressed word's syllable.
6. **Coverage:** every `disintegration`, `highlight_words[]` `stamp`, `key_number`, `chapter_break`, and primary `formation_drop` event has a cue or an explicit reason for silence; routine micro-entries or secondary `formation_drop` events may stay silent to respect Section 5's ~1 SFX per 2.0–2.5s restraint ceiling.
7. **Silence drops:** at most one per 40s, at least 8s apart, each tied to a real event, with zero SFX landing inside any `silence_drops` window.
8. **Bridges:** every scene boundary has an ambience/music bridge of 1s or more, with no hard cuts.
9. **Sync:** cue times fall within one frame (about 33 ms at 30 fps) of their event; whoosh and hit peaks are aligned to the cut or landing frame.
10. **Ending:** Format A allows `tail_s: 0.45` with a clean `0.3s` fade; Format B/C has a `1.5-3.0s` tail and the music resolves.

## Gotchas

- Always run `index_library.py` after dropping new local audio files so `audio_library/manifest.json` stays current without wiping custom tags or `last_used_video`.
- Never leave `music` or `sfx` empty (`mix_audio.py` rejects VO-only plans by default); choose the closest matching local asset in `manifest.json` and vary it with `pitch_pct`, `pitch_jitter_pct`, `lowpass_hz`, `max_len_s`, and `reverb`.
- Do not search word timestamps for digits (`$440M`) when placing `key_number` cues; `script-writer` spells numbers out phonetically, so anchor to `align-words` / `highlight_words[]` timestamps or the spoken phonetic span instead.
- Cutting sound exactly at the video cut sounds fake. Always bridge with J/L cuts or crossfades.
- A whoosh on every cut is the most common amateur tell. Silence is a valid choice.
- Do not renormalize layers or add a second limiter. Mix against the VO, then run `loudnorm` once.
- Do not put a loud SFX on a key number's syllable. Land it in the gap before.
- Silence drops lose their power if used more than every 40 seconds.
