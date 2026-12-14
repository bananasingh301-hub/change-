---
name: animator
description: Blueprint schema, CLI commands, and rendering workflow for the OpenCV/NumPy/PIL/FFmpeg engine (asset_qc.py, spatial_engine.py, build_subtitles.py, validate_blueprint.py, render.py, qa_sheets.py). Supports auto subject DoF blur, permanent collar-welded Layer 2 heads, unified N-frame SPRITE_SHEET human actors, X_LATERAL/Z_PERSPECTIVE procedural 2D motion, grounded breathing (zero flag sway), and 16-state expression acting.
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

## Blueprint Schema Additions (v2 Engine)

### 1. Auto Character Shallow-DoF Blur & Motion Axis (Scene-Level)
```json
{
  "id": "s02",
  "plate": "courtyard_wide",
  "plate_blur": "auto",
  "plate_motion_axis": "X_LATERAL"
}
```
- `plate_blur`: `"auto"` (default: `sigma=4.8px` blur when any human/character actor is present; `0` sharp DSLR when absent), or explicit float sigma (`0`, `4.5`, `6.0`).
- `plate_motion_axis`: `"X_LATERAL"` | `"Z_PERSPECTIVE"` | `null` (must match every `PATH_MOVE` vehicle/prop `motion_axis` in the scene).

### 2. Unified Full-Body `SPRITE_SHEET` Actor (Human Walk / Talk / Gesture)
Register the sliced sheet in `assets.sprites`:
```json
"man_walk": { "type": "sprite_sheet", "dir": "sheets/man_walk", "world_h": 0.42 }
```
Use in `scenes[].actors[]`:
```json
{
  "id": "man_1",
  "role": "character",
  "class": "SPRITE_SHEET",
  "sprite": "man_walk",
  "wx": 0.42,
  "wy": 0.84,
  "sprite_fps": 9.5,
  "loop": "cycle",
  "vx": -0.15,
  "vy": 0.0,
  "ramp_s": 0.30,
  "flip_x": false,
  "cast_shadow": true,
  "shadow_dir": [0.85, 0.18],
  "layer": 1
}
```

### 3. Procedural 2D Vehicle / Object Motion (`X_LATERAL` vs. `Z_PERSPECTIVE`)
- **`X_LATERAL`:** Standard `PATH_MOVE` (`p0` -> `p1`, constant `s0 == s1`, `motion_axis: "X_LATERAL"`).
- **`Z_PERSPECTIVE`:** `PATH_MOVE` with `motion_axis: "Z_PERSPECTIVE"`, `p0`, `p1`, `s0` (far scale, e.g. `0.35`), `s1` (near scale, e.g. `1.15`) — uses `eval_z_perspective_path` exponential foreshortening toward/away from the vanishing point.

### 4. Permanent Collar-Welded Layer 2 Heads + 16-State Acting
- Body actor (`layer: 1`, `role: "character"`, `body_sway_deg: 0`) renders first with grounded vertical ribcage breathing only (zero flag sway) and writes its live screen-space collar pixel `(collar_px, collar_py)` to the frame cache.
- Head actor (`layer: 2`, `role: "character_head"`, `attach_to: {"id": "<body_id>", "use_neck_uv": true, "lock_camera": true}`, `speaking: true`, `poses: [...]`) welds directly onto `(collar_px, collar_py)` in the same pass — zero flying or drifting heads.
- **Hard Guardrails (`validate_blueprint.py`):** Max `2` focal props/scene; zero `body_sway_deg > 0.5`; zero detached heads on `SPRITE_SHEET` actors; mandatory `neck_uv` on every 2D body; `0` stickmen across all formats.
