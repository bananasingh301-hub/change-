# Mixed-Media Kinetic Collage Video Pipeline — Canonical Rules (Single Source of Truth)

All brand docs, `.agents/skills/*/SKILL.md`, QA agents, and user skills MUST defer to this file for numeric limits, pacing, audio, and visual rules. Never duplicate conflicting thresholds elsewhere.

## 1. Formats & Hard Duration Caps
- **Format A (Shorts, 9:16, `1080x1920`):** Strictly **35–45s** (**95–130 spoken words**). Outro dead tail **`<= 0.25s`** (`tail_s: 0.20`).
- **Format B (Mid-Form, 16:9, `1920x1080`):** **1–5 min** (`260–850 words`, every 2 days).
- **Format C (Long-Form, 16:9, `1920x1080`):** **10 min** (`1,550–1,750 words`, every 4 days; unlocks 8+ min mid-roll ads).

## 2. Topic, Script & Storytelling Rules
- **Ultra-Popular + Hidden/Absurd Secret OR Absurd "What If" Hook:** Cover **incredibly popular subjects, people, brands, or world events** revealing a weird/absurd/hidden truth, OR high-concept **absurd "What If" scenarios** (e.g., world split in half, oceans draining overnight) alongside billionaire/ruler feuds and high-stakes survival. Challenge the viewer's curiosity/knowledge so they feel they know the subject yet are missing a secret. Never repeat a topic in `covered_topics.md`.
- **Thriller Urgency + Mandatory Emotion:** Frame every story with **suspense/thriller urgency** (high stakes, power, conflict, danger — never dry trivia) and weave in **genuine emotional beats** (fear, pride, humiliation, awe, betrayal).
- **Seamless Intertwined Flow (No Choppy Small Lines):** Intertwine clauses relentlessly (`because`, `which meant`, `so`, `until`, `while`, `yet somehow`)—never cut the script into robotic short sentences.
- **Mandatory Rehook Cadence:** Plant a sharp narrative rehook **every 5 seconds for the first 20 seconds**, and **every 10 seconds after 20 seconds**.
- **Seamless Replay Loop (Format A):** The final spoken line MUST grammatically and conceptually bridge directly back into the opening hook so the Short loops invisibly.
- **Enforced Multi-Voice TTS:** Every Format A Short MUST include **at least 1–2 distinct secondary character TTS voices** (`Charon`, `Fenrir`, `Kore`, `Aoede`) alongside `Puck` (3+ in Format B/C) so the video sounds alive and cinematic. Keep `[NARRATOR: ...]` / `[CHARACTER: ...]` tags clean (`animlib.align_words_to_script` strips them automatically).

## 3. Visual Pacing, Camera & Transition Rules (STRICT)
- **Visual Ceiling (FORBIDDEN > 2.0s):** No visual/scene may EVER exceed **2.0 seconds**.
- **Pacing Curve (Format A):**
  - **0:00–0:03 (Hook):** Visuals, camera angles, effects, or character actions change every **0.25–0.50s** (clean, uncluttered Frame 0 so eyes lock instantly onto the main subject; bright/colorful/absurd focal action).
  - **0:03–0:13:** Change every **1.0–2.0s**.
  - **0:13–End:** **<= 2.0s** baseline with **1.5s rapid bursts for 2–3s at 25%, 50%, and 75%** of the video.
- **Camera Angle Rule:** NEVER hold the same camera angle/framing for more than **3.0 seconds** (cut angle, zoom `1.4–2.4x`, or reframe).
- **Smooth Transitions:** Avoid jittery bare cuts where movement connects; use `zoom_in`, `zoom_out`, `whip_pan`, `whip_blur`, `flash_cut`, `paper_rip`, or `blur_cut` (`animlib.TRANSITIONS`).

## 4. Visual Craft, Animation & FX Rules
- **Paper-Textured Editorial Collage Plates (`AI use: No`):** ALL Google Flow plates MUST be visibly paper-textured editorial collage art—**NEVER photorealistic**.
- **No Fake 2D/3D Text Boxes:** Do NOT put text boxes/cards anywhere in the video unless strictly required for the single most important beat (`<= 1` per Short; uses `card_3d.py` when used).
- **Rich Prop Density & Main-Topic-Only Reuse:** Fill scenes with relatable, story-grounded props (never empty/bare frames; `max_anim` up to `5–6`). Never repeat filler props or background pics—**only the main topic, hero character, or `hero_prop: true` object may repeat**.
- **Animatable Prompting & Consistent Necks:** Always prompt Google Flow cutouts for clean silhouettes and easy animation (strictly chin-up heads on `2x2`/`3x2` head sheets, consistent collar cutoffs on bodies; `asset_qc.py` uses torso-centered collar detection).
- **Living Character, Prop & Real-World Animations:** Use `render.py` living character animation (`speaking: true` / `speaking_windows` for mouth/jaw bounce, automatic periodic eye-blink, synced body/head breath) + explicit prop/character motion and grounded real-world animations (swinging doors, rolling vehicles, flying/falling objects, paper flutter) in every beat.
- **Shock Gags & Signature Viral FX:** Include at least 1 visual gag / shock beat per Short using built-in engine FX: `paparazzi_flash`, `earthquake`, `red_string`, `speed_lines`, `vignette_pulse`, and temple-contact `comic_fx` (`sweat_drops`, `cry_streams`, `angry_steam`).
- **Universal Zero-Stickman Ban:** ALL formats (A, B, C) use **0 stickman narrator scenes** (100% cohesive editorial collage; zero stickman characters anywhere).

## 5. Audio Mastering & Policy Hygiene
- **Absurd/Expressive SFX + Clear Voice:** Punchy, comedic/absurd SFX synchronized to visual beats and rapid opening cuts, with crystal-clear voiceover (`merge_vo.py` at `-15 LUFS`/chunk, `<= 0.03s` Frame-0 lead).
- **Audio Mix Standard (`mix_audio.py`):** Master **`-14.0 ± 0.5 LUFS`**, true peak **`<= -1.0 dBTP`**, audible BGM bed **`-11.5 dB`** under VO (**`-8.0 dB`** open, **`-2.8 dB`** vocal pocket EQ dip at `2200 Hz`, `Q = 0.8`).
- **Pre-Publish:** Store Pixabay `.txt` licenses in `audio_library/licenses/` (or Epidemic Sound), upload **Unlisted** first to clear Copyright Check, log topic in `covered_topics.md`, and pin 1 sharp dilemma question in comments.
