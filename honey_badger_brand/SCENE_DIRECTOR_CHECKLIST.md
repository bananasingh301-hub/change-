# Ground-Up Scene Director & Pre-Drive Mute-Test Audit Checklist

> **Purpose:** Reusable, topic-agnostic directorial ruleset and multi-subagent audit workflow for every Mixed-Media Kinetic Collage video. Technical validator (`validate_blueprint.py`) catch geometry, collision, watermark, and subtitle bugs—**this checklist enforces real storytelling, Frame-0 mid-action hooks, character-speaking beat sync, visual gags, character banter, shot-scale variety, literal staging, and frame-by-frame visual clarity** so every scene hits hero-gag quality rather than falling back on boring textbook templates.

---

## Multi-Subagent Architecture (Build -> Audit -> Refine)

Never design, animate, and deliver in one uncritical pass. Every video MUST pass through **three distinct subagent gates**:

1. **Subagent 1 — Line-to-Scene Director (Stage 5, before prompts):** Builds each scene from the ground up from its single spoken line, enforcing Frame-0 mid-action opening, character-speaking tight cuts, literal nouns, plurality, visual gags/banter, shot-scale variety, and continuity.
2. **Subagent 2 — Asset Noun-Integrity Auditor (Stage 7.5, before animation):** Verifies every generated plate/sprite actually depicts the requested nouns, plurality, watermark cleanliness, and style cohesion before animation begins.
3. **Subagent 3 — Pre-Drive Mute-Test Story Critic (Stage 9.5, HARD BLOCKER before Drive upload):** Inspects 100% of rendered scenes (`25%` and `75%` frames) paired with their exact spoken lines and blocks Drive upload until every scene passes all 6 director checks.

---

## Part 1: Ground-Up Scene Design Rules (Pre-Motion Checklist)

Run every single scene through these rules **before** writing `prompts.json` or `animation_blueprint.json`:

### 0. Frame-0 Mid-Action & `2.0–2.5s` First-Cut Lock (Retention Gate)
- [ ] **Zero-Warmup Frame 0 (`t = 0.0s`):** Scene 1 (`s01`) MUST open **already mid-action** with the hero actor and absurd prop visibly on frame and moving within `0.0–0.15s`. Hard ban on empty-room waits, off-screen slide-in delays, slow static portrait zooms, or solo stickman narrator intros on `s01`.
- [ ] **Format A Scene Pacing (`2.0–2.5s`):** Every Format A scene—including `s01`—runs **`2.0s` to `2.5s`** (never over `2.5s`), hard-cutting cleanly to a contrasting shot scale.
- [ ] **Zero Dead Outro Tail (`<= 0.25s`):** The final scene must snap-cut within `0.20–0.25s` of the last spoken word—never hold a 1–2 second static frame after the punchline.

### 1. Literal Noun, Plurality & Location-Cut Lock
- [ ] **Extract Mandatory Nouns & Verbs First:** Read the scene's spoken line in isolation. List every concrete subject, location, object, and verb. Every mandatory noun must appear visibly on screen—never substitute a generic box, empty room, or white text card.
- [ ] **Cut Plates When Location Changes:** Never spawn indoor props (e.g., mop/bucket, desk, lab gear) on an outdoor road/sky plate just because two clauses sit in one sentence—cut to the matching environment plate whenever the physical setting changes.
- [ ] **Respect Plurality Literally:**
  - *"team"*, *"executives"*, *"committee"*, *"board"* -> stage **multiple people** around the table/room (never 1 person surrounded by empty chairs).
  - *"shoppers"*, *"crowd"*, *"customers"*, *"voters"* -> stage an **actual multi-person crowd** (never 1 lone runner/person).
  - *"three executives fired"* -> show **3 distinct figures/silhouettes**, not 1.
- [ ] **Style Cohesion on Human Faces (NO Mixed Real Faces + Cartoon Heads):** Never place real photographic human faces in the background of a scene where the lead has a 2D flat-vector cartoon head. Every visible human in a scene must wear a 2D flat-vector cartoon head, OR background figures must be faceless/blurred silhouettes.
- [ ] **Stage Complete Environments & Counterparts:**
  - Courtroom / trial / hearing -> show **judge + bench + opposing sides** (never 1 shouting person with a floating gavel).
  - Purchase / transaction / sale / acquisition -> show **both buyer and seller** (or clear brand/country/rival visual cue for the buyer), not just one side sliding a box off-screen.
  - Print / media / documents (*"newspaper ads"*, *"classifieds"*, *"contract"*, *"ledger"*) -> show the **actual zoomed-in printed page/columns** as the visual stage, not a blank rolled paper behind a generic white box.

### 2. Multi-Voice Character Beat Sync, Comedy & Pattern-Interrupt Quota
- [ ] **Character-Speaking Visual Sync (MANDATORY for Multi-Voice Interrupts):** Whenever a secondary character TTS voice (`Fenrir`, `Charon`, `Kore`, `Aoede`, etc.) speaks a line, **hard-cut directly to a tight speaking/reaction shot (`1.4–2.0x`)** on that exact character with a matching expression swap (smug, panicked, disgusted, deadpan) and optional 2–4 word `comic_bubble`. Never leave a wide establishing shot or an unrelated narrator visual running while a character speaks.
- [ ] **3–4 Visual Gags / "Say A, Show B" Contrasts:** Never just illustrate nouns literally like a children's picture book. Pair deadpan/serious narration with petty, ironic, or exaggerated character acting (e.g., grand prestige line over frantic scrubbing; smug villain sipping coffee; devastating phone call reaction).
- [ ] **2–3 Character Banter / Reaction Bubbles (`comic_bubble`, 2–4 words max):** Give characters punchy on-screen attitude (`"NO WAY"`, `"SCOOPED."`, `"ARE YOU SERIOUS"`, `"FREE LUNCH"`) placed cleanly beside/above the head without touching eyes/mouths.
- [ ] **At Least 1 Tight Deadpan Reaction Punch-In (zoom `1.50–2.00x`):** Cut or punch straight into an unblinking, panicked, or smug face to land a comedic beat.
- [ ] **At Least 1 Escalation Beat & 1 Hard Silence Drop:** Break flatline pacing with rapid visual micro-beats inside `2.0–2.5s` scenes and flag at least 1 hard `0.3–0.8s` BGM silence drop right before the midpoint twist or final punchline.

### 3. Dynamic Shot-Scale & Camera-Zoom Grammar
Stop stamping every character at the exact same bottom-center `world_h: 0.42` framing. Deliberately vary shot size and camera moves across consecutive scenes:
- [ ] **Panoramic / Multi-Zone Contrast Zoom Journey (`1.0–2.4x`):** Design a rich multi-subject plate placing contrasting elements on opposite sides (e.g., small underdog subject on the left vs. massive institution/force on the right). Start tightly zoomed in (`1.7–2.2x`) on Subject A -> zoom out to `1.0x` to reveal the full contrast -> zoom in (`1.7–2.2x`) on Subject B.
- [ ] **Deep Speaker / Reaction Zoom-In & Slow Pushes:** Mix smooth slow pushes (`1.00 -> 1.08`) with bold speaker/reaction punch-ins (`1.00 -> 1.45–2.00x`) so facial expressions own the frame—especially on every multi-voice character interrupt.
- [ ] **Macro-to-Wide Zoom-Out Reveal:** Start zoomed in tight (`1.55–2.20x`) on a person, hand, price tag, or doorway, then **pull out to `1.00`** to reveal the full room, crowd, or chaos.
- [ ] **Macro Detail / Object Insert:** Cut to a tight zoomed-in photo/frame of the key object (newspaper classified ad, ticket, price tag, machine part, hand signing/paying) with zero talking head cluttering it.
- [ ] **Wide Multi-Person / Spatial Staging:** Pull back with smaller scaled characters (`world_h: 0.24–0.36`) when showing groups, rooms, or people moving through a real space.
- [ ] **No 3 Identical Shot Sizes in a Row:** Adjacent scenes must alternate shot scale (e.g., Macro Insert -> Tight Reaction -> Wide Crowd -> Top-Down Diagram).

### 4. Spatial Awareness, Destination Motion & Zero Collisions
- [ ] **Move Subjects *Into* or *Toward* Their Real Destination:** If the line says people *"rushed into stores"*, animate the crowd moving **into the shop doorway** (or scaling/funneling through the entrance)—never sliding horizontally *past* the door and off the edge of the screen.
- [ ] **Zero Prop-on-Head, FX-on-Face, or Sticker-on-Building Collisions:** Never perch a background object on top of a character's head, never stamp `comic_fx` (sparkles, lightning, stars) over eyes/mouths (always anchor above the head crown or clearly to the side), and never paste a white-bordered cutout of a building on top of a photo of the same building.
- [ ] **Ground Objects in Physical Contact:** Props (boxes, phones, envelopes, gavels, cash) must interact with hands, counters, or tables—never float disembodied in mid-air or overlap another character's neck/shoulder.

### 5. Head-to-Body Proportion, Collar Tuck & Scale Calibration
- [ ] **Flush Collar Tuck (`use_neck_uv: true`, `lock_camera: true`):** Every 2D head must tuck deeply enough over the shirt collar rim (`neck_pad >= 0.036`) that **zero hollow grey/empty collar cavities** ever show beneath the chin, and `lock_camera: true` must be set so heads never detach sideways during pans/zooms.
- [ ] **No One-Size-Fits-All Head Scale:** Measure `head_w / shoulder_w` visually on a test composite for each body rig before full render (target `0.36–0.44` for grounded editorial collage) so broad-shouldered figures never look pin-headed and slim figures never look bobble-headed.

### 6. Figure-Ground Readability on Mobile (9:16 Phone Screen)
- [ ] **High Contrast for Focal Props:** Any moving focal object (vehicle on a map, product on a factory belt, object on a desk) must pop clearly against its plate.
- [ ] **Zero Colliding Graphics & 100% Word-Synced Subtitles:** Never let a starburst, stamp, dust cloud, or falling prop overlap a text label, face, or the subtitle band. Every video MUST render 100% word-synced `subtitles[]` (zero-subtitle renders are an automatic FAIL).

### 7. Anti-Repetition & Story Continuity
- [ ] **4-Scene Gag & Layout Cooldown:** Never repeat the same animation mechanic (e.g., `stack_pile`, map flyover, centered desk shot) within 4 scenes.
- [ ] **Hero Prop Cap (`<= 2x` per Short):** Never reuse the same prop sprite more than **2 times** across a 60s Short unless it is an explicit narrative callback with a completely different visual gag.
- [ ] **Strict Story Continuity:** Never put an item in a character's hands *before* the story says they bought/received it, and never recycle an old room when the script moves to a new company, country, or phase.

---

## Part 2: Pre-Animation Asset Noun-Integrity Gate (Stage 7.5)

Before writing `animation_blueprint.json`, inspect every generated image against its scene's noun checklist:
- [ ] Does every `"crowd"` / `"team"` asset actually contain **multiple people** with consistent 2D/editorial style (zero real photographic faces next to 2D cartoon heads)?
- [ ] Does every `"newspaper"` / `"document"` / `"store"` plate actually show the **specific environment/medium**, not a generic blank prop?
- [ ] Are **100% of plates completely free of bottom-right Gemini 4-pointed stars and Flow `"AI"` badges**?
- [ ] **Fail fast:** Reject and regenerate any failing asset *before* spending render time animating around it.

---

## Part 3: Mandatory Pre-Drive Mute-Test Frame-by-Frame Audit (Stage 9.5)

**HARD BLOCKER:** Never upload `final.mp4` to Google Drive (`Video_Pipeline/outbox/`) until a dedicated Critic pass audits **every single scene's `25%` and `75%` rendered frames** paired with its **exact spoken line** against these 6 checks:

| # | Audit Check | Pass Criteria |
|---|-------------|---------------|
| 1 | **Frame-0 Hook, Mute Comprehension & Character-Speaking Sync** | `s01` (`2.0–2.5s`) starts already mid-action at `t = 0.0s` (no empty-room wait or narrator intro). Every secondary character voice interrupt cuts to a tight `1.4–2.0x` shot of that speaking character with matching expression swap. Watching on mute, a viewer immediately gets each spoken line's literal subject AND sees genuine comedic acting/banter/visual irony. |
| 2 | **Proportions, Collar Tuck & Rigging** | Heads tuck flush over collars (zero hollow grey collar holes, zero sideways detachment), consistent 2D heads (no mixed real faces), zero FX/props colliding with eyes/mouths/heads, zero surviving corner watermarks. |
| 3 | **Shot-Scale & Zoom Variety** | Clear variation across adjacent scenes (deep `1.4–2.4x` zooms, panoramic multi-zone zoom-out/zoom-in journeys, slow pushes, macro inserts, wide group shots — never flat static framing across the whole video). |
| 4 | **Spatial & Motion Logic** | Characters and props move toward their real target on a matching location plate with clean separation (zero actors/props piled on top of each other, zero indoor props on outdoor roads). |
| 5 | **Zero Lazy Repetition & Crisp Snap-Cut End** | No repeated gag mechanics, empty-chair templates, or recycled maps/boxes across nearby scenes; final scene cuts cleanly within `<= 0.25s` of the last spoken word (zero dead tail). |
| 6 | **Subtitle Presence & Scene Sync** | Crisp subtitles are visibly rendered across 100% of scenes with zero stray words bleeding from neighboring scenes, zero currency/unit typos (`35lb` vs `35`), and zero clipped card borders. |

If **any** scene fails even 1 check: log the exact scene ID + defect, redesign/fix it, re-render, and re-audit the updated frames **before** uploading to Google Drive.


## Handcrafted / No-Slop Pre-Publish Hygiene & Visual Cohesion
- **First 3 Seconds = Direct Action & Instant Clarity:** Opening frames (`0:00–0:03`) must show direct physical action that any viewer understands instantaneously without reading dense text.
- **No Cheap Random 2D Stickman Cameos:** Do not drop random 2D stickman characters into the editorial collage world where they clash (`0` stickman scenes default in Format A; optional `0..3` in Format B and `0..6` in Format C only if visually cohesive).
- **Paper-Textured Editorial Plates (`AI use: No`):** Prompt all Google Flow plates as visibly paper-textured, editorial collage art—never photorealistic depictions of real people or fake news scenes.
- **Audio Licenses & Unlisted Check:** Save Pixabay `.txt` Content ID certificates in `audio_library/licenses/` (or use safelisted Epidemic Sound), upload every video **Unlisted** first for Studio Copyright Check, and pin **one sharp dilemma question** in the comments.
