# Honey Badger — 2.5D Mixed-Media Kinetic Animation Pipeline (No AI Video Models)

100% Python (`OpenCV` + `NumPy` + `PIL`) piped straight into `FFmpeg` — zero AI video models, zero temp PNG dumps.

## 1. True 4-Layer Mixed-Media Sandwich & Real-Neck Rigging
- **Layer 0 (World Plates / Studio Backdrops):** Crisp realistic photographs or high-detail environmental renders (Template W1), panoramic multi-zone contrast plates built for deep `1.0–2.4x` camera journeys, OR procedural solid studio color backdrops (`#RRGGBB` + vignette).
- **Layer 1 (Acting Photo Bodies, Vehicles & Props):** Real editorial photographic cutouts on `#FF00FF` (Template W2A) — waist-up/thigh-up acting bodies (`world_h: 0.36–0.44`, clean headless collar, `cutout_shadow: true`), wide full-body groups (`world_h: 0.24–0.36`), plus real hands and vehicles/props.
- **Layer 2 (Locked Flat-Vector 2D Cartoon Heads + `comic_fx`):** Generated as a **single `2x2` or `3x2` PNG Expression Sheet per character** (Template W2B), sliced & width-normalized via `asset_qc.py slice-grid`, and welded directly onto the body's real pixel collar via live `neck_uv` (`use_neck_uv: true`, `lock_camera: true` — auto-detected from alpha channel by `render.py` if omitted, respecting parent `anchor`, `world_h`, `aspect`, `flip`, `scale`, and `angle`) + animated `comic_fx` anchored safely above the head crown.
- **Layer 3 (Foreground Occluders):** Tables, desks, counters, monitors, windows, and doors (Template W2C) composited **IN FRONT** of Layers 1 & 2.
- **Stickman Narrator (`global_assets/narrator/`):** Optional host differentiator: **0–2 scenes** Format A (`0` default, never on `s01`), **3 scenes** Format B, **5–6 scenes** Format C (never consecutive, over `plate_fx: {"blur": 12}`, never in `actors[]`).

## 2. Stage 7.5 — Mandatory Asset QC Gate (`asset_qc.py`)
Run `asset_qc.py build-sheets` to produce 3 mandatory visual audit sheets and inspect via `asset-qc-director` against `SCENE_DIRECTOR_CHECKLIST.md` Part 2:
1. **`qc_01_heads_grid.png`:** Every character's sliced expression heads side-by-side.
2. **`qc_02_rig_mounts.png`:** Every photo body with its mounted 2D head at blueprint scale (`head_w / shoulder_w` = `0.36–0.44`, flush neck seam).
3. **`qc_03_plates_watermarks.png`:** Every plate paired with a **4x zoomed bottom-right corner crop** (0 Gemini stars, 0 Flow `"AI"` badges).

## 3. Pacing, Camera Craft (`1.0–2.4x` Zooms + Slow Pushes) & Motion
- **Scene Duration:**
  - **Format A Shorts (`9:16`, `1080x1920`):** Scenes run **2.0s to 2.5s** (`min 2.0s`, `max 2.5s`), with a visible micro-beat at least every `1.2s`.
  - **Format B/C Long-Form (`16:9`, `1920x1080`):** Scenes run **2.0s to 4.5s** with continuous motion/micro-beats every `<= 1.8s`.
- **Deep Camera Zoom Choreography (`1.0–2.4x`) + Slow Pushes:**
  - Keep smooth slow pushes (`1.00 -> 1.06–1.12`) where appropriate, AND actively use deep zooms (`> 1.4x`, up to `2.4x`) for high-impact storytelling:
    - **Panoramic / Multi-Zone Contrast Journey:** Compose one detailed multi-subject plate (Subject A on one side, Subject B on the opposite side). Start tightly zoomed in (`1.7–2.2x`) on Subject A -> zoom out to `1.0x` to reveal the full environment and scale contrast -> zoom in (`1.7–2.2x`) on Subject B.
    - **Macro-to-Wide Reveal:** Start tight (`1.5–2.2x`) on a detail, face, or doorway and pull out to `1.0x`.
    - **Tight Speaker / Reaction Punch-In:** Push in (`1.00 -> 1.35–1.80x`) onto a character's expression.
- **Destination-Aware Motion:** Move subjects into/toward their real destination (`PATH_MOVE`, `STEP_WALK`, `KEYFRAME_TRACK`, `hinge_edge`).

## 4. Procedural Story-Native UI (`motion_cards.py`) & Scene-Locked Subtitles
- **Procedural UI:** `doc_card`, `phone_ui`, `calendar_grid`, `calendar_flip`, `price_tag`, `ink_markup`, `flip_counter`, `vs_split`, `comic_bubble`, `particle_rain`, `stack_pile`, `grid_multiply`, `shelf_deplete`, `map_route`, `comic_fx` — with `_fit_font` auto-shrinking inside padded boxes and top safe-zone placement (`pos[1] <= 0.22` on `9:16`).
- **Unified Subtitles (`subtitles[]`):** Deterministic `build_subtitles.py --blueprint animation_blueprint.json` from `words.json` (1–2 words / `<= 13` chars at `y = 0.78` on Format A), locked strictly inside each scene's `[start, end]` window so zero words bleed across cuts.

## 5. Direct FFmpeg Pipe, Audio Mix & Stage 9.5 100% Mute-Test QA
- Pass `validate_blueprint.py` (`0 error(s)`), pipe `rgb24` frames directly to `ffmpeg` (`libx264`, `yuv420p`, `+faststart`) + `events.json`, master audio via `mix_audio.py` (`-14.0 dB` ducked BGM under VO, `-10.0 dB` open, `-4.5 dB` vocal pocket at `2.2 kHz`, master `-14.0 ± 0.5 LUFS`, `<= -1.0 dBTP`, Format A tail `<= 0.25s`, verified in `final_audio_report.json`), and pass the mandatory **Stage 9.5 100% Mute-Test Frame-by-Frame Audit** (`qa_sheets.py --full-video` + `visual-qa-director`) before uploading to Google Drive.
