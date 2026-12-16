---
name: animator
description: Blueprint schema, CLI commands, and rendering workflow for the OpenCV/NumPy/PIL/FFmpeg engine. Supports story-driven focus_target camera choreography (1.0-3.2x), native 2-way split_screen compositing, diegetic cinematic FX (pointer_label, spinning_clock, target_reticle, fire_aura, smoke_wipe), strict speaking_windows lip-sync + opt-in drawn-sprite blinking (blink_times), bezel-fitted phone_ui, cropped-body bottom-pinning, auto subject DoF blur, Vision-pinned collar-welded heads (neck_pad_frac=0.0), 0-5 optional flat diegetic cards, 2.0-3.5s rich animated beats, unified N-frame SPRITE_SHEET human actors, and X_LATERAL/Z_PERSPECTIVE procedural 2D motion.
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

## Blueprint Schema Reference (v2.6 Engine)

### 1. Story-Driven Subject-Targeted Camera Choreography (`focus_target`, zoom `1.0–3.2x`)
```json
"camera": {
  "keys": [
    {"t": 0.0,  "zoom": 2.4, "focus_target": "hero_head:mouth"},
    {"t": 0.65, "zoom": 1.0, "pan": [0.5, 0.5], "ease": "ease_out_cubic"},
    {"t": 1.35, "zoom": 1.75, "focus_target": "key_prop:center", "ease": "ease_in_out_cubic"}
  ]
}
```
- Supported suffixes: `:mouth`, `:eyes`, `:face`, `:head`, `:left`, `:right`, `:side`, `:center`.
- Validator blocks dead-static `1.0x` character scenes (`>= 1.0s`) and ping-pong `(body_sprite, plate, camera_choreo_signature)` reuse across Format A Shorts.

### 2. Native 2-Way `split_screen` Mode (Phone Calls & Parallel Events)
```json
{
  "id": "s07",
  "start": 16.0, "end": 18.8, "mode": "simple",
  "split_screen": {
    "orientation": "horizontal", "ratio": 0.5, "divider_px": 8, "divider_color": "#111111",
    "top":    {"plate": "panel_a_plate", "actors": [...], "camera": {...}},
    "bottom": {"plate": "panel_b_plate", "actors": [...], "camera": {...}}
  },
  "transition_out": {"type": "smoke_wipe", "dur": 0.28}
}
```

### 3. Cinematic Diegetic FX (`cinematic_fx.py`)
- `{"kind": "pointer_label", "text": "KEY OBJECT", "label_pos": [0.25, 0.28], "target_pos": [0.52, 0.46], "start": 0.1, "end": 1.6}`
- `{"kind": "spinning_clock", "pos": [0.5, 0.22], "radius_frac": 0.15, "speed_rps": 1.8, "start": 0.0, "end": 2.0}`
- `{"kind": "target_reticle", "actor_id": "target_body", "scope_vignette": true, "start": 0.2, "end": 1.5}`
- `{"kind": "fire_aura", "style": "fire", "intensity": 0.55, "start": 0.0, "end": 2.0}` (`"fire"` or `"radiation"` — strictly for literal fire/heat/explosion/radiation scenes)
- `{"kind": "smoke_plume", "attach_to": {"id": "actor_id", "uv": [0.5, 0.3]}, "start": 0.1, "end": 2.0}` (locks smoke/scent emission directly to an actor landmark under camera zoom/motion)
- Transition `"type": "smoke_wipe"` — volumetric billowing smoke-cloud wipe between scenes.

### 4. Strict Speaking-Window Lip-Sync & Drawn Opt-In Blinks
- **Speaking scenes ONLY:** Every speaking `character_head` MUST use `"speaking_windows": [[t0, t1]]` (local scene seconds matched strictly to that character's TTS voice block — bare `"speaking": true` without `speaking_windows` is rejected by `validate_blueprint.py` so narrator audio never moves character lips).
- **Intentional blinks ONLY:** Blinks are OFF by default. Add `"blink_times": [0.65]` ONLY on deliberate acting beats, swapping strictly to the drawn `<prefix>_eyes_closed_blink` cell.

### 5. Cropped-Body Bottom Pinning, Bezel-Fitted `phone_ui` & Auto DoF
- **Cropped bodies (`thigh_up` / `waist_up`):** Must pin `"wy": 1.00` (or higher) so the bottom chop never floats (`validate_blueprint.py` hard-errors `wy < 0.995`).
- **`phone_ui` on `W2H` smartphone hands:** Add `"fit_to_actor": "<phone_hand_actor_id>"` on the `phone_ui` card; `render.py` composites strictly inside the detected `screen_box` bezel with zero overhang.
- `plate_blur: "auto"`, `0–5` optional flat diegetic cards (`"effect_3d": true` opt-in only), `<= 2.0s` standard / `2.0–3.5s` rich animated beats, and full-body `SPRITE_SHEET` with `cast_shadow: true`.
- **Rigid vs. Articulated Motion & Unified Interaction Sheets:** Use `PATH_MOVE` only for rigid objects (cars, boats, planes, props). Use `SPRITE_SHEET` (`3x3`/`4x3`/`4x4`/dense grids via `slice-action-sheet --cols C --rows R`, optionally combined with `p0 -> p1` translation) for **any living character, animal, or articulated/working-parts object**—ban both single-frame `PATH_MOVE` slides and static `POSE_SEQUENCE` full-body slideshows. Multi-actor physical contact (tug-of-war, handoffs) requires ONE unified `SPRITE_SHEET`. Tag every `SPRITE_SHEET` with `motion_tempo` (`slow_idle` 3–5 fps, `medium_action` 6–9 fps, `fast_kinetic` 11–14 fps), never mix macro `W2H` hands with wide-shot characters, and respect Format A reuse caps (max 2 scenes/action `SPRITE_SHEET`, max 3/static character or slow_idle sheet, max 4/prop). `render.py` automatically deletes stale outputs and runs an `ffmpeg -v error -f null -` stream-integrity check before finishing.
