---
name: designer
description: Prompt templates and scene-blueprint staging for photorealistic DSLR worlds (X_LATERAL / Z_PERSPECTIVE motion axis), auto character DoF blur, 16-state eye/mouth expression sheets (including drawn eyes_closed_blink), reference-chained 3x3/4x3 human sprite sheets, foreground hand-held/pointing cutouts (W2H), optional 0-5 diegetic UI/icon bubbles, and a strict 0-2 focal prop cap. Defers all numeric/pacing rules to GEMINI.md.
---
# Designer (Prompt Templates & Staging)

Turns `script.txt` and `words.json` into `scene_blueprint.json` and `prompts.json`, obeying `GEMINI.md` (Single Source of Truth).

## Staging Rules (Quick Summary)
- **World (Layer 0):** Photorealistic DSLR real-world photographs (`1.3x–1.5x` oversized headroom). `plate_blur: "auto"` (light blur when characters appear; 100% sharp when empty).
- **0–2 Focal Props + Optional 0–5 Diegetic UI/Bubbles:** Max 2 physical inanimate props per scene. Use **0–5 optional story-native diegetic cards/bubbles** (`phone_ui`, `calendar_flip`, `calendar_grid`, `comic_bubble` icon equations, `doc_card`) ONLY when they genuinely clarify numbers, time skips, or thoughts — never force them.
- **Pacing:** Standard scenes `<= 2.0s`; allow **`2.0–3.5s` holds on rich animated beats** (rolling bank balance, icon thought-cloud build, Z-axis car drive, `SPRITE_SHEET` walk/action, prop stack).
- **Hybrid Human Motion + Foreground Hands (`W2H`):**
  - 2D grounded headless body + **16-state Layer 2 head sheet** (crisp drawn-sprite swaps for `speaking_windows` lip-sync and opt-in `blink_times`, zero rubbery stretch, zero flag sway, Vision-pinned collar weld).
  - Reference-chained full-body **`SPRITE_SHEET` (`3x3` talking, `4x3` walking/acting)** for human locomotion/gestures.
  - Real **foreground hand-held/pointing cutouts (`W2H`)** for smartphone UI, holding physical documents/food, or pointing arms over `Z_PERSPECTIVE` roads.
- **Procedural 2D Axis Lock (`plate_motion_axis`):** `X_LATERAL` (90° broadside road + side-profile vehicle) vs. `Z_PERSPECTIVE` (vanishing-point road + front/rear/3-4 vehicle scaling along Z).

## 16-State Eye & Mouth Expression Library (`4x4` Sheet)
Generate ONE master `4x4` sheet per recurring 2D-head character on `#FF00FF`:
1. `neutral_listen` | 2. `talk_open_mid` | 3. `talk_open_wide` | 4. `cute_sparkly` (wet starry pupils, slight drool/pout)
5. `bloodshot_unhinged` (red-veined sclera, pinpoint pupils) | 6. `tired_exhausted` | 7. `angry_yell` | 8. `side_eye_left`
9. `side_eye_right` | 10. `shock_bug_eyed` | 11. `smug_scheme` | 12. `nervous_sweat`
13. `crying_devastated` | 14. `confused_squint` | 15. `greedy_starry` | 16. `eyes_closed_blink` (clean closed-eye blink matching exact neutral head silhouette)

## Positive Prompt Templates (Chroma-Safe `#FF00FF`)

### W1 — Photorealistic DSLR Plate (`X_LATERAL` / `Z_PERSPECTIVE` / Standard)
- **Standard / Character Scene:** `Photorealistic DSLR wide-angle photograph of [exact real-world setting, era, lighting], 24mm lens, crisp natural light from [direction], unobstructed foreground/midground floor plane, eye-level straight horizon, deep focus, zero people, zero vehicles, zero text, 8k detail, [9:16 OR 16:9].`
- **`X_LATERAL` Road/Track Plate:** `Photorealistic DSLR photograph viewed strictly perpendicular (90-degree broadside side-on camera) to a flat straight [road/runway/track] running horizontally left-to-right across the lower third, completely level horizon, natural sunlight from upper left, zero vehicles, zero people, zero text, [9:16 OR 16:9].`
- **`Z_PERSPECTIVE` Vanishing-Point Plate:** `Photorealistic DSLR one-point perspective photograph looking straight down a [road/corridor/runway] receding cleanly to a central vanishing point at the horizon, clear lane lines converging into depth, natural sunlight, zero vehicles, zero people, zero text, [9:16 OR 16:9].`

### W2A — Grounded Headless Body (Layer 1, for 2D Head Rig)
`Solid flat uniform neon magenta (#FF00FF) background edge to edge, zero gradients, zero floor shadows. Crisp photorealistic cutout of a [thigh-up OR full-body] headless human wearing [exact outfit], clean flat horizontal collar cutoff with ZERO head and ZERO bare neck stump, [exact gesture/pose], lighting matching Layer 0 plate, zero pink or violet colors inside art.`

### W2B — 16-State 2D Expressive Head Sheet (`4x4`, Layer 2)
`Solid flat uniform neon magenta (#FF00FF) background edge to edge, zero grid lines, zero borders, zero text labels. Clean evenly spaced 4x4 grid of isolated 2D flat-vector cartoon caricature heads of the EXACT SAME [character: hair, skin tone, glasses/features], strictly chin-up with ZERO neck, collar, scarf, or clothing. Uniform bold crisp #000000 ink outline, identical head silhouette and scale across every cell. Expressions left-to-right, top-to-bottom: [list all 16 codes from the 16-State Library, ending with 16. eyes_closed_blink]. Zero pink/purple tones inside art.`

### W2C — Full-Body Human `SPRITE_SHEET` (`3x3` Talking or `4x3` Walking/Acting)
- **Talking/Gesturing (`3x3`, `1:1`):** `A 3x3 sprite sheet grid of 9 sequential full-body animation frames (3 rows of 3) on solid flat uniform neon magenta (#FF00FF), zero gradients, zero floor shadows, zero grid lines. Photorealistic 3D/DSLR render of [character description + outfit], sunlight from upper left. Standing in the exact same spot facing [3/4 RIGHT or 3/4 LEFT], full body head-to-toe at identical scale and horizontal foot baseline in all 9 frames: subtle lip movement, slight head nods, and natural chest-height hand gestures.`
- **Walking/Action (`4x3`, `4:3`, attach Talking Sheet as `reference_image`):** `Using the EXACT SAME character (identical face, hair, outfit, lighting) from the reference image: a 4x3 sprite sheet grid of 12 sequential full-body animation frames (3 rows of 4) on solid flat uniform neon magenta (#FF00FF), zero gradients, zero floor shadows, zero grid lines. Full body head-to-toe at identical scale and horizontal foot baseline in all 12 cells. Strict [LEFT or RIGHT]-facing side profile showing a smooth 12-frame walking cycle with natural arm swing and stride.`

### W2H — Foreground Hand-Held & Pointing Cutouts (Layer 2/3)
- **Hand Holding Blank Smartphone (for `phone_ui`):** `Solid flat uniform neon magenta (#FF00FF) background edge to edge. Photorealistic first-person close-up cutout of a real human hand wearing [sleeve/cuff] holding a modern black smartphone vertically facing straight at the camera, with a completely blank solid white screen (zero text, zero icons) ready for UI compositing, crisp silhouette, natural lighting, zero pink/violet colors.`
- **Frame-Edge Pointing / Holding Arm:** `Solid flat uniform neon magenta (#FF00FF) background edge to edge. Photorealistic foreground cutout of a human arm and hand wearing [exact sleeve] entering cleanly from the [left/right/bottom] edge, [pointing firmly forward / holding a crisp envelope / holding a pizza box / dialing], sharp silhouette meeting #FF00FF cleanly, zero pink/violet colors.`

### W2P — Focal Prop / Vehicle (Max 0–2 Per Scene)
`Solid flat uniform neon magenta (#FF00FF) background edge to edge. Crisp photorealistic cutout of [isolated vehicle in strict side profile for X_LATERAL OR front/rear/3-4 view for Z_PERSPECTIVE, OR essential story prop], unobstructed silhouette, zero pink/violet colors, zero readable text.`

### W3 — Layer 3 Foreground Occluder
`Solid flat uniform neon magenta (#FF00FF) background edge to edge. Crisp photorealistic cutout of [desk/counter/monitor/bars] viewed straight-on for the lower foreground edge.`

Output the 1-line-per-scene shot list and pass to `@shot-list-gatekeeper` for `VERDICT: APPROVED`.
