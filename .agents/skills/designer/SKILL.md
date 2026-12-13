---
name: designer
description: Design complete Mixed-Media Kinetic Collage visual blueprints with full-body articulated characters, animatable-by-design props (cars, ships with propellers/smoke, splittable objects), real camera-angle shifts, cohesive 0-3s kinetic beats, living cv2.remap plates, strict reuse caps, and <=1 text box.
---
# Designer

Turn `script.txt` and `words.json` into a render-ready `scene_blueprint.json` and `prompts.json`, strictly obeying `GEMINI.md`, `honey_badger_brand/SCENE_DIRECTOR_CHECKLIST.md`, and `honey_badger_brand/style_lock.md`.

## Core Visual Style Lock
- **Layer 0 — Paper-Textured Editorial World Plates (`AI use: No`):** Visibly paper-textured editorial collage plates (halftone/cutout grain — NEVER photorealistic) framed with **explicit camera angles** (`wide`, `low_angle`, `high_angle`, `over_the_shoulder`, `side_profile`, `close_up`, `macro`) and oversized headroom (`1.3x–1.5x`) for virtual handheld camera movement and `living_plate` (`cv2.remap`) wind/water ripples.
- **Layer 1 — Full-Body Headless Characters & Animatable-By-Design Props (`#FF00FF`):**
  - **Custom Expressive Poses + Prop-For-Everything (NO recycled stiff hands-on-hips cutouts):** The main character can be *anything* — prompt **distinct full-body headless action poses** matched to each beat (never reuse the same body pose back-to-back or 1 scene apart; use separate `#FF00FF` arm/hand props or `POSE_SEQUENCE` sheets for hand gestures) AND generate a **dedicated `#FF00FF` prop for EVERY concrete object/action mentioned in the narration**. Keep `frontal_run` strictly for symmetric front-facing poses; use `POSE_SEQUENCE` for side/diagonal runs.
  - **Animatable-By-Design Props:** Prompt every prop/vehicle so its moving parts can be animated cleanly (cars with unobstructed side-profile wheels, ships with visible hull/propeller/funnel for rocking + multi-octave `smoke_plume`, doors/flags/objects cleanly isolated for `split_fracture` or `recoil_blast`).
- **Layer 2 — Locked `2x2`/`3x2` Chin-Up 2D Head Sheets (`#FF00FF`) + Real Living Motion:** ONE head sheet per character, strictly chin-up (zero collars/scarves), always placed on `layer: 2` (in front of collar), auto-scaled from `neck_anchors.json` (`head_w / shoulder_w = 0.36–0.48`, hard ERROR `> 0.62`), pinned via `use_neck_uv: true`, `lock_camera: true`, with active head tilt/nod, `2.1s` blink cadence, and `POSE_SEQUENCE` expression/mouth swaps on `speaking: true` lines.
- **Layer 3 — Foreground Occluders (`#FF00FF`):** Desks, counters, railings, bars, and walls composited in front of Layer 1/2.
- **Universal Zero-Stickman Ban:** ALL formats (A, B, C) use `0` stickman narrator scenes.

## Pacing, Real Camera Angles, Reuse Caps & Readability
- **Clean `0:00–0:03` Hook Pacing:** Hold **1 cohesive camera setup** (up to `1.5–2.0s`, clean Frame 0) while firing **real physical action / camera punch / split-fracture / impact beats every `0.25–0.50s` inside the shot** — do NOT flash 6 different background plates in 3 seconds.
- **Real Camera Angle Changes (`<= 3.0s`):** Switch actual perspective (`wide` -> `low_angle` -> `close_up` -> `over_the_shoulder` -> `high_angle`) or `>= 0.35x` shot-scale cuts rather than fake `0.12x` zooms on the same flat eye-level plate.
- **Strict Reuse Caps:** Max **1** `hero_plate: true` (max 2 uses total in Format A); max **2–3** uses for `hero_prop: true`; never repeat identical body cutouts `> 2` consecutive scenes; never repeat filler props.
- **Collision-Free Framing & Readable FX:** Keep moving prop paths clear of character heads (`<= 35%` overlap) and cap heavy full-screen FX (`speed_lines`, `earthquake`, `paparazzi_flash`) to `<= 45%` of scenes (`<= 2` per scene). Keep `cards[]` to `<= 1` per Short.

## Positive Prompt Templates (Full-Body, Animatable & Chroma-Safe)
- **W1 (Plate):** `Visibly paper-textured editorial magazine collage backdrop of [setting, era, lighting] shot from a [wide / low-angle / high-angle / over-the-shoulder / macro] camera perspective, subtle halftone print grain (stylized editorial collage, never raw photorealism), clean unobstructed foreground action zone, [9:16 OR 16:9].`
- **W2A (Full-Body Character):** `Solid flat uniform chroma-key magenta (#FF00FF) edge to edge. Crisp editorial paper-textured cutout of a FULL-BODY head-to-toe headless human figure wearing [outfit], clean flat horizontal collar cutoff with ZERO head and ZERO bare neck stump, full legs and shoes clearly visible and separated for limb animation, [exact action pose], sharp clean silhouette meeting #FF00FF cleanly, zero pink/violet colors inside art.`
- **W2A-Prop (Animatable Prop/Vehicle):** `Solid flat uniform chroma-key magenta (#FF00FF) edge to edge. Crisp editorial paper-textured cutout of [isolated vehicle/ship/prop with clear moving parts like wheels, propeller, funnel, or splittable body], sharp clean silhouette meeting #FF00FF cleanly, zero pink/violet colors inside art, no text.`
- **W2B (Head Sheet):** `Solid flat uniform chroma-key magenta (#FF00FF) edge to edge. Clean evenly spaced [2x2 OR 3x2] grid of isolated 2D flat-vector cartoon caricature heads of the EXACT SAME [character], strictly chin-up with zero neck/collar/clothing, bold #000000 ink outline, consistent head size. Expressions: [1..4/6].`
