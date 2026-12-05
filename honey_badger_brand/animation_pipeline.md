# Honey Badger — 2D Programmatic Animation Pipeline (No AI Video Models)

100% Python (`OpenCV` + `NumPy` + `PIL`) piped straight into `FFmpeg` — zero AI video models, zero temp PNG dumps.

---

## 1. Chroma-Keying, Mouthless Narrator & Shared Libraries
- **Mouthless Narrator Library (`tools/prepare_mouthless_narrator.py`):** Pre-keyed, consistent-color mouthless narrator poses in `global_assets/narrator/poses/` (stripped of baked floor scribbles under the shoes) indexed in `global_assets/narrator/manifest.json` (`mouthless: true`, calibrated `head: {x, y, w}`) paired with Rhubarb mouth cutouts (`A–H`, `X`). Active Rhubarb Lip Sync (`"lipsync": true`, `"rhubarb_json": "mouths.json"`) is **always on**. Strictly for `scene.narrator` (banned from `scenes[].actors[]`).
- **Generated `#FF00FF` Interactive Props & Story Cast (`chroma.key_magenta()` + `slice_sheet()`):** Generated fresh in Google Flow on `#FF00FF` using Template W2 (matte charcoal `#222222` outline, warm colored pencil & soft ink wash inside). `tools/watermark_remover.py --chroma-magenta` cleans corner watermarks and `"AI"` badges before `chroma.py key` produces tight-cropped premultiplied RGBA sprites.

## 2. Scene Modes & Zero-Token Spatial Solver (`spatial_engine.py`)
- **`INTERACTIVE_SCENE`:** Rich Colored Pencil & Ink Wash plate (Template W1) with clear functional action zones + decomposed `#FF00FF` sprites driven by the 5 Universal Motion Primitives (`TRAVEL`, `HINGE`, `STATE_SWAP`, `REACT`, `ENTER_EXIT`). Format A (`9:16`) scenes cut every `1.8–3.5s`.
- **`NARRATOR_BEAT`:** Quick in-location narrator reaction (`narrator.present: true`, reusing the active story plate with `plate_fx: {"blur": 12}`). Capped at **<= 10% on Format A Shorts** and **<= 30% on Format B/C Long-form**, with zero consecutive narrator-only scenes.
- **Deterministic Spatial Layout:** Run `spatial_engine.py` on `scene_blueprint.json` to compute foreground plate `ground_y` (clamped to `0.70..0.88` portrait / `0.74..0.90` landscape so hills/horizons never float actors), saliency open-space anchors, sprite bounding-box half-width separation (`world_h` + `aspect`), and `hinge_edge` anchors into `spatial_seed.json` (zero LLM spatial-planner tokens).

## 3. 3-Layer Z-Depth Camera & Motion Primitives (`animlib.py`)
- **Layer 0 (`0.2x`), Layer 1 (`1.0x` clamped), Layer 2 (`1.4x`):** World-locked sprites project via `world_to_screen`, with optional `plate_fx` (`blur`, `tint`: `"dusk"|"night"|"warm"|"cool"|#RRGGBB`) and timestamped `camera.shakes[]`. Contact shadows render only on grounded actors near `plate.ground_y` (`abs(wy - ground_y) <= 0.08`).
- **Actor Classes:** `KEYFRAME_TRACK` (arbitrary `(wx, wy, sx, sy, rot, alpha)` keys + `idle_bob`/`idle_sway` + `hinge_edge`), `attach_to` parent pinning, `FORMATION_ENTER` (`rise_up`, `paper_unfold`, `slide_in`, `pop_scale`, `drop_in`), `DISINTEGRATE`, `POSE_SEQUENCE`, `STEP_WALK`, `PROP_REACT`, `PATH_MOVE`, `SPRITE_SHEET_4`, `ROTATE_CENTER`, `SWAY_BOTTOM`, and `STATIC_WORLD`.

## 4. Transitions & Crisp Zero-Fade Subtitles
- **Cuts:** `cut`, `wipe` (`0.12s`), `whip_pan` (`0.12s` horizontal motion blur), `crossfade`, and `pan`.
- **Banned UI Overlays:** `widgets[]` (procedural gauges/meters), `overlays[]`, and `stamps[]` are strictly banned.
- **Unified Subtitles (`subtitles[]`):** Always include per-cue `words[]` from aligned `words.json`. Rendered at solid `alpha = 1.0` (zero fade-in/fade-out ghosting, snappy `0.06s` pop-in), `size_frac: 0.050` (`y = 0.74`) on `9:16` Shorts (`1080x1920`, max `0.062`) and `0.048` (`y = 0.87`) on `16:9` (`1920x1080`) using high-contrast white (`#FFFFFF`) text, `#FFD166` active spoken words, and mood-accent `highlight_words[]` all wrapped in a thick solid dark ink outline (`(16, 16, 16, 255)`).

## 5. Direct FFmpeg Pipe, QA & Audio Mastering
- Deterministic gate via `validate_blueprint.py` (Format A `9:16` <= 10% narrator vs B/C `16:9` <= 30% narrator, `widgets[]`/`overlays[]`/`stamps[]` ban, anti-spam plate/prop cooldowns, `words[]` & `lipsync` checks), half-res previews + 4x3 `qa_sheets.py --batch` contact sheets + `_onion.png` (including `KEYFRAME_TRACK`), audited by `visual-qa-director`.
- Pipe `1080x1920` (Format A, `tail_s: 0.45`) or `1920x1080` (Format B/C) `rgb24` frames directly to `ffmpeg` `stdin` (`libx264`, `yuv420p`, `+faststart`), exporting frame-snapped `events.json` for local-only `audio-designer` (`-14 LUFS / -1.0 dBTP`).
