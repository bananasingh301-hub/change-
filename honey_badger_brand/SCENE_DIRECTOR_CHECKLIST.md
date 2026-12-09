# Ground-Up Scene Director & Pre-Drive Mute-Test Audit Checklist

> **Purpose:** Reusable, topic-agnostic directorial ruleset and multi-subagent audit workflow for every Mixed-Media Kinetic Collage video. Technical validators (`validate_blueprint.py`, `anti_slop_gates.py`) only catch code/geometry errors—**this checklist enforces real storytelling, shot-scale variety, literal staging, and frame-by-frame visual clarity** so every scene hits hero-gag quality rather than falling back on templates.

---

## Multi-Subagent Architecture (Build -> Audit -> Refine)

Never design, animate, and deliver in one uncritical pass. Every video MUST pass through **three distinct subagent gates**:

1. **Subagent 1 — Line-to-Scene Director (Stage 5, before prompts):** Builds each scene from the ground up from its single spoken line, enforcing literal nouns, plurality, shot-scale variety, and continuity.
2. **Subagent 2 — Asset Noun-Integrity Auditor (Stage 7.5, before animation):** Verifies every generated plate/sprite actually depicts the requested nouns, plurality, and detail before animation begins.
3. **Subagent 3 — Pre-Drive Mute-Test Story Critic (Stage 9.5, HARD BLOCKER before Drive upload):** Inspects 100% of rendered scenes (`25%` and `75%` frames) paired with their exact spoken lines and blocks Drive upload until every scene passes all 6 director checks.

---

## Part 1: Ground-Up Scene Design Rules (Pre-Motion Checklist)

Run every single scene through these rules **before** writing `prompts.json` or `animation_blueprint.json`:

### 1. Literal Noun, Plurality & Action Lock
- [ ] **Extract Mandatory Nouns & Verbs First:** Read the scene's spoken line in isolation. List every concrete subject, location, object, and verb. Every mandatory noun must appear visibly on screen—never substitute a generic box, empty room, or white text card.
- [ ] **Respect Plurality Literally:**
  - *"team"*, *"executives"*, *"committee"*, *"board"* -> stage **multiple people** around the table/room (never 1 person surrounded by empty chairs).
  - *"shoppers"*, *"crowd"*, *"customers"*, *"voters"* -> stage an **actual multi-person crowd** (never 1 lone runner/person).
  - *"three executives fired"* -> show **3 distinct figures/silhouettes**, not 1.
- [ ] **Stage Complete Environments & Counterparts:**
  - Courtroom / trial / hearing -> show **judge + bench + opposing sides** (never 1 shouting person with a floating gavel).
  - Purchase / transaction / sale / acquisition -> show **both buyer and seller** (or clear brand/country/rival visual cue for the buyer), not just one side sliding a box off-screen.
  - Print / media / documents (*"newspaper ads"*, *"classifieds"*, *"contract"*, *"ledger"*) -> show the **actual zoomed-in printed page/columns** as the visual stage, not a blank rolled paper behind a generic white box.

### 2. Dynamic Shot-Scale & Camera-Zoom Grammar
Stop stamping every character at the exact same bottom-center `world_h: 0.42` framing. Deliberately vary shot size and camera moves across consecutive scenes:
- [ ] **Speaker / Reaction Zoom-In:** When a character speaks, schemes, realizes something, or delivers a punchline, **zoom in tighter** (`1.00 -> 1.25–1.40` or closer framing `world_h: 0.46–0.54`) so their facial expression owns the frame.
- [ ] **Zoom-Out Context Reveal:** Start zoomed in on a person, hand, price tag, or doorway (`1.50–1.58`), then **pull out to `1.00`** to reveal the full shop, crowded street, packed warehouse, or chaos around them.
- [ ] **Macro Detail / Object Insert:** Cut to a tight zoomed-in photo/frame of the key object (newspaper classified ad, ticket, price tag, machine part, hand signing/paying) with zero talking head cluttering it.
- [ ] **Wide Multi-Person / Spatial Staging:** Pull back with smaller scaled characters (`world_h: 0.24–0.36`) when showing groups, rooms, or people moving through a real space.
- [ ] **No 3 Identical Shot Sizes in a Row:** Adjacent scenes must alternate shot scale (e.g., Macro Insert -> Tight Reaction -> Wide Crowd -> Top-Down Diagram).

### 3. Spatial Logic & Destination-Aware Motion
- [ ] **Move Subjects *Into* or *Toward* Their Real Destination:** If the line says people *"rushed into stores"*, animate the crowd moving **into the shop doorway** (or scaling/funneling through the entrance)—never sliding horizontally *past* the door and off the edge of the screen.
- [ ] **Ground Objects in Physical Contact:** Props (boxes, phones, envelopes, gavels, cash) must interact with hands, counters, or tables—never float disembodied in mid-air or rain directly onto a character's forehead.

### 4. Head-to-Body Proportion & Scale Calibration
- [ ] **No One-Size-Fits-All Head Scale:** Never hardcode the exact same `world_h` for every character's head. Measure `head_w / shoulder_w` visually on a test composite for each body rig before full render (target `0.36–0.44` for grounded editorial collage) so broad-shouldered figures never look pin-headed and slim figures never look bobble-headed.
- [ ] **Match Lighting & Edge Contrast:** Heads and bodies must share consistent scale weight, clean collar tuck, and crisp cutout drop shadows.

### 5. Figure-Ground Readability on Mobile (9:16 Phone Screen)
- [ ] **High Contrast for Focal Props:** Any moving focal object (vehicle on a map, product on a factory belt, object on a desk) must pop clearly against its plate. If a white sprite blends into a beige map or a dark prop blends into dark machinery, adjust plate contrast/blur/vignette, scale up the focal prop, and add bold route lines, origin/destination pins, or subtle outline/shadow separation.
- [ ] **Zero Colliding Graphics:** Never let a starburst, stamp, dust cloud, or falling prop overlap another text label, a face, or the subtitle band.

### 6. Anti-Repetition & Story Continuity
- [ ] **4-Scene Gag & Layout Cooldown:** Never repeat the same animation mechanic (e.g., `stack_pile`, map flyover, centered desk shot) within 4 scenes.
- [ ] **Hero Prop Cap (`<= 2x` per Short):** Never reuse the same prop sprite more than **2 times** across a 60s Short unless it is an explicit narrative callback with a completely different visual gag.
- [ ] **Strict Story Continuity:** Never put an item in a character's hands *before* the story says they bought/received it, and never recycle an old room when the script moves to a new company, country, or phase.

---

## Part 2: Pre-Animation Asset Noun-Integrity Gate (Stage 7.5)

Before writing `animation_blueprint.json`, inspect every generated image against its scene's noun checklist:
- [ ] Does every `"crowd"` / `"team"` asset actually contain **multiple people**?
- [ ] Does every `"newspaper"` / `"document"` / `"store"` plate actually show the **specific environment/medium** (readable layout/columns/shelves), not a generic blank prop?
- [ ] Does every product/brand prop clearly look like **what the script calls it** (not an unrecognizable generic box)?
- [ ] **Fail fast:** Reject and regenerate any failing asset *before* spending render time animating around it.

---

## Part 3: Mandatory Pre-Drive Mute-Test Frame-by-Frame Audit (Stage 9.5)

**HARD BLOCKER:** Never upload `final.mp4` to Google Drive (`Video_Pipeline/outbox/`) until a dedicated Critic pass audits **every single scene's `25%` and `75%` rendered frames** paired with its **exact spoken line** against these 6 checks:

| # | Audit Check | Pass Criteria |
|---|-------------|---------------|
| 1 | **Mute Comprehension** | Watching on mute, a viewer immediately understands the spoken line's literal subject, plurality, and action. |
| 2 | **Proportions & Rigging** | Heads match body shoulder width naturally; zero neck gaps; zero props/cards/envelopes overlapping faces or hands. |
| 3 | **Shot-Scale & Zoom Variety** | Clear variation across adjacent scenes (zoom-in on speaker/reaction, zoom-out to reveal space, macro inserts, wide group shots). |
| 4 | **Spatial & Motion Logic** | Characters and props move toward their real target (into doors, onto counters, into nozzles), not aimlessly past them. |
| 5 | **Zero Lazy Repetition** | No repeated gag mechanics, empty-chair templates, or recycled maps/boxes across nearby scenes. |
| 6 | **Subtitle-to-Scene Sync** | Visible subtitle words on both `25%` and `75%` frames belong strictly to *this* scene's spoken line (verified via forced word alignment, zero bleed from adjacent scenes). |

If **any** scene fails even 1 check: log the exact scene ID + defect, redesign/fix it, re-render, and re-audit the updated frames **before** uploading to Google Drive.
