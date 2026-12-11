# Mixed-Media Kinetic Collage Pipeline — Quick Reference (Stages 1–9.5)

Full rules live in `GEMINI.md`, `honey_badger_brand/`, and `.agents/skills/*/SKILL.md`.

## Supported Formats & Cadence
- **Format A (Shorts, 9:16, `1080x1920`):** Strictly **35–45 seconds** (**95–130 spoken words**, `2.0–2.5s` scenes), 0 random 2D stickman cameos (pure cohesive editorial collage).
- **Format B (Mid-Form, 16:9, `1920x1080`):** **1–5 minutes** (`260–850 words`, planned every 2 days).
- **Format C (Long-Form, 16:9, `1920x1080`):** **10 minutes** (`1,550–1,750 words`, planned every 4 days; unlocks 8+ min mid-roll ads and Related Video bridge from Shorts).

## Stages 1–9.5
1. **Stage 1 (`topic-selector`):** Check `covered_topics.md` first (never repeat a produced topic) -> apply **3 Tier-1 Pillars** (*Absurd Corporate Backfires*, *Bizarre Legal & Tax Loopholes*, *Accidental Billion-Dollar Mistakes*) + **Mass-Recognizable Anchor Rule** (famous brands/places/people/blunders only) -> run 3 keyword searches via `youtube_research.py` (drop ONLY if `> 2` animated/explainer Shorts were posted in the last 6 months) -> `topic_brief.md`.
2. **Stage 2 (`script-writer`):** **Hook + Breathless Causal-Chain + Multi-Voice Character Interrupts** script (direct-action Frame-0 hook with zero leading dates, relentless causal-chain glue like `because`/`which meant`/`so`/`as soon as`/`until`, **2–3 punchy `4–10 word` multi-voice character interrupts** tagged `[NARRATOR: Puck]` / `[CHARACTER: Fenrir|Charon|Kore|Aoede]`, clear bad guys, stakes & banter, TTS-safe spelled-out numbers, Format A `35–45s` / `95–130 words`, Format B `1–5m`, Format C `10m`) -> `script.txt` + `pinned_comment.txt`.
3. **Stage 3 (Multi-Voice Voiceover):** Synthesize each speaker chunk via human-tuned Google TTS (`Puck` narrator + `Fenrir`/`Charon`/`Kore`/`Aoede` character voices with emotion direction and `<short pause>` tags, `atempo=1.02–1.05` max) -> splice & loudness-match all speaker chunks with `tools/merge_vo.py` (`-15 LUFS` per chunk, `48 kHz` mono PCM, `<= 0.03s` Frame-0 lead, `<= 0.10s` final tail) -> `voiceover.wav`.
4. **Stage 4 (Alignment):** Whisper + `animlib.py align-words` -> `words.json`.
5. **Stage 5 (`designer` + `@shot-list-gatekeeper`):** Ground-up direction (`SCENE_DIRECTOR_CHECKLIST.md`, Format A `2.0–2.5s` scenes, **First 3 Seconds = Direct Action & Instant Clarity**, **Character-Speaking Beat Sync** cutting to tight `1.4–2.0x` shot + expression swap + optional 2–4 word `comic_bubble` whenever a character voice speaks, `1.0–2.4x` zooms & panoramic contrast choreography + slow pushes, visibly **paper-textured/editorial plates** for `AI use: No`) -> `scene_blueprint.json` + `prompts.json` -> Gatekeeper `APPROVED`.
6. **Stage 6 (Image Gen):** Generate all `prompts.json` paper-textured editorial plates and `#FF00FF` sprites -> `raw_assets/`.
7. **Stage 7 (Asset Prep):** `tools/watermark_remover.py` -> `chroma.py key` -> `asset_qc.py slice-grid` -> `asset_qc.py detect-neck`.
8. **Stage 7.5 (Asset QC Gate):** `asset_qc.py build-sheets` -> `asset-qc-director` approves `qc_01`, `qc_02`, `qc_03`.
9. **Stage 8 (`animator`):** `spatial_engine.py` (`9:16` for Format A, `16:9` for Format B & C) + `build_subtitles.py --blueprint` -> `animation_blueprint.json` -> `validate_blueprint.py` (`0 error(s)`) -> `render.py` -> `silent.mp4` + `events.json`.
10. **Stage 9 (`audio-designer`):** `mix_audio.py` (`-14 dB` ducked BGM, `-10 dB` open, `-4.5 dB @ 2.2 kHz`, `-14.0 ± 0.5 LUFS`, `<= -1.0 dBTP`, `<= 0.25s` tail) -> `final_audio.wav`, `final_audio_report.json`, `final.mp4`. Archive Pixabay `.txt` certificates in `audio_library/licenses/`.
11. **Stage 9.5 (Pre-Drive Mute-Test Gate & Pre-Publish Hygiene):** `qa_sheets.py --full-video final.mp4 --blueprint animation_blueprint.json --out-prefix qa_sheets` -> `visual-qa-director` audits 100% of scenes -> upload **Unlisted** first for Studio Copyright Check -> pin **one sharp dilemma question** in comments -> log topic in `covered_topics.md`.
