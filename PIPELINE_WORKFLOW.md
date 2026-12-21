# Pipeline Quick Runbook (Stages 1–9.5 — v3.0)

Canonical visual, pacing, rig, and audio rules live exclusively in `GEMINI.md` (and `docs/FORMAT_C_SPEC.md` for 8–10m Long-Form). **Supported Formats: Format A (Shorts, 35–58s, 9:16) and Format C (Long-Form, 8–10m, 16:9). Format B is retired.**

1. **Stage 1 (`topic-selector` + `topic-script-director`):**
   - Check `covered_topics.md` first.
   - **Format A:** Invent 5 diverse candidates (4+ categories, max 1–2 What-Ifs) -> run `python .agents/skills/topic-selector/scripts/youtube_research.py "<q1>" "<q2>" "<q3>" --out projects/<slug>/topic_research.json` (prioritizing proven-demand `1M+` single-video outliers).
   - **Format C:** Hunt YouTube live for `700K+` to `1.1M+` view stickman or What-If/weird-hypothetical outliers, twist their angle, run 3-keyword saturation checks on each twist, and prepare 3–5 Packaging-First pitches.
   - Pass independent `topic-script-director` QA (`VERDICT: APPROVED`) -> human `TOPIC_GATE` approval -> save `topic_brief.md`.
2. **Stage 2 (`script-writer` + `topic-script-director`):** Write speaker-tagged `script.txt` (`[NARRATOR: Puck]` + `[CHARACTER: Charon|Fenrir|Kore|Aoede]` reaction-only secondary voices: `1–2` in Format A, `3+` in Format C; high-suspense 3s emotional hook, unbroken clause-welded domino chain, `not only... but...` double-reversal closer, 5-Micro-Detail Gate; Format A `35–58s` / `115–190` words + replay loop; Format C `8–10m` / `1,400–1,750` words across 5 escalating chapters with 90–120s re-hooks) + `pinned_comment.txt` -> pass independent `topic-script-director` QA (`VERDICT: APPROVED`) -> human `SCRIPT_GATE` approval.
3. **Stage 3 (Multi-Voice VO):** Synthesize speaker chunks (`atempo=1.02–1.05` max) -> `python tools/merge_vo.py projects/<slug>/vo_chunks/ --out projects/<slug>/voiceover.wav` (emits `vo_manifest.json`).
4. **Stage 4 (Alignment):** `python tools/run_whisper.py projects/<slug>/voiceover.wav --out projects/<slug>/words_raw.json` -> `python .agents/skills/animator/scripts/animlib.py align-words words_raw.json script.txt --brief topic_brief.md --out words.json`.
5. **Stage 5 (`designer` + `@shot-list-gatekeeper`):** Produce `scene_blueprint.json` + `prompts.json` (DSLR plates with `plate_motion_axis` + dramatic `TOP_DOWN`/`OTS_BACK_OF_HEAD`/`CUTAWAY_CROSS_SECTION` angles + native 2-way `split_screen` + opt-in `W3` occluders; **baked-head complete `W2C` characters** with Pose-0-locked `POSE_SEQUENCE` variants and grounded `PATH_MOVE` slides — zero headless bodies or `4x4` head sheets; **`3s` hero video clip prompts at `360p`, `1 take` only, `Omni 1.2 Flash`** with at least **1 hero clip per minute** and **max 3 uses per DSLR location** in Format C; `W2H` foreground hands; story-driven `focus_target` camera choreography; 0–2 focal props; max 1 text overlay/scene; grounded `cinematic_fx`; pacing `<= 2.0s/3.5s` Format A or `<= 4.0s/4.5s` Format C) -> pass `@shot-list-gatekeeper` (`VERDICT: APPROVED`).
6. **Stage 6 (Image & 3s Hero Video Gen):** Generate all `prompts.json` images and `3s` hero video clips (**`360p`, `1 take` only, `Omni 1.2 Flash`**) in Google Flow -> `projects/<slug>/raw_assets/`.
7. **Stage 7 (Asset Prep):**
   - `python tools/watermark_remover.py projects/<slug>/raw_assets/ --out projects/<slug>/assets/`
   - `python .agents/skills/animator/scripts/chroma.py key <in> <out>` (single baked-head character, prop, and `W2H` hand cutouts)
   - `python .agents/skills/animator/scripts/chroma.py check <out>` (verify zero magenta holes or pink fringe)
8. **Stage 7.5 (2-Sheet Asset QC Gate):**
   - `python .agents/skills/animator/scripts/asset_qc.py build-sheets scene_blueprint.json --assets-dir assets --out-dir qc_sheets`
   - Inspect `qc_plates.png` (photorealistic DSLR plates + 4x bottom-right corner watermark crops) and `qc_cutouts.png` (all keyed baked-head characters, props, and `W2H` hands on dark checkerboard + `[CROP_BOT]` flags) -> `asset-qc-director` approves (`ASSET_QC_VERDICT: APPROVED`).
9. **Stage 8 (`animator`):**
   - `python .agents/skills/animator/scripts/spatial_engine.py scene_blueprint.json --assets-dir assets --out spatial_seed.json`
   - `python .agents/skills/animator/scripts/build_subtitles.py words.json --blueprint animation_blueprint.json --format A --out subtitles_seed.json` *(use `--format C` for Format C 16:9)*
   - `python .agents/skills/animator/scripts/validate_blueprint.py animation_blueprint.json --assets-dir assets` (`0 error(s)`)
   - *(Format C)* `python tools/validate_format_c.py projects/<slug>/animation_blueprint.json` (`0 error(s)` — enforces 8–10m runtime, `4.0s/4.5s` ceilings, max 3 DSLR plate uses, and 1 hero clip/min cadence)
   - `python .agents/skills/animator/scripts/render.py animation_blueprint.json --assets-dir assets --out silent.mp4 --events events.json`
10. **Stage 9 (`audio-designer`):** `python .agents/skills/audio-designer/scripts/mix_audio.py audio_plan.json --vo voiceover.wav --out final_audio.wav --video silent.mp4 --out-video final.mp4` (`1–2` BGM tracks Format A, `4–6` tracks Format C) -> verify `final_audio_report.json` (`-14.0 ± 0.5 LUFS`, `<= -1.0 dBTP`).
11. **Stage 9.5 (Full-Video Visual QA):** `python .agents/skills/animator/scripts/qa_sheets.py final.mp4 --full-video --blueprint animation_blueprint.json --out-prefix qa_sheets` -> `visual-qa-director` approves -> upload to Drive `Video_Pipeline/outbox/`, upload Unlisted for Copyright Check, pin `pinned_comment.txt`, log in `covered_topics.md`.
12. **Repo Health Audit:** `python tools/audit_repo.py`
