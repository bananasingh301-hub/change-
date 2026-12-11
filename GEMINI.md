# The Honey Badger Pipeline — Master Orchestrator Rules (`GEMINI.md`)

Whenever the user asks to **"make a video"** (with or without a topic or format override), create `projects/<YYYY-MM-DD_slug>/` with a `state.json` checkpoint tracker and execute **Stages 1 through 9.5** sequentially—always reading the live `.agents/skills/*/SKILL.md` and `honey_badger_brand/` specs from this repo as the single source of truth. Always resume from the last completed stage in `state.json` if interrupted.

## Supported Formats & Cadence

- **Format A (Shorts, 9:16 `1080x1920`):** Strictly **35–45 seconds** (`2.0–2.5s` scenes), 0 random 2D stickman cameos (pure cohesive editorial collage).
- **Format B (Mid-Form, 16:9 `1920x1080`):** **1–5 minutes** (every 2 days).
- **Format C (Long-Form, 16:9 `1920x1080`):** **10 minutes** (every 4 days; unlocks 8+ min mid-roll ads and Shorts Related Video funnel).

## Single Source of Truth

- **Visual Style & 4-Layer Sandwich:** `honey_badger_brand/style_lock.md` & `honey_badger_brand/animation_pipeline.md`
- **Ground-Up Scene Direction & Pre-Drive Mute-Test Rubric:** `honey_badger_brand/SCENE_DIRECTOR_CHECKLIST.md`
- **Covered Topics Registry:** `covered_topics.md` (never repeat a produced topic)
- **Stage Skills:** `.agents/skills/{topic-selector,script-writer,designer,animator,audio-designer}/SKILL.md`
- **Independent QA Subagents:** `.agents/plugins/honey-badger-qa/agents/{asset-qc-director,visual-qa-director}.md`

## Cost & Thinking-Effort Routing

- **Low Effort (Mechanical Stages — Stages 3, 4, 6, 7, 9):** TTS voiceover generation/normalization, Whisper word alignment, Google Flow prompt submission & asset fetch, watermark removal / sheet slicing / neck calibration, and local audio mixing.
- **Medium Effort (Creative & QA Stages — Stages 1, 2, 5, 7.5, 8, 9.5):** Live topic discovery, script writing, ground-up Mixed-Media Kinetic Collage scene design, Stage 7.5 Asset Noun-Integrity QC (`asset-qc-director`), Stage 8 `animation_blueprint.json`, and Stage 9.5 100% Mute-Test Audit (`visual-qa-director`).
- **High Effort:** Reserved strictly for debugging pipeline Python code.

## Workspace Map & Shared Assets

- `.agents/skills/topic-selector/scripts/youtube_research.py` — Checks `covered_topics.md` first, runs 3 distinct keyword searches per topic on YouTube Data API v3, and drops a topic ONLY if `> 2` animated/explainer Shorts were posted in the last 6 months.
- `.agents/skills/animator/scripts/asset_qc.py` — Stage 7.5 `2x2`/`3x2` head expression sheet slicer (`slice-grid`), OpenCV photo-body collar calibrator (`detect-neck`), and 3-sheet PNG cross-verification builder (`build-sheets`).
- `.agents/skills/animator/scripts/render.py`, `animlib.py`, `motion_cards.py`, `validate_blueprint.py`, `spatial_engine.py`, `build_subtitles.py`, `chroma.py`, `qa_sheets.py` — Core 2.5D OpenCV/PIL/FFmpeg animation engine (live `neck_uv` pinning, cutout shadows, `_fit_font` cards, `1.0–2.4x` camera zooms, 9:16 + 16:9 spatial solver, scene-locked subtitles, and 100% Mute-Test contact sheets).
- `.agents/skills/audio-designer/scripts/index_library.py` & `mix_audio.py` — Local audio indexing and LUFS-normalized `-14 dB` ducked BGM mixing (`-14.0 ± 0.5 LUFS`, `-1.0 dBTP`, `final_audio_report.json`).
- `audio_library/manifest.json` & `audio_library/licenses/` — Local SFX, music, ambience catalog and Pixabay `.txt` Content ID license certificates.
- `global_assets/narrator/manifest.json` — Optional mouthless stickman narrator poses (`0` default for Format A so the editorial collage stays cohesive; optional `0..3` Format B, `0..6` Format C only if visually unified).
- `tools/watermark_remover.py`, `tools/merge_vo.py` — Watermark cleaning and 48 kHz VO stitching.

## Pipeline Stages (1 through 9.5)

1. **Stage 1 — Topic Selection (`topic-selector`):** Check `covered_topics.md` (never repeat), enforce the **3 Tier-1 Pillars** (*Absurd Corporate Backfires*, *Bizarre Legal & Tax Loopholes*, *Accidental Billion-Dollar Mistakes*) + **Mass-Recognizable Anchor Rule** (famous brands/places/people/blunders only), and run 3 keyword searches via `youtube_research.py` (drop only if `> 2` animated/explainer Shorts posted in the last 6 months). Save `#1` brief to `projects/<slug>/topic_brief.md`.
2. **Stage 2 — Script Writing (`script-writer`):** Deadpan spoken script (`7–11 word` / `<= 2.5s` direct-action hook, zero leading dates, Format A `35–45s` / `95–130 words`, Format B `1–5m`, Format C `10m` / `1,550–1,750 words`, `<= 10-word` snap-cut closer + `pinned_comment.txt` dilemma question).
3. **Stage 3 — Voiceover Generation:** Human-tuned Google TTS (`Puck` or `Charon`, natural conversational style with `<short pause>` tags, `atempo=1.02–1.05` max), merged via `tools/merge_vo.py` (`-15 LUFS` mono 48 kHz `voiceover.wav`).
4. **Stage 4 — Word Alignment:** Whisper + `animlib.py align-words` -> `words.json`.
5. **Stage 5 — Ground-Up Visual Direction (`designer`) & `@shot-list-gatekeeper`:** Format A scenes `2.0–2.5s`, **First 3 Seconds = Direct Action & Instant Clarity**, `1.0–2.4x` zooms & panoramic contrast choreography + slow pushes, visibly **paper-textured/editorial plates** (`AI use: No`), `0` random 2D stickman cameos -> `scene_blueprint.json` + `prompts.json` -> Gatekeeper `APPROVED`.
6. **Stage 6 — Image Generation:** Generate all `prompts.json` plates and `#FF00FF` sprites -> `raw_assets/`.
7. **Stage 7 — Asset Prep:** `watermark_remover.py` -> `chroma.py key` -> `asset_qc.py slice-grid` -> `asset_qc.py detect-neck`.
8. **Stage 7.5 — Asset QC Gate:** `asset_qc.py build-sheets` -> `asset-qc-director` approves `qc_01`, `qc_02`, `qc_03`.
9. **Stage 8 — Animation & Silent Render (`animator`):** `spatial_engine.py` (`9:16` Format A, `16:9` Format B/C) + `build_subtitles.py --blueprint` -> `animation_blueprint.json` -> `validate_blueprint.py` (`0 error(s)`) -> `render.py` -> `silent.mp4` + `events.json`.
10. **Stage 9 — Sound Design & Mastering (`audio-designer`):** `mix_audio.py` (`-14.0 dB` ducked BGM, `-10.0 dB` open, `-4.5 dB @ 2.2 kHz`, `-14.0 ± 0.5 LUFS`, `<= -1.0 dBTP`, `<= 0.25s` tail) -> `final_audio_report.json` + `final.mp4`. Archive Pixabay `.txt` certificates in `audio_library/licenses/`.
11. **Stage 9.5 — Pre-Drive Mute-Test Audit & Pre-Publish Hygiene:** `qa_sheets.py --full-video final.mp4 --blueprint animation_blueprint.json --out-prefix qa_sheets` -> `visual-qa-director` approves 100% of scenes -> upload **Unlisted** first for Studio Copyright Check -> pin **one sharp dilemma question** -> log topic in `covered_topics.md`.
