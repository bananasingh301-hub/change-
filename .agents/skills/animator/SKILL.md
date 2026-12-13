---
name: animator
description: Compile frame-accurate 2.5D mixed-media kinetic animation blueprints (animation_blueprint.json) with OpenCV/NumPy/SciPy procedural physics (procedural_fx.py), slice 2x2/3x2 character head sheets and build Stage 7.5 PNG verification sheets via asset_qc.py, animate full-body articulated rigs + animatable props, render silent.mp4 + events.json with virtual handheld camera, mesh-warped living backgrounds/clothes, damped-spring recoil/fracture/smoke FX, and smooth transitions, and generate 100% Mute-Test QA sheets.
---
# Animator

Turns `designer`'s storyboard (`scene_blueprint.json`) and cleaned assets into verified Stage 7.5 PNG QC sheets (`asset_qc.py`), a validated `animation_blueprint.json` (`validate_blueprint.py`), a piped `silent.mp4` render (`render.py` + `procedural_fx.py`), frame-snapped `events.json`, and 100% Mute-Test QA sheets (`qa_sheets.py --full-video`), strictly obeying `GEMINI.md`.

## Pipeline Flow
1. **Stage 7 Asset Prep (`chroma.py` + `asset_qc.py`):**
   - Clean watermarks (`tools/watermark_remover.py`), size plates (`1080x1920` Format A / `1920x1080` Format B/C, with `1.3x–1.5x` headroom for virtual camera pans/sway), key `#FF00FF` sprites (`chroma.py key`).
   - Slice `2x2`/`3x2` head sheets (`asset_qc.py slice-grid`) and run torso-centered collar detection (`asset_qc.py detect-neck` — immune to raised hands/props).
2. **Stage 7.5 Asset QC Gate:** Run `asset_qc.py build-sheets` and have `asset-qc-director` approve `qc_01_heads_grid.png`, `qc_02_rig_mounts.png`, and `qc_03_plates_watermarks.png`. Verify full-body head-to-toe grounded characters and animatable-by-design props (separate wheels, propellers, splittable objects).
3. **Spatial & Subtitle Solvers:** Run `spatial_engine.py` and `build_subtitles.py words.json --blueprint animation_blueprint.json --format A --out subtitles_seed.json` (`y = 0.74`, `size_frac = 0.050` on Format A).
4. **Compile `animation_blueprint.json`:**
   - **Pacing (`GEMINI.md`):**
     - **0–3s Opening Hook:** Do NOT spam chaotic plate swaps. Hold a cohesive, readable `1.5–2.0s` shot with 1 camera setup while driving internal kinetic sub-beats (physical action, `split_fracture`, `recoil_blast`, camera punch, or FX spike) every **`0.25–0.50s`**.
     - **3–13s:** `1.0–2.0s` scenes; **`<= 2.0s` hard ceiling everywhere** + `1.5s` bursts at 25%/50%/75%. `tail_s: 0.20` (`<= 0.25s`).
     - **Real Camera Angle Changes (`<= 3.0s`):** Change `camera_angle` (`wide`, `medium`, `closeup`, `low_angle`, `high_angle`, `over_the_shoulder`), swap to a distinct angle plate, or execute a real `>= 0.35x` framing jump — tiny `0.12x` zooms on the same flat plate do NOT count.
   - **Procedural OpenCV/NumPy/SciPy Engine (`procedural_fx.py`):**
     - `handheld_camera`: Virtual camera with smooth push-ins, subtle handheld sway, and sharp impact spikes.
     - `living_plate`: Sinusoidal `cv2.remap` mesh warp for living wind-blown backgrounds, banners, foliage, and water ripples.
     - `articulated_rig`: Hip-pivot sealed full-body animation (`frontal_run` scales legs from `hip_y` with solid coat-hem overlap so waist gaps NEVER open — use strictly on front-facing symmetric poses, and `POSE_SEQUENCE` for side-stride runs; `standing_alive` adds organic body sway + breathing + cloth `cv2.remap` ripple).
     - Procedural `fx`: `split_fracture` (true splitting halves), `recoil_blast` (damped-spring recoil + additive core glow + shockwave ring + ballistic sparks with gravity/drag + rim-lighting flash), `smoke_plume` (multi-octave procedural noise), `ambient_motes` (drifting atmospheric particles).
   - **Layers, Reuse & Readability Caps (enforced by `validate_blueprint.py`):**
     - Layer 0 paper-textured editorial plate (`hero_plate` capped at **max 1 plate**, **max 2 uses** in Format A, never back-to-back without a distinct angle).
     - Layer 1 full-body grounded characters (`cutout_shadow: true`) & animatable props (`max_anim` up to 5–6; `hero_prop` capped at **max 2 uses** for `<= 15s` / **3 uses** for Format A; consecutive body-cutout repeats capped at **max 2**).
     - Layer 2 `2x2`/`3x2` heads (`layer: 2`, `use_neck_uv: true`, `lock_camera: true`, auto-scaled `head_w / shoulder_w <= 0.52`, active head tilt/nod + `2.1s` blink + `POSE_SEQUENCE` expression swaps on `speaking: true`). Zero prop-vs-head collisions (`> 35%` overlap rejected).
     - Layer 3 foreground occluders; `0` stickman narrator scenes across all formats (A, B, C).
     - **FX Readability Cap:** Heavy full-screen FX (`earthquake`, `paparazzi_flash`, `speed_lines`, `vignette_pulse`) allowed in `<= 45%` of scenes (`<= 2` per scene). Temple-contact `sweat_drops` anchors to upper-right temple corner (never over eyes).
   - **Smooth Transitions & Text-Box Restraint:** Use `zoom_in`, `zoom_out`, `whip_pan`, `whip_blur`, `flash_cut`, `paper_rip`, `blur_cut`. Keep `cards[]` to `<= 1` per Short (only for the single most important beat; rendered 3D via `card_3d.py` with fixed `"at"` timing).
5. **Validate, Render & Audio Master:** Set `meta.topic_research_verified: true` (after `youtube_research.py` passes both 6-month and all-time saturation gates), pass `validate_blueprint.py` (`0 error(s)`), render `silent.mp4` + `events.json` via `render.py`, and master audio via `mix_audio.py` (`-11.5 dB` BGM bed, `-8.0 dB` open, `-2.8 dB @ 2.2 kHz`, master `-14.0 ± 0.5 LUFS`, `<= -1.0 dBTP`).
6. **Stage 9.5 Full-Video Mute-Test Audit:** Run `qa_sheets.py final_<slug>.mp4 --full-video --blueprint animation_blueprint.json --out-prefix qa_sheets` and pass `visual-qa-director`.
