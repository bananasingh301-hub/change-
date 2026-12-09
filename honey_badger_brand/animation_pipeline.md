# Honey Badger — 2.5D Mixed-Media Kinetic Animation Pipeline (No AI Video Models)

100% Python (`OpenCV` + `NumPy` + `PIL`) piped straight into `FFmpeg` — zero AI video models, zero temp PNG dumps, zero static face-swap slop.

---

## 1. True 4-Layer Mixed-Media Sandwich & PNG Sheet Architecture
- **Layer 0 (World Plates / Studio Backdrops):** Crisp realistic photographs or high-detail environmental renders (Template W1), OR procedural solid studio color backdrops (`#RRGGBB` + subtle vignette) for graphic/reaction beats.
- **Layer 1 (Acting Photo Bodies, Vehicles & Props):** Real photographic cutouts generated on `#FF00FF` (Template W2A) — waist-up/thigh-up acting bodies (`65%–85%` frame height, clean headless collar) + real hands + vehicles/props built for physical motion.
- **Layer 2 (Locked Flat-Vector 2D Cartoon Heads + `comic_fx`):** Generated as a **single `2x2` or `3x2` PNG Expression Sheet per character** (Template W2B) so face shape, hair, skin tone, and uniform `#000000` ink outline never drift. Sliced & width-normalized via `asset_qc.py slice-grid`, auto-calibrated to the OpenCV-detected collar anchor via `asset_qc.py detect-neck`, and paired with animated `comic_fx` (`sweat_drops`, `cry_streams`, `angry_steam`, `floating_hearts`, `stars_above`, `question_mark`).
- **Layer 3 (Foreground Occluders):** Tables, desks, kitchen counters, computer monitors, takeout windows, doors, and prison bars (Template W2C) composited **IN FRONT** of Layers 1 & 2 so characters sit behind desks, lean over counters, and peek through windows.
- **Stickman Narrator (`global_assets/narrator/`):** Optional channel differentiator with active Rhubarb Lip Sync (`"lipsync": true` when present): **0–2 scenes** in Format A Shorts (`0` for pure `@curiousmotionz` style), **3 scenes** in Format B, **5–6 scenes** in Format C (never consecutive, always over blurred active plate `plate_fx: {"blur": 12}`, never in `scenes[].actors[]`).

## 2. Stage 7.5 — Mandatory PNG Sheet Cross-Verification Gate (`asset_qc.py`)
Before Stage 8 renders a single frame, run `asset_qc.py build-sheets` to produce 3 mandatory visual audit sheets and inspect them via `asset-qc-director`:
1. **`qc_01_heads_grid.png`:** Every character's sliced expression heads side-by-side -> verifies 100% identical face/hair/style and zero double-collar/scarf bleed.
2. **`qc_02_rig_mounts.png`:** Every photo body with its auto-mounted 2D head composited at real scale -> verifies flush neck seam, head-to-shoulder proportion (`0.42–0.58x`), and active gesture (rejects stiff arms-at-sides T-poses).
3. **`qc_03_plates_watermarks.png`:** Every plate paired with a **4x zoomed bottom-right corner crop** -> guarantees 0 Gemini stars and 0 Flow `"AI"` badges reach rendering.

## 3. Anti-Slop Kinetic Motion & Micro-Beat Velocity
- **Micro-Beat Velocity Rule (Replaces Choppy Static Cuts):**
  - **Format A Shorts (`9:16`, `1080x1920`):** Scenes run **1.2s to 3.5s** *provided* a visible micro-animation (vehicle/character trajectory, prop action, head expression swap, `comic_fx`, procedural UI update, or camera punch-in) fires **at least every 1.2s** (zero dead holds > 1.2s).
  - **Format B/C Long-Form (`16:9`, `1920x1080`):** Scenes run **2.0s to 4.5s** with continuous motion/micro-beats every <= 1.8s.
- **Everything That Moves MUST Move:**
  - Planes/birds/projectiles -> `PATH_MOVE` (`p0 -> ctrl -> p1`, `orient_to_path: true`, optional `trail` FX).
  - Cars/trucks/bikes -> `PATH_MOVE` + child `ROTATE_CENTER` wheels (`parent: {"id": "car_id", "offset": [...]}`).
  - Walking/running characters -> `STEP_WALK` or `KEYFRAME_TRACK` with step-bob.
  - Doors/shutters/lids -> `KEYFRAME_TRACK` with `hinge_edge`.
  - Props pouring/falling/stacking -> `PATH_MOVE`, `particle_rain`, `stack_pile`.
  - Reactions -> `POSE_SEQUENCE` head swaps + `comic_fx` + snappy `0.12s` camera punch-ins (`1.0 -> 1.25x`).

## 4. Procedural Story-Native UI (`motion_cards.py`) & Crisp Subtitles
- **Procedural UI (Zero AI Text Gibberish, Zero Legacy Banners):** `doc_card` (underline, circle, strikethrough only), `phone_ui` (notifications/tracker/messages/balance odometer), `calendar_grid`, `calendar_flip`, `price_tag`, `ink_markup`, `flip_counter`, `vs_split`, `comic_bubble`, `particle_rain`, `stack_pile`, `grid_multiply`, `shelf_deplete`, `map_route`, `comic_fx`.
- **Permanently Banned:** Legacy top-level `widgets[]`, `overlays[]`, `stamps[]`, `enter: "slam"`, and Flow-generated readable text props. Use story-native `cards[]` (`ink_markup`, `price_tag`, `calendar_flip`, `phone_ui`, `flip_counter`, `comic_bubble`) and per-video `custom_fx.py` hero gags instead.
- **Unified Subtitles (`subtitles[]`):** Deterministic `build_subtitles.py` from `words.json` (1–2 words on Format A, 3–4 words on B/C), solid `alpha = 1.0`, crisp bold white (`#FFFFFF`) with thick black outline `(16, 16, 16, 255)`, positioned strictly clear of lower UI cards.

## 5. Direct FFmpeg Pipe, QA & Audio Mastering
- Pass `validate_blueprint.py` (`0 error(s)`), half-res preview + 4x3 `qa_sheets.py --batch` + `_onion.png` -> `visual-qa-director` -> pipe `rgb24` frames directly to `ffmpeg` `stdin` (`libx264`, `yuv420p`, `+faststart`) + frame-snapped `events.json` -> local `audio-designer` (`-14 LUFS / -1.0 dBTP`).
