# Anti-Slop Checkpoint & CuriousMotions Quality Gate

> **Purpose:** Permanent, topic-agnostic pre-flight and post-render verification checklist for every Mixed-Media Kinetic Collage Short (`45-60s`). Every rule below comes from a real production failure—run this checkpoint **before asset generation (Stage 5)** and **before final delivery (Stage 10)** so no future video ever repeats these defects. Pair with [`SCENE_DIRECTOR_CHECKLIST.md`](./SCENE_DIRECTOR_CHECKLIST.md) for ground-up scene direction and the mandatory Pre-Drive Mute-Test Audit.

---

## 1. World Geometry & 2D Consistency Gate
- [ ] **No 2D-Across-Z-Axis Crossing:** Never slide a flat 2D orthographic side-view sprite (train, car, ship, person) horizontally across a 1-point Z-axis vanishing-point track/road photo.
  - *Rule:* Pair moving side-view sprites strictly with **flat 2D orthographic / side-elevation plates** (`projection: "flat_2d_side"`). Use Z-axis plates (`projection: "z_perspective"`) only for front-facing approach/recede scale motion or static architectural establishing shots.
- [ ] **Unified Tactile Visual Language:** Do not randomly alternate between hyper-real 3D AI stock photos, flat MS-Paint solid slides, and thick-outlined cartoons without bridging texture/lighting. Apply consistent editorial collage treatment (subtle paper/film grain, grounded contact/drop shadows, directional rim lighting, and cohesive color grading).

## 2. CuriousMotions Camera Craft, Frame-0 Action & Shot-Scale Grammar Gate
- [ ] **Frame-0 Mid-Action & `<= 3.0s` First-Cut Gate (HARD BLOCKER):** `s01` MUST be **`<= 3.0s`**, open **already mid-action at `t = 0.0s`** (hero actor and absurd prop already on frame and moving within `0.0–0.15s` — zero empty-plate wait, zero slide-in delay, zero solo stickman narrator intro), and hard-cut to `s02` before `3.0s`.
- [ ] **Dynamic Opening / Macro-to-Wide & Speaking Zoom-Ins:** Deliberately vary shot scale across adjacent scenes—zoom in tight when a character speaks, schemes, or reacts (`1.00 -> 1.25–1.40` or closer framing), zoom out from a tight person/object/doorway (`1.50–1.58 -> 1.00`) to reveal the full shop, crowd, or chaos, and mix in macro detail inserts and wide multi-person scenes. Never stamp every character at the exact same bottom-center `0.42` size.
- [ ] **No Static Slideshow Drift:** Camera drift alone (`1.00 → 1.06`) never counts as storytelling motion. Every 1.2–2.0s must feature either a physical prop/character action, a meaningful reframe/zoom-out reveal, or a literal visual gag.

## 3. Character Framing, Proportions & Anti-Repetition Gate
- [ ] **Calibrated Head-to-Body Proportions & Scale Cap (`<= 52%` Vertical Height):** Waist-up photo bodies use `world_h: 0.36–0.44` (with wide group shots scaled down to `0.24–0.34` and tight speaking reaction shots zoomed in). Never apply one blind `world_h` to all heads—calibrate each character's `head_w / shoulder_w` ratio (`0.36–0.44`) visually on a test composite so broad-shouldered bodies never look pin-headed and slim bodies never look bobble-headed.
- [ ] **Real-World Photographic Bodies & Grounded Lighting:** Bodies must look like real, natural editorial photography (varied real-world clothing, expressive hands/postures, natural fabric folds, grounded directional lighting and soft cutout drop shadows via `render.py`) — **never** stiff AI studio stock-photo mannequins in identical black suits pasted flat onto bright backgrounds.
- [ ] **Anti-Repetition Quotas (60s Short):**
  - Waist-up talking-head scenes must stay **`<= 55%`** of total scenes (at least **45%** must be pure prop/diagram/cutaway/physical-gag scenes with no centered talking head).
  - Never place the same `character_id` in more than **2 consecutive scenes**.
  - Never reuse the exact same body sprite more than **3 times**, never reuse the same hero prop more than **2 times**, and never repeat the same gag mechanic (e.g., `stack_pile`, map flyover, centered desk shot) within **4 scenes**.

## 4. Head-on-Neck Rigging Gate
- [ ] **Live `neck_uv` Pinning Only:** Store calibrated `neck_uv: [nx, ny]` directly on each body sprite in `animation_blueprint.json` and pin heads with `attach_to: {"id": "<body_id>", "use_neck_uv": true, "lock_camera": true}`.
- [ ] **Zero Manual `body_h` / Double-Flip Drift:** Never hardcode separate `body_h` math or manually negate `dx` when `flip: true` (the engine handles mirroring and live scale automatically). Verify neck lock on **both** entry (`25%`) and hold (`75%`) frames of every character scene.

## 5. Literal Visual Gags, Plurality & Spatial Logic ("Show, Don't Tell") Gate
- [ ] **Literal Noun & Plurality Lock:** Every scene must be built from the ground up from its spoken line. If the line says *"team"*, *"executives"*, *"crowd"*, or *"shoppers"*, populate the scene with **multiple people** (never 1 person in front of empty chairs or 1 jogger pretending to be a crowd). If it says *"court"*, show a judge, bench, and opposing sides. If it says *"newspaper ads"*, show a zoomed-in printed newspaper classifieds page—not a blank prop with a generic floating white card.
- [ ] **Destination-Aware Motion & Continuity:** People and objects must move *into/toward* their real destination (e.g., rushing *into* store doors, not sliding horizontally past them). Never place an object in a character's hands before the story says they acquired it.
- [ ] **Ban PowerPoint Talking-Head + Summary-Box Beats:** Physically animate the concept (e.g., vacuum sucking up HQ, train stretching wider, hands tearing a contract) rather than pasting a smiling character in front of a blurred photo with a white summary box.
- [ ] **No Disembodied Props or Camouflaged Focal Elements:** Props must interact with real hands/surfaces (never floating over torsos or raining onto foreheads), and focal props (planes on maps, products on belts) must have high contrast and clear pins/route lines so they are instantly readable on a phone screen.
- [ ] **Crafted FX Only (Zero MS-Paint Clipart):** Replace generic flat circles/starbursts with tactile, layered motion FX (directional sparks, paper tear, halftone burst, ink arrow, realistic dust/debris) grounded in the scene's lighting.

## 6. Typography, Layout Zones & Face-Protection Gate
- [ ] **Zero Card/Prop-Over-Face Collisions:** Reserve `y: 0.06–0.32` for top cards/badges, `y: 0.34–0.76` for stage action/characters, and `y: 0.78–0.90` for subtitles. `validate_blueprint.py` must pass with **0 face-overlap errors**.
- [ ] **Zero Clipped Text & Forced Subtitle Sync:** Every card (`doc_card`, `calendar_flip`, `price_tag`, `ink_markup`, `vs_split`) must auto-fit font size inside its padded box (`_fit_font` in `motion_cards.py`) with zero colliding overlays. Subtitles must be aligned tightly to each scene's spoken line so adjacent-scene words never bleed across cuts.

## 7. Audio Balance, Frame-0 Punch & Hard End-Tail Gate
- [ ] **Frame-0 Audio Punch & Hard Outro Tail Cap (`<= 0.25s`):** Format A BGM starts at full ducked energy immediately (`in_fade <= 0.05s`, banning slow `0.5–1.0s` fade-ins) with a crisp opening SFX hit in `0.0–0.2s`. Cut the final mix cleanly within **`0.20–0.25s` of the last spoken word** (`total_duration - last_word_end <= 0.30s`)—banning 1–2s trailing silence/BGM tails that bleed AVD.
- [ ] **LUFS-Normalized BGM Before Ducking:** Never apply a blind fixed dB gain to raw music tracks (a hot `-9 LUFS` track at `-17 dB` still sits at `-26 LUFS` and drowns out speech). Normalize BGM to VO RMS first, then duck to **`-21 dB` bed under speech** (`-12 dB` open, `-4.5 dB` vocal pocket at `2.2 kHz`).
- [ ] **Mandatory Audio Stem Verification:** Before delivery, verify:
  - `VO_LUFS - BGM_ducked_LUFS >= 18.0 dB`
  - Final master: **`-14.0 ± 0.5 LUFS`**, True Peak **`<= -1.0 dBTP`**.

## 8. Mandatory 100% Pre-Drive Mute-Test Visual QA Gate (Zero Skipped Scenes)
- [ ] **Full-Coverage 2-Frames-Per-Scene Audit:** Extract **two frames per scene** (`25%` and `75%`) across **100% of scenes** (never a partial spot-check) paired with each scene's exact spoken line.
- [ ] **Pre-Drive Critic Sign-Off (HARD BLOCKER before Google Drive upload):** Run the 6-point Mute-Test Director Audit in [`SCENE_DIRECTOR_CHECKLIST.md`](./SCENE_DIRECTOR_CHECKLIST.md) via `view_file`—checking Frame-0 Action & Mute Comprehension, Head/Body Proportions, Shot-Scale & Zoom Variety, Spatial Logic, Zero Lazy Repetition & `<= 0.25s` Snap-Cut End, and Subtitle Sync—in addition to Gates 1–7 above. Redesign, fix, and re-render until **zero** blocking defects remain before uploading to `Video_Pipeline/outbox/`.
