# Mixed-Media Kinetic Video Pipeline — Canonical Rules (`GEMINI.md` Single Source of Truth)

All skills, QA subagents, and scripts in `bananasingh301-hub/change-` defer to this file. Never duplicate conflicting thresholds elsewhere.

---

## 1. Formats & Hard Duration Caps
- **Format A (Shorts, 9:16, `1080x1920`):** Strictly **35–45s** (**95–130 spoken words**). Outro dead tail **`<= 0.25s`** (`tail_s: 0.20`).
- **Format B (Mid-Form, 16:9, `1920x1080`):** **1–5 min** (`260–850 words`, every 2 days).
- **Format C (Long-Form, 16:9, `1920x1080`):** **10 min** (`1,550–1,750 words`, every 4 days).

## 2. Topic, Saturation & Storytelling Rules
- **Widely Accepted Famous Thing + Hidden/Weird/Absurd Secret (Primary):** Famous monuments, places, wars, iconic rulers/brands, weird rules/laws, or bizarre animal habits revealing a hidden truth. Do NOT default to solo generic "What If" clichés.
- **2-Famous-Things Blended "What If" (ONLY if doing a What-If):** Collide two famous people, places, or icons in one absurd high-stakes situation.
- **Saturation Filter (`youtube_research.py`):** Check `covered_topics.md` AND run 3 keyword searches. Drop if `> 2` animated/explainer Shorts in last 6 months OR `>= 5` all-time animated explainers exist. Set `meta.topic_research_verified: true`.
- **Script Craft:**
  - Complete, informative direct-action first sentence (zero leading dates/years; NEVER put a question after every narration line).
  - Thriller urgency + genuine emotional beats (fear, pride, humiliation, awe, betrayal) + intertwined causal flow (`because`, `which meant`, `so`, `until`, `while`, `yet somehow`).
  - Rehooks every **5s** (0–20s) and every **10s** (20s+). Format A final line bridges seamlessly back into the opening hook (replay loop).
  - **Mandatory Multi-Voice TTS:** `Puck` + **1–2 secondary character voices** (`Charon`, `Fenrir`, `Kore`, `Aoede`) in Format A (3+ in B/C). Zero digits, symbols, or em/en-dashes in spoken lines.

## 3. Visual Pacing, Camera & Transitions (STRICT)
- **Visual Ceiling (FORBIDDEN `> 2.0s`):** No scene may EVER exceed **2.0 seconds** across all formats.
- **0:00–0:03 Hook Velocity:** Clean, uncluttered Frame 0 (`<= 3` independent actors). Hold 1 cohesive camera setup while firing physical action, expression swap, virtual camera punch/pull-back, or FX sub-beats every **0.25–0.50s** (do not spam chaotic random plate swaps).
- **0:03–End:** **1.0–2.0s** scenes (`<= 2.0s` cap) with **1.5s rapid bursts for 2–3s at 25%, 50%, and 75%**.
- **Real Camera Angle Rule (`<= 3.0s`):** Never hold the same camera angle/framing `> 3.0s` — require genuine perspective shifts (`wide`, `low_angle`, `high_angle`, `over_the_shoulder`, `side_profile`, `close_up`, `macro`) or `>= 0.35x` shot-scale jumps across oversized (`1.3x–1.5x`) plates.
- **Smooth Transitions (`>= 25%`):** Use `zoom_in`, `zoom_out`, `whip_pan`, `whip_blur`, `flash_cut`, `paper_rip`, or `blur_cut`.

## 4. Visual World, Hybrid Motion & `@curiousmotions` Craft
- **Photorealistic DSLR World + Selective Character Blur (`plate_blur: "auto"`):**
  - ALL Layer 0 background plates MUST be **photorealistic DSLR real-world photographs** (24–35mm lens, natural lighting, zero people, zero text, oversized `1.3x–1.5x` headroom).
  - **Character in frame:** `render.py` automatically applies a light shallow-DoF background blur (`sigma = 4.8px`, configurable via `plate_blur`) so 100% of viewer focus snaps onto the character.
  - **No character in frame:** Establishing, vehicle, machine, object, and map shots stay **100% sharp, crisp photorealistic DSLR** (`sigma = 0`).
- **Strict 0–2 Focal Prop Cap (Zero Prop Bloat):**
  - Cap inanimate props to **0–2 essential story props per scene** (enforced by `validate_blueprint.py`). Never generate filler inanimate props (logs, random background objects) for every noun.
  - Carry comedic and dramatic energy through **expressive facial acting** and **clean character/vehicle motion**.
- **Hybrid Animation Split (Right Tool Per Action):**
  - **Procedural 2D (`PATH_MOVE`, `ROTATE_CENTER`, `PROP_REACT`, `living_plate`, physics FX):** Use for vehicles, planes, machines, objects, counters, and maps. Every moving vehicle/prop MUST declare and match its plate's `plate_motion_axis`:
    - `X_LATERAL`: Camera strictly 90° broadside to a horizontal road/runway/track + side-profile cutout translating cleanly across X.
    - `Z_PERSPECTIVE`: One-point vanishing-point road receding into depth + front/rear/3-4 cutout translating along Z with synchronized perspective scale (`eval_z_perspective_path`).
  - **Full-Body `SPRITE_SHEET` (`3x3` talking/gesturing, `4x3` walking/running/acting on `#FF00FF`):** Use specifically for human actions that cannot be procedurally rigged (walking, hand gestures, talking, sewing, snipping, pointing). Always reference-chain secondary sheets in Google Flow to the character's base sheet to lock face, outfit, and lighting. Sliced via `asset_qc.py slice-action-sheet` (torso-centered `cx`, foot-locked `foot_y`, directional cast shadow + boot AO).
- **16-State Expressive Eye & Mouth System (`4x3` or `4x4` Head Sheets):**
  - Replace generic 4-face sheets with rich 12–16 expression acting sheets covering: `neutral_listen`, `talk_open_mid`, `talk_open_wide`, `cute_sparkly`, `bloodshot_unhinged`, `tired_exhausted`, `angry_yell`, `side_eye_left`, `side_eye_right`, `shock_bug_eyed`, `smug_scheme`, `nervous_sweat`, `crying_devastated`, `confused_squint`, `greedy_starry`, `deadpan_blank`.
  - Sync `speaking: true` cuts to mouth-open pose alternation + subtle `2.1–3.2s` natural eye blinks.
- **Grounded Bodies & Permanent Collar-Welded Heads (Zero Flag Sway, Zero Flying Heads):**
  - Bodies NEVER tilt or sway like a flag (`body_sway_deg = 0`). Standing characters use subtle vertical ribcage breathing only (`eval_grounded_breathing`), feet locked to the floor with directional shadows.
  - Layer 2 detached heads (`head_w / shoulder_w = 0.36–0.48`, hard ERROR `> 0.62`) weld directly to the parent body's live rendered screen-space collar pixel (`compute_welded_collar_px`) in the same render pass — mathematically preventing flying/detaching heads. Every 2D headless body sprite must have a validated `neck_uv`. Never attach a Layer 2 head onto a full-body `SPRITE_SHEET` character.
- **FX Restraint, Text-Box Restraint & Zero Stickmen:**
  - Include `>= 1` shock/viral FX beat; cap heavy full-screen FX (`speed_lines`, `earthquake`, `paparazzi_flash`) to `<= 45%` of scenes (`<= 2`/scene). Keep `sweat_drops` compact (`0.40x` head height) on the outer temple (never covering eyes).
  - Keep `cards[]` to `<= 1` per Short (3D rendered via `card_3d.py`; zero AI-generated text on props).
  - **0 stickman characters across ALL formats (A, B, C).**

## 5. Audio Mastering & Pre-Publish Hygiene
- **Voiceover (`tools/merge_vo.py`):** `-15 LUFS`/chunk, `<= 0.03s` Frame-0 lead, `<= 0.10s` final tail, 48 kHz mono PCM.
- **Audio Mix (`mix_audio.py`):** Master **`-14.0 ± 0.5 LUFS`**, true peak **`<= -1.0 dBTP`**, audible BGM bed **`-11.5 dB`** under VO (**`-8.0 dB`** open, **`-2.8 dB`** vocal pocket at `2200 Hz`, `Q = 0.8`), dynamic mood-matched BGM switching, punchy SFX synced to cuts/gags.
- **Pre-Publish:** Store audio licenses in `audio_library/licenses/`, upload **Unlisted** first for Copyright Check, log topic in `covered_topics.md`, and pin 1 sharp dilemma question (`pinned_comment.txt`).
