# Pipeline Quick Runbook (Stages 1–9.5)

Canonical visual, pacing, rig, and audio rules live exclusively in `GEMINI.md`.

1. **Stage 1 (`topic-selector` + `topic-script-director`):** Check `covered_topics.md` -> invent 5 diverse candidates (4+ categories, max 1–2 What-Ifs) -> run `python .agents/skills/topic-selector/scripts/youtube_research.py "<q1>" "<q2>" "<q3>" --out projects/<slug>/topic_research.json` (prioritizing proven-demand `1M+` single-video outliers) -> pass independent `topic-script-director` QA (`VERDICT: APPROVED`) -> human `TOPIC_GATE` approval -> save `topic_brief.md`.
2. **Stage 2 (`script-writer` + `topic-script-director`):** Write speaker-tagged `script.txt` (`[NARRATOR: Puck]` + `[CHARACTER: Charon|Fenrir|Kore|Aoede]` reaction-only secondary voices, high-suspense 3s emotional hook, unbroken clause-welded domino chain, `not only... but...` double-reversal closer, 5-Micro-Detail Gate, replay loop; Format A `35–58s` / `115–190` words) + `pinned_comment.txt` -> pass independent `topic-script-director` QA (`VERDICT: APPROVED`) -> human `SCRIPT_GATE` approval.
3. **Stage 3 (Multi-Voice VO):** Synthesize speaker chunks (`atempo=1.02–1.05` max) -> `python tools/merge_vo.py projects/<slug>/vo_chunks/ --out projects/<slug>/voiceover.wav`.
4. **Stage 4 (Alignment):** Whisper -> `python .agents/skills/animator/scripts/animlib.py align-words words_raw.json script.txt --brief topic_brief.md --out words.json`.
5. **Stage 5 (`designer` + `@shot-list-gatekeeper`):** Produce `scene_blueprint.json` + `prompts.json` (DSLR plates with `plate_motion_axis` + dramatic `TOP_DOWN`/`OTS_BACK_OF_HEAD`/`CUTAWAY_CROSS_SECTION` angles + native 2-way `split_screen` + 3-plane `W3` occluders, 16-state `4x4` expression sheets ending in `eyes_closed_blink`, reference-chained `3x3`/`4x3` human `SPRITE_SHEET`s, `W2H` foreground hands, story-driven `focus_target` camera choreography, 0–2 focal props, 0–5 optional flat diegetic cards, and grounded `cinematic_fx`) -> pass `@shot-list-gatekeeper` (`VERDICT: APPROVED`).
6. **Stage 6 (Image Gen):** Generate all `prompts.json` assets in Google Flow (Batch 1 independent parallel; Batch 2 reference-chained `SPRITE_SHEET`s) -> `projects/<slug>/raw_assets/`.
7. **Stage 7 (Asset Prep):**
   - `python tools/watermark_remover.py projects/<slug>/raw_assets/ --out projects/<slug>/assets/`
   - `python .agents/skills/animator/scripts/chroma.py key <in> <out>` (single cutouts)
   - `python .agents/skills/animator/scripts/asset_qc.py slice-grid <sheet> assets/keyed --prefix <char> --cols 4 --rows 4` (16-state expression sheets + true chin anchors)
   - `python .agents/skills/animator/scripts/asset_qc.py slice-action-sheet <sheet> assets/sheets/<id> --cols 4 --rows 3` (`3x3`/`4x3`/`4x4`/dense `SPRITE_SHEET`s)
   - `python .agents/skills/animator/scripts/asset_qc.py detect-neck assets/keyed --out projects/<slug>/neck_anchors.json` (collar seeds, `is_cropped_bottom`, and `screen_box`)
8. **Stage 7.5 (Asset QC & Vision Collar Pinning Gate):**
   - `python .agents/skills/animator/scripts/asset_qc.py build-sheets scene_blueprint.json --assets-dir assets --neck-anchors neck_anchors.json --out-dir qc_sheets`
   - Inspect `qc_00_collar_grid.png` (2.5x zoomed collar inset + `[CROPPED: PIN wy>=1.0]` tags) -> pin exact visual `(neck_x, neck_y)` into `neck_anchors.json` & `neck_uv` -> re-run `build-sheets` to confirm 1:1 weld on `qc_02_rig_mounts.png`, and clean cutouts on `qc_05_keyed_cutouts.png` -> `asset-qc-director` approves.
9. **Stage 8 (`animator`):**
   - `python .agents/skills/animator/scripts/spatial_engine.py scene_blueprint.json --assets-dir assets --out spatial_seed.json`
   - `python .agents/skills/animator/scripts/build_subtitles.py words.json --blueprint animation_blueprint.json --format A --out subtitles_seed.json`
   - Build `animation_blueprint.json` with `focus_target` camera keys (`1.0–3.2x`), `speaking_windows` lip-sync, opt-in `blink_times[]`, cropped bodies pinned `wy >= 1.00`, bezel-fitted `phone_ui` (`fit_to_actor`), and `split_screen` / `cinematic_fx` where staged.
   - `python .agents/skills/animator/scripts/validate_blueprint.py animation_blueprint.json --assets-dir assets` (`0 error(s)`)
   - `python .agents/skills/animator/scripts/render.py animation_blueprint.json --assets-dir assets --out silent.mp4 --events events.json`
10. **Stage 9 (`audio-designer`):** `python .agents/skills/audio-designer/scripts/mix_audio.py audio_plan.json --vo voiceover.wav --out final_audio.wav --video silent.mp4 --out-video final.mp4` -> verify `final_audio_report.json`.
11. **Stage 9.5 (Full-Video Visual QA):** `python .agents/skills/animator/scripts/qa_sheets.py final.mp4 --full-video --blueprint animation_blueprint.json --out-prefix qa_sheets` -> `visual-qa-director` approves -> upload to Drive `Video_Pipeline/outbox/`, upload Unlisted, pin `pinned_comment.txt`, log in `covered_topics.md`.
12. **Repo Health Audit:** `python tools/audit_repo.py`
