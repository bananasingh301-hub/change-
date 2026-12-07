---
name: animator
description: Compile frame-accurate 2.5D mixed-media kinetic animation blueprints (animation_blueprint.json), slice 2x2/3x2 character head expression sheets and build Stage 7.5 PNG verification sheets via asset_qc.py, auto-calibrate neck anchors, rig 4-layer occlusion sandwiches, animate real physical vehicle/character/prop trajectories (anti-slop kinetic motion), configure procedural UI cards (doc_card, phone_ui, calendar_grid, flip_counter, vs_split, comic_bubble) and comic_fx, wire Rhubarb lip-sync stickman narrator quotas, and render silent.mp4 + events.json via OpenCV, NumPy, PIL, and FFmpeg.
---
# Animator

Turns `designer`'s storyboard (`scene_blueprint.json`) and cleaned assets into verified PNG QC sheets (`asset_qc.py`), a validated `animation_blueprint.json`, a piped `silent.mp4` video render, and frame-snapped `events.json` for `audio-designer`.

## Updated Pipeline Flow

1. **Stage 7 Asset Prep + Sheet Slicing (`chroma.py` + `asset_qc.py`):**
   - Key single `#FF00FF` sprites (`chroma.py key`).
   - Slice every `2x2` / `3x2` character head expression sheet into width-normalized RGBA heads:
     ```bash
     python .agents/skills/animator/scripts/asset_qc.py slice-grid raw_assets/sprites/<char>_heads.png assets/keyed --prefix <char> --cols 2 --rows 2 --names neutral,shock,angry,happy
     ```
   - Auto-calibrate exact OpenCV collar anchors `(neck_x, neck_y)` and shoulder widths on every waist-up photo body:
     ```bash
     python .agents/skills/animator/scripts/asset_qc.py detect-neck assets/keyed --out projects/<slug>/neck_anchors.json
     ```
2. **Stage 7.5 Mandatory PNG Cross-Verification Gate (`asset_qc.py build-sheets` + `asset-qc-director`):**
   ```bash
   python .agents/skills/animator/scripts/asset_qc.py build-sheets projects/<slug>/scene_blueprint.json --assets-dir projects/<slug>/assets --neck-anchors projects/<slug>/neck_anchors.json --out-dir projects/<slug>/qc_sheets
   ```
   Inspect `qc_01_heads_grid.png`, `qc_02_rig_mounts.png`, and `qc_03_plates_watermarks.png` via `asset-qc-director` BEFORE compiling or rendering. Fix/regenerate any failed sheet, seam, or watermark first!
3. **Zero-Token Local Spatial & Subtitle Solvers:**
   ```bash
   python .agents/skills/animator/scripts/spatial_engine.py projects/<slug>/scene_blueprint.json --assets-dir projects/<slug>/assets --out projects/<slug>/spatial_seed.json
   python .agents/skills/animator/scripts/build_subtitles.py projects/<slug>/words.json --format A --out projects/<slug>/subtitles_seed.json
   ```
4. **Compile `animation_blueprint.json` (4-Layer Sandwich + Anti-Slop Kinetic Motion):**
   - **Layer 0:** Realistic photo plate OR solid studio backdrop (`"plate": {"solid": "#C2185B"}`).
   - **Layer 1:** Waist-up/thigh-up acting photo bodies (`wy: 1.02`, `world_h: 0.68..0.82`), moving vehicles, hands, props.
   - **Layer 2:** Sliced 2D cartoon head sprites (`POSE_SEQUENCE` pinned via `attach_to` using exact `neck_anchors.json` offsets + `anchor: [0.5, 0.92]`) + `comic_fx`.
   - **Layer 3:** Foreground occluders (tables, desks, counters, monitors, window frames, bars, doors).
   - **Stickman Narrator Quota:** Strictly **1–2 scenes (Format A)**, **3 scenes (Format B)**, **5–6 scenes (Format C)**, `"lipsync": true`, `"rhubarb_json": "mouths.json"`, never consecutive, always over `plate_fx: {"blur": 12}`.
5. **Validate & Render:** Pass `validate_blueprint.py` (`0 error(s)`), run `render.py --scene sXX --scale 0.5` + `qa_sheets.py --batch` + batched `visual-qa-director` (max 2 retries), then render `silent.mp4` + `events.json`.

## Anti-Slop Kinetic Motion Rules (CRITICAL)

**Never turn scenes into a static face-swap slideshow.** Every scene must hit a visible motion or micro-beat **at least every 1.2s** (Format A scenes `1.2s–3.5s`):

| Real-World Action | Required Motion Class & Setup |
| :--- | :--- |
| **Planes / Birds / Projectiles** | `PATH_MOVE` across frame (`p0 -> ctrl -> p1`, `orient_to_path: true`) + optional `trail` FX. |
| **Cars / Trucks / Delivery Vans** | `PATH_MOVE` across road + child `ROTATE_CENTER` wheels (`parent: {"id": "car_id", "offset": [...]}`). |
| **Walking / Running Characters** | `STEP_WALK` (`>= 2` sprites) or `KEYFRAME_TRACK` horizontal travel with `idle_bob`. |
| **Doors / Shutters / Lids** | `KEYFRAME_TRACK` with `hinge_edge: "left"|"right"|"top"|"bottom"` + `sx`/`rot` swing. |
| **Character Reactions & Head Rigs** | `POSE_SEQUENCE` expression swaps pinned via `attach_to` (using `neck_anchors.json`) + subtle tilt/bob + `comic_fx` (`sweat_drops`, `cry_streams`, `angry_steam`, `floating_hearts`, `stars_above`, `question_mark`). |
| **Hands / Held Props** | `KEYFRAME_TRACK` (`ease_out_back`) sliding in, pouring, clicking, knocking, or shaking (`PROP_REACT`). |
| **Camera Energy** | `0.12s` reaction punch-ins (`1.0 -> 1.25–1.35x`), lateral gallery/room pans, and zoom-through hard cuts. |

## Procedural Story-Native UI (`cards[]`, Zero Stamps) & `fx[]`

Use `motion_cards.py` for ALL readable text UI/documents (never AI-generated Flow text):
- **`doc_card` (`cards[]`):** Receipt, ID, ticket, notice, or law book with animated red `underline`, `circle`, or `strikethrough` (+ `replace_with`). **NEVER use `stamp` or `enter: "slam"`.**
- **`phone_ui` (`cards[]`):** Crisp smartphone screen with `app_title`, `header`, `messages[]` (sequential pop-in bubbles/notifications), or `status_badge`.
- **`calendar_grid` (`cards[]`):** Monthly calendar (`month`, `days`, `highlight_days`, `cross_out_days`) animating day-by-day marks.
- **`vs_split` (`cards[]`):** Split comparison (`left_title`, `right_title`, `left_sprite`, `right_sprite`, `left_color`, `right_color`).
- **`flip_counter` (`cards[]`)** & **`comic_bubble` (`cards[]`)**.
- **`comic_fx` (`fx[]`):** `{"kind": "comic_fx", "effect": "sweat_drops"|"cry_streams"|"angry_steam"|"floating_hearts"|"stars_above"|"question_mark", "attach_to": {"id": "char_head", "offset": [0.0, -0.08]}, "start": 0.4, "end": 1.8}`.
- **`particle_rain` (`fx[]`)** & **`stack_pile` (`fx[]`)**.

## Gotchas

- Never skip Stage 7.5 `asset_qc.py build-sheets` — catching bad head sheets, broken neck seams, and corner watermarks BEFORE rendering saves hours.
- Never include `widgets[]`, `overlays[]`, `stamps[]`, `enter: "slam"`, or `doc_card` stamp annotations.
- Never place cards/UI inside the bottom subtitle band (`pos[1] < 0.66` on `9:16`, `< 0.78` on `16:9`).
- Never leave a plane, car, or moving subject frozen statically when the script describes it moving.
