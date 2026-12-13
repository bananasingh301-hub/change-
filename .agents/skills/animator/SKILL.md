---
name: animator
description: Compile frame-accurate 2.5D mixed-media kinetic animation blueprints (animation_blueprint.json), slice 2x2/3x2 character head sheets and build Stage 7.5 PNG verification sheets via asset_qc.py, weld heads to torso-centered neck anchors, render silent.mp4 + events.json with living character animation, viral FX, and smooth transitions, and generate 100% Mute-Test QA sheets.
---
# Animator

Turns `designer`'s storyboard (`scene_blueprint.json`) and cleaned assets into verified Stage 7.5 PNG QC sheets (`asset_qc.py`), a validated `animation_blueprint.json` (`validate_blueprint.py`), a piped `silent.mp4` render (`render.py`), frame-snapped `events.json`, and 100% Mute-Test QA sheets (`qa_sheets.py --full-video`), strictly obeying `GEMINI.md`.

## Pipeline Flow
1. **Stage 7 Asset Prep (`chroma.py` + `asset_qc.py`):**
   - Clean watermarks (`tools/watermark_remover.py`), size plates (`1080x1920` Format A / `1920x1080` Format B/C), key `#FF00FF` sprites (`chroma.py key`).
   - Slice `2x2`/`3x2` head sheets (`asset_qc.py slice-grid`) and run torso-centered collar detection (`asset_qc.py detect-neck` — immune to raised hands/props).
2. **Stage 7.5 Asset QC Gate:** Run `asset_qc.py build-sheets` and have `asset-qc-director` approve `qc_01_heads_grid.png`, `qc_02_rig_mounts.png`, and `qc_03_plates_watermarks.png`.
3. **Spatial & Subtitle Solvers:** Run `spatial_engine.py` and `build_subtitles.py words.json --blueprint animation_blueprint.json --format A --out subtitles_seed.json` (`y = 0.74`, `size_frac = 0.050` on Format A).
4. **Compile `animation_blueprint.json`:**
   - **Pacing (`GEMINI.md`):** `0.25–0.50s` (0–3s) -> `1.0–2.0s` (3–13s) -> `<= 2.0s` hard ceiling (visuals `> 2.0s` forbidden) + `1.5s` bursts at 25%/50%/75%. `tail_s: 0.20` (`<= 0.25s`).
   - **Layers:** Layer 0 paper-textured editorial plate; Layer 1 acting bodies (`cutout_shadow: true`) & animated props (`max_anim` up to 5–6, `hero_prop: true` for repeating main-topic props); Layer 2 `2x2`/`3x2` heads (`use_neck_uv: true`, `lock_camera: true`, `speaking: true` / `speaking_windows` for jaw-bounce + auto eye-blink); Layer 3 foreground occluders; `0` stickman narrator scenes across all formats (A, B, C).
   - **Smooth Transitions & Viral FX:** Use `zoom_in`, `zoom_out`, `whip_pan`, `whip_blur`, `flash_cut`, `paper_rip`, `blur_cut` and built-in FX (`paparazzi_flash`, `earthquake`, `red_string`, `speed_lines`, `vignette_pulse`, temple-contact `comic_fx`).
   - **Text-Box Restraint:** Keep `cards[]` to `<= 1` per Short (only for the single most important beat; rendered 3D via `card_3d.py` with fixed `"at"` timing).
5. **Validate, Render & Audio Master:** Pass `validate_blueprint.py` (`0 error(s)`), render `silent.mp4` + `events.json` via `render.py`, and master audio via `mix_audio.py` (`-11.5 dB` BGM bed, `-8.0 dB` open, `-2.8 dB @ 2.2 kHz`, master `-14.0 ± 0.5 LUFS`, `<= -1.0 dBTP`).
6. **Stage 9.5 Full-Video Mute-Test Audit:** Run `qa_sheets.py final_<slug>.mp4 --full-video --blueprint animation_blueprint.json --out-prefix qa_sheets` and pass `visual-qa-director`.
