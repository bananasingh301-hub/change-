# Ground-Up Scene Director & Pre-Drive Mute-Test Audit Checklist

> **Purpose:** Reusable, topic-agnostic directorial ruleset and multi-subagent audit workflow for every Mixed-Media Kinetic Collage video. Canonical numeric limits live in `GEMINI.md`.

## Multi-Subagent Architecture (Build -> Audit -> Refine)

Never design, animate, and deliver in one uncritical pass. Every video MUST pass through **three distinct subagent gates**:

1. **Subagent 1 — Line-to-Scene Director (Stage 5, before prompts):** Builds each scene from the ground up from its single spoken line, enforcing clean Frame-0 mid-action hook (`0.25–0.50s` changes in 0–3s), `<= 2.0s` visual ceiling, `<= 3.0s` camera angle changes, mandatory character-speaking tight cuts, literal nouns, plurality, shock gags, viral FX, smooth transitions, rich props, and continuity.
2. **Subagent 2 — Asset Noun-Integrity Auditor (Stage 7.5, before animation):** Verifies every generated plate/sprite actually depicts the requested nouns, plurality, consistent necks, watermark cleanliness, and paper-textured editorial cohesion before animation begins.
3. **Subagent 3 — Pre-Drive Mute-Test Story Critic (Stage 9.5, HARD BLOCKER before Drive upload):** Inspects 100% of rendered scenes (`25%` and `75%` frames) paired with their exact spoken lines and blocks Drive upload until every scene passes all 6 director checks.

## Part 1: Ground-Up Scene Design Rules (Pre-Motion Checklist)

### 0. Frame-0 Clutter-Free Hook & Pacing Curve Lock (Retention Gate)
- [ ] **Clean, Clutter-Free Frame 0 (`t = 0.0s`):** Scene 1 (`s01`) MUST open **already mid-action** with clean focal isolation so eyes lock instantly onto the main subject (bright/colorful contrast or absurd physical action). Hard ban on empty-room waits or stickman narrator intros.
- [ ] **Format A Pacing Curve (`GEMINI.md`):** **0.25–0.50s** visual/angle/effect changes in first 3s -> **1.0–2.0s** for next 10s -> **`<= 2.0s` hard ceiling** (visuals `> 2.0s` are forbidden) + **1.5s rapid bursts for 2–3s at 25%, 50%, and 75%**.
- [ ] **3-Second Camera Angle Rule:** Never hold the same camera angle/framing for `> 3.0s`.
- [ ] **Zero Dead Outro Tail (`<= 0.25s`):** The final scene snaps cleanly within `0.20–0.25s` of the last spoken word (`tail_s: 0.20`) and bridges into the opening hook for a seamless replay loop.

### 1. Literal Noun, Plurality & Location-Cut Lock
- [ ] **Extract Mandatory Nouns & Verbs First:** Every concrete subject, location, object, and verb appears visibly on screen—never substitute a generic box or empty room.
- [ ] **Cut Plates When Location Changes:** Never spawn indoor props on an outdoor plate.
- [ ] **Respect Plurality Literally:** *"team"/"board"* -> multiple people; *"crowd"/"shoppers"* -> real multi-person crowd; *"court"* -> judge + bench + opposing sides.
- [ ] **Style Cohesion on Human Faces:** Never mix real photographic human faces next to 2D flat-vector cartoon heads.

### 2. Mandatory Multi-Voice Character Beat Sync, Shock Gags & Viral FX
- [ ] **Character-Speaking Visual Sync (MANDATORY):** Every Format A Short includes **1–2 mandatory secondary character TTS voices** (`Charon`, `Fenrir`, `Kore`, `Aoede`). Whenever a character voice speaks, cut directly to a tight speaking shot (`1.4–2.0x`) with expression swap and `speaking: true` jaw/mouth bounce.
- [ ] **Shock Gags & Signature Viral FX:** Include at least **1 wow/shock/amazed visual gag** per Short using built-in FX: `paparazzi_flash`, `earthquake`, `red_string`, `speed_lines`, `vignette_pulse`, and temple-contact `comic_fx` (`sweat_drops`, `cry_streams`, `angry_steam`).
- [ ] **Zero Fake 2D/3D Text Boxes:** Do NOT put text boxes/cards anywhere unless strictly required for the single most important beat (`<= 1` per Short).
- [ ] **Smooth Transitions:** Use `zoom_in`, `zoom_out`, `whip_pan`, `whip_blur`, `flash_cut`, `paper_rip`, or `blur_cut` so scene changes feel kinetic, never jittery.

### 3. Dynamic Shot-Scale, Rich Props & Main-Topic-Only Reuse
- [ ] Vary shot scales across consecutive scenes (panoramic `1.0–2.4x` contrast zooms, tight reaction punch-ins, macro inserts, wide groups).
- [ ] **Rich Prop Density (`max_anim` up to 5–6):** Fill scenes with relatable, animated story props and living character motion (no empty/frozen frames).
- [ ] **Main-Topic-Only Reuse:** Never repeat filler props or background pics across a 35–45s Short—ONLY the main topic, hero character, or explicitly tagged `hero_prop: true` object may repeat.

### 4. Head-to-Body Proportion, Consistent Necks & 4-Layer Occlusion
- [ ] **Consistent Necks (`use_neck_uv: true`, `lock_camera: true`):** Prompt consistent collar cutoffs on bodies (no bare neck stumps on some and none on others) and strictly chin-up 2D heads on `2x2`/`3x2` sheets (`head_w / shoulder_w` = `0.36–0.44`).
- [ ] Use `layer: 3` occluders behind desks/counters/bars and reject flat 2D sprites sliding across Z-axis vanishing-point roads.

## Part 2: Pre-Animation Asset Noun-Integrity Gate (Stage 7.5)
- [ ] Plurality matches spoken lines (real crowds/teams).
- [ ] Consistent necks & chin-up head sheets (`qc_01_heads_grid.png`, `qc_02_rig_mounts.png`).
- [ ] 100% watermark-free bottom-right corners (`qc_03_plates_watermarks.png`) and visibly paper-textured editorial plates (NEVER photorealistic).

## Part 3: Mandatory Pre-Drive Mute-Test Frame-by-Frame Audit (Stage 9.5)

| # | Audit Check | Pass Criteria |
|---|-------------|---------------|
| 1 | **Frame-0 Hook, Pacing & Speaker Sync** | Clean clutter-free Frame 0 (`0.25–0.50s` changes in 0–3s, `<= 2.0s` ceiling everywhere); tight speaking cuts (`speaking: true`) on every character voice. |
| 2 | **Proportions, Consistent Necks & FX Contact** | Flush collars (`head_w / shoulder_w` `0.36–0.44`), temple-contact `sweat_drops` (zero floating), zero watermarks. |
| 3 | **Camera Angles & Smooth Transitions** | No same angle `> 3.0s`; varied shot scale (`1.0–2.4x`) and smooth transitions (`zoom_in`, `whip_pan`, `flash_cut`, `paper_rip`). |
| 4 | **Rich Props & Living Motion** | Relatable animated props + living character motion (no bare/frozen frames); destination-aware movement. |
| 5 | **Zero Filler Reuse & Replay Loop End** | Only main topic / `hero_prop` repeats; `0` stickman scenes across all formats (A/B/C); paper-textured plates; `<= 0.25s` tail. |
| 6 | **Subtitle Sync & Text-Box Restraint** | Word-synced subtitles (`y = 0.74`) with zero leaked speaker/pause tags; `<= 1` overlay card per Short. |
