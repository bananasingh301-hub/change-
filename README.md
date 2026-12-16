# Mixed-Media Photorealistic DSLR Video Pipeline

Programmatic 2.5D video synthesis, asset QC, spatial layout solving, subtitle generation, and broadcast-mastered audio mixing pipeline. Canonical rules live in `GEMINI.md` and the quick runbook lives in `PIPELINE_WORKFLOW.md`.

---

## Prerequisites

1. **Python 3.10+** (tested on Python 3.12):
   ```bash
   pip install -r requirements.txt
   ```
   Optional dev/Stage-4 packages:
   ```bash
   pip install faster-whisper pytest
   ```
2. **System Binaries (on `PATH`):**
   - `ffmpeg` and `ffprobe` (video encoding, `loudnorm` mastering, audio decode/probe)
   - `whisper` CLI (only required if `faster-whisper` / `openai-whisper` Python packages are not installed)
3. **Typography:**
   - Place `Inter-ExtraBold.ttf` in the project directory (or pass `--font /path/to/Inter-ExtraBold.ttf` to `render.py`). System bold fallbacks (Arial Bold / DejaVu Sans Bold) are used automatically if the explicit path is missing.
4. **API Keys & MCP Configuration:**
   - Copy `.mcp.json.example` to `.mcp.json` and fill in your credentials if using MCP TTS/Flow/YouTube servers.
   - Export `YOUTUBE_API_KEY` (or store it in `.env` / `YOUTUBE_API_KEY.txt`) for `youtube_research.py`.

---

## Google Drive `audio_library/` Sync

`audio_library/manifest.json` indexes all local SFX, music, and ambience tracks across `audio_library/{ambience_and_story,foley,impacts,music,ui,vocals,whooshes}`. Large `.mp3`/`.wav` assets are synced from Google Drive rather than committed to git:

1. Download or sync the `audio_library/` folder from Google Drive (`Video_Pipeline/audio_library/`) into the repository root so all subfolders reside directly inside `audio_library/`.
2. Verify every track referenced in `audio_library/manifest.json` is present on disk:
   ```bash
   python .agents/skills/audio-designer/scripts/mix_audio.py --check-assets
   ```
3. Re-index `audio_library/manifest.json` whenever new local audio tracks are added:
   ```bash
   python .agents/skills/audio-designer/scripts/index_library.py --lib audio_library
   ```

---

## Stage-by-Stage CLI Workflow

1. **Stage 1 — Topic Research (`topic-selector`):**
   ```bash
   python .agents/skills/topic-selector/scripts/youtube_research.py "<q1>" "<q2>" "<q3>" --out projects/<slug>/topic_research.json
   ```
2. **Stage 3 — Voiceover Stitching (`merge_vo.py`):**
   Synthesizes `-15.0 LUFS` 48 kHz mono `voiceover.wav` and emits `vo_manifest.json` with per-speaker timestamps:
   ```bash
   python tools/merge_vo.py projects/<slug>/vo_chunks/ --out projects/<slug>/voiceover.wav
   ```
3. **Stage 4 — Whisper Extraction & Script Alignment:**
   ```bash
   python tools/run_whisper.py projects/<slug>/voiceover.wav --out projects/<slug>/words_raw.json
   python .agents/skills/animator/scripts/animlib.py align-words projects/<slug>/words_raw.json projects/<slug>/script.txt --brief projects/<slug>/topic_brief.md --out projects/<slug>/words.json
   ```
4. **Stage 7 — Watermark Removal, Sheet Slicing & Calibration:**
   ```bash
   python tools/watermark_remover.py projects/<slug>/raw_assets/ --out projects/<slug>/assets/
   python .agents/skills/animator/scripts/chroma.py key <in.png> <out.png>
   python .agents/skills/animator/scripts/asset_qc.py slice-grid <sheet.png> projects/<slug>/assets/keyed --prefix <char> --cols 4 --rows 4
   python .agents/skills/animator/scripts/asset_qc.py slice-action-sheet <sheet.png> projects/<slug>/assets/sheets/<id> --cols 4 --rows 3
   python .agents/skills/animator/scripts/asset_qc.py detect-neck projects/<slug>/assets/keyed --blueprint projects/<slug>/scene_blueprint.json --out projects/<slug>/neck_anchors.json
   ```
5. **Stage 7.5 — 6-Sheet PNG Verification Gate:**
   ```bash
   python .agents/skills/animator/scripts/asset_qc.py build-sheets projects/<slug>/scene_blueprint.json --assets-dir projects/<slug>/assets --neck-anchors projects/<slug>/neck_anchors.json --out-dir projects/<slug>/qc_sheets
   ```
6. **Stage 8 — Spatial Solver, Subtitles, Validation & Silent Render:**
   ```bash
   python .agents/skills/animator/scripts/spatial_engine.py projects/<slug>/scene_blueprint.json --assets-dir projects/<slug>/assets --out projects/<slug>/spatial_seed.json
   python .agents/skills/animator/scripts/build_subtitles.py projects/<slug>/words.json --blueprint projects/<slug>/animation_blueprint.json --format A --out projects/<slug>/subtitles_seed.json
   python .agents/skills/animator/scripts/validate_blueprint.py projects/<slug>/animation_blueprint.json --assets-dir projects/<slug>/assets
   python .agents/skills/animator/scripts/render.py projects/<slug>/animation_blueprint.json --assets-dir projects/<slug>/assets --out projects/<slug>/silent.mp4 --events projects/<slug>/events.json
   ```
7. **Stage 9 — Audio Mix & Loudness Mastering (`-14.0 LUFS / -1.0 dBTP`):**
   ```bash
   python .agents/skills/audio-designer/scripts/mix_audio.py projects/<slug>/audio_plan.json --vo projects/<slug>/voiceover.wav --out projects/<slug>/final_audio.wav --video projects/<slug>/silent.mp4 --out-video projects/<slug>/final.mp4
   ```
8. **Stage 9.5 — Full-Video QA Contact & Onion-Skin Sheets:**
   ```bash
   python .agents/skills/animator/scripts/qa_sheets.py projects/<slug>/final.mp4 --full-video --blueprint projects/<slug>/animation_blueprint.json --out-prefix projects/<slug>/qa_sheets
   ```

---

## Repository Self-Audit & Smoke Tests

```bash
python tools/audit_repo.py
pytest -q tests/
# Or using Python stdlib unittest:
python -m unittest discover -s tests -p "test_*.py" -v
```
