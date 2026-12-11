# The Honey Badger Pipeline — Master Orchestrator Rules (`GEMINI.md`)

Whenever the user asks to **"make a video"** (with or without a topic or format override), create `projects/<YYYY-MM-DD_slug>/` with a `state.json` checkpoint tracker and execute **Stages 1 through 9.5** sequentially—always reading the live `.agents/skills/*/SKILL.md` and `honey_badger_brand/` specs from this repo as the single source of truth. Run `python3 tools/upgrade_engine.py` once after a fresh clone so `animlib.py`, `render.py`, `motion_cards.py`, and `mix_audio.py` have all live anti-slop patches applied. Always resume from the last completed stage in `state.json` if interrupted.

---

## Single Source of Truth (Do Not Duplicate Rules Elsewhere)

- **Visual Style & 4-Layer Sandwich:** `honey_badger_brand/style_lock.md` & `honey_badger_brand/animation_pipeline.md`
- **Anti-Slop Pre-Flight & Audio SNR Gates:** `honey_badger_brand/ANTI_SLOP_CHECKPOINT.md`
- **Ground-Up Scene Direction & Pre-Drive Mute-Test Rubric:** `honey_badger_brand/SCENE_DIRECTOR_CHECKLIST.md`
- **Stage Skills:** `.agents/skills/{topic-selector,script-writer,designer,animator,audio-designer}/SKILL.md`
- **Independent QA Subagents:** `.agents/plugins/honey-badger-qa/agents/{asset-qc-director,visual-qa-director}.md`

---

## Cost & Thinking-Effort Routing

- **Low Effort (Mechanical Stages — Stages 3, 4, 6, 7, 9):** TTS voiceover generation/normalization, Whisper word alignment, Google Flow prompt submission & asset fetch, watermark removal / sheet slicing / neck calibration, and local audio mixing.
- **Medium Effort (Creative & QA Stages — Stages 1, 2, 5, 7.5, 8, 9.5):** Live topic discovery, script writing, ground-up Mixed-Media Kinetic Collage scene design, Stage 7.5 Asset Noun-Integrity QC (`asset-qc-director`), Stage 8 `animation_blueprint.json`, and Stage 9.5 100% Mute-Test Audit (`visual-qa-director`).
- **High Effort:** Reserved strictly for debugging pipeline Python code.

---

## Workspace Map & Shared Assets

- `.agents/skills/topic-selector/scripts/youtube_research.py` — Live YouTube Data API v3 demand, Outlier Ratio & format-gap checker.
- `.agents/skills/animator/scripts/asset_qc.py` — Stage 7.5 `2x2`/`3x2` head expression sheet slicer (`slice-grid`), OpenCV photo-body collar calibrator (`detect-neck`), and 3-sheet PNG cross-verification builder (`build-sheets`).
- `.agents/skills/animator/scripts/anti_slop_gates.py` — Enforces blueprint anti-slop gates (`check-blueprint`), generates 100% 2-frames-per-scene Mute-Test contact sheets (`qa-sheets`), and verifies Audio SNR + LUFS (`check-audio`).
- `.agents/skills/animator/scripts/render.py`, `animlib.py`, `motion_cards.py`, `validate_blueprint.py`, `spatial_engine.py`, `build_subtitles.py`, `chroma.py`, `qa_sheets.py` — Core 2.5D OpenCV/PIL/FFmpeg animation engine.
- `.agents/skills/audio-designer/scripts/index_library.py` & `mix_audio.py` — Local audio indexing and LUFS-normalized `-21 dB` ducked mixing (`-14.0 ± 0.5 LUFS`, `-1.0 dBTP`).
- `global_assets/narrator/manifest.json` — Optional mouthless stickman narrator pose anchors (strict quota: **0–2 Format A**, **3 Format B**, **5–6 Format C**; never main cast).
- `audio_library/manifest.json` — Local SFX, music, and ambience catalog (synced via Google Drive `Video_Pipeline/audio_library/` in cloud runs).
- `tools/upgrade_engine.py`, `tools/watermark_remover.py`, `tools/merge_vo.py` — Idempotent engine patcher, watermark cleaning, and 48 kHz VO stitching.

---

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

---

## Pipeline Stages (1 through 9.5)

1. **Stage 1 — Topic Selection (`topic-selector`):** Follow `.agents/skills/topic-selector/SKILL.md` (live discovery first, Overdone-Cliché Blacklist, Outlier Ratio + Format-Gap validation via `youtube_research.py` or live search, 40-point Viral + Visual rubric `>= 32/40`). Save `#1` brief to `projects/<slug>/topic_brief.md` (`stage_1_done: true`).
2. **Stage 2 — Script Writing (`script-writer`):** Follow `.agents/skills/script-writer/SKILL.md` (`7–11 word` / `<= 3.0s` *in medias res* action hook with zero leading dates or passive bio warmups, `8–16 word` TTS-breath sentences, mandatory 45–50% midpoint re-hook, Show-Don't-Duplicate visual economy, TTS-safe spelled-out numbers with `$ £ € ¥` ban and UK currency disambiguation, `<= 10-word` snap-cut/loop closer). Save to `projects/<slug>/script.txt` (plus optional `pinned_comment.txt`) (`stage_2_done: true`).
3. **Stage 3 — Voiceover Generation:** Generate punchy narration (`Puck` TTS or local `.wav` chunks merged via `tools/merge_vo.py` with `<= 0.03s` Frame-0 lead trim and `<= 0.10s` final-chunk tail trim), normalize to `-15 LUFS` mono 48 kHz `projects/<slug>/voiceover.wav` (`stage_3_done: true`).
4. **Stage 4 — Word Alignment:** Run Whisper + `animlib.py align-words` -> `projects/<slug>/words.json` so every subtitle chunk stays locked inside its own scene window (`stage_4_done: true`).
5. **Stage 5 — Ground-Up Visual Direction (`designer`) & `@shot-list-gatekeeper`:** Follow `.agents/skills/designer/SKILL.md`, `SCENE_DIRECTOR_CHECKLIST.md` Part 1, and `ANTI_SLOP_CHECKPOINT.md` (Frame-0 mid-action `s01 <= 3.0s` with zero empty-room warmup or stickman intro, calibrated `world_h: 0.36–0.44` waist-up bodies, `head_w / shoulder_w` `0.36–0.44`, literal nouns/plurality, dynamic zoom-in/zoom-out shot grammar, destination-aware motion, 4-scene gag cooldown). Pass the 1-line-per-scene shot list through `@shot-list-gatekeeper` until `VERDICT: APPROVED` (`stage_5_done: true`, `stage_5_approved: true`).
6. **Stage 6 — Image Generation:** Generate all `prompts.json` plates and `#FF00FF` sprites via Google Flow (Antigravity Drive bridge) or native image generation, unpacking into `projects/<slug>/raw_assets/` (`stage_6_done: true`).
7. **Stage 7 — Watermark Removal, Sheet Slicing & Neck Calibration:** Clean raw assets (`tools/watermark_remover.py`), key single `#FF00FF` sprites (`chroma.py key`), slice `2x2`/`3x2` head sheets (`asset_qc.py slice-grid`), and calibrate collar anchors (`asset_qc.py detect-neck`) (`stage_7_done: true`).
8. **Stage 7.5 — MANDATORY Asset Noun-Integrity & PNG Cross-Verification Gate:** Run `asset_qc.py build-sheets` and audit `qc_01_heads_grid.png`, `qc_02_rig_mounts.png`, and `qc_03_plates_watermarks.png` via `asset-qc-director` against `SCENE_DIRECTOR_CHECKLIST.md` Part 2. Stage 8 is BLOCKED until `ASSET_QC_VERDICT: APPROVED` (`stage_7_5_qc_approved: true`).
9. **Stage 8 — 2.5D Kinetic Animation & Silent Render (`animator`):** Follow `.agents/skills/animator/SKILL.md`. Compile 4-layer `animation_blueprint.json` (Frame-0 mid-action `s01 <= 3.0s`, live `neck_uv` pinning, `cutout_shadow: true`, `_fit_font` cards, per-video `custom_fx.py`), pass BOTH `validate_blueprint.py` (`0 error(s)`) AND `anti_slop_gates.py check-blueprint` (`0 error(s)`), and render `silent.mp4` + `events.json` (`stage_8_done: true`).
10. **Stage 9 — Sound Design, Mastering & Audio SNR Gate (`audio-designer`):** Follow `.agents/skills/audio-designer/SKILL.md`. Render `-14.0 ± 0.5 LUFS` / `-1.0 dBTP` master (Frame-0 audio punch `in_fade <= 0.05s` + opening SFX in `0.0–0.2s`, `-21 dB` ducked BGM under VO, `-12 dB` open, `-4.5 dB` vocal pocket at `2.2 kHz`, hard Format A outro tail `<= 0.25s`) via `mix_audio.py`, mux `final.mp4`, and pass `anti_slop_gates.py check-audio` (`VO_LUFS - BGM_ducked_LUFS >= 18.0 dB`) (`stage_9_done: true`).
11. **Stage 9.5 — MANDATORY Pre-Drive 100% Mute-Test Critic Audit (HARD BLOCKER):** Run `anti_slop_gates.py qa-sheets` (`25%` and `75%` across **100% of scenes**), inspect every batch sheet via `visual-qa-director` against the 6-point rubric in `SCENE_DIRECTOR_CHECKLIST.md` Part 3, and fix/re-render any failing scene BEFORE uploading `final.mp4` to Google Drive `Video_Pipeline/outbox/` (`stage_9_5_mute_test_approved: true`).
