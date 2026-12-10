---
name: animator
description: Compile frame-accurate 2.5D mixed-media kinetic animation blueprints (animation_blueprint.json), slice 2x2/3x2 character head expression sheets and build Stage 7.5 PNG verification sheets via asset_qc.py, auto-calibrate neck anchors and head-to-shoulder proportions (0.36-0.44), rig 4-layer occlusion sandwiches with dynamic zoom-in/zoom-out camera grammar, enforce anti_slop_gates.py and Stage 9.5 100% Mute-Test Frame-by-Frame Audits, and render silent.mp4 + events.json via OpenCV, NumPy, PIL, and FFmpeg.
---
# Animator

Turns `designer`'s storyboard (`scene_blueprint.json`) and cleaned assets into verified Stage 7.5 PNG QC sheets (`asset_qc.py`), a validated `animation_blueprint.json` (`validate_blueprint.py` + `anti_slop_gates.py`), a piped `silent.mp4` video render, frame-snapped `events.json`, and 100% Mute-Test Frame-by-Frame QA contact sheets (`anti_slop_gates.py qa-sheets`).

## Updated Pipeline Flow

1. **Stage 7 Asset Prep + Sheet Slicing (`chroma.py` + `asset_qc.py`):**
   - Clean bottom-right Gemini/Flow watermarks on every plate and sprite, resize plates to `1080x1920` (Format A) or `1920x1080` (Format B/C), and key single `#FF00FF` sprites (`chroma.py key <in> <out>`).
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
   Inspect `qc_01_heads_grid.png`, `qc_02_rig_mounts.png`, and `qc_03_plates_watermarks.png` against `SCENE_DIRECTOR_CHECKLIST.md` Part 2 BEFORE rendering: reject and flag/regenerate any asset that fails literal plurality/noun integrity, collar cleanliness, or watermark removal.
3. **Zero-Token Local Spatial & Subtitle Solvers:**
   - Align every subtitle chunk strictly inside its own scene's `[start, end]` window (1–3 words, `<= 13` chars per chunk) so **zero words ever bleed across a scene cut** and nothing overflows `1080px` width.
4. **Compile `animation_blueprint.json` (4-Layer Sandwich + Calibrated Proportions + Dynamic Camera Grammar):**
   - **Layer 0:** Realistic photo plate OR solid studio backdrop (`"plate": {"solid": "#C2185B"}`).
   - **Layer 1:** Calibrated waist-up acting photo bodies (`world_h: 0.36–0.44`, `wy: 0.99..1.02`, `cutout_shadow: true`), wide full-body groups (`world_h: 0.24–0.36`), moving vehicles/props.
   - **Layer 2:** Sliced 2D cartoon head sprites (`POSE_SEQUENCE` pinned via `attach_to` using exact `neck_anchors.json` offsets + `lock_camera: true` + `anchor: [0.5, 0.90]`) calibrated per body so **`head_w / shoulder_w` stays strictly within `0.36–0.44`** (never apply one blind `world_h` across differently cropped bodies) + `comic_fx`.
   - **Layer 3:** Foreground occluders (tables, desks, counters, monitors, window frames, doors).
   - **Dynamic Camera Grammar:** Deliberately alternate Macro-to-Wide Zoom-Out reveals (`1.48–1.58 -> 1.00`), Tight Speaking/Reaction Zoom-Ins (`1.00 -> 1.25–1.40`), Macro Detail Inserts (`1.00 -> 1.10`), and Wide Multi-Person Group shots.
   - **Stickman Narrator Quota:** **0–2 scenes (Format A)** (`0` default for pure `@curiousmotionz` Shorts), **3 scenes (Format B)**, **5–6 scenes (Format C)**; never consecutive, always over `plate_fx: {"blur": 12}`.
5. **Validate, Render & Audio Master:**
   - Pass BOTH `validate_blueprint.py` (`0 error(s)`) AND `anti_slop_gates.py check-blueprint` (`0 error(s), 0 warning(s)`).
   - Render `silent.mp4` + `events.json` via `render.py`.
   - Master audio via `audio-designer/scripts/mix_audio.py` (`-14.0 ± 0.5 LUFS`, `-1.0 dBTP`, `-21 dB` ducked BGM under VO) and verify `VO_LUFS - BGM_ducked_LUFS >= 18.0 dB` via `anti_slop_gates.py check-audio`.
6. **Stage 9.5 MANDATORY Pre-Drive 100% Mute-Test Frame-by-Frame Audit (HARD BLOCKER):**
   ```bash
   python .agents/skills/animator/scripts/anti_slop_gates.py qa-sheets final_<slug>.mp4 animation_blueprint.json qa_sheets
   ```
   Inspect **every generated `qa_100pct_batch_*.png`** (`25%` and `75%` of **100% of scenes**) via `visual-qa-director` against the 6-point rubric in `SCENE_DIRECTOR_CHECKLIST.md` Part 3 (Mute Comprehension, Proportions & Rigging, Shot-Scale & Zoom Variety, Spatial/Motion Logic & Mobile Contrast, Zero Lazy Repetition, Subtitle-to-Scene Sync & Card Padding). Fix, re-render, and re-audit any failing scene BEFORE uploading to Google Drive.

## Anti-Slop Kinetic Motion Rules (CRITICAL)

**Never turn scenes into a static face-swap slideshow.** Every scene must hit a visible motion or micro-beat **at least every 1.2s** (Format A scenes `1.2s–3.5s`):

| Real-World Action | Required Motion Class & Setup |
| :--- | :--- |
| **Planes / Trains / Birds / Projectiles** | `PATH_MOVE` across frame (`p0 -> ctrl -> p1`) + `custom_fx.py` glowing route line, origin/destination pins, and trail/steam puffs. |
| **Cars / Trucks / Vans** | `PATH_MOVE` across matching `flat_2d_side` plate + child `ROTATE_CENTER` wheels (`parent: {"id": "car_id", "offset": [...]}`). |
| **Crowds / Crews / Walking Characters** | `KEYFRAME_TRACK` or `STEP_WALK` moving **into/toward** their real destination (`idle_bob: true`, `cutout_shadow: true`). |
| **Doors / Shutters / Lids** | `KEYFRAME_TRACK` with `hinge_edge` or Layer 3 foreground slide (`ease_out_back`). |
| **Character Reactions & Head Rigs** | `POSE_SEQUENCE` expression swaps pinned via `attach_to` (`lock_camera: true`) + `comic_fx` (`sweat_drops`, `cry_streams`, `angry_steam`, `question_mark`, `stars_above`). |
| **Camera Energy** | Speaking/reaction zoom-ins (`1.00 -> 1.25–1.40`), macro-to-wide zoom-out reveals (`1.48–1.58 -> 1.00`), and `whip_blur` / `cut` transitions. |

## Procedural Story-Native UI (`cards[]`, Zero Legacy Banners) & `custom_fx.py`

Use `motion_cards.py` for ALL readable text UI/documents (never AI-generated Flow text) and keep card titles/lines concise so zero characters clip against card borders:
- **`doc_card`**, **`phone_ui`**, **`calendar_grid`**, **`calendar_flip`**, **`price_tag`**, **`ink_markup`**, **`vs_split`**, **`flip_counter`**, **`comic_bubble`** — always positioned in the top safe zone (`pos[1] <= 0.22` on `9:16`), strictly clear of faces and bottom subtitles (`y = 0.78`).
- **Per-Video Custom Hero Gags (`custom_fx.py`):** Drop a `custom_fx.py` beside `animation_blueprint.json` and wire `"custom_hooks": {"pre_actors"|"post_actors"|"post_cards"}` for 1–2 bespoke visual punchlines (e.g., glowing dashed map routes with pins, fluttering falling banknotes).

## Gotchas

- Never skip Stage 7.5 `asset_qc.py build-sheets` or Stage 9.5 `anti_slop_gates.py qa-sheets`.
- Never apply one blind head `world_h` across differently cropped bodies — always verify `head_w / shoulder_w` falls within `0.36–0.44`.
- Never include legacy top-level `widgets[]`, `overlays[]`, `stamps[]`, or `enter: "slam"`.
- Never let card labels overflow their header/box edges or let subtitle words bleed across a scene cut.
