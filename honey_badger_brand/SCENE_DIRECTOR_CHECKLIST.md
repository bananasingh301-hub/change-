# Ground-Up Scene Director & Pre-Drive Mute-Test Audit Checklist

> **Purpose:** Reusable, topic-agnostic directorial ruleset and multi-subagent audit workflow for every Mixed-Media Kinetic Collage video. Canonical numeric limits live in `GEMINI.md`.

## Multi-Subagent Architecture (Build -> Audit -> Refine)

Never design, animate, and deliver in one uncritical pass. Every video MUST pass through **three distinct subagent gates**:

1. **Subagent 1 — Line-to-Scene Director (Stage 5, before prompts):** Builds each scene from the ground up from its single spoken line, enforcing clean Frame-0 mid-action hook (cohesive `1.5–2.0s` 1-camera opening shot with `0.25–0.50s` internal kinetic sub-beats), `<= 2.0s` visual ceiling, real `<= 3.0s` camera angle changes (never fake `0.12x` zooms), full-body grounded characters + animatable props, mandatory character-speaking tight cuts, literal nouns, plurality, shock gags, readable FX density, smooth transitions, and continuity.
2. **Subagent 2 — Asset Noun-Integrity Auditor (Stage 7.5, before animation):** Verifies every generated plate/sprite actually depicts the requested nouns, plurality, full-body grounded characters (never waist-up floating torsos), consistent necks, animatable prop parts, watermark cleanliness, and paper-textured editorial cohesion before animation begins.
3. **Subagent 3 — Pre-Drive Mute-Test Story Critic (Stage 9.5, HARD BLOCKER before Drive upload):** Inspects 100% of rendered scenes (`25%` and `75%` frames) paired with their exact spoken lines and blocks Drive upload until every scene passes all 6 director checks.

## Part 1: Ground-Up Scene Design Rules (Pre-Motion Checklist)

### 0. Topic Saturation, Frame-0 Clutter-Free Hook & Pacing Curve Lock (Retention Gate)
- [ ] **Topic Research & Anti-Cliché Gate (`youtube_research.py`):** Lead with widely accepted famous things (monuments, historic places, wars, weird absurd rules, animal habits) revealing hidden secrets; if doing a What-If, blend **2 famous things into 1 absurd situation**. Reject if `recent_animated_shorts > 2` (6 months) OR `all_time_animated_explainers >= 5`. Set `meta.topic_research_verified: true`.
- [ ] **Clean, Clutter-Free Frame 0 (`t = 0.0s`):** Scene 1 (`s01`) MUST open **already mid-action** with clean focal isolation (`<= 3` actors, zero prop-over-head overlap) so eyes lock instantly onto the main subject. Hard ban on empty-room waits or stickman narrator intros.
- [ ] **Format A Pacing Curve (`GEMINI.md`):**
  - **0–3s Opening:** Cohesive `1.5–2.0s` 1-camera shot (NO chaotic `0.5s` plate spam) with real internal kinetic sub-beats (physical action, `split_fracture`, `recoil_blast`, camera punch, or FX spike) every **`0.25–0.50s`**.
  - **3–13s:** `1.0–2.0s` scenes -> **`<= 2.0s` hard ceiling everywhere** + **1.5s rapid bursts for 2–3s at 25%, 50%, and 75%**.
- [ ] **Real 3-Second Camera Angle Rule:** Never hold the same camera angle/framing for `> 3.0s`. Must change `camera_angle` (`wide`, `medium`, `closeup`, `low_angle`, `high_angle`, `over_the_shoulder`), switch to a genuinely distinct angle plate, or jump `>= 0.35x` in framing scale. Tiny `0.12x` slow zooms on the same flat plate do NOT count.
- [ ] **Zero Dead Outro Tail (`<= 0.25s`):** The final scene snaps cleanly within `0.20–0.25s` of the last spoken word (`tail_s: 0.20`) and bridges into the opening hook for a seamless replay loop.

### 1. Literal Noun, Plurality & Location-Cut Lock
- [ ] **Extract Mandatory Nouns & Verbs First:** Every concrete subject, location, object, and verb appears visibly on screen—never substitute a generic box or empty room.
- [ ] **Cut Plates When Location Changes:** Never spawn indoor props on an outdoor plate.
- [ ] **Respect Plurality Literally:** *"team"/"board"* -> multiple people; *"crowd"/"shoppers"* -> real multi-person crowd; *"court"* -> judge + bench + opposing sides.
- [ ] **Style Cohesion on Human Faces:** Never mix real photographic human faces next to 2D flat-vector cartoon heads.

### 2. Mandatory Multi-Voice Character Beat Sync, Procedural Physics & Readable Viral FX
- [ ] **Character-Speaking Visual Sync (MANDATORY for `runtime >= 8s`):** Every Format A Short includes **1–2 mandatory secondary character TTS voices** (`Charon`, `Fenrir`, `Kore`, `Aoede`). Whenever a character voice speaks, cut directly to a tight speaking shot (`1.4–2.0x`) with expression swap and `speaking: true` jaw/mouth bounce.
- [ ] **Procedural OpenCV/NumPy/SciPy Animation (`procedural_fx.py`):** Use `living_plate` (`cv2.remap` wind/water/foliage), `handheld_camera` (sway + impact spikes), `articulated_rig` (`frontal_run` / `standing_alive`), `split_fracture`, `recoil_blast` (damped-spring recoil + core glow + shockwave + ballistic sparks + rim-lighting), `smoke_plume`, and `ambient_motes` instead of cardboard sliding.
- [ ] **Shock Gags & Readable FX Cap:** Include at least **1 wow/shock/amazed visual gag** per Short, but keep heavy full-screen FX (`earthquake`, `paparazzi_flash`, `speed_lines`, `vignette_pulse`) to **`<= 45%` of scenes** and **`<= 2` per scene** so every frame stays readable. Temple-contact `sweat_drops` MUST anchor to the upper-right temple corner (never over the eyes).
- [ ] **Zero Fake 2D/3D Text Boxes:** Do NOT put text boxes/cards anywhere unless strictly required for the single most important beat (`<= 1` per Short).
- [ ] **Smooth Transitions:** Use `zoom_in`, `zoom_out`, `whip_pan`, `whip_blur`, `flash_cut`, `paper_rip`, or `blur_cut` so scene changes feel kinetic, never jittery.

### 3. Dynamic Shot-Scale, Animatable Props & Strict Reuse Caps
- [ ] Vary shot scales across consecutive scenes (panoramic `1.0–2.4x` contrast zooms, tight reaction punch-ins, macro inserts, wide groups).
- [ ] **Animatable-By-Design Props (`max_anim` up to 5–6):** Prompt props/vehicles so moving parts can be animated (cars with visible wheels, ships with propellers/funnels for `smoke_plume`, objects cleanly splittable via `split_fracture`). Zero prop-vs-head collisions (`> 35%` overlap forbidden).
- [ ] **Strict Reuse Caps (enforced by `validate_blueprint.py`):**
  - `hero_plate`: **max 1** plate per video, **max 2** uses in Format A, never back-to-back without a distinct angle.
  - `hero_prop`: **max 2** uses for `<= 15s` Shorts / **max 3** uses for 35–45s Format A.
  - Consecutive body-cutout repeats: **max 2** scenes in a row. Never repeat filler props or background pics.

### 4. Full-Body Grounded Characters, Consistent Necks & 4-Layer Occlusion
- [ ] **Full-Body Grounded Characters:** Prompt full-body head-to-toe characters grounded in the scene (never floating waist-up torsos) with consistent collar cutoffs and strictly chin-up 2D heads on `2x2`/`3x2` sheets (`head_w / shoulder_w` = `0.36–0.44`, `use_neck_uv: true`, `lock_camera: true`).
- [ ] Use `layer: 3` occluders behind desks/counters/bars and reject flat 2D sprites sliding across Z-axis vanishing-point roads.

## Part 2: Pre-Animation Asset Noun-Integrity Gate (Stage 7.5)
- [ ] Plurality matches spoken lines (real crowds/teams).
- [ ] Full-body grounded characters, consistent necks, & chin-up head sheets (`qc_01_heads_grid.png`, `qc_02_rig_mounts.png`).
- [ ] Animatable prop geometry (clean edges, wheels/propellers/splittable structures).
- [ ] 100% watermark-free bottom-right corners (`qc_03_plates_watermarks.png`) and visibly paper-textured editorial plates (NEVER photorealistic).

## Part 3: Mandatory Pre-Drive Mute-Test Frame-by-Frame Audit (Stage 9.5)

| # | Audit Check | Pass Criteria |
|---|-------------|---------------|
| 1 | **Frame-0 Hook, Pacing & Speaker Sync** | Clean clutter-free Frame 0 (cohesive `1.5–2.0s` 1-camera opening with `0.25–0.50s` internal kinetic beats, `<= 2.0s` ceiling everywhere); tight speaking cuts (`speaking: true`) on every character voice (`runtime >= 8s`). |
| 2 | **Full-Body Proportions, Necks & FX Contact** | Full-body grounded characters, flush collars (`head_w / shoulder_w` `0.36–0.44`), upper-right temple-contact `sweat_drops` (zero floating/eye-covering), zero prop-over-head overlap, zero watermarks. |
| 3 | **Real Camera Angles & Smooth Transitions** | Real angle/scale changes `<= 3.0s` (no fake `0.12x` zoom loops); virtual handheld camera; smooth transitions (`zoom_in`, `whip_pan`, `flash_cut`, `paper_rip`). |
| 4 | **Procedural Motion & Readable FX Density** | Living `cv2.remap` backgrounds/cloth, real physics (`split_fracture`, `recoil_blast`, `smoke_plume`, `articulated_rig`), heavy full-screen FX `<= 45%` of scenes (`<= 2`/scene). |
| 5 | **Strict Reuse Caps & Replay Loop End** | `hero_plate` <= 1 plate / <= 2 uses; `hero_prop` <= 2–3 uses; body repeat <= 2; `0` stickman scenes across all formats (A/B/C); `<= 0.25s` tail. |
| 6 | **Subtitle Sync & Text-Box Restraint** | Word-synced subtitles (`y = 0.74`) with zero leaked speaker/pause tags; `<= 1` overlay card per Short. |
