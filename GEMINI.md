# The Honey Badger Pipeline — Master Orchestrator Rules (`GEMINI.md`)

Whenever the user asks to **"make a video"** (with or without a topic or format override), create `projects/<YYYY-MM-DD_slug>/` with a `state.json` checkpoint tracker and execute **Stages 1 through 9.5** sequentially—always reading the live `.agents/skills/*/SKILL.md` and `honey_badger_brand/` specs from this repo as the single source of truth. Always resume from the last completed stage in `state.json` if interrupted.

## Single Source of Truth

- **Visual Style & 4-Layer Sandwich:** `honey_badger_brand/style_lock.md` & `honey_badger_brand/animation_pipeline.md`
- **Ground-Up Scene Direction & Pre-Drive Mute-Test Rubric:** `honey_badger_brand/SCENE_DIRECTOR_CHECKLIST.md`
- **Stage Skills:** `.agents/skills/{topic-selector,script-writer,designer,animator,audio-designer}/SKILL.md`
- **Independent QA Subagents:** `.agents/plugins/honey-badger-qa/agents/{asset-qc-director,visual-qa-director}.md`

## Cost & Thinking-Effort Routing

- **Low Effort (Mechanical Stages — Stages 3, 4, 6, 7, 9):** Multi-voice TTS generation/normalization, Whisper word alignment, Google Flow prompt submission & asset fetch, watermark removal / sheet slicing / neck calibration, and local audio mixing.
- **Medium Effort (Creative & QA Stages — Stages 1, 2, 5, 7.5, 8, 9.5):** Live topic discovery, high-stakes causal-chain script writing, ground-up Mixed-Media Kinetic Collage scene design, Stage 7.5 Asset Noun-Integrity QC (`asset-qc-director`), Stage 8 `animation_blueprint.json`, and Stage 9.5 100% Mute-Test Audit (`visual-qa-director`).
- **High Effort:** Reserved strictly for debugging pipeline Python code.

## Workspace Map & Shared Assets

- `.agents/skills/topic-selector/scripts/youtube_research.py` — Runs 3 distinct keyword searches per topic on YouTube Data API v3; drops any topic with `> 2` animated/explainer Shorts published in the last 6 months.
- `.agents/skills/animator/scripts/asset_qc.py` — Stage 7.5 `2x2`/`3x2` head expression sheet slicer (`slice-grid`), OpenCV photo-body collar calibrator (`detect-neck`), and 3-sheet PNG cross-verification builder (`build-sheets`).
- `.agents/skills/animator/scripts/render.py`, `animlib.py`, `motion_cards.py`, `validate_blueprint.py`, `spatial_engine.py`, `build_subtitles.py`, `chroma.py`, `qa_sheets.py` — Core 2.5D OpenCV/PIL/FFmpeg animation engine (live `neck_uv` pinning, cutout shadows, `_fit_font` cards, `1.0–2.4x` camera zooms, 9:16 portrait spatial solver, scene-locked subtitles, and 100% Mute-Test contact sheets).
- `.agents/skills/audio-designer/scripts/index_library.py` & `mix_audio.py` — Local audio indexing and LUFS-normalized `-11.5 dB` audible ducked BGM mixing + dynamic mood-matched track switching (`-14.0 ± 0.5 LUFS`, `-1.0 dBTP`, `final_audio_report.json`).
- `global_assets/narrator/manifest.json` — Optional mouthless stickman narrator pose anchors (strict quota: **0 default in Format A**, **0–3 Format B**, **0–6 Format C** only if visually cohesive; never main cast).
- `audio_library/manifest.json` — Local SFX, music, and ambience catalog (synced via Google Drive `Video_Pipeline/audio_library/` in cloud runs).
- `tools/watermark_remover.py`, `tools/merge_vo.py` — Watermark cleaning and multi-voice `-15 LUFS` loudness-matched 48 kHz VO stitching.

## State Checkpoint (`projects/<YYYY-MM-DD_slug>/state.json`)

```json
{
  "slug": "",
  "format": "A",
  "stage_1_done": false,
  "stage_2_done": false,
  "stage_3_done": false,
  "stage_4_done": false,
  "stage_5_done": false,
  "stage_5_approved": false,
  "stage_6_done": false,
  "stage_7_done": false,
  "stage_7_5_qc_approved": false,
  "stage_8_done": false,
  "stage_9_done": false,
  "stage_9_5_mute_test_approved": false
}
```

## Pipeline Stages (1 through 9.5)

1. **Stage 1 — Topic Selection (`topic-selector`):** Follow `.agents/skills/topic-selector/SKILL.md` (check `covered_topics.md` first, apply 3 High-Stakes Heavyweight Human/Event Pillars—billionaire/founder egos, rulers/historical legends, or high-stakes survival/betrayal colliding with a major event or figure; **HARD BAN** on science, science history, and scientists unless strictly everyday science, plus dry real-estate trivia and faceless corporate PR stunts—**3 different keyword searches** per topic via `youtube_research.py` or `youtube_mcp:search`, drop only if `> 2` animated/explainer Shorts posted within the last 6 months, 40-point rubric `>= 32/40`). Save `#1` brief to `projects/<slug>/topic_brief.md` (`stage_1_done: true`).
2. **Stage 2 — Script Writing (`script-writer`):** Follow `.agents/skills/script-writer/SKILL.md` (**Visceral Hook + Flexible Power-Anchor Reveal (S1 or S2–4) + Breathless Causal-Chain + Natural-Only Character Interrupts**: direct-action Frame-0 hook with zero leading dates, never hardcoding a famous name into Sentence 1 when a delayed reveal in Sentences 2–4 creates a stronger second retention spike, relentless causal-chain glue `because`/`which meant`/`so`/`as soon as`/`until`/`yet somehow`, **0–2 natural `4–10 word` character interrupts ONLY when authentic and seamless—never forced filler** tagged `[NARRATOR: Puck]` / `[CHARACTER: Charon|Fenrir|Kore|Aoede]`, TTS-safe spelled-out numbers, Format A strictly `35–45s` / `95–130 words`, `<= 10-word` snap-cut/loop closer). Save to `projects/<slug>/script.txt` and `pinned_comment.txt` (`stage_2_done: true`).
3. **Stage 3 — Multi-Voice Voiceover Generation:** Synthesize each speaker block using human-tuned Google TTS (`Puck` narrator + natural character voices `Charon`, `Fenrir`, `Kore`, `Aoede` matching emotion tags, `<short pause>` tags, `atempo=1.02–1.05` max), then stitch and loudness-match all chunks via `tools/merge_vo.py` (`-15 LUFS` per chunk, `<= 0.03s` Frame-0 lead trim, `<= 0.10s` final-chunk tail trim, mono 48 kHz PCM) -> `projects/<slug>/voiceover.wav` (`stage_3_done: true`).
4. **Stage 4 — Word Alignment:** Run Whisper + `animlib.py align-words` -> `projects/<slug>/words.json` (`stage_4_done: true`).
5. **Stage 5 — Ground-Up Visual Direction (`designer`) & `@shot-list-gatekeeper`:** Follow `.agents/skills/designer/SKILL.md` and `SCENE_DIRECTOR_CHECKLIST.md` Part 1 (Format A scenes **2.0–2.5s**, Frame-0 mid-action `s01` with zero empty-room warmup or stickman intro, **Character-Speaking Beat Sync** cutting to a tight `1.4–2.0x` shot + expression swap + optional 2–4 word `comic_bubble` on every secondary character voice line, deep `1.0–2.4x` zoom & panoramic multi-zone contrast choreography plus slow pushes, calibrated waist-up bodies & head-to-shoulder ratio `0.36–0.44`). Output `scene_blueprint.json` + `prompts.json` and pass the 1-line-per-scene shot list through `@shot-list-gatekeeper` until `VERDICT: APPROVED` (`stage_5_done: true`, `stage_5_approved: true`).
6. **Stage 6 — Image Generation:** Generate all `prompts.json` paper-textured editorial plates and `#FF00FF` sprites via Google Flow (Antigravity Drive bridge) or native image generation, unpacking into `projects/<slug>/raw_assets/` (`stage_6_done: true`).
7. **Stage 7 — Watermark Removal, Sheet Slicing & Neck Calibration:** Clean raw assets (`tools/watermark_remover.py`), key single `#FF00FF` sprites (`chroma.py key`), slice `2x2`/`3x2` head sheets (`asset_qc.py slice-grid`), and calibrate collar anchors (`asset_qc.py detect-neck`) (`stage_7_done: true`).
8. **Stage 7.5 — MANDATORY Asset Noun-Integrity & PNG Cross-Verification Gate:** Run `asset_qc.py build-sheets` and audit `qc_01_heads_grid.png`, `qc_02_rig_mounts.png`, and `qc_03_plates_watermarks.png` via `asset-qc-director` against `SCENE_DIRECTOR_CHECKLIST.md` Part 2. Stage 8 is BLOCKED until `ASSET_QC_VERDICT: APPROVED` (`stage_7_5_qc_approved: true`).
9. **Stage 8 — 2.5D Kinetic Animation & Silent Render (`animator`):** Follow `.agents/skills/animator/SKILL.md`. Compile 4-layer `animation_blueprint.json` (Format A `2.0–2.5s` scenes, live pixel-locked `neck_uv` pinning, `cutout_shadow: true`, `_fit_font` cards, scene-locked `build_subtitles.py --blueprint`, `1.0–2.4x` camera zooms + slow pushes, per-video `custom_fx.py`), pass `validate_blueprint.py` (`0 error(s)`), and render `silent.mp4` + `events.json` (`stage_8_done: true`).
10. **Stage 9 — Sound Design & Mastering (`audio-designer`):** Follow `.agents/skills/audio-designer/SKILL.md`. Render `-14.0 ± 0.5 LUFS` / `-1.0 dBTP` master (`-11.5 dB` audible ducked BGM under VO, `-8.0 dB` open, `-2.8 dB` vocal pocket at `2.2 kHz`, dynamic mood-matched BGM track switching at tonal pivots, Frame-0 audio punch `in_fade <= 0.05s`, Format A outro tail `<= 0.25s`) via `mix_audio.py`, inspect `final_audio_report.json`, and mux `final.mp4` (`stage_9_done: true`).
11. **Stage 9.5 — MANDATORY Pre-Drive 100% Mute-Test Critic Audit (HARD BLOCKER):** Run `qa_sheets.py --full-video final.mp4 --blueprint animation_blueprint.json --out-prefix qa_sheets` (`25%` and `75%` across **100% of scenes**), inspect every batch sheet via `visual-qa-director` against the 6-point rubric in `SCENE_DIRECTOR_CHECKLIST.md` Part 3, and fix/re-render any failing scene BEFORE uploading `final.mp4` to Google Drive `Video_Pipeline/outbox/` (`stage_9_5_mute_test_approved: true`).


## Handcrafted / No-Slop Pre-Publish Hygiene & Visual Cohesion
- **First 3 Seconds = Direct Action & Instant Clarity:** Opening frames (`0:00–0:03`) must show direct physical action that any viewer understands instantaneously without reading dense text.
- **No Cheap Random 2D Stickman Cameos:** Do not drop random 2D stickman characters into the editorial collage world where they clash (`0` stickman scenes default in Format A; optional `0..3` in Format B and `0..6` in Format C only if visually cohesive).
- **Paper-Textured Editorial Plates (`AI use: No`):** Prompt all Google Flow plates as visibly paper-textured, editorial collage art—never photorealistic depictions of real people or fake news scenes.
- **Audio Licenses & Unlisted Check:** Save Pixabay `.txt` Content ID certificates in `audio_library/licenses/` (or use safelisted Epidemic Sound), upload every video **Unlisted** first for Studio Copyright Check, and pin **one sharp dilemma question** in the comments.

## Compulsory 3D Motion Cards & Dynamic BGM
- **3D Motion Cards Everywhere:** All text boxes and motion cards in `card_3d.py` + `motion_cards.py` MUST render with the compulsory 3D extruded bevel, perspective tilt, and soft elevated drop shadow (never flat 2D). Keep text boxes sparse (only key numeric/diegetic beats).
- **Mood-Matched Dynamic BGM:** Select BGM tracks per emotional act from `audio_library/manifest.json` and switch tracks cleanly at major tonal pivots (`bed_db: -11.5`, `open_db: -8.0`, `eq_dip_db: -2.8`) instead of letting one faint track drone unchanged.
