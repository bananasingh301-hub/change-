---
name: animator
description: Blueprint schema, CLI commands, and rendering workflow for the v3.0 OpenCV/NumPy/PIL/FFmpeg engine (Format A Shorts 9:16 & Format C Long-Form 16:9; Format B retired). Supports baked-head W2C cutouts (PATH_MOVE + POSE_SEQUENCE), scene-level 3s Omni 1.2 Flash hero_clip playback, focus_target camera choreography, split_screen, diegetic FX, speaking_windows lip-sync, bezel-fitted phone_ui, 2-sheet Stage 7.5 QC, and single-validator Format A/C enforcement. Defers numeric limits to GEMINI.md.
---
# Animator (Blueprint Schema & CLI — v3.0)

Compiles `scene_blueprint.json` + cleaned assets into `animation_blueprint.json` and renders `silent.mp4` strictly following **`GEMINI.md` (Single Source of Truth)** and `docs/FORMAT_C_SPEC.md`. Supports **Format A (`1080x1920`)** and **Format C (`1920x1080`)** only (**Format B is retired**).

## Deterministic CLI Sequence (Stages 7 -> 9.5)
1. **Stage 7 Asset Prep:**
   ```bash
   python tools/watermark_remover.py projects/<slug>/raw_assets/ --out projects/<slug>/assets/
   python .agents/skills/animator/scripts/chroma.py key projects/<slug>/assets/sprites/<name>.png projects/<slug>/assets/keyed/<name>.png
   python .agents/skills/animator/scripts/chroma.py check projects/<slug>/assets/keyed/<name>.png
   ```
2. **Stage 7.5 2-Sheet Asset QC:**
   ```bash
   python .agents/skills/animator/scripts/asset_qc.py build-sheets projects/<slug>/scene_blueprint.json --assets-dir projects/<slug>/assets --out-dir projects/<slug>/qc_sheets
   ```
   Inspect `qc_plates.png` (DSLR plates + 4x bottom-right corner watermark check) and `qc_cutouts.png` (keyed baked-head characters, props, and `W2H` hands on dark checkerboard + `[CROP_BOT]` flags).
3. **Spatial & Subtitle Solvers:**
   ```bash
   python .agents/skills/animator/scripts/spatial_engine.py projects/<slug>/scene_blueprint.json --assets-dir projects/<slug>/assets --out projects/<slug>/spatial_seed.json
   # Merge scene_blueprint.json + spatial_seed.json into animation_blueprint.json per docs/SCHEMAS.md Section 6
   # Format A (9:16 Shorts):
   python .agents/skills/animator/scripts/build_subtitles.py projects/<slug>/words.json --blueprint projects/<slug>/animation_blueprint.json --format A --out projects/<slug>/subtitles_seed.json
   # Format C (16:9 Long-Form):
   python .agents/skills/animator/scripts/build_subtitles.py projects/<slug>/words.json --blueprint projects/<slug>/animation_blueprint.json --format C --out projects/<slug>/subtitles_seed.json
   ```
4. **Validation & Render (Format A & C Single Validator):**
   ```bash
   python .agents/skills/animator/scripts/validate_blueprint.py projects/<slug>/animation_blueprint.json --assets-dir projects/<slug>/assets
   # Add --allow-short-runtime ONLY for short Format C smoke tests
   python .agents/skills/animator/scripts/render.py projects/<slug>/animation_blueprint.json --assets-dir projects/<slug>/assets --out projects/<slug>/silent.mp4 --events projects/<slug>/events.json
   ```
5. **Stage 9.5 Full-Video Mute-Test QA:**
   ```bash
   python .agents/skills/animator/scripts/qa_sheets.py projects/<slug>/final.mp4 --full-video --blueprint projects/<slug>/animation_blueprint.json --out-prefix projects/<slug>/qa_sheets
   ```

## Blueprint Schema Reference (v3.0 Baked-Head + Hero-Clip Engine)

### 1. Scene-Level 3-Second Hero Video Clip (`hero_clip`)
Place `hero_clip` strictly at the **scene** (or `split_screen` panel) level — never on an actor, because `render.py` decodes `hero_clip` as the scene/panel video canvas:
```json
{
  "id": "s12",
  "start": 58.0,
  "end": 61.0,
  "mode": "simple",
  "hero_clip": {
    "path": "clips/hero_01.mp4",
    "duration_s": 3.0,
    "model": "Omni 1.2 Flash",
    "resolution": "360p",
    "takes": 1,
    "fit": "cover"
  },
  "actors": []
}
```

### 2. Story-Driven Subject-Targeted Camera Choreography (`focus_target`, zoom `1.0–3.2x`)
```json
"camera": {
  "keys": [
    {"t": 0.0,  "zoom": 2.0, "focus_target": "hero:head"},
    {"t": 0.65, "zoom": 1.0, "pan": [0.5, 0.5], "ease": "ease_out_cubic"},
    {"t": 1.35, "zoom": 1.75, "focus_target": "key_prop:center", "ease": "ease_in_out_cubic"}
  ]
}
```
Supported suffixes: `:head`, `:center`, `:left`, `:right`, `:side`.

### 3. Native 2-Way `split_screen`
```json
"split_screen": {
  "orientation": "horizontal",
  "ratio": 0.5,
  "divider_px": 6,
  "divider_color": "#111111",
  "top":    {"plate": "plate_a", "camera": {...}, "actors": [...], "fx": [...], "cards": [...]},
  "bottom": {"plate": "plate_b", "camera": {...}, "actors": [...], "fx": [...], "cards": [...]}
}
```
Use `"orientation": "vertical"` with `"left"` and `"right"` keys for side-by-side splits.

### 4. Cinematic Diegetic FX (`cinematic_fx.py`)
- `{"kind": "pointer_label", "text": "KEY OBJECT", "label_pos": [0.25, 0.28], "target_pos": [0.52, 0.46], "start": 0.1, "end": 1.6}`
- `{"kind": "spinning_clock", "pos": [0.5, 0.22], "radius_frac": 0.15, "speed_rps": 1.8, "start": 0.0, "end": 2.0}`
- `{"kind": "target_reticle", "actor_id": "hero", "scope_vignette": true, "start": 0.2, "end": 1.5}`
- `{"kind": "fire_aura", "style": "fire", "intensity": 0.55, "start": 0.0, "end": 2.0}` (`"fire"` or `"radiation"` — literal fire/heat/explosion/radiation scenes only)
- `{"kind": "smoke_plume", "attach_to": {"id": "actor_id", "uv": [0.5, 0.3]}, "start": 0.1, "end": 2.0}`
- Transition `"type": "smoke_wipe"` — volumetric billowing smoke-cloud wipe between scenes.

### 5. Baked-Head Whole-Character Motion, `speaking_windows`, Cropped Pinning & `phone_ui`
- **Baked-Head `W2C` Characters:** Every character is a single `role: "character"` actor on `layer: 1` (zero headless bodies or detached head layers).
- **Speaking Scenes:** Use `"speaking_windows": [[t0, t1]]` (local scene seconds matched strictly to that character's TTS block) with `>= 2` Pose-0-locked whole-character `POSE_SEQUENCE` or `mouth_sprites` variants.
- **Cropped Bodies (`thigh_up` / `waist_up`):** Pin `"wy": 1.00` or higher (`validate_blueprint.py` hard-errors `wy < 0.995`).
- **`phone_ui` on `W2H` Smartphone Hands:** Add `"fit_to_actor": "<phone_hand_actor_id>"` on the `phone_ui` card so `render.py` composites strictly inside the detected `screen_box` bezel.
- Defer pacing ceilings, diegetic card caps, and Format C location/hero-clip limits to `GEMINI.md`. `render.py` deletes stale outputs and verifies `silent.mp4` via `ffmpeg -v error -f null -` before finishing.
