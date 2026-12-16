---
name: designer
description: Prompt templates and scene-blueprint staging for photorealistic DSLR worlds (standard, X_LATERAL, Z_PERSPECTIVE, TOP_DOWN, OTS_BACK_OF_HEAD, CUTAWAY_CROSS_SECTION), opt-in 3-plane foreground occluders (W3), auto character DoF blur, 16-state eye/mouth expression sheets (+ back_of_head/side_profile heads & eyes_closed_blink), reference-chained 3x3/4x3 living/animal sprite sheets, edge-anchored foreground hand cutouts (W2H), native 2-way split_screen staging, optional 0-5 diegetic UI/bubbles (max 1 text overlay/scene), and strict 0-2 focal prop cap. Defers all numeric/pacing rules to GEMINI.md.
---
# Designer (Prompt Templates & Staging)

Turns `script.txt` and `words.json` into `scene_blueprint.json` and `prompts.json`, obeying `GEMINI.md` (Single Source of Truth).

## Staging Rules (Quick Summary)
- **World (Layer 0) & Camera-Angle Variety:** Photorealistic DSLR real-world photographs (`1.3x–1.5x` oversized headroom). Break flat eye-level staging by mixing **`TOP_DOWN`**, **`OTS_BACK_OF_HEAD`**, **`CUTAWAY_CROSS_SECTION`**, **`low_angle`**, **`side_profile`**, and **`split_screen`** (2-way phone calls / parallel events). Use `plate_blur: "auto"`.
- **3-Plane Depth (`W3` Foreground Occluders — Opt-In):** Stage desks, ferns, car hoods, window frames, or blurred OTS shoulders on `layer: 3` only where natural framing helps—never place low horizontal black bars across Frame 0 or slicing off character feet/paws.
- **0–2 Focal Props + Optional 0–5 Diegetic UI/Bubbles + Grounded VFX:** Max 2 physical inanimate props per scene. Use **0–5 optional flat diegetic cards/bubbles** (`phone_ui`, `calendar_flip`, `calendar_grid`, `comic_bubble`, `doc_card`) ONLY when story-justified, and **max 1 text overlay per scene** (card OR `pointer_label`, never both on top of subtitles). Use `pointer_label`, `spinning_clock`, `target_reticle`, `smoke_plume` (with `attach_to`), and `smoke_wipe`; restrict `fire_aura` strictly to literal fire/heat/explosion/radiation scenes.
- **Pacing:** Standard scenes `<= 2.0s`; allow **`2.0–3.5s` holds on rich animated beats** (rolling bank balance, icon thought-cloud build, Z-axis car drive, `SPRITE_SHEET` walk/action, `split_screen` call, prop stack).
- **Hybrid Human & Animal Motion + Foreground Hands (`W2H`):**
  - 2D grounded headless body (full-body preferred; cropped `thigh_up`/`waist_up` MUST pin `wy >= 1.00`) + **16-state Layer 2 head sheet** (crisp drawn-sprite swaps for `speaking_windows` lip-sync and opt-in `blink_times`, zero flag sway, Vision-pinned collar weld) + optional `back_of_head` / `side_profile` heads and progressive damage/age states.
  - Reference-chained full-body **`SPRITE_SHEET` (`3x3` talking/tugging, `4x3` walking/running/sniffing/acting)** for **ANY living character or animal** (humans, dogs, creatures)—never slide a frozen single-frame living character via `PATH_MOVE`. Enforce real-world relative `world_h` (adult human `0.65–0.80`, large dog `0.32–0.44`) and bake shared held/tugged objects into the action sheet.
  - Real **foreground hand-held/pointing cutouts (`W2H`)** for smartphone UI (auto-fitted inside bezel), holding physical documents/items, or pointing arms over `Z_PERSPECTIVE` roads. Always pin cropped wrist/arm edges flush to the frame border, never duplicate an item the hand already holds, and never cover `> 30%` of a live character behind it.
- **Procedural 2D Axis Lock (`plate_motion_axis`):** `X_LATERAL` (90° broadside road + side-profile vehicle) vs. `Z_PERSPECTIVE` (vanishing-point road + front/rear/3-4 vehicle scaling along Z).

## 16-State Eye & Mouth Expression Library (`4x4` Sheet)
Generate ONE master `4x4` sheet per recurring 2D-head character on `#FF00FF`:
1. `neutral_listen` | 2. `talk_open_mid` | 3. `talk_open_wide` | 4. `cute_sparkly` (wet starry pupils, slight drool/pout)
5. `bloodshot_unhinged` (red-veined sclera, pinpoint pupils) | 6. `tired_exhausted` | 7. `angry_yell` | 8. `side_eye_left`
9. `side_eye_right` | 10. `shock_bug_eyed` | 11. `smug_scheme` | 12. `nervous_sweat`
13. `crying_devastated` | 14. `confused_squint` | 15. `greedy_starry` | 16. `eyes_closed_blink` (clean closed-eye blink matching exact neutral head silhouette)

## Positive Prompt Templates (Chroma-Safe `#FF00FF`)

### W1 — Photorealistic DSLR Plates (Standard, Axis-Locked & Dramatic Angles)
- **Standard / Character Scene:** `Photorealistic DSLR wide-angle photograph of [exact real-world setting, era, lighting], 24mm lens, crisp natural light from [direction], unobstructed foreground/midground floor plane, eye-level straight horizon, deep focus, zero people, zero vehicles, zero text, 8k detail, [9:16 OR 16:9].`
- **`X_LATERAL` Road/Track Plate:** `Photorealistic DSLR photograph viewed strictly perpendicular (90-degree broadside side-on camera) to a flat straight [road/runway/track] running horizontally left-to-right across the lower third, completely level horizon, natural sunlight from upper left, zero vehicles, zero people, zero text, [9:16 OR 16:9].`
- **`Z_PERSPECTIVE` Vanishing-Point Plate:** `Photorealistic DSLR one-point perspective photograph looking straight down a [road/corridor/runway] receding cleanly to a central vanishing point at the horizon, clear lane lines converging into depth, natural sunlight, zero vehicles, zero people, zero text, [9:16 OR 16:9].`
- **`TOP_DOWN` / Bird's-Eye / Ceiling POV:** `Photorealistic DSLR strict 90-degree top-down overhead photograph looking straight down at [bed / crater / reactor roof / street intersection / map table], crisp natural/dramatic lighting, zero people, zero text, 8k detail, [9:16 OR 16:9].`
- **`OTS_BACK_OF_HEAD` Over-the-Shoulder Depth Plate:** `Photorealistic DSLR over-the-shoulder perspective photograph looking past an open foreground frame edge toward [city skyline / barn doorway / mountain / courtroom], shallow depth-of-field backdrop, zero people, zero text, [9:16 OR 16:9].`
- **`CUTAWAY_CROSS_SECTION` Architectural / Underground Cutaway:** `Photorealistic DSLR architectural cross-section cutaway view slicing cleanly vertically through [grass and dark soil layers / building facade / underground tunnel / reactor foundation], crisp stratified dirt/concrete texture, zero people, zero text, [9:16 OR 16:9].`

### W2A — Grounded Headless Body (Layer 1, for 2D Head Rig)
`Solid flat uniform neon magenta (#FF00FF) background edge to edge, zero gradients, zero floor shadows. Crisp photorealistic cutout of a [full-body head-to-toe with visible shoes OR thigh-up for bottom-pinned wy>=1.00 framing] headless human wearing [exact outfit + optional damage/dirt/bandage progression], clean flat horizontal collar cutoff with ZERO head and ZERO bare neck stump, [exact literal action pose], lighting matching Layer 0 plate, zero pink or violet colors inside art.`

### W2B — 16-State 2D Expressive Head Sheet (`4x4`) + `back_of_head` / `side_profile` Variants (Layer 2)
- **Master `4x4` Sheet:** `Solid flat uniform neon magenta (#FF00FF) background edge to edge, zero grid lines, zero borders, zero text labels. Clean evenly spaced 4x4 grid of isolated 2D flat-vector cartoon caricature heads of the EXACT SAME [character: hair, skin tone, glasses/features], strictly chin-up with ZERO neck, collar, scarf, or clothing. Uniform bold crisp #000000 ink outline, identical head silhouette and scale across every cell. Expressions left-to-right, top-to-bottom: [list all 16 codes from the 16-State Library, ending with 16. eyes_closed_blink]. Zero pink/purple tones inside art.`
- **`back_of_head` / `side_profile` Cutout (for OTS & side-walking shots):** `Solid flat uniform neon magenta (#FF00FF) background edge to edge. Isolated 2D flat-vector cartoon caricature head matching the EXACT SAME [character hair, skin tone, #000000 ink outline] viewed strictly from [behind (back of head and hair only, no face) OR strict 90-degree side profile facing left/right], strictly chin-up with ZERO neck or clothing, zero pink/violet colors.`

### W2C — Full-Body Living / Animal `SPRITE_SHEET` (`3x3` Talking/Tugging or `4x3` Walking/Running/Sniffing)
- **Talking/Gesturing/Tugging (`3x3`, `1:1`):** `A 3x3 sprite sheet grid of 9 sequential full-body animation frames (3 rows of 3) on solid flat uniform neon magenta (#FF00FF), zero gradients, zero floor shadows, zero grid lines. Photorealistic 3D/DSLR render of [character/animal description + outfit + any shared held/tugged object], sunlight from upper left. Standing in the exact same spot facing [3/4 RIGHT or 3/4 LEFT], full body head-to-toe at identical scale and horizontal foot baseline in all 9 frames: subtle lip movement, slight head nods, and natural chest-height hand gestures (or continuous tugging motion with the object gripped cleanly).`
- **Walking/Running/Sniffing (`4x3`, `4:3`, attach Talking/Idle Sheet as `reference_image`):** `Using the EXACT SAME character/animal (identical face, markings, outfit, lighting) from the reference image: a 4x3 sprite sheet grid of 12 sequential full-body animation frames (3 rows of 4) on solid flat uniform neon magenta (#FF00FF), zero gradients, zero floor shadows, zero grid lines. Full body head-to-toe at identical scale and horizontal foot baseline in all 12 cells. Strict [LEFT or RIGHT]-facing side profile showing a smooth 12-frame walking/running/sniffing cycle with natural stride.`

### W2H — Foreground Hand-Held & Pointing Cutouts (Layer 2/3)
- **Hand Holding Blank Smartphone (for `phone_ui`):** `Solid flat uniform neon magenta (#FF00FF) background edge to edge. Photorealistic first-person close-up cutout of a real human hand wearing [sleeve/cuff] holding a modern black smartphone vertically facing straight at the camera, with a completely blank solid white screen (zero text, zero icons) ready for UI compositing, crisp silhouette, natural lighting, zero pink/violet colors.`
- **Frame-Edge Pointing / Holding Arm:** `Solid flat uniform neon magenta (#FF00FF) background edge to edge. Photorealistic foreground cutout of a human arm and hand wearing [exact sleeve] entering cleanly from the [left/right/bottom] edge, [pointing firmly forward / holding a crisp envelope / holding a pizza box / dialing], sharp silhouette meeting #FF00FF cleanly, zero pink/violet colors.`

### W2P — Focal Prop / Vehicle (Max 0–2 Per Scene)
`Solid flat uniform neon magenta (#FF00FF) background edge to edge. Crisp photorealistic cutout of [isolated vehicle in strict side profile for X_LATERAL OR front/rear/3-4 view for Z_PERSPECTIVE, OR essential story prop], unobstructed silhouette, zero pink/violet colors, zero readable text.`

### W3 — Layer 3 Foreground Occluder (Opt-In 3-Plane Depth)
`Solid flat uniform neon magenta (#FF00FF) background edge to edge. Crisp photorealistic foreground cutout of [wooden desk edge / jungle fern leaves / car hood / balcony railing / blurred OTS shoulder silhouette] positioned cleanly along the lower or side frame edge, zero pink/violet colors.`

Output the 1-line-per-scene shot list and pass to `@shot-list-gatekeeper` for `VERDICT: APPROVED`.
