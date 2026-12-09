# The Honey Badger Pipeline — Master Orchestrator Rules (`GEMINI.md`)

Whenever the user says **"make a video"** (with or without a topic or format override), create `projects/<YYYY-MM-DD_slug>/` with a `state.json` checkpoint tracker and execute **Stages 1 through 9** sequentially — including the automated **Stage 5 `@shot-list-gatekeeper` Browser Review** and the mandatory **Stage 7.5 PNG Sheet Cross-Verification Gate (`asset_qc.py` + `asset-qc-director`)** before Stage 8 renders anything. Always resume from the last completed stage in `state.json` if interrupted.

---

## Cost & Thinking-Effort Routing

- **Low Effort (Mechanical Stages — Stages 3, 4, 6 `/browser`, 7, 9):** Voiceover chunking/merging, Whisper + Rhubarb alignment, Google Flow `/browser` prompt submission & ZIP unpacking, watermark removal / sheet slicing / neck calibration, and local audio mixing.
- **Medium Effort (Creative & QA Stages — Stages 1, 2, 5, 7.5, 8):** Topic research, script writing, Mixed-Media Kinetic Collage scene/prompt design, Stage 7.5 PNG sheet QC (`asset-qc-director`), and Stage 8 `animation_blueprint.json` + `visual-qa-director`.
- **High / Extra High Effort:** Reserved strictly for debugging pipeline Python code.

---

## Execution Mode Setting

- **DEFAULT (`BROWSER_GEMINI = false`)**: Execute `@topic-selector`, `@script-writer`, and `@designer` directly inside Antigravity/Hydrogen using local `.agents/skills/*/SKILL.md` skills (plus `youtube_research.py` for Stage 1). **Exception:** Stage 5 always uses the built-in `/browser` subagent to submit the shot list to `@shot-list-gatekeeper` in `https://gemini.google.com`.
- **OPTIONAL OVERRIDE (`BROWSER_GEMINI = true`)**: Run `@topic-selector`, `@script-writer`, and `@designer` via `/browser` on `https://gemini.google.com` (**Task Mode -> Model: Neon**).

---

## Workspace Map & Shared Assets

- `global_assets/narrator/` — Mouthless consistent stickman narrator poses (`poses/*.png`), `manifest.json`, and Rhubarb mouth cutouts (`A–H`, `X`). Optional host differentiator (**0–2 scenes Format A** — `0` for pure `@curiousmotionz` Shorts; **3 scenes Format B**, **5–6 scenes Format C** — NEVER main story cast).
- `.agents/skills/animator/scripts/asset_qc.py` — Stage 7.5 `2x2`/`3x2` head expression sheet slicer (`slice-grid`), OpenCV photo-body collar calibrator (`detect-neck`), and 3-sheet PNG cross-verification builder (`build-sheets`).
- `.agents/plugins/honey-badger-qa/agents/asset-qc-director.md` — Independent Stage 7.5 visual auditor for `qc_01_heads_grid.png`, `qc_02_rig_mounts.png`, and `qc_03_plates_watermarks.png`.
- `.agents/skills/animator/scripts/motion_cards.py` — Procedural UI (`doc_card`, `phone_ui` with balance odometer blur, `calendar_grid`, `calendar_flip`, `price_tag`, `ink_markup`, `vs_split`, `flip_counter` including `borderless`, `comic_bubble` with sequential icon-equations), 16 vector `comic_fx` (`sweat_drops`, `cry_streams`, `angry_steam`, `floating_hearts`, `stars_above`, `question_mark`, `cartoon_dust`, `impact_starburst`, `spinning_clock`, `dial_gauge`, `scent_lines`, `sound_arcs`, `sleep_zzz`, `lightbulb`, `tumbleweed`, `declined_calls`), plus `particle_rain` (`rain`/`burst`/`fountain`/`pile_up`), `stack_pile`, `grid_multiply`, `shelf_deplete`, and `map_route`.
- `.agents/skills/animator/scripts/spatial_engine.py` & `build_subtitles.py` — Zero-token local layout & subtitle solvers.
- `.agents/skills/topic-selector/scripts/youtube_research.py` — Live YouTube Data API v3 demand & format-gap checker.
- `honey_badger_brand/` — `style_lock.md` & `animation_pipeline.md`.
- `audio_library/` & `sound_design/` — Local SFX, music, ambience, and `audio_library/manifest.json`.
- `tools/watermark_remover.py` & `tools/merge_vo.py` — Watermark cleaning and 48 kHz VO stitching.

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
  "stage_9_done": false
}
```

---

## Stage 1 — Topic Selection (`topic-selector`)

1. Follow `.agents/skills/topic-selector/SKILL.md` and run `youtube_research.py "<query>" --max 10` on every candidate.
2. Save the `#1` greenlit brief to `projects/<slug>/topic_brief.md` and mark `stage_1_done: true`.

---

## Stage 2 — Script Writing (`script-writer`)

1. Follow `.agents/skills/script-writer/SKILL.md` using `projects/<slug>/topic_brief.md`.
2. Enforce: tight literal causal narrative (third-person for true stories; `"you"` for hypotheticals/brain glitches), NEVER open with a date/year, <= 3s hook, zero clipart-inducing similes, concrete stageable moving actions, zero digits/symbols/dashes, zero PSA endings.
3. Save to `projects/<slug>/script.txt` and mark `stage_2_done: true`.

---

## Stage 3 — Voiceover Generation (Google Vids) & Merging

1. Generate `.wav` chunks into `projects/<slug>/vo_chunks/` and merge via `python tools/merge_vo.py projects/<slug>/vo_chunks/ --out projects/<slug>/voiceover.wav`.
2. Mark `stage_3_done: true`.

---

## Stage 4 — Word Alignment & Active Rhubarb Lip Sync

1. Run Whisper -> `animlib.py align-words` -> `projects/<slug>/words.json`.
2. Run `tools/rhubarb/rhubarb.exe -f json -d projects/<slug>/script.txt -o projects/<slug>/mouths.json projects/<slug>/voiceover.wav`.
3. Mark `stage_4_done: true`.

---

## Stage 5 — Visual Design (`designer`) & Automated `@shot-list-gatekeeper` Browser Gate

1. Follow `.agents/skills/designer/SKILL.md` using `script.txt`, `words.json`, and `global_assets/narrator/manifest.json`.
2. Enforce **Mixed-Media Kinetic Collage** universal rules:
   - **Layer 0:** Crisp realistic photographic plates (Template W1) or solid studio backdrops (`#RRGGBB`). Zero watercolor/cream-paper plates.
   - **Layer 1:** Waist-up/thigh-up acting photo bodies (`65%–85%` frame height, clean headless collar) + movable vehicles/hands/props (Template W2A).
   - **Layer 2:** ONE `2x2` or `3x2` flat-vector 2D cartoon head expression sheet per recurring character (Template W2B, strictly chin-up, zero scarves/collars) + `comic_fx`.
   - **Layer 3:** Foreground occluders (tables, desks, counters, monitors, windows, bars, doors — Template W2C).
   - **Anti-Slop Kinetic Motion:** Every plane, car, ship, walking character, opening door, or active prop MUST physically move across the frame. Format A scenes run `1.2s–3.5s` with a visible micro-beat every `<= 1.2s`.
   - **Stickman Narrator Quota:** **0–2 scenes (Format A)** (`0` default for pure `@curiousmotionz` Shorts), **3 scenes (Format B)**, or **5–6 scenes (Format C)** — never consecutive, always over blurred active plate (`plate_fx: {"blur": 12}`).
   - **Hard Bans:** Zero Flow-generated readable text props (use procedural `cards[]`), zero floating clipart metaphors, zero legacy top-level `stamps[]`/`overlays[]`/`widgets[]` banners (use story-native `cards[]` such as `ink_markup` and `price_tag` instead).
3. Save `scene_blueprint.json` and `image_prompts.md`, mark `stage_5_done: true`.
4. **Automated Gate:** Submit the 1-line-per-scene shot list to `@shot-list-gatekeeper` in `https://gemini.google.com` via `/browser` and loop revisions (max 2) until `VERDICT: APPROVED`, then set `stage_5_approved: true`.

---

## Stage 6 — Image Generation (Google Flow)

*(Prerequisite: `stage_5_approved: true`.)*
1. Use Antigravity's built-in `/browser` subagent to submit pure-text Template W1/W2A/W2B/W2C prompts 1-by-1 in Google Flow (skipping stickman narrator poses).
2. Download `.zip`, unpack into `projects/<slug>/raw_assets/plates/` and `sprites/`, and mark `stage_6_done: true`.

---

## Stage 7 — Watermark Removal, Sheet Slicing & Neck Calibration

1. Clean raw assets: `python tools/watermark_remover.py projects/<slug>/raw_assets/ --out projects/<slug>/assets/` (use `--chroma-magenta` on `sprites/`).
2. Key single sprites via `chroma.py key` into `projects/<slug>/assets/keyed/`.
3. Slice every `2x2`/`3x2` character head expression sheet via `asset_qc.py slice-grid` into `projects/<slug>/assets/keyed/`.
4. Calibrate collar anchors on all photo bodies via `asset_qc.py detect-neck projects/<slug>/assets/keyed --out projects/<slug>/neck_anchors.json`.
5. Copy referenced stickman narrator poses + `A–H`, `X` mouth cutouts from `global_assets/narrator/` into `projects/<slug>/assets/narrator/`.
6. Mark `stage_7_done: true`.

---

## Stage 7.5 — MANDATORY PNG Sheet Cross-Verification Gate (`asset_qc.py`)

*(Prerequisite: `stage_7_done: true`. Stage 8 is BLOCKED until `stage_7_5_qc_approved: true`.)*
1. Build the 3 verification sheets:
   ```bash
   python .agents/skills/animator/scripts/asset_qc.py build-sheets projects/<slug>/scene_blueprint.json --assets-dir projects/<slug>/assets --neck-anchors projects/<slug>/neck_anchors.json --out-dir projects/<slug>/qc_sheets
   ```
2. Spawn `asset-qc-director` to inspect `qc_01_heads_grid.png`, `qc_02_rig_mounts.png`, and `qc_03_plates_watermarks.png`.
3. If `ASSET_QC_VERDICT: REJECT`, fix every flagged sheet, collar trim, neck seam, or surviving corner watermark before re-running `build-sheets`. Once `ASSET_QC_VERDICT: APPROVED`, set `stage_7_5_qc_approved: true`.

---

## Stage 8 — 2.5D Kinetic Animation & Silent Render (`animator`)

*(Prerequisite: `stage_7_5_qc_approved: true`.)*
1. Run `spatial_engine.py` and `build_subtitles.py`.
2. Compile 4-layer `animation_blueprint.json` with real kinetic vehicle/character/prop trajectories, camera-locked `attach_to` neck rigs from `neck_anchors.json`, `clip_rect` occlusion masking, `layer: 3` occluders, `comic_fx`, procedural `cards[]` (`doc_card`, `phone_ui`, `calendar_grid`, `calendar_flip`, `price_tag`, `ink_markup`, `vs_split`, `flip_counter`, `comic_bubble`), `blur_cut`/`whip_blur` transitions, optional per-video `custom_fx.py` hero gags (`custom_hook`/`custom_transform`), per-scene `subtitle_y` dodge, and 100%-coverage `subtitles[]`.
3. Pass `validate_blueprint.py` (`0 error(s)`), run half-res previews + `qa_sheets.py --batch` + batched `visual-qa-director` (max 2 retries), then render `silent.mp4` + `events.json` and mark `stage_8_done: true`.

---

## Stage 9 — Sound Design, Mastering & Final Mux (`audio-designer`)

1. Index `audio_library/manifest.json` (`index_library.py`), build `audio_plan.json` from local assets only, render `-14 LUFS / -1.0 dBTP` `final_audio.wav` + `final.mp4` via `mix_audio.py`, verify `final_audio_report.json`, and mark `stage_9_done: true`.
