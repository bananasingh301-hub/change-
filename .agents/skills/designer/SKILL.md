---
name: designer
description: Prompt templates and scene-blueprint staging for photorealistic DSLR worlds (standard, X_LATERAL, Z_PERSPECTIVE, TOP_DOWN, OTS_BACK_OF_HEAD, CUTAWAY_CROSS_SECTION), 3-plane foreground occluders (W3), auto character DoF blur, baked-head full-character cutouts (W2C Pose 0 + Pose-0-locked POSE_SEQUENCE variants, zero headless bodies or 4x4 head sheets), 3s hero video clips (360p, 1 take only, Omni 1.2 Flash) for complex actions, foreground hand-held/pointing cutouts (W2H), native 2-way split_screen staging, optional 0-5 diegetic UI/bubbles, and strict 0-2 focal prop cap. Defers all numeric/pacing rules to GEMINI.md.
---
# Designer (Prompt Templates & Staging)

Turns `script.txt` and `words.json` into `scene_blueprint.json` and `prompts.json`, obeying `GEMINI.md` (Single Source of Truth).

## Staging Rules (Quick Summary)
- **World (Layer 0) & Camera-Angle Variety:** Photorealistic DSLR real-world photographs (`1.3x–1.5x` oversized headroom). Break flat eye-level staging by mixing **`TOP_DOWN`**, **`OTS_BACK_OF_HEAD`**, **`CUTAWAY_CROSS_SECTION`**, **`low_angle`**, **`side_profile`**, and **`split_screen`** (2-way phone calls / parallel events). Use `plate_blur: "auto"`.
- **3-Plane Depth (`W3` Foreground Occluders — Opt-In):** Stage desks, ferns, car hoods, window frames, or blurred OTS shoulders on `layer: 3` only where natural framing helps—never place low horizontal black bars across Frame 0 or slicing off character feet/paws.
- **0–2 World-Native Focal Props, Species Anatomy + Optional 0–5 Diegetic UI/Bubbles + Grounded VFX:** Max 2 world-native physical inanimate props per scene (zero stock-feeling dropped-in objects), and specify accurate real-world species/caste anatomy in `prompts.json`. Use **0–5 optional flat diegetic cards/bubbles** (`phone_ui`, `calendar_flip`, `calendar_grid`, `comic_bubble`, `doc_card`) ONLY when story-justified, and **max 1 text overlay per scene** (card OR `pointer_label`, never both on top of subtitles). Use `pointer_label`, `spinning_clock`, `target_reticle`, `smoke_plume` (with `attach_to`), and `smoke_wipe`; restrict `fire_aura` strictly to literal fire/heat/explosion/radiation scenes.
- **Kinetic Cold Open & Pacing:** Start `s01` mid-action at `0.00s` (active motion or immediate camera reveal within `0.0–0.5s`). Standard scenes `<= 2.0s`; allow **`2.0–3.5s` holds on rich animated beats** (rolling bank balance, icon thought-cloud build, Z-axis car drive, 3s hero video clips, `split_screen` call, prop stack).
- **Baked-Head Complete Characters + Hybrid Motion + Foreground Hands (`W2H`):**
  - **Zero Headless Bodies / Zero `4x4` Head Sheets:** Generate complete head-to-toe characters (`W2C`) with their flat 2D cartoon head cleanly welded onto the photorealistic DSLR body directly by the image model. Chain all expression, talking, and action variants to Pose 0 via `reference_image` for `POSE_SEQUENCE` swaps and `speaking_windows` lip-sync.
  - **Cutout Motion + 3s Hero Video Clips:** Use `PATH_MOVE` slides (grounded on the walkable floor with perspective scaling and crisp contact shadows) and Pose-0-locked `POSE_SEQUENCE` swaps as the default 0-video-credit motion layer; reserve **3-second video clips (`360p`, `1 take` only, `Omni 1.2 Flash`)** for complex hero actions or multi-actor physical contact.
  - Real **foreground hand-held/pointing cutouts (`W2H`)** for smartphone UI (auto-fitted inside bezel), holding physical documents/items, or pointing arms over `Z_PERSPECTIVE` roads. Always pin cropped wrist/arm edges flush to the frame border, never duplicate an item the hand already holds, and never cover `> 30%` of a live character behind it.
- **Procedural 2D Axis Lock (`plate_motion_axis`):** `X_LATERAL` (90° broadside road + side-profile vehicle) vs. `Z_PERSPECTIVE` (vanishing-point road + front/rear/3-4 vehicle scaling along Z).

## Positive Prompt Templates (Chroma-Safe `#FF00FF`)

### W1 — Photorealistic DSLR Plates (Standard, Axis-Locked & Dramatic Angles)
- **Standard / Character Scene:** `Photorealistic DSLR wide-angle photograph of [exact real-world setting, era, lighting], 24mm lens, crisp natural light from [direction], unobstructed foreground/midground floor plane, eye-level straight horizon, deep focus, zero people, zero vehicles, zero text, 8k detail, [9:16 OR 16:9].`
- **`X_LATERAL` Road/Track Plate:** `Photorealistic DSLR photograph viewed strictly perpendicular (90-degree broadside side-on camera) to a flat straight [road/runway/track] running horizontally left-to-right across the lower third, completely level horizon, natural sunlight from upper left, zero vehicles, zero people, zero text, [9:16 OR 16:9].`
- **`Z_PERSPECTIVE` Vanishing-Point Plate:** `Photorealistic DSLR one-point perspective photograph looking straight down a [road/corridor/runway] receding cleanly to a central vanishing point at the horizon, clear lane lines converging into depth, natural sunlight, zero vehicles, zero people, zero text, [9:16 OR 16:9].`
- **`TOP_DOWN` / Bird's-Eye / Ceiling POV:** `Photorealistic DSLR strict 90-degree top-down overhead photograph looking straight down at [bed / crater / street intersection / map table], crisp natural/dramatic lighting, zero people, zero text, 8k detail, [9:16 OR 16:9].`
- **`OTS_BACK_OF_HEAD` Over-the-Shoulder Depth Plate:** `Photorealistic DSLR over-the-shoulder perspective photograph looking past an open foreground frame edge toward [city skyline / doorway / courtroom], shallow depth-of-field backdrop, zero people, zero text, [9:16 OR 16:9].`
- **`CUTAWAY_CROSS_SECTION` Architectural / Underground Cutaway:** `Photorealistic DSLR architectural cross-section cutaway view slicing cleanly vertically through [grass and dark soil layers / building facade / underground tunnel], crisp stratified dirt/concrete texture, zero people, zero text, [9:16 OR 16:9].`

### W2C — Baked-Head Complete Character Cutout (Pose 0 + Reference-Chained Variants)
- **Pose 0 (Master Anchor):** `Solid flat uniform neon magenta (#FF00FF) background edge to edge, zero gradients, zero floor shadows. Full-body head-to-toe cutout centered with generous magenta margin all around (zero cropping of head, hands, or feet). Mixed-media hybrid style: photorealistic DSLR human body wearing [exact outfit and footwear], [exact pose], with a simple flat 2D cartoon caricature head cleanly welded to the neck (bold crisp #000000 ink outline, [hair, skin tone, expression]). Even natural lighting matching the scene, zero pink or violet colors inside art.`
- **Pose-0-Locked Variant (via `reference_image: Pose 0`):** `Edit this exact character on the same flat solid pure magenta (#FF00FF) background, keeping the identical photorealistic outfit, body proportions, footwear, and flat 2D cartoon head style. Change only the expression and pose: [exact expression/mouth/arm action]. Keep full body inside generous magenta margin with zero cropping, zero shadows, no props.`

### W2H — Foreground Hand-Held & Pointing Cutouts (Layer 2/3)
- **Hand Holding Blank Smartphone (for `phone_ui`):** `Solid flat uniform neon magenta (#FF00FF) background edge to edge. Photorealistic first-person close-up cutout of a real human hand wearing [sleeve/cuff] holding a modern black smartphone vertically facing straight at the camera, with a completely blank solid white screen (zero text, zero icons) ready for UI compositing, crisp silhouette, natural lighting, zero pink/violet colors.`
- **Frame-Edge Pointing / Holding Arm:** `Solid flat uniform neon magenta (#FF00FF) background edge to edge. Photorealistic foreground cutout of a human arm and hand wearing [exact sleeve] entering cleanly from the [left/right/bottom] edge, [pointing firmly forward / holding an envelope / dialing], sharp silhouette meeting #FF00FF cleanly, zero pink/violet colors.`

### W2P — Focal Prop / Vehicle (Max 0–2 Per Scene)
`Solid flat uniform neon magenta (#FF00FF) background edge to edge. Crisp photorealistic cutout of [isolated vehicle in strict side profile for X_LATERAL OR front/rear/3-4 view for Z_PERSPECTIVE, OR essential story prop], unobstructed silhouette, zero pink/violet colors, zero readable text.`

### W3 — Layer 3 Foreground Occluder (3-Plane Depth)
`Solid flat uniform neon magenta (#FF00FF) background edge to edge. Crisp photorealistic foreground cutout of [wooden desk / jungle fern leaves / car hood / balcony railing / blurred OTS shoulder silhouette] positioned cleanly along the lower or side frame edge, zero pink/violet colors.`

Output the 1-line-per-scene shot list and pass to `@shot-list-gatekeeper` for `VERDICT: APPROVED`.
