# Anti-Slop Checkpoint & CuriousMotions Quality Gate

> **Purpose:** Permanent, topic-agnostic pre-flight and post-render verification checklist for every Mixed-Media Kinetic Collage Short (`45-60s`). Every rule below comes from a real production failure—run this checkpoint **before asset generation (Stage 5)** and **before final delivery (Stage 10)** so no future video ever repeats these defects.

---

## 1. World Geometry & 2D Consistency Gate
- [ ] **No 2D-Across-Z-Axis Crossing:** Never slide a flat 2D orthographic side-view sprite (train, car, ship, person) horizontally across a 1-point Z-axis vanishing-point track/road photo.
  - *Rule:* Pair moving side-view sprites strictly with **flat 2D orthographic / side-elevation plates** (`projection: "flat_2d_side"`). Use Z-axis plates (`projection: "z_perspective"`) only for front-facing approach/recede scale motion or static architectural establishing shots.
- [ ] **Unified Tactile Visual Language:** Do not randomly alternate between hyper-real 3D AI stock photos, flat MS-Paint solid slides, and thick-outlined cartoons without bridging texture/lighting. Apply consistent editorial collage treatment (subtle paper/film grain, grounded contact/drop shadows, directional rim lighting, and cohesive color grading).

## 2. CuriousMotions Camera Craft Gate
- [ ] **Dynamic Opening / Macro-to-Wide Reveals:** Include at least **1–2 cinematic camera reveals** per 60s Short (e.g., CuriousMotions-style macro close-up on a character's face or key object that **zooms out** to reveal the full chaotic scene, or a punch-in whip-cut to a micro-detail).
- [ ] **No Static Slideshow Drift:** Camera drift alone (`1.00 → 1.06`) never counts as storytelling motion. Every 1.2–2.0s must feature either a physical prop/character action, a meaningful reframe/zoom-out reveal, or a literal visual gag.

## 3. Character Framing, Lighting & Anti-Repetition Gate
- [ ] **Character Scale Cap (`<= 52%` Vertical Height):** Waist-up photo bodies must use `world_h: 0.38–0.44` (with `head world_h: 0.14–0.17`, combined `<= 55%` of frame height) — **never** giant `65%–85%` torsos that block the entire scene and collide with cards and subtitles.
- [ ] **Real-World Photographic Bodies & Grounded Lighting:** Bodies must look like real, natural editorial photography (varied real-world clothing, expressive hands/postures, natural fabric folds, grounded directional lighting and soft cutout drop shadows via `render.py`) — **never** stiff AI studio stock-photo mannequins in identical black suits pasted flat onto bright backgrounds.
- [ ] **Anti-Repetition Quotas (60s Short):**
  - Waist-up talking-head scenes must stay **`<= 55%`** of total scenes (at least **45%** must be pure prop/diagram/cutaway/physical-gag scenes with no centered talking head).
  - Never place the same `character_id` in more than **2 consecutive scenes**.
  - Never reuse the exact same body sprite more than **3 times** in a single Short.

## 4. Head-on-Neck Rigging Gate
- [ ] **Live `neck_uv` Pinning Only:** Store calibrated `neck_uv: [nx, ny]` directly on each body sprite in `animation_blueprint.json` and pin heads with `attach_to: {"id": "<body_id>", "use_neck_uv": true, "lock_camera": true}`.
- [ ] **Zero Manual `body_h` / Double-Flip Drift:** Never hardcode separate `body_h` math or manually negate `dx` when `flip: true` (the engine handles mirroring and live scale automatically). Verify neck lock on **both** entry (`25%`) and hold (`75%`) frames of every character scene.

## 5. Literal Visual Gags ("Show, Don't Tell") Gate
- [ ] **Ban PowerPoint Talking-Head + Summary-Box Beats:** If a spoken line says *"wider trains to give commuters more room"* or *"two agencies split"*, **physically animate the concept** (a train body stretching wider, two hands tugging a blueprint apart, a saw physically slicing concrete chips off a ledge)—never paste a smiling character in front of a static photo with a white text box repeating the narrator's words.
- [ ] **No Disembodied Props Pasted Over Torsos:** Never float a measuring tape, magnifying glass, or icon directly across a character's chest or face. Props must interact with the actual object they belong to (e.g., tape measure spanning the platform edge and train wall).
- [ ] **Crafted FX Only (Zero MS-Paint Clipart):** Replace generic flat circles/starbursts with tactile, layered motion FX (directional sparks, paper tear, halftone burst, ink arrow, realistic dust/debris) grounded in the scene's lighting.

## 6. Typography, Layout Zones & Face-Protection Gate
- [ ] **Zero Card/Prop-Over-Face Collisions:** Reserve `y: 0.06–0.32` for top cards/badges, `y: 0.34–0.76` for stage action/characters, and `y: 0.78–0.90` for subtitles. `validate_blueprint.py` must pass with **0 face-overlap errors**.
- [ ] **Zero Clipped Text:** Every card (`doc_card`, `calendar_flip`, `price_tag`, `ink_markup`, `vs_split`) must auto-fit font size inside its padded box (`_fit_font` in `motion_cards.py`). Zero truncated letters allowed on any frame.

## 7. Audio Balance & SNR Gate
- [ ] **LUFS-Normalized BGM Before Ducking:** Never apply a blind fixed dB gain to raw music tracks (a hot `-9 LUFS` track at `-17 dB` still sits at `-26 LUFS` and drowns out speech). Normalize BGM to VO RMS first, then duck to **`-21 dB` bed under speech** (`-12 dB` open, `-4.5 dB` vocal pocket at `2.2 kHz`).
- [ ] **Mandatory Audio Stem Verification:** Before delivery, verify:
  - `VO_LUFS - BGM_ducked_LUFS >= 18.0 dB`
  - Final master: **`-14.0 ± 0.5 LUFS`**, True Peak **`<= -1.0 dBTP`**.

## 8. Mandatory 100% Visual QA Gate (Zero Skipped Scenes)
- [ ] **Full-Coverage 2-Frames-Per-Scene Audit:** Extract **two frames per scene** (`25%` and `75%`) across **100% of scenes** (never a partial 16-frame spot-check that skips scenes).
- [ ] **Multi-Check Sign-Off:** Inspect every frame grid directly via `view_file` against Gates 1–6 above AND verify that `25%` vs `75%` frames show genuine kinetic change—not frozen slides. Fix and re-render until **zero** blocking defects remain.
