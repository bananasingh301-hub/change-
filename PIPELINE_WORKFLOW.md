# Mixed-Media Kinetic Collage Pipeline — Quick Reference (Stages 1–9.5)

Full canonical rules live in `GEMINI.md` (Single Source of Truth).

## Supported Formats & Cadence
- **Format A (Shorts, 9:16, `1080x1920`):** Strictly **35–45 seconds** (**95–130 spoken words**, `0.25–0.50s` opening 3s -> `1.0–2.0s` next 10s -> `<= 2.0s` hard ceiling + `1.5s` bursts at 25%/50%/75%), 0 stickman narrator scenes across ALL formats A/B/C (pure cohesive editorial collage).
- **Format B (Mid-Form, 16:9, `1920x1080`):** **1–5 minutes** (`260–850 words`, planned every 2 days).
- **Format C (Long-Form, 16:9, `1920x1080`):** **10 minutes** (`1,550–1,750 words`, planned every 4 days; unlocks 8+ min mid-roll ads and Related Video bridge from Shorts).

## Stages 1–9.5
1. **Stage 1 (`topic-selector`):** Check `covered_topics.md` first -> apply Ultra-Popular Secret / Absurd "What If" / High-Stakes Legends pillars -> run 3 keyword searches via `youtube_research.py` (drop ONLY if `> 2` animated/explainer Shorts were posted in the last 6 months) -> `topic_brief.md`.
2. **Stage 2 (`script-writer`):** Thriller urgency + mandatory emotion + intertwined causal-chain flow + rehooks every 5s (0–20s) and 10s (20s+) + seamless replay loop + **mandatory 1–2 secondary character TTS voices** in Format A (`[NARRATOR: Puck]` / `[CHARACTER: Charon|Fenrir|Kore|Aoede]`) -> `script.txt` + `pinned_comment.txt`.
3. **Stage 3 (Multi-Voice Voiceover):** Synthesize each speaker chunk via human-tuned Google TTS (`atempo=1.02–1.05` max) -> splice & loudness-match with `tools/merge_vo.py` (`-15 LUFS`/chunk, `48 kHz` mono PCM, `<= 0.03s` Frame-0 lead, `<= 0.10s` final tail) -> `voiceover.wav`.
4. **Stage 4 (Alignment):** Whisper + `animlib.py align-words` (auto-strips `[NARRATOR:...]` / `[CHARACTER:...]` / `<short pause>` tags) -> `words.json`.
5. **Stage 5 (`designer` + `@shot-list-gatekeeper`):** Ground-up direction (`GEMINI.md` pacing curve, clutter-free Frame 0, `<= 3.0s` camera angle rule, smooth transitions, tight speaking cuts with `speaking: true`, rich props, shock gags, viral FX, `<= 1` text box, visibly paper-textured editorial plates) -> `scene_blueprint.json` + `prompts.json` -> Gatekeeper `APPROVED`.
6. **Stage 6 (Image Gen):** Generate all `prompts.json` paper-textured editorial plates and animatable `#FF00FF` sprites -> `raw_assets/`.
7. **Stage 7 (Asset Prep):** `tools/watermark_remover.py` -> `chroma.py key` -> `asset_qc.py slice-grid` -> `asset_qc.py detect-neck` (torso-centered).
8. **Stage 7.5 (Asset QC Gate):** `asset_qc.py build-sheets` -> `asset-qc-director` approves `qc_01`, `qc_02`, `qc_03`.
9. **Stage 8 (`animator`):** `spatial_engine.py` + `build_subtitles.py --blueprint` (`y = 0.74`) -> `animation_blueprint.json` -> `validate_blueprint.py` (`0 error(s)`) -> `render.py` (`tail_s: 0.20`, living character animation, viral FX, smooth transitions) -> `silent.mp4` + `events.json`.
10. **Stage 9 (`audio-designer`):** `mix_audio.py` (`-11.5 dB` audible ducked BGM, `-8.0 dB` open, `-2.8 dB @ 2.2 kHz`, stereo-preserving reverb, `-14.0 ± 0.5 LUFS`, `<= -1.0 dBTP`, `<= 0.25s` tail) -> `final_audio.wav`, `final_audio_report.json`, `final.mp4`.
11. **Stage 9.5 (Pre-Drive Mute-Test Gate & Pre-Publish Hygiene):** `qa_sheets.py --full-video` -> `visual-qa-director` audits 100% of scenes -> upload **Unlisted** first -> pin 1 sharp dilemma question -> log topic in `covered_topics.md`.
