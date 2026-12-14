---
name: designer
description: Prompt templates and scene-blueprint staging for photorealistic DSLR worlds (with X_LATERAL / Z_PERSPECTIVE motion axis), auto character-focused DoF blur, 16-state eye/mouth expression sheets, reference-chained 3x3/4x3 human sprite sheets, and a strict 0-2 focal prop cap. Defers all numeric/pacing rules to GEMINI.md.
---
# Designer (Prompt Templates & Staging)

Turns `script.txt` and `words.json` into `scene_blueprint.json` and `prompts.json`, obeying `GEMINI.md` (Single Source of Truth).

## Staging Rules (Quick Summary)
- **World (Layer 0):** Photorealistic DSLR real-world photographs (`1.3x–1.5x` oversized headroom for virtual camera push-in/pull-back). Tag `plate_blur: "auto"` (soft blur when characters appear; 100% sharp when no character is on screen).
- **0–2 Focal Props Max:** Include only 0–2 story-critical props per scene. Never generate filler inanimate props for every noun; let facial acting carry the beat.
- **Hybrid Human Motion:**
  - Use **2D headless body + 16-state Layer 2 head sheet** for standing/seated reaction beats (zero flag sway; collar-welded in `render.py`).
  - Use **reference-chained full-body `SPRITE_SHEET` (`3x3` talking/gesturing, `4x3` walking/running/acting)** ONLY for human actions that cannot be procedurally rigged.
- **Procedural 2D Axis Lock (`plate_motion_axis`):**
  - `X_LATERAL`: Broadside 90° camera to a horizontal road/runway + side-profile vehicle cutout moving left-to-right.
  - `Z_PERSPECTIVE`: One-point vanishing-point road receding into depth + front/rear/3-4 vehicle cutout scaling along Z.

## 16-State Eye & Mouth Expression Library (`4x4` or `4x3` Sheet)
Generate ONE master sheet per recurring 2D-head character on `#FF00FF`:
1. `neutral_listen` (relaxed eyes, closed mouth)
2. `talk_open_mid` (engaged gaze, mid-open speaking mouth)
3. `talk_open_wide` (raised brow, wide emphatic mouth)
4. `cute_sparkly` (oversized watery sparkly eyes, pleading pout / slight drool)
5. `bloodshot_unhinged` (red-veined sclera, pinpoint pupils, tense grin)
6. `tired_exhausted` (heavy half-lids, dark under-eye bags, weary frown)
7. `angry_yell` (sharp V-brows, glaring eyes, wide yelling mouth)
8. `side_eye_left` (pupils hard left, skeptical pressed mouth)
9. `side_eye_right` (pupils hard right, suspicious crooked mouth)
10. `shock_bug_eyed` (maximum wide white sclera, dropped-jaw O mouth)
11. `smug_scheme` (half-lidded confident eyes, sly asymmetric smirk)
12. `nervous_sweat` (shifty darting eyes, tight grimace, worried brows)
13. `crying_devastated` (glassy welling eyes, quivering downturn mouth)
14. `confused_squint` (one squinted eye, mismatched brows, puzzled mouth)
15. `greedy_starry` (golden sparkle reflections in pupils, wide grin)
16. `deadpan_blank` (flat half-lids, perfectly horizontal mouth)

## Positive Prompt Templates (Chroma-Safe `#FF00FF`)

### W1 — Photorealistic DSLR Plate (`X_LATERAL` / `Z_PERSPECTIVE` / Standard)
- **Standard / Character Scene:**
  `Photorealistic DSLR wide-angle photograph of [exact real-world setting, era, lighting], 24mm lens, crisp natural light from [direction], unobstructed foreground/midground floor plane, eye-level straight horizon, deep focus, zero people, zero vehicles, zero text, 8k detail, [9:16 OR 16:9].`
- **`X_LATERAL` Road/Track Plate:**
  `Photorealistic DSLR photograph viewed strictly perpendicular (90-degree broadside side-on camera) to a flat straight [road/runway/track] running horizontally left-to-right across the lower third, completely level horizon, natural sunlight from upper left, zero vehicles, zero people, zero text, [9:16 OR 16:9].`
- **`Z_PERSPECTIVE` Vanishing-Point Plate:**
  `Photorealistic DSLR one-point perspective photograph looking straight down a [road/corridor/runway] receding cleanly to a central vanishing point at the horizon, clear lane lines converging into depth, natural sunlight, zero vehicles, zero people, zero text, [9:16 OR 16:9].`

### W2A — Grounded Headless Body (Layer 1, for 2D Head Rig)
`Solid flat uniform neon magenta (#FF00FF) background edge to edge, zero gradients, zero floor shadows. Crisp photorealistic cutout of a full-body headless human wearing [exact outfit], clean flat horizontal collar cutoff with ZERO head and ZERO bare neck stump, standing grounded on both feet in [exact pose], lighting matching Layer 0 plate, zero pink or violet colors inside art.`

### W2B — 16-State 2D Expressive Head Sheet (`4x4` or `4x3`, Layer 2)
`Solid flat uniform neon magenta (#FF00FF) background edge to edge, zero grid lines, zero borders, zero text labels. Clean evenly spaced [4x4 OR 4x3] grid of isolated 2D cartoon caricature heads of the EXACT SAME [character: hair, skin tone, glasses/features], strictly chin-up with ZERO neck, collar, scarf, or clothing. Uniform bold crisp #000000 ink outline, consistent head scale across every cell. Expressions left-to-right, top-to-bottom: [list exact codes + eye/mouth visuals from the 16-State Library]. Zero pink/purple tones inside art.`

### W2C — Full-Body Human `SPRITE_SHEET` (`3x3` Talking or `4x3` Walking/Acting)
- **Talking/Gesturing (`3x3`, `1:1`):**
  `A 3x3 sprite sheet grid of 9 sequential full-body animation frames (3 rows of 3) on solid flat uniform neon magenta (#FF00FF), zero gradients, zero floor shadows, zero grid lines. Photorealistic 3D/DSLR render of [character description + outfit], sunlight from upper left. Standing in the exact same spot facing [3/4 RIGHT or 3/4 LEFT], full body head-to-toe at identical scale and horizontal foot baseline in all 9 frames: subtle lip movement, slight head nods, and natural chest-height hand gestures.`
- **Walking/Action (`4x3`, `4:3`, attach Talking Sheet as `reference_image`):**
  `Using the EXACT SAME character (identical face, hair, outfit, lighting) from the reference image: a 4x3 sprite sheet grid of 12 sequential full-body animation frames (3 rows of 4) on solid flat uniform neon magenta (#FF00FF), zero gradients, zero floor shadows, zero grid lines. Full body head-to-toe at identical scale and horizontal foot baseline in all 12 cells. Strict [LEFT or RIGHT]-facing side profile showing a smooth 12-frame walking cycle (contact, down, passing, up, opposite contact, down, passing, up) with natural arm swing and stride.`

### W2P — Focal Prop / Vehicle (Max 0–2 Per Scene)
`Solid flat uniform neon magenta (#FF00FF) background edge to edge. Crisp photorealistic cutout of [isolated vehicle in strict side profile for X_LATERAL OR front/3-4 view for Z_PERSPECTIVE, OR essential story prop], unobstructed silhouette, zero pink/violet colors, zero readable text.`

### W3 — Layer 3 Foreground Occluder
`Solid flat uniform neon magenta (#FF00FF) background edge to edge. Crisp photorealistic cutout of [desk/counter/monitor/bars] viewed straight-on for the lower foreground edge.`

Output the 1-line-per-scene shot list and pass to `@shot-list-gatekeeper` for `VERDICT: APPROVED`.
