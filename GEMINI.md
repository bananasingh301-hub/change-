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
- **Script Craft & Mandatory Multi-Voice TTS (Channel Differentiator):**
  - Complete, informative direct-action first sentence (zero leading dates/years; NEVER put a question after every narration line).
  - Thriller urgency + genuine emotional beats (fear, pride, humiliation, awe, betrayal) + intertwined causal flow (`because`, `which meant`, `so`, `until`, `while`, `yet somehow`).
  - Rehooks every **5s** (0–20s) and every **10s** (20s+). Format A final line bridges seamlessly back into the opening hook (replay loop).
  - **Mandatory Multi-Voice TTS:** `Puck` + **1–2 secondary character voices** (`Charon`, `Fenrir`, `Kore`, `Aoede`) in Format A (3+ in B/C). Zero digits, symbols, or em/en-dashes in spoken lines.

## 3. Visual Pacing, Camera & Transitions
- **Standard Visual Ceiling (`<= 2.0s`) + Rich Animated Beat Allowance (`2.0–3.5s`):**
  - Standard scenes stay **`<= 2.0s`** (no static/idle hold may ever exceed 2.0s).
  - **Rich animated beats** (rolling bank balance/phone UI, icon thought-cloud build, Z-axis car drive, `SPRITE_SHEET` walk/action, prop stack/pile) may hold **`2.0–3.5s`** as long as continuous motion or internal micro-beats fire throughout.
- **0:00–0:03 Hook Velocity:** Clean, uncluttered Frame 0 (`<= 3` independent actors). Hold 1 cohesive camera setup while firing physical action, expression swap, virtual camera punch/pull-back, or FX sub-beats every **0.25–0.50s**.
- **Real Camera Angle Rule (`<= 3.5s`):** Never hold the same camera angle/framing `> 3.5s` — require genuine perspective shifts (`wide`, `low_angle`, `high_angle`, `over_the_shoulder`, `side_profile`, `close_up`, `macro`) or `>= 0.35x` shot-scale jumps across oversized (`1.3x–1.5x`) plates.
- **Transitions:** Clean crisp hard cuts paired with smooth transitions (`blur_cut`, `zoom_in`, `zoom_out`, `whip_pan`, `whip_blur`, `flash_cut`, `paper_rip`) at major beats.

## 4. Visual World, Hybrid Motion & `@curiousmotions` Craft
- **Photorealistic DSLR World + Selective Character Blur (`plate_blur: "auto"`):**
  - ALL Layer 0 background plates MUST be **photorealistic DSLR real-world photographs** (24–35mm lens, natural lighting, zero people, zero text, oversized `1.3x–1.5x` headroom).
  - **Character in frame:** `render.py` automatically applies a light shallow-DoF background blur (`sigma = 4.8px`) so 100% of viewer focus snaps onto the character.
  - **No character in frame:** Establishing, vehicle, machine, object, and map shots stay **100% sharp photorealistic DSLR** (`sigma = 0`).
- **Strict 0–2 Focal Prop Cap + Optional 0–5 Diegetic UI/Bubbles (Never Forced):**
  - Cap physical inanimate props to **0–2 essential story props per scene** (`MAX_FOCAL_PROPS_PER_SCENE = 2`).
  - Allow **0 to 5 optional story-native diegetic cards/bubbles per Format A Short** (`phone_ui`, `calendar_flip`, `calendar_grid`, `comic_bubble` icon equations, `doc_card`, `flip_counter`, `price_tag`, `vs_split`) — **ONLY when the story genuinely needs them (never forced, never generic caption boxes)**. Default to crisp flat UI; set `"effect_3d": true` only if 3D extrusion is explicitly desired.
- **Foreground Hand-Held & Pointing Cutouts (`W2H`):**
  - Use photorealistic foreground hands (`#FF00FF`) for hand-held blank-screen smartphones (compositing `phone_ui` cleanly on screen), holding letters/cash/food, or frame-edge pointing arms over `Z_PERSPECTIVE` roads.
- **Hybrid Animation Split:**
  - **Procedural 2D (`PATH_MOVE`, `ROTATE_CENTER`, `PROP_REACT`, `living_plate`, physics FX):** Vehicles, planes, machines, objects, counters, maps. Must match plate `plate_motion_axis`:
    - `X_LATERAL`: 90° broadside horizontal road/sky + side-profile cutout translating across X (`s0 == s1`).
    - `Z_PERSPECTIVE`: Vanishing-point road receding into depth + front/rear/3-4 cutout scaling exponentially along Z (`eval_z_perspective_path`).
  - **Full-Body `SPRITE_SHEET` (`3x3` talking/gesturing, `4x3` walking/running/acting on `#FF00FF`):** Specifically for human actions that cannot be procedurally rigged. Always reference-chain secondary sheets in Flow to the character's base sheet. Sliced via `asset_qc.py slice-action-sheet`.
- **16-State Expressive Eye & Mouth Acting (Crisp Pose Swaps, Zero Rubbery Stretch):**
  - Use `4x4` or `4x3` head sheets covering: `neutral_listen`, `talk_open_mid`, `talk_open_wide`, `cute_sparkly`, `bloodshot_unhinged`, `tired_exhausted`, `angry_yell`, `side_eye_left`, `side_eye_right`, `shock_bug_eyed`, `smug_scheme`, `nervous_sweat`, `crying_devastated`, `confused_squint`, `greedy_starry`, `deadpan_blank`.
  - Drive mouth/face acting via crisp **`POSE_SEQUENCE` sprite swaps** + subtle `±2.5°` head-nod micro-tilt + natural eye blinks (no rubbery vertical head squash/stretch).
- **Grounded Bodies & Vision-Pinned Collar-Welded Heads (Zero Flag Sway, Zero Magic Padding):**
  - Bodies NEVER tilt or sway like a flag (`body_sway_deg = 0`). Standing characters use subtle vertical ribcage breathing only (`eval_grounded_breathing`), feet locked with directional shadows.
  - **Exact Vision Collar Pinning (`qc_00_collar_grid.png`) + True Chin-Locked Anchor (`detect_head_chin_anchor`):** In Stage 7.5, read each headless body's exact `(neck_x, neck_y)` off the `0.02`-precision `qc_00_collar_grid.png` zoomed collar inset into `neck_anchors.json` / `neck_uv`, verify the 1:1 mount on `qc_02_rig_mounts.png`, and render with **`neck_pad_frac = 0.0`** (zero chest-sinking downward padding). Layer 2 heads (`head_w / shoulder_w = 0.36–0.54`, hard ERROR `> 0.64`) weld directly to the live screen-space collar pixel (`compute_welded_collar_px`). Never attach a Layer 2 head onto a full-body `SPRITE_SHEET` character.
- **Subtitles (Channel Differentiator), FX Cap & Zero Stickmen:**
  - Word-synced bold white subtitles + thick dark outline + **`#FFD166` active yellow spoken word** + red highlight accent (`y = 0.74` Format A).
  - Cap heavy full-screen FX (`speed_lines`, `earthquake`, `paparazzi_flash`) to `<= 45%` of scenes (`<= 2`/scene). Compact outer-temple `sweat_drops` (`0.40x` head height, never covering eyes).
  - **0 stickman characters across ALL formats (A, B, C).**

## 5. Audio Mastering & Pre-Publish Hygiene
- **Voiceover (`tools/merge_vo.py`):** `-15 LUFS`/chunk, `<= 0.03s` Frame-0 lead, `<= 0.10s` final tail, 48 kHz mono PCM.
- **Audio Mix (`mix_audio.py`):** Master **`-14.0 ± 0.5 LUFS`**, true peak **`<= -1.0 dBTP`**, audible BGM bed **`-11.5 dB`** under VO (**`-8.0 dB`** open, **`-2.8 dB`** vocal pocket at `2200 Hz`, `Q = 0.8`), dynamic mood-matched BGM switching, punchy foley/SFX.
- **Pre-Publish:** Store audio licenses in `audio_library/licenses/`, upload **Unlisted** first for Copyright Check, log topic in `covered_topics.md`, and pin 1 sharp dilemma question (`pinned_comment.txt`).
