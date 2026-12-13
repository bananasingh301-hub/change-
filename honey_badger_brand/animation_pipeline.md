# Honey Badger — 2.5D Mixed-Media Kinetic Animation Pipeline (No AI Video Models)

100% Python (`OpenCV` + `NumPy` + `PIL`) piped straight into `FFmpeg` — zero AI video models, zero temp PNG dumps. Canonical rules live in `GEMINI.md`.

## 1. True 4-Layer Mixed-Media Sandwich & Real-Neck Rigging
- **Layer 0 (World Plates / Studio Backdrops):** Visibly paper-textured editorial collage plates (NEVER photorealistic), panoramic multi-zone contrast plates built for deep `1.0–2.4x` camera journeys, OR procedural solid studio color backdrops (`#RRGGBB` + vignette).
- **Layer 1 (Acting Photo Bodies, Vehicles & Props):** Editorial photographic cutouts on `#FF00FF` — waist-up/thigh-up acting bodies (`world_h: 0.36–0.44`, clean consistent headless collar, `cutout_shadow: true`), wide full-body groups (`world_h: 0.24–0.36`), plus real hands and animatable vehicles/props.
- **Layer 2 (Locked Flat-Vector 2D Cartoon Heads + `comic_fx`):** Generated as a **single `2x2` or `3x2` PNG Expression Sheet per character**, sliced & width-normalized via `asset_qc.py slice-grid`, and welded directly onto the body's torso-centered pixel collar via live `neck_uv` (`use_neck_uv: true`, `lock_camera: true`). Supports living character animation (`speaking: true` / `speaking_windows` jaw bounce, automatic periodic eye-blink, subtle body breath) and temple-contact `comic_fx` (`sweat_drops`, `cry_streams`, `angry_steam`) inheriting the head's exact camera layer.
- **Layer 3 (Foreground Occluders):** Tables, desks, counters, monitors, windows, and doors composited **IN FRONT** of Layers 1 & 2.
- **Universal Zero-Stickman Ban:** ALL formats (A, B, C) use `0` stickman narrator scenes.

## 2. Stage 7.5 — Mandatory Asset QC Gate (`asset_qc.py`)
Run `asset_qc.py build-sheets` to produce 3 mandatory visual audit sheets and inspect via `asset-qc-director`:
1. **`qc_01_heads_grid.png`:** Every character's sliced expression heads side-by-side.
2. **`qc_02_rig_mounts.png`:** Every photo body with its mounted 2D head at blueprint scale (`head_w / shoulder_w` = `0.36–0.44`, flush neck seam).
3. **`qc_03_plates_watermarks.png`:** Every plate paired with a **4x zoomed bottom-right corner crop** (0 Gemini stars, 0 Flow `"AI"` badges).

## 3. Pacing, Camera Craft (`1.0–2.4x` Zooms) & Smooth Transitions
- **Format A Pacing Curve:** **0.25–0.50s** (0–3s) -> **1.0–2.0s** (3–13s) -> **`<= 2.0s` hard ceiling** (visuals `> 2.0s` forbidden) + **1.5s bursts for 2–3s at 25%, 50%, and 75%**. Never hold the same camera angle `> 3.0s`.
- **Format B/C Long-Form (`16:9`, `1920x1080`):** Dynamic cuts with continuous motion/micro-beats and `<= 3.0s` camera angle changes.
- **Smooth Transitions (`animlib.TRANSITIONS`):** `zoom_in`, `zoom_out`, `whip_pan`, `whip_blur`, `flash_cut`, `paper_rip`, `blur_cut`, `pan`, `wipe`, `crossfade`.
- **Signature Viral FX (`motion_cards.py`):** `paparazzi_flash`, `earthquake`, `red_string`, `speed_lines`, `vignette_pulse`, `comic_fx`, `particle_rain`, `stack_pile`, `grid_multiply`, `shelf_deplete`, `map_route`.

## 4. Text-Box Restraint & Scene-Locked Subtitles
- **No Fake Text Boxes:** Keep `cards[]` to **`<= 1` per Short** (only for the single most important beat, rendered with `card_3d.py` 3D depth).
- **Unified Subtitles (`subtitles[]`):** Deterministic `build_subtitles.py --blueprint animation_blueprint.json` from `words.json` (1–2 words / `<= 13` chars at `y = 0.74` on Format A), locked strictly inside each scene's `[start, end]` window.

## 5. Direct FFmpeg Pipe, Audio Mix & Stage 9.5 100% Mute-Test QA
- Pass `validate_blueprint.py` (`0 error(s)`), pipe `rgb24` frames directly to `ffmpeg` (`libx264`, `yuv420p`, `+faststart`, Format A default `tail_s: 0.20`), master audio via `mix_audio.py` (`-11.5 dB` ducked BGM under VO, `-8.0 dB` open, `-2.8 dB` vocal pocket at `2.2 kHz`, stereo-preserving reverb, master `-14.0 ± 0.5 LUFS`, `<= -1.0 dBTP`, Format A tail `<= 0.25s`), and pass Stage 9.5 Visual QA (`qa_sheets.py --full-video` + `visual-qa-director`).
