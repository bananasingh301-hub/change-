---
name: designer
description: Prompt templates and scene-blueprint staging for Format A (Shorts) and Format C (8-10m Long-Form; Format B retired) photorealistic DSLR worlds (W1), baked-head W2C characters, foreground hands (W2H), focal props (W2P), opt-in occluders (W3), and scene-level 3s Omni 1.2 Flash hero video clips (W4). Defers all numeric thresholds, pacing ceilings, and reuse caps to GEMINI.md.
---
# Designer (Prompt Templates & Staging — v3.0)

Turns `script.txt` and `words.json` into `scene_blueprint.json` and `prompts.json` for **Format A (9:16)** and **Format C (16:9)** strictly following **`GEMINI.md` (Single Source of Truth)** and `docs/FORMAT_C_SPEC.md`. Do not duplicate or override numeric limits here.

## Staging Rules (Defer Exact Caps to `GEMINI.md`)
- **World (Layer 0) & Camera Angles:** Photorealistic DSLR photographs (`1.3x–1.5x` headroom) with `plate_blur: "auto"`. Mix `TOP_DOWN`, `OTS_BACK_OF_HEAD`, `CUTAWAY_CROSS_SECTION`, `low_angle`, `side_profile`, and native 2-way `split_screen`. In **Format C**, enforce the hard cap of **max 3 uses per DSLR location/plate** across the entire video.
- **3-Plane Depth (`W3` Foreground Occluders — Opt-In Only):** Stage on `layer: 3` only when the shot action needs natural foreground depth — never place low horizontal black bars across Frame 0 or slicing off character feet/paws.
- **Props, UI & Grounded VFX:** Obey `GEMINI.md` prop cap (0–2 world-native props/scene), accurate species/caste anatomy, max 1 text overlay/scene, and grounded physical VFX (`pointer_label`, `spinning_clock`, `target_reticle`, `smoke_plume` with `attach_to`, `smoke_wipe`; `fire_aura` strictly for literal fire/heat/explosion/radiation).
- **Kinetic Cold Open & Format Pacing:** Start `s01` mid-action at `0.00s` and follow the active format's pacing ceilings in `GEMINI.md` Section 3 (Format A vs. Format C).
- **Baked-Head Complete Characters (`W2C`) + Hybrid Motion + `W4` Hero Clips:**
  - Generate complete head-to-toe characters (`W2C`) with flat 2D cartoon heads baked onto photorealistic DSLR bodies; chain Pose-0-locked expression/talking/action variants via `reference_image` for `POSE_SEQUENCE` and `speaking_windows`.
  - Default motion uses grounded `PATH_MOVE` slides (locked to `plate_motion_axis`: `X_LATERAL` vs. `Z_PERSPECTIVE`) and `POSE_SEQUENCE` swaps.
  - Stage **scene-level 3-second hero video clips (`360p`, `1 take` only, `Omni 1.2 Flash`)** for complex hero actions (and **at least 1 per minute** spaced evenly across **Format C**).
  - Edge-anchor `W2H` hands flush to the frame border, enforce Single-Object Ownership, and never mix macro `W2H` hands with wide-shot characters.
- **Anti-Suppression Safety:** No firearms/weapons aimed at the camera in thumbnails or the opening `10s`; no `sweat_drops` (retired).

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

### W3 — Layer 3 Foreground Occluder (Opt-In 3-Plane Depth)
`Solid flat uniform neon magenta (#FF00FF) background edge to edge. Crisp photorealistic foreground cutout of [wooden desk / jungle fern leaves / car hood / balcony railing / blurred OTS shoulder silhouette] positioned cleanly along the lower or side frame edge, zero pink/violet colors.`

### W4 — 3-Second Hero Video Clip (`Omni 1.2 Flash`, `360p`, `1 take` only)
`3-second continuous live-action DSLR video clip ([9:16 OR 16:9], 360p, Omni 1.2 Flash, 1 take). Photorealistic [exact real-world environment and lighting] where [exact subject/hybrid character matching W2C outfit and flat 2D cartoon head] performs [single clear high-impact continuous physical action from 0s to 3s], dynamic handheld/tracking camera motion, crisp natural lighting, zero readable text, zero watermarks.`

Output the 1-line-per-scene shot list and pass to `@shot-list-gatekeeper` for `VERDICT: APPROVED`.
