# Honey Badger — 2.5D Mixed-Media Kinetic Animation Pipeline (No AI Video Models)

100% Python (`OpenCV` + `NumPy` + `PIL`) piped straight into `FFmpeg` — zero AI video models, zero temp PNG dumps, zero static face-swap slop.

---

## 1. True 4-Layer Mixed-Media Sandwich & PNG Sheet Architecture
- **Layer 0 (World Plates / Studio Backdrops):** Crisp realistic photographs or high-detail environmental renders (Template W1), OR procedural solid studio color backdrops (`#RRGGBB` + subtle vignette) for graphic/reaction beats.
- **Layer 1 (Acting Photo Bodies, Vehicles & Props):** Real editorial photographic cutouts generated on `#FF00FF` (Template W2A) — waist-up/thigh-up acting bodies (**`40%–52%` of frame height, `world_h: 0.36–0.44`**, clean headless collar, `cutout_shadow: true`), wide full-body groups (`world_h: 0.24–0.36`), plus real hands and vehicles/props built for physical motion.
- **Layer 2 (Locked Flat-Vector 2D Cartoon Heads + `comic_fx`):** Generated as a **single `2x2` or `3x2` PNG Expression Sheet per character** (Template W2B) so face shape, hair, skin tone, and uniform `#000000` ink outline never drift. Sliced & width-normalized via `asset_qc.py slice-grid`, auto-calibrated to the OpenCV-detected collar anchor via `asset_qc.py detect-neck`, pinned with live `neck_uv` (`use_neck_uv: true`, `lock_camera: true`), and paired with animated `comic_fx` (`sweat_drops`, `cry_streams`, `angry_steam`, `floating_hearts`, `stars_above`, `question_mark`).
- **Layer 3 (Foreground Occluders):** Tables, desks, kitchen counters, computer monitors, takeout windows, doors, and prison bars (Template W2C) composited **IN FRONT** of Layers 1 & 2 so characters sit behind desks, lean over counters, and peek through windows.
- **Stickman Narrator (`global_assets/narrator/`):** Optional channel differentiator: **0–2 scenes** in Format A Shorts (`0` default for pure `@curiousmotionz` style), **3 scenes** in Format B, **5–6 scenes** in Format C (never consecutive, always over blurred active plate `plate_fx: {"blur": 12}`, never in `scenes[].actors[]`).

## 2. Stage 7.5 — Mandatory Asset Noun-Integrity & PNG Cross-Verification Gate (`asset_qc.py`)
Before Stage 8 renders a single frame, run `asset_qc.py build-sheets` to produce 3 mandatory visual audit sheets and inspect them via `asset-qc-director` against `SCENE_DIRECTOR_CHECKLIST.md` Part 2:
1. **`qc_01_heads_grid.png`:** Every character's sliced expression heads side-by-side -> verifies 100% identical face/hair/style and zero double-collar/scarf bleed.
2. **`qc_02_rig_mounts.png`:** Every photo body with its auto-mounted 2D head composited at real scale -> verifies flush neck seam, calibrated head-to-shoulder proportion (**`head_w / shoulder_w` = `0.36–0.44`**), active gesture, and literal plurality.
3. **`qc_03_plates_watermarks.png`:** Every plate paired with a **4x zoomed bottom-right corner crop** -> guarantees 0 Gemini stars, 0 Flow `"AI"` badges, and literal noun/environment accuracy.

## 3. Anti-Slop Kinetic Motion & Dynamic Camera Grammar
- **Micro-Beat Velocity Rule:**
  - **Format A Shorts (`9:16`, `1080x1920`):** Scenes run **1.2s to 3.5s** with a visible micro-animation (vehicle/character trajectory, prop action, head expression swap, `comic_fx`, procedural UI update, or camera move) firing **at least every 1.2s** (zero dead holds > 1.2s).
  - **Format B/C Long-Form (`16:9`, `1920x1080`):** Scenes run **2.0s to 4.5s** with continuous motion/micro-beats every <= 1.8s.
- **Dynamic Shot-Scale & Destination-Aware Motion:**
  - Deliberately alternate tight speaking/reaction zoom-ins (`1.00 -> 1.25–1.40`), macro-to-wide zoom-out reveals (`1.48–1.58 -> 1.00`), macro object inserts, and wide multi-person scenes.
  - Move subjects **into/toward** their real destination (never horizontally across a Z-axis vanishing-point plate in flat 2D side view).
  - Planes/trains/vehicles -> `PATH_MOVE` (`orient_to_path: true`, child `ROTATE_CENTER` wheels, `custom_fx.py` route lines/trails).
  - Crowds/walking characters -> `STEP_WALK` or `KEYFRAME_TRACK` with step-bob.
  - Doors/shutters/lids -> `KEYFRAME_TRACK` with `hinge_edge`.

## 4. Procedural Story-Native UI (`motion_cards.py`) & Crisp Subtitles
- **Procedural UI (Zero AI Text Gibberish, Zero Legacy Banners):** `doc_card`, `phone_ui`, `calendar_grid`, `calendar_flip`, `price_tag`, `ink_markup`, `flip_counter`, `vs_split`, `comic_bubble`, `particle_rain`, `stack_pile`, `grid_multiply`, `shelf_deplete`, `map_route`, `comic_fx` — with `_fit_font` auto-shrinking inside padded boxes and top safe-zone placement (`pos[1] <= 0.22` on `9:16`).
- **Permanently Banned:** Legacy top-level `widgets[]`, `overlays[]`, `stamps[]`, `enter: "slam"`, and Flow-generated readable text props.
- **Unified Subtitles (`subtitles[]`):** Deterministic `build_subtitles.py` from `words.json` (1–3 words on Format A, 3–4 words on B/C), strictly locked inside each scene's `[start, end]` window so zero words bleed across cuts.

## 5. Direct FFmpeg Pipe, Audio SNR & Stage 9.5 100% Mute-Test QA
- Pass BOTH `validate_blueprint.py` (`0 error(s)`) AND `anti_slop_gates.py check-blueprint` (`0 error(s)`), pipe `rgb24` frames directly to `ffmpeg` (`libx264`, `yuv420p`, `+faststart`) + `events.json`, master audio via `mix_audio.py` (`-14.0 ± 0.5 LUFS`, `-1.0 dBTP`, `-21 dB` ducked BGM) verified by `anti_slop_gates.py check-audio` (`SNR >= 18.0 dB`), and pass the mandatory **Stage 9.5 100% Mute-Test Frame-by-Frame Audit** (`anti_slop_gates.py qa-sheets` + `visual-qa-director`) before uploading to Google Drive.
