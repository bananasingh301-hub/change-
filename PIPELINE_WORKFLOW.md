# Pipeline Quick Runbook (Stages 1–9.5 — v3.0)

Canonical rules and numeric thresholds live exclusively in `GEMINI.md` (and `docs/FORMAT_C_SPEC.md` for Format C). **Supported Formats: Format A (Shorts, 9:16) and Format C (Long-Form, 16:9). Format B is retired.**

1. **Stage 1 (`topic-selector` + `topic-script-director`):**
   - Check `covered_topics.md` first.
   - Follow `GEMINI.md` Section 2 (`topic-selector/SKILL.md` for Format A 5-topic batches; `docs/FORMAT_C_SPEC.md` for Format C 700K+–1.1M+ outlier hunts with genuine creative angle twists).
   - Run `python .agents/skills/topic-selector/scripts/youtube_research.py "<q1>" "<q2>" "<q3>" --out projects/<slug>/topic_research.json` (or live YouTube search fallback for Format C).
   - Pass `topic-script-director` (`VERDICT: APPROVED`) -> human `TOPIC_GATE` approval -> save `topic_brief.md`.
2. **Stage 2 (`script-writer` + `topic-script-director`):**
   - Write speaker-tagged, TTS-safe, clause-welded `script.txt` (`[NARRATOR: Puck]` + reaction-only `[CHARACTER]` voices) + `pinned_comment.txt` per `GEMINI.md` Section 2.
   - Pass `topic-script-director` (`VERDICT: APPROVED`) -> human `SCRIPT_GATE` approval.
3. **Stage 3 (Multi-Voice VO):** Synthesize speaker chunks (`atempo=1.02–1.05` max) -> `python tools/merge_vo.py projects/<slug>/vo_chunks/ --out projects/<slug>/voiceover.wav` (emits `vo_manifest.json`).
4. **Stage 4 (Alignment):** `python tools/run_whisper.py projects/<slug>/voiceover.wav --out projects/<slug>/words_raw.json` -> `python .agents/skills/animator/scripts/animlib.py align-words words_raw.json script.txt --brief topic_brief.md --out words.json`.
5. **Stage 5 (`designer` + `@shot-list-gatekeeper`):** Produce `scene_blueprint.json` + `prompts.json` per `GEMINI.md` Sections 3–4 (DSLR plates, `focus_target` camera choreography, `split_screen`, baked-head `W2C` characters, scene-level `3s` `Omni 1.2 Flash` `hero_clip`s, `W2H` hands, `speaking_windows`) -> pass `@shot-list-gatekeeper` (`VERDICT: APPROVED`).
6. **Stage 6 (Google Flow Gen):** Generate all `prompts.json` images and `3s` hero video clips (`360p`, `1 take` only, `Omni 1.2 Flash`) -> `projects/<slug>/raw_assets/`.
7. **Stage 7 (Asset Prep):**
   - `python tools/watermark_remover.py projects/<slug>/raw_assets/ --out projects/<slug>/assets/`
   - `python .agents/skills/animator/scripts/chroma.py key <in> <out>`
   - `python .agents/skills/animator/scripts/chroma.py check <out>`
8. **Stage 7.5 (2-Sheet Asset QC Gate):**
   - `python .agents/skills/animator/scripts/asset_qc.py build-sheets scene_blueprint.json --assets-dir assets --out-dir qc_sheets`
   - Inspect `qc_plates.png` and `qc_cutouts.png` -> `asset-qc-director` approves (`ASSET_QC_VERDICT: APPROVED`).
9. **Stage 8 (`animator`):**
   - `python .agents/skills/animator/scripts/spatial_engine.py scene_blueprint.json --assets-dir assets --out spatial_seed.json`
   - Merge `scene_blueprint.json` + `spatial_seed.json` into `animation_blueprint.json` per `docs/SCHEMAS.md` Section 6.
   - `python .agents/skills/animator/scripts/build_subtitles.py words.json --blueprint animation_blueprint.json --format <A|C> --out subtitles_seed.json`
   - `python .agents/skills/animator/scripts/validate_blueprint.py animation_blueprint.json --assets-dir assets` (`0 error(s)`; pass `--allow-short-runtime` for short smoke tests)
   - `python .agents/skills/animator/scripts/render.py animation_blueprint.json --assets-dir assets --out silent.mp4 --events events.json`
10. **Stage 9 (`audio-designer`):** `python .agents/skills/audio-designer/scripts/mix_audio.py audio_plan.json --vo voiceover.wav --out final_audio.wav --video silent.mp4 --out-video final.mp4` -> verify `final_audio_report.json` against `GEMINI.md` Section 5.
11. **Stage 9.5 (Full-Video Visual QA):** `python .agents/skills/animator/scripts/qa_sheets.py final.mp4 --full-video --blueprint animation_blueprint.json --out-prefix qa_sheets` -> `visual-qa-director` approves -> upload to Drive `Video_Pipeline/outbox/`, upload Unlisted for Copyright Check, pin `pinned_comment.txt`, log in `covered_topics.md`.
12. **Repo Health Audit:** `python tools/audit_repo.py`
