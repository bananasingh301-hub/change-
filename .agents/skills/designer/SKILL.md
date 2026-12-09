---
name: designer
description: Design complete Mixed-Media Kinetic Collage visual blueprints (realistic photo plates + solid studio backdrops, waist-up acting photo bodies, locked 2x2/3x2 flat-vector 2D cartoon head expression sheets, Layer 3 foreground occluders, real kinetic moving vehicles/props/characters, procedural UI screens, and controlled stickman narrator scenes) and camera-matched image prompts for the Python 2.5D pipeline.
---
# Designer

Turn a spoken script (`script.txt`) and word timestamps (`words.json`) into a render-ready **`scene_blueprint.json`** and **`image_prompts.md`** sheet.

## Core Visual Style Lock — Mixed-Media Kinetic Collage

- **Layer 0 — World Plates & Studio Backdrops:**
  - Crisp, realistic high-resolution photographs or detailed environmental renders matching the exact real-world setting (`Template W1`), with subtle depth-of-field blur (`plate_fx: {"blur": 8..12}`) when foreground characters take focus.
  - **Solid Studio Backdrops:** For reaction punchlines, comparisons, or clean data beats, use `"plate": {"solid": "#C2185B"}` (deep magenta, cobalt blue `#1565C0`, burnt orange `#D84315`, emerald `#1B5E20`, charcoal `#212121`) — no wasted Flow generation.
  - **BANNED:** Watercolor washes, colored-pencil pastel picture-book art, plain cream paper, or random unrelated locations.
- **Layer 1 — Waist-Up / Thigh-Up Acting Photo Bodies & Movable Vehicles/Props (`Template W2A`):**
  - Story characters are real photographic cutouts framed **waist-up or thigh-up (`framing: "waist_up" | "thigh_up"`, `65%–85%` of screen height, anchored cleanly at bottom edge `wy = 1.02`)** — NEVER tiny full-body paper dolls standing at attention with arms glued to their sides (use `full_body` ONLY when a shot explicitly requires walking, lying down, or wide-shot scale).
  - Bodies MUST perform specific physical gestures (holding a box/cup/phone, shrugging palms up, arms crossed, hands on cheeks, pointing, seated at a table, leaning forward) with a clean headless neck/collar cutoff.
  - Moving vehicles/objects (planes, cars, trucks, ships, trains, doors, shutters, rolling items) are prompted cleanly in side/3-quarter profile so they physically animate across the screen!
- **Layer 2 — Locked Flat-Vector 2D Cartoon Head PNG Sheets (`Template W2B`) + `comic_fx`:**
  - **ONE EXPRESSION SHEET PER CHARACTER (MANDATORY):** NEVER prompt separate standalone Flow images for each facial expression of the same character (that causes 5 different faces/styles). Prompt ONE **`2x2` (4 expressions) or `3x2` (6 expressions) grid sheet** per recurring character on solid `#FF00FF` so face shape, hair, skin color, and uniform `#000000` black outline stay 100% identical! `asset_qc.py slice-grid` slices and width-normalizes every cell automatically.
  - **STRICTLY CHIN-UP ONLY:** Zero scarves, collars, ties, or shoulders inside any head PNG.
  - Mount heads onto Layer 1 photo bodies via `attach_to` (auto-calibrated to collar center by `asset_qc.py detect-neck`) and swap expressions in place via `POSE_SEQUENCE`. Pair with animated `comic_fx` (`sweat_drops`, `cry_streams`, `angry_steam`, `floating_hearts`, `stars_above`, `question_mark`).
- **Layer 3 — Foreground Occluders (`Template W2C`):**
  - Whenever a character sits at a table/desk, works behind a counter/monitor, peeks through a window, or stands behind bars/doors, place the foreground table/counter/monitor/bars/doorframe on **`layer: 3`** so it physically occludes the character's lower body.
- **Classic Stickman Narrator (Strict Channel-Differentiator Quota):**
  - Sourced strictly from `global_assets/narrator/manifest.json` (`mouthless: true`, Rhubarb Lip Sync). Never write image prompts for the narrator and NEVER put narrator sprites in `scenes[].actors[]`.
  - **Exact Scene Count Quota (Never Consecutive):**
    - **Format A (Shorts, `9:16`):** **0 to 2 scenes** total (`0` for pure `@curiousmotionz` story flow; `1–2` when using Honey Badger narrator beats).
    - **Format B (Mid-Form, `16:9`):** Strictly **3 scenes** total in the entire video.
    - **Format C (Long-Form, `16:9`):** Strictly **5 to 6 scenes** total in the entire video.
  - Always reuse the active story plate with `plate_fx: {"blur": 12}`.

## Anti-Slop Kinetic Motion Mandate (CRITICAL)

**Never design a static face-swap slideshow.** Before finalizing every scene, ask: **"What physically moves across the frame in this shot?"**
1. **Vehicles & Travel MUST Move:** If a plane flies in, animate it left-to-right across the sky/map (`PATH_MOVE` + `orient_to_path: true` + `trail`). If a car/truck/van drives, animate it across the road (`PATH_MOVE`) with spinning `ROTATE_CENTER` wheels attached via `parent`.
2. **Characters & Hands MUST Move:** Use `STEP_WALK` for walking, `KEYFRAME_TRACK` (`ease_out_back`) for leaning/sliding/popping in, and animated hand/prop cutouts for pouring, typing, knocking, handing items over, or dialing.
3. **Environment & Props MUST Move:** Doors and shutters swing (`HINGE`), items drop/stack (`stack_pile`), bills/confetti/icons rain or burst (`particle_rain`), maps pan and pins pop, counters tick (`flip_counter`).
4. **Micro-Beat Velocity (Replaces Choppy Static Cuts):**
   - **Format A (`9:16`):** Scenes run **1.2s to 3.5s** with a fresh visual micro-beat (trajectory motion, prop action, head swap, `comic_fx`, UI update, or camera punch-in) firing **at least every 1.2s** (zero static holds > 1.2s).
   - **Format B/C (`16:9`):** Scenes run **2.0s to 4.5s** with continuous motion/micro-beats every <= 1.8s.

5. **1–2 Signature Custom Hero Gags per Video:** Identify 1–2 iconic 2–3s visual punchlines (e.g., lifting a cloche/cup off molded jello, a disembodied POV hand snatching a license or turf square, sliding glass doors opening, or two title words colliding) and flag them for `custom_fx.py` or `clip_rect` masking. Also use real B&W archival photos (with slow Ken Burns zoom) for historical beats when authentic.

## Hard Bans

- **ZERO AI-Generated Text Props:** Never prompt Google Flow to draw boarding passes, ID cards, receipts, phone screens, calendars, or readable signs. Declare procedural `cards[]` (`doc_card`, `phone_ui`, `calendar_grid`, `flip_counter`, `vs_split`) so text is 100% accurate and crisp.
- **ZERO Floating Clipart Metaphors:** Never float disembodied coffins, wine corks, thermometers, or magnifying glasses in empty space.
- **ZERO Legacy Banner/Overlay Slop:** No top-level `stamps[]`, `overlays[]`, `widgets[]`, or `enter: "slam"` (use story-native `cards[]` like `ink_markup` and `price_tag` instead).
- **Chroma Safety (`#FF00FF`):** Zero pink, purple, violet, magenta, salmon, or cool grey-violet shadows inside any `#FF00FF` sprite.

## Positive Prompt Templates (Zero Negative-Word Reliance)

**Template W1 — Realistic Environmental Plate (Layer 0):**
`Crisp, realistic high-resolution photograph of [exact real-world setting and lighting], authentic textures, realistic depth of field with natural subtle background blur, clean unobstructed foreground and midground action zone, [9:16 vertical OR 16:9 widescreen] aspect ratio.`

**Template W2A — Waist-Up Acting Photo Body / Movable Vehicle / Real Prop (`#FF00FF`, Layer 1):**
`Solid flat uniform chroma-key magenta (#FF00FF) filling every background pixel edge to edge. Crisp realistic photographic studio cutout of [waist-up human body from collar down with no head, wearing exact context-accurate outfit and performing exact gesture (e.g., holding box / shrugging / arms crossed / pointing) OR crisp side-profile realistic vehicle/plane/car OR exact real physical object], sharp clean outer silhouette meeting solid #FF00FF cleanly, lighting and camera angle matching [Layer 0 plate].`

**Template W2B — Locked Flat-Vector 2D Cartoon Head Expression Sheet (`#FF00FF`, Layer 2 — ONE per Character):**
`Solid flat uniform chroma-key magenta (#FF00FF) filling every background pixel edge to edge. Clean evenly spaced [2x2 OR 3x2] grid of [4 OR 6] isolated 2D flat-vector cartoon caricature heads of the EXACT SAME [character description: age, hair style, hair color, skin tone], strictly chin-up floating heads with zero neck, zero collar, zero scarf, and zero clothing. Uniform bold crisp black ink outline (#000000), flat unshaded cel-shaded skin color, simple white oval eyes with black dot pupils, consistent head size across all cells. Expressions left-to-right, top-to-bottom: [1: neutral, 2: wide-eyed shocked jaw drop, 3: angry furrowed brows, 4: happy relieved smile, ...]. Zero grid borders, zero text labels, zero pink or violet colors inside the art.`

**Template W2C — Foreground Occluder Cutout (`#FF00FF`, Layer 3):**
`Solid flat uniform chroma-key magenta (#FF00FF) filling every background pixel edge to edge. Crisp realistic photographic cutout of [wooden desk top / kitchen counter / computer monitor back / restaurant counter / prison bars / open doorway frame] viewed straight-on from the foreground to sit cleanly across the lower or outer frame edge, sharp opaque silhouette meeting solid #FF00FF cleanly.`

## Pre-Delivery Audit & Stage 5 Gatekeeper Handoff

Verify before saving:
1. Every recurring character has ONE `2x2`/`3x2` Template W2B Head Expression Sheet (never mismatched standalone heads) with strictly chin-up art.
2. Main characters use waist-up/thigh-up acting photo bodies (`Template W2A`), with `layer: 3` occluders wherever desks/counters/bars/windows appear.
3. Stickman narrator count is **0–2 scenes (Format A)**, **3 scenes (Format B)**, or **5–6 scenes (Format C)**, never consecutive, always over blurred active plate.
4. Every moving vehicle, plane, car, prop, or character has explicit physical trajectory/action motion (zero static face-swap slop), and Format A scenes stay within `1.2s–3.5s` with a micro-beat every `<= 1.2s`.
5. Zero Flow-generated readable text props, zero floating clipart metaphors, and zero legacy `stamps[]`/`overlays[]`/`widgets[]` banners.

Output the 1-line-per-scene shot list (`sXX | 0:00-0:02 | Spoken Line | Plate | Layer 1-3 Actors, Rig & Kinetic Motion`) for the Stage 5 `@shot-list-gatekeeper` check before Stage 6 Google Flow runs.
