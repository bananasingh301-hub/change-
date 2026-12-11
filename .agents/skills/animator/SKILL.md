---
name: animator
description: Compile frame-accurate 2.5D mixed-media kinetic animation blueprints (animation_blueprint.json), slice 2x2/3x2 character head expression sheets and build Stage 7.5 PNG verification sheets via asset_qc.py, weld heads to real pixel neck anchors with calibrated head-to-shoulder proportions (0.36-0.44), rig 4-layer occlusion sandwiches with deep 1.0-2.4x zoom choreography and slow pushes, build 9:16 spatial layouts and scene-locked subtitles, render silent.mp4 + events.json via OpenCV/NumPy/PIL/FFmpeg, and generate 100% Mute-Test QA sheets via qa_sheets.py.
---
# Animator

Turns `designer`'s storyboard (`scene_blueprint.json`) and cleaned assets into verified Stage 7.5 PNG QC sheets (`asset_qc.py`), a validated `animation_blueprint.json` (`validate_blueprint.py`), a piped `silent.mp4` video render, frame-snapped `events.json`, and 100% Mute-Test Frame-by-Frame QA contact sheets (`qa_sheets.py --full-video`).

## Pipeline Flow

1. **Stage 7 Asset Prep + Sheet Slicing (`chroma.py` + `asset_qc.py`):**
   - Clean bottom-right Gemini/Flow watermarks on every plate and sprite (`tools/watermark_remover.py`), resize plates to `1080x1920` (Format A) or `1920x1080` (Format B/C), and key single `#FF00FF` sprites (`chroma.py key <in> <out>`).
   - Slice every `2x2` / `3x2` character head expression sheet into width-normalized RGBA heads:
     ```bash
     python .agents/skills/animator/scripts/asset_qc.py slice-grid raw_assets/sprites/<char>_heads.png assets/keyed --prefix <char> --cols 2 --rows 2 --names neutral,shock,angry,happy
     ```
   - Auto-calibrate exact OpenCV collar anchors `(neck_x, neck_y)` and shoulder widths on every waist-up photo body:
     ```bash
     python .agents/skills/animator/scripts/asset_qc.py detect-neck assets/keyed --out projects/<slug>/neck_anchors.json
     ```
2. **Stage 7.5 Mandatory Asset Noun-Integrity & PNG Cross-Verification Gate (`asset_qc.py build-sheets` + `asset-qc-director`):**
   ```bash
   python .agents/skills/animator/scripts/asset_qc.py build-sheets projects/<slug>/scene_blueprint.json --assets-dir projects/<slug>/assets --neck-anchors projects/<slug>/neck_anchors.json --out-dir projects/<slug>/qc_sheets
   ```
   Inspect `qc_01_heads_grid.png`, `qc_02_rig_mounts.png`, and `qc_03_plates_watermarks.png` against `SCENE_DIRECTOR_CHECKLIST.md` Part 2 BEFORE rendering.
3. **Zero-Token Local Spatial & Subtitle Solvers:**
   - Run `spatial_engine.py` (locked to 9:16 portrait `1080x1920`) to compute ground lines, actor slots, and neck offsets.
   - Run `build_subtitles.py words.json --blueprint animation_blueprint.json --format A --out subtitles_seed.json` so every subtitle chunk (`1–2` words, `<= 13` chars, `y = 0.78`) stays locked strictly inside its scene's `[start, end]` window with zero cross-cut bleed.
4. **Compile `animation_blueprint.json` (4-Layer Sandwich + Real-Neck Lock + Deep Zooms `1.0–2.4x`):**
   - **Format A Scene Duration:** **2.0s to 2.5s** (`min 2.0s`, `max 2.5s`), with `s01` opening mid-action at `t = 0.0s` and zero stickman narrator intro.
   - **Layer 0:** Realistic photo plate, panoramic multi-zone contrast plate, OR solid studio backdrop (`"plate": {"solid": "#C2185B"}`).
   - **Layer 1:** Calibrated waist-up acting photo bodies (`world_h: 0.36–0.44`, `wy: 0.99..1.02`, `cutout_shadow: true`), wide full-body groups (`world_h: 0.24–0.36`), moving vehicles/props.
   - **Layer 2:** Sliced 2D cartoon head sprites (`POSE_SEQUENCE` pinned via `attach_to: {"id": "<body_id>", "use_neck_uv": true, "lock_camera": true}`, `anchor: [0.5, 0.90]`) calibrated per body so `head_w / shoulder_w` stays within `0.36–0.44`. `render.py` auto-populates real pixel `aspect` and `neck_uv` from alpha channels if omitted, so heads stay physically welded to the real collar through every zoom, pan, flip, and bounce.
   - **Layer 3:** Foreground occluders (tables, desks, counters, monitors, window frames, doors).
   - **Camera Grammar (`1.0–2.4x`):** Combine smooth slow pushes (`1.00 -> 1.08`), bold speaker/reaction punch-ins (`1.00 -> 1.50–2.00x`), macro-to-wide reveals (`1.60–2.20 -> 1.00`), and multi-keyframe **panoramic contrast journeys** (start tight `1.8–2.2x` on Subject A -> zoom out to `1.0x` full context -> zoom in `1.8–2.2x` on Subject B).
   - **Stickman Narrator Quota:** **0–2 scenes (Format A)** (`0` default), **3 scenes (Format B)**, **5–6 scenes (Format C)**; never consecutive, always over `plate_fx: {"blur": 12}`.
5. **Validate, Render & Audio Master:**
   - Pass `validate_blueprint.py` (`0 error(s)`).
   - Render `silent.mp4` + `events.json` via `render.py`.
   - Master audio via `audio-designer/scripts/mix_audio.py` (`-11.5 dB` audible ducked BGM under VO, `-8.0 dB` open, `-2.8 dB` vocal pocket at `2.2 kHz`, dynamic mood-matched track switching at tonal pivots, master `-14.0 ± 0.5 LUFS`, `<= -1.0 dBTP`) and verify `final_audio_report.json`.
6. **Stage 9.5 MANDATORY Pre-Drive 100% Mute-Test Frame-by-Frame Audit (HARD BLOCKER):**
   ```bash
   python .agents/skills/animator/scripts/qa_sheets.py final_<slug>.mp4 --full-video --blueprint animation_blueprint.json --out-prefix qa_sheets
   ```
   Inspect **every generated `qa_100pct_batch_*.png`** (`25%` and `75%` of **100% of scenes**) via `visual-qa-director` against the 6-point rubric in `SCENE_DIRECTOR_CHECKLIST.md` Part 3. Fix, re-render, and re-audit any failing scene BEFORE uploading to Google Drive.

## Kinetic Motion Rules

Every Format A scene (`2.0–2.5s`) must hit a visible motion or micro-beat **at least every 1.2s**:

| Real-World Action | Required Motion Class & Setup |
| :--- | :--- |
| **Planes / Trains / Birds / Projectiles** | `PATH_MOVE` across frame (`p0 -> ctrl -> p1`) + `custom_fx.py` route line, pins, and trail/steam puffs. |
| **Cars / Trucks / Vans** | `PATH_MOVE` across matching `flat_2d_side` plate + child `ROTATE_CENTER` wheels (`parent: {"id": "car_id", "offset": [...]}`). |
| **Crowds / Crews / Walking Characters** | `KEYFRAME_TRACK` or `STEP_WALK` moving **into/toward** their real destination (`idle_bob: true`, `cutout_shadow: true`). |
| **Doors / Shutters / Lids** | `KEYFRAME_TRACK` with `hinge_edge` or Layer 3 foreground slide (`ease_out_back`). |
| **Character Reactions & Head Rigs** | `POSE_SEQUENCE` expression swaps pinned via `attach_to` (`use_neck_uv: true`, `lock_camera: true`) + `comic_fx` anchored above the head crown. |
| **Camera Energy (`1.0–2.4x`)** | Slow pushes (`1.00 -> 1.08`), deep punch-ins (`1.00 -> 1.50–2.00x`), macro-to-wide reveals (`1.60–2.20 -> 1.00`), and multi-zone panoramic zoom journeys. |

## Procedural Story-Native UI (`cards[]`) & `custom_fx.py`

Use `motion_cards.py` for ALL readable text UI/documents (`doc_card`, `phone_ui`, `calendar_grid`, `calendar_flip`, `price_tag`, `ink_markup`, `vs_split`, `flip_counter`, `comic_bubble`) in the top safe zone (`pos[1] <= 0.22` on `9:16`), clear of faces and bottom subtitles (`y = 0.78`). **COMPULSORY 3D CARD RULE:** Every text box and motion card MUST render with a real 3D physical effect (extruded depth thickness, directional lighting + top-left specular bevel, 3D perspective yaw/pitch tilt with pop-in settle, and soft elevated drop shadow — enforced automatically by `card_3d.py` + `motion_cards.py` in `render.py`; flat 2D text boxes are strictly banned). Keep cards sparse (only key numeric/diegetic beats, never spamming a text box on every scene). Drop a per-video `custom_fx.py` beside `animation_blueprint.json` for 1–2 bespoke visual punchlines.

## Gotchas

- Never skip Stage 7.5 `asset_qc.py build-sheets` or Stage 9.5 `qa_sheets.py --full-video`.
- Never include legacy top-level `widgets[]`, `overlays[]`, `stamps[]`, or `enter: "slam"`.
- Always pass `--blueprint` to `build_subtitles.py` so zero subtitle words bleed across cuts.
