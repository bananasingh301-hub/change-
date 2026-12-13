# Mixed-Media Kinetic Collage Video Pipeline — Canonical Rules (Single Source of Truth)

All brand docs, `.agents/skills/*/SKILL.md`, QA agents, and user skills MUST defer to this file for numeric limits, pacing, audio, and visual rules. Never duplicate conflicting thresholds elsewhere.

## 1. Formats & Hard Duration Caps
- **Format A (Shorts, 9:16, `1080x1920`):** Strictly **35–45s** (**95–130 spoken words**). Outro dead tail **`<= 0.25s`** (`tail_s: 0.20`).
- **Format B (Mid-Form, 16:9, `1920x1080`):** **1–5 min** (`260–850 words`, every 2 days).
- **Format C (Long-Form, 16:9, `1920x1080`):** **10 min** (`1,550–1,750 words`, every 4 days; unlocks 8+ min mid-roll ads).

## 2. Topic, Saturation & Storytelling Rules
- **Widely Accepted Famous Thing + Hidden/Weird/Absurd Secret (Primary Pillar):** Lead with things people already know and accept — **famous monuments, historic places, wars, iconic brands/rulers, weird absurd rules/laws, or bizarre hidden habits of animals** — revealing the hidden truth they never knew. Do **NOT** default to solo generic "What If" clichés (e.g., *"What if Earth stopped spinning?"*).
- **2-Famous-Things Blended "What If" (ONLY if doing a What-If):** Any What-If MUST collide **two famous people, places, or icons in one absurd high-stakes situation** (e.g., *"What if Kim Jong Un is stuck on a sinking boat with you?"* or *"What if Napoleon is your commander revolting against you?"*).
- **Mandatory Saturation Filter (`youtube_research.py`):** Always check `covered_topics.md` AND run 3 keyword searches via `youtube_research.py` before writing. Drop if **`> 2` animated/explainer Shorts in the last 6 months OR `>= 5` all-time animated explainers** exist on that angle. Set `meta.topic_research_verified: true` after passing.
- **Thriller Urgency + Mandatory Emotion:** Frame every story with **suspense/thriller urgency** (high stakes, power, conflict, danger — never dry trivia) and weave in **genuine emotional beats** (fear, pride, humiliation, awe, betrayal).
- **Seamless Intertwined Flow (No Choppy Small Lines):** Intertwine clauses relentlessly (`because`, `which meant`, `so`, `until`, `while`, `yet somehow`).
- **Mandatory Rehook Cadence:** Plant a sharp narrative rehook **every 5 seconds for the first 20 seconds**, and **every 10 seconds after 20 seconds**.
- **Seamless Replay Loop (Format A):** The final spoken line MUST grammatically and conceptually bridge directly back into the opening hook so the Short loops invisibly.
- **Enforced Multi-Voice TTS:** Every Format A Short MUST include **at least 1–2 distinct secondary character TTS voices** (`Charon`, `Fenrir`, `Kore`, `Aoede`) alongside `Puck` (3+ in Format B/C).

## 3. Visual Pacing, Real Camera Angles & Transitions (STRICT)
- **Visual Ceiling (FORBIDDEN > 2.0s):** No visual/scene may EVER exceed **2.0 seconds**.
- **Clean `0:00–0:03` Hook Pacing (Readable 1-Camera Shot + `0.25–0.50s` Internal Beats):**
  - Keep Frame 0 clean and uncluttered (`<= 3` independent actors) so eyes lock onto the main subject.
  - Do **NOT** spam 6 different background plates in 3 seconds. Hold **1 cohesive camera setup** (up to `1.5–2.0s`) while firing **real physical animation / camera punch / split-impact / FX sub-beats every `0.25–0.50s` inside the shot**.
- **Next 10s (`0:03–0:13`) & Rest:** Change every **1.0–2.0s** (`<= 2.0s` cap) with **1.5s rapid bursts for 2–3s at 25%, 50%, and 75%**.
- **Real Camera Angle Rule (`<= 3.0s`):** NEVER hold the same camera angle/framing for `> 3.0s`. Require **genuine perspective shifts** (`wide`, `low_angle`, `high_angle`, `over_the_shoulder`, `side_profile`, `close_up`, `macro`) or a substantial `>= 0.35x` shot-scale cut — NOT a tiny `0.12x` slow zoom on the exact same flat eye-level plate.
- **Smooth Transitions (`>= 25%`):** Use `zoom_in`, `zoom_out`, `whip_pan`, `whip_blur`, `flash_cut`, `paper_rip`, or `blur_cut` between connected beats without turning short cuts into continuous blur.

## 4. Full-Body Articulated Rigs, Procedural Physics & Visual Craft
- **Expressive Custom Character Poses + Prop-For-Everything Standard (FGtheexplainer / `#thehoodieguy` Craft):** The main character can be *anything* stylized in editorial collage — prompt **distinct, expressive full-body headless action poses** per story beat (pointing, holding, reacting, fleeing, gesturing — NEVER recycle one stiff hands-on-hips cutout across scenes or 1 scene apart) AND prompt a **dedicated `#FF00FF` prop for EVERY concrete object/action mentioned in the narration** (plus separate `#FF00FF` arm/hand cutouts or 2–3 pose `POSE_SEQUENCE` sheets whenever hand gestures matter). Use hip-pivot sealed `articulated_rig` (`frontal_run` strictly on symmetric front-facing poses; `POSE_SEQUENCE` for side-stride runs; `standing_alive` with organic body sway + breath). Auto-size heads from `neck_anchors.json` (`head_w / shoulder_w = 0.36–0.48`, hard ERROR `> 0.62`), with active head tilt/nod, `2.1s` blink cadence, and pose/mouth swaps (`POSE_SEQUENCE`) on speaking cuts.
- **Animatable-By-Design Props & Real Procedural Physics (OpenCV/NumPy/SciPy):**
  - Design every prop so its real-world moving parts can be animated (cars with clear wheels for rolling, ships with clear hull/propeller/funnel for rocking + multi-octave procedural noise `smoke_plume`, objects ready for `split_fracture` separation, damped-spring `recoil_blast` with ballistic sparks and warm rim-lighting flashes).
  - Use `living_plate` (`cv2.remap` sinusoidal mesh warp for flags, banners, water ripples, foliage, and clothes) + `ambient_motes` + `handheld_camera` (virtual camera push-ins, organic sway, and shockwave impact spikes).
- **Strict Reuse Caps (No Recycled Slideshows):** Max **1** `hero_plate: true` per Format A Short (max **2** uses total); max **2–3** uses for `hero_prop: true`; never repeat the exact same character body cutout `> 2` consecutive scenes; never repeat filler props.
- **No Collisions & Readable FX Density:** Never let moving props collide with character heads (`> 35%` overlap blocked by `validate_blueprint.py`). Include `>= 1` shock/viral FX beat, while capping heavy full-screen FX (`speed_lines`, `earthquake`, `paparazzi_flash`) to **`<= 45%` of scenes and `<= 2` per scene** so every frame stays crisp and readable.
- **Paper-Textured Editorial Collage Plates (`AI use: No`), Zero Fake Text Boxes (`<= 1` card), Compact Outer-Temple Teardrop `sweat_drops` (`0.40x` head height, strictly positive outer-temple offset so drops NEVER cover eyes or clip) & Universal Zero-Stickman Ban:** ALL plates visibly paper-textured editorial collage (NEVER photorealistic), `0` stickman scenes across all formats (A, B, C).

## 5. Audio Mastering & Policy Hygiene
- **Absurd/Expressive SFX + Clear Voice:** Punchy SFX synchronized to physical impacts and beats, with crystal-clear voiceover (`merge_vo.py` at `-15 LUFS`/chunk, `<= 0.03s` Frame-0 lead).
- **Audio Mix Standard (`mix_audio.py`):** Master **`-14.0 ± 0.5 LUFS`**, true peak **`<= -1.0 dBTP`**, audible BGM bed **`-11.5 dB`** under VO (**`-8.0 dB`** open, **`-2.8 dB`** vocal pocket EQ dip at `2200 Hz`, `Q = 0.8`).
- **Pre-Publish:** Store Pixabay `.txt` licenses in `audio_library/licenses/` (or Epidemic Sound), upload **Unlisted** first to clear Copyright Check, log topic in `covered_topics.md`, and pin 1 sharp dilemma question in comments.
