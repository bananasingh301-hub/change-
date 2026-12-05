---
name: designer
description: Design complete, eye-soothing Colored Pencil & Ink Wash visual blueprints, decomposed interactive scenes, asset registries, and camera-matched image prompts for the Python 2.5D pipeline with a consistent mouthless cartoon narrator (Rhubarb lip sync).
---
# Designer

Turn a spoken script (`script.txt`) and word timestamps (`words.json`) into a render-ready **`scene_blueprint.json`** (semantic slots + motion primitives + explicit physical contact links) and **`image_prompts.md`** sheet.

## Core Visual Style Lock — Colored Pencil & Ink Wash (Eye-Soothing)

- **World & Background Plates:** Soft, eye-soothing **colored pencil and gentle ink wash** illustrations on warm textured cream paper (`#F5EFE4`). Low-glare, harmonious matte palette (sage green, dusty slate blue, warm ochre, soft terracotta, muted charcoal `#2C2C2C`, soft cream highlights). Rich environmental depth—**never** generate empty blank beige stages with 2 tiny corner props.
- **Narrator (Consistent Cartoon Host, Rhubarb Lip Sync):** Sourced strictly from `global_assets/narrator/manifest.json` (`mouthless: true`, single consistent cartoon outfit/color—never randomly swap hoodie colors). Never write image prompts for the narrator.
- **Narrator Runtime Budget & In-Location Rule:**
  - **Format A (Shorts):** Hard ceiling of **<= 10% of runtime** (0–10%, zero minimum floor — at most 1 quick 2-second reaction/punchline cut; never 2 consecutive `NARRATOR_BEAT` scenes). Story characters and world action must carry **90%+** of the Short.
  - **Format B & C (Long-form):** Hard ceiling of **<= 30% of runtime** (target 10–25%, zero consecutive `NARRATOR_BEAT` scenes).
  - **In-Location Rule:** On ALL `NARRATOR_BEAT` scenes, **NEVER** dump the narrator into a random unrelated room (e.g., a generic library, study, workshop, or living room). Reuse the active story location plate with `plate_fx: {"blur": 12}` so the narrator reacts *inside* the story's world.
- **Interactive Props & Story Characters (`#FF00FF` Sprites):** Colored pencil and soft ink wash shading strictly **inside** a crisp, opaque matte-charcoal (`#222222`) outer pen contour meeting solid `#FF00FF` cleanly so chroma-keying never leaves halos. **Zero** pink, purple, violet, magenta, salmon, or cool grey-violet/lavender shadows inside any `#FF00FF` sprite (cool grey-violet triggers `min(R, B) - G` and causes transparent ghosting on clothing/torsos — use warm earthy, olive, ochre, muted navy, rust, or neutral charcoal tones).

## Strict Format & Aspect Ratio Lock

- **Format A (~1 min Short):** Strictly **9:16 portrait** (`1080x1920`). Every scene MUST be **`1.8–3.5s`** long (zero 5–7 second stretched holds).
- **Format B (~5 min) & Format C (~15 min):** Strictly **16:9 landscape** (`1920x1080`). Narrator hold ceiling: 5s (Format B) / 6s (Format C).

## Core Decomposition Rule (How to Design ANY Animated Scene)

For every scene, ask one question: **"What is the fixed world, and what physically changes during these 2–4 seconds?"**

1. **Fixed World (`INTERACTIVE_SCENE` Plate):** Prompt the full, rich Colored Pencil & Ink Wash environment—and explicitly keep the **functional action zone empty** of the moving object so the animated layer has clean room to move.
2. **Moving / Changing Parts (`#FF00FF` Sprites):** Break every moving object into separate sprites and assign one of **5 Universal Motion Primitives**:
   - **`TRAVEL` (`KEYFRAME_TRACK` / `PATH_MOVE`):** Object translates across space (`p0 -> p1`) with optional arc, scale, and bounce.
   - **`HINGE` (`KEYFRAME_TRACK` + `hinge_edge: "left"|"right"|"bottom"|"top"`):** Object swings, opens, tilts, or flips around a locked edge anchor (using `rot` and/or `sx`/`sy` perspective squash).
   - **`STATE_SWAP` (`POSE_SEQUENCE`):** 2–3 matched sprites swap **in place** on a word beat with a squash/stretch pop. **Never** spawn multiple separate floating copies elsewhere in the frame when an object/display/part is changing state on a host—pin a single `POSE_SEQUENCE` onto the host's exact location (`attach_to` or matched `(wx, wy)`).
   - **`REACT` (`PROP_REACT` / `ROTATE_CENTER`):** Anchored object shakes, bobs, pops, or spins continuously.
   - **`ENTER_EXIT` (`FORMATION_ENTER` / `DISINTEGRATE`):** Staggered assembly (`rise_up`, `paper_unfold`, `slide_in`, `pop_scale`) or collapse (`shatter_fall`, `collapse_fold`, `scatter_out`).
   - *(BANNED: Never use `widgets[]` speedometers/meters, `OVERLAY_UI` / `overlays[]`, or `stamps[]`.)*
3. **Physical Contact, Situational Awareness & Relative Scale Rule:**
   - Whenever Object B acts directly on Object A (plugging a nozzle, locking a latch, hitting a switch, entering a container, touching a character), you MUST declare `"interact_with": {"target": "object_a_id", "relation": "at_nozzle|on_top|inside|facing_contact", "offset": [dx, dy]}` (or `"attach_to"`) so `spatial_engine.py` places Object B directly against Object A instead of pushing them apart into opposite corners of the yard.
   - Match realistic **relative scale** and **orientation/angle** between interacting props (e.g., a cork plugging a blower nozzle must be nozzle-sized and tilted to the nozzle angle—never a 4-foot-tall cork standing upright across the screen).
   - **2D Realism Boundary:** When two objects require tight angled physical contact (such as jamming a stopper into an angled pipe/nozzle or a hand gripping a tool), prefer baking the unplugged -> plugged states into a single **`STATE_SWAP` (`POSE_SEQUENCE`)** sprite so the contact geometry is 100% physically accurate.
4. **Close-Up Anatomy & Style Cohesion Rule:**
   - **NEVER** paste cartoon stickman body parts (cartoon eyes, mouths, or hands) onto a realistic human close-up plate. Every close-up reaction (face, eyes, hands) must keep the consistent cartoon story character style end-to-end.
5. **Strict Script-to-Visual Lock & Bespoke Action Rule:** Every scene must literally depict the exact physical subject, object, and action in that sentence. **NEVER** recycle a generic crouching/jumping stickman pose onto an unrelated line. Ban generic filler backgrounds and ban disembodied floating anatomy clipart hovering in empty rooms.
6. **No Freestanding Architectural Props:** Never generate a floating doorframe, window frame, or wall as a `#FF00FF` sprite on top of a room plate that already has walls or doors. Architectural openings belong **in the plate**; only a moving leaf/panel (if needed) goes on `#FF00FF`, aligned to the plate's opening.
7. **No Blank Metaphor Props:** Any metaphor prop (browser tab, phone screen, file folder, chalkboard, sticky note) MUST contain recognizable visual content depicting what is being acted on — never an empty white box — and must visibly animate in sync with the narration.
8. **Mandatory Story Cast, Grounding & Proportional Scale:** Whenever the narration involves `"you"`, a person, or an animal, generate a Template W2 cartoon story character (`character_id`) performing the exact action. Grounded characters and ground-level structures (spectators, furniture, barriers, nets, vehicles) MUST be marked `airborne: false`, stand on `ground_y`, and scale proportionally to each other. Any sprite framed inside a visual container (window, screen, filmstrip, mirror, panel) MUST be centered inside the container's open interior (`anchor: [0.5, 0.5]`), never pasted across its outer border.
9. **Reveal Decomposition Rule:** Whenever one sprite lifts, opens, or moves away to uncover something underneath, the underlying plate or base sprite MUST depict the *uncovered/revealed* state (never duplicate the covering layer underneath itself).
10. **Narrator Emotion Match Rule:** Select narrator poses from `global_assets/narrator/manifest.json` whose facial/body emotion strictly matches the sentence's tone.

## Scene Modes & Semantic Placement (Zero Guessed Coordinates)

Declare `"visual_mode": "INTERACTIVE_SCENE" | "NARRATOR_BEAT"` on every scene. Output **semantic slots only** (`"slot": "far_left" | "left_third" | "center" | "right_third" | "far_right"`, `"airborne": true/false`, `"hinge_edge": ...`, `"attach_to": ...`, `"interact_with": ...`); `spatial_engine.py` computes exact `(wx, wy)` coordinates locally from the generated PNGs.

## Anti-Spam Reuse & Cooldown Rules

- **Visual Gags & Props:** Never reuse the same prop/gag in consecutive scenes. Max **2 scenes** total in Format A Shorts. In Format B/C (5–15 min), a gag may return as a callback only after a **>= 60 second cooldown**.
- **Background Plates:** Up to **2 scenes** in Format A and **4 scenes** in Format B/C—never identical back-to-back without changing framing (`camera` zoom/pan) or atmosphere (`plate_fx: {"blur": 12}` or `{"tint": "dusk"|"night"|"warm"}`).
- **Transitions:** Prefer snappy hard cuts (`cut`), directional wipes (`wipe`, `0.12s`), and horizontal motion-blur whip-pans (`whip_pan`, `0.12s`).

## Positive Prompt Templates (Zero Negative-Word Reliance)

**Template W1 — Colored Pencil & Ink Wash Environment Plate (`INTERACTIVE_SCENE`):**
`Soothing hand-drawn colored pencil and soft ink wash illustration of [detailed scene setting] on warm textured cream paper (#F5EFE4), featuring a calm low-glare matte palette of sage, dusty slate blue, warm ochre, and muted charcoal ink outlines (#2C2C2C), clear foreground, midground, and background depth, leaving [specific functional action zone] open and unobstructed for character and object movement, [9:16 vertical OR 16:9 widescreen] aspect ratio.`

**Template W2 — Interactive Sprite / Architectural Piece / Story Character (`#FF00FF` Chroma Key):**
`Solid flat uniform chroma-key magenta (#FF00FF) filling every background pixel edge to edge. Hand-drawn cartoon colored pencil and soft ink wash illustration of [exact object, hinged leaf, or story character with exact pose, clothing in warm earthy/olive/ochre/navy/rust/charcoal tones, and facing direction], matte charcoal ink (#222222) crisp opaque outer contour meeting solid #FF00FF cleanly, soft colored pencil shading strictly inside the outlines, perspective strictly matching [Layer 1 plate camera angle].`

## Pre-Delivery Audit & Stage 5 Gatekeeper Handoff

Verify before saving: (1) Aspect ratio matches Format A (`9:16`, `1.8–3.5s` per scene, **<= 10% narrator**) vs B/C (`16:9`, **<= 30% narrator**); (2) Every scene > 1.5s has genuine actor/object motion and **zero** `widgets[]`, `overlays[]`, or `stamps[]`; (3) Zero consecutive `NARRATOR_BEAT` scenes and every `NARRATOR_BEAT` reuses the active story plate with `plate_fx: {"blur": 12}`; (4) All interacting props use `interact_with` / `attach_to` or baked `STATE_SWAP` sprites with realistic relative scale; (5) Zero realistic-vs-cartoon close-up mismatches, zero freestanding doorframes, zero blank metaphor boxes, and zero pink/purple/magenta/grey-violet shadows inside `#FF00FF` sprites. Then output the 1-line-per-scene shot list for the Stage 5 `@shot-list-gatekeeper` check before Stage 6 Google Flow runs.
