---
name: animator
description: Blueprint schema, CLI commands, and rendering workflow for the OpenCV/NumPy/PIL/FFmpeg engine (asset_qc.py, spatial_engine.py, build_subtitles.py, validate_blueprint.py, render.py, qa_sheets.py). Supports auto subject DoF blur, permanent collar-welded Layer 2 heads, crisp POSE_SEQUENCE mouth swaps, 0-5 optional flat diegetic cards (opt-in effect_3d), 2.0-3.5s rich animated beats, unified N-frame SPRITE_SHEET human actors, X_LATERAL/Z_PERSPECTIVE procedural 2D motion, and grounded breathing.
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
2. **Stage 7.5 Asset QC:**
   ```bash
   python .agents/skills/animator/scripts/asset_qc.py build-sheets projects/<slug>/scene_blueprint.json --assets-dir projects/<slug>/assets --neck-anchors projects/<slug>/neck_anchors.json --out-dir projects/<slug>/qc_sheets
   ```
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

## Blueprint Schema Additions (v2.1 Engine)

### 1. Auto Character Shallow-DoF Blur, Motion Axis & Rich-Beat Pacing
```json
{
  "id": "s02",
  "plate": "courtyard_wide",
  "plate_blur": "auto",
  "plate_motion_axis": "X_LATERAL"
}
```
- `plate_blur`: `"auto"` (`sigma=4.8px` when any character actor is present; `0` sharp DSLR when absent), or explicit float sigma.
- `plate_motion_axis`: `"X_LATERAL"` | `"Z_PERSPECTIVE"` | `null` (must match `PATH_MOVE` `motion_axis`).
- **Scene Duration:** Standard scenes `<= 2.0s`; rich animated beats (`phone_ui` balance roll, `comic_bubble` icon build, `Z_PERSPECTIVE` car drive, `SPRITE_SHEET` walk/action, `stack_pile`) may hold **`2.0–3.5s`**.

### 2. Optional Story-Native Diegetic UI & Icon Bubbles (`cards[]`, 0–5 Max)
- Supported kinds: `phone_ui`, `calendar_flip`, `calendar_grid`, `comic_bubble` (with `icons[]` equations), `doc_card`, `flip_counter`, `price_tag`, `vs_split`, `ink_markup`.
- Cards render **crisp and flat by default** (matching `@curiousmotions` iPhone screens and thought clouds). Pass `"effect_3d": true` only when 3D bevel/tilt is explicitly desired. Never force cards on scenes that don't need them.

### 3. Unified Full-Body `SPRITE_SHEET` Actor & Foreground Hands (`W2H`)
```json
"man_walk": { "type": "sprite_sheet", "dir": "sheets/man_walk", "world_h": 0.42 }
```
```json
{
  "id": "man_1", "role": "character", "class": "SPRITE_SHEET", "sprite": "man_walk",
  "wx": 0.42, "wy": 0.84, "sprite_fps": 9.5, "loop": "cycle", "vx": -0.15, "vy": 0.0,
  "ramp_s": 0.30, "flip_x": false, "cast_shadow": true, "shadow_dir": [0.85, 0.18], "layer": 1
}
```
- Foreground hands (`W2H`, e.g., hand holding blank smartphone or frame-edge pointing arm) sit on `layer: 2` or `layer: 3` via `KEYFRAME_TRACK` (`ease_out_back` slide-in).

### 4. Permanent Collar-Welded Heads + Crisp 16-State Mouth Swaps
- Body actor (`layer: 1`, `role: "character"`, `body_sway_deg: 0`) uses grounded ribcage breathing only and writes its live screen collar pixel to `collar_cache`.
- Head actor (`layer: 2`, `role: "character_head"`, `class: "POSE_SEQUENCE"`, `attach_to: {"id": "<body_id>", "use_neck_uv": true, "lock_camera": true}`, `speaking: true`, `head_w / shoulder_w = 0.36–0.54`) welds directly to the live collar pixel and uses crisp mouth/expression sprite swaps with zero rubbery stretching.
- Subtitles keep bold white text + thick dark outline + **`#FFD166` active yellow spoken word** (`y = 0.74` Format A).
