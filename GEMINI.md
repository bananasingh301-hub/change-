# Mixed-Media Photorealistic DSLR Video Pipeline — Canonical Rules (`GEMINI.md` Single Source of Truth)

All skills, QA subagents, and scripts in `bananasingh301-hub/change-` defer to this file. Never duplicate conflicting thresholds elsewhere.

---

## 1. Formats & Hard Duration Caps
- **Format A (Shorts, 9:16, `1080x1920`):** **35–58s** (**115–190 spoken words**, strictly under 60s Shorts cap). Outro dead tail **`<= 0.25s`** (`tail_s: 0.20`).
- **Format B (Mid-Form, 16:9, `1920x1080`):** **1–5 min** (`260–850 words`, every 2 days).
- **Format C (Long-Form, 16:9, `1920x1080`):** **10 min** (`1,550–1,750 words`, every 4 days).

## 2. Topic, Saturation & Storytelling Rules
- **Core Principle (Universal Recognition + Emotion/Wonder + Surprising Truth):**
  Focus every video on something **everyone already recognizes in `< 0.5s`** and already feels an emotion or natural curiosity about (frustration, amusement, wonder, fear, curiosity, or playful late-night overthinking) — revealing the weird, absurd, or eye-opening truth people encounter in everyday life or history without realizing it.
- **Mandatory 5-Topic Batch Diversity Rule (Best Variety — Zero Same-Formula Batches):**
  Whenever pitching topics (unless the user locked a single subject), always present **5 most probable hits** mixed across **at least 4 distinct categories**:
  1. **Weird, Absurd, or Unknown Facts About Famous People** (rulers, legends, global icons).
  2. **Iconic Places, Monuments, or Historical Wars / Events** (shocking hidden secrets, absurd rules, bizarre turning points).
  3. **Super-Relatable Everyday Questions & Shared Human Experiences** (daily objects, universal habits, social/school/life frustrations everyone immediately feels).
  4. **Familiar Animals & Nature Quirks** (recognizable creatures or natural behaviors hiding an absurd survival trick).
  5. **Playful "What If" & Absurd Collisions (CAPPED AT MAX 1–2 PER 5-TOPIC BATCH):** Never default to all "What If" topics or repeat the same headline formula (e.g., 3+ `"What Actually Happens If You..."` pitches in one batch).
- **Illustrative Pattern Examples ONLY — NEVER Use As-Is (Always Invent Fresh Topics):**
  The topics and scenarios below are **strictly illustrative examples of the pattern** — **NEVER pitch, copy, or reuse these example topics as-is** (unless the user explicitly asks for one). Every time you run topic selection, **invent 5 brand-new, diverse, ultra-common topics in this same spirit**, then produce the video from the approved fresh topic:
  - **Super-Common Everyday Questions & Shared Experiences:** Everyday things everyone notices, uses, or lives through and immediately wonders or feels strongly about — *examples only: why some trees grow tall while others stay short, everyday tech like laptops or phones, common daily habits, or universal school/life experiences like studying/homework, human evolution, or social dynamics*.
  - **Relatable Nature & Animals:** Familiar animals or natural behaviors everyone instantly recognizes that hide an absurd quirk or survival trick — *example only: snakes or everyday animal habits*.
  - **Famous People, Iconic Places, Wars & Absurd "What If" Collisions:** Weird unknown truths about famous figures, iconic places, or historic wars, plus occasional late-night overthinking collisions — *example only: "What if Kim Jong Un kidnaps you?"*.
- **User Topic Override (Zero Sticky Topic Lock-In):**
  - If the user explicitly asks for a specific subject (e.g., *"make a video about study"*), build fresh angles around **that exact requested subject** — never ignore their prompt.
  - When the user does **not** specify a subject, **never get stuck on `study` or any old/example topic** — always invent 5 completely fresh, diverse topics across new domains.
- **Science Rule:** Ban dry academic science/lab biographies; allow everyday, evolutionary, natural, or physical phenomena when super common, instantly relatable, emotional, and visual.
- **Saturation Filter (`youtube_research.py`) + Proven-Demand Outlier Priority:**
  - Check `covered_topics.md` AND run 3 keyword searches. Drop if `> 2` recent (6-month) animated Shorts OR `>= 5` all-time animated explainers exist on that exact angle (strict animation-specific matching so documentaries/news do not cause false positives). Set `meta.topic_research_verified: true`.
  - **Proven-Demand `1M+` Single-Video Outlier Rule:** If a topic has **only 1 lone (or 1–2) dedicated video(s)** and it reached **millions of views (`1M+`)** while staying under the saturation cap (`<= 2` recent 6-month animated Shorts and `< 5` all-time animated explainers), **prioritize and pick it as a top probable hit** (`[PROVEN DEMAND: 1M+ OUTLIER]`)—it signals proven viral demand that has not been consumed yet.
- **Hybrid Storytelling Engine (High-Suspense Emotional Stakes + Unbroken Clause-Welded Chain) & Independent `topic-script-director` QA Gate:**
  - **Complete High-Suspense Contradiction / Emotion Hook (First 3 Seconds, No Artificial Word Cap):** Open with a punchy, complete, dramatized statement that puts real emotional stakes (loyalty, pride, fear, power, survival, or absurd contradiction) on the table immediately—exaggerate the tension like a gripping storyteller, never a dry Wikipedia summary, and never artificially compress the opener to 8–12 words if it hurts clarity (zero leading dates/years; NEVER put a question after every narration line).
  - **Unbroken Clause-Welded Domino Chain (Zero Choppy Standalone Periods):** Blend suspenseful, emotional storytelling with `curiousmotions`-style breathless continuity—weld every beat into the next using forward-pulling connectors (`because`, `so when`, `which is why`, `except`, `as soon as`, `then`, `until`, `yet somehow`) so the viewer's brain never hits a dead full-stop exit. Even after a `[CHARACTER]` reaction interrupt, the next `[NARRATOR: Puck]` line MUST grammatically continue the chain (e.g., `Which should have ended it, except...`) instead of restarting with a flat standalone sentence.
  - **Double-Reversal Punchline Closer + Seamless Replay Loop:** Land Format A on a sharp two-step ironic payoff (`not only did... but...` or equivalent double-twist) that bridges grammatically straight back into the opening hook on replay.
  - **5-Micro-Detail Gate + Independent `topic-script-director` Subagent:** Include at least 5 concrete, drawable micro-details from verified sources and pass the independent `.agents/plugins/honey-badger-qa/agents/topic-script-director.md` QA subagent (`VERDICT: APPROVED`) on both Topic and Script instead of self-grading.
  - **Mandatory Multi-Voice TTS (Reaction-Only Secondary Voices):** `Puck` + **1–2 secondary character voices** (`Charon`, `Fenrir`, `Kore`, `Aoede`) in Format A (3+ in B/C). Secondary voices MUST only speak when genuinely needed for brief, visceral in-scene character reactions or orders—they MUST NEVER explain facts or handle exposition (all storytelling stays with `[NARRATOR: Puck]`). Zero digits, symbols, or em/en-dashes in spoken lines; disambiguate currency homophones explicitly.

## 3. Visual Pacing, Story-Driven Camera Choreography, Split-Screen & Transitions
- **Standard Visual Ceilings & Rich Animated Beat Allowances (Per Format):**
  - **Format A (Shorts):** Standard scenes **`<= 2.0s`**; rich animated beats **`2.0–3.5s`** (`hold_ceiling_s <= 3.5`).
  - **Format B (Mid-Form):** Standard scenes **`<= 3.5s`**; rich animated beats **`3.5–5.0s`** (`hold_ceiling_s <= 5.0`).
  - **Format C (Long-Form):** Standard scenes **`<= 4.5s`**; rich animated beats **`4.5–6.5s`** (`hold_ceiling_s <= 6.5`).
  - No static/idle hold may ever exceed the standard ceiling; rich holds (rolling bank balance/phone UI, icon thought-cloud build, Z-axis car drive, `SPRITE_SHEET` walk/action, `split_screen` call/parallel action, prop stack/pile) require continuous motion or internal micro-beats throughout.
- **0:00–0:03 Hook Velocity:** Clean, uncluttered Frame 0 (`<= 3` independent actors). Hold 1 cohesive camera setup while firing physical action, expression swap, virtual camera punch/pull-back (`camera.keys[]`), or FX sub-beats every **0.25–0.50s**.
- **Aggressive Camera-Angle Variety + Story-Driven `focus_target` (Zoom `1.0–3.2x`):**
  - Mix **`TOP_DOWN`**, **`OTS_BACK_OF_HEAD`**, **`CUTAWAY_CROSS_SECTION`**, **`low_angle`**, **`high_angle`**, **`side_profile`**, and native 2-way **`split_screen`** (horizontal/vertical panels for phone calls & parallel events).
  - Never leave a character scene dead-static at `1.0x`. Choreograph `camera.keys[]` to follow what the narration highlights using **`focus_target`** (`"<actor_id>:mouth"`, `":eyes"`, `":head"`, `":side"`, `"<prop_id>:center"`).
  - **Zero Ping-Pong Reuse:** Never repeat the exact same `(body_sprite, plate, camera_choreo_signature)` anywhere in a Format A Short; returning characters/plates MUST use a new pose / `SPRITE_SHEET` OR a genuinely distinct camera framing / `focus_target`.
  - **Hero Plate & Angle Caps:** Max 1 `hero_plate` per Format A Short (used in `<= 2` scenes). Never hold the same camera angle/framing beyond the format's rich ceiling (`3.5s` A / `5.0s` B / `6.5s` C).
- **Transitions:** Clean crisp hard cuts paired with smooth transitions (`blur_cut`, `smoke_wipe`, `zoom_in`, `zoom_out`, `whip_pan`, `whip_blur`, `flash_cut`, `paper_rip`) at major beats.

## 4. Visual World, Hybrid Motion & Diegetic VFX
- **Photorealistic DSLR World + Selective Character Blur (`plate_blur: "auto"`) + 3-Plane Occluders:**
  - ALL Layer 0 background plates MUST be **photorealistic DSLR real-world photographs** (24–35mm lens, natural lighting, zero people, zero text, oversized `1.3x–1.5x` headroom).
  - **Character in frame:** `render.py` automatically applies shallow-DoF background blur (`sigma = 4.8px`). **No character in frame:** stays **100% sharp DSLR** (`sigma = 0`).
  - Use **Layer 3 foreground occluders (`W3`)** strictly opt-in where natural framing adds depth (desk edges, foliage, vehicle hoods, window frames, blurred OTS shoulders) — **never** place low horizontal black rails/bars across Frame 0 (`s01`) or slicing off character feet/paws.
- **Strict 0–2 Focal Prop Cap + Optional 0–5 Diegetic UI/Bubbles + Grounded Physical VFX:**
  - Cap physical inanimate props to **0–2 essential story props per scene** (`MAX_FOCAL_PROPS_PER_SCENE = 2`).
  - Allow **0 to 5 optional story-native diegetic cards/bubbles per Format A Short** (`phone_ui`, `calendar_flip`, `calendar_grid`, `comic_bubble` icon equations, `doc_card`, `flip_counter`, `price_tag`, `vs_split`) — **ONLY when story-justified (never forced)**, and **max 1 text overlay per scene** (either 1 card OR 1 `pointer_label`—never both stacked on top of subtitles). Default flat UI; `"effect_3d": true` opt-in only.
  - Prefer grounded physical/diegetic VFX (`pointer_label`, `spinning_clock`, `target_reticle`, `smoke_plume` with `attach_to` landmark locking, `smoke_wipe`) over generic cartoon noise. Restrict `fire_aura` strictly to **literal fire, heat, explosion, or radiation** scenes (never generic hype).
- **Foreground Hand-Held & Pointing Cutouts (`W2H`) + Auto Bezel-Fit `phone_ui`:**
  - Use photorealistic foreground hands (`#FF00FF`) for hand-held blank-screen smartphones, holding documents/items, or frame-edge pointing arms over `Z_PERSPECTIVE` roads. **W2H Edge-Anchor & Single-Object Ownership:** Any cropped wrist/forearm edge on a `W2H` hand MUST pin flush to its matching frame edge (`wy >= 0.98` for bottom-cropped hands; zero floating half-cut sleeves mid-frame). If a `W2H` hand already holds an object (towel, phone, paper), **never** spawn a separate prop cutout of that same object in the same scene, and never cover `> 30%` of a live character behind it.
  - `asset_qc.py` (`detect_phone_screen_box`) + `render.py` detect the blank white screen rect on straight RGBA and composite `phone_ui` strictly inside the black phone bezel with zero overhang.
- **Hybrid Animation Split:**
  - **Procedural 2D (`PATH_MOVE`, `ROTATE_CENTER`, `PROP_REACT`, `living_plate`, physics FX):** Vehicles, planes, machines, objects, counters, maps. Must match plate `plate_motion_axis` (`X_LATERAL` broadside `s0 == s1` vs. `Z_PERSPECTIVE` vanishing-point exponential scaling).
  - **Full-Body `SPRITE_SHEET` (`3x3` talking/gesturing/tugging, `4x3` walking/running/sniffing/acting on `#FF00FF`):** Required for **ANY living character or animal** (humans, dogs, creatures) that walks, runs, sniffs, leaps, gestures, or tugs (reference-chained in Flow, sliced via `asset_qc.py slice-action-sheet`). **Ban single-frame `PATH_MOVE` sliding on `role: "character"` actors** (use `SPRITE_SHEET` or multi-frame `STEP_WALK` instead). **Relative Scale & Physical Contact:** Respect real-world relative `world_h` (adult human `0.65–0.80`, medium/large dog `0.32–0.44`, small hand prop `0.15–0.28`), and bake shared held/tugged objects cleanly into the action `SPRITE_SHEET` rather than tugging empty air.
- **16-State Expressive Eye & Mouth Acting (Strict Speaking-Window Lip-Sync & Drawn Opt-In Blinks):**
  - Use `4x4` head sheets covering: `neutral_listen`, `talk_open_mid`, `talk_open_wide`, `cute_sparkly`, `bloodshot_unhinged`, `tired_exhausted`, `angry_yell`, `side_eye_left`, `side_eye_right`, `shock_bug_eyed`, `smug_scheme`, `nervous_sweat`, `crying_devastated`, `confused_squint`, `greedy_starry`, `eyes_closed_blink` — plus optional `back_of_head` / `side_profile` head cutouts and progressive damage/age states.
  - **Strict Speaking-Only Lip-Sync:** Every speaking `character_head` MUST use **`speaking_windows: [[t0, t1]]`** matched strictly to that character's TTS block (never bare `speaking: true`, so narrator voiceover never moves character lips) with `>= 2` mouth/expression variants.
  - **Strict Drawn Opt-In Blinks:** Blinks are OFF by default (zero random timers, zero procedural eyelid smudges). Schedule `"blink_times": [0.65]` ONLY on deliberate acting beats, swapping strictly to the drawn `<prefix>_eyes_closed_blink` cell.
- **Grounded Bodies, Cropped-Body Bottom Pinning & Vision-Pinned Collar-Welded Heads:**
  - Bodies NEVER tilt or sway like a flag (`body_sway_deg = 0`). Standing characters use subtle vertical ribcage breathing only (`eval_grounded_breathing`), feet locked to `plate.ground_y` with directional shadows.
  - **Zero Floating Bodies or Top-Edge Clipping:** `asset_qc.py` (`detect_cropped_bottom`) + `validate_blueprint.py` hard-ERROR any cropped (`thigh_up`/`waist_up`) body placed at `wy < 1.00`, any full-body character floating above `ground_y`, and any non-occluder actor clipping off the top frame edge (`y0 < -0.03`).
  - **Exact Vision Collar Pinning (`qc_00_collar_grid.png`) + 6-Sheet Stage 7.5 QC Gate (`asset_qc.py build-sheets`) + True Chin-Locked Anchor (`detect_head_chin_anchor`):** In Stage 7.5, generate and verify all 6 QC sheets: `qc_00_collar_grid.png` (read exact `(neck_x, neck_y)` off the `0.02`-precision zoomed collar inset into `neck_anchors.json` / `neck_uv`), `qc_01_heads_grid.png` (16-state expression grid + chin dots + cell-16 corner watermark check), `qc_02_rig_mounts.png` (1:1 collar-weld check with **`neck_pad_frac = 0.0`**), `qc_03_plates_watermarks.png` (DSLR plates + 4x bottom-right corner watermark check), `qc_04_sprite_sheets.png` (sliced full-body `SPRITE_SHEET` foot-baseline + final-cell corner watermark check), and `qc_05_keyed_cutouts.png` (all single keyed character/prop/W2H cutouts on dark checkerboard to catch enclosed magenta holes/spill and cropped edges). Layer 2 heads (**`head_w / shoulder_w = 0.36–0.54`**, hard ERROR `> 0.64`) weld directly to the parent body's live screen collar pixel via **`compute_welded_collar_px`**. Never attach a Layer 2 head onto a full-body `SPRITE_SHEET` character.
- **Subtitles, FX Cap & Zero Stickmen:**
  - Word-synced bold white subtitles + thick dark outline + **`#FFD166` active yellow spoken word** + red highlight accent (`y = 0.74` Format A).
  - Cap heavy full-screen FX (`speed_lines`, `earthquake`, `paparazzi_flash`) to `<= 45%` of scenes (`<= 2`/scene). Compact outer-temple `sweat_drops` (`0.40x` head height, never covering eyes).
  - **0 stickman characters across ALL formats (A, B, C).**

## 5. Audio Mastering & Pre-Publish Hygiene
- **Voiceover (`tools/merge_vo.py`):** `-15 LUFS`/chunk, `<= 0.03s` Frame-0 lead, `<= 0.10s` final tail, 48 kHz mono PCM.
- **Audio Mix (`mix_audio.py`):** Master **`-14.0 ± 0.5 LUFS`**, true peak **`<= -1.0 dBTP`**, audible BGM bed **`-11.5 dB`** under VO (**`-8.0 dB`** open, **`-2.8 dB`** vocal pocket at `2200 Hz`, `Q = 0.8`), dynamic mood-matched BGM switching, punchy foley/SFX.
- **Pre-Publish:** Store audio licenses in `audio_library/licenses/`, upload **Unlisted** first for Copyright Check, log topic in `covered_topics.md`, and pin 1 sharp dilemma question (`pinned_comment.txt`).
