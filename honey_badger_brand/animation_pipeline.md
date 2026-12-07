# Honey Badger — 2.5D Mixed-Media Animation Pipeline (No AI Video Models)

100% Python (`OpenCV` + `NumPy` + `PIL`) piped straight into `FFmpeg` — zero AI video models, zero temp PNG dumps.

---

## 1. Mixed-Media Collage Layers & Shared Libraries
- **Layer 0 (Background Plates):** Crisp, realistic photographs or high-detail environmental renders (Template W1) with authentic depth, realistic lighting, and optional `plate_fx: {"blur": 8..12}` when foreground subjects take focus.
- **Layer 1 (Photographic Bodies & Props):** Real photographic cutouts of human bodies (neck down), hands, and physical props generated on `#FF00FF` (Template W2A) and keyed via `chroma.py key` into tight premultiplied RGBA sprites.
- **Layer 2 (2D Expressive Cartoon Heads):** 2D cartoon caricature heads/expressions generated on `#FF00FF` (Template W2B) with bold `#111111` outlines and flat cell-shading, mounted onto Layer 1 photographic necks via `attach_to` and swapped in place via `POSE_SEQUENCE`.
- **Mouthless Stickman Narrator Library (`tools/prepare_mouthless_narrator.py`):** Pre-keyed mouthless stickman poses in `global_assets/narrator/poses/` indexed in `global_assets/narrator/manifest.json` paired with Rhubarb mouth cutouts (`A–H`, `X`). Active Rhubarb Lip Sync (`"lipsync": true`, `"rhubarb_json": "mouths.json"`) is always on. Strictly reserved for `scene.narrator` commentary (`<= 10%` Format A Shorts, `<= 30%` Format B/C Long-form) — NEVER used as the main story protagonist or inside `scenes[].actors[]`.

## 2. Dynamic 1.5-Second Pacing Rule & Scene Decomposition
- **Format A Shorts (`9:16`, `1080x1920`):** Hard ceiling of **0.8s to 2.0s per scene** (target **1.2s–1.5s**). Never hold a single static setup beyond 2.0s. Split multi-second narration sentences into rapid micro-beats (macro prop/hand action -> character head reaction -> consequence/location shift).
- **Format B/C Long-Form (`16:9`, `1920x1080`):** Cut or reframe every **2.0s–4.0s**, keeping visual momentum continuous.
- **Deterministic Spatial Layout:** Run `spatial_engine.py` on `scene_blueprint.json` to compute foreground `ground_y`, saliency anchors, bounding-box separation, and `interact_with` / `attach_to` contact offsets into `spatial_seed.json` (zero LLM spatial-planner tokens).

## 3. Kinetic Camera & Motion Primitives (`animlib.py`)
- **3-Layer Parallax:** Layer 0 (`0.2x`), Layer 1 (`1.0x` clamped), Layer 2 (`1.4x`).
- **Kinetic Camera Presets:**
  - **Reaction Punch-In:** Instantaneous `0.12s` zoom snap (`1.0 -> 1.25–1.35x`) on comedic or shock reveal words + optional micro `camera.shakes[]`.
  - **Lateral Pan:** Smooth horizontal sweep across a desk, room, or prop lineup without cutting.
  - **Zoom-Through Cut:** Fast push into a focal prop/screen over the final `0.20s` into a hard `cut`.
- **Actor Classes:** `KEYFRAME_TRACK` (elastic `ease_out_back` pop-ins and travel), `attach_to` (pinning 2D heads to photo necks), `POSE_SEQUENCE` (in-place expression/prop swaps), `STEP_WALK`, `PROP_REACT`, `FORMATION_ENTER`, `DISINTEGRATE`, `PATH_MOVE`, `SPRITE_SHEET_4`, `ROTATE_CENTER`, `SWAY_BOTTOM`, `STATIC_WORLD`.
- **Procedural Primitives (`motion_cards.py`):** `doc_card` (underline, circle, strikethrough only — zero stamps), `flip_counter`, `comic_bubble`, `particle_rain`, `stack_pile`.

## 4. Transitions, Banned Overlays & Crisp Subtitles
- **Cuts:** `cut`, `wipe` (`0.12s`), `whip_pan` (`0.12s` horizontal motion blur).
- **Permanently Banned:** `widgets[]`, `overlays[]`, `stamps[]`, `enter: "slam"`, and `doc_card` stamp annotations are strictly forbidden.
- **Unified Subtitles (`subtitles[]`):** Always generated deterministically via `build_subtitles.py` from aligned `words.json` (default 1–2 words on Format A Shorts, 3–4 words on Format B/C). Solid `alpha = 1.0` zero-fade white (`#FFFFFF`) text, `#FFD166` active spoken word, thick dark outline `(16, 16, 16, 255)`.

## 5. Direct FFmpeg Pipe, QA & Audio Mastering
- Validate via `validate_blueprint.py`, render half-res previews + 4x3 `qa_sheets.py --batch` + selective `_onion.png`, audit via `visual-qa-director`, then pipe `rgb24` frames directly to `ffmpeg` `stdin` (`libx264`, `yuv420p`, `+faststart`) and export frame-snapped `events.json` for local `audio-designer` (`-14 LUFS / -1.0 dBTP`).
