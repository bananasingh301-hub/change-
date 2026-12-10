# Ground-Up Scene Director & Pre-Drive Mute-Test Audit Checklist

> **Purpose:** Reusable, topic-agnostic directorial ruleset and multi-subagent audit workflow for every Mixed-Media Kinetic Collage video. Technical validators (`validate_blueprint.py`, `anti_slop_gates.py`) catch geometry, collision, watermark, and subtitle bugs—**this checklist enforces real storytelling, visual gags, character banter, shot-scale variety, literal staging, and frame-by-frame visual clarity** so every scene hits hero-gag quality rather than falling back on boring textbook templates.

---

## Multi-Subagent Architecture (Build -> Audit -> Refine)

Never design, animate, and deliver in one uncritical pass. Every video MUST pass through **three distinct subagent gates**:

1. **Subagent 1 — Line-to-Scene Director (Stage 5, before prompts):** Builds each scene from the ground up from its single spoken line, enforcing literal nouns, plurality, visual gags/banter, shot-scale variety, and continuity.
2. **Subagent 2 — Asset Noun-Integrity Auditor (Stage 7.5, before animation):** Verifies every generated plate/sprite actually depicts the requested nouns, plurality, watermark cleanliness, and style cohesion before animation begins.
3. **Subagent 3 — Pre-Drive Mute-Test Story Critic (Stage 9.5, HARD BLOCKER before Drive upload):** Inspects 100% of rendered scenes (`25%` and `75%` frames) paired with their exact spoken lines and blocks Drive upload until every scene passes all 12 universal checks.

---

## Part 1: Ground-Up Scene Design Rules (Pre-Motion Checklist)

Run every single scene through these rules **before** writing `prompts.json` or `animation_blueprint.json`:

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

### 2. Comedy, Visual Gags & Pattern-Interrupt Quota (BAN Boring PowerPoint Mode)
- [ ] **3–4 Visual Gags / "Say A, Show B" Contrasts:** Never just illustrate nouns literally like a children's picture book. Pair deadpan/serious narration with petty, ironic, or exaggerated character acting (e.g., grand prestige line over frantic scrubbing; smug villain sipping coffee; devastating phone call reaction).
- [ ] **2–3 Character Banter / Reaction Bubbles (`comic_bubble`, 2–4 words max):** Give characters punchy on-screen attitude (`"NO WAY"`, `"SCOOPED."`, `"ARE YOU SERIOUS"`, `"FREE LUNCH"`) placed cleanly beside/above the head without touching eyes/mouths.
- [ ] **At Least 1 Tight Deadpan Reaction Slam (`<= 1.0s`, zoom `1.35–1.50`):** Cut straight into an unblinking, panicked, or smug face to land a comedic beat.
- [ ] **At Least 1 Rapid-Fire Escalation Beat & 1 Hard Silence Drop:** Break flatline pacing with a quick `0.6–0.9s` multi-cut escalation sequence and flag at least 1 hard `0.3–0.8s` BGM silence drop right before the midpoint twist or final punchline.

### 3. Dynamic Shot-Scale & Camera-Zoom Grammar
Stop stamping every character at the exact same bottom-center `world_h: 0.42` framing. Deliberately vary shot size and camera moves across consecutive scenes:
- [ ] **Speaker / Reaction Zoom-In:** When a character speaks, schemes, realizes something, or delivers a punchline, **zoom in tighter** (`1.00 -> 1.25–1.40` or closer framing `world_h: 0.44–0.50`) so their facial expression owns the frame.
- [ ] **Zoom-Out Context Reveal:** Start zoomed in on a person, hand, price tag, or doorway (`1.48–1.58`), then **pull out to `1.00`** to reveal the full shop, crowded street, packed warehouse, or chaos around them.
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

## Part 3: Mandatory Independent Subagent Pre-Drive Audit (Stage 9.5 — HARD BLOCKER)

**ZERO SELF-AUDITING ALLOWED:** The producer/animator agent that built `animation_blueprint.json` is **strictly forbidden** from approving its own rendered video. Before uploading `final.mp4` to Google Drive (`Video_Pipeline/outbox/`), the producer MUST:

1. Run `anti_slop_gates.py check-blueprint` (all 12 universal gates = `0 error(s)`) and `anti_slop_gates.py qa-sheets` (`25%` and `75%` frames across **100% of scenes**, zero skipped scenes).
2. Spawn an **independent critic subagent** (`invoke_subagent`, role: `"Post-Render Video Critic"`, using the `post-render-critic` skill) and pass it:
   - The exact paths to all `qa_100pct_batch_*.png` contact sheets.
   - Every scene's `id`, `[start..end]`, and exact spoken line from the script/blueprint.
3. Wait for the independent subagent to visually inspect **every single scene** via `view_file` against all **12 Universal Post-Render Audit Checks** below and return a per-scene audit table plus a verbatim **`VERDICT: APPROVED`** or **`VERDICT: REJECTED`** receipt.
4. **Hard Blocker:** If the critic returns `VERDICT: REJECTED` (or flags even 1 defect), fix every flagged scene, re-render, regenerate `qa_100pct_batch_*.png`, and re-run the independent critic subagent until it returns verbatim **`VERDICT: APPROVED`**.

| # | Universal Audit Check | Pass Criteria (Zero Exceptions) |
|---|-----------------------|---------------------------------|
| 1 | **Mute Comprehension, Appeal & Visual Gags** | Watching on mute, a viewer immediately gets the spoken line's literal subject AND sees genuine comedic acting/banter/visual irony (3–4 visual gags + 2–3 short reaction bubbles — never a flat PowerPoint illustration). |
| 2 | **Head-to-Collar Tuck & Pose-Swap Scale** | Heads tuck flush over collars (`use_neck_uv: true`, `lock_camera: true`, zero hollow grey collar cavities, zero sideways detachment), consistent 2D heads (no mixed real faces), and multi-pose head sheets keep uniform head size across expressions. |
| 3 | **FX-to-Head Attachment & Contrast** | `comic_fx` (`sweat_drops`, `angry_steam`, `stars_above`, etc.) hug the head temples/crown cleanly — never floating far off to the side, never double-layered on top of a sprite's pre-drawn sweat, never rendered as unoutlined white dots, and never stamped over eyes/mouths. |
| 4 | **Markup-to-Text Precision** | Every red circle, underline, or strikethrough aligns pixel-exactly on its target word/line (always via `doc_card.annotations[]` with `line_idx` + `target_text`, never a guessed floating `ink_markup` slicing across adjacent lines or empty space). |
| 5 | **Camera-Zoom Hero Retention** | During camera zoom-ins or pans, all key hero props, characters, and reactions remain cleanly framed inside the active zoomed viewport (never pushed off the edge of the screen). |
| 6 | **Occluder Grounding & Zero Floating Cutouts** | Every `waist_up` or `thigh_up` character cutout is either grounded at the bottom edge of the frame (`y >= 0.96`) or cleanly masked behind a Layer 3 desk/counter/bench occluder — zero floating cut-off legs or torsos hovering in mid-air. |
| 7 | **Prop Layering, Scale & Visibility** | Key foreground props sit cleanly on the right layer (never buried behind an occluder, never pasted awkwardly across glass/windows, and scaled proportionally to the hand/table holding them). |
| 8 | **Zero Sprite, Card & Face Collisions** | Zero cards, speech bubbles, starbursts, or props overlapping faces/eyes/mouths; zero characters stacked horizontally on top of each other. |
| 9 | **Shot-Scale & Zoom Variety** | Clear variation across adjacent scenes (zoom-in on speaker/reaction, zoom-out to reveal space, macro inserts, wide group shots, deadpan reaction slam — never flat static framing across the whole video). |
| 10 | **Spatial & Motion Logic** | Characters and props move toward their real target on a matching location plate (zero indoor props on outdoor roads, zero horizontal 2D slides across deep Z-perspective plates). |
| 11 | **Zero Watermarks & Clean Keying** | 100% of plates are free of bottom-right Gemini 4-pointed stars or Flow `"AI"` badges; zero magenta `#FF00FF` fringes or dirty alpha halos around cutouts. |
| 12 | **100% Word-Synced Subtitles & Zero Scene Bleed** | Crisp subtitles are visibly rendered across 100% of scenes, stay strictly inside the safe lower-third band without clipping cards, and NEVER bleed stray words across a scene cut boundary (`build_subtitles.py --scenes`). |
