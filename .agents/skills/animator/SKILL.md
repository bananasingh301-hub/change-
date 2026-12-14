---
name: animator
description: Blueprint schema, CLI commands, and rendering workflow for the OpenCV/NumPy/PIL/FFmpeg engine. Supports story-driven focus_target camera choreography (1.0-3.2x), strict speaking-window word-synced lip-sync + opt-in drawn-sprite blinking (blink_times), bezel-fitted phone_ui, cropped-body bottom-pinning, auto subject DoF blur, Vision-pinned collar-welded heads (neck_pad_frac=0.0), 0-5 optional flat diegetic cards, 2.0-3.5s rich animated beats, unified N-frame SPRITE_SHEET human actors, and X_LATERAL/Z_PERSPECTIVE procedural 2D motion.
---
# Animator (Blueprint Schema & CLI)

Compiles `scene_blueprint.json` + cleaned assets into `animation_blueprint.json`, `silent.mp4`, `events.json`, and 100% Mute-Test QA sheets. All creative/numeric limits live in `GEMINI.md`.

## CLI Workflow
1. **Stage 7 Asset Prep:**
   ```bash
   python tools/watermark_remover.py projects/<slug>/raw_assets/ --out projects/<slug>/assets/
   python .agents/skills/animator/scripts/asset_qc.py slice-grid raw_assets/sprites/<char>_heads.png assets/keyed --prefix <char> --cols 4 --rows 4
   python .agents/skills/animator/scripts/asset_qc.py slice-action-sheet raw_assets/sprites/<char>_walk.png assets/sheets/<char>_walk --cols 4 --rows 3
   python .agents/skills/animator/scripts/asset_qc.py detect-neck assets/keyed --out projects/<slug>/neck_anchors.json
   ```
2. **Stage 7.5 Asset QC & Vision Collar Pinning:**
   ```bash
   python .agents/skills/animator/scripts/asset_qc.py build-sheets projects/<slug>/scene_blueprint.json --assets-dir projects/<slug>/assets --neck-anchors projects/<slug>/neck_anchors.json --out-dir projects/<slug>/qc_sheets
   ```
   Read exact `(neck_x, neck_y)` off `qc_00_collar_grid.png`, update `neck_anchors.json` & `neck_uv`, re-run `build-sheets`, and verify 1:1 weld on `qc_02_rig_mounts.png`.
3. **Spatial & Subtitle Solvers:**
   ```bash
   python .agents/skills/animator/scripts/spatial_engine.py projects/<slug>/scene_blueprint.json --assets-dir projects/<slug>/assets --out projects/<slug>/spatial_seed.json
   python .agents/skills/animator/scripts/build_subtitles.py projects/<slug>/words.json --blueprint projects/<slug>/animation_blueprint.json --format A --out projects/<slug>/subtitles_seed.json
   ```
4. **Validate & Render:**
   ```bash
   python .agents/skills/animator/scripts/validate_blueprint.py projects/<slug>/animation_blueprint.json --assets-dir projects/<slug>/assets
   python .agents/skills/animator/scripts/render.py projects/<slug>/animation_blueprint.json --assets-dir projects/<slug>/assets --out projects/<slug>/silent.mp4 --events projects/<slug>/events.json
   ```
5. **Stage 9.5 QA:**
   ```bash
   python .agents/skills/animator/scripts/qa_sheets.py projects/<slug>/final.mp4 --full-video --blueprint projects/<slug>/animation_blueprint.json --out-prefix projects/<slug>/qa_sheets
   ```

## Blueprint Schema Additions (v2.3 Engine)

### 1. Story-Driven Subject-Targeted Camera Choreography (`focus_target`, zoom `1.0–3.2x`)
```json
"camera": {
  "keys": [
    {"t": 0.0,  "zoom": 2.4, "focus_target": "tourist_head:mouth"},
    {"t": 0.65, "zoom": 1.0, "pan": [0.5, 0.5], "ease": "ease_out_cubic"},
    {"t": 1.35, "zoom": 1.75, "focus_target": "gum_prop:center", "ease": "ease_in_out_cubic"}
  ]
}
```
- Supported suffixes: `:mouth`, `:eyes`, `:face`, `:head`, `:left`, `:right`, `:side`, `:center`.
- Validator blocks dead-static `1.0x` character scenes (`>= 1.0s`) and ping-pong `(body_sprite, plate, zoom_bucket)` reuse across Format A Shorts.

### 2. Strict Speaking-Window Lip-Sync & Drawn Opt-In Blinks
- **Speaking scenes ONLY:** Set `"speaking_windows": [[t0, t1]]` (local scene seconds matched strictly to that character's TTS voice block — never during narrator voiceover). `render.py` swaps strictly between the pre-drawn head sprites (`<prefix>_talk_open_mid`, `<prefix>_talk_open_wide`, `<prefix>_neutral_listen`) synced to active words in `subtitles[].words[]` and stays completely closed outside `speaking_windows`.
- **Intentional blinks ONLY:** Blinks are OFF by default (zero random timers, zero procedural eyelid overlays). Add `"blink_times": [0.65]` (local scene seconds) ONLY on deliberate beats (awkward pause, deadpan stare), swapping strictly to the drawn `<prefix>_eyes_closed_blink` cell from the character's `4x4` sheet.

### 3. Cropped-Body Bottom Pinning & Bezel-Fitted `phone_ui`
- **Cropped bodies (`thigh_up` / `waist_up`):** Must pin `"wy": 1.00` (or higher) so the bottom chop never floats in mid-air (`validate_blueprint.py` auto-detects cropped bottoms and hard-errors if `wy < 0.995`).
- **`phone_ui` on `W2H` smartphone hands:** Add `"fit_to_actor": "<phone_hand_actor_id>"` on the `phone_ui` card (or let `render.py` auto-match the scene's blank-screen phone cutout); `render.py` composites strictly inside the detected `screen_box` bezel with zero overhang.

### 4. Auto DoF Blur, Optional 0–5 Flat Diegetic Cards & Unified `SPRITE_SHEET`
- `plate_blur: "auto"` (`sigma=4.8px` when characters appear; `0` sharp DSLR when absent); `plate_motion_axis`: `"X_LATERAL"` | `"Z_PERSPECTIVE"`.
- Standard scenes `<= 2.0s`; rich animated beats `2.0–3.5s`.
- Cards render crisp and flat by default (`0–5` optional max in Format A; `"effect_3d": true` opt-in only).
- Full-body `SPRITE_SHEET` actors use `type: "sprite_sheet"` + `dir: "sheets/<id>"` with `cast_shadow: true`.
