# Mixed-Media Kinetic Collage Pipeline — Quick Reference (Stages 1–9.5)

Full rules live in `GEMINI.md`, `honey_badger_brand/`, and `.agents/skills/*/SKILL.md`.

1. **Stage 1 (`topic-selector`):** Live discovery -> 3 distinct keyword searches per topic (`youtube_research.py` or `youtube_mcp:search`, drop if `> 2` videos exist) -> `>= 32/40` rubric -> `topic_brief.md`.
2. **Stage 2 (`script-writer`):** TTS-safe spoken script (`7–11 word` / `<= 2.5s` action hook, midpoint re-hook, `<= 10-word` snap-cut closer) -> `script.txt`.
3. **Stage 3 (Voiceover):** Generate/stitch via `tools/merge_vo.py` (`<= 0.03s` lead, `<= 0.10s` tail, 48 kHz mono `-15 LUFS`) -> `voiceover.wav`.
4. **Stage 4 (Alignment):** Whisper + `animlib.py align-words` -> `words.json`.
5. **Stage 5 (`designer` + `@shot-list-gatekeeper`):** Ground-up direction (`SCENE_DIRECTOR_CHECKLIST.md`, Format A `2.0–2.5s` scenes, `1.0–2.4x` zooms & panoramic contrast choreography + slow pushes) -> `scene_blueprint.json` + `prompts.json` -> Gatekeeper `APPROVED`.
6. **Stage 6 (Image Gen):** Generate all `prompts.json` plates and `#FF00FF` sprites -> `raw_assets/`.
7. **Stage 7 (Asset Prep):** `tools/watermark_remover.py` -> `chroma.py key` -> `asset_qc.py slice-grid` -> `asset_qc.py detect-neck`.
8. **Stage 7.5 (Asset QC Gate):** `asset_qc.py build-sheets` -> `asset-qc-director` approves `qc_01`, `qc_02`, `qc_03`.
9. **Stage 8 (`animator`):** `spatial_engine.py` (9:16) + `build_subtitles.py --blueprint` -> `animation_blueprint.json` -> `validate_blueprint.py` (`0 error(s)`) -> `render.py` -> `silent.mp4` + `events.json`.
10. **Stage 9 (`audio-designer`):** `mix_audio.py` (`-14 dB` ducked BGM, `-10 dB` open, `-4.5 dB @ 2.2 kHz`, `-14.0 ± 0.5 LUFS`, `<= -1.0 dBTP`, `<= 0.25s` tail) -> `final_audio.wav`, `final_audio_report.json`, `final.mp4`.
11. **Stage 9.5 (Pre-Drive Mute-Test Gate):** `qa_sheets.py --full-video final.mp4 --blueprint animation_blueprint.json --out-prefix qa_sheets` -> `visual-qa-director` audits 100% of scenes before Drive upload.
