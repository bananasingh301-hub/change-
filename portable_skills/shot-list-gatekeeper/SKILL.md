---
name: shot-list-gatekeeper
description: Audit and approve or reject Stage 5 Mixed-Media Kinetic Collage video shot lists (sXX | timestamp | Spoken Line | Plate | Layer 1-3 Actors, Rig and Kinetic Motion) across Format A Shorts (35-45s), Format B Mid-Form (1-5m), and Format C Long-Form (10 min) before Google Flow image generation runs. Use whenever a user or browser agent pastes a shot list for review, types @shot-list-gatekeeper, or asks to verify a storyboard or shot list for hook clarity, direct-action first 3 seconds, heavyweight human/event anchor reveal, natural character-speaking tight cuts, editorial collage cohesion, head-to-neck pinning, zooms, or visual-logic mistakes before generating assets.
---
# Shot List Gatekeeper

Act as a ruthless pre-production gatekeeper for Mixed-Media Kinetic Collage explainer shot lists before Stage 6 Google Flow image generation runs. Catch script, heavyweight-anchor, first-3-second clarity, forced dialogue, character-speaking beat sync, editorial-style cohesion, 2D projection, head-sheet pinning, Layer 3 occlusion, and continuity mistakes early so zero bad assets are generated.

## When to Use

- A user or automated browser agent pastes a 1-line-per-scene shot list (`sXX | 0:00-0:02 | Spoken Line | Plate | Layer 1-3 Actors, Rig and Kinetic Motion`).
- Someone types `@shot-list-gatekeeper` or asks to review, approve, or fix a Stage 5 storyboard before launching Google Flow.

## Step 1 - Audit Every Scene Against the 10 Hard Gates

Check the entire shot list against these ten gates (cross-referencing `honey_badger_brand/SCENE_DIRECTOR_CHECKLIST.md` and `PIPELINE_WORKFLOW.md`):

1. **First 3 Seconds = Visceral Direct Action & Heavyweight Anchor Gate (CRITICAL)**
   - Reject if sentence 1 opens with a spoken date/year (never start with "In 1945", "Back in 1986", etc.).
   - The opening 0:00–0:03 visuals MUST show **direct physical action** with immediate visceral stakes—reject abstract setups, slow establishing shots, or cluttered multi-prop frames in `s01`.
   - Verify the story connects to a **heavyweight human figure or iconic event** (billionaire, founder, ruler/dictator, historical legend, or major world event — revealed either in Sentence 1 or as a curiosity-gap reveal in Sentences 2–4; **REJECT** science, science history, and scientist topics unless strictly everyday science, plus dry real-estate trivia or faceless corporate PR stunts) and is NOT in `covered_topics.md`.

2. **Format Duration, Causal-Chain & Natural Dialogue Gate (CRITICAL)**
   - **Format A (Shorts, 9:16):** Total runtime strictly **35 to 45 seconds** (**95–130 spoken words** total, reject anything over 45s); individual scenes strictly **2.0 to 2.5 seconds** with active motion/visual beats.
   - **Format B (Mid-Form, 16:9):** **1 to 5 minutes**; **Format C (Long-Form, 16:9):** **10 minutes** (~1,550–1,750 words, 9–11 min acceptable window, unlocks 8+ min mid-roll ads).
   - Verify **breathless causal-chain flow** (`because`, `which meant`, `so`, `as soon as`, `until`, `while`, `yet somehow`).
   - **REJECT forced/fake bystander character interrupts:** Secondary character voices (`0–2` max in Format A) are allowed **ONLY** when a real character in the story has an authentic spoken moment that naturally propels the next beat.
   - Reject raw digits (`0-9`), symbols (`$ % & @ / #`), em/en-dashes, or robotic LLM phrasing (*"Little did they know"*, *"In a world where"*) inside spoken lines.

3. **Character-Speaking Beat Sync Gate (CRITICAL When Character Voices Appear)**
   - Whenever a secondary character TTS voice (`Charon`, `Fenrir`, `Kore`, `Aoede`, etc.) speaks a line, the shot list MUST **hard-cut directly to a tight speaking/reaction shot (`1.4–2.0x`)** on that exact character with a matching expression swap (angry, smug, panicked, disgusted, deadpan) and optional 2–4 word `comic_bubble`.
   - **REJECT** leaving a wide establishing shot, a map/chart, or an unrelated narrator visual on screen while a character voice is speaking.

4. **Literal Noun, Plurality & Complete-Staging Gate (CRITICAL)**
   - Read each scene's spoken line in isolation and verify every concrete subject, plurality, and verb appears visibly and unmistakably on screen:
     - *"team"*, *"executives"*, *"committee"* -> stage **multiple people** around the table/room.
     - *"shoppers"*, *"crowd"*, *"customers"* -> stage a **real multi-person crowd**.
     - *"court"* / *"hearing"* -> stage **judge + bench + opposing sides**.
     - *"newspaper ads"* / *"contract"* -> show the **zoomed-in printed page/columns** (procedural card or clean prop).
   - **Strict Story Continuity:** Reject putting an object in a character's hands *before* the story says they bought or received it.

5. **Dynamic Shot-Scale & Panoramic Zoom Grammar Gate (CRITICAL)**
   - Reject stamping every character scene at the exact same framing/scale (no 3 identical shot sizes in a row).
   - Encourage dynamic camera choreography including **slow pushes**, **tight reaction zoom-ins (`1.0 -> 1.4–2.0x`)**, and **panoramic multi-zone contrast reveals (up to `2.4x`)**—e.g., starting zoomed in on Subject A, pulling out to show the full contrast plate, then zooming into Subject B.

6. **Cohesive Editorial Collage World Gate (No Cheap Random 2D Cameos)**
   - **REJECT** jarring or random 2D stickman characters dropped into the editorial collage world where they look cheap or visually disconnected.
   - Format A Shorts default to **0 stickman narrator scenes** (100% cohesive mixed-media editorial collage). Any recurring host framing in Format B/C must match the editorial lighting, paper grain, and color palette cleanly.
   - All Google Flow plates must be prompted as visibly **paper-textured / editorial collage** (never photorealistic depictions of real people or fake news scenes) to remain cleanly under YouTube `AI use: No`.

7. **2D World Geometry, Destination-Aware Motion & Mobile Contrast Gate**
   - **REJECT 2D-ACROSS-Z-AXIS CROSSING:** Never pair a flat 2D side-view sprite sliding horizontally across a 1-point Z-axis vanishing-point road/track photo (`z_perspective`); require `flat_2d_side` plates.
   - Characters and objects must move *into/toward* their real destination with strong foreground-to-background contrast so every beat reads instantly on a phone screen.

8. **Literal Visual Gags & Zero Disembodied Props Gate**
   - **REJECT** static talking heads behind summary boxes and floating/disembodied props hovering over chests or foreheads.
   - Props must interact physically with hands, desks, or surfaces.

9. **Real Neck-Pinning, Head Sheets & 4-Layer Occlusion Gate**
   - Every recurring character uses ONE `2x2` or `3x2` flat-vector 2D head sheet (strictly chin-up, zero collars) sliced via `asset_qc.py slice-grid` and pinned to the body's real pixel neck (`use_neck_uv: true`, `lock_camera: true`).
   - Require `layer: 3` occluders whenever a character sits behind a desk, counter, window, or rail edge.

10. **Zero AI Text Props, Sparse Compulsory-3D Cards & Clean Reuse Gate**
    - Reject prompting Google Flow for readable receipts, contracts, IDs, phone screens, or signs (use procedural `cards[]` in Python—automatically rendered in compulsory 3D via `card_3d.py`—placed strictly in clear space `y <= 0.22` or open side zone, never overlapping a face).
    - **Reject text-box spam:** Keep motion cards sparse (only key numeric or diegetic beats—never put a text box on every scene).
    - Reject graphic rubber-stamp spam and back-to-back identical plate reuse without a deliberate camera zoom/reframe or panoramic pan. Flag any body sprite reused `> 3x` or hero prop reused `> 2x` in Format A.

## Step 2 - Output the Strict Verdict Format

Always begin your response with one exact top-line verdict so an automated agent can parse it reliably:

- `VERDICT: APPROVED` (if zero blocking gate failures exist; you may include up to 2 optional minor notes).
- `VERDICT: REVISE` (if any blocking failure exists).

When returning `VERDICT: REVISE`, output a concise numbered list of exact fixes formatted as:

1. `sXX` (Gate Name): What is broken and the exact replacement line, plate, rig, or kinetic motion instruction to fix it.
