# The Honey Badger Pipeline — Master Orchestrator Rules (`GEMINI.md`)

Whenever the user says **"make a video"** (with or without a topic or format override), create `projects/<YYYY-MM-DD_slug>/` with a `state.json` checkpoint tracker and execute **Stages 1 through 9** sequentially (pausing at the mandatory **Stage 5 Human Approval Gate** before Google Flow runs). Always resume from the last completed stage in `state.json` if interrupted.

---

## Cost & Thinking-Effort Routing

- **Low Effort (Mechanical Stages — Stages 3, 4, 6 `/browser`, 7, 9):** Voiceover chunking/merging, Whisper + Rhubarb + script alignment, Google Flow `/browser` prompt submission & ZIP unpacking, watermark removal/asset copying, and local audio mixing.
- **Medium Effort (Creative & QA Stages — Stages 1, 2, 5, 8):** Topic research, script writing, decomposed interactive scene/prompt design, and Stage 8 `spatial_engine.py` / `animation_blueprint.json` / `visual-qa-director`.
- **High / Extra High Effort:** Reserved strictly for debugging pipeline Python code.

---

## Execution Mode Setting

- **DEFAULT (`BROWSER_GEMINI = false`)**: Execute `@topic-selector`, `@script-writer`, and `@designer` directly inside Antigravity using the local `.agents/skills/*/SKILL.md` skills (and `search_web` for Stage 1 research). Do NOT open `gemini.google.com` in the browser unless explicitly requested.
- **OPTIONAL OVERRIDE (`BROWSER_GEMINI = true`)**: Only if the user explicitly requests browser Gemini mode, run `@topic-selector`, `@script-writer`, and `@designer` via `/browser` on `https://gemini.google.com` (**Task Mode -> Model: Neon**).

---

## Workspace Map & Shared Assets

- `global_assets/narrator/` — Mouthless consistent cartoon narrator poses (`poses/*.png`, stripped of baked floor scribbles), `manifest.json` (generated via `tools/prepare_mouthless_narrator.py` with calibrated `head: {x, y, w}` anchors), and Rhubarb mouth cutouts (`A–H`, `X`).
- `.agents/skills/animator/scripts/spatial_engine.py` — Zero-token local OpenCV spatial layout solver (replaces LLM `spatial-planner` calls).
- `honey_badger_brand/` — Brand identity, `style_lock.md`, and `animation_pipeline.md`.
- `audio_library/` & `sound_design/` — Local SFX (`sfx/`), music (`music/`), ambience (`ambience/`), and `audio_library/manifest.json` (indexed via `index_library.py`).
- `tools/watermark_remover.py` — Auto-detects Gemini star watermarks and Flow `"AI"` corner badges on plates (dilated Telea inpainting) and overwrites corner watermarks with solid flat `#FF00FF` on sprites (`--chroma-magenta`).
- `tools/merge_vo.py` — FFmpeg WAV stitcher that trims >0.25s silence gaps between chunks and normalizes to 48 kHz PCM.
- `scraper/` — Playwright browser automation & Google Vids voiceover recipe (`scraper_agent.py`, `recipes/google_vids_voiceover.json`). Google Flow uses Antigravity's native built-in `/browser` subagent instead.
- `.agents/skills/` — Local skill definitions and scripts (`topic-selector`, `script-writer`, `designer`, `animator`, `audio-designer`).
- `.agents/plugins/honey-badger-qa/` — Independent read-only `visual-qa-director` subagent (batched per 4 scenes after `qa_sheets.py --batch`).

---

## Checkpoint Schema (`projects/<YYYY-MM-DD_slug>/state.json`)

Initialize and update `state.json` after every stage:

```json
{
  "slug": "YYYY-MM-DD_slug",
  "browser_gemini": false,
  "stage_1_done": false,
  "stage_2_done": false,
  "stage_3_done": false,
  "stage_4_done": false,
  "stage_5_done": false,
  "stage_5_approved": false,
  "stage_6_done": false,
  "stage_7_done": false,
  "stage_8_done": false,
  "stage_9_done": false
}
```

---

## Stage 1 — Topic Selection (`topic-selector`)

1. By default (`BROWSER_GEMINI = false`), read and follow `.agents/skills/topic-selector/SKILL.md` directly inside Antigravity (using `search_web` for demand/trend validation). *(Only if `BROWSER_GEMINI = true` was explicitly requested: open `/browser` -> `https://gemini.google.com` -> **Task Mode** -> **Neon** -> invoke `@topic-selector`.)*
2. Research high-demand, low-competition topics per the skill rules.
3. From the ranked candidate table, select the `#1` greenlit topic with the highest demand/format-gap probability.
4. Save the full Winning Brief to `projects/<slug>/topic_brief.md` and mark `stage_1_done: true`.

---

## Stage 2 — Script Writing (`script-writer`)

1. By default (`BROWSER_GEMINI = false`), read and follow `.agents/skills/script-writer/SKILL.md` directly inside Antigravity using `projects/<slug>/topic_brief.md`. *(Only if `BROWSER_GEMINI = true`: invoke `@script-writer` in the `gemini.google.com` **Task Mode / Neon** session.)*
2. Verify the returned narration is **100% raw TTS-safe text**:
   - Zero headers, chapter titles, bold labels, or JSON
   - Zero digits (`0-9`)
   - Zero symbols (`$ % & @ / #`)
   - Zero em-dashes or en-dashes
   If any violations exist, prompt `@script-writer` to scrub them before continuing.
3. Save the clean script to `projects/<slug>/script.txt` and mark `stage_2_done: true`.

---

## Stage 3 — Voiceover Generation (Google Vids) & Merging

1. Split `projects/<slug>/script.txt` cleanly on paragraph boundaries if it exceeds Google Vids' per-clip character limit.
2. Run the Google Vids scraper (`scraper/scraper_agent.py`) / `/browser` workflow to generate and download all `.wav` voiceover chunks (`chunk_01.wav`, `chunk_02.wav`, ...) into `projects/<slug>/vo_chunks/`.
3. Merge and normalize all chunks into one continuous 48 kHz master voiceover file:
   ```bash
   python tools/merge_vo.py projects/<slug>/vo_chunks/ --out projects/<slug>/voiceover.wav
   ```
4. Mark `stage_3_done: true`.

---

## Stage 4 — Exact Word Timestamps (Whisper) & Active Rhubarb Lip Sync

1. Run Whisper + `animlib.py align-words` on `projects/<slug>/voiceover.wav` to produce `projects/<slug>/words.json`:
   ```bash
   python .agents/skills/animator/scripts/animlib.py align-words projects/<slug>/words_raw.json projects/<slug>/script.txt --brief projects/<slug>/topic_brief.md --out projects/<slug>/words.json
   ```
2. **Active Rhubarb Lip Sync (ALWAYS ON):** Run Rhubarb on `projects/<slug>/voiceover.wav` to generate `projects/<slug>/mouths.json` and set `"lipsync": true` in `animation_blueprint.json`:
   ```bash
   tools/rhubarb/rhubarb.exe -f json -d projects/<slug>/script.txt -o projects/<slug>/mouths.json projects/<slug>/voiceover.wav
   ```
   *(Fall back to `-r phonetic` if recognition struggles on proper nouns.)*
3. Mark `stage_4_done: true`.

---

## Stage 5 — Visual Design (`designer`) & MANDATORY Human Approval Gate

1. Follow `.agents/skills/designer/SKILL.md` using `projects/<slug>/script.txt`, `projects/<slug>/words.json`, and `global_assets/narrator/manifest.json`.
2. Enforce:
   - Format A = `9:16` portrait (`1080x1920`, **<= 10% narrator**, `1.8–3.5s` scenes); Format B/C = `16:9` landscape (`1920x1080`, **<= 30% narrator**).
   - Zero `widgets[]`, `overlays[]`, or `stamps[]`.
   - Colored Pencil & Ink Wash style, bespoke per-beat story acting, in-location blurred narrator plates only (`plate_fx: {"blur": 12}`), and anti-spam gag/plate cooldowns.
3. Save `projects/<slug>/scene_blueprint.json` (semantic slots only — no guessed pixel coords) and `projects/<slug>/image_prompts.md`.
4. Mark `stage_5_done: true` (leave `stage_5_approved: false`).
5. **MANDATORY HUMAN APPROVAL PAUSE (STOP BEFORE FLOW):** Print a compact plain-English shot list (1 line per scene: `sXX | 0:00-0:03 | Spoken Line | Plate | Moving Actors & Action`) plus the narrator runtime % and unique asset count, then **STOP and wait for user approval**. Do **NOT** launch Stage 6 Google Flow until the user explicitly approves (at which point set `stage_5_approved: true`). If the user rejects any scene, revise `scene_blueprint.json` and `image_prompts.md` first.

---

## Stage 6 — Image Generation (Google Flow)

*(Prerequisite: `stage_5_approved: true` in `state.json`.)*

1. Run the **entire workflow using Antigravity's native built-in `/browser` subagent** (do NOT use `scraper/` Playwright scripts for Flow): navigate to Google Flow, open a fresh Flow project, and configure generation settings once (matching aspect ratio and 2K resolution where available).
2. **Skip Narrator Prompts — Generate Everything Else in Flow:** Skip all narrator poses (`global_assets/narrator/`). Queue every `INTERACTIVE_SCENE` Colored Pencil & Ink Wash plate (Template W1) and `#FF00FF` interactive sprite/character/prop sheet (Template W2) listed in `image_prompts.md`.
3. **No Reference Images:** Submit **pure text prompts only** — do **not** attach, upload, or reference any external images (`reference_sheet*.png`, character sheets, or other assets).
4. **Paste & Queue All Prompts 1-by-1 (No Per-Prompt Downloads):** Paste and submit every remaining unique positive prompt from `projects/<slug>/image_prompts.md` **1 by 1** into Flow in sequence without waiting to download individual images between prompts. Record the exact submission order -> `asset_id` mapping.
5. **Download Entire ZIP Folder & Unpack:** Once all queued generations finish, download the **entire project as a single `.zip` folder** in the native browser (do not download assets 1-by-1 or 4-at-a-time). Extract the ZIP, match each generated image to its exact `asset_id` (by prompt order / timestamp / visual check), and save them into `projects/<slug>/raw_assets/plates/<asset_id>.png` or `projects/<slug>/raw_assets/sprites/<asset_id>.png`.
6. If any asset is tagged `[MANUAL VISUAL CHECK]` (real-world landmarks), pause and display a summary gallery to the user for quick approval before proceeding.
7. Mark `stage_6_done: true`.

---

## Stage 7 — Watermark Removal, Chroma-Key Audit & Asset Staging

1. Run `python tools/watermark_remover.py projects/<slug>/raw_assets/ --out projects/<slug>/assets/` (use `--chroma-magenta` on `sprites/`).
2. Run `chroma.py key` on `#FF00FF` sprites into `projects/<slug>/assets/keyed/`.
3. Copy referenced mouthless narrator poses + `A–H`, `X` mouth cutouts from `global_assets/narrator/` into `projects/<slug>/assets/narrator/`.
4. Mark `stage_7_done: true`.

---

## Stage 8 — 2.5D Animation & Silent Render (`animator`)

1. Run the zero-token local spatial solver (do NOT invoke LLM `spatial-planner`):
   ```bash
   python .agents/skills/animator/scripts/spatial_engine.py projects/<slug>/scene_blueprint.json --assets-dir projects/<slug>/assets --out projects/<slug>/spatial_seed.json
   ```
2. Compile `projects/<slug>/animation_blueprint.json` with `"lipsync": true`, `"rhubarb_json": "mouths.json"`, real `words[]` inside `subtitles[]`, `KEYFRAME_TRACK` / `attach_to` / `plate_fx`, and `whip_pan` transitions (strictly zero `widgets[]`, `overlays[]`, or `stamps[]`).
3. Run `validate_blueprint.py`, half-res preview + `qa_sheets.py --batch` QA check (max 2 retries), then full render `silent.mp4` + `events.json`.
4. Mark `stage_8_done: true`.

---

## Stage 9 — Sound Design, Mastering & Final Mux (`audio-designer`)

1. Ensure `audio_library/manifest.json` is up to date (run whenever new local files were added):
   ```bash
   python .agents/skills/audio-designer/scripts/index_library.py
   ```
2. Follow `.agents/skills/audio-designer/SKILL.md` to plan `projects/<slug>/audio_plan.json` strictly from `audio_library/manifest.json`, `projects/<slug>/events.json`, `projects/<slug>/words.json`, and `projects/<slug>/voiceover.wav`:
   - Select the best-matching local BGM, ambience, whooshes, and SFX using tags, intensity, duration, and least-recently-used rotation (`last_used_video`), varying reused SFX via `pitch_pct`, `pitch_jitter_pct`, `lowpass_hz`, `max_len_s`, and `reverb`.
   - Never leave `music` or `sfx` empty; never fetch external audio or synthesize fallbacks.
3. Render the `-14 LUFS / -1.0 dBTP` master and mux into the final video (`mix_audio.py` validates non-empty `music` + `sfx` and file existence before rendering):
   ```bash
   python .agents/skills/audio-designer/scripts/mix_audio.py projects/<slug>/audio_plan.json --vo projects/<slug>/voiceover.wav --out projects/<slug>/final_audio.wav --video projects/<slug>/silent.mp4 --out-video projects/<slug>/final.mp4
   ```
4. Inspect `projects/<slug>/final_audio_report.json` against all 10 audit checks. Fix and re-render if any check fails.
5. Update `audio_library/manifest.json` (`last_used_video`) and mark `stage_9_done: true`.
6. Deliver a completion report with paths to `projects/<slug>/final.mp4` and `projects/<slug>/final_audio_report.json`.
