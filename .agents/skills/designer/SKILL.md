---
name: designer
description: Design complete Mixed-Media Comic Collage visual blueprints (crisp realistic photographic background plates, real photographic body/prop cutouts, and 2D expressive cartoon caricature heads), 1.5-second micro-beat storyboards, asset registries, and camera-matched image prompts for the Python 2.5D pipeline.
---
# Designer

Turn a spoken script (`script.txt`) and word timestamps (`words.json`) into a render-ready **`scene_blueprint.json`** (semantic slots + motion primitives + explicit physical contact/head-rig links) and **`image_prompts.md`** sheet.

## Core Visual Style Lock — Mixed-Media Comic Collage

- **World & Background Plates (Layer 0):** Crisp, realistic high-resolution photographs or detailed environmental renders matching the exact real-world setting. High visual contrast, realistic natural lighting, authentic depth, and subtle depth-of-field blur (`plate_fx: {"blur": 8..12}`) when foreground subjects take focus. **NEVER** generate watercolor washes, colored-pencil pastel art, or plain cream-paper backgrounds.
- **Main Story Cast (Layer 1 Photo Bodies + Layer 2 Expressive 2D Heads):**
  - **Layer 1 (`#FF00FF` Photo Cutouts):** Real photographic cutouts of human bodies (neck down) in context-accurate clothing, real human hands gripping/operating real props, and authentic photographic physical objects.
  - **Layer 2 (`#FF00FF` 2D Cartoon Heads):** 2D expressive cartoon caricature heads/faces with bold `#111111` black ink outlines and flat cell-shading, mounted onto photographic necks via `attach_to` and swapped in place via `POSE_SEQUENCE` for exaggerated reactions (jaw drop, sweat beads, bug eyes, smirk, panic, crying, chewing).
  - **Main Character Rule:** The main story protagonist and cast are **ALWAYS** photographic bodies paired with 2D expressive cartoon heads.
- **Narrator (Classic Stickman Host Only, Rhubarb Lip Sync):**
  - Sourced strictly from `global_assets/narrator/manifest.json` (`mouthless: true`). Never write image prompts for the narrator.
  - **Narrator Runtime Budget & Boundary:**
    - **Format A (Shorts):** Hard ceiling of **<= 10% of runtime** (0–10%, at most 1 quick reaction/closer cut; never 2 consecutive `NARRATOR_BEAT` scenes). The stickman is strictly an occasional commentator — NEVER the main story character.
    - **Format B & C (Long-form):** Hard ceiling of **<= 30% of runtime** (target 10–25%, zero consecutive `NARRATOR_BEAT` scenes).
    - **In-Location Rule:** On ALL `NARRATOR_BEAT` scenes, reuse the active story location plate with `plate_fx: {"blur": 12}` so the narrator reacts inside the story's world (never dump into a random unrelated room).
- **Chroma Safety (`#FF00FF`):** Zero pink, purple, violet, magenta, salmon, or cool grey-violet/lavender shadows inside any `#FF00FF` sprite (`min(R, B) - G` keying safety).

## Strict Format, Aspect Ratio & 1.5-Second Pacing Lock

- **Format A (Short-Form, `9:16` portrait, `1080x1920`):**
  - **HARD 1.5-SECOND RULE:** Every scene MUST last between **0.8s and 2.0s** (target **1.2s–1.5s**). NEVER hold a scene longer than **2.0s**.
  - Whenever a spoken sentence takes 3–5 seconds, decompose it into 2–3 sequential visual micro-beats:
    1. *Beat A (0.8–1.2s):* Macro prop or real-hand physical action.
    2. *Beat B (1.0–1.5s):* Character reaction (photo body + 2D cartoon head swap + camera punch-in).
    3. *Beat C (1.0–1.5s):* Consequence, document detail, or location shift.
- **Format B & C (Mid/Long-Form, `16:9` landscape, `1920x1080`):** Cut or reframe every **2.0s–4.0s**.

## Universal Scene Decomposition Rules

For every scene, ask: **"What real-world location is this, and what exact physical action or comic reaction happens in these 1–2 seconds?"**

1. **Fixed World (`INTERACTIVE_SCENE` Plate):** Prompt the crisp, realistic environmental photograph (Template W1) with the center/foreground action zone unobstructed for Layer 1/2 cutouts.
2. **Moving / Changing Parts (`#FF00FF` Sprites):** Break every moving body, hand, prop, and 2D cartoon head into separate sprites using the **5 Universal Motion Primitives**:
   - **`TRAVEL` (`KEYFRAME_TRACK` / `PATH_MOVE`):** Object/character translates across space with `ease_out_back` or `ease_out_cubic`.
   - **`HINGE` (`KEYFRAME_TRACK` + `hinge_edge`):** Object swings, tilts, or flips around a locked edge anchor.
   - **`STATE_SWAP` (`POSE_SEQUENCE`):** 2–3 matched 2D cartoon heads or prop states swap **in place** on a word beat with a crisp squash/stretch pop. Pin onto the host via `attach_to` — never spawn duplicate floating copies.
   - **`REACT` (`PROP_REACT` / `ROTATE_CENTER`):** Anchored object shakes, bobs, pops, or spins.
   - **`ENTER_EXIT` (`FORMATION_ENTER` / `DISINTEGRATE`):** Staggered entry (`rise_up` grounded-only, `slide_in`, `pop_scale`, `drop_in`) or collapse.
   - **PERMANENTLY BANNED:** NEVER use `widgets[]`, `overlays[]`, `stamps[]`, `enter: "slam"`, or `doc_card` stamp annotations. Graphic rubber stamps look bad and are strictly prohibited.
3. **Physical Contact & Head-to-Neck Rigging:**
   - Pin every Layer 2 cartoon head to its Layer 1 photographic body using `attach_to: {"id": "<body_actor_id>", "offset": [0.0, -0.22]}` (calibrated to the neck anchor).
   - For interacting props (hand + item, key + lock, tool + surface), declare `interact_with: {"target": "...", "relation": "at_nozzle|on_top|inside|facing_contact", "offset": [dx, dy]}` or bake tight physical contact into a single `STATE_SWAP` sprite.
4. **Strict Script-to-Visual Lock & Environmental Coherence:** Every scene must literally depict the exact setting, object, and action in that clause. Never drop characters into unrelated random locations, never use blank empty metaphor boxes, and never add freestanding doorframe/wall sprites over rooms that already have walls.
5. **Narrator Emotion Match:** On `NARRATOR_BEAT` cuts, match the stickman narrator pose strictly to the line's tone.

## Scene Modes & Semantic Placement (Zero Guessed Coordinates)

Declare `"visual_mode": "INTERACTIVE_SCENE" | "NARRATOR_BEAT"` on every scene. Output **semantic slots only** (`"slot": "far_left" | "left_third" | "center" | "right_third" | "far_right"`, `"airborne": true/false`, `"hinge_edge"`, `"attach_to"`, `"interact_with"`); `spatial_engine.py` computes exact `(wx, wy)` coordinates locally.

## Anti-Spam Reuse & Cooldown Rules

- **Visual Gags & Props:** Never reuse the same prop/gag in consecutive scenes (unless continuing a direct multi-shot micro-beat of the same action). Max **2 scenes** total in Format A Shorts; `>= 60s` callback cooldown in Format B/C.
- **Background Plates:** Up to **2 scenes** in Format A and **4 scenes** in Format B/C — never identical back-to-back without changing framing (`camera` zoom/pan) or atmosphere (`plate_fx`).
- **Transitions:** Prefer snappy hard cuts (`cut`), directional wipes (`wipe`, `0.12s`), and horizontal whip-pans (`whip_pan`, `0.12s`).

## Positive Prompt Templates (Mixed-Media Comic Collage)

**Template W1 — Realistic Environmental Background Plate (Layer 0):**
`Crisp, realistic high-resolution photograph of [exact real-world setting and lighting mood], authentic environmental textures, realistic depth of field with natural subtle background blur, clean unobstructed foreground and midground action zone for character and prop placement, [9:16 vertical OR 16:9 widescreen] aspect ratio.`

**Template W2A — Real Photographic Body / Hand / Prop Cutout (`#FF00FF` Chroma Key, Layer 1):**
`Solid flat uniform chroma-key magenta (#FF00FF) filling every background pixel edge to edge. Crisp realistic photographic studio cutout of [human body from neck down in exact context-accurate outfit and pose OR real human hands holding exact real physical prop OR exact realistic physical object], sharp clean outer silhouette meeting solid #FF00FF cleanly with zero pink or violet reflections, lighting and camera perspective strictly matching [Layer 0 plate camera angle].`

**Template W2B — 2D Expressive Cartoon Caricature Head (`#FF00FF` Chroma Key, Layer 2):**
`Solid flat uniform chroma-key magenta (#FF00FF) filling every background pixel edge to edge. 2D expressive cartoon caricature head of [character archetype] showing [exact exaggerated facial expression: jaw dropped open, wide panicked eyes with comic sweat droplets, smug grin, shouting, crying, etc.], bold crisp opaque black ink outer outline (#111111) meeting solid #FF00FF cleanly, flat cell-shaded coloring with zero pink, purple, or magenta tones inside the art.`

## Pre-Delivery Audit & Stage 5 Gatekeeper Handoff

Verify before saving:
1. Format A (`9:16`) scenes are strictly **0.8s–2.0s** each with **<= 10% stickman narrator**; Format B/C (`16:9`) has **<= 30% narrator**.
2. Main story characters use Layer 1 photographic bodies (Template W2A) + Layer 2 expressive 2D cartoon heads (Template W2B) pinned via `attach_to` — stickman is strictly narrator-only.
3. All background plates use realistic photography/environmental renders (Template W1) — zero watercolor/cream-paper plates.
4. Zero `widgets[]`, `overlays[]`, `stamps[]`, `enter: "slam"`, or `doc_card` stamp annotations.
5. Zero consecutive `NARRATOR_BEAT` scenes, all interacting props use `interact_with` / `attach_to`, and zero pink/purple/magenta inside `#FF00FF` sprites.

Then output the 1-line-per-scene shot list for the Stage 5 `@shot-list-gatekeeper` check before Stage 6 Google Flow runs.
