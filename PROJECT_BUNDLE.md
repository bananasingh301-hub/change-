# Project & Skills Bundle — 2026-12-04_radio_vision

---

## GEMINI.md

`markdown
# The Honey Badger Pipeline — Master Orchestrator Rules (`GEMINI.md`)

Whenever the user says **"make a video"** (with or without a topic or format override), create `projects/<YYYY-MM-DD_slug>/` with a `state.json` checkpoint tracker and execute **Stages 1 through 9** sequentially. Always resume from the last completed stage in `state.json` if interrupted.

---

## Cost & Thinking-Effort Routing

- **Low Effort (Mechanical Stages — Stages 3, 4, 6 `/browser`, 7, 9):** Voiceover chunking/merging, Whisper + Rhubarb + script alignment, Google Flow `/browser` prompt submission & ZIP unpacking, watermark removal/asset copying, and local audio mixing.
- **Medium Effort (Creative & QA Stages — Stages 1, 2, 5, 8):** Topic research, script writing, 3-mode scene/prompt design, and batched Stage 8 `spatial-planner` / `animation_blueprint.json` / `visual-qa-director`.
- **High / Extra High Effort:** Reserved strictly for debugging pipeline Python code.

---

## Execution Mode Setting

- **DEFAULT (`BROWSER_GEMINI = false`)**: Execute `@topic-selector`, `@script-writer`, and `@designer` directly inside Antigravity using the local `.agents/skills/*/SKILL.md` skills (and `search_web` for Stage 1 research). Do NOT open `gemini.google.com` in the browser unless explicitly requested.
- **OPTIONAL OVERRIDE (`BROWSER_GEMINI = true`)**: Only if the user explicitly requests browser Gemini mode, run `@topic-selector`, `@script-writer`, and `@designer` via `/browser` on `https://gemini.google.com` (**Task Mode -> Model: Neon**).

---

## Workspace Map & Shared Assets

- `global_assets/narrator_poses/` — Pre-keyed 312-pose Hooded Stickman Narrator Library (`keyed/*.png`) + `manifest.json` indexed from `Sep 30 - 13_12` via `index_narrator.py` + `chroma.key_paper(clean_floor_shadow=True)` (`role: "narrator"`, `mouthless: false`). Strictly for `scene.narrator` (never `scenes[].actors[]`); intentional `hoodie_color` switches across beats/moods are allowed for visual retention.
- `global_assets/narrator/` — Optional mouthless poses + Rhubarb mouths (`A–H`, `X`), only needed if a pose explicitly sets `"mouthless": true`.
- `honey_badger_brand/` — Brand identity, `style_lock.md`, and `animation_pipeline.md`.
- `audio_library/` & `sound_design/` — Local SFX (`sfx/`), music (`music/`), ambience (`ambience/`), and `audio_library/manifest.json` (indexed via `index_library.py`).
- `tools/watermark_remover.py` — Auto-detects Gemini watermarks on plates (reverse alpha blend) and overwrites watermark boxes with solid flat `#FF00FF` on sprites (`--chroma-magenta`).
- `tools/merge_vo.py` — FFmpeg WAV stitcher that trims >0.25s silence gaps between chunks and normalizes to 48 kHz PCM.
- `scraper/` — Playwright browser automation & Google Vids voiceover recipe (`scraper_agent.py`, `recipes/google_vids_voiceover.json`). Google Flow uses Antigravity's native built-in `/browser` subagent instead.
- `.agents/skills/` — Local skill definitions and scripts (`topic-selector`, `script-writer`, `designer`, `animator`, `audio-designer`).
- `- `.agents/plugins/honey-badger-qa/` — Permanent independent read-only subagents (`spatial-planner` batched 3–4 `STAGE` scenes per call before animator; `visual-qa-director` batched per 4 scenes after `qa_sheets.py --batch`).

---

## Checkpoint Schema (`projects/<YYYY-MM-DD_slug>/state.json`)

Initialize and update `state.json` after every stage:

```json
{
  "slug": "YYYY-MM-DD_slug",
  "browser_gemini": false,
  "stage_1_done": false,
  "stage_2_done": false,
  "stage_3_done": false,
  "stage_4_done": false,
  "stage_5_done": false,
  "stage_6_done": false,
  "stage_7_done": false,
  "stage_8_done": false,
  "stage_9_done": false
}
```

---

## Stage 1 — Topic Selection (`topic-selector`)

1. By default (`BROWSER_GEMINI = false`), read and follow `.agents/skills/topic-selector/SKILL.md` directly inside Antigravity (using `search_web` for demand/trend validation). *(Only if `BROWSER_GEMINI = true` was explicitly requested: open `/browser` -> `https://gemini.google.com` -> **Task Mode** -> **Neon** -> invoke `@topic-selector`.)*
2. Research high-demand, low-competition topics per the skill rules.
3. From the ranked candidate table, select the `#1` greenlit topic with the highest demand/format-gap probability.
4. Save the full Winning Brief to `projects/<slug>/topic_brief.md` and mark `stage_1_done: true`.

---

## Stage 2 — Script Writing (`script-writer`)

1. By default (`BROWSER_GEMINI = false`), read and follow `.agents/skills/script-writer/SKILL.md` directly inside Antigravity using `projects/<slug>/topic_brief.md`. *(Only if `BROWSER_GEMINI = true`: invoke `@script-writer` in the `gemini.google.com` **Task Mode / Neon** session.)*
2. Verify the returned narration is **100% raw TTS-safe text**:
   - Zero headers, chapter titles, bold labels, or JSON
   - Zero digits (`0-9`)
   - Zero symbols (`$ % & @ / #`)
   - Zero em-dashes or en-dashes
   If any violations exist, prompt `@script-writer` to scrub them before continuing.
3. Save the clean script to `projects/<slug>/script.txt` and mark `stage_2_done: true`.

---

## Stage 3 — Voiceover Generation (Google Vids) & Merging

1. Split `projects/<slug>/script.txt` cleanly on paragraph boundaries if it exceeds Google Vids' per-clip character limit.
2. Run the Google Vids scraper (`scraper/scraper_agent.py`) / `/browser` workflow to generate and download all `.wav` voiceover chunks (`chunk_01.wav`, `chunk_02.wav`, ...) into `projects/<slug>/vo_chunks/`.
3. Merge and normalize all chunks into one continuous 48 kHz master voiceover file:
   ```bash
   python tools/merge_vo.py projects/<slug>/vo_chunks/ --out projects/<slug>/voiceover.wav
   ```
4. Mark `stage_3_done: true`.

---

## Stage 4 — Exact Word Timestamps (Whisper) & Script Alignment (Optional Rhubarb)

1. Run Whisper (word-level timestamps enabled) on `projects/<slug>/voiceover.wav` to produce `projects/<slug>/words_raw.json`, then align timestamps to `projects/<slug>/script.txt` (and `projects/<slug>/topic_brief.md` for canonical numbers/proper nouns) into `projects/<slug>/words.json`:
   ```bash
   python .agents/skills/animator/scripts/animlib.py align-words projects/<slug>/words_raw.json projects/<slug>/script.txt --brief projects/<slug>/topic_brief.md --out projects/<slug>/words.json
   ```
2. **Optional / Conditional Rhubarb Lip Sync:** Skip Rhubarb by default (and set `"lipsync": false` in `animation_blueprint.json`) because the 312-pose Hooded Stickman narrator library uses baked-in expressions (`mouthless: false`). Only run Rhubarb if a pose explicitly uses `"mouthless": true`:
   ```bash
   tools/rhubarb/rhubarb.exe -f json -d projects/<slug>/script.txt -o projects/<slug>/mouths.json projects/<slug>/voiceover.wav
   ```
   *(If recognition struggles on proper nouns/Indian names, fall back to `-r phonetic`.)*
3. Mark `stage_4_done: true`.

---

## Stage 5 — Visual Design (`designer`)

1. By default (`BROWSER_GEMINI = false`), read and follow `.agents/skills/designer/SKILL.md` directly inside Antigravity using `projects/<slug>/script.txt` and `projects/<slug>/words.json`. *(Only if `BROWSER_GEMINI = true`: open `/browser` -> `https://gemini.google.com` (**Task Mode / Neon**) -> invoke `@designer`.)*
2. Enforce **narrator-only library & Flow-generated story cast**:
   - **Never** write image prompts for the narrator — select all narrator poses strictly from `global_assets/narrator_poses/manifest.json` (allowing intentional `hoodie_color` switches across beats/moods for retention).
   - Generate ALL other visual assets in Google Flow via pure text prompts: unique per-scene `STAGE` plates (Template 1A — strictly 1 scene per plate), `FULL_ART` standalone plates (Template 1B, where story figures have bare round white heads and everyday attire), `#FF00FF` props/4-frame sheets (Template 3A), and `#FF00FF` story stickmen (Template 3B) with `"character_id"` locks on recurring characters.
   - Every scene must declare `"visual_mode": "STAGE" | "FULL_ART" | "NARRATOR_CUT"` (with `FULL_ART` having `actors: []` and `narrator.present: false`).
3. Extract and save two clean files into `projects/<slug>/`:
   - `scene_blueprint.json` (parse and validate valid JSON before proceeding)
   - `image_prompts.md` (Asset Registry + `STAGE`/`FULL_ART` plates + `#FF00FF` prop sprites + Template 3B plain story stickmen; zero narrator prompts)
4. Mark `stage_5_done: true`.

---

## Stage 6 — Image Generation (Google Flow)

1. Run the **entire workflow using Antigravity's native built-in `/browser` subagent** (do NOT use `scraper/` Playwright scripts for Flow): navigate to Google Flow, open a fresh Flow project, and configure generation settings once (matching aspect ratio and 2K resolution where available).
2. **Skip Narrator Prompts — Generate Everything Else in Flow:** Skip all narrator poses (`global_assets/narrator_poses/`). Queue every `STAGE` plate, `FULL_ART` plate, `#FF00FF` prop/4-frame sheet, and Template 3B plain non-hooded story stickman listed in `image_prompts.md`.
3. **No Reference Images:** Submit **pure text prompts only** — do **not** attach, upload, or reference any external images (`reference_sheet*.png`, character sheets, or other assets).
4. **Paste & Queue All Prompts 1-by-1 (No Per-Prompt Downloads):** Paste and submit every remaining unique positive prompt from `projects/<slug>/image_prompts.md` **1 by 1** into Flow in sequence without waiting to download individual images between prompts. Record the exact submission order -> `asset_id` mapping.
5. **Download Entire ZIP Folder & Unpack:** Once all queued generations finish, download the **entire project as a single `.zip` folder** in the native browser (do not download assets 1-by-1 or 4-at-a-time). Extract the ZIP, match each generated image to its exact `asset_id` (by prompt order / timestamp / visual check), and save them into `projects/<slug>/raw_assets/plates/<asset_id>.png` or `projects/<slug>/raw_assets/sprites/<asset_id>.png`.
6. If any asset is tagged `[MANUAL VISUAL CHECK]` (real-world landmarks), pause and display a summary gallery to the user for quick approval before proceeding.
7. Mark `stage_6_done: true`.

---

## Stage 7 — Watermark Removal, Chroma-Key Audit & Asset Staging

1. Run `watermark_remover.py` across `projects/<slug>/raw_assets/` and output cleaned images into `projects/<slug>/assets/` (`plates/` + `sprites/`):
   ```bash
   python tools/watermark_remover.py projects/<slug>/raw_assets/ --out projects/<slug>/assets/
   ```
   - **CRITICAL:** On `#FF00FF` sprite files, ensure watermark removal fills the watermark bounding box with solid flat `#FF00FF` (use `--chroma-magenta` for sprites if needed; never blurry grey/black inpainting) so chroma-keying never leaves a corner artifact.
2. Run `chroma.py check` on any newly generated `#FF00FF` narrator/character poses (if any override was ever added):
   ```bash
   python .agents/skills/animator/scripts/chroma.py check projects/<slug>/assets/sprites/<pose>.png
   ```
   Confirm `pass: true` (`solid_leak_pct < 0.002`, `edge_leak_pct < 0.05`) before continuing.
3. Copy **only the narrator poses referenced by `projects/<slug>/scene_blueprint.json`** from `global_assets/narrator_poses/keyed/` into `projects/<slug>/assets/narrator/` (plus `global_assets/narrator/` mouth assets only if any pose explicitly uses `"mouthless": true`) so `validate_blueprint.py` and `render.py --assets-dir projects/<slug>/assets` resolve all assets with zero missing-file errors. Story stickmen come from `projects/<slug>/assets/sprites/` (generated in Flow, never from `Sep 30 - 13_12`).
4. Mark `stage_7_done: true`.

---

## Stage 8 — 2.5D Animation & Silent Render (`animator`)

1. Follow `.agents/skills/animator/SKILL.md`:
   - Pre-key/slice any generated `#FF00FF` prop and Template 3B story stickman sprites via `chroma.py` (pre-keyed narrator poses in `assets/narrator/` are already ready).
   - **Batched Spatial Planner:** Skip `FULL_ART` and prop-free `NARRATOR_CUT` scenes (**0 calls**). Batch **3–4 `STAGE` scenes per call** (passing those 3–4 unique plates + their keyed sprites together) and invoke a fresh **`spatial-planner`** subagent (`.agents/plugins/honey-badger-qa/agents/spatial-planner.md`), returning a JSON array of `SpatialBlueprintSeed` objects.
   - Compile `projects/<slug>/animation_blueprint.json` from `scene_blueprint.json`, `SpatialBlueprintSeed`, script-aligned `words.json`, `"lipsync": false` by default (or `mouths.json` only if any pose is `mouthless: true`), unified two-color `subtitles[]` (`"style": "normal"`, `chip: null`, inline `highlight_words[]`, zero standalone `stamps[]`), and `projects/<slug>/assets/`.
2. Run hard deterministic validation (zero-token geometry, `FULL_ART` zero-overlay, `STAGE` non-frozen actor motion, narrator overlap <= 35% characters / <= 25% props, `narrator_poses/` ban in `actors[]`, `character_id` consistency lock, facing vectors, subtitle bounds):
   ```bash
   python .agents/skills/animator/scripts/validate_blueprint.py projects/<slug>/animation_blueprint.json --assets-dir projects/<slug>/assets
   ```
   Fix every `ERROR` until exit code is `0`.
3. Run per-scene half-res preview + batched Visual QA loop (max **2 retries**):
   ```bash
   python .agents/skills/animator/scripts/render.py projects/<slug>/animation_blueprint.json --assets-dir projects/<slug>/assets --scene sXX --scale 0.5 --out projects/<slug>/preview_sXX.mp4
   python .agents/skills/animator/scripts/qa_sheets.py projects/<slug>/preview_s01.mp4 projects/<slug>/preview_s02.mp4 projects/<slug>/preview_s03.mp4 projects/<slug>/preview_s04.mp4 --batch --blueprint projects/<slug>/animation_blueprint.json --out-prefix projects/<slug>/qa_b01
   ```
   Spawn a **fresh** **`visual-qa-director`** subagent (`.agents/plugins/honey-badger-qa/agents/visual-qa-director.md` — never `self`) on each 4-scene batch (`qa_bXX_contact.png` + selective `qa_sXX_onion.png` only for `PATH_MOVE`/`STEP_WALK`/`DISINTEGRATE` scenes) to emit `QAVerdict[]`. On `FAIL`, apply `patches[]`, re-validate, and re-render/re-check **only** the failed scenes in 1 fresh batch (max **2 retries**).
4. Once all scenes `PASS`, render the full silent video and export frame-snapped audio cues:
   ```bash
   python .agents/skills/animator/scripts/render.py projects/<slug>/animation_blueprint.json --assets-dir projects/<slug>/assets --out projects/<slug>/silent.mp4 --events projects/<slug>/events.json
   ```
5. Mark `stage_8_done: true`.

---

## Stage 9 — Sound Design, Mastering & Final Mux (`audio-designer`)

1. Ensure `audio_library/manifest.json` is up to date (run whenever new local files were added):
   ```bash
   python .agents/skills/audio-designer/scripts/index_library.py
   ```
2. Follow `.agents/skills/audio-designer/SKILL.md` to plan `projects/<slug>/audio_plan.json` strictly from `audio_library/manifest.json`, `projects/<slug>/events.json`, `projects/<slug>/words.json`, and `projects/<slug>/voiceover.wav`:
   - Select the best-matching local BGM, ambience, whooshes, and SFX using tags, intensity, duration, and least-recently-used rotation (`last_used_video`), varying reused SFX via `pitch_pct`, `pitch_jitter_pct`, `lowpass_hz`, `max_len_s`, and `reverb`.
   - Never leave `music` or `sfx` empty; never fetch external audio or synthesize fallbacks.
3. Render the `-14 LUFS / -1.0 dBTP` master and mux into the final video (`mix_audio.py` validates non-empty `music` + `sfx` and file existence before rendering):
   ```bash
   python .agents/skills/audio-designer/scripts/mix_audio.py projects/<slug>/audio_plan.json --vo projects/<slug>/voiceover.wav --out projects/<slug>/final_audio.wav --video projects/<slug>/silent.mp4 --out-video projects/<slug>/final.mp4
   ```
4. Inspect `projects/<slug>/final_audio_report.json` against all 10 audit checks. Fix and re-render if any check fails.
5. Update `audio_library/manifest.json` (`last_used_video`) and mark `stage_9_done: true`.
6. Deliver a completion report with paths to `projects/<slug>/final.mp4` and `projects/<slug>/final_audio_report.json`.
`

---

## projects/2026-12-04_radio_vision/state.json

`json
{
  "slug": "2026-12-04_radio_vision",
  "browser_gemini": false,
  "stage_1_done": true,
  "stage_2_done": true,
  "stage_3_done": true,
  "stage_4_done": true,
  "stage_5_done": true,
  "stage_6_done": true,
  "stage_7_done": true,
  "stage_8_done": true,
  "stage_9_done": true
}
`

---

## projects/2026-12-04_radio_vision/topic_brief.md

`markdown
# Topic Brief: Why Do You Turn Down the Radio to See Better?

## Candidate Evaluation Table

| Topic | Pillar | Track | YouTube & Thread Proof | Format Gap | Hook Score | Decision |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Why Do You Turn Down the Radio to See Better?** | Pillar 5: Universal Nostalgia & Unspoken Human Habits | Track 1 | High-engagement explainers on YouTube + viral `r/todayilearned` & `r/explainlikeimfive` threads | Existing videos are dry talking-head lectures or text slideshows; zero punchy 60s stickman simulation | 9/10 | **SELECTED (#1)** |
| **What Happens If You Hold In a Sneeze?** | Pillar 2: Awkward 3 AM Brain & Body Glitches | Track 1 | Popular medical YouTube explainers & Reddit threads (100 mph air, 5-24x pressure spike) | Strong, but slightly more common on Shorts than the radio-vision habit | 8/10 | Backup |
| **Can You Survive a Falling Elevator by Jumping?** | Pillar 1: Absurd Survival | Track 1 | MythBusters & classic YouTube physics videos; `r/AskPhysics` threads | Saturated across many animation channels | 7/10 | Rejected |

## Winning `script-writer` Brief

- **Topic Title:** Why Do You Turn Down the Radio to See Better?
- **Pillar:** Pillar 5 — Universal Nostalgia & Unspoken Human Habits ("Things Everybody Does, Nobody Explains Why")
- **Validation Proof:** Recurring viral curiosity across `r/todayilearned`, `r/explainlikeimfive`, and YouTube psychology explainers; most existing explanations are dry talking-head or stock-footage videos rather than a tight, visual 60-second stickman simulation.
- **Target Format:** **Format A (Short, ~55-60s, ~150-165 words)** — punchy second-person habit call-out, instant simulation, clear neuroscience breakdown, and deadpan twist.
- **Recommended Hook Type:** **Hook Type C: Universal Habit Call-Out** — Open mid-moment: you're lost at night looking for a house number, and your hand automatically reaches out to mute the car radio so your eyes can magically work better.
- **Verified Science / Psychology Fact Bank:**
  1. **Shared Executive Bandwidth ("Brain RAM"):** Even though your ears (auditory cortex) and eyes (visual cortex) have separate sensory hardware, higher-level processing—working memory and executive attention—is a single shared pool.
  2. **The Attention Bottleneck (Broadbent's Filter Model):** Attention acts like a narrow funnel. When a visual-spatial task spikes in difficulty (parallel parking, scanning dark street signs), your brain cannot process both streams deeply at once.
  3. **Neural Quieting of Hearing:** Brain-imaging studies show that when people focus intensely on a challenging visual task, neural activity in auditory sensory areas actually dips—your brain actively dials down sound to amplify spatial processing.
  4. **Multitasking Is Just Rapid Task-Switching:** On an empty highway, bouncing between music and driving is effortless. Under high cognitive load, rapid task-switching breaks down, so muscle memory kills the volume knob.
  5. **The Payoff / Loophole:** You aren't making your eyes sharper—you're freeing up mental bandwidth so your brain can actually interpret what your eyes are already seeing.
`

---

## projects/2026-12-04_radio_vision/script.txt

`text
You are lost on a dark street looking for a house number, and your hand automatically reaches out to mute the car radio. Your eyes do not have volume knobs, yet somehow turning down the music makes the numbers clearer. This is not a superstition, your brain is literally running out of memory.

Your ears and eyes use separate wiring, so music should not block your vision. The catch is that higher thinking shares one central processor. When you cruise down an empty highway, your brain casually bounces between the lyrics and the road like a bored juggler. The moment you squint into the dark for street signs, your visual workload spikes.

Attention works like a single lane funnel, not a highway. Brain scans show that when a visual puzzle gets hard, your brain physically dials down neural activity in your hearing centers to stop the overload. Multitasking is just rapid task switching, and your survival instincts refuse to risk a fender bender for a chorus.

You mute the radio to give your eyes the brain.
`

---

## projects/2026-12-04_radio_vision/words.json

`json
[
  {
    "word": "You",
    "start": 0.0,
    "end": 0.12
  },
  {
    "word": "are",
    "start": 0.12,
    "end": 0.24
  },
  {
    "word": "lost",
    "start": 0.24,
    "end": 0.54
  },
  {
    "word": "on",
    "start": 0.54,
    "end": 0.82
  },
  {
    "word": "a",
    "start": 0.82,
    "end": 0.9
  },
  {
    "word": "dark",
    "start": 0.9,
    "end": 1.14
  },
  {
    "word": "street",
    "start": 1.14,
    "end": 1.54
  },
  {
    "word": "looking",
    "start": 1.54,
    "end": 1.92
  },
  {
    "word": "for",
    "start": 1.92,
    "end": 2.14
  },
  {
    "word": "a",
    "start": 2.14,
    "end": 2.3
  },
  {
    "word": "house",
    "start": 2.3,
    "end": 2.54
  },
  {
    "word": "number,",
    "start": 2.54,
    "end": 2.86
  },
  {
    "word": "and",
    "start": 3.18,
    "end": 3.36
  },
  {
    "word": "your",
    "start": 3.36,
    "end": 3.46
  },
  {
    "word": "hand",
    "start": 3.46,
    "end": 3.74
  },
  {
    "word": "automatically",
    "start": 3.74,
    "end": 4.36
  },
  {
    "word": "reaches",
    "start": 4.36,
    "end": 4.7
  },
  {
    "word": "out",
    "start": 4.7,
    "end": 4.92
  },
  {
    "word": "to",
    "start": 4.92,
    "end": 5.08
  },
  {
    "word": "mute",
    "start": 5.08,
    "end": 5.28
  },
  {
    "word": "the",
    "start": 5.28,
    "end": 5.44
  },
  {
    "word": "car",
    "start": 5.44,
    "end": 5.6
  },
  {
    "word": "radio.",
    "start": 5.6,
    "end": 5.98
  },
  {
    "word": "Your",
    "start": 6.56,
    "end": 6.92
  },
  {
    "word": "eyes",
    "start": 6.92,
    "end": 7.12
  },
  {
    "word": "do",
    "start": 7.12,
    "end": 7.28
  },
  {
    "word": "not",
    "start": 7.28,
    "end": 7.44
  },
  {
    "word": "have",
    "start": 7.44,
    "end": 7.68
  },
  {
    "word": "volume",
    "start": 7.68,
    "end": 8.1
  },
  {
    "word": "knobs,",
    "start": 8.1,
    "end": 8.42
  },
  {
    "word": "yet",
    "start": 8.82,
    "end": 8.92
  },
  {
    "word": "somehow",
    "start": 8.92,
    "end": 9.54
  },
  {
    "word": "turning",
    "start": 9.54,
    "end": 10.04
  },
  {
    "word": "down",
    "start": 10.04,
    "end": 10.3
  },
  {
    "word": "the",
    "start": 10.3,
    "end": 10.46
  },
  {
    "word": "music",
    "start": 10.46,
    "end": 10.8
  },
  {
    "word": "makes",
    "start": 10.8,
    "end": 11.1
  },
  {
    "word": "the",
    "start": 11.1,
    "end": 11.36
  },
  {
    "word": "numbers",
    "start": 11.36,
    "end": 11.62
  },
  {
    "word": "clearer.",
    "start": 11.62,
    "end": 11.96
  },
  {
    "word": "This",
    "start": 12.74,
    "end": 12.94
  },
  {
    "word": "is",
    "start": 12.94,
    "end": 13.08
  },
  {
    "word": "not",
    "start": 13.08,
    "end": 13.28
  },
  {
    "word": "a",
    "start": 13.28,
    "end": 13.4
  },
  {
    "word": "superstition,",
    "start": 13.4,
    "end": 13.94
  },
  {
    "word": "your",
    "start": 14.58,
    "end": 14.66
  },
  {
    "word": "brain",
    "start": 14.66,
    "end": 14.9
  },
  {
    "word": "is",
    "start": 14.9,
    "end": 15.1
  },
  {
    "word": "literally",
    "start": 15.1,
    "end": 15.48
  },
  {
    "word": "running",
    "start": 15.48,
    "end": 15.84
  },
  {
    "word": "out",
    "start": 15.84,
    "end": 16.06
  },
  {
    "word": "of",
    "start": 16.06,
    "end": 16.14
  },
  {
    "word": "memory.",
    "start": 16.14,
    "end": 16.4
  },
  {
    "word": "Your",
    "start": 16.72,
    "end": 16.88
  },
  {
    "word": "ears",
    "start": 16.88,
    "end": 17.08
  },
  {
    "word": "and",
    "start": 17.08,
    "end": 17.28
  },
  {
    "word": "eyes",
    "start": 17.28,
    "end": 17.52
  },
  {
    "word": "use",
    "start": 17.52,
    "end": 17.84
  },
  {
    "word": "separate",
    "start": 17.84,
    "end": 18.3
  },
  {
    "word": "wiring,",
    "start": 18.3,
    "end": 18.7
  },
  {
    "word": "so",
    "start": 19.02,
    "end": 19.2
  },
  {
    "word": "music",
    "start": 19.2,
    "end": 19.58
  },
  {
    "word": "should",
    "start": 19.58,
    "end": 19.88
  },
  {
    "word": "not",
    "start": 19.88,
    "end": 20.14
  },
  {
    "word": "block",
    "start": 20.14,
    "end": 20.44
  },
  {
    "word": "your",
    "start": 20.44,
    "end": 20.66
  },
  {
    "word": "vision.",
    "start": 20.66,
    "end": 20.96
  },
  {
    "word": "The",
    "start": 21.6,
    "end": 21.8
  },
  {
    "word": "catch",
    "start": 21.8,
    "end": 22.06
  },
  {
    "word": "is",
    "start": 22.06,
    "end": 22.44
  },
  {
    "word": "that",
    "start": 22.44,
    "end": 22.68
  },
  {
    "word": "higher",
    "start": 22.68,
    "end": 23.02
  },
  {
    "word": "thinking",
    "start": 23.02,
    "end": 23.38
  },
  {
    "word": "shares",
    "start": 23.38,
    "end": 23.86
  },
  {
    "word": "one",
    "start": 23.86,
    "end": 24.28
  },
  {
    "word": "central",
    "start": 24.28,
    "end": 24.86
  },
  {
    "word": "processor.",
    "start": 24.86,
    "end": 25.42
  },
  {
    "word": "When",
    "start": 25.96,
    "end": 26.22
  },
  {
    "word": "you",
    "start": 26.22,
    "end": 26.38
  },
  {
    "word": "cruise",
    "start": 26.38,
    "end": 26.66
  },
  {
    "word": "down",
    "start": 26.66,
    "end": 26.96
  },
  {
    "word": "an",
    "start": 26.96,
    "end": 27.1
  },
  {
    "word": "empty",
    "start": 27.1,
    "end": 27.26
  },
  {
    "word": "highway,",
    "start": 27.26,
    "end": 27.72
  },
  {
    "word": "your",
    "start": 28.1,
    "end": 28.42
  },
  {
    "word": "brain",
    "start": 28.42,
    "end": 28.7
  },
  {
    "word": "casually",
    "start": 28.7,
    "end": 29.44
  },
  {
    "word": "bounces",
    "start": 29.44,
    "end": 29.88
  },
  {
    "word": "between",
    "start": 29.88,
    "end": 30.32
  },
  {
    "word": "the",
    "start": 30.32,
    "end": 30.54
  },
  {
    "word": "lyrics",
    "start": 30.54,
    "end": 30.8
  },
  {
    "word": "and",
    "start": 30.8,
    "end": 31.06
  },
  {
    "word": "the",
    "start": 31.06,
    "end": 31.18
  },
  {
    "word": "road",
    "start": 31.18,
    "end": 31.44
  },
  {
    "word": "like",
    "start": 31.44,
    "end": 31.68
  },
  {
    "word": "a",
    "start": 31.68,
    "end": 31.84
  },
  {
    "word": "bored",
    "start": 31.84,
    "end": 32.1
  },
  {
    "word": "juggler.",
    "start": 32.1,
    "end": 32.66
  },
  {
    "word": "The",
    "start": 32.98,
    "end": 33.38
  },
  {
    "word": "moment",
    "start": 33.38,
    "end": 33.68
  },
  {
    "word": "you",
    "start": 33.68,
    "end": 33.92
  },
  {
    "word": "squint",
    "start": 33.92,
    "end": 34.44
  },
  {
    "word": "into",
    "start": 34.44,
    "end": 34.66
  },
  {
    "word": "the",
    "start": 34.66,
    "end": 34.78
  },
  {
    "word": "dark",
    "start": 34.78,
    "end": 34.98
  },
  {
    "word": "for",
    "start": 34.98,
    "end": 35.14
  },
  {
    "word": "street",
    "start": 35.14,
    "end": 35.4
  },
  {
    "word": "signs,",
    "start": 35.4,
    "end": 35.8
  },
  {
    "word": "your",
    "start": 36.22,
    "end": 36.36
  },
  {
    "word": "visual",
    "start": 36.36,
    "end": 36.78
  },
  {
    "word": "workload",
    "start": 36.78,
    "end": 37.3
  },
  {
    "word": "spikes.",
    "start": 37.3,
    "end": 38.0
  },
  {
    "word": "Attention",
    "start": 38.52,
    "end": 38.82
  },
  {
    "word": "works",
    "start": 38.82,
    "end": 39.2
  },
  {
    "word": "like",
    "start": 39.2,
    "end": 39.56
  },
  {
    "word": "a",
    "start": 39.56,
    "end": 39.8
  },
  {
    "word": "single",
    "start": 39.8,
    "end": 40.26
  },
  {
    "word": "lane",
    "start": 40.26,
    "end": 40.64
  },
  {
    "word": "funnel,",
    "start": 40.64,
    "end": 41.12
  },
  {
    "word": "not",
    "start": 41.5,
    "end": 41.64
  },
  {
    "word": "a",
    "start": 41.64,
    "end": 41.8
  },
  {
    "word": "highway.",
    "start": 41.8,
    "end": 42.1
  },
  {
    "word": "Brain",
    "start": 42.82,
    "end": 43.0
  },
  {
    "word": "scans",
    "start": 43.0,
    "end": 43.2
  },
  {
    "word": "show",
    "start": 43.2,
    "end": 43.62
  },
  {
    "word": "that",
    "start": 43.62,
    "end": 43.8
  },
  {
    "word": "when",
    "start": 43.8,
    "end": 43.98
  },
  {
    "word": "a",
    "start": 43.98,
    "end": 44.1
  },
  {
    "word": "visual",
    "start": 44.1,
    "end": 44.44
  },
  {
    "word": "puzzle",
    "start": 44.44,
    "end": 44.78
  },
  {
    "word": "gets",
    "start": 44.78,
    "end": 45.04
  },
  {
    "word": "hard,",
    "start": 45.04,
    "end": 45.42
  },
  {
    "word": "your",
    "start": 46.04,
    "end": 46.1
  },
  {
    "word": "brain",
    "start": 46.1,
    "end": 46.34
  },
  {
    "word": "physically",
    "start": 46.34,
    "end": 47.04
  },
  {
    "word": "dials",
    "start": 47.04,
    "end": 47.64
  },
  {
    "word": "down",
    "start": 47.64,
    "end": 47.8
  },
  {
    "word": "neural",
    "start": 47.8,
    "end": 48.08
  },
  {
    "word": "activity",
    "start": 48.08,
    "end": 48.52
  },
  {
    "word": "in",
    "start": 48.52,
    "end": 48.8
  },
  {
    "word": "your",
    "start": 48.8,
    "end": 48.92
  },
  {
    "word": "hearing",
    "start": 48.92,
    "end": 49.22
  },
  {
    "word": "centers",
    "start": 49.22,
    "end": 49.52
  },
  {
    "word": "to",
    "start": 49.52,
    "end": 49.9
  },
  {
    "word": "stop",
    "start": 49.9,
    "end": 50.3
  },
  {
    "word": "the",
    "start": 50.3,
    "end": 50.54
  },
  {
    "word": "overload.",
    "start": 50.54,
    "end": 51.0
  },
  {
    "word": "Multitasking",
    "start": 51.78,
    "end": 52.34
  },
  {
    "word": "is",
    "start": 52.34,
    "end": 52.68
  },
  {
    "word": "just",
    "start": 52.68,
    "end": 52.92
  },
  {
    "word": "rapid",
    "start": 52.92,
    "end": 53.4
  },
  {
    "word": "task",
    "start": 53.4,
    "end": 53.78
  },
  {
    "word": "switching,",
    "start": 53.78,
    "end": 54.26
  },
  {
    "word": "and",
    "start": 54.72,
    "end": 54.94
  },
  {
    "word": "your",
    "start": 54.94,
    "end": 55.06
  },
  {
    "word": "survival",
    "start": 55.06,
    "end": 55.48
  },
  {
    "word": "instincts",
    "start": 55.48,
    "end": 55.8
  },
  {
    "word": "refuse",
    "start": 55.8,
    "end": 56.44
  },
  {
    "word": "to",
    "start": 56.44,
    "end": 56.8
  },
  {
    "word": "risk",
    "start": 56.8,
    "end": 57.04
  },
  {
    "word": "a",
    "start": 57.04,
    "end": 57.24
  },
  {
    "word": "fender",
    "start": 57.24,
    "end": 57.52
  },
  {
    "word": "bender",
    "start": 57.52,
    "end": 57.82
  },
  {
    "word": "for",
    "start": 57.82,
    "end": 58.04
  },
  {
    "word": "a",
    "start": 58.04,
    "end": 58.16
  },
  {
    "word": "chorus.",
    "start": 58.16,
    "end": 58.48
  },
  {
    "word": "You",
    "start": 58.86,
    "end": 58.96
  },
  {
    "word": "mute",
    "start": 58.96,
    "end": 59.2
  },
  {
    "word": "the",
    "start": 59.2,
    "end": 59.34
  },
  {
    "word": "radio",
    "start": 59.34,
    "end": 59.66
  },
  {
    "word": "to",
    "start": 59.66,
    "end": 60.02
  },
  {
    "word": "give",
    "start": 60.02,
    "end": 60.42
  },
  {
    "word": "your",
    "start": 60.42,
    "end": 60.62
  },
  {
    "word": "eyes",
    "start": 60.62,
    "end": 60.9
  },
  {
    "word": "the",
    "start": 60.9,
    "end": 61.1
  },
  {
    "word": "brain.",
    "start": 61.1,
    "end": 61.38
  }
]
`

---

## projects/2026-12-04_radio_vision/scene_blueprint.json

`json
{
  "title": "Why Do You Turn Down the Radio to See Better?",
  "aspect_ratio": "16:9",
  "width": 1280,
  "height": 720,
  "fps": 30,
  "duration": 61.724,
  "mood_palette": {
    "primary_accent": "#1E5A8A",
    "secondary_warning": "#D97706",
    "danger_accent": "#C62828",
    "neutral_gold": "#C89B3C"
  },
  "scenes": [
    {
      "id": "s01",
      "visual_mode": "STAGE",
      "mode": "formation",
      "start": 0.0,
      "end": 5.98,
      "beat": "HOOK",
      "plate": "plate_s01_dark_street",
      "transition_in": "none",
      "narrator": {
        "present": false
      },
      "actors": [
        {
          "id": "car_dash",
          "sprite": "prop_car_dash",
          "role": "prop",
          "motion": "FORMATION_ENTER",
          "enter_style": "rise_up",
          "enter_at": 0.1
        },
        {
          "id": "radio_knob",
          "sprite": "prop_radio_knob",
          "role": "prop",
          "motion": "FORMATION_ENTER",
          "enter_style": "pop_scale",
          "enter_at": 0.45
        },
        {
          "id": "driver_s01",
          "character_id": "driver",
          "sprite": "char_driver_squint",
          "role": "character",
          "motion": "POSE_SEQUENCE",
          "poses": [
            {"at": 0.0, "sprite": "char_driver_squint", "flip": false},
            {"at": 3.2, "sprite": "char_driver_reach", "flip": false}
          ]
        }
      ],
      "camera": {"zoom_start": 1.0, "zoom_end": 1.08, "pan_x": [0.0, 0.02], "pan_y": [0.0, 0.0]}
    },
    {
      "id": "s02",
      "visual_mode": "NARRATOR_CUT",
      "mode": "simple",
      "start": 5.98,
      "end": 12.74,
      "beat": "BANTER_30",
      "plate": "plate_s02_narrator_desk",
      "transition_in": "wipe_dark",
      "narrator": {
        "present": true,
        "pose": "stickman_shrugging_in_doubt",
        "pose_changes": [
          {"at": 5.98, "pose": "stickman_shrugging_in_doubt"},
          {"at": 8.82, "pose": "stickman_in_hoodie_squinting"},
          {"at": 10.8, "pose": "stickman_pointing_at_viewer"}
        ]
      },
      "actors": [],
      "camera": {"zoom_start": 1.0, "zoom_end": 1.06, "pan_x": [0.0, 0.0], "pan_y": [0.0, 0.0]}
    },
    {
      "id": "s03",
      "visual_mode": "STAGE",
      "mode": "simple",
      "start": 12.74,
      "end": 16.72,
      "beat": "MINI_REVEAL",
      "plate": "plate_s03_memory_stage",
      "transition_in": "snap",
      "narrator": {
        "present": true,
        "pose": "stickman_gripping_head_in_panic",
        "pose_changes": [
          {"at": 12.74, "pose": "stickman_gripping_head_in_panic"},
          {"at": 14.58, "pose": "stickman_head_exploding_with_color"}
        ]
      },
      "actors": [
        {
          "id": "brain_ram",
          "sprite": "prop_brain_ram",
          "role": "prop",
          "motion": "PROP_REACT",
          "react_style": "shake",
          "trigger_at": 14.58
        }
      ],
      "camera": {"zoom_start": 1.0, "zoom_end": 1.12, "pan_x": [0.0, 0.0], "pan_y": [0.0, 0.0]}
    },
    {
      "id": "s04",
      "visual_mode": "FULL_ART",
      "mode": "simple",
      "start": 16.72,
      "end": 21.6,
      "beat": "STORY_70",
      "plate": "plate_s04_ear_eye_wiring",
      "transition_in": "cross_dissolve",
      "narrator": {
        "present": false
      },
      "actors": [],
      "camera": {"zoom_start": 1.02, "zoom_end": 1.1, "pan_x": [-0.02, 0.02], "pan_y": [0.0, -0.01]}
    },
    {
      "id": "s05",
      "visual_mode": "STAGE",
      "mode": "formation",
      "start": 21.6,
      "end": 25.96,
      "beat": "STORY_70",
      "plate": "plate_s05_cpu_stage",
      "transition_in": "wipe_dark",
      "narrator": {
        "present": true,
        "pose": "stickman_making_clarifying_point",
        "pose_changes": [
          {"at": 21.6, "pose": "stickman_making_clarifying_point"},
          {"at": 23.4, "pose": "stickman_explaining_with_wide_hands"}
        ]
      },
      "actors": [
        {
          "id": "central_cpu",
          "sprite": "prop_central_cpu",
          "role": "prop",
          "motion": "FORMATION_ENTER",
          "enter_style": "pop_scale",
          "enter_at": 22.0
        }
      ],
      "camera": {"zoom_start": 1.0, "zoom_end": 1.05, "pan_x": [0.0, 0.0], "pan_y": [0.0, 0.0]}
    },
    {
      "id": "s06",
      "visual_mode": "FULL_ART",
      "mode": "simple",
      "start": 25.96,
      "end": 32.98,
      "beat": "BANTER_30",
      "plate": "plate_s06_highway_juggler",
      "transition_in": "cross_dissolve",
      "narrator": {
        "present": false
      },
      "actors": [],
      "camera": {"zoom_start": 1.0, "zoom_end": 1.08, "pan_x": [-0.02, 0.02], "pan_y": [0.0, 0.0]}
    },
    {
      "id": "s07",
      "visual_mode": "STAGE",
      "mode": "formation",
      "start": 32.98,
      "end": 38.52,
      "beat": "STORY_70",
      "plate": "plate_s07_sign_spike",
      "transition_in": "wipe_dark",
      "narrator": {
        "present": false
      },
      "actors": [
        {
          "id": "street_sign",
          "sprite": "prop_street_sign",
          "role": "prop",
          "motion": "FORMATION_ENTER",
          "enter_style": "slide_in",
          "from_side": "right",
          "enter_at": 33.1
        },
        {
          "id": "workload_gauge",
          "sprite": "prop_workload_gauge",
          "role": "prop",
          "motion": "PROP_REACT",
          "react_style": "beat_pop",
          "trigger_at": 36.36
        },
        {
          "id": "driver_s07",
          "character_id": "driver",
          "sprite": "char_driver_squint",
          "role": "character",
          "motion": "POSE_SEQUENCE",
          "poses": [
            {"at": 32.98, "sprite": "char_driver_squint", "flip": false},
            {"at": 36.2, "sprite": "char_driver_reach", "flip": false}
          ]
        }
      ],
      "camera": {"zoom_start": 1.0, "zoom_end": 1.1, "pan_x": [0.0, 0.02], "pan_y": [0.0, 0.0]}
    },
    {
      "id": "s08",
      "visual_mode": "STAGE",
      "mode": "formation",
      "start": 38.52,
      "end": 42.82,
      "beat": "STORY_70",
      "plate": "plate_s08_funnel_stage",
      "transition_in": "snap",
      "narrator": {
        "present": true,
        "pose": "stickman_character_explaining_fr",
        "pose_changes": [
          {"at": 38.52, "pose": "stickman_character_explaining_fr"},
          {"at": 40.5, "pose": "stickman_character_lecturing"}
        ]
      },
      "actors": [
        {
          "id": "attention_funnel",
          "sprite": "prop_attention_funnel",
          "role": "prop",
          "motion": "FORMATION_ENTER",
          "enter_style": "drop_in",
          "enter_at": 38.7
        }
      ],
      "camera": {"zoom_start": 1.0, "zoom_end": 1.06, "pan_x": [0.0, 0.0], "pan_y": [0.0, 0.0]}
    },
    {
      "id": "s09",
      "visual_mode": "STAGE",
      "mode": "formation",
      "start": 42.82,
      "end": 51.78,
      "beat": "STORY_70",
      "plate": "plate_s09_brain_scan",
      "transition_in": "wipe_dark",
      "narrator": {
        "present": true,
        "pose": "stickman_observing_with_head_tilt",
        "pose_changes": [
          {"at": 42.82, "pose": "stickman_observing_with_head_tilt"},
          {"at": 46.04, "pose": "stickman_squinting_in_turquoise"},
          {"at": 49.0, "pose": "stickman_pointing_at_viewer"}
        ]
      },
      "actors": [
        {
          "id": "brain_scanner",
          "sprite": "prop_brain_scanner",
          "role": "prop",
          "motion": "FORMATION_ENTER",
          "enter_style": "paper_unfold",
          "enter_at": 42.95
        },
        {
          "id": "volume_dial",
          "sprite": "prop_volume_dial",
          "role": "prop",
          "motion": "ROTATE_CENTER",
          "deg_per_sec": -60
        }
      ],
      "camera": {"zoom_start": 1.0, "zoom_end": 1.08, "pan_x": [0.0, 0.0], "pan_y": [0.0, 0.0]}
    },
    {
      "id": "s10",
      "visual_mode": "FULL_ART",
      "mode": "simple",
      "start": 51.78,
      "end": 58.86,
      "beat": "BANTER_30",
      "plate": "plate_s10_fender_bender",
      "transition_in": "cross_dissolve",
      "narrator": {
        "present": false
      },
      "actors": [],
      "camera": {"zoom_start": 1.0, "zoom_end": 1.12, "pan_x": [-0.02, 0.02], "pan_y": [0.0, 0.0]}
    },
    {
      "id": "s11",
      "visual_mode": "NARRATOR_CUT",
      "mode": "simple",
      "start": 58.86,
      "end": 61.724,
      "beat": "FINAL_PAYOFF",
      "plate": "plate_s11_final_reveal",
      "transition_in": "snap",
      "narrator": {
        "present": true,
        "pose": "stickman_pointing_at_viewer",
        "pose_changes": [
          {"at": 58.86, "pose": "stickman_pointing_at_viewer"},
          {"at": 60.2, "pose": "stickman_explaining_with_wide_hands"}
        ]
      },
      "actors": [],
      "camera": {"zoom_start": 1.0, "zoom_end": 1.22, "pan_x": [0.0, 0.0], "pan_y": [0.0, 0.0]}
    }
  ]
}
`

---

## projects/2026-12-04_radio_vision/image_prompts.md

`markdown
# Image Prompts Sheet — Why Do You Turn Down the Radio to See Better?

## Asset Registry

| asset_id | type | visual_mode | camera_angle | scenes_reused | landmark_check |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `plate_s01_dark_street` | `STAGE` Plate | `STAGE` | eye-level front-three-quarter | `s01` | No |
| `plate_s02_narrator_desk` | `NARRATOR_CUT` Plate | `NARRATOR_CUT` | eye-level | `s02` | No |
| `plate_s03_memory_stage` | `STAGE` Plate | `STAGE` | eye-level | `s03` | No |
| `plate_s04_ear_eye_wiring` | `FULL_ART` Plate | `FULL_ART` | eye-level diagram | `s04` | No |
| `plate_s05_cpu_stage` | `STAGE` Plate | `STAGE` | eye-level | `s05` | No |
| `plate_s06_highway_juggler` | `FULL_ART` Plate | `FULL_ART` | three-quarter | `s06` | No |
| `plate_s07_sign_spike` | `STAGE` Plate | `STAGE` | eye-level | `s07` | No |
| `plate_s08_funnel_stage` | `STAGE` Plate | `STAGE` | eye-level | `s08` | No |
| `plate_s09_brain_scan` | `STAGE` Plate | `STAGE` | eye-level | `s09` | No |
| `plate_s10_fender_bender` | `FULL_ART` Plate | `FULL_ART` | low-angle three-quarter | `s10` | No |
| `plate_s11_final_reveal` | `NARRATOR_CUT` Plate | `NARRATOR_CUT` | eye-level | `s11` | No |
| `prop_car_dash` | Prop (`#FF00FF`) | `STAGE` | eye-level | `s01` | No |
| `prop_radio_knob` | Prop (`#FF00FF`) | `STAGE` | eye-level | `s01` | No |
| `prop_brain_ram` | Prop (`#FF00FF`) | `STAGE` | eye-level | `s03` | No |
| `prop_central_cpu` | Prop (`#FF00FF`) | `STAGE` | eye-level | `s05` | No |
| `prop_street_sign` | Prop (`#FF00FF`) | `STAGE` | eye-level | `s07` | No |
| `prop_workload_gauge` | Prop (`#FF00FF`) | `STAGE` | eye-level | `s07` | No |
| `prop_attention_funnel` | Prop (`#FF00FF`) | `STAGE` | eye-level | `s08` | No |
| `prop_brain_scanner` | Prop (`#FF00FF`) | `STAGE` | eye-level | `s09` | No |
| `prop_volume_dial` | Prop (`#FF00FF`) | `STAGE` | eye-level | `s09` | No |
| `char_driver_squint` | Story Stickman (`#FF00FF`, `driver`) | `STAGE` | eye-level facing right | `s01, s07` | No |
| `char_driver_reach` | Story Stickman (`#FF00FF`, `driver`) | `STAGE` | eye-level facing right | `s01, s07` | No |

---

## Background Plates (16:9 Widescreen)

### 1. `plate_s01_dark_street`
Minimalist 2D stage background plate of a quiet suburban night street featuring a wide, uncluttered uniform warm cream paper (#F4EFE6) open stage with strictly one clean hand-drawn ground line and 2 minimalist line-art edge props pushed to the far borders (a distant streetlamp silhouette on the far left and a small mailbox outline on the far right), leaving open blank cream paper across the center for stickman compositing. Matte black ink (#111111) rough pen outlines, light dark charcoal wash (#2E2E2E), stark white (#FFFFFF) highlights, muted honey-gold (#C89B3C) minor accents, clean flat shading only with ink staying cleanly inside every outline, 16:9 widescreen aspect ratio.

### 2. `plate_s02_narrator_desk`
Minimalist 2D stage background plate of a clean paper studio featuring a wide, uncluttered uniform warm cream paper (#F4EFE6) open stage with strictly one clean hand-drawn ground line and 2 minimalist line-art edge props pushed to the far borders (a tiny potted plant outline on the far left and a subtle speaker icon sketch on the far right), leaving open blank cream paper across the center for stickman compositing. Matte black ink (#111111) rough pen outlines, light dark charcoal wash (#2E2E2E), stark white (#FFFFFF) highlights, muted honey-gold (#C89B3C) minor accents, clean flat shading only with ink staying cleanly inside every outline, 16:9 widescreen aspect ratio.

### 3. `plate_s03_memory_stage`
Minimalist 2D stage background plate of a minimal cognitive lab stage featuring a wide, uncluttered uniform warm cream paper (#F4EFE6) open stage with strictly one clean hand-drawn ground line and 2 minimalist line-art edge props pushed to the far borders (a small clipboard sketch on the far left and a tiny hourglass outline on the far right), leaving open blank cream paper across the center for stickman compositing. Matte black ink (#111111) rough pen outlines, light dark charcoal wash (#2E2E2E), stark white (#FFFFFF) highlights, muted honey-gold (#C89B3C) minor accents, clean flat shading only with ink staying cleanly inside every outline, 16:9 widescreen aspect ratio.

### 4. `plate_s04_ear_eye_wiring`
Rich, detailed 2D hand-drawn illustration depicting a stylized cutaway profile of a bare round white stickman head on the left connected to two distinct, cleanly separated circuit pathways: an ear icon with musical notes along a Steel Blue (#1E5A8A) wire and an eye icon with light rays along a muted honey-gold (#C89B3C) wire, completely drawn inside the artwork itself, eye-level camera angle with clear foreground, midground, and background depth. Flat 2D hand-drawn ink line art on a warm cream paper base (#F4EFE6), matte black ink (#111111) rough pen outlines, dark charcoal wash (#2E2E2E), stark white (#FFFFFF) highlights, clean flat marker shading only with all ink staying cleanly inside every outline, 16:9 widescreen aspect ratio.

### 5. `plate_s05_cpu_stage`
Minimalist 2D stage background plate of a clean schematic floor featuring a wide, uncluttered uniform warm cream paper (#F4EFE6) open stage with strictly one clean hand-drawn ground line and 2 minimalist line-art edge props pushed to the far borders (a small circuit trace on the far left and a subtle gear sketch on the far right), leaving open blank cream paper across the center for stickman compositing. Matte black ink (#111111) rough pen outlines, light dark charcoal wash (#2E2E2E), stark white (#FFFFFF) highlights, muted honey-gold (#C89B3C) minor accents, clean flat shading only with ink staying cleanly inside every outline, 16:9 widescreen aspect ratio.

### 6. `plate_s06_highway_juggler`
Rich, detailed 2D hand-drawn illustration depicting a stickman driver with a bare round white stickman head, expressive relaxed ink face, thin matte-black stick limbs, and a plain Steel Blue (#1E5A8A) t-shirt casually juggling musical notes and a small steering wheel in mid-air while cruising inside an open convertible along a calm straight highway, completely drawn inside the artwork itself, three-quarter camera angle with clear foreground, midground, and background depth. Flat 2D hand-drawn ink line art on a warm cream paper base (#F4EFE6), matte black ink (#111111) rough pen outlines, dark charcoal wash (#2E2E2E), stark white (#FFFFFF) highlights, muted honey-gold (#C89B3C) minor accents, clean flat marker shading only with all ink staying cleanly inside every outline, 16:9 widescreen aspect ratio.

### 7. `plate_s07_sign_spike`
Minimalist 2D stage background plate of a dark evening roadside featuring a wide, uncluttered uniform warm cream paper (#F4EFE6) open stage with strictly one clean hand-drawn ground line and 2 minimalist line-art edge props pushed to the far borders (a tiny distant house silhouette on the far left and a curbstone sketch on the far right), leaving open blank cream paper across the center for stickman compositing. Matte black ink (#111111) rough pen outlines, light dark charcoal wash (#2E2E2E), stark white (#FFFFFF) highlights, muted honey-gold (#C89B3C) minor accents, clean flat shading only with ink staying cleanly inside every outline, 16:9 widescreen aspect ratio.

### 8. `plate_s08_funnel_stage`
Minimalist 2D stage background plate of an abstract thought-space floor featuring a wide, uncluttered uniform warm cream paper (#F4EFE6) open stage with strictly one clean hand-drawn ground line and 2 minimalist line-art edge props pushed to the far borders (a small traffic cone outline on the far left and a tiny dotted lane marker on the far right), leaving open blank cream paper across the center for stickman compositing. Matte black ink (#111111) rough pen outlines, light dark charcoal wash (#2E2E2E), stark white (#FFFFFF) highlights, muted honey-gold (#C89B3C) minor accents, clean flat shading only with ink staying cleanly inside every outline, 16:9 widescreen aspect ratio.

### 9. `plate_s09_brain_scan`
Minimalist 2D stage background plate of a clean neuroscience studio featuring a wide, uncluttered uniform warm cream paper (#F4EFE6) open stage with strictly one clean hand-drawn ground line and 2 minimalist line-art edge props pushed to the far borders (a small oscilloscope wave sketch on the far left and a tiny clipboard outline on the far right), leaving open blank cream paper across the center for stickman compositing. Matte black ink (#111111) rough pen outlines, light dark charcoal wash (#2E2E2E), stark white (#FFFFFF) highlights, muted honey-gold (#C89B3C) minor accents, clean flat shading only with ink staying cleanly inside every outline, 16:9 widescreen aspect ratio.

### 10. `plate_s10_fender_bender`
Rich, detailed 2D hand-drawn illustration depicting a panicked stickman driver with a bare round white stickman head, wide shocked ink eyes, thin matte-black stick limbs, and a plain Steel Blue (#1E5A8A) t-shirt slamming the car brakes inches from a mailbox as bright musical notes scatter out the car window, with a single Crimson Red (#C62828) brake-light glow accent, completely drawn inside the artwork itself, low-angle three-quarter camera angle with clear foreground, midground, and background depth. Flat 2D hand-drawn ink line art on a warm cream paper base (#F4EFE6), matte black ink (#111111) rough pen outlines, dark charcoal wash (#2E2E2E), stark white (#FFFFFF) highlights, muted honey-gold (#C89B3C) minor accents, clean flat marker shading only with all ink staying cleanly inside every outline, 16:9 widescreen aspect ratio.

### 11. `plate_s11_final_reveal`
Minimalist 2D stage background plate of a crisp spotlight paper floor featuring a wide, uncluttered uniform warm cream paper (#F4EFE6) open stage with strictly one clean hand-drawn ground line and 2 minimalist line-art edge props pushed to the far borders (a tiny muted speaker icon on the far left and a tiny wide-open eye sketch on the far right), leaving open blank cream paper across the center for stickman compositing. Matte black ink (#111111) rough pen outlines, light dark charcoal wash (#2E2E2E), stark white (#FFFFFF) highlights, muted honey-gold (#C89B3C) minor accents, clean flat shading only with ink staying cleanly inside every outline, 16:9 widescreen aspect ratio.

---

## Chroma-Key Props & Story Stickmen (`#FF00FF`)

### 12. `prop_car_dash`
Solid flat uniform chroma-key magenta (#FF00FF) filling every background pixel edge to edge. Flat 2D hand-drawn rough pen sketch of a simple car dashboard console with a steering wheel and built-in car stereo faceplate. Perspective strictly matches eye-level front-three-quarter stage plate. Matte black ink (#111111) crisp opaque outer contour meeting solid #FF00FF cleanly, dark charcoal wash (#2E2E2E), stark white (#FFFFFF), and single mood accent #1E5A8A, clean flat shading only with all ink staying cleanly inside the outlines.

### 13. `prop_radio_knob`
Solid flat uniform chroma-key magenta (#FF00FF) filling every background pixel edge to edge. Flat 2D hand-drawn rough pen sketch of a chunky round car radio volume knob with small tick marks around the dial and a musical note icon beside it. Perspective strictly matches eye-level stage plate. Matte black ink (#111111) crisp opaque outer contour meeting solid #FF00FF cleanly, dark charcoal wash (#2E2E2E), stark white (#FFFFFF), and muted honey-gold (#C89B3C), clean flat shading only with all ink staying cleanly inside the outlines.

### 14. `prop_brain_ram`
Solid flat uniform chroma-key magenta (#FF00FF) filling every background pixel edge to edge. Flat 2D hand-drawn rough pen sketch of a stylized brain icon next to a vertical memory progress meter filled near the top with warning sparks. Perspective strictly matches eye-level stage plate. Matte black ink (#111111) crisp opaque outer contour meeting solid #FF00FF cleanly, dark charcoal wash (#2E2E2E), stark white (#FFFFFF), and single mood accent #D97706, clean flat shading only with all ink staying cleanly inside the outlines.

### 15. `prop_central_cpu`
Solid flat uniform chroma-key magenta (#FF00FF) filling every background pixel edge to edge. Flat 2D hand-drawn rough pen sketch of a square central computer processor chip with tiny metal pins on all four sides and a small brain emblem on its face. Perspective strictly matches eye-level stage plate. Matte black ink (#111111) crisp opaque outer contour meeting solid #FF00FF cleanly, dark charcoal wash (#2E2E2E), stark white (#FFFFFF), and single mood accent #1E5A8A, clean flat shading only with all ink staying cleanly inside the outlines.

### 16. `prop_street_sign`
Solid flat uniform chroma-key magenta (#FF00FF) filling every background pixel edge to edge. Flat 2D hand-drawn rough pen sketch of a tall metal street signpost holding a blank rectangular house-number plaque illuminated by a small cone of headlight glow. Perspective strictly matches eye-level stage plate. Matte black ink (#111111) crisp opaque outer contour meeting solid #FF00FF cleanly, dark charcoal wash (#2E2E2E), stark white (#FFFFFF), and muted honey-gold (#C89B3C), clean flat shading only with all ink staying cleanly inside the outlines.

### 17. `prop_workload_gauge`
Solid flat uniform chroma-key magenta (#FF00FF) filling every background pixel edge to edge. Flat 2D hand-drawn rough pen sketch of a semicircular speedometer needle gauge pushed all the way into the high-load zone on the right. Perspective strictly matches eye-level stage plate. Matte black ink (#111111) crisp opaque outer contour meeting solid #FF00FF cleanly, dark charcoal wash (#2E2E2E), stark white (#FFFFFF), and single mood accent #C62828, clean flat shading only with all ink staying cleanly inside the outlines.

### 18. `prop_attention_funnel`
Solid flat uniform chroma-key magenta (#FF00FF) filling every background pixel edge to edge. Flat 2D hand-drawn rough pen sketch of a wide-top narrow-neck industrial funnel with a single narrow lane arrow passing through the spout. Perspective strictly matches eye-level stage plate. Matte black ink (#111111) crisp opaque outer contour meeting solid #FF00FF cleanly, dark charcoal wash (#2E2E2E), stark white (#FFFFFF), and single mood accent #1E5A8A, clean flat shading only with all ink staying cleanly inside the outlines.

### 19. `prop_brain_scanner`
Solid flat uniform chroma-key magenta (#FF00FF) filling every background pixel edge to edge. Flat 2D hand-drawn rough pen sketch of a retro medical brain scan monitor displaying a side-view brain outline with highlighted visual and auditory lobes. Perspective strictly matches eye-level stage plate. Matte black ink (#111111) crisp opaque outer contour meeting solid #FF00FF cleanly, dark charcoal wash (#2E2E2E), stark white (#FFFFFF), and single mood accent #1E5A8A, clean flat shading only with all ink staying cleanly inside the outlines.

### 20. `prop_volume_dial`
Solid flat uniform chroma-key magenta (#FF00FF) filling every background pixel edge to edge. Flat 2D hand-drawn rough pen sketch of a clean circular rotary volume dial viewed straight-on with a bold pointer indicator line. Perspective strictly matches eye-level stage plate. Matte black ink (#111111) crisp opaque outer contour meeting solid #FF00FF cleanly, dark charcoal wash (#2E2E2E), stark white (#FFFFFF), and muted honey-gold (#C89B3C), clean flat shading only with all ink staying cleanly inside the outlines.

### 21. `char_driver_squint`
Solid flat uniform chroma-key magenta (#FF00FF) filling every background pixel edge to edge. Flat 2D hand-drawn matte-black ink (#111111) stick figure with a bare round white stickman head, expressive squinting simple ink face, thin matte-black stick limbs, and everyday attire wearing a plain Steel Blue (#1E5A8A) t-shirt leaning forward while gripping a steering pose, facing right. Crisp opaque matte-black outer contour meeting solid #FF00FF cleanly, clean flat shading only with all ink staying cleanly inside the outlines.

### 22. `char_driver_reach`
Solid flat uniform chroma-key magenta (#FF00FF) filling every background pixel edge to edge. Flat 2D hand-drawn matte-black ink (#111111) stick figure with a bare round white stickman head, focused simple ink face, thin matte-black stick limbs, and everyday attire wearing a plain Steel Blue (#1E5A8A) t-shirt reaching one arm forward toward a dashboard knob, facing right. Crisp opaque matte-black outer contour meeting solid #FF00FF cleanly, clean flat shading only with all ink staying cleanly inside the outlines.
`

---

## projects/2026-12-04_radio_vision/animation_blueprint.json

`json
{
  "meta": {
    "title": "Why Do You Turn Down the Radio to See Better?",
    "fps": 30,
    "size": [
      1280,
      720
    ],
    "runtime_s": 61.724,
    "format": "A",
    "hold_ceiling_s": 5,
    "lipsync": false,
    "paper": "#F4EFE6",
    "mood_color": "#1E5A8A"
  },
  "assets": {
    "plates": {
      "plate_s01_dark_street": {
        "path": "plates/plate_s01_dark_street.png",
        "perspective": "side",
        "surface": "paper",
        "ground_y": 0.85
      },
      "plate_s02_narrator_desk": {
        "path": "plates/plate_s02_narrator_desk.png",
        "perspective": "side",
        "surface": "paper",
        "ground_y": 0.8
      },
      "plate_s03_memory_stage": {
        "path": "plates/plate_s03_memory_stage.png",
        "perspective": "side",
        "surface": "paper",
        "ground_y": 0.735
      },
      "plate_s04_ear_eye_wiring": {
        "path": "plates/plate_s04_ear_eye_wiring.png",
        "perspective": "side",
        "surface": "paper",
        "ground_y": 0.8
      },
      "plate_s05_cpu_stage": {
        "path": "plates/plate_s05_cpu_stage.png",
        "perspective": "side",
        "surface": "paper",
        "ground_y": 0.77
      },
      "plate_s06_highway_juggler": {
        "path": "plates/plate_s06_highway_juggler.png",
        "perspective": "side",
        "surface": "paper",
        "ground_y": 0.8
      },
      "plate_s07_sign_spike": {
        "path": "plates/plate_s07_sign_spike.png",
        "perspective": "side",
        "surface": "paper",
        "ground_y": 0.605
      },
      "plate_s08_funnel_stage": {
        "path": "plates/plate_s08_funnel_stage.png",
        "perspective": "side",
        "surface": "paper",
        "ground_y": 0.815
      },
      "plate_s09_brain_scan": {
        "path": "plates/plate_s09_brain_scan.png",
        "perspective": "side",
        "surface": "paper",
        "ground_y": 0.77
      },
      "plate_s10_fender_bender": {
        "path": "plates/plate_s10_fender_bender.png",
        "perspective": "side",
        "surface": "paper",
        "ground_y": 0.8
      },
      "plate_s11_final_reveal": {
        "path": "plates/plate_s11_final_reveal.png",
        "perspective": "side",
        "surface": "paper",
        "ground_y": 0.8
      }
    },
    "sprites": {
      "stickman_shrugging_in_doubt": {
        "path": "narrator/stickman_shrugging_in_doubt.png",
        "role": "narrator",
        "type": "narrator_pose",
        "mouthless": false,
        "has_baked_shadow": false,
        "world_h": 0.38,
        "anchor": [
          0.585,
          0.99
        ],
        "camera_angle": "side",
        "hoodie_color": "red"
      },
      "stickman_in_hoodie_squinting": {
        "path": "narrator/stickman_in_hoodie_squinting.png",
        "role": "narrator",
        "type": "narrator_pose",
        "mouthless": false,
        "has_baked_shadow": false,
        "world_h": 0.38,
        "anchor": [
          0.588,
          0.99
        ],
        "camera_angle": "side",
        "hoodie_color": "olive"
      },
      "stickman_pointing_at_viewer": {
        "path": "narrator/stickman_pointing_at_viewer.png",
        "role": "narrator",
        "type": "narrator_pose",
        "mouthless": false,
        "has_baked_shadow": false,
        "world_h": 0.38,
        "anchor": [
          0.588,
          0.99
        ],
        "camera_angle": "side",
        "hoodie_color": "red"
      },
      "stickman_gripping_head_in_panic": {
        "path": "narrator/stickman_gripping_head_in_panic.png",
        "role": "narrator",
        "type": "narrator_pose",
        "mouthless": false,
        "has_baked_shadow": false,
        "world_h": 0.38,
        "anchor": [
          0.529,
          0.99
        ],
        "camera_angle": "side",
        "hoodie_color": "red"
      },
      "stickman_head_exploding_with_color": {
        "path": "narrator/stickman_head_exploding_with_color.png",
        "role": "narrator",
        "type": "narrator_pose",
        "mouthless": false,
        "has_baked_shadow": false,
        "world_h": 0.38,
        "anchor": [
          0.55,
          0.99
        ],
        "camera_angle": "side",
        "hoodie_color": "purple"
      },
      "stickman_making_clarifying_point": {
        "path": "narrator/stickman_making_clarifying_point.png",
        "role": "narrator",
        "type": "narrator_pose",
        "mouthless": false,
        "has_baked_shadow": false,
        "world_h": 0.38,
        "anchor": [
          0.59,
          0.99
        ],
        "camera_angle": "side",
        "hoodie_color": "red"
      },
      "stickman_explaining_with_wide_hands": {
        "path": "narrator/stickman_explaining_with_wide_hands.png",
        "role": "narrator",
        "type": "narrator_pose",
        "mouthless": false,
        "has_baked_shadow": false,
        "world_h": 0.38,
        "anchor": [
          0.66,
          0.99
        ],
        "camera_angle": "side",
        "hoodie_color": "red"
      },
      "stickman_character_explaining_fr": {
        "path": "narrator/stickman_character_explaining_fr.png",
        "role": "narrator",
        "type": "narrator_pose",
        "mouthless": false,
        "has_baked_shadow": false,
        "world_h": 0.38,
        "anchor": [
          0.59,
          0.99
        ],
        "camera_angle": "side",
        "hoodie_color": "red"
      },
      "stickman_character_lecturing": {
        "path": "narrator/stickman_character_lecturing.png",
        "role": "narrator",
        "type": "narrator_pose",
        "mouthless": false,
        "has_baked_shadow": false,
        "world_h": 0.38,
        "anchor": [
          0.588,
          0.99
        ],
        "camera_angle": "side",
        "hoodie_color": "red"
      },
      "stickman_observing_with_head_tilt": {
        "path": "narrator/stickman_observing_with_head_tilt.png",
        "role": "narrator",
        "type": "narrator_pose",
        "mouthless": false,
        "has_baked_shadow": false,
        "world_h": 0.38,
        "anchor": [
          0.588,
          0.99
        ],
        "camera_angle": "side",
        "hoodie_color": "blue"
      },
      "stickman_squinting_in_turquoise": {
        "path": "narrator/stickman_squinting_in_turquoise.png",
        "role": "narrator",
        "type": "narrator_pose",
        "mouthless": false,
        "has_baked_shadow": false,
        "world_h": 0.38,
        "anchor": [
          0.592,
          0.99
        ],
        "camera_angle": "side",
        "hoodie_color": "teal"
      },
      "prop_car_dash": {
        "path": "keyed/prop_car_dash.png",
        "world_h": 0.42,
        "anchor": [
          0.5,
          1.0
        ],
        "camera_angle": "side"
      },
      "prop_radio_knob": {
        "path": "keyed/prop_radio_knob.png",
        "world_h": 0.24,
        "anchor": [
          0.5,
          1.0
        ],
        "camera_angle": "side"
      },
      "prop_brain_ram": {
        "path": "keyed/prop_brain_ram.png",
        "world_h": 0.4,
        "anchor": [
          0.5,
          1.0
        ],
        "camera_angle": "side"
      },
      "prop_central_cpu": {
        "path": "keyed/prop_central_cpu.png",
        "world_h": 0.44,
        "anchor": [
          0.5,
          1.0
        ],
        "camera_angle": "side"
      },
      "prop_street_sign": {
        "path": "keyed/prop_street_sign.png",
        "world_h": 0.56,
        "anchor": [
          0.5,
          1.0
        ],
        "camera_angle": "side"
      },
      "prop_workload_gauge": {
        "path": "keyed/prop_workload_gauge.png",
        "world_h": 0.25,
        "anchor": [
          0.5,
          1.0
        ],
        "camera_angle": "side"
      },
      "prop_attention_funnel": {
        "path": "keyed/prop_attention_funnel.png",
        "world_h": 0.58,
        "anchor": [
          0.5,
          1.0
        ],
        "camera_angle": "side"
      },
      "prop_brain_scanner": {
        "path": "keyed/prop_brain_scanner.png",
        "world_h": 0.44,
        "anchor": [
          0.5,
          1.0
        ],
        "camera_angle": "side"
      },
      "prop_volume_dial": {
        "path": "keyed/prop_volume_dial.png",
        "world_h": 0.24,
        "anchor": [
          0.5,
          1.0
        ],
        "camera_angle": "side"
      },
      "char_driver_squint": {
        "path": "keyed/char_driver_squint.png",
        "world_h": 0.44,
        "anchor": [
          0.5,
          1.0
        ],
        "camera_angle": "side",
        "character_id": "driver",
        "outfit": "steel_blue_tshirt",
        "accent": "#1E5A8A"
      },
      "char_driver_reach": {
        "path": "keyed/char_driver_reach.png",
        "world_h": 0.44,
        "anchor": [
          0.5,
          1.0
        ],
        "camera_angle": "side",
        "character_id": "driver",
        "outfit": "steel_blue_tshirt",
        "accent": "#1E5A8A"
      }
    }
  },
  "scenes": [
    {
      "id": "s01",
      "visual_mode": "STAGE",
      "mode": "formation",
      "start": 0.0,
      "end": 5.98,
      "plate": "plate_s01_dark_street",
      "narrator": {
        "present": false
      },
      "actors": [
        {
          "id": "car_dash",
          "sprite": "prop_car_dash",
          "class": "FORMATION_ENTER",
          "layer": 1,
          "wx": 0.56,
          "wy": 0.84,
          "scale": 1.0,
          "flip": false,
          "facing": "front",
          "shadow": true,
          "airborne": false,
          "enter_style": "rise_up",
          "enter_at": 0.15
        },
        {
          "id": "radio_knob",
          "sprite": "prop_radio_knob",
          "class": "FORMATION_ENTER",
          "layer": 2,
          "wx": 0.76,
          "wy": 0.4,
          "scale": 1.0,
          "flip": false,
          "facing": "front",
          "shadow": false,
          "airborne": true,
          "enter_style": "pop_scale",
          "enter_at": 0.45
        },
        {
          "id": "driver_s01",
          "sprite": "char_driver_squint",
          "class": "POSE_SEQUENCE",
          "layer": 2,
          "wx": 0.3,
          "wy": 0.85,
          "scale": 1.0,
          "flip": false,
          "facing": "right",
          "shadow": true,
          "airborne": false,
          "character_id": "driver",
          "poses": [
            {
              "at": 0.0,
              "sprite": "char_driver_squint",
              "flip": false
            },
            {
              "at": 3.2,
              "sprite": "char_driver_reach",
              "flip": false
            }
          ]
        }
      ],
      "camera": {
        "from": [
          1.0,
          0.5,
          0.5
        ],
        "to": [
          1.08,
          0.51,
          0.5
        ]
      },
      "transition_out": {
        "type": "wipe",
        "dur": 0.14
      },
      "subtitles": [
        {
          "start": 0.0,
          "end": 0.54,
          "text": "You are lost",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": []
        },
        {
          "start": 0.54,
          "end": 1.14,
          "text": "on a dark",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": []
        },
        {
          "start": 1.14,
          "end": 2.14,
          "text": "street looking for",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": []
        },
        {
          "start": 2.14,
          "end": 2.86,
          "text": "a house number,",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": []
        },
        {
          "start": 3.18,
          "end": 3.74,
          "text": "and your hand",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": []
        },
        {
          "start": 3.74,
          "end": 4.92,
          "text": "automatically reaches out",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": []
        },
        {
          "start": 4.92,
          "end": 5.44,
          "text": "to mute the",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": [
            "mute"
          ]
        },
        {
          "start": 5.44,
          "end": 5.98,
          "text": "car radio.",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": [
            "radio"
          ]
        }
      ]
    },
    {
      "id": "s02",
      "visual_mode": "NARRATOR_CUT",
      "mode": "simple",
      "start": 5.98,
      "end": 12.74,
      "plate": "plate_s02_narrator_desk",
      "narrator": {
        "present": true,
        "pose": "stickman_shrugging_in_doubt",
        "wx": 0.25,
        "wy": 0.94,
        "scale": 1.0,
        "flip": false,
        "pose_changes": [
          {
            "at": 2.84,
            "pose": "stickman_in_hoodie_squinting"
          },
          {
            "at": 4.82,
            "pose": "stickman_pointing_at_viewer"
          }
        ]
      },
      "actors": [],
      "camera": {
        "from": [
          1.0,
          0.5,
          0.5
        ],
        "to": [
          1.06,
          0.51,
          0.5
        ]
      },
      "transition_out": {
        "type": "cut"
      },
      "subtitles": [
        {
          "start": 0.58,
          "end": 1.3,
          "text": "Your eyes do",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": [
            "eyes"
          ]
        },
        {
          "start": 1.3,
          "end": 2.44,
          "text": "not have volume knobs,",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": []
        },
        {
          "start": 2.84,
          "end": 4.06,
          "text": "yet somehow turning",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": []
        },
        {
          "start": 4.06,
          "end": 4.82,
          "text": "down the music",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": []
        },
        {
          "start": 4.82,
          "end": 5.98,
          "text": "makes the numbers clearer.",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": [
            "clearer"
          ]
        }
      ]
    },
    {
      "id": "s03",
      "visual_mode": "STAGE",
      "mode": "simple",
      "start": 12.74,
      "end": 16.72,
      "plate": "plate_s03_memory_stage",
      "narrator": {
        "present": true,
        "pose": "stickman_gripping_head_in_panic",
        "wx": 0.23,
        "wy": 0.95,
        "scale": 0.95,
        "flip": false,
        "pose_changes": [
          {
            "at": 1.84,
            "pose": "stickman_head_exploding_with_color"
          }
        ]
      },
      "actors": [
        {
          "id": "brain_ram",
          "sprite": "prop_brain_ram",
          "class": "PROP_REACT",
          "layer": 1,
          "wx": 0.64,
          "wy": 0.735,
          "scale": 1.0,
          "flip": false,
          "facing": "left",
          "shadow": true,
          "airborne": false,
          "react_style": "shake",
          "trigger_at": 1.84
        }
      ],
      "camera": {
        "from": [
          1.0,
          0.5,
          0.5
        ],
        "to": [
          1.12,
          0.51,
          0.5
        ]
      },
      "transition_out": {
        "type": "crossfade",
        "dur": 0.35
      },
      "subtitles": [
        {
          "start": 0.0,
          "end": 0.54,
          "text": "This is not",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": []
        },
        {
          "start": 0.54,
          "end": 1.92,
          "text": "a superstition, your",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": []
        },
        {
          "start": 1.92,
          "end": 2.74,
          "text": "brain is literally",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": [
            "brain"
          ]
        },
        {
          "start": 2.74,
          "end": 3.66,
          "text": "running out of memory.",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": [
            "memory"
          ]
        }
      ]
    },
    {
      "id": "s04",
      "visual_mode": "FULL_ART",
      "mode": "simple",
      "start": 16.72,
      "end": 21.6,
      "plate": "plate_s04_ear_eye_wiring",
      "narrator": {
        "present": false
      },
      "actors": [],
      "camera": {
        "from": [
          1.02,
          0.5,
          0.5
        ],
        "to": [
          1.1,
          0.51,
          0.5
        ]
      },
      "transition_out": {
        "type": "wipe",
        "dur": 0.14
      },
      "subtitles": [
        {
          "start": 0.0,
          "end": 0.56,
          "text": "Your ears and",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": []
        },
        {
          "start": 0.56,
          "end": 1.98,
          "text": "eyes use separate wiring,",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": [
            "eyes"
          ]
        },
        {
          "start": 2.3,
          "end": 3.16,
          "text": "so music should",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": []
        },
        {
          "start": 3.16,
          "end": 4.24,
          "text": "not block your vision.",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": []
        }
      ]
    },
    {
      "id": "s05",
      "visual_mode": "STAGE",
      "mode": "formation",
      "start": 21.6,
      "end": 25.96,
      "plate": "plate_s05_cpu_stage",
      "narrator": {
        "present": true,
        "pose": "stickman_making_clarifying_point",
        "wx": 0.23,
        "wy": 0.95,
        "scale": 0.95,
        "flip": true,
        "pose_changes": [
          {
            "at": 1.8,
            "pose": "stickman_explaining_with_wide_hands"
          }
        ]
      },
      "actors": [
        {
          "id": "central_cpu",
          "sprite": "prop_central_cpu",
          "class": "FORMATION_ENTER",
          "layer": 1,
          "wx": 0.65,
          "wy": 0.77,
          "scale": 1.0,
          "flip": false,
          "facing": "front",
          "shadow": true,
          "airborne": false,
          "enter_style": "pop_scale",
          "enter_at": 0.2
        }
      ],
      "camera": {
        "from": [
          1.0,
          0.5,
          0.5
        ],
        "to": [
          1.05,
          0.51,
          0.5
        ]
      },
      "transition_out": {
        "type": "crossfade",
        "dur": 0.35
      },
      "subtitles": [
        {
          "start": 0.0,
          "end": 0.84,
          "text": "The catch is",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": []
        },
        {
          "start": 0.84,
          "end": 1.78,
          "text": "that higher thinking",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": []
        },
        {
          "start": 1.78,
          "end": 3.82,
          "text": "shares one central processor.",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": [
            "processor"
          ]
        }
      ]
    },
    {
      "id": "s06",
      "visual_mode": "FULL_ART",
      "mode": "simple",
      "start": 25.96,
      "end": 32.98,
      "plate": "plate_s06_highway_juggler",
      "narrator": {
        "present": false
      },
      "actors": [],
      "camera": {
        "from": [
          1.0,
          0.5,
          0.5
        ],
        "to": [
          1.08,
          0.51,
          0.5
        ]
      },
      "transition_out": {
        "type": "wipe",
        "dur": 0.14
      },
      "subtitles": [
        {
          "start": 0.0,
          "end": 0.7,
          "text": "When you cruise",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": []
        },
        {
          "start": 0.7,
          "end": 1.76,
          "text": "down an empty highway,",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": []
        },
        {
          "start": 2.14,
          "end": 3.48,
          "text": "your brain casually",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": [
            "brain"
          ]
        },
        {
          "start": 3.48,
          "end": 4.58,
          "text": "bounces between the",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": []
        },
        {
          "start": 4.58,
          "end": 5.22,
          "text": "lyrics and the",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": []
        },
        {
          "start": 5.22,
          "end": 5.88,
          "text": "road like a",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": []
        },
        {
          "start": 5.88,
          "end": 6.7,
          "text": "bored juggler.",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": [
            "juggler"
          ]
        }
      ]
    },
    {
      "id": "s07",
      "visual_mode": "STAGE",
      "mode": "formation",
      "start": 32.98,
      "end": 38.52,
      "plate": "plate_s07_sign_spike",
      "narrator": {
        "present": false
      },
      "actors": [
        {
          "id": "street_sign",
          "sprite": "prop_street_sign",
          "class": "FORMATION_ENTER",
          "layer": 1,
          "wx": 0.76,
          "wy": 0.74,
          "scale": 1.0,
          "flip": false,
          "facing": "right",
          "shadow": true,
          "airborne": false,
          "enter_style": "slide_in",
          "enter_at": 0.2,
          "from_side": "right"
        },
        {
          "id": "workload_gauge",
          "sprite": "prop_workload_gauge",
          "class": "PROP_REACT",
          "layer": 2,
          "wx": 0.48,
          "wy": 0.38,
          "scale": 1.0,
          "flip": false,
          "facing": "front",
          "shadow": false,
          "airborne": true,
          "react_style": "beat_pop",
          "trigger_at": 3.38
        },
        {
          "id": "driver_s07",
          "sprite": "char_driver_squint",
          "class": "POSE_SEQUENCE",
          "layer": 2,
          "wx": 0.28,
          "wy": 0.82,
          "scale": 1.0,
          "flip": false,
          "facing": "right",
          "shadow": true,
          "airborne": false,
          "character_id": "driver",
          "poses": [
            {
              "at": 0.0,
              "sprite": "char_driver_squint",
              "flip": false
            },
            {
              "at": 3.22,
              "sprite": "char_driver_reach",
              "flip": false
            }
          ]
        }
      ],
      "camera": {
        "from": [
          1.0,
          0.5,
          0.5
        ],
        "to": [
          1.1,
          0.51,
          0.5
        ]
      },
      "transition_out": {
        "type": "cut"
      },
      "subtitles": [
        {
          "start": 0.0,
          "end": 0.94,
          "text": "The moment you",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": []
        },
        {
          "start": 0.94,
          "end": 1.8,
          "text": "squint into the",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": []
        },
        {
          "start": 1.8,
          "end": 2.82,
          "text": "dark for street signs,",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": []
        },
        {
          "start": 3.24,
          "end": 5.02,
          "text": "your visual workload spikes.",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": [
            "spikes"
          ]
        }
      ]
    },
    {
      "id": "s08",
      "visual_mode": "STAGE",
      "mode": "formation",
      "start": 38.52,
      "end": 42.82,
      "plate": "plate_s08_funnel_stage",
      "narrator": {
        "present": true,
        "pose": "stickman_character_explaining_fr",
        "wx": 0.2,
        "wy": 0.94,
        "scale": 1.0,
        "flip": true,
        "pose_changes": [
          {
            "at": 1.98,
            "pose": "stickman_character_lecturing"
          }
        ]
      },
      "actors": [
        {
          "id": "attention_funnel",
          "sprite": "prop_attention_funnel",
          "class": "FORMATION_ENTER",
          "layer": 1,
          "wx": 0.58,
          "wy": 0.815,
          "scale": 1.0,
          "flip": false,
          "facing": "front",
          "shadow": true,
          "airborne": false,
          "enter_style": "drop_in",
          "enter_at": 0.2
        }
      ],
      "camera": {
        "from": [
          1.0,
          0.5,
          0.5
        ],
        "to": [
          1.06,
          0.51,
          0.5
        ]
      },
      "transition_out": {
        "type": "wipe",
        "dur": 0.14
      },
      "subtitles": [
        {
          "start": 0.0,
          "end": 1.04,
          "text": "Attention works like",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": []
        },
        {
          "start": 1.04,
          "end": 2.6,
          "text": "a single lane funnel,",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": [
            "funnel"
          ]
        },
        {
          "start": 2.98,
          "end": 3.58,
          "text": "not a highway.",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": []
        }
      ]
    },
    {
      "id": "s09",
      "visual_mode": "STAGE",
      "mode": "formation",
      "start": 42.82,
      "end": 51.78,
      "plate": "plate_s09_brain_scan",
      "narrator": {
        "present": true,
        "pose": "stickman_observing_with_head_tilt",
        "wx": 0.2,
        "wy": 0.95,
        "scale": 1.0,
        "flip": true,
        "pose_changes": [
          {
            "at": 3.22,
            "pose": "stickman_squinting_in_turquoise"
          },
          {
            "at": 6.18,
            "pose": "stickman_pointing_at_viewer"
          }
        ]
      },
      "actors": [
        {
          "id": "brain_scanner",
          "sprite": "prop_brain_scanner",
          "class": "FORMATION_ENTER",
          "layer": 1,
          "wx": 0.55,
          "wy": 0.77,
          "scale": 1.0,
          "flip": false,
          "facing": "front",
          "shadow": true,
          "airborne": false,
          "enter_style": "paper_unfold",
          "enter_at": 0.15
        },
        {
          "id": "volume_dial",
          "sprite": "prop_volume_dial",
          "class": "ROTATE_CENTER",
          "layer": 2,
          "wx": 0.88,
          "wy": 0.32,
          "scale": 1.0,
          "flip": false,
          "facing": "front",
          "shadow": false,
          "airborne": true,
          "deg_per_sec": -60
        }
      ],
      "camera": {
        "from": [
          1.0,
          0.5,
          0.5
        ],
        "to": [
          1.08,
          0.51,
          0.5
        ]
      },
      "transition_out": {
        "type": "crossfade",
        "dur": 0.35
      },
      "subtitles": [
        {
          "start": 0.0,
          "end": 0.8,
          "text": "Brain scans show",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": [
            "Brain"
          ]
        },
        {
          "start": 0.8,
          "end": 1.28,
          "text": "that when a",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": []
        },
        {
          "start": 1.28,
          "end": 2.6,
          "text": "visual puzzle gets hard,",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": []
        },
        {
          "start": 3.22,
          "end": 4.22,
          "text": "your brain physically",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": [
            "brain"
          ]
        },
        {
          "start": 4.22,
          "end": 5.26,
          "text": "dials down neural",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": []
        },
        {
          "start": 5.26,
          "end": 6.1,
          "text": "activity in your",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": []
        },
        {
          "start": 6.1,
          "end": 7.08,
          "text": "hearing centers to",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": []
        },
        {
          "start": 7.08,
          "end": 8.18,
          "text": "stop the overload.",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": [
            "overload"
          ]
        }
      ]
    },
    {
      "id": "s10",
      "visual_mode": "FULL_ART",
      "mode": "simple",
      "start": 51.78,
      "end": 58.86,
      "plate": "plate_s10_fender_bender",
      "narrator": {
        "present": false
      },
      "actors": [],
      "camera": {
        "from": [
          1.0,
          0.5,
          0.5
        ],
        "to": [
          1.12,
          0.51,
          0.5
        ]
      },
      "transition_out": {
        "type": "cut"
      },
      "subtitles": [
        {
          "start": 0.0,
          "end": 1.14,
          "text": "Multitasking is just",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": []
        },
        {
          "start": 1.14,
          "end": 2.48,
          "text": "rapid task switching,",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": []
        },
        {
          "start": 2.94,
          "end": 3.7,
          "text": "and your survival",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": []
        },
        {
          "start": 3.7,
          "end": 5.02,
          "text": "instincts refuse to",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": []
        },
        {
          "start": 5.02,
          "end": 5.74,
          "text": "risk a fender",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": [
            "fender"
          ]
        },
        {
          "start": 5.74,
          "end": 6.7,
          "text": "bender for a chorus.",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": [
            "bender"
          ]
        }
      ]
    },
    {
      "id": "s11",
      "visual_mode": "NARRATOR_CUT",
      "mode": "simple",
      "start": 58.86,
      "end": 61.724,
      "plate": "plate_s11_final_reveal",
      "narrator": {
        "present": true,
        "pose": "stickman_pointing_at_viewer",
        "wx": 0.25,
        "wy": 0.94,
        "scale": 1.0,
        "flip": false,
        "pose_changes": [
          {
            "at": 1.34,
            "pose": "stickman_explaining_with_wide_hands"
          }
        ]
      },
      "actors": [],
      "camera": {
        "from": [
          1.0,
          0.5,
          0.5
        ],
        "to": [
          1.12,
          0.51,
          0.5
        ]
      },
      "transition_out": {
        "type": "cut"
      },
      "subtitles": [
        {
          "start": 0.0,
          "end": 0.48,
          "text": "You mute the",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": [
            "mute"
          ]
        },
        {
          "start": 0.48,
          "end": 1.56,
          "text": "radio to give",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": [
            "radio"
          ]
        },
        {
          "start": 1.56,
          "end": 2.52,
          "text": "your eyes the brain.",
          "style": "normal",
          "chip": null,
          "size_frac": 0.038,
          "y": 0.88,
          "highlight_words": [
            "eyes",
            "brain"
          ]
        }
      ]
    }
  ]
}
`

---

## projects/2026-12-04_radio_vision/events.json

`json
[
  {
    "t": 0.1333,
    "type": "formation_start",
    "ref": "s01",
    "intensity": 2
  },
  {
    "t": 0.5,
    "type": "formation_drop",
    "ref": "car_dash",
    "wx": 0.56,
    "wy": 0.84,
    "scale": 0.42,
    "intensity": 3,
    "duration": 0.5,
    "note": "rise_up"
  },
  {
    "t": 0.8,
    "type": "formation_drop",
    "ref": "radio_knob",
    "wx": 0.76,
    "wy": 0.4,
    "scale": 0.24,
    "intensity": 2,
    "duration": 0.5,
    "note": "pop_scale"
  },
  {
    "t": 0.8,
    "type": "formation_end",
    "ref": "s01",
    "intensity": 1
  },
  {
    "t": 4.9333,
    "type": "stamp",
    "ref": "mute",
    "intensity": 2,
    "duration": 0.52
  },
  {
    "t": 5.4333,
    "type": "stamp",
    "ref": "radio",
    "intensity": 2,
    "duration": 0.54
  },
  {
    "t": 5.9667,
    "type": "narrator_enter",
    "ref": "stickman_shrugging_in_doubt",
    "intensity": 1
  },
  {
    "t": 6.0333,
    "type": "wipe",
    "ref": "s01",
    "intensity": 2,
    "duration": 0.133
  },
  {
    "t": 6.5333,
    "type": "stamp",
    "ref": "eyes",
    "intensity": 2,
    "duration": 0.72
  },
  {
    "t": 10.8,
    "type": "stamp",
    "ref": "clearer",
    "intensity": 2,
    "duration": 1.16
  },
  {
    "t": 12.7333,
    "type": "cut",
    "ref": "s02",
    "intensity": 1,
    "duration": 0.0
  },
  {
    "t": 14.5667,
    "type": "prop_react",
    "ref": "brain_ram",
    "wx": 0.64,
    "wy": 0.735,
    "intensity": 2,
    "note": "shake"
  },
  {
    "t": 14.6667,
    "type": "stamp",
    "ref": "brain",
    "intensity": 2,
    "duration": 0.82
  },
  {
    "t": 15.4667,
    "type": "stamp",
    "ref": "memory",
    "intensity": 2,
    "duration": 0.92
  },
  {
    "t": 16.7333,
    "type": "narrator_exit",
    "ref": "narrator",
    "intensity": 1
  },
  {
    "t": 16.9,
    "type": "crossfade",
    "ref": "s03",
    "intensity": 2,
    "duration": 0.333
  },
  {
    "t": 17.3,
    "type": "stamp",
    "ref": "eyes",
    "intensity": 2,
    "duration": 1.42
  },
  {
    "t": 21.6,
    "type": "narrator_enter",
    "ref": "stickman_making_clarifying_point",
    "intensity": 1
  },
  {
    "t": 21.6667,
    "type": "wipe",
    "ref": "s04",
    "intensity": 2,
    "duration": 0.133
  },
  {
    "t": 21.8,
    "type": "formation_start",
    "ref": "s05",
    "intensity": 2
  },
  {
    "t": 22.1667,
    "type": "formation_drop",
    "ref": "central_cpu",
    "wx": 0.65,
    "wy": 0.77,
    "scale": 0.44,
    "intensity": 3,
    "duration": 0.5,
    "note": "pop_scale"
  },
  {
    "t": 22.1667,
    "type": "formation_end",
    "ref": "s05",
    "intensity": 1
  },
  {
    "t": 23.3667,
    "type": "stamp",
    "ref": "processor",
    "intensity": 2,
    "duration": 2.04
  },
  {
    "t": 25.9667,
    "type": "narrator_exit",
    "ref": "narrator",
    "intensity": 1
  },
  {
    "t": 26.1333,
    "type": "crossfade",
    "ref": "s05",
    "intensity": 2,
    "duration": 0.333
  },
  {
    "t": 28.1,
    "type": "stamp",
    "ref": "brain",
    "intensity": 2,
    "duration": 1.34
  },
  {
    "t": 31.8333,
    "type": "stamp",
    "ref": "juggler",
    "intensity": 2,
    "duration": 0.82
  },
  {
    "t": 33.0333,
    "type": "wipe",
    "ref": "s06",
    "intensity": 2,
    "duration": 0.133
  },
  {
    "t": 33.1667,
    "type": "formation_start",
    "ref": "s07",
    "intensity": 2
  },
  {
    "t": 33.5333,
    "type": "formation_drop",
    "ref": "street_sign",
    "wx": 0.76,
    "wy": 0.74,
    "scale": 0.56,
    "intensity": 3,
    "duration": 0.5,
    "note": "slide_in"
  },
  {
    "t": 33.5333,
    "type": "formation_end",
    "ref": "s07",
    "intensity": 1
  },
  {
    "t": 36.2,
    "type": "stamp",
    "ref": "spikes",
    "intensity": 2,
    "duration": 1.78
  },
  {
    "t": 36.3333,
    "type": "prop_react",
    "ref": "workload_gauge",
    "wx": 0.48,
    "wy": 0.38,
    "intensity": 2,
    "note": "beat_pop"
  },
  {
    "t": 38.5333,
    "type": "cut",
    "ref": "s07",
    "intensity": 1,
    "duration": 0.0
  },
  {
    "t": 38.5333,
    "type": "narrator_enter",
    "ref": "stickman_character_explaining_fr",
    "intensity": 1
  },
  {
    "t": 38.7333,
    "type": "formation_start",
    "ref": "s08",
    "intensity": 2
  },
  {
    "t": 39.0667,
    "type": "formation_drop",
    "ref": "attention_funnel",
    "wx": 0.58,
    "wy": 0.815,
    "scale": 0.58,
    "intensity": 3,
    "duration": 0.5,
    "note": "drop_in"
  },
  {
    "t": 39.0667,
    "type": "formation_end",
    "ref": "s08",
    "intensity": 1
  },
  {
    "t": 39.5667,
    "type": "stamp",
    "ref": "funnel",
    "intensity": 2,
    "duration": 1.56
  },
  {
    "t": 42.8333,
    "type": "stamp",
    "ref": "Brain",
    "intensity": 2,
    "duration": 0.8
  },
  {
    "t": 42.9,
    "type": "wipe",
    "ref": "s08",
    "intensity": 2,
    "duration": 0.133
  },
  {
    "t": 43.0,
    "type": "formation_start",
    "ref": "s09",
    "intensity": 2
  },
  {
    "t": 43.3333,
    "type": "formation_drop",
    "ref": "brain_scanner",
    "wx": 0.55,
    "wy": 0.77,
    "scale": 0.44,
    "intensity": 3,
    "duration": 0.5,
    "note": "paper_unfold"
  },
  {
    "t": 43.3333,
    "type": "formation_end",
    "ref": "s09",
    "intensity": 1
  },
  {
    "t": 46.0667,
    "type": "stamp",
    "ref": "brain",
    "intensity": 2,
    "duration": 1.0
  },
  {
    "t": 49.9,
    "type": "stamp",
    "ref": "overload",
    "intensity": 2,
    "duration": 1.1
  },
  {
    "t": 51.7667,
    "type": "narrator_exit",
    "ref": "narrator",
    "intensity": 1
  },
  {
    "t": 51.9333,
    "type": "crossfade",
    "ref": "s09",
    "intensity": 2,
    "duration": 0.333
  },
  {
    "t": 56.8,
    "type": "stamp",
    "ref": "fender",
    "intensity": 2,
    "duration": 0.72
  },
  {
    "t": 57.5,
    "type": "stamp",
    "ref": "bender",
    "intensity": 2,
    "duration": 0.96
  },
  {
    "t": 58.8667,
    "type": "cut",
    "ref": "s10",
    "intensity": 1,
    "duration": 0.0
  },
  {
    "t": 58.8667,
    "type": "narrator_enter",
    "ref": "stickman_pointing_at_viewer",
    "intensity": 1
  },
  {
    "t": 58.8667,
    "type": "stamp",
    "ref": "mute",
    "intensity": 2,
    "duration": 0.48
  },
  {
    "t": 59.3333,
    "type": "stamp",
    "ref": "radio",
    "intensity": 2,
    "duration": 1.08
  },
  {
    "t": 60.4333,
    "type": "stamp",
    "ref": "eyes brain",
    "intensity": 2,
    "duration": 0.96
  }
]
`

---

## projects/2026-12-04_radio_vision/audio_plan.json

`json
{
  "meta": {
    "vo_path": "projects/2026-12-04_radio_vision/voiceover.wav",
    "runtime_s": 61.724,
    "tail_s": 0.0,
    "seed": 1,
    "format": "A",
    "timestamps_estimated": false
  },
  "music": [
    {
      "file": "sound_design/music/comedy light mood.mp3",
      "start": 0.0,
      "end": 61.724,
      "bed_db": -16,
      "open_db": -8,
      "in_fade": 0.3,
      "out_fade": 0.3,
      "src_offset": 0.0
    }
  ],
  "ambience": [
    {
      "file": "sound_design/foley/cicadas-chirping-at-night-long.mp3",
      "start": 0.0,
      "end": 13.5,
      "gain_db": -25,
      "in_fade": 1.0,
      "out_fade": 1.5
    }
  ],
  "silence_drops": [
    {
      "t_start": 58.65,
      "t_end": 59.15,
      "reason": "final_payoff_punchline"
    }
  ],
  "sfx": [
    {
      "t": 0.50,
      "file": "sound_design/impacts/punch.mp3",
      "gain_db": -6,
      "align": "peak",
      "pan": 0.12,
      "max_len_s": 0.45,
      "reverb": 0.2,
      "event_ref": "formation_drop_car_dash"
    },
    {
      "t": 0.80,
      "file": "sound_design/ui/bubble-pop.mp3",
      "gain_db": -8,
      "align": "peak",
      "pan": 0.52,
      "pitch_pct": 6,
      "max_len_s": 0.4,
      "event_ref": "formation_drop_radio_knob"
    },
    {
      "t": 6.03,
      "file": "sound_design/whooshes/simple-whoosh.mp3",
      "gain_db": -10,
      "align": "peak",
      "pan": 0.0,
      "event_ref": "wipe_s01"
    },
    {
      "t": 10.80,
      "file": "sound_design/foley/ding-idea.mp3",
      "gain_db": -11,
      "align": "peak",
      "pan": 0.0,
      "max_len_s": 0.7,
      "lowpass_hz": 6000,
      "event_ref": "stamp_clearer"
    },
    {
      "t": 14.57,
      "file": "sound_design/ui/ui-error-pop.mp3",
      "gain_db": -7,
      "align": "peak",
      "pan": 0.28,
      "max_len_s": 0.6,
      "reverb": 0.2,
      "event_ref": "prop_react_brain_ram"
    },
    {
      "t": 21.67,
      "file": "sound_design/whooshes/fast-swoosh.mp3",
      "gain_db": -10,
      "align": "peak",
      "pan": 0.0,
      "max_len_s": 0.65,
      "event_ref": "wipe_s04"
    },
    {
      "t": 22.17,
      "file": "sound_design/ui/digital-click.mp3",
      "gain_db": -8,
      "align": "peak",
      "pan": 0.30,
      "pitch_pct": -8,
      "event_ref": "formation_drop_central_cpu"
    },
    {
      "t": 26.13,
      "file": "sound_design/ui/cartoon_wink_magic_sparkle.mp3",
      "gain_db": -12,
      "align": "peak",
      "pan": 0.0,
      "max_len_s": 0.8,
      "lowpass_hz": 6500,
      "event_ref": "crossfade_s05"
    },
    {
      "t": 33.03,
      "file": "sound_design/whooshes/fast-swoosh2.mp3",
      "gain_db": -10,
      "align": "peak",
      "pan": 0.0,
      "max_len_s": 0.65,
      "event_ref": "wipe_s06"
    },
    {
      "t": 33.53,
      "file": "sound_design/impacts/slap.mp3",
      "gain_db": -8,
      "align": "peak",
      "pan": 0.52,
      "pitch_pct": -10,
      "reverb": 0.2,
      "event_ref": "formation_drop_street_sign"
    },
    {
      "t": 36.33,
      "file": "sound_design/foley/floraphonic-buzzer-wrong.mp3",
      "gain_db": -9,
      "align": "peak",
      "pan": -0.04,
      "max_len_s": 0.6,
      "lowpass_hz": 5500,
      "event_ref": "prop_react_workload_gauge"
    },
    {
      "t": 39.07,
      "file": "sound_design/impacts/body-hit-groundthud.mp3",
      "gain_db": -6,
      "align": "peak",
      "pan": 0.16,
      "max_len_s": 0.6,
      "reverb": 0.25,
      "event_ref": "formation_drop_attention_funnel"
    },
    {
      "t": 42.90,
      "file": "sound_design/whooshes/simple-whoosh.mp3",
      "gain_db": -10,
      "align": "peak",
      "pan": 0.0,
      "pitch_pct": 8,
      "event_ref": "wipe_s08"
    },
    {
      "t": 43.33,
      "file": "sound_design/ui/single-mouse-click.mp3",
      "gain_db": -9,
      "align": "peak",
      "pan": 0.10,
      "max_len_s": 0.5,
      "event_ref": "formation_drop_brain_scanner"
    },
    {
      "t": 49.90,
      "file": "sound_design/impacts/zap-hit.mp3",
      "gain_db": -9,
      "align": "peak",
      "pan": 0.0,
      "max_len_s": 0.6,
      "lowpass_hz": 6000,
      "event_ref": "stamp_overload"
    },
    {
      "t": 56.80,
      "file": "sound_design/impacts/meme-thud-sound.mp3",
      "gain_db": -7,
      "align": "peak",
      "pan": 0.0,
      "max_len_s": 0.7,
      "reverb": 0.25,
      "event_ref": "stamp_fender"
    },
    {
      "t": 58.87,
      "file": "sound_design/impacts/table-smash.mp3",
      "gain_db": -6,
      "align": "peak",
      "pan": 0.0,
      "max_len_s": 0.55,
      "pitch_pct": -6,
      "reverb": 0.25,
      "event_ref": "narrator_enter_final"
    },
    {
      "t": 60.43,
      "file": "sound_design/ui/magic-strike.mp3",
      "gain_db": -10,
      "align": "peak",
      "pan": 0.0,
      "max_len_s": 0.8,
      "lowpass_hz": 6500,
      "event_ref": "stamp_eyes_brain"
    }
  ]
}
`

---

## projects/2026-12-04_radio_vision/final_audio_report.json

`json
{
  "integrated_lufs": -13.98,
  "true_peak_dbtp": -1.0,
  "lra": 2.3,
  "music_under_vo_db_rel_vo": -16.5,
  "sfx_count": 18,
  "silence_drops": 1,
  "premaster_peak": 0.977,
  "duration_s": 61.72
}
`

---

## tools/watermark_remover.py

`python
#!/usr/bin/env python3
"""
watermark_remover.py - Remove the 4-pointed Gemini star watermark from plates and #FF00FF sprites.

Modes:
  1. Plates (Layer 0 / Layer 1 cream paper or full artwork):
     Auto-detects the star's position, radius, and opacity in the bottom-right corner,
     inverts alpha blending (I_orig = (I_obs - alpha * 255) / (1 - alpha)), and runs
     a 2 px Telea inpaint pass along the anti-aliased star boundary.
  2. Chroma-Key Sprites (#FF00FF):
     Activated explicitly via --chroma-magenta (or automatically when the bottom-right
     corner background is detected as #FF00FF). Overwrites the watermark bounding box
     with solid flat #FF00FF (255, 0, 255) instead of blurry inpainting so chroma.py
     never leaves a corner artifact.

Usage:
  python tools/watermark_remover.py projects/<slug>/raw_assets/ --out projects/<slug>/assets/
  python tools/watermark_remover.py sprite.png --out sprite_clean.png --chroma-magenta
  python tools/watermark_remover.py path/to/folder --in-place
"""

import argparse
from pathlib import Path
import cv2
import numpy as np
from PIL import Image


SUPERELLIPSE_P = 0.615
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}


def make_superstar_mask(
    shape: tuple[int, int],
    cx: float,
    cy: float,
    radius: float,
    p: float = SUPERELLIPSE_P,
    ss: int = 8,
) -> np.ndarray:
    """Generate an anti-aliased 4-pointed superellipse star mask in [0, 1]."""
    h, w = shape
    ys = (np.arange(h * ss) + 0.5) / ss - 0.5
    xs = (np.arange(w * ss) + 0.5) / ss - 0.5
    dx = np.abs(xs[None, :] - cx) / radius
    dy = np.abs(ys[:, None] - cy) / radius
    inside = (dx ** p + dy ** p) <= 1.0
    return inside.reshape(h, ss, w, ss).mean(axis=(1, 3)).astype(np.float32)


def is_magenta_background(roi_rgb: np.ndarray) -> bool:
    """Detect whether the ROI's outer border/corner is flat chroma-key #FF00FF."""
    border = np.concatenate(
        [roi_rgb[-16:, :].reshape(-1, 3), roi_rgb[:, -16:].reshape(-1, 3)], axis=0
    ).astype(np.int16)
    score = np.minimum(border[:, 0], border[:, 2]) - border[:, 1]
    return float(np.median(score)) > 140.0


def detect_watermark(
    roi_rgb: np.ndarray,
    radii: np.ndarray | None = None,
) -> tuple[float, float, float, float]:
    """Locate (cx, cy, radius, score) of the star in a bottom-right ROI via gradient matching."""
    gray = roi_rgb.mean(axis=2)
    gx = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)

    if radii is None:
        radii = np.linspace(20, 68, 25)

    best: tuple[float, float, float, float] | None = None
    for r in radii:
        tmpl_size = int(np.ceil(r * 2.5))
        if tmpl_size % 2 == 1:
            tmpl_size += 1
        if tmpl_size >= min(roi_rgb.shape[:2]):
            continue
        half = tmpl_size / 2.0
        tmpl = make_superstar_mask((tmpl_size, tmpl_size), half, half, float(r), ss=4)
        tgx = cv2.Sobel(tmpl, cv2.CV_32F, 1, 0, ksize=3)
        tgy = cv2.Sobel(tmpl, cv2.CV_32F, 0, 1, ksize=3)
        norm = float(np.sqrt((tgx ** 2 + tgy ** 2).sum()))
        if norm == 0:
            continue
        score_map = (
            cv2.matchTemplate(gx, tgx, cv2.TM_CCORR)
            + cv2.matchTemplate(gy, tgy, cv2.TM_CCORR)
        ) / norm
        _, max_val, _, max_loc = cv2.minMaxLoc(score_map)
        if best is None or max_val > best[0]:
            best = (float(max_val), max_loc[0] + half, max_loc[1] + half, float(r))

    if best is None:
        raise RuntimeError("ROI too small to detect watermark.")
    return best[1], best[2], best[3], best[0]


def estimate_alpha(roi_rgb: np.ndarray, star_m: np.ndarray) -> float:
    """Estimate watermark opacity by comparing the inner star boundary to its outer ring."""
    inside = (star_m > 0.95).astype(np.uint8)
    outer_ring = (
        cv2.dilate(inside, np.ones((15, 15), np.uint8))
        - cv2.dilate(inside, np.ones((5, 5), np.uint8))
    ) > 0
    inner_ring = (inside - cv2.erode(inside, np.ones((11, 11), np.uint8))) > 0

    if not outer_ring.any() or not inner_ring.any():
        return 0.35

    i_in = float(np.median(roi_rgb[inner_ring]))
    i_out = float(np.median(roi_rgb[outer_ring]))
    if i_out >= 254.0:
        return 0.35
    return float(np.clip((i_in - i_out) / (255.0 - i_out), 0.15, 0.75))


def clean_image(
    image_path: Path,
    out_path: Path,
    chroma_magenta: bool | None = None,
    alpha_override: float | None = None,
    radius_override: float | None = None,
) -> None:
    """Remove watermark from one image and write to out_path."""
    im = Image.open(image_path)
    arr = np.array(im)
    rgb = arr[:, :, :3].astype(np.float32)
    h, w, _ = rgb.shape

    roi_size = min(300, h, w)
    x0, y0 = w - roi_size, h - roi_size
    roi = rgb[y0:h, x0:w]

    use_magenta = (
        chroma_magenta
        if chroma_magenta is not None
        else (
            "sprites" in [p.lower() for p in image_path.parts]
            or is_magenta_background(roi)
        )
    )

    radii = np.array([radius_override]) if radius_override is not None else None
    cx, cy, radius, score = detect_watermark(roi, radii=radii)

    out_arr = arr.copy()
    if use_magenta:
        # Solid flat #FF00FF fill over the detected watermark bounding box (or skip if corner is already solid magenta)
        if is_magenta_background(roi) and score > 400.0:
            pad = int(np.ceil(radius)) + 6
            bx0 = max(0, int(round(cx)) - pad)
            bx1 = min(roi_size, int(round(cx)) + pad + 1)
            by0 = max(0, int(round(cy)) - pad)
            by1 = min(roi_size, int(round(cy)) + pad + 1)
            roi_u8 = roi.astype(np.uint8).copy()
            # Fill watermark box with exact flat #FF00FF
            roi_u8[by0:by1, bx0:bx1] = (255, 0, 255)
            out_arr[y0:h, x0:w, :3] = roi_u8
            mode_tag = f"chroma-magenta box ({bx1 - bx0}x{by1 - by0})"
        else:
            # Explicit --chroma-magenta with non-standard corner or already clean: only fill where magenta-like watermark exists
            if chroma_magenta:
                pad = int(np.ceil(radius)) + 6
                bx0 = max(0, int(round(cx)) - pad)
                bx1 = min(roi_size, int(round(cx)) + pad + 1)
                by0 = max(0, int(round(cy)) - pad)
                by1 = min(roi_size, int(round(cy)) + pad + 1)
                roi_u8 = roi.astype(np.uint8).copy()
                roi_u8[by0:by1, bx0:bx1] = (255, 0, 255)
                out_arr[y0:h, x0:w, :3] = roi_u8
                mode_tag = f"chroma-magenta forced ({bx1 - bx0}x{by1 - by0})"
            else:
                mode_tag = "chroma-magenta skipped (already clean)"
    else:
        star_m = make_superstar_mask((roi_size, roi_size), cx, cy, radius, ss=8)
        alpha = alpha_override if alpha_override is not None else estimate_alpha(roi, star_m)
        a3d = (star_m * alpha)[:, :, None]
        clean_roi = np.clip((roi - a3d * 255.0) / (1.0 - a3d), 0, 255).astype(np.uint8)
        edge = ((star_m > 0.005) & (star_m < 0.98)).astype(np.uint8) * 255
        edge = cv2.dilate(edge, np.ones((3, 3), np.uint8), iterations=1)
        final_roi = cv2.inpaint(clean_roi, edge, 2, cv2.INPAINT_TELEA)
        out_arr[y0:h, x0:w, :3] = final_roi
        mode_tag = f"plate alpha={alpha:.3f}"

    out_path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(out_arr).save(out_path)
    print(f"Cleaned {image_path.name} -> {out_path} [{mode_tag}, cx={x0+cx:.1f}, cy={y0+cy:.1f}, R={radius:.1f}]")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Remove Gemini watermark from plates and #FF00FF chroma-key sprites."
    )
    parser.add_argument("target", type=Path, help="Input image file or directory")
    parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help="Output file or directory (preserves relative subfolders when target is a dir)",
    )
    parser.add_argument("--in-place", action="store_true", help="Overwrite input files")
    parser.add_argument(
        "--chroma-magenta",
        action="store_true",
        help="Force overwriting the watermark bounding box with solid flat #FF00FF",
    )
    parser.add_argument("--alpha", type=float, default=None, help="Override plate opacity")
    parser.add_argument("--radius", type=float, default=None, help="Override star radius")
    args = parser.parse_args()

    target: Path = args.target
    chroma_flag: bool | None = True if args.chroma_magenta else None

    if target.is_file():
        if args.in_place:
            out_path = target
        elif args.out is not None:
            out_path = args.out / target.name if args.out.is_dir() else args.out
        else:
            out_path = target.with_name(f"{target.stem}_clean{target.suffix}")
        clean_image(
            target,
            out_path,
            chroma_magenta=chroma_flag,
            alpha_override=args.alpha,
            radius_override=args.radius,
        )
    elif target.is_dir():
        files = sorted(
            f
            for f in target.rglob("*")
            if f.is_file() and f.suffix.lower() in IMAGE_EXTS and not f.stem.endswith("_clean")
        )
        for f in files:
            rel = f.relative_to(target)
            if args.in_place:
                out_path = f
            elif args.out is not None:
                out_path = args.out / rel
            else:
                out_path = f.with_name(f"{f.stem}_clean{f.suffix}")
            clean_image(
                f,
                out_path,
                chroma_magenta=chroma_flag,
                alpha_override=args.alpha,
                radius_override=args.radius,
            )
    else:
        raise FileNotFoundError(f"Target not found: {target}")


if __name__ == "__main__":
    main()
`

---

## tools/merge_vo.py

`python
#!/usr/bin/env python3
"""
merge_vo.py - FFmpeg WAV chunk stitcher & 48 kHz PCM normalizer.

Concatenates 1 or more downloaded voiceover .wav chunks in natural filename order,
trims trailing silence gaps >0.25s between chunks (and excess leading silence on
chunks 2..N), resamples to 48000 Hz PCM, and writes voiceover.wav.

Usage:
  python tools/merge_vo.py projects/<slug>/vo_chunks/ --out projects/<slug>/voiceover.wav
  python tools/merge_vo.py chunk_01.wav chunk_02.wav --out voiceover.wav --channels 2
"""

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def natural_key(path: Path):
    return [int(tok) if tok.isdigit() else tok.lower() for tok in re.split(r"(\d+)", path.name)]


def collect_chunks(inputs: list[Path]) -> list[Path]:
    chunks: list[Path] = []
    for p in inputs:
        if p.is_dir():
            chunks.extend(sorted((f for f in p.iterdir() if f.is_file() and f.suffix.lower() == ".wav"), key=natural_key))
        elif p.is_file():
            chunks.append(p)
        else:
            raise FileNotFoundError(f"Input not found: {p}")
    if not chunks:
        raise RuntimeError("No .wav chunks found to merge.")
    return chunks


def normalize_chunk(
    src: Path,
    dst: Path,
    idx: int,
    sample_rate: int,
    channels: int,
    max_gap_s: float,
    silence_db: float,
) -> None:
    """Trim trailing silence > max_gap_s (and excess leading silence on chunk >0), resample to 48 kHz PCM."""
    keep_tail = min(0.15, max_gap_s)
    filters = []
    if idx > 0:
        # Trim dead leading silence on stitched chunks while preserving a crisp 0.08s breath
        filters.append(f"silenceremove=start_periods=1:start_silence=0.08:start_threshold={silence_db}dB")
    # Reverse -> trim silence beyond keep_tail -> reverse back so internal speech pauses are untouched
    filters.append(
        f"areverse,silenceremove=start_periods=1:start_silence={keep_tail:.3f}:start_threshold={silence_db}dB,areverse"
    )
    af = ",".join(filters)

    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-v", "error",
        "-i", str(src),
        "-af", af,
        "-ar", str(sample_rate),
        "-ac", str(channels),
        "-c:a", "pcm_s16le",
        str(dst),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg failed on {src}: {res.stderr}")


def main() -> None:
    ap = argparse.ArgumentParser(
        description="Concatenate voiceover .wav chunks, trim >0.25s silence gaps, and normalize to 48 kHz PCM."
    )
    ap.add_argument("inputs", nargs="+", type=Path, help="Directory of .wav chunks or explicit .wav files")
    ap.add_argument("--out", type=Path, default=Path("voiceover.wav"), help="Output master voiceover.wav path")
    ap.add_argument("--sr", type=int, default=48000, help="Output sample rate in Hz (default: 48000)")
    ap.add_argument("--channels", type=int, default=1, choices=[1, 2], help="1=mono (default), 2=stereo")
    ap.add_argument("--max-gap", type=float, default=0.25, help="Trim trailing silence longer than this (seconds)")
    ap.add_argument("--silence-db", type=float, default=-45.0, help="Silence threshold in dB (default: -45)")
    args = ap.parse_args()

    chunks = collect_chunks(args.inputs)
    args.out.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="merge_vo_") as tmpdir:
        tmp_path = Path(tmpdir)
        norm_files: list[Path] = []
        for idx, chunk in enumerate(chunks):
            dst = tmp_path / f"norm_{idx:04d}.wav"
            normalize_chunk(chunk, dst, idx, args.sr, args.channels, args.max_gap, args.silence_db)
            norm_files.append(dst)

        if len(norm_files) == 1:
            shutil.move(str(norm_files[0]), str(args.out))
        else:
            list_file = tmp_path / "concat.txt"
            lines = [f"file '{p.as_posix()}'" for p in norm_files]
            list_file.write_text("\n".join(lines) + "\n", encoding="utf-8")

            cmd = [
                "ffmpeg", "-y", "-hide_banner", "-v", "error",
                "-f", "concat", "-safe", "0",
                "-i", str(list_file),
                "-ar", str(args.sr),
                "-ac", str(args.channels),
                "-c:a", "pcm_s16le",
                str(args.out),
            ]
            res = subprocess.run(cmd, capture_output=True, text=True)
            if res.returncode != 0:
                sys.exit(f"FFmpeg concat failed: {res.stderr}")

    print(f"Merged {len(chunks)} chunk(s) -> {args.out} ({args.sr} Hz, {args.channels}ch PCM)")


if __name__ == "__main__":
    main()
`

---

## .agents/skills/topic-selector/SKILL.md

`markdown
---
name: topic-selector
description: Research, validate, and select high-demand, low-competition video topics for stickman explainer videos across 5 Curiosity, Science & Nostalgia Pillars using YouTube curiosity-gap arbitrage, viral public curiosity threads, and real-time trend scoring. Use whenever the user asks to find a video topic, pick what video to make next, research viral YouTube ideas, check YouTube format gaps (Shorts vs Long), or generate a topic brief for script-writer. Does NOT write the full script or design scenes.
---
# Topic Selector

Finds high-demand, low-competition curiosity, science, and nostalgia topics and turns the best candidate into a research-backed brief for `script-writer`. Pipeline position: `topic-selector` -> `script-writer` -> TTS voiceover -> `designer` -> `animator` -> `audio-designer` mux.

## When to Use

- The user asks for video ideas, viral topics, niche research, or what video to make next.
- The user wants to check YouTube competition and format gaps (Short vs. Mid-Form vs. Long-Form) around a curiosity, science, survival, or universal human-habit topic.
- The user wants a research-backed topic brief with real-world physics, biology, or psychology mechanisms for `script-writer`.

## Step 1 - Filter by the 5 Stickman Curiosity, Science & Nostalgia Pillars

Restrict topic discovery **strictly** to these **5 high-retention Stickman Curiosity, Science & Nostalgia Pillars**:

1. **Absurd Survival ("Could You?"):** Wild survival hypotheticals tested with real biomechanics, physics, and math (e.g., outrunning a T-Rex, surviving bizarre falls, absurd animal matchups).
2. **Awkward 3 AM Brain & Body Glitches:** Hyper-relatable weird mental or physical sensations explained with real neuroscience and biology (e.g., sudden urges on high ledges, cringing at a 7-year-old memory at 2 AM, holding in a sneeze).
3. **Impossible Physics Escalations:** Breaking one rule of reality and simulating the real chain-reaction math (e.g., gravity flipping sideways for 3 seconds, everyone jumping at once, extreme speed/scale thought experiments).
4. **Everyday Paranoia & Myths (Scientifically Tested):** Childhood fears, weird "what if I never..." questions, and urban legends put through real numbers and physics.
5. **Universal Nostalgia & Unspoken Human Habits ("Things Everybody Does, Nobody Explains Why"):** Shared nostalgic quirks and weird unspoken behaviors everyone secretly does (e.g., racing raindrops on car windows, turning down the radio to see better while parking, childhood perception illusions, awkward universal social reflexes) explained through real psychology, perception science, or evolutionary biology.

Reject topics outside these 5 pillars (such as dry political commentary, celebrity gossip, or pure news recaps without a testable scientific, biomechanical, or psychological mechanism) unless the user explicitly requests another niche.

## Step 2 - Run Curiosity-Gap Demand & Format-Gap Validation

Use YouTube search and web search (including viral public curiosity threads on `r/AskScience`, `r/NoStupidQuestions`, `r/Showerthoughts`, and `r/DoesAnybodyElse`) to test every candidate topic under one of two tracks. Never guess view counts or invent social metrics.

### Track 1 - Evergreen Curiosity & Format-Gap Arbitrage

1. **Demand Proof (YouTube + Public Curiosity Threads):**
   - Search YouTube for the topic (target **1,000,000+ views** on at least one existing video OR strong multi-hundred-thousand-view demand paired with high-upvote viral public curiosity threads on `r/AskScience`, `r/NoStupidQuestions`, `r/Showerthoughts`, or `r/DoesAnybodyElse`).
   - Look specifically for **execution gaps** where existing videos are dry textbook lectures, stock-footage slideshows, or shallow 10-second memes with **zero scientific stickman breakdown**.
2. **Apply the Format-Gap Matrix:**

| What Exists on YouTube | What Is Missing / Weak | Selected Format |
| :--- | :--- | :--- |
| Long video (8+ min) or dry lecture exists, but NO punchy Short (<60s) | Tight 45-second second-person simulation + scientific twist | **Format A** (Short, 35-60s) |
| Viral Short (<60s) or 10-second meme exists, but NO deep Long explainer (10-15 min) | Escalating stickman simulation + full physics/neuroscience breakdown | **Format C** (Long, 10-15 min) |
| Both Long and Short exist with 1M+ views | Check for a **stickman-simulation gap** (existing videos are >2 years old, dry talking-head lectures, or stock-footage slideshows with zero visual math or deadpan banter) | **Format B** (Mid-Form, 3-5 min) ONLY if a clear gap exists; otherwise **REJECT** |

### Track 2 - Rising Viral Curiosity / Trend (0-14 Days Old)

Use Track 2 for fresh viral questions, viral challenges, or newly trending scientific findings that have not had time to reach 1M YouTube views:

1. **Check Public Velocity Signals:** Search recent YouTube upload spikes (smaller channels getting 5x-10x normal views), viral `r/AskScience` / `r/NoStupidQuestions` / `r/Showerthoughts` / `r/DoesAnybodyElse` threads, and mainstream science/news coverage. Report only verifiable public signals without fabricating private API counts.
2. **Score Momentum and Hook (1-10 Scale):**
   - **Trend Velocity (1-10):** Breadth of public curiosity + rapid view/thread growth.
   - **Hook Strength (1-10):** Presence of an instant second-person dilemma, counterintuitive scientific verdict, or universal habit call-out in sentence 1.
   - **Threshold:** Greenlight only if **both scores are 7/10 or higher**. Assign **Format A** for fast single-mechanism questions or **Format B (3-5 min)** for multi-step escalations.

## Step 3 - Build the Verified Science / Psychology Fact Bank

Before outputting the winning topic, run a focused research pass on the winner to collect **4 to 6 concrete, verifiable scientific or psychological facts** so `script-writer` never relies on made-up pop-science myths:

- Exact real-world mechanisms (neuroscience, biomechanics, physics, perception science, or evolutionary biology).
- Concrete numbers (forces, speeds, pressures, neural delays, probabilities, or thresholds).
- Relatable visual scale comparisons (so `script-writer` and `designer` can translate abstract units into stickman visuals).
- The final scientific twist, survival loophole, or evolutionary payoff.

## Step 4 - Output Format

Deliver two clear sections in every response:

1. **Candidate Evaluation Table:** Compare the top 3 searched candidates side-by-side (`Topic`, `Pillar`, `Track`, `YouTube & Thread Proof`, `Format Gap`, `Hook Score`, `Decision`).
2. **Winning `script-writer` Brief:** Provide a structured handoff block for the #1 greenlit topic containing:
   - **Topic Title and Pillar**
   - **Validation Proof:** Exact YouTube gap found (with top video title, view count, upload age, and/or viral public curiosity thread signals).
   - **Target Format:** `Format A (35-60s)`, `Format B (3-5 min)`, or `Format C (10-15 min)` and why this length wins.
   - **Recommended Hook Type:** Pick the best fit from `script-writer` (`Hook Type A: Mid-Scenario Drop-In`, `Hook Type B: Absurd Scientific Verdict`, `Hook Type C: Universal Habit Call-Out`, or `Hook Type D: Impossible Premise`) plus a 1-sentence opening angle.
   - **Verified Science / Psychology Fact Bank:** 4 to 6 bulleted concrete mechanisms, numbers, relatable scale comparisons, and the final scientific twist or survival loophole.

## Gotchas

- Never fabricate YouTube view counts, Reddit upvotes, or social metrics. Only cite metrics visible in search results.
- Never approve a topic outside the **5 Stickman Curiosity, Science & Nostalgia Pillars** unless the user explicitly requests another niche.
- Never approve pop-science myths without verifying the real underlying physics, biology, or psychology mechanism.
- Never write the full spoken script inside `topic-selector`; hand off the structured brief so `script-writer` handles prose and TTS formatting.
`

---

## .agents/skills/script-writer/SKILL.md

`markdown
---
name: script-writer
description: Write high-retention, TTS-safe spoken scripts for stickman curiosity, science, survival, and universal-habit explainer videos using second-person simulation escalation, visceral stickman math, deadpan 70/30 safety-briefing banter, real science accuracy, and varied closers. Use whenever the user asks to write, draft, rewrite, or polish a stickman video script for YouTube Shorts, Instagram Reels, mid-form explainers, or long-form YouTube videos (outputting raw TTS-ready paragraphs saved as script.txt).
---
# Script Writer

Write high-retention, TTS-safe spoken scripts strictly for **stickman animation** videos across the 5 Curiosity, Science & Nostalgia Pillars. Output **100% raw spoken paragraphs only** - zero headers, zero chapter titles, zero bold labels, zero beat tags, zero 4.5s cut scenes, zero camera/lighting metadata, and zero JSON. The output must be ready to copy-paste straight into a voice generator.

## When to Use

- The user asks to write, draft, rewrite, or tighten a video script for a stickman curiosity, science, survival, or universal-habit YouTube Short, Instagram Reel, 1-5 minute video, or 10-15 minute long-form YouTube video.

## Step 1 - Choose the Target Format

Pick ONE format based on the target video length:

- **Format A (Short-Form Stickman, 35-60s):** 145-195 spoken words. Fast second-person simulation + scientific twist.
- **Format B (Mid-Form Stickman, 1-5 min):** 250-900 spoken words (~2.5-3 words/sec). Escalating simulation + deadpan breakdown.
- **Format C (Long-Form Stickman, 10-15 min):** 1,500-2,700 spoken words (~2.5-3 words/sec). Deep escalating simulation + full science/psychology breakdown.

If the user does not specify a length, default to **Format A** for Shorts/Reels, **Format B** for short explainers, and **Format C** for long-form YouTube videos.

## Step 2 - Apply Universal Script Rules (All Formats)

Enforce every rule below regardless of format:

1. **Raw Spoken Script Only (Zero Headers or Labels):** Output clean narration paragraphs ready for direct TTS paste. NEVER include section headers, chapter titles, bold subheadings, beat tags, 4.5s cut-scene blocks, camera angles, lighting tags, or JSON.
2. **Second-Person Simulation & Curiosity Escalation (Rotate 4 Niche-Matched Hook Types):** Drop the viewer straight into the scenario or universal habit using `"you"` instead of chronological history summaries. NEVER open with `"Have you ever wondered..."`, `"At three AM..."`, `"Did you know..."`, `"this is the story of"`, or `"You are sitting in a bar..."`. Match Sentence 1 to the pillar and rotate across these 4 hook types so consecutive videos never share the same skeleton:

   - *Hook Type A (Mid-Scenario Drop-In):* Start mid-action inside the absurd thought experiment or survival test.
   - *Hook Type B (Absurd Scientific Verdict):* Drop the counterintuitive real-science outcome or jaw-dropping number in sentence 1.
   - *Hook Type C (Universal Habit Call-Out):* Call out the exact awkward habit or nostalgic thing everyone secretly does, then immediately expose the brain glitch behind it.
   - *Hook Type D (Impossible Premise):* Break one law of physics in sentence 1 and start the second-by-second countdown.
   - *Anti-Repetition Rule:* Use `"You would expect X, right? Wrong..."` **sparingly** - never twice in the same script and never on back-to-back uploads.

3. **Causal Bridges, Organic Viewer Investment, and Zero Phrasing Crutches:**

   - **Ban Generic Hype Filler:** NEVER use generic "YouTube-slop" transitions like `"Pretty interesting, right?"`, `"Wait, it gets even more ridiculous"`, `"Hold on, because it gets even crazier"`, or `"And this is where things get wild."` Never ask the audience if your script is interesting.
   - **Ban Recurring Phrasing Crutches:** NEVER use `"How do you even..."` (`"How do you even survive/handle..."`), `"sitting right in front of you"`, or `"sitting on the table"` padding. Use tight, direct transitions instead (e.g., `"Look at the math."`, `"Your brain panics first."`, `"Now double the speed."`).
   - **Use Causal Bridges:** Connect every escalation by showing how the previous physical or biological reaction directly triggers the next failure or habit.
   - **Organic Viewer-Investment Prompts:** Pull the viewer into a real-time split-second choice ONLY when a genuine dilemma exists (e.g., `"Do you lock your knees, or do you roll sideways?"`) without repeating `"Put yourself in the shoes of..."`.

4. **Continuous Causal Flow & Setup-Payoff Discipline:** Write the narration as one unbroken spoken simulation where every paragraph escalates causally from the last. Never bolt on a random new fact late in the script with zero prior setup. Either plant the mechanism earlier or cut it.
5. **TTS-Safe Text Only:** Write every number phonetically in spoken lines. Use zero digits (`0-9`), zero symbols (`$`, `%`, `&`, `@`, `/`, `#`), and zero em-dashes or en-dashes. Use only periods, commas, and question marks for crisp TTS pacing.
6. **Real Science / Psychology Accuracy Gate & Visceral Stickman Math:**

   - **Real Science / Psychology Accuracy Gate:** Every biological, physical, or psychological explanation must be grounded in real science - zero made-up pop-science myths. Do not invent fake brain chemicals or fake physics rules for laughs.
   - **Visceral Stickman Math:** Never dump raw textbook units alone (like `"four thousand newtons"` or `"two hundred milliseconds"`). Translate every force, speed, pressure, or neural delay into a vivid visual comparison a stickman animation can immediately show (e.g., `"like dropping a compact car onto your kneecaps"` or `"slower than a blink"`).
   - **Zero Tired Cliches:** Keep every line in active voice. Cut textbook bloat and narrator cliches (`"believe it or not"`, `"this actually happens"`).

7. **Enforced 70/30 Deadpan Safety-Briefing Banter:** Keep 70% pure causal simulation momentum and 30% brutally literal, deadpan banter. Treat absurd three-AM thoughts, impossible physics disasters, and awkward universal human habits with the calm seriousness of an airline safety briefing (zero forced internet slang, zero meme-speak, and zero cryptic surrealism). Include at least 2-3 clear banter punches per Short or per major section in 5+ minute scripts, always tied directly to the physical or mental absurdity in the scene.
8. **Optional Verified Quotes Only (Zero Invented Dialogue):** Spoken quotes are optional - include one ONLY if a real, verifiable quote genuinely fits the scientific or historical point. NEVER invent fake dialogue or corny banter quotes to hit a quota.
9. **Reveal Architecture:** Escalate through crisp mini-reveals as the simulation worsens or the brain glitch deepens, and hold the sharpest scientific twist or survival loophole for the very end.

## Step 3 - Apply Format-Specific Rules

### Format A - Short-Form Stickman (35-60s)

- **Length:** 145-195 spoken words total.
- **Opening:** Start sentence 1 with the strongest hook type for the topic (Mid-Scenario Drop-In, Absurd Scientific Verdict, Universal Habit Call-Out, or Impossible Premise), then pivot immediately into the "why" or "how."
- **Banter:** Include 2-3 brief, deadpan safety-briefing banter punches max.
- **Final Reveal:** End with a punchy final scientific twist or survival loophole of 10 words or fewer.
- **No Deep Lecture Exposition:** Keep it pure, kinetic second-person simulation.

### Format B - Mid-Form Stickman (1-5 min)

- **Length:** 250-900 spoken words (~2.5-3 words/sec).
- **Cold Open:** Open with a punchy, pillar-matched hook from the 4 hook types before escalating the simulation.
- **Consistent Voice:** After the Cold Open, commit to one smooth, deadpan, conversational narrative voice.
- **Turn Reveals:** Close each escalation step with a crisp mini-reveal and save the best scientific twist or loophole for the final line.
- **5-Minute Threshold:** For videos under 5 minutes, stay lean and simulation-first. If the script is **5 minutes or longer**, apply the deep escalation structure from Format C.

### Format C - Long-Form Stickman (10-15 min) & All 5+ Minute Scripts

- **Length:** 1,500-2,700 spoken words (~2.5-3 words/sec) for 10-15 min (or ~750-1,500 words for 5-10 min).
- **Deep Simulation Breakdown (5+ Min Only):**

  - Escalate the scenario step-by-step like an engineer and behavioral psychologist walking a friend through a live crash test.
  - **Hard Ban on Meta-Framing:** NEVER use clunky meta-framing like `"let us open the lab report"` or `"step back and look at the data on the table."` Show the science purely through second-person action, visceral stickman math, and causal reactions.
  - **High-Leverage Science Pass:** Before drafting, identify the sharpest real-world thresholds, neural delays, force multipliers, and evolutionary reasons so the best mechanisms are never left on the table.

- **Macro Structure (Seamless Prose - No Visible Chapter Headings):**

  - **Cold Open (0:00-0:30):** Drop the viewer straight into the premise using the best-fit hook type, then plant the core unanswered scientific or behavioral question that drives the video.
  - **4-6 Seamless Escalation Arcs (2-3 min / 300-500 words each):** Structure the simulation internally into 4-6 escalating stages - each testing a new variable, bridging causally, delivering 2-3 deadpan safety-briefing banter punches, and ending with a mini-reveal - but output them as **unbroken spoken paragraphs with zero printed chapter headings**.
  - **Final Payoff (Last 60-90s, Varied Closers):** NEVER end with `"Science is crazy!"`, `"Now you know!"`, `"To this day..."`, `"[scientists/experts] still study..."`, or any textbook moral. Rotate across:

    - *Option A (The Unexpected Survival Loophole):* End on the counterintuitive real-world trick or edge case that actually beats the scenario.
    - *Option B (The Deadpan Physics Aftermath):* Land calmly on the absurd final physical state once the dust settles.
    - *Option C (The Relatable Nostalgia Callback):* Loop directly back to the exact everyday childhood or three-AM habit from sentence 1, now permanently reframed.
    - *Option D (The Sharp One-Line Verdict):* Deliver the final scientific twist in one clean, memorable takeaway sentence.

- **Consistent Voice:** After the Cold Open, lock into one steady, deadpan, conversational voice for the full runtime.

## Step 4 - Final Pre-Delivery Scrub

Before delivering the script, verify every item:

- **100% Raw TTS Check:** Zero section headers, zero chapter titles, zero bold labels, zero beat tags, zero 4.5s cut-scene formatting, zero camera/lighting metadata, and zero JSON. Ready to paste straight into TTS.
- **No Banned Openings:** Zero `"Have you ever wondered..."`, zero `"At three AM..."`, zero `"Did you know..."`. Sentence 1 uses `"you"` in a Mid-Scenario Drop-In, Absurd Scientific Verdict, Universal Habit Call-Out, or Impossible Premise.
- **Visceral Stickman Math & Real Science Check:** Zero made-up pop-science myths; every abstract unit is translated into a vivid visual comparison a stickman animation can show.
- **Anti-Slop & Crutch Check:** Zero `"Pretty interesting, right?"`, zero `"Wait, it gets even crazier/more ridiculous"`, zero `"How do you even..."`, zero `"sitting right in front of you"`, and zero `"sitting on the table."` All transitions are causal.
- **Closer Check:** Zero `"Science is crazy!"`, zero `"Now you know!"`, zero `"To this day..."`, and zero textbook morals.
- **70/30 Deadpan Banter Check:** At least 2-3 deadpan safety-briefing banter punches per Short or per major arc, with zero forced internet slang or cryptic surrealism.
- **TTS Scrub:** Zero digits (`0-9`), zero symbols (`$`, `%`, `&`, `@`, `/`, `#`), and zero em-dashes or en-dashes anywhere in the spoken text.
- **Reveal Check:** Final scientific twist or loophole is never leaked early.

## Gotchas

- Never include section headers, chapter titles, or bold labels in the script - TTS will read them out loud and ruin the flow.
- Never open with `"Have you ever wondered..."`, `"At three AM..."`, or `"Did you know..."`.
- Never invent fake pop-science myths or fake brain chemicals; verify the real physics, biology, or psychology mechanism.
- Never dump raw textbook units without translating them into visceral stickman math.
- Never end a script with `"Science is crazy!"`, `"Now you know!"`, or `"To this day..."`; rotate across the 4 varied closers.
- Never use forced internet slang or cryptic surrealism; keep the narrator deadpan like a calm safety briefing.
- Never repeat phrasing crutches like `"How do you even..."` or YouTube-slop hype transitions (`"Pretty interesting, right?"`); bridge ideas causally instead.
- Never drop an un-setup mechanism late in the script; plant it early or cut it.
`

---

## .agents/skills/designer/SKILL.md

`markdown
---
name: designer
description: Design complete, retention-engineered visual blueprints, scene-by-scene cut sheets, asset registries, and camera-matched image prompts for stickman explainer videos built on a Python (OpenCV + NumPy + PIL -> FFmpeg) 2.5D pipeline with the 312-pose Hooded Stickman narrator library. Use whenever the user asks to design scenes, plan visuals, build a shot list, map cuts/pacing, create a scene blueprint JSON, or write background/sprite image prompts from a video script.
---
# Designer

Turn a raw spoken script (such as output from `script-writer`) and locked voiceover timestamps into two render-ready deliverables: a frame-accurate **`scene_blueprint.json`** for a 6-step Python (OpenCV + NumPy + PIL -> FFmpeg) renderer and a deduplicated, camera-matched **`image_prompts.md`** sheet.

## When to Use

- The user wants to design scenes, visual pacing, cut timing, or shot lists around a stickman explainer script.
- The user wants `scene_blueprint.json` camera/motion specs, an Asset Registry, or `#FF00FF` chroma-key sprite and background plate prompts for the Honey Badger Stickman video pipeline.

## Core Style Lock (Single Source of Truth)

Enforce this exact visual identity across every blueprint and image prompt. Never mix in conflicting palettes, watercolor splatters, or 3D shading.

- **Narrator ("The Hooded Stickman"):** Sourced strictly from the pre-keyed 312-pose Hooded Stickman library (`global_assets/narrator_poses/manifest.json`, indexed from `Sep 30 - 13_12`, `role: "narrator"`, `mouthless: false`) — a 2D comic-marker stickman with a round white head, baked-in expressive ink face, thin matte-black stick limbs, and a colored pullover hoodie. Intentional `hoodie_color` switches across beats/moods are allowed for visual retention. Never write image prompts for the narrator and never place `narrator_poses/` inside `scenes[].actors[]`.
- **World, Props, and Story Stick Figures:** Matte black ink (`#111111`), dark charcoal wash (`#2E2E2E`), stark white (`#FFFFFF`), warm cream paper (`#F4EFE6`), and muted honey-gold (`#C89B3C`) line sketches on a uniform warm cream paper background (`#F4EFE6`), generated fresh in Google Flow. Story stickmen wear everyday attire with bare round white heads. Rough hand-drawn pen outlines, flat 2D surface, zero 3D shading, zero digital gradients.
- **Contrast Retention Rule (50-60% Narrator Presence):** Keep the Hooded Stickman narrator on screen for **50-60% of total runtime**, concentrated on hooks, banter roasts, mini-reveals, and key pivots. Leaving him off-screen for the other 40-50% makes his colorful entrance against the monochrome paper world an automatic visual pattern interrupt.

## Fixed Mood Color Table & Chroma-Key Ban List

Allow **strictly one** mood accent color on screen at a time for non-narrator characters, props, or kinetic stamps:

| Mood / Meaning | Accent Color | Hex Code |
| :--- | :--- | :--- |
| Angry / Danger / Loss / Collapse | Crimson Red | `#C62828` |
| Money / Greed / Growth | Forest Green | `#2E7D32` |
| Cold / Corporate / Legal / Sad | Steel Blue | `#1E5A8A` |
| Warning / Energy / Highlight | Burnt Amber | `#D97706` |
| Default / Neutral | Matte Black Ink + Muted Honey-Gold | `#111111` / `#C89B3C` |

- **Strict Chroma-Key Ban List (`#FF00FF` Sprites):** Never use pink, purple, violet, magenta, or salmon anywhere inside a `#FF00FF` sprite. High Red + Blue values leak through `magenta_score = min(R, B) - G` and get eaten during keying/despill.
- **Mad Aura Handling:** Keep any procedural aura as crisp, opaque hard-ink flame strokes or as a separate pre-keyed/procedural Python overlay behind the character so soft glowing edges never blend with `#FF00FF`.

## Step 1 - Parse Script, Mandatory Hero Visuals & Runtime Split

Map every sentence of the script against the locked `.wav` voiceover timestamps and classify beats (`HOOK`, `STORY_70`, `BANTER_30`, `MINI_REVEAL`, `FINAL_PAYOFF`).

### Mandatory Hero Visuals (Plan First, Before Formation or Disintegration)

Before planning World Formation or Disintegration, identify the non-negotiable visual beats of the script (**Hook**, **Turning Point**, and **Final Payoff / Climax**):

- Every Hero Visual must be depicted **literally** with dedicated sprites or plates matching the exact event in the narration.
- Never substitute a generic environment, architectural backdrop, or landmark for a story climax.
- Never let World Formation drop-ins override character acting or obscure the main subject's reaction.

### Runtime-Based Animation Split (30% / 10% / 60%)

Measure all percentages by **total video runtime**, not scene count. Keep World Formation and Disintegration strictly for assembling and collapsing the environment/world for visual satisfaction—separate from story climax acting:

- **30% Vox-Style World Formation (`FORMATION_ENTER`):** Environment props and staging assemble piece-by-piece using 5 varied `enter_style` modes (`rise_up`, `paper_unfold`, `slide_in`, `pop_scale`, and `drop_in`, keeping `drop_in` <= 40% of formation actors across the video). Concentrate Formation primarily in the Cold Open and the start of new narrative arcs, without overriding character acting.
- **10% World Disintegration (`DISINTEGRATE`):** Multi-piece collapse (`>= 3` staggered actors) where world pieces detach, fold, or scatter off-frame using 3 `disint_style` modes (`shatter_fall`, `collapse_fold`, `scatter_out`). Trigger **only** when the story has a literal or metaphorical collapse (crash, bankruptcy, failure, downfall). Always disintegrate the **exact same world sprites** built earlier in Formation for visual continuity.
- **60% Simple Animation:** Stickman character acting (`POSE_SEQUENCE` pose swaps with `"character_id"` lock, or `STEP_WALK` if >= 2 matched walk poses are generated), living prop reactions (`PROP_REACT`: `bob`, `beat_pop`, `shake`, `slide_in`), subtle parallax camera drifts, 4-frame action sheets (`int(t * 8) % 4`), idle motion, and unified word-synced `subtitles[]` (`"style": "normal"`, `chip: null`, inline `highlight_words[]`) + diagrams.

### Hard Narrator Hold Ceiling & Format Pacing

- **Format A (Shorts, 35-60s):** Visual shift every 1.5-2.5s; frame 1 opens immediately on visual stakes; final frame match-cuts to frame 1 for replay loops.
- **Format B (Mid-Form, 1-5 min):** High-density Cold Open (0-30s); **hard ceiling of 5 seconds** - the narrator cannot stay on screen continuously for more than 5s without a cut, pose change, or camera reset.
- **Format C (Long-Form, 5-15 min):** High-density Cold Open (0-30s), first major pattern interrupt at 25-35s, major interrupts every 30-60s, open-loop visual callbacks every 2-3 min; **hard ceiling of 6 seconds** - the narrator cannot stay on screen continuously for more than 6s without a cut, pose change, or camera reset.
- **Cutting Pattern Lock:** Choose one overarching rhythm per video (Progressive Rhythm, Contrast, or Narrative Loop) so cuts track shifts in meaning rather than a robotic timer.

## Step 2 - Assign Cut Timing, Continuity & Audio Glue

Assign each scene boundary a cut timing relative to the voiceover, a Python renderer transition, and an audio cue:

| Script Event | Cut Timing | Renderer Transition | Audio / SFX Cue |
| :--- | :--- | :--- | :--- |
| Cold Open Beats (0-30s) | Exact Sync on stressed words | `0.14s` dark-edge directional wipe | Frame-locked SFX (whoosh, thud, stamp) |
| Causal Bridge / New Scene | J-Cut (audio leads visual by `0.3s-1.0s`) | Hard cut or rightward endless-paper pan | Ambient bed shifts under outgoing frame |
| Twist / Reaction | L-Cut (visual cuts `0.3s-0.8s` early to Hooded Stickman) | Hard punch-in zoom (`1.0x -> 1.35x`) | Subtle tension riser or pop |
| Invisible Chapter Break | J-Cut with `0.4s` visual breath | `0.35s` smooth cross-dissolve | Music track swap (replaces printed titles) |
| Shock Number / Banter Roast | Exact Sync on key word (skip anticipation) | Instant snap-cut | Silence drop (`0.2s` before punchline) |

- **Continuity Rules:** Respect the 180-degree rule, keep eye-trace consistent (if the narrator faces right on the left third, props enter on the right two-thirds), and shift framing scale noticeably between consecutive narrator shots (30-degree rule).
- **Mayer's Screen Filter:** One focal accent at a time, zero decorative clutter, inline `highlight_words[]` inside box-free `subtitles[]` (zero standalone PIL labels/stamps), and zero full-sentence narration walls on long-form videos.

## Step 3 - Three Strict Scene Modes & 3-Layer Blueprint

Every scene in `scene_blueprint.json` MUST declare `"visual_mode": "STAGE" | "FULL_ART" | "NARRATOR_CUT"`:

1. **`STAGE` (Default — Clean Stickman & World-Building Stage):**
   - Uses Template 1A plate: uniform warm cream paper (`#F4EFE6`) with **strictly 1 clean hand-drawn ground line and 2 to 3 minimal supporting edge props pushed to the borders** and wide open staging space.
   - Supports Flow-generated story stickman cast (Template 3B bare round white head with everyday attire, `"character_id"` locks on recurring characters), narrator poses (`global_assets/narrator_poses/manifest.json` — strictly for `scene.narrator`, never `scenes[].actors[]`), unique props, `FORMATION_ENTER` (`rise_up`, `paper_unfold`, `slide_in`, `pop_scale`, `drop_in`), `POSE_SEQUENCE`, `STEP_WALK`, `PROP_REACT`, and multi-piece `DISINTEGRATE` (`>= 3` actors).
   - Every `STAGE` scene > 1.5s MUST have genuine actor/world motion (camera drift alone is forbidden).
2. **`FULL_ART` (High-Detail Standalone Illustration — ZERO Overlays):**
   - Uses Template 1B plate: rich, detailed 2D hand-drawn illustration where the *entire* scene (setting, figures, action) is drawn inside the plate itself, and story figures wear everyday attire with bare round white heads.
   - **Hard Rule:** `actors` MUST be `[]` and `narrator.present` MUST be `false`. Motion comes strictly from smooth camera pan/zoom + optional atmospheric FX (`glow`, `rain`, `puff`) and unified subtitles.
3. **`NARRATOR_CUT` (Narrator Spotlight):**
   - Clean cream paper (or 1 minimal supporting prop/chart) dedicated to the narrator (`narrator.present: true`) from `global_assets/narrator_poses/manifest.json`.

Design every scene directly for the 6-step Python (OpenCV + NumPy + PIL -> FFmpeg) pipeline:

- **Layer 0 (Far Sky, 0.2x Parallax):** Uniform `#F4EFE6` warm cream paper sky and distant horizon silhouettes behind the ridge mask.
- **Layer 1 (Midground Stage, 1.0x Clamped `warpAffine`):** Environment plate clamped inside `[0.5/zoom, 1 - 0.5/zoom]`. Every world-locked sprite uses normalized `(wx, wy)` coordinates projected via `world_to_screen` so objects stay glued during pans/zooms.
- **Layer 2 (Foreground, 1.3x-1.5x Parallax):** Foreground framing props (`SWAY_BOTTOM`), narrator, procedural micro-FX (`draw_puff`, `draw_glow`, `draw_rain`, `draw_shadow`, `draw_trail`), and unified word-synced PIL subtitles (`subtitles[]` with `"style": "normal"`, `chip: null`, and inline `highlight_words[]` — zero `"style": "big"` banners and zero standalone `stamps[]`).
- **Context-Driven Ambient Life (No Hardcoded Elements):** Do not force or hardcode specific background objects into every scene. Add only elements that belong to that world and stay subordinate to the main subject. If a scene requires emptiness or tension, use subtle lighting, atmosphere, or camera drift.
- **2D Character Animation & Baked-Expression Narrator Poses:** Do not use 3D rigs. Select narrator poses strictly from `global_assets/narrator_poses/manifest.json` (`mouthless: false` baked-in drawn expressions). Drive narrator acting via crisp `pose_changes` expression swaps (every 1.5–3.0s), `3px` Y-sine breathing, `1.6 deg` tilt, and random blinks (`2.5-4.5s`). Only composite Rhubarb Lip Sync cutouts if a pose explicitly declares `"mouthless": true` and a `"head"` anchor.

## Step 4 - Build the Asset Registry & Positive Image Prompts

Before writing any image prompt, generate an **Asset Registry** table (`asset_id`, `type`, `visual_mode`, `camera_angle`, `scenes_reused`, `landmark_check`) so identical reused plates and Formation/Disintegration props are deduplicated.

### Strict Scene & Object Variety Rules (Anti-Repetition Lock)

1. Background Plates (STRICTLY 1 Scene Per Plate — Zero Reuse Ever):
- Scenery/background plates are **never reused** across scenes (`len(scenes) == 1` per plate).
- If consecutive or later scenes stay in the same location, generate a **fresh plate variation** in Google Flow with a changed camera angle, reframing, or extra/altered background props so every scene feels visually fresh.
- Every major story turn, thought experiment shift, or escalation MUST introduce a new environment plate.

2. Story Characters (Reusable Across Scenes) & Props (Max 2 Scenes Total):
- **Story Characters (`character_id`):** Flow-generated Template 3B story stickmen can be reused freely across as many scenes as the story needs, provided they carry a locked `"character_id"` and keep consistent outfit/accent.
- **Props & Objects:** Every unique non-character prop, vehicle, or object sprite can appear in at most 2 scenes across the entire video (excluding `DISINTEGRATE` scenes so a formed prop can be formed, reacted, and later disintegrated cleanly).

**NARRATOR-ONLY LIBRARY — GENERATE EVERYTHING ELSE IN GOOGLE FLOW:**
- **NEVER** write image prompts for the narrator. Select ALL narrator poses strictly from `global_assets/narrator_poses/manifest.json` (`role: "narrator"`, `mouthless: false`). The narrator may switch `hoodie_color` intentionally across beats/moods for visual retention without regenerating narrator prompts.
- **NEVER** place any pose from `global_assets/narrator_poses/` inside `scenes[].actors[]` (it is strictly for `scene.narrator`).
- Generate ALL story characters, props, and plates fresh per video in Google Flow via pure text prompts (Templates 1A, 1B, 3A, and 3B below). Assign a consistent `"character_id"` to every recurring story character so their outfit and accent color never change mid-video.

### Positive Prompt Templates (Zero Negative-Word Reliance)

Write all prompts using **positive phrasing** ("clean flat marker shading only, ink stays cleanly inside the outline") rather than negative commands ("no splatter"). Match every prop sprite's exact camera angle to its assigned Layer 1 plate.

**Template 1A - `STAGE` Background Plate (Default — Clean Ground Line + Minimal Staging):**
`Minimalist 2D stage background plate of [scene setting] featuring a wide, uncluttered uniform warm cream paper (#F4EFE6) open stage with strictly one clean hand-drawn ground line and 2 to 3 minimalist line-art edge props pushed to the far borders, leaving open blank cream paper across the center for stickman compositing. Matte black ink (#111111) rough pen outlines, light dark charcoal wash (#2E2E2E), stark white (#FFFFFF) highlights, muted honey-gold (#C89B3C) minor accents, clean flat shading only with ink staying cleanly inside every outline, [matching 16:9 widescreen OR 9:16 vertical aspect ratio].`

**Template 1B - `FULL_ART` Standalone Plate (Rich Full-Scene Illustration — ZERO Overlays):**
`Rich, detailed 2D hand-drawn illustration depicting [exact full scene: environment, figures with bare round white stickman heads, expressive simple ink faces, thin matte-black stick limbs, and everyday attire such as a plain t-shirt, lab coat, tie, or cap, plus dramatic action] completely drawn inside the artwork itself, [dynamic camera angle: eye-level, low-angle, high-angle, three-quarter] with clear foreground, midground, and background depth. Flat 2D hand-drawn ink line art on a warm cream paper base (#F4EFE6), matte black ink (#111111) rough pen outlines, dark charcoal wash (#2E2E2E), stark white (#FFFFFF) highlights, muted honey-gold (#C89B3C) and single mood accent [exact hex from Mood Color Table], clean flat marker shading only with all ink staying cleanly inside every outline, [matching 16:9 widescreen OR 9:16 vertical aspect ratio].`

**Template 3A - Props, Vehicles & 4-Frame Action Sheets (`#FF00FF` Chroma Key):**
`Solid flat uniform chroma-key magenta (#FF00FF) filling every background pixel edge to edge. Flat 2D hand-drawn rough pen sketch of [hyper-specific real-world object, landmark, vehicle, or prop; if 4-frame sheet, specify 4 evenly spaced frames in one horizontal row with wide #FF00FF gaps]. Perspective strictly matches [exact Layer 1 plate camera angle and travel direction]. Matte black ink (#111111) crisp opaque outer contour meeting solid #FF00FF cleanly, dark charcoal wash (#2E2E2E), stark white (#FFFFFF), and single mood accent [exact hex from Mood Color Table, or muted honey-gold #C89B3C], clean flat shading only with all ink staying cleanly inside the outlines.`

**Template 3B - Simple Story Stickmen (`#FF00FF` Chroma Key — Bare Round Head & Everyday Attire):**
`Solid flat uniform chroma-key magenta (#FF00FF) filling every background pixel edge to edge. Flat 2D hand-drawn matte-black ink (#111111) stick figure with a bare round white stickman head, expressive simple ink face, thin matte-black stick limbs, and everyday attire such as a plain t-shirt, lab coat, tie, or cap performing [exact pose/action, facing left/right/front] with [single locked mood accent hex from Mood Color Table if applicable]. Crisp opaque matte-black outer contour meeting solid #FF00FF cleanly, clean flat shading only with all ink staying cleanly inside the outlines.`

- **Real Landmark Flag:** For any specific real-world bridge, building, vehicle, or monument, describe its exact structural features directly in the prompt and append `[MANUAL VISUAL CHECK]` in the prompt sheet.
- **Native PIL Only for Text & Charts:** Never prompt an image generator for text, numbers, or data charts. Use unified `subtitles[]` (`"style": "normal"`, `chip: null`, inline `highlight_words[]`) and OpenCV/PIL charts.

## Step 5 - Automated Pre-Render Retention & Pipeline Audit

Before delivering `scene_blueprint.json` and `image_prompts.md`, verify and report pass/fail on every check:

1. **5s / 6s Narrator Hold Ceiling Check:** Confirm zero continuous narrator holds exceed 5s (videos <= 5 min) or 6s (5-15 min) without a cut, pose change, or camera reset.
2. **Hero Visuals & Runtime Split Check:** Confirm every Hero Visual is depicted literally, Formation is ~30% of runtime (mixing `rise_up`, `paper_unfold`, `slide_in`, `pop_scale`, and <= 40% `drop_in`), Disintegration is <= 10% (`>= 3` staggered actors), Simple is ~60%, and narrator presence is 50-60% of runtime.
3. **Three-Mode, Narrator-Only Library & Cast Lock Check:** Confirm every scene declares `"visual_mode": "STAGE" | "FULL_ART" | "NARRATOR_CUT"`, all `FULL_ART` scenes have `actors: []` and `narrator.present: false`, zero narrator prompts appear in `image_prompts.md`, all narrator poses come from `global_assets/narrator_poses/manifest.json` (never placed in `actors[]`), and all recurring Flow-generated story stickmen share a locked `"character_id"`.
4. **Plate Uniqueness, Prop Cap & Chroma-Key Safety Check:** Confirm **strictly 1 scene per plate** (zero plate reuse), max 2 scenes per non-character prop (excluding `DISINTEGRATE`), and zero pink, purple, violet, magenta, or salmon inside any `#FF00FF` prop or Template 3B stickman sprite.
5. **Unified Subtitle & Landmark Check:** Confirm `subtitles[]` uses `"style": "normal"` with `chip: null` and inline `highlight_words[]` (zero `"style": "big"` banners, zero standalone `stamps[]`), and all real landmarks carry `[MANUAL VISUAL CHECK]`.

## Gotchas

- Never use negative phrasing like "no splatters" or "non-hooded" / "never a hoodie" in image prompts; image models often latch onto the negated noun and draw it anyway. Always write positive descriptions ("bare round white stickman head... everyday attire", "clean flat marker shading only, ink stays cleanly inside the outline").
- Never place pink, purple, or salmon inside `#FF00FF` sprites - `min(R, B) - G` will punch holes through them.
- Never substitute a generic environment or landmark for a Hero Visual climax, and never reuse a single static character expression across shifting emotional beats.
- Never disintegrate brand-new one-off world props; always disintegrate the same Formation environment assets built earlier for visual continuity.
- Never let AI image generators render text or financial charts; keep all kinetic highlights and charts in native PIL/OpenCV.
- Never exceed the 5s (<= 5 min) or 6s (5-15 min) continuous narrator hold ceiling, and never leave any shot static past 2 seconds without `pose_changes` expression swaps, idle breathing, actor motion, or camera drift.
`

---

## .agents/skills/animator/SKILL.md

`markdown
---
name: animator
description: Compile frame-accurate 2.5D animation blueprints (animation_blueprint.json), motion class assignments, 3-layer camera keyframes, optional Rhubarb lip-sync anchors, procedural FX, two-color word-synced subtitles, and FFmpeg render commands for stickman explainer videos built on OpenCV, NumPy, PIL, and FFmpeg. Use whenever the user wants to animate a scene blueprint, map motion curves for pre-generated or Google Flow images, key #FF00FF sprites, generate animation_blueprint.json, export events.json for audio-designer, or render silent.mp4. Does NOT write scripts, generate audio, or write image generation prompts.
---
# Animator

Turns `designer`'s storyboard (`scene_blueprint.json`) and pre-keyed/Google Flow images into a validated `animation_blueprint.json`, a piped `silent.mp4` video render, and frame-snapped `events.json` for `audio-designer`. Pipeline position: `topic-selector` -> `script-writer` -> TTS -> `designer` -> `animator` -> `audio-designer` mux.

## Scope

- **In scope:** Assigning per-actor motion classes, calculating normalized world coordinates `(wx, wy)` and trajectories, setting 3-layer parallax camera keyframes, configuring Rhubarb mouth anchors and idle motion, parameterizing procedural FX and PIL stamps, running pre-render validation, and generating `render.py` / `chroma.py` execution commands.
- **Out of scope:** Writing spoken scripts, designing new visual concepts or image prompts, generating TTS voiceovers, or mixing audio.

## Inputs and Outputs

| Input | Notes |
| :--- | :--- |
| `scene_blueprint.json` | Visual storyboard, scene timings, modes (`formation`, `simple`, `disintegration`), transitions, and stamps from `designer`. |
| Asset folder (`plates/` and `sprites/`) | Pre-generated plates and `#FF00FF` sprites (including Google Flow exports). |
| `mouths.json` | *(Optional)* Rhubarb Lip Sync JSON (`A–H`, `X`) — skipped by default (`"lipsync": false`) unless a pose explicitly sets `"mouthless": true`. |

**Outputs:** `animation_blueprint.json`, `silent.mp4` (piped directly to FFmpeg at `1280x720` or `720x1280`, `yuv420p`, `libx264`), and frame-snapped `events.json` for `audio-designer`.

## Updated Pipeline Flow

1. `chroma.py check/key/key-paper/slice` + `global_assets/narrator_poses/manifest.json` -> Clean premultiplied sprites (pre-keyed 312-pose Hooded Stickman narrator library in `narrator_poses/keyed/` + Flow-generated `#FF00FF` props & Template 3B story stickmen).
2. **Spatial Planner (Batched)** -> **0 calls** for `FULL_ART` and prop-free `NARRATOR_CUT` scenes; **3–4 `STAGE` scenes per call** (passing those 3–4 unique plates + their keyed sprites together into one JSON array `SpatialBlueprintSeed`).
3. **Animator** -> Aligns `words.json` via `align_words_to_script()` (if not already aligned) and compiles `animation_blueprint.json` from `scene_blueprint.json`, `SpatialBlueprintSeed`, `words.json`, optional `mouths.json` (`"lipsync": false` by default), and unified two-color `subtitles[]` (`"style": "normal"`, `chip: null`, inline `highlight_words[]`).
4. `validate_blueprint.py` -> Hard deterministic gate (exit code `0`: enforces `FULL_ART` zero-overlay, `STAGE` non-frozen actor motion, `narrator_poses/` ban in `actors[]`, `character_id` consistency lock, narrator overlap `<= 35%` characters / `<= 25%` props, facing vectors, `chip: null`, `size_frac <= 0.036` on `9:16`, zero standalone `stamps[]`, and subtitle bounds).
5. `render.py --scene sXX --scale 0.5` + `qa_sheets.py --batch` -> Generates 4x3 mega-contact-sheets (up to 4 scenes per PNG, start/mid/end) + selective `_onion.png` ONLY for scenes containing `PATH_MOVE`, `STEP_WALK`, or `DISINTEGRATE`.
6. **QA Sub-Agent (Batched)** -> Evaluates each 4-scene batch (`QAVerdict[]`). If any scenes `FAIL`, apply `patches[]`, re-validate, re-render ONLY the failed scenes into 1 fresh batch, and run 1 fresh QA check (max **2 retries**). Once all pass, render `silent.mp4` + `events.json`.

## Step 1 - Pre-Key and Audit Sprites

Run `chroma.py` on any newly generated `#FF00FF` prop sprites or Template 3B story stickmen (`key`), while reusing pre-keyed narrator poses from `global_assets/narrator_poses/keyed/` (never placed in `scenes[].actors[]`):

```bash
python .agents/skills/animator/scripts/chroma.py check assets/sprites/hero_stand.png
python .agents/skills/animator/scripts/chroma.py key assets/sprites/prop_server.png assets/keyed/prop_server.png
python .agents/skills/animator/scripts/chroma.py key-paper raw_prop.png assets/keyed/raw_prop.png
python .agents/skills/animator/scripts/chroma.py slice assets/sprites/bird_sheet.png assets/keyed/bird_sheet --frames 4
```

- `render.py` `load_rgba_sprite()` supports `"key": "paper"`, `"key": "force"`, and `"key": "auto"` (auto-detecting existing alpha, warm-paper border, or `#FF00FF` magenta border).
- Keep all keyed sprites in premultiplied RGBA in memory (`animlib.py`) so scaling and rotation never bleed halos.

## Step 2 - Scene Modes & Actor Motion Classes

Every scene declares `"visual_mode": "STAGE" | "FULL_ART" | "NARRATOR_CUT"`:
- **`FULL_ART`:** `actors` MUST be `[]` and `narrator.present` MUST be `false`. Motion comes strictly from camera pan/zoom + optional atmospheric FX (`glow`, `rain`, `puff`) + `subtitles[]`.
- **`STAGE`:** Scenes > 1.5s MUST have at least one genuine actor/world motion (camera drift alone fails `validate_blueprint.py`).
- **`NARRATOR_CUT`:** Dedicated Hooded Stickman narrator spotlight (`narrator.present: true`, skips `spatial-planner` when prop-free).

Assign every actor in `STAGE` / `NARRATOR_CUT` scenes to one motion class from `animlib.py`:

| Motion Class | Use For | Parameters & Restraint Rules |
| :--- | :--- | :--- |
| `STATIC_WORLD` | Terrain, buildings, bridges, desks | Layer 1 only. Moves solely via camera projection (`world_to_screen`). Never attach bounce, sway, or path fields. |
| `FORMATION_ENTER` (`FORMATION_DROP` alias) | Props/characters entering in `mode: "formation"` (30% runtime budget; relaxed to `WARN` when `FULL_ART` scenes are used) | Supports 5 `enter_style` modes: `"rise_up"` (passes `clip_bottom_y=by_ground` to `blit()` so sprites emerge cleanly out of `wy`), `"paper_unfold"` (`[0.5, 1.0]` flip-up), `"slide_in"` (`from_side: "left"|"right"`), `"pop_scale"`, and `"drop_in"` (`-180px` gravity drop + puff). Keep `"drop_in"` <= 40% of formation actors across the video. Stagger `0.12-0.25s`, max 3 in flight. |
| `POSE_SEQUENCE` | Stickman character acting synced to `words.json` | Swaps `poses: [{"at": 0.0, "sprite": "...", "flip": false}, ...]` (same `character_id`, consistent `outfit`/`accent`) with a crisp `0.10s` squash/stretch pop on swap + continuous `2px` Y-sine breathing. |
| `STEP_WALK` | Story stickman walking along a path | Requires `>= 2` distinct registered sprites in `walk_sprites[]` (with consistent `outfit`/`accent` if set), valid `p0`/`p1`/`t0`/`t1`. Moves `p0 -> ctrl -> p1` (`t0..t1`) cycling `walk_sprites: [...]` proportionally to distance traveled + `abs(sin)` step-hop bounce + auto `flip` matching horizontal travel. |
| `PROP_REACT` | Living props reacting to narration beats | `react_style`: `"bob"`, `"beat_pop"` (at `trigger_at`), `"shake"` (at `trigger_at`), or `"slide_in"`. |
| `DISINTEGRATE` | Collapse/crash beats in `mode: "disintegration"` (<=10% budget) | Requires a full assembled group (`>= 3` world/prop actors staggered by `0.06-0.15s`, reusing exact formed `id` & `sprite`). Supports 3 `disint_style` modes: `"shatter_fall"`, `"collapse_fold"`, `"scatter_out"`. |
| `PATH_MOVE` | Vehicles, ships, planes, moving objects | Moves `p0 -> ctrl -> p1` (`t0..t1`) with `ease_out_cubic`, `1.5px` suspension bounce, auto-flip, optional `orient_to_path: true`, and vanishing-line scaling (`s0 -> s1` within 15 deg of `plate.vanishing`). |
| `SPRITE_SHEET_4` | Flying birds, flickering fire | Cycles 4 pre-sliced shared-baseline frames at `7.5-8 fps`, optionally along `p0 -> p1`. |
| `ROTATE_CENTER` | Wheels, propellers, gears | Rotates around center (`deg_per_sec <= 720`). Attach via `parent: {"id": "...", "offset": [dx, dy]}`. |
| `SWAY_BOTTOM` | Foreground trees, flags, hanging lamps | Layer 2 only. `amp_deg <= 4.0`, `freq` 0.3-0.6 Hz, max 3 per scene. |

### Anti-Clutter and Narrator Rules

- **Foreground Motion Cap:** Allow at most **2** simultaneous foreground animations in `simple` scenes and **3** in `formation` scenes. Secondary background loops marked `"ambient": true` are excluded from the cap.
- **Overlap, Shadows & Facing Guardrails:** Narrator must never overlap >35% of a story character's bounding box OR >25% of a non-ambient prop's bounding box. Interacting characters on the same scene must face each other (`validate_blueprint.py` blocks back-to-back placements). `narrator_poses/manifest.json` sets `"facing": "unverified"` unless explicit in filename — `spatial-planner` confirms facing directly from keyed PNG pixels before setting `flip`. `render.py` skips `draw_shadow()` automatically when `has_baked_shadow: true`, `airborne: true`, or `wy < 0.42` (excluding `FORMATION_ENTER`/`FORMATION_DROP`), keeping grounded tabletop shadows at `wy = 0.50–0.57`.
- **Narrator Rig & Baked Expressions:** Keep the Hooded Stickman narrator on screen for **50-60%** of total runtime (relaxed to `WARN` when `FULL_ART` scenes are present). Never exceed a **5s** continuous hold (<= 5 min) or **6s** hold (> 5 min) without a cut, `pose_changes` (every 1.5–3.0s), or camera reset. `narrator_poses/` entries have `"mouthless": false`, so set `"lipsync": false` by default and `render.py` skips Rhubarb mouth overlay automatically (only compositing mouths if `"mouthless": true` and `"head"` anchor are explicitly set). Intentional `hoodie_color` switches across beats/moods are encouraged for retention.
- **Cast Consistency Lock & Plate Uniqueness:** Assign `"character_id"` to recurring Flow-generated story characters; never change their outfit or accent color mid-video or inside a `POSE_SEQUENCE`. Enforce strictly 1 scene per background plate and max 2 scenes per non-character prop (excluding `DISINTEGRATE`).

## Step 2A - Batched Image-First Spatial Planner (Before Writing `animation_blueprint.json`)

Skip `FULL_ART` and prop-free `NARRATOR_CUT` scenes (**0 calls**). Batch **3–4 `STAGE` scenes per call** and invoke **`spatial-planner`** (`TypeName: "spatial-planner"`), passing those 3–4 unique plate images, keyed sprites, and scene slices so it returns a JSON array `[SpatialBlueprintSeed, ...]`.

## Step 3 - 3-Layer Camera, FX, Unified Subtitles & Transitions

- **3-Layer Parallax:** Layer 0 (`0.2x`), Layer 1 (`1.0x` clamped), Layer 2 (`1.4x`). Keep `zoom` in `1.0-1.6` (<= `1.4` recommended).
- **Unified Two-Color Subtitles (`subtitles[]`):** Render 2-to-4-word rhythmic phrases from `0:00` synced to script-aligned `words.json` (`align_words_to_script()`). Use `"style": "normal"` ONLY (`chip: null`, `size_frac: 0.032` on `9:16` Shorts with max `0.036`, `0.038` on `16:9`; `y = 0.78` on `9:16`, `y = 0.88` on `16:9`). Inactive words use `#111111` + `#F4EFE6` halo on `STAGE`/`NARRATOR_CUT` (`#FFFFFF` + `#111111` stroke on `FULL_ART`); active spoken words light up in warm honey-gold `#C89B3C` (automatically switching to `#111111`/`#FFFFFF` when the scene mood is `#D97706`); and `highlight_words[]` light up in the scene's mood accent (`1.10x` scale + `#F4EFE6` halo on both `STAGE` and `FULL_ART`). Zero `"style": "big"` banners and zero standalone `stamps[]`. `derive_events()` emits `"stamp"` and `"key_number"` directly from `highlight_words[]`.

## Step 4 - Validate, Batched Visual QA Loop, and Render

1. Write `animation_blueprint.json` and run hard deterministic validation:
   ```bash
   python .agents/skills/animator/scripts/validate_blueprint.py animation_blueprint.json --assets-dir assets
   ```
2. Render half-res previews (`--scene sXX --scale 0.5`) and build batched 4x3 mega-contact-sheets + selective `_onion.png` (only for scenes with `PATH_MOVE`, `STEP_WALK`, or `DISINTEGRATE`):
   ```bash
   python .agents/skills/animator/scripts/qa_sheets.py preview_s01.mp4 preview_s02.mp4 preview_s03.mp4 preview_s04.mp4 --batch --blueprint animation_blueprint.json --out-prefix qa_batch_01
   ```
3. Spawn a **fresh** `visual-qa-director` subagent per 4-scene batch (`QAVerdict[]`). If any scenes `FAIL`, patch `animation_blueprint.json`, re-validate, re-render ONLY the failed scenes into 1 fresh batch, and re-verify (max **2 retries**).
4. Render the full silent video + frame-snapped `events.json`:
   ```bash
   python .agents/skills/animator/scripts/render.py animation_blueprint.json --assets-dir assets --out silent.mp4 --events events.json
   ```

## Gotchas

- Never use negative phrasing or magenta/pink/purple tones (`min(R, B) - G > 40`) in any sprite or subtitle accent color.
- Never scale a `PATH_MOVE` actor (`s0 != s1`) on a `side` perspective plate or move more than 15 degrees off `plate.vanishing`.
- Never place a subtitle whose `render_text()` width overflows `meta.size[0]` (especially on `720x1280` vertical Shorts — keep 2–4 words per cue, `size_frac <= 0.036`, and never use banned standalone `stamps[]`).
- Never leave interacting `STATIC_WORLD` or `FORMATION_DROP` characters facing back-to-back; set `flip: true` on the opposing actor and verify in `_contact.png`.
- Never leave curved `PATH_MOVE` projectiles un-rotated; set `orient_to_path: true` and verify trajectory + axis alignment in `_onion.png`.
- Never enable `reflect: true` on dirt, grass, or plain paper plates; restrict reflections strictly to `water`, `ice`, or `marble`.
- Never disintegrate a newly created sprite; always disintegrate the exact actor `id` formed earlier in the video.
- Never dump temp PNGs to disk during full renders; pipe `rgb24` frames directly into FFmpeg `stdin` via `render.py`.
`

---

## .agents/skills/animator\scripts\animlib.py

`python
#!/usr/bin/env python3
"""
animlib.py - motion, camera, FX, compositing and event-derivation primitives.

Conventions
  * Sprites live in memory as PREMULTIPLIED RGBA uint8 so resize/rotate never leaks magenta/black fringes.
  * Positions are normalized world coords (wx, wy) in [0,1] of the plate; wy is the sprite's BASE (feet) line.
  * Sprite size = world_h * scale * zoom * frame_height  (world_h is a fraction of frame height at zoom 1).
  * Times are seconds; scene-local times start at 0 on the scene's visual start.
"""
import bisect, difflib, math, re, zlib
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

LAYER_FACTOR = {0: 0.2, 1: 1.0, 2: 1.4}
CLASSES = [
    "STATIC_WORLD",
    "FORMATION_ENTER",
    "FORMATION_DROP",
    "DISINTEGRATE",
    "PATH_MOVE",
    "POSE_SEQUENCE",
    "STEP_WALK",
    "PROP_REACT",
    "SPRITE_SHEET_4",
    "ROTATE_CENTER",
    "SWAY_BOTTOM",
]
ANIMATED_CLASSES = {
    "FORMATION_ENTER",
    "FORMATION_DROP",
    "DISINTEGRATE",
    "PATH_MOVE",
    "POSE_SEQUENCE",
    "STEP_WALK",
    "PROP_REACT",
    "SPRITE_SHEET_4",
    "ROTATE_CENTER",
    "SWAY_BOTTOM",
}
ENTER_STYLES = {"rise_up", "paper_unfold", "slide_in", "pop_scale", "drop_in"}
DISINT_STYLES = {"shatter_fall", "collapse_fold", "scatter_out"}
SURFACES_REFLECTIVE = {"water", "ice", "marble"}
DISINT_SPREAD, DISINT_FALL = 0.8, 1.4


# ------------------------------------------------------------------ timing / easing
def snap(t, fps):
    return round(t * fps) / fps


def c01(x):
    return 0.0 if x < 0 else 1.0 if x > 1 else x


def lerp(a, b, u):
    return a + (b - a) * u


def ease_linear(u): return c01(u)
def ease_out_cubic(u): u = c01(u); return 1 - (1 - u) ** 3
def ease_in_cubic(u): u = c01(u); return u ** 3
def ease_in_out_cubic(u):
    u = c01(u)
    return 4 * u ** 3 if u < 0.5 else 1 - (-2 * u + 2) ** 3 / 2
def ease_out_back(u, s=1.70158):
    u = c01(u)
    return 1 + (s + 1) * (u - 1) ** 3 + s * (u - 1) ** 2


EASES = {"linear": ease_linear, "ease_out_cubic": ease_out_cubic, "ease_in_cubic": ease_in_cubic,
         "ease_in_out_cubic": ease_in_out_cubic, "ease_out_back": ease_out_back}


def hex2rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def luminance(rgb):
    def f(c):
        c /= 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (f(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(h1, h2):
    a, b = luminance(hex2rgb(h1)), luminance(hex2rgb(h2))
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)


# ------------------------------------------------------------------ camera
def cam_state(zoom, pan_x, pan_y, factor=1.0):
    """Layer-scaled camera, clamped so the sampled window never leaves the plate."""
    z = max(1.0, 1 + (zoom - 1) * factor)
    px = 0.5 + (pan_x - 0.5) * factor
    py = 0.5 + (pan_y - 0.5) * factor
    h = 0.5 / z
    return z, min(max(px, h), 1 - h), min(max(py, h), 1 - h)


def world_to_screen(wx, wy, cam, W, H):
    z, cx, cy = cam
    return ((wx - cx) * z + 0.5) * W, ((wy - cy) * z + 0.5) * H


def sample_plate(img, cam, W, H):
    z, cx, cy = cam
    ph, pw = img.shape[:2]
    sx, sy = z * W / pw, z * H / ph
    M = np.float32([[sx, 0, W / 2 - cx * pw * sx], [0, sy, H / 2 - cy * ph * sy]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def normalize_camera(cam, dur):
    """Accept {'from':[z,x,y],'to':[z,x,y]} or {'keys':[{t,zoom,pan,ease}]} -> keys list."""
    cam = cam or {}
    if "keys" in cam:
        return sorted(cam["keys"], key=lambda k: k["t"])
    a = cam.get("from", [1.0, 0.5, 0.5])
    b = cam.get("to", a)
    return [{"t": 0.0, "zoom": a[0], "pan": [a[1], a[2]]},
            {"t": max(dur, 1e-3), "zoom": b[0], "pan": [b[1], b[2]], "ease": cam.get("ease", "linear")}]


def cam_at(keys, t):
    if t <= keys[0]["t"]:
        k = keys[0]
        return k["zoom"], k["pan"][0], k["pan"][1]
    for a, b in zip(keys[:-1], keys[1:]):
        if t <= b["t"]:
            u = (t - a["t"]) / max(b["t"] - a["t"], 1e-6)
            e = EASES[b.get("ease", "ease_in_out_cubic")](u)
            return (lerp(a["zoom"], b["zoom"], e), lerp(a["pan"][0], b["pan"][0], e),
                    lerp(a["pan"][1], b["pan"][1], e))
    k = keys[-1]
    return k["zoom"], k["pan"][0], k["pan"][1]


def camera_resets(keys):
    """Segments that count as a 'camera reset' for the narrator hold ceiling: zoom step >= 0.15 within 0.3 s."""
    out = []
    for a, b in zip(keys[:-1], keys[1:]):
        if abs(b["zoom"] - a["zoom"]) >= 0.15 and (b["t"] - a["t"]) <= 0.3:
            out.append((a["t"], b["t"], b["zoom"] - a["zoom"]))
    return out


# ------------------------------------------------------------------ sprites
def premult(rgba):
    out = rgba.astype(np.float32)
    out[..., :3] *= out[..., 3:4] / 255.0
    return out.astype(np.uint8)


def resize_pm(img, w, h):
    w, h = max(1, int(round(w))), max(1, int(round(h)))
    interp = cv2.INTER_AREA if (w < img.shape[1] or h < img.shape[0]) else cv2.INTER_LINEAR
    return cv2.resize(img, (w, h), interpolation=interp)


def rotate_pm(img, angle_deg, anchor):
    """Rotate about anchor (px). Positive = clockwise. Returns (img, new_anchor)."""
    if abs(angle_deg) < 0.01:
        return img, anchor
    h, w = img.shape[:2]
    pad = int(math.hypot(w, h)) // 2 + 2
    canvas = np.zeros((h + 2 * pad, w + 2 * pad, 4), np.uint8)
    canvas[pad:pad + h, pad:pad + w] = img
    ax, ay = anchor[0] + pad, anchor[1] + pad
    M = cv2.getRotationMatrix2D((ax, ay), -angle_deg, 1.0)
    out = cv2.warpAffine(canvas, M, (canvas.shape[1], canvas.shape[0]), flags=cv2.INTER_LINEAR,
                         borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    return out, (ax, ay)


def xform(spr, w, h, anchor, angle=0.0, flip=False, sx=1.0, sy=1.0):
    """Scale to (w*sx, h*sy), flip, rotate about the anchor fraction. Returns (img, ax, ay)."""
    img = resize_pm(spr, w * sx, h * sy)
    if flip:
        img = np.ascontiguousarray(img[:, ::-1])
    ah, aw = img.shape[:2]
    fx = (1 - anchor[0]) if flip else anchor[0]
    a = (fx * aw, anchor[1] * ah)
    img, a = rotate_pm(img, angle, a)
    return img, a[0], a[1]


def blit(canvas, spr, x, y, alpha=1.0, clip_bottom_y=None):
    """Premultiplied-alpha blit with optional bottom ground-line clipping."""
    x, y = int(round(x)), int(round(y))
    h, w = spr.shape[:2]
    x0, y0 = max(x, 0), max(y, 0)
    x1, y1 = min(x + w, canvas.shape[1]), min(y + h, canvas.shape[0])
    if clip_bottom_y is not None:
        y1 = min(y1, int(round(clip_bottom_y)))
    if x1 <= x0 or y1 <= y0 or alpha <= 0:
        return
    s = spr[y0 - y:y1 - y, x0 - x:x1 - x].astype(np.float32)
    a = s[..., 3:4] / 255.0
    dst = canvas[y0:y1, x0:x1].astype(np.float32)
    canvas[y0:y1, x0:x1] = np.clip(s[..., :3] * alpha + dst * (1 - a * alpha), 0, 255).astype(np.uint8)


# ------------------------------------------------------------------ FX
def draw_shadow(canvas, cx, cy, rx, ry, alpha):
    """Flat darkened ellipse (contact shadow). alpha 0..1."""
    if alpha <= 0.01 or rx < 2:
        return
    H, W = canvas.shape[:2]
    x0, x1 = int(max(cx - rx - 3, 0)), int(min(cx + rx + 3, W))
    y0, y1 = int(max(cy - ry - 3, 0)), int(min(cy + ry + 3, H))
    if x1 <= x0 or y1 <= y0:
        return
    m = np.zeros((y1 - y0, x1 - x0), np.uint8)
    cv2.ellipse(m, (int(cx - x0), int(cy - y0)), (int(rx), max(int(ry), 1)), 0, 0, 360, 255, -1, cv2.LINE_AA)
    k = (m.astype(np.float32) / 255.0 * alpha)[..., None]
    reg = canvas[y0:y1, x0:x1].astype(np.float32)
    canvas[y0:y1, x0:x1] = (reg * (1 - k * 0.85)).astype(np.uint8)


def _blob(canvas, cx, cy, r, color, alpha):
    H, W = canvas.shape[:2]
    r = max(r, 2.0)
    x0, x1 = int(max(cx - 2.5 * r, 0)), int(min(cx + 2.5 * r, W))
    y0, y1 = int(max(cy - 2.5 * r, 0)), int(min(cy + 2.5 * r, H))
    if x1 <= x0 or y1 <= y0 or alpha <= 0.005:
        return
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    g = np.exp(-(((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * (r * 0.9) ** 2)))[..., None] * alpha
    reg = canvas[y0:y1, x0:x1].astype(np.float32)
    canvas[y0:y1, x0:x1] = (reg * (1 - g) + np.array(color, np.float32) * g).astype(np.uint8)


def draw_puff(canvas, x, y, u, size_px, seed=0, color=(120, 114, 102)):
    """Gaussian dust cluster. u = 0..1 progress. Expands, drifts up and sideways, fades."""
    if not 0 <= u <= 1:
        return
    rng = np.random.default_rng(seed)
    e = ease_out_cubic(u)
    for k in range(5):
        dx = rng.uniform(-1, 1) * size_px * (0.6 + 1.6 * e)
        dy = -size_px * (0.15 + 0.7 * e) * rng.uniform(0.4, 1.0)
        r = size_px * (0.35 + 0.55 * e) * rng.uniform(0.7, 1.2)
        _blob(canvas, x + dx, y + dy, r, color, 0.34 * (1 - u) ** 1.5)


def draw_glow(canvas, x, y, r, color, alpha):
    _blob(canvas, x, y, r, color, alpha)


def draw_trail(canvas, spec, local_t, cam, actors_map, sprites_meta, W, H):
    """Crisp tapered 2D hand-drawn ink motion streak following an actor_id or an explicit p0->ctrl->p1 path."""
    if local_t < spec.get("start", 0.0):
        return
    tail_s = max(0.02, float(spec.get("tail_s", 0.18)))
    n_pts = max(4, min(12, int(spec.get("steps", 8))))
    pts = []

    actor_id = spec.get("actor_id")
    if actor_id and actor_id in actors_map:
        actor = actors_map[actor_id]
        t_min = max(0.0, float(spec.get("start", 0.0)))
        t0_s = max(t_min, local_t - tail_s)
        for t_s in np.linspace(t0_s, local_t, n_pts):
            st = eval_actor(actor, float(t_s), actors_map, sprites_meta, H, W=W)
            if not st["visible"]:
                continue
            sx, sy = world_to_screen(st["wx"], st["wy"], cam, W, H)
            pts.append((sx, sy + st["yoff"]))
    else:
        p0, p1 = spec.get("p0"), spec.get("p1")
        if not p0 or not p1:
            return
        t0 = float(spec.get("start", 0.0))
        t1 = float(spec.get("end", t0 + 1.0))
        if local_t > t1 + tail_s:
            return
        t0_s = max(t0, local_t - tail_s)
        t1_s = min(t1, local_t)
        if t1_s <= t0_s:
            return
        ease_fn = EASES.get(spec.get("ease", "ease_out_cubic"), ease_out_cubic)
        for t_s in np.linspace(t0_s, t1_s, n_pts):
            u = c01((float(t_s) - t0) / max(t1 - t0, 1e-6))
            wx, wy = _bez(p0, spec.get("ctrl"), p1, ease_fn(u))
            pts.append(world_to_screen(wx, wy, cam, W, H))

    if len(pts) < 2:
        return
    if max(math.hypot(p[0] - pts[0][0], p[1] - pts[0][1]) for p in pts[1:]) < 1.0:
        return

    col = np.array(hex2rgb(spec.get("color", "#111111")), np.float32)
    max_w = max(2, int(round(spec.get("width_px", 5) * (H / 720.0))))
    max_a = float(spec.get("alpha", 0.78))
    n_seg = len(pts) - 1
    for i in range(n_seg):
        p_a, p_b = pts[i], pts[i + 1]
        if math.hypot(p_b[0] - p_a[0], p_b[1] - p_a[1]) < 0.5:
            continue
        frac = (i + 1) / n_seg
        seg_w = max(1, int(round(max_w * (0.25 + 0.75 * frac))))
        seg_a = max_a * (frac ** 1.3)
        pad = seg_w + 2
        x0 = max(0, int(min(p_a[0], p_b[0])) - pad)
        x1 = min(W, int(max(p_a[0], p_b[0])) + pad + 1)
        y0 = max(0, int(min(p_a[1], p_b[1])) - pad)
        y1 = min(H, int(max(p_a[1], p_b[1])) + pad + 1)
        if x1 <= x0 or y1 <= y0:
            continue
        m = np.zeros((y1 - y0, x1 - x0), np.uint8)
        cv2.line(m, (int(round(p_a[0] - x0)), int(round(p_a[1] - y0))),
                 (int(round(p_b[0] - x0)), int(round(p_b[1] - y0))), 255, seg_w, cv2.LINE_AA)
        k = (m.astype(np.float32) / 255.0 * seg_a)[..., None]
        reg = canvas[y0:y1, x0:x1].astype(np.float32)
        canvas[y0:y1, x0:x1] = (reg * (1 - k) + col * k).astype(np.uint8)


def draw_rain(canvas, t, spec, seed=3):
    H, W = canvas.shape[:2]
    rng = np.random.default_rng(seed)
    n = int(spec.get("density", 120))
    x0, y0 = rng.random(n), rng.random(n)
    ang = math.radians(spec.get("angle_deg", 15))
    speed, ln = spec.get("speed", 1.6), spec.get("len", 0.05)
    y = (y0 + speed * t) % 1.0
    x = (x0 + math.tan(ang) * speed * t * H / W) % 1.0
    m = np.zeros((H, W), np.uint8)
    for xi, yi in zip(x, y):
        p0 = (int(xi * W), int(yi * H))
        p1 = (int(xi * W - math.sin(ang) * ln * H), int(yi * H - math.cos(ang) * ln * H))
        cv2.line(m, p0, p1, 255, max(1, H // 360), cv2.LINE_AA)
    k = (m.astype(np.float32) / 255.0 * spec.get("alpha", 0.35))[..., None]
    col = np.array(hex2rgb(spec.get("color", "#2E2E2E")), np.float32)
    canvas[:] = (canvas.astype(np.float32) * (1 - k) + col * k).astype(np.uint8)


def draw_bars(canvas, spec, t):
    """Minimal growing bar chart. spec: values (0..1), labels (1-3 words), pos, size, color, accent_index, accent."""
    H, W = canvas.shape[:2]
    u = ease_out_cubic((t - spec["at"]) / spec.get("dur", 1.0))
    if t < spec["at"] or t > spec["at"] + spec.get("dur", 1.0) + spec.get("hold", 2.0):
        return
    cx, cy = spec.get("pos", [0.5, 0.6])
    w, h = spec.get("size", [0.4, 0.3])
    vals = spec["values"]
    n = len(vals)
    bw = w * W / (n * 1.5)
    base_y = int((cy + h / 2) * H)
    x_left = int((cx - w / 2) * W)
    for i, v in enumerate(vals):
        col = spec.get("accent") if i == spec.get("accent_index", -1) else spec.get("color", "#111111")
        bh = int(v * h * H * u)
        x0 = int(x_left + i * bw * 1.5)
        cv2.rectangle(canvas, (x0, base_y - bh), (int(x0 + bw), base_y), hex2rgb(col), -1)
        cv2.rectangle(canvas, (x0, base_y - bh), (int(x0 + bw), base_y), (17, 17, 17), max(1, H // 360), cv2.LINE_AA)
    cv2.line(canvas, (x_left - 6, base_y), (int(x_left + w * W + 6), base_y), (17, 17, 17), max(2, H // 240), cv2.LINE_AA)


# ------------------------------------------------------------------ text (PIL)
_font_cache = {}


def get_font(path, px):
    key = (path, px)
    if key not in _font_cache:
        import os
        candidates = [
            path,
            r"C:\Windows\Fonts\arialbd.ttf",
            r"C:\Windows\Fonts\seguisb.ttf",
            r"C:\Windows\Fonts\calibrib.ttf",
            r"C:\Windows\Fonts\impact.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
        loaded = None
        for cand in candidates:
            if cand and (os.path.exists(cand) or cand == path):
                try:
                    loaded = ImageFont.truetype(cand, px)
                    break
                except Exception:
                    pass
        _font_cache[key] = loaded if loaded is not None else ImageFont.load_default()
    return _font_cache[key]


def _to_rgba(col, default_alpha=255):
    if isinstance(col, (tuple, list)):
        if len(col) == 4:
            return tuple(int(c) for c in col)
        if len(col) == 3:
            return tuple(int(c) for c in col) + (default_alpha,)
    return hex2rgb(col) + (default_alpha,)


def render_text(
    text,
    font_path,
    px,
    color="#111111",
    accent_word=None,
    accent="#C62828",
    active_color="#C89B3C",
    active_stroke_fill="#111111",
    highlight_stroke_fill=None,
    chip=None,
    active_idx=None,
    highlight_words=None,
    stroke_fill=None,
    stroke_width=None,
    highlight_scale=1.10,
):
    """Pre-render once: bold text with thin outer halo stroke, separate active_color vs highlight_words (<=1.10x). Returns premultiplied RGBA."""
    font = get_font(font_path, px)
    hl_scale = min(1.10, max(1.0, float(highlight_scale or 1.0)))
    hl_px = max(px, int(round(px * hl_scale)))
    font_hl = get_font(font_path, hl_px) if hl_px != px else font
    words = text.split()
    if not words:
        return np.zeros((4, 4, 4), dtype=np.uint8)

    hl_set = set()
    for hw in (highlight_words or []):
        if not hw:
            continue
        for tok in str(hw).split():
            norm = tok.strip(".,!?;:\"'").upper()
            if norm:
                hl_set.add(norm)
    if accent_word:
        for tok in str(accent_word).split():
            norm = tok.strip(".,!?;:\"'").upper()
            if norm:
                hl_set.add(norm)

    word_fonts = []
    widths = []
    for idx, w in enumerate(words):
        w_norm = w.strip(".,!?;:\"'").upper()
        is_hl = (w_norm in hl_set)
        f_use = font_hl if is_hl else font
        word_fonts.append((f_use, is_hl))
        widths.append(f_use.getlength(w))

    space = font.getlength(" ")
    total = int(math.ceil(sum(widths) + space * (len(words) - 1)))
    asc, desc = font.getmetrics()
    asc_hl, desc_hl = font_hl.getmetrics()
    max_asc = max(asc, asc_hl)
    max_desc = max(desc, desc_hl)

    sw_base = max(2, int(px * 0.10)) if stroke_width is None else int(stroke_width)
    sw = sw_base if stroke_fill is not None else 0
    pad = max(int(px * 0.35), sw_base + 4)
    sh = max(2, int(px * 0.06)) if (chip is not None and stroke_fill is None) else 0
    img = Image.new("RGBA", (max(4, total + 2 * pad + sh), max(4, max_asc + max_desc + 2 * pad + sh)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    if chip is not None:
        d.rounded_rectangle([0, 0, img.width - 1, img.height - 1], radius=int(px * 0.25), fill=chip)

    color_rgba = _to_rgba(color, 255)
    accent_rgba = _to_rgba(accent, 255)
    active_rgba = _to_rgba(active_color, 255) if active_color is not None else accent_rgba
    sf_rgba = _to_rgba(stroke_fill, 210) if stroke_fill is not None else None
    act_sf_rgba = _to_rgba(active_stroke_fill, 235) if active_stroke_fill is not None else sf_rgba
    hl_sf_rgba = _to_rgba(highlight_stroke_fill, 235) if highlight_stroke_fill is not None else sf_rgba

    x = float(pad)
    for idx, (w, wd, (f_use, is_hl)) in enumerate(zip(words, widths, word_fonts)):
        is_active = (active_idx is not None and idx == active_idx)
        if is_hl:
            fill = accent_rgba
            w_sf = hl_sf_rgba
            w_sw = sw_base if w_sf is not None else 0
        elif is_active:
            fill = active_rgba
            w_sf = act_sf_rgba
            w_sw = sw_base if w_sf is not None else 0
        else:
            fill = color_rgba
            w_sf = sf_rgba
            w_sw = sw
        f_asc, _ = f_use.getmetrics()
        y_w = pad + (max_asc - f_asc)
        if w_sf is not None and w_sw > 0:
            d.text((x, y_w), w, font=f_use, fill=fill, stroke_width=w_sw, stroke_fill=w_sf)
        else:
            if sh > 0:
                d.text((x + sh, y_w + sh), w, font=f_use, fill=(0, 0, 0, 150))
            d.text((x, y_w), w, font=f_use, fill=fill)
        x += wd + space
    return premult(np.array(img))


def stamp_pose(t_since, hold, pop=0.16, fade=0.15):
    """(scale, alpha) for a stamp: ease_out_back pop, hold, fade."""
    if t_since < 0:
        return None
    if t_since > hold + fade:
        return None
    p = ease_out_back(t_since / pop)
    scale = 0.6 + 0.4 * p
    a = c01(t_since / 0.06)
    if t_since > hold:
        a *= 1 - c01((t_since - hold) / fade)
    return scale, a


def subtitle_pose(t_since, dur, style="normal"):
    """(scale, alpha) for unified subtitles: 0.08s pop for 'normal', 0.16s ease_out_back for 'big'."""
    if t_since < 0 or t_since > dur:
        return None
    if style == "big":
        p = ease_out_back(t_since / 0.16)
        scale = 0.62 + 0.38 * p
        a = c01(t_since / 0.05)
        if dur - t_since < 0.10:
            a *= c01((dur - t_since) / 0.10)
        return scale, a
    p = ease_out_back(t_since / 0.08)
    scale = 0.88 + 0.12 * p
    a = c01(t_since / 0.04)
    if dur - t_since < 0.06:
        a *= c01((dur - t_since) / 0.06)
    return scale, a


# ------------------------------------------------------------------ transitions
def tr_crossfade(a, b, u):
    return cv2.addWeighted(a, 1 - u, b, u, 0)


def tr_wipe(a, b, u, band=None):
    """Dark-edge directional wipe, left -> right."""
    H, W = a.shape[:2]
    band = band or max(8, W // 90)
    x = int(ease_in_out_cubic(u) * (W + band))
    out = a.copy()
    out[:, :max(0, min(x, W))] = b[:, :max(0, min(x, W))]
    e0, e1 = max(0, x - band), min(W, x)
    if e1 > e0:
        out[:, e0:e1] = (out[:, e0:e1].astype(np.float32) * 0.35).astype(np.uint8)
    return out


def tr_pan(a, b, u):
    """Endless-paper rightward camera pan: outgoing slides left, incoming enters from the right."""
    H, W = a.shape[:2]
    off = int(ease_in_out_cubic(u) * W)
    out = np.empty_like(a)
    out[:, :W - off] = a[:, off:]
    out[:, W - off:] = b[:, :off]
    return out


TRANSITIONS = {"crossfade": tr_crossfade, "wipe": tr_wipe, "pan": tr_pan}


# ------------------------------------------------------------------ actor motion
def _bez(p0, c, p1, e):
    if c is None:
        return lerp(p0[0], p1[0], e), lerp(p0[1], p1[1], e)
    q = 1 - e
    return (q * q * p0[0] + 2 * q * e * c[0] + e * e * p1[0], q * q * p0[1] + 2 * q * e * c[1] + e * e * p1[1])


def _bez_len(p0, c, p1, steps=10):
    if c is None:
        return math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    total, prev = 0.0, p0
    for k in range(1, steps + 1):
        pt = _bez(p0, c, p1, k / steps)
        total += math.hypot(pt[0] - prev[0], pt[1] - prev[1])
        prev = pt
    return total


def eval_actor(a, t, actors, sprites, H, W=None):
    """Per-frame state of one actor at scene-local time t. Returns dict (visible False -> skip)."""
    cls = a["class"]
    px = H / 720.0
    st = dict(wx=a.get("wx", 0.5), wy=a.get("wy", 0.5), scale=a.get("scale", 1.0), sx=1.0, sy=1.0,
              angle=a.get("angle", 0.0), yoff=0.0, rise_frac=0.0, alpha=1.0, flip=bool(a.get("flip", False)),
              frame=0, visible=True, shadow_k=1.0, moving=False, disint=None, land_t=None,
              sprite_override=None, anchor_override=None, clip_ground=False)
    spr = sprites.get(a.get("sprite"), {})
    if cls == "STATIC_WORLD":
        pass
    elif cls in ("FORMATION_ENTER", "FORMATION_DROP"):
        t0 = a.get("enter_at", 0.0)
        D = a.get("drop_dur", a.get("enter_dur", 0.35))
        style = a.get("enter_style", "drop_in" if cls == "FORMATION_DROP" else "rise_up")
        if style == "drop_in":
            st["land_t"] = t0 + D
        if t < t0:
            st["visible"] = False
        else:
            u = (t - t0) / max(D, 1e-4)
            if style == "drop_in":
                if u < 1:
                    st.update(yoff=-180 * px * (1 - u * u), sx=1 - 0.03 * u, sy=1 + 0.06 * u,
                              alpha=min(1.0, u * 6), shadow_k=u * u)
                else:
                    tau = t - t0 - D
                    s = math.exp(-8 * tau) * math.cos(18 * tau)
                    st.update(sx=1 + 0.10 * s, sy=1 - 0.12 * s)
            elif style == "rise_up":
                if u < 1:
                    e = ease_out_back(u, s=1.15)
                    st["rise_frac"] = 1.0 - e
                    st["clip_ground"] = True
                    st["shadow_k"] = ease_out_cubic(c01(u))
                    st["alpha"] = min(1.0, u * 8.0)
                else:
                    tau = t - t0 - D
                    s = math.exp(-9 * tau) * math.cos(16 * tau)
                    st.update(sx=1 + 0.04 * s, sy=1 - 0.05 * s)
            elif style == "paper_unfold":
                st["anchor_override"] = [0.5, 1.0]
                if u < 1:
                    e = ease_out_back(u, s=1.45)
                    st["sy"] = max(0.02, e)
                    st["sx"] = 1.0 + 0.04 * (1.0 - c01(u))
                    st["alpha"] = min(1.0, u * 5.0)
                    st["shadow_k"] = c01(u)
                else:
                    tau = t - t0 - D
                    s = math.exp(-9 * tau) * math.cos(16 * tau)
                    st["sy"] = 1.0 - 0.04 * s
            elif style == "slide_in":
                side = a.get("from_side", "left")
                start_wx = -0.22 if side == "left" else 1.22
                if u < 1:
                    e = ease_out_cubic(u)
                    st["wx"] = lerp(start_wx, a.get("wx", 0.5), e)
                    tilt_sign = 1.0 if side == "left" else -1.0
                    st["angle"] += tilt_sign * 5.0 * (1.0 - e) * math.sin(math.pi * c01(u))
                    st["shadow_k"] = e
            elif style == "pop_scale":
                if u < 1:
                    e = max(0.02, ease_out_back(u, s=1.8))
                    st["sx"] = e
                    st["sy"] = e
                    st["alpha"] = min(1.0, u * 6.0)
                    st["shadow_k"] = c01(e)
    elif cls == "POSE_SEQUENCE":
        poses = sorted(a.get("poses") or [], key=lambda p: p.get("at", 0.0))
        active_pose = None
        for p in poses:
            if t >= p.get("at", 0.0):
                active_pose = p
        if active_pose is None and poses:
            active_pose = poses[0]
        if active_pose:
            if active_pose.get("sprite"):
                st["sprite_override"] = active_pose["sprite"]
            if "flip" in active_pose:
                st["flip"] = bool(active_pose["flip"])
            tau = t - active_pose.get("at", 0.0)
            if 0.0 <= tau <= 0.10:
                s_pop = math.sin(math.pi * (tau / 0.10))
                st["sx"] = 1.0 + 0.07 * s_pop
                st["sy"] = 1.0 - 0.06 * s_pop
        st["yoff"] += 2.0 * px * math.sin(2 * math.pi * 0.55 * t + a.get("phase", 0.0))
    elif cls == "STEP_WALK":
        p0, p1 = a.get("p0"), a.get("p1")
        walk_sprites = a.get("walk_sprites") or ([a["sprite"]] if a.get("sprite") else [])
        if p0 and p1:
            t0, t1 = a["t0"], a["t1"]
            u = c01((t - t0) / max(t1 - t0, 1e-6))
            ease_fn = EASES.get(a.get("ease", "linear"), ease_linear)
            e = ease_fn(u)
            st["wx"], st["wy"] = _bez(p0, a.get("ctrl"), p1, e)
            st["scale"] = lerp(a.get("s0", st["scale"]), a.get("s1", st["scale"]), e)
            st["moving"] = 0 < u < 1
            total_len = max(1e-4, _bez_len(p0, a.get("ctrl"), p1))
            dist = total_len * e
            stride = max(1e-4, float(a.get("stride", 0.08)))
            if walk_sprites:
                if st["moving"]:
                    idx = int((dist / stride) * len(walk_sprites)) % len(walk_sprites)
                    chosen = walk_sprites[idx]
                else:
                    chosen = a.get("idle_sprite") or (walk_sprites[-1] if u >= 1 else walk_sprites[0])
                st["sprite_override"] = chosen
                spr = sprites.get(chosen, spr)
            if st["moving"]:
                hop_px = float(a.get("hop_px", 5.5))
                st["yoff"] = -abs(math.sin(math.pi * (dist / max(stride * 0.5, 1e-4)))) * hop_px * px
            else:
                st["yoff"] = 1.5 * px * math.sin(2 * math.pi * 0.5 * t + a.get("phase", 0.0))
            if e < 0.99:
                nx, ny = _bez(p0, a.get("ctrl"), p1, min(1.0, e + 0.01))
                dx = nx - st["wx"]
            else:
                px_b, py_b = _bez(p0, a.get("ctrl"), p1, max(0.0, e - 0.01))
                dx = st["wx"] - px_b
            if abs(dx) > 1e-5 and spr.get("facing") in ("left", "right"):
                st["flip"] = (dx < 0) == (spr["facing"] == "right")
            if a.get("exit_after") and u >= 1:
                st["visible"] = False
    elif cls == "PROP_REACT":
        rstyle = a.get("react_style", "bob")
        trig = float(a.get("trigger_at", a.get("enter_at", 0.0)))
        if rstyle == "bob":
            amp = float(a.get("amp_px", 4.0))
            freq = float(a.get("freq", 0.8))
            st["yoff"] += amp * px * math.sin(2 * math.pi * freq * t + a.get("phase", 0.0))
        elif rstyle == "beat_pop":
            tau = t - trig
            if 0.0 <= tau <= 0.36:
                s = math.exp(-10.0 * tau) * math.sin(24.0 * tau)
                st["sx"] = 1.0 + 0.22 * s
                st["sy"] = 1.0 + 0.22 * s
                st["yoff"] -= 5.0 * px * max(0.0, s)
            else:
                st["yoff"] += 1.5 * px * math.sin(2 * math.pi * 0.6 * t)
        elif rstyle == "shake":
            sdur = float(a.get("shake_dur", 0.42))
            tau = t - trig
            if 0.0 <= tau <= sdur:
                decay = 1.0 - (tau / max(sdur, 1e-4))
                st["angle"] += decay * float(a.get("shake_deg", 6.0)) * math.sin(2 * math.pi * 18.0 * tau)
                st["wx"] += decay * float(a.get("shake_wx", 0.008)) * math.sin(2 * math.pi * 22.0 * tau)
        elif rstyle == "slide_in":
            sdur = float(a.get("enter_dur", a.get("drop_dur", 0.40)))
            side = a.get("from_side", "left")
            start_wx = -0.20 if side == "left" else 1.20
            if t < trig:
                st["visible"] = False
            else:
                u = c01((t - trig) / max(sdur, 1e-4))
                if u < 1.0:
                    e = ease_out_cubic(u)
                    st["wx"] = lerp(start_wx, a.get("wx", 0.5), e)
                    tilt_sign = 1.0 if side == "left" else -1.0
                    st["angle"] += tilt_sign * 4.5 * (1.0 - e) * math.sin(math.pi * u)
                    st["shadow_k"] = e
                else:
                    st["yoff"] += 2.0 * px * math.sin(2 * math.pi * 0.6 * (t - trig))
    elif cls in ("PATH_MOVE", "SPRITE_SHEET_4"):
        p0, p1 = a.get("p0"), a.get("p1")
        if p0 and p1:
            t0, t1 = a["t0"], a["t1"]
            u = c01((t - t0) / max(t1 - t0, 1e-6))
            ease_fn = EASES[a.get("ease", "ease_out_cubic")]
            e = ease_fn(u)
            st["wx"], st["wy"] = _bez(p0, a.get("ctrl"), p1, e)
            st["scale"] = lerp(a.get("s0", st["scale"]), a.get("s1", st["scale"]), e)
            st["moving"] = 0 < u < 1
            if st["moving"] and cls == "PATH_MOVE":
                default_bounce = 0.0 if a.get("orient_to_path") else 1.5
                st["yoff"] = a.get("bounce_px", default_bounce) * px * math.sin(2 * math.pi * 7 * t)
            if a.get("exit_after") and u >= 1:
                st["visible"] = False
            if "flip" not in a and spr.get("facing") in ("left", "right") and p1[0] != p0[0]:
                st["flip"] = (p1[0] < p0[0]) == (spr["facing"] == "right")
            if a.get("orient_to_path"):
                if e < 0.99:
                    nx, ny = _bez(p0, a.get("ctrl"), p1, min(1.0, e + 0.01))
                    dx, dy = nx - st["wx"], ny - st["wy"]
                else:
                    px_b, py_b = _bez(p0, a.get("ctrl"), p1, max(0.0, e - 0.01))
                    dx, dy = st["wx"] - px_b, st["wy"] - py_b
                dx_px = dx * (W if W is not None else H)
                dy_px = dy * H
                if abs(dx_px) > 1e-4 or abs(dy_px) > 1e-4:
                    facing = spr.get("facing")
                    if facing == "left":
                        if dx_px <= 0:
                            st["flip"] = False
                            st["angle"] = math.degrees(math.atan2(-dy_px, -dx_px))
                        else:
                            st["flip"] = True
                            st["angle"] = math.degrees(math.atan2(dy_px, dx_px))
                    else:
                        if dx_px >= 0:
                            st["flip"] = False
                            st["angle"] = math.degrees(math.atan2(dy_px, dx_px))
                        else:
                            st["flip"] = True
                            st["angle"] = math.degrees(math.atan2(-dy_px, -dx_px))
        if cls == "SPRITE_SHEET_4":
            st["frame"] = int(t * a.get("fps", 8)) % 4
    elif cls == "ROTATE_CENTER":
        st["angle"] = a.get("deg_per_sec", 90) * t + a.get("phase", 0)
        par = a.get("parent")
        if par and par["id"] in actors:
            ps = eval_actor(actors[par["id"]], t, actors, sprites, H, W=W)
            ox = -par["offset"][0] if ps["flip"] else par["offset"][0]
            st["wx"] = ps["wx"] + ox * ps["scale"]
            st["wy"] = ps["wy"] + par["offset"][1] * ps["scale"]
            st["scale"] = ps["scale"] * a.get("scale", 1.0)
            st["yoff"] = ps["yoff"]
            st["visible"] = ps["visible"]
    elif cls == "SWAY_BOTTOM":
        st["angle"] = a.get("amp_deg", 2.0) * math.sin(2 * math.pi * a.get("freq", 0.4) * t + a.get("phase", 0))
    elif cls == "DISINTEGRATE":
        dstyle = a.get("disint_style", "shatter_fall")
        st["disint"] = dict(start=a["start_at"], t_rel=t - a["start_at"], style=dstyle,
                            fold_deg=float(a.get("fold_deg", 18.0)))
    return st


def chunk_params(a, seed):
    cols, rows = a.get("grid", [3, 3])
    rng = np.random.default_rng(zlib.crc32(a["id"].encode()) + seed)
    dstyle = a.get("disint_style", "shatter_fall")
    out = []
    for j in range(rows):
        for i in range(cols):
            cx_f = (i + 0.5) / cols - 0.5
            cy_f = (j + 0.5) / rows - 0.5
            if dstyle == "scatter_out" or a.get("order", "top_down") == "center_out":
                d = math.hypot(cx_f, cy_f) / 0.71
            else:
                d = (j + rng.uniform(0, 0.6)) / max(rows, 1)
            mag = max(0.08, math.hypot(cx_f, cy_f))
            rx = (cx_f / mag) * rng.uniform(0.22, 0.45)
            ry = (cy_f / mag) * rng.uniform(0.22, 0.45) - 0.12
            out.append(dict(i=i, j=j, delay=c01(d) * DISINT_SPREAD,
                            omega=rng.choice([-1, 1]) * rng.uniform(45, 120),
                            vx=rng.uniform(-0.06, 0.06), rx=rx, ry=ry))
    return cols, rows, out


def draw_disint(canvas, spr, ax, ay, bx, by, t_rel, grid_params, H, W, style="shatter_fall", fold_deg=18.0, seed=1):
    cols, rows, params = grid_params
    h, w = spr.shape[:2]
    if style == "collapse_fold":
        total = DISINT_SPREAD * 0.5 + DISINT_FALL * 0.85
        u = c01(t_rel / max(total, 1e-4))
        alpha = 1.0 - c01((u - 0.72) / 0.28)
        if alpha <= 0.0:
            return
        e = ease_in_cubic(u)
        sy = max(0.03, 1.0 - e)
        tilt = fold_deg * e
        img, ax2, ay2 = xform(spr, w, h, [ax / max(w, 1), ay / max(h, 1)], angle=tilt, sx=1.0, sy=sy)
        blit(canvas, img, bx - ax2, by - ay2, alpha=alpha)
        if 0.15 <= u <= 0.98:
            draw_puff(canvas, bx, by, (u - 0.15) / 0.83, size_px=max(16, w * 0.32), seed=seed)
        return

    xtl, ytl = bx - ax, by - ay
    g = (1.1 if style == "scatter_out" else 2.4) * H
    for p in params:
        x0, x1 = int(p["i"] * w / cols), int((p["i"] + 1) * w / cols)
        y0, y1 = int(p["j"] * h / rows), int((p["j"] + 1) * h / rows)
        piece = spr[y0:y1, x0:x1]
        if piece.shape[0] == 0 or piece.shape[1] == 0 or piece[..., 3].max() == 0:
            continue
        delay = p["delay"] * (0.35 if style == "scatter_out" else 1.0)
        tau = t_rel - delay
        if tau <= 0:
            blit(canvas, piece, xtl + x0, ytl + y0)
            continue
        alpha = 1 - c01((tau - (DISINT_FALL - 0.4)) / 0.4)
        if alpha <= 0:
            continue
        cx, cy = (x1 - x0) / 2, (y1 - y0) / 2
        img, (ax2, ay2) = rotate_pm(piece, p["omega"] * tau, (cx, cy))
        if style == "scatter_out":
            dx_px = p["rx"] * W * tau
            dy_px = p["ry"] * H * tau + 0.5 * g * tau * tau
        else:
            dx_px = p["vx"] * W * tau
            dy_px = 0.5 * g * tau * tau
        blit(canvas, img, xtl + x0 + cx + dx_px - ax2, ytl + y0 + cy + dy_px - ay2, alpha)


def disint_end(a):
    return a["start_at"] + DISINT_SPREAD + DISINT_FALL


# ------------------------------------------------------------------ script-aligned words & subtitles
_NUM_WORDS = {
    "zero": 0, "oh": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
    "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13,
    "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19,
    "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70,
    "eighty": 80, "ninety": 90,
}
_SCALE_WORDS = {"hundred": 100, "thousand": 1000, "million": 1000000, "billion": 1000000000}


def _clean_tok(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def _parse_spoken_number(tokens, brief_nums=None):
    """Parse spoken English number phrase tokens (without punctuation) -> (numeric_val, is_currency) or (None, False)."""
    if not tokens:
        return None, False
    is_cur = any(t in ("dollar", "dollars", "cent", "cents") for t in tokens)
    num_toks = [
        t for t in tokens
        if t in _NUM_WORDS or t in _SCALE_WORDS or t in ("dollar", "dollars", "cent", "cents", "percent", "and", "point")
    ]
    if len(num_toks) != len(tokens):
        return None, False

    core_tokens = [t for t in tokens if t != "percent"]
    if not core_tokens:
        return None, False

    # Strip trailing currency/percent tokens for decimal ("point") handling like "seven point eight million dollars"
    if "point" in core_tokens:
        if core_tokens.count("point") != 1:
            return None, False
        core = [t for t in core_tokens if t not in ("dollar", "dollars", "cent", "cents")]
        p_idx = core.index("point")
        left_toks = [t for t in core[:p_idx] if t != "and"]
        right_toks = core[p_idx + 1:]
        if not left_toks or not right_toks:
            return None, False
        int_part = _eval_int_words(left_toks)
        if int_part is None:
            return None, False
        mult = 1
        if right_toks[-1] in ("thousand", "million", "billion"):
            mult = _SCALE_WORDS[right_toks[-1]]
            right_toks = right_toks[:-1]
        if not right_toks or any(t in _SCALE_WORDS or t in ("and", "point") for t in right_toks):
            return None, False
        if all(t in _NUM_WORDS and 0 <= _NUM_WORDS[t] <= 9 for t in right_toks):
            frac_str = "".join(str(_NUM_WORDS[t]) for t in right_toks)
        else:
            frac_int = _eval_int_words(right_toks)
            if frac_int is None or frac_int < 0:
                return None, False
            frac_str = str(frac_int)
        val = round(float(f"{int_part}.{frac_str}") * mult, 6)
        if val.is_integer():
            val = int(val)
        return val, is_cur

    # Explicit "dollars"/"dollar" or "cents"/"cent"
    if "dollar" in core_tokens or "dollars" in core_tokens:
        idx = core_tokens.index("dollars") if "dollars" in core_tokens else core_tokens.index("dollar")
        major = _eval_int_words([t for t in core_tokens[:idx] if t != "and"])
        minor_toks = [t for t in core_tokens[idx + 1:] if t not in ("and", "cent", "cents")]
        if major is not None and not minor_toks:
            return major, True
        if major is not None and minor_toks:
            minor = _eval_int_words(minor_toks)
            if minor is not None and 0 <= minor < 100:
                return round(major + minor / 100.0, 2), True
        return None, False
    if "cent" in core_tokens or "cents" in core_tokens:
        idx = core_tokens.index("cents") if "cents" in core_tokens else core_tokens.index("cent")
        minor = _eval_int_words([t for t in core_tokens[:idx] if t != "and"])
        if minor is not None and 0 <= minor < 100 and idx == len(core_tokens) - 1:
            return round(minor / 100.0, 2), True
        return None, False

    # Spoken 4-digit years BEFORE currency shorthand (no scale words / "and" in tail)
    if len(core_tokens) >= 2 and core_tokens[0] in _NUM_WORDS and not any(t in _SCALE_WORDS or t == "and" for t in core_tokens[1:]):
        n0 = _NUM_WORDS[core_tokens[0]]
        if len(core_tokens) == 3 and core_tokens[1] in ("oh", "zero") and core_tokens[2] in _NUM_WORDS and 1 <= _NUM_WORDS[core_tokens[2]] <= 9:
            if 11 <= n0 <= 20:
                return n0 * 100 + _NUM_WORDS[core_tokens[2]], False
        rest_val = _eval_int_words(core_tokens[1:])
        if rest_val is not None:
            # 20 + 10..29 -> 2010..2029 (e.g. "twenty twelve", "twenty twenty", "twenty twenty six")
            if n0 == 20 and 10 <= rest_val <= 29:
                return 2000 + rest_val, False
            # 11..19 + 10..99 -> year (e.g. 1992) unless brief_nums explicitly has $N.CC (and not the year itself)
            if 11 <= n0 <= 19 and 10 <= rest_val <= 99:
                year_candidate = n0 * 100 + rest_val
                cur_candidate = round(n0 + rest_val / 100.0, 2)
                has_cur_in_brief = bool(brief_nums and any(
                    raw.lstrip().startswith("$") and abs(bv - cur_candidate) <= 1e-3
                    for bv, raw in brief_nums
                ))
                has_year_in_brief = bool(brief_nums and any(
                    not raw.lstrip().startswith("$") and abs(bv - year_candidate) <= 1e-3
                    for bv, raw in brief_nums
                ))
                if has_cur_in_brief and not has_year_in_brief:
                    return cur_candidate, True
                return year_candidate, False
            # Spoken currency shorthand when N <= 9 (e.g. "two sixty one" -> $2.61, "three seventeen" -> $3.17)
            if 1 <= n0 <= 9 and 10 <= rest_val <= 99 and "percent" not in tokens:
                return round(n0 + rest_val / 100.0, 2), True

    val = _eval_int_words([t for t in core_tokens if t != "and"])
    return val, is_cur


def _eval_int_words(tokens):
    if not tokens:
        return None
    total, cur = 0, 0
    seen = False
    last_kind = None  # None | 'zero' | 'unit' | 'teen' | 'tens' | 'hundred' | 'scale'
    for t in tokens:
        if t in _NUM_WORDS:
            v = _NUM_WORDS[t]
            if v == 0:
                if last_kind is not None or len(tokens) != 1:
                    return None
                last_kind = "zero"
            elif 1 <= v <= 9:
                if last_kind not in (None, "hundred", "scale", "tens"):
                    return None
                last_kind = "unit"
            elif 10 <= v <= 19:
                if last_kind not in (None, "hundred", "scale"):
                    return None
                last_kind = "teen"
            else:  # 20, 30, ..., 90
                if last_kind not in (None, "hundred", "scale"):
                    return None
                last_kind = "tens"
            cur += v
            seen = True
        elif t == "hundred":
            if last_kind not in (None, "unit", "teen", "scale"):
                return None
            cur = max(1, cur) * 100
            last_kind = "hundred"
            seen = True
        elif t in ("thousand", "million", "billion"):
            if cur == 0 and last_kind != "zero":
                cur = 1
            total += cur * _SCALE_WORDS[t]
            cur = 0
            last_kind = "scale"
            seen = True
        else:
            return None
    return (total + cur) if seen else None


def _format_canonical_num(val, is_cur, brief_nums):
    """Format parsed numeric value using closest canonical brief_text formatting if within tight tolerance."""
    if brief_nums:
        same_cur = [x for x in brief_nums if is_cur == x[1].lstrip().startswith("$")]
        if same_cur:
            best = min(same_cur, key=lambda x: (abs(x[0] - val), -len(x[1])))
            if abs(best[0] - val) <= max(1e-3, 1e-4 * max(abs(val), 1)):
                return best[1]
    if isinstance(val, float) and not val.is_integer():
        return f"${val:,.2f}" if is_cur else f"{val}"
    ival = int(round(val))
    if is_cur:
        if ival >= 1_000_000 and ival % 1_000_000 == 0:
            return f"${ival // 1_000_000}M"
        return f"${ival:,}"
    if 1900 <= ival <= 2099:
        return f"{ival}"
    return f"{ival:,}"


def _extract_brief_facts(brief_text):
    """Extract canonical numbers [(val, str)] and proper nouns {lower: canonical} from topic_brief.md."""
    brief_nums, nouns = [], {}
    if not brief_text:
        return brief_nums, nouns
    num_pat = re.compile(r"\$?\d+(?:,\d{3})*(?:\.\d+)?(?:(?i:\s*(?:thousand|million|billion)\b)|\s*[MBK]\b|k\b)?")
    for m in num_pat.finditer(brief_text):
        raw = m.group(0).strip().rstrip(",.")
        clean = raw.replace("$", "").replace(",", "").strip()
        mult = 1.0
        if clean.lower().endswith("thousand"):
            mult, clean = 1e3, clean[:-8].strip()
        elif clean.lower().endswith("million"):
            mult, clean = 1e6, clean[:-7].strip()
        elif clean.lower().endswith("billion"):
            mult, clean = 1e9, clean[:-7].strip()
        elif clean.endswith("M"):
            mult, clean = 1e6, clean[:-1].strip()
        elif clean.endswith("B"):
            mult, clean = 1e9, clean[:-1].strip()
        elif clean.endswith(("K", "k")):
            mult, clean = 1e3, clean[:-1].strip()
        try:
            brief_nums.append((float(clean) * mult, raw))
        except ValueError:
            pass
    for m in re.finditer(r"\b([A-Z][a-zA-Z'’-]{2,})\b", brief_text):
        w = m.group(1)
        nouns[w.lower()] = w
    return brief_nums, nouns


def align_words_to_script(words, script_text, brief_text=None):
    """Align Whisper words[] timestamps to authoritative script.txt (and topic_brief.md canonical numbers/names).

    Prevents Whisper digit hallucinations (e.g. '$19,100,000' when script says 'nineteen million one hundred dollars')
    and misspelled proper nouns from appearing in subtitles.
    """
    if not words or not script_text:
        return list(words or [])

    brief_nums, brief_nouns = _extract_brief_facts(brief_text)
    raw_script_toks = script_text.split()

    # Build script items: collapse spoken number phrases into single canonical items when followed/surrounded cleanly
    script_items = []
    i = 0
    while i < len(raw_script_toks):
        tok_clean = _clean_tok(raw_script_toks[i])
        if tok_clean in _NUM_WORDS or tok_clean in _SCALE_WORDS:
            j = i + 1
            while j < len(raw_script_toks) and not re.search(r"[.,!?;:]$", raw_script_toks[j - 1]):
                prev_c = _clean_tok(raw_script_toks[j - 1])
                nxt = _clean_tok(raw_script_toks[j])
                if nxt in _NUM_WORDS or nxt in _SCALE_WORDS or nxt in ("dollar", "dollars", "cent", "cents", "percent", "point"):
                    j += 1
                elif nxt == "and" and prev_c in ("hundred", "thousand", "million", "billion", "dollar", "dollars"):
                    j += 1
                else:
                    break
            # Strip trailing "and" / "point"
            while j > i + 1 and _clean_tok(raw_script_toks[j - 1]) in ("and", "point"):
                j -= 1
            span_clean = [_clean_tok(t) for t in raw_script_toks[i:j]]
            is_pct = "percent" in span_clean
            val, is_cur = _parse_spoken_number(span_clean, brief_nums=brief_nums)
            if val is not None and (j - i >= 2 or is_cur or is_pct):
                trail_punct = ""
                m_p = re.search(r"([.,!?;:]+)$", raw_script_toks[j - 1])
                if m_p:
                    trail_punct = m_p.group(1)
                num_str = _format_canonical_num(val, is_cur, brief_nums)
                if is_pct and not num_str.endswith("%"):
                    num_str += "%"
                display = num_str + trail_punct
                cur_alt = None
                if not is_cur and isinstance(val, int) and 1110 <= val <= 1999 and brief_nums:
                    cur_cand = round((val // 100) + (val % 100) / 100.0, 2)
                    if any(raw.lstrip().startswith("$") and abs(bv - cur_cand) <= 1e-3 for bv, raw in brief_nums):
                        cur_alt = _format_canonical_num(cur_cand, True, brief_nums) + trail_punct
                script_items.append({"display": display, "cur_alt": cur_alt, "key": _clean_tok(display), "is_num": True, "val": val})
                i = j
                continue
        disp = raw_script_toks[i]
        cln = _clean_tok(disp)
        if cln in brief_nouns and disp[0].isupper():
            disp = re.sub(r"^[A-Za-z'’-]+", brief_nouns[cln], disp)
        script_items.append({"display": disp, "key": cln, "is_num": False, "val": None})
        i += 1

    # Collapse consecutive Whisper digit fragments (e.g. ["$19", ",100", ",000,"]) or spoken number spans
    w_raw = [{"word": str(w["word"]).strip(), "start": float(w["start"]), "end": float(w["end"])} for w in words]
    w_merged = []
    wi_idx = 0
    while wi_idx < len(w_raw):
        wt = w_raw[wi_idx]["word"]
        tc = _clean_tok(wt)
        is_num_frag = bool(re.match(r"^[$€£¥]?\d[\d,.]*[MBKmbk%]?[.,!?;:]*$", wt) or re.match(r"^[.,]\d+[.,!?;:]*$", wt))
        if is_num_frag:
            st0, en0 = w_raw[wi_idx]["start"], w_raw[wi_idx]["end"]
            acc = wt
            wi_idx += 1
            while wi_idx < len(w_raw):
                nw = w_raw[wi_idx]["word"]
                if re.match(r"^[.,]\d+[.,!?;:]*$", nw) or nw.lower().rstrip(",.") in ("million", "billion", "thousand", "hundred", "dollars", "dollar", "percent"):
                    acc = acc.rstrip(",.") + " " + nw if nw[0].isalpha() else acc.rstrip(",.") + nw
                    en0 = w_raw[wi_idx]["end"]
                    wi_idx += 1
                else:
                    break
            w_merged.append({"word": acc, "start": st0, "end": en0, "_is_num": True})
        elif tc in _NUM_WORDS or tc in _SCALE_WORDS:
            j = wi_idx + 1
            while j < len(w_raw) and not re.search(r"[.,!?;:]$", w_raw[j - 1]["word"]):
                prev_c = _clean_tok(w_raw[j - 1]["word"])
                nxt = _clean_tok(w_raw[j]["word"])
                if nxt in _NUM_WORDS or nxt in _SCALE_WORDS or nxt in ("dollar", "dollars", "cent", "cents", "percent", "point"):
                    j += 1
                elif nxt == "and" and prev_c in ("hundred", "thousand", "million", "billion", "dollar", "dollars"):
                    j += 1
                else:
                    break
            while j > wi_idx + 1 and _clean_tok(w_raw[j - 1]["word"]) in ("and", "point"):
                j -= 1
            span_clean = [_clean_tok(w_raw[k]["word"]) for k in range(wi_idx, j)]
            val, is_cur = _parse_spoken_number(span_clean, brief_nums=brief_nums)
            if val is not None and (j - wi_idx >= 2 or is_cur):
                w_merged.append({
                    "word": " ".join(w_raw[k]["word"] for k in range(wi_idx, j)),
                    "start": w_raw[wi_idx]["start"],
                    "end": w_raw[j - 1]["end"],
                    "_is_num": True,
                })
                wi_idx = j
                continue
            w_merged.append({"word": wt, "start": w_raw[wi_idx]["start"], "end": w_raw[wi_idx]["end"], "_is_num": False})
            wi_idx += 1
        else:
            w_merged.append({"word": wt, "start": w_raw[wi_idx]["start"], "end": w_raw[wi_idx]["end"], "_is_num": False})
            wi_idx += 1

    # Map numeric keys so SequenceMatcher pairs script numbers with Whisper number spans (many-to-one / one-to-many)
    w_match = ["__NUM__" if w["_is_num"] else _clean_tok(w["word"]) for w in w_merged]
    s_match = ["__NUM__" if s["is_num"] else s["key"] for s in script_items]

    def _pick_display(sj, wi=None):
        item = script_items[sj]
        alt = item.get("cur_alt")
        if alt:
            if wi is not None:
                ww = w_merged[wi]["word"]
                if ww.lstrip().startswith("$") or re.search(r"\d+\.\d+", ww):
                    return alt
            if sj > 0 and script_items[sj - 1]["key"] in ("cost", "costs", "paid", "pay", "price", "worth", "spent", "spend", "charged"):
                return alt
        return item["display"]

    sm = difflib.SequenceMatcher(None, w_match, s_match, autojunk=False)
    aligned = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for wi, sj in zip(range(i1, i2), range(j1, j2)):
                aligned.append({
                    "word": _pick_display(sj, wi),
                    "start": round(w_merged[wi]["start"], 3),
                    "end": round(w_merged[wi]["end"], 3),
                })
        elif tag == "replace":
            n_w, n_s = i2 - i1, j2 - j1
            if n_w == n_s:
                for wi, sj in zip(range(i1, i2), range(j1, j2)):
                    aligned.append({
                        "word": _pick_display(sj, wi),
                        "start": round(w_merged[wi]["start"], 3),
                        "end": round(w_merged[wi]["end"], 3),
                    })
            else:
                t0 = w_merged[i1]["start"]
                t1 = w_merged[i2 - 1]["end"]
                weights = [max(1, len(_clean_tok(script_items[sj]["display"]))) for sj in range(j1, j2)]
                tot_w = float(sum(weights))
                acc_w = 0.0
                for sj, wt_len in zip(range(j1, j2), weights):
                    ws = lerp(t0, t1, acc_w / tot_w)
                    acc_w += wt_len
                    we = lerp(t0, t1, acc_w / tot_w)
                    aligned.append({"word": _pick_display(sj, i1 if n_w == 1 else None), "start": round(ws, 3), "end": round(we, 3)})
        elif tag == "insert":
            prev_end = aligned[-1]["end"] if aligned else w_merged[0]["start"]
            next_start = w_merged[i1]["start"] if i1 < len(w_merged) else prev_end + 0.25 * (j2 - j1)
            t0, t1 = prev_end, max(prev_end + 0.05 * (j2 - j1), next_start)
            n_s = j2 - j1
            for k, sj in enumerate(range(j1, j2)):
                aligned.append({
                    "word": _pick_display(sj),
                    "start": round(lerp(t0, t1, k / n_s), 3),
                    "end": round(lerp(t0, t1, (k + 1) / n_s), 3),
                })
        # "delete" drops spurious Whisper fragments not present in script
    return aligned


def build_subtitles_from_words(words, max_words=3, big_tokens=None):
    """Group aligned words[] into 2-to-4-word normal subtitle cues with inline highlight_words[] starting from 0:00."""
    if not words:
        return []
    big_set = {t.lower() for t in (big_tokens or [])}
    subs, buf = [], []

    def flush():
        if not buf:
            return
        text = " ".join(w["word"] for w in buf)
        hl_words = [
            w["word"].strip(".,!?;:\"'")
            for w in buf
            if re.search(r"[\d$%]", w["word"]) or _clean_tok(w["word"]) in big_set
        ]
        entry = {
            "text": text,
            "start": buf[0]["start"],
            "end": buf[-1]["end"],
            "style": "normal",
            "words": list(buf),
        }
        if hl_words:
            entry["highlight_words"] = hl_words
        subs.append(entry)
        buf.clear()

    for w in words:
        buf.append(w)
        ends_sent = bool(re.search(r"[.!?,;:]$", w["word"]))
        if len(buf) >= max_words or (ends_sent and len(buf) >= 2):
            flush()
    flush()
    return subs


# ------------------------------------------------------------------ lip sync
def load_mouth_cues(path):
    import json
    cues = json.load(open(path))["mouthCues"]
    return [c["start"] for c in cues], [c["value"] for c in cues]


def mouth_at(cues, t):
    if not cues:
        return "X"
    starts, vals = cues
    i = max(0, bisect.bisect_right(starts, t) - 1)
    return vals[i]


def blink_times(seed, dur):
    rng = np.random.default_rng(seed)
    t, out = rng.uniform(0.8, 2.0), []
    while t < dur:
        out.append(t)
        t += rng.uniform(2.5, 4.5)
    return out


# ------------------------------------------------------------------ scene timeline + events
def scene_windows(bp):
    """Visual windows. Scene i+1 becomes visible at trans_start; both render during [trans_start, trans_start+dur]."""
    fps = bp["meta"]["fps"]
    sc = bp["scenes"]
    out, vstart = [], snap(sc[0]["start"], fps)
    for i, s in enumerate(sc):
        tr = s.get("transition_out") or {"type": "cut", "dur": 0}
        if i == len(sc) - 1:
            T, d, typ = snap(bp["meta"]["runtime_s"], fps), 0.0, "end"
        else:
            typ = tr.get("type", "cut")
            T = snap(s["end"] + tr.get("offset", 0.0), fps)
            d = 0.0 if typ == "cut" else max(1 / fps, snap(tr.get("dur", 0.14), fps))
        out.append(dict(i=i, id=s["id"], vstart=vstart, trans_start=T, trans_dur=d, type=typ, vend=T + d))
        vstart = T
    return out


def actor_intensity(world_h, scale):
    size = world_h * scale
    return 3 if size >= 0.35 else 2 if size >= 0.15 else 1


def iter_subtitles(bp, wins=None):
    """Yield normalized global subtitle entries from top-level bp['subtitles'] and per-scene scene['subtitles']."""
    wins = wins if wins is not None else scene_windows(bp)
    for sub in bp.get("subtitles", []):
        st_t = float(sub.get("start", 0.0))
        en_t = float(sub.get("end", st_t + float(sub.get("hold", 1.2))))
        yield dict(sub, start=st_t, end=en_t, style=sub.get("style", "normal"))
    for s, w in zip(bp.get("scenes", []), wins):
        v0 = w["vstart"]
        for sub in s.get("subtitles", []):
            st_local = float(sub.get("start", sub.get("at", 0.0)))
            en_local = float(sub.get("end", st_local + float(sub.get("hold", 1.2))))
            yield dict(sub, start=v0 + st_local, end=v0 + en_local, style=sub.get("style", "normal"), scene_id=s["id"])


def derive_events(bp):
    """Frame-snapped events[] for the audio engine, computed from the same blueprint the renderer plays."""
    fps = bp["meta"]["fps"]
    sprites = bp["assets"]["sprites"]
    W = scene_windows(bp)
    ev = []

    def add(t, typ, ref, **kw):
        ev.append(dict(t=round(snap(t, fps), 4), type=typ, ref=ref, **kw))

    prev_present, prev_mood = False, None
    formed = {}
    for s, w in zip(bp["scenes"], W):
        v0 = w["vstart"]
        narr = s.get("narrator") or {}
        present = bool(narr.get("present"))
        if present and not prev_present:
            add(v0, "narrator_enter", narr.get("pose", "narrator"), intensity=1)
        if prev_present and not present:
            add(v0, "narrator_exit", "narrator", intensity=1)
        mood = narr.get("mood")
        if present and prev_mood and mood and mood != prev_mood:
            add(v0, "mood_switch", narr.get("pose", "narrator"), intensity=2, note=mood)
        for pc in narr.get("pose_changes", []):
            if pc.get("mood") and pc["mood"] != mood:
                add(v0 + pc["at"], "mood_switch", pc.get("pose", "narrator"), intensity=2, note=pc["mood"])
                mood = pc["mood"]
        prev_present, prev_mood = present, (mood if present else prev_mood)
        if s.get("chapter_break"):
            add(v0, "chapter_break", s["id"], intensity=2)

        keys = normalize_camera(s.get("camera"), w["vend"] - v0)
        for a0, b0, dz in camera_resets(keys):
            if dz > 0:
                add(v0 + a0, "punch_in", s["id"], intensity=2, duration=round(b0 - a0, 3))

        drops, dis = [], []
        for a in s.get("actors", []):
            cls = a["class"]
            sname = a.get("sprite") or (
                ((a.get("poses") or [{}])[0].get("sprite")) if cls == "POSE_SEQUENCE"
                else (formed.get(a["id"]) if cls == "DISINTEGRATE" else None)
            )
            wh = sprites.get(sname, {}).get("world_h", 0.2)
            if cls in ("FORMATION_ENTER", "FORMATION_DROP"):
                if a.get("sprite"):
                    formed[a["id"]] = a["sprite"]
                dur_e = a.get("drop_dur", a.get("enter_dur", 0.35))
                land = v0 + a.get("enter_at", 0.0) + dur_e
                drops.append((v0 + a.get("enter_at", 0.0), land))
                add(land, "formation_drop", a["id"], wx=a.get("wx", 0.5), wy=a.get("wy", 0.5),
                    scale=round(a.get("scale", 1) * wh, 3),
                    intensity=actor_intensity(wh, a.get("scale", 1)), duration=0.5,
                    note=a.get("enter_style", "drop_in" if cls == "FORMATION_DROP" else "rise_up"))
            elif cls in ("STATIC_WORLD", "POSE_SEQUENCE", "PROP_REACT"):
                psname = a.get("sprite") or (((a.get("poses") or [{}])[0].get("sprite")) if cls == "POSE_SEQUENCE" else None)
                if psname:
                    formed.setdefault(a["id"], psname)
                if cls == "PROP_REACT" and a.get("react_style") in ("beat_pop", "shake", "slide_in"):
                    trig = v0 + float(a.get("trigger_at", a.get("enter_at", 0.0)))
                    add(trig, "prop_react", a["id"], wx=a.get("wx", 0.5), wy=a.get("wy", 0.5),
                        intensity=2, note=a.get("react_style"))
            elif cls in ("PATH_MOVE", "STEP_WALK", "SPRITE_SHEET_4") and a.get("p0") and a.get("p1"):
                add(v0 + a["t0"], "prop_move", a["id"], wx=a["p0"][0], wy=a["p0"][1],
                    scale=round(a.get("s0", a.get("scale", 1)) * wh, 3), wx1=a["p1"][0], wy1=a["p1"][1],
                    scale1=round(a.get("s1", a.get("scale", 1)) * wh, 3),
                    intensity=1 if cls in ("SPRITE_SHEET_4", "STEP_WALK") else 2,
                    duration=round(a["t1"] - a["t0"], 3), note=cls)
            elif cls == "DISINTEGRATE":
                dis.append((v0 + a["start_at"], v0 + disint_end(a)))
                add(v0 + a["start_at"], "disintegration_chunk", a["id"], wx=a.get("wx"), wy=a.get("wy"),
                    scale=round(a.get("scale", 1) * wh, 3), intensity=actor_intensity(wh, a.get("scale", 1)))
        if drops:
            add(min(d[0] for d in drops), "formation_start", s["id"], intensity=2)
            add(max(d[1] for d in drops), "formation_end", s["id"], intensity=1)
        if dis:
            add(min(d[0] for d in dis), "disintegration_start", s["id"], intensity=3 if len(dis) >= 3 else 2,
                duration=round(max(d[1] for d in dis) - min(d[0] for d in dis), 3))
            add(max(d[1] for d in dis), "disintegration_end", s["id"], intensity=2)

        for st in s.get("stamps", []):
            add(v0 + st["at"], "stamp", st["text"], intensity=2, duration=st.get("hold", 1.4))
            if st.get("key_number") or re.search(r"[\d$%]", st["text"]):
                add(v0 + st["at"], "key_number", st["text"], intensity=3)
        for ch in s.get("charts", []):
            add(v0 + ch["at"], "chart_tick", s["id"], intensity=1, note="start")
            add(v0 + ch["at"] + ch.get("dur", 1.0), "chart_tick", s["id"], intensity=1, note="end")

        if w["type"] != "end":
            tc = w["trans_start"] + w["trans_dur"] / 2
            kind = {"wipe": "wipe", "crossfade": "crossfade"}.get(w["type"], "cut")
            add(tc, kind, s["id"], intensity=2 if w["type"] != "cut" else 1, duration=round(w["trans_dur"], 3),
                note=w["type"] if w["type"] in ("pan",) else None)

    # Inline highlight_words[] (and legacy style='big') emit stamp & key_number events directly
    for sub in iter_subtitles(bp, W):
        hl_words = sub.get("highlight_words") or ([] if not sub.get("accent_word") else [sub["accent_word"]])
        if hl_words or sub.get("style") == "big":
            dur_sub = max(0.2, sub["end"] - sub["start"])
            hl_norm = set()
            for hw in hl_words:
                if not hw:
                    continue
                for tok in str(hw).split():
                    wn = re.sub(r"[^a-z0-9]", "", tok.lower())
                    if wn:
                        hl_norm.add(wn)
            cue_t = sub["start"]
            if hl_norm and sub.get("words"):
                for wobj in sub["words"]:
                    wn = re.sub(r"[^a-z0-9]", "", str(wobj.get("word", "")).lower())
                    if wn in hl_norm:
                        cue_t = float(wobj.get("start", sub["start"]))
                        break
            label = " ".join(str(hw) for hw in hl_words) if hl_words else sub["text"]
            add(cue_t, "stamp", label, intensity=2, duration=round(dur_sub, 3))
            has_num = bool(sub.get("key_number")) or any(re.search(r"[\d$%]", str(hw)) for hw in hl_words) or (
                sub.get("style") == "big" and bool(re.search(r"[\d$%]", sub["text"]))
            )
            if has_num:
                add(cue_t, "key_number", label, intensity=3)

    ev.sort(key=lambda e: (e["t"], e["type"]))
    for e in ev:
        for k in [k for k, v in e.items() if v is None]:
            del e[k]
    return ev


def _load_raw_words(raw_data):
    if isinstance(raw_data, list):
        return raw_data
    if isinstance(raw_data, dict):
        if isinstance(raw_data.get("words"), list):
            return raw_data["words"]
        if isinstance(raw_data.get("segments"), list):
            out = []
            for seg in raw_data["segments"]:
                out.extend(seg.get("words") or [])
            return out
    raise ValueError("Unsupported raw words JSON format; expected list, {words: [...]}, or {segments: [{words: [...]}]}")


def main():
    import argparse
    import json
    import os

    ap = argparse.ArgumentParser(description="animlib CLI utilities")
    sub = ap.add_subparsers(dest="cmd", required=True)
    aw = sub.add_parser("align-words", help="Align Whisper word timestamps to script.txt and topic_brief.md")
    aw.add_argument("words_raw", help="Path to raw Whisper words JSON")
    aw.add_argument("script", help="Path to authoritative script.txt")
    aw.add_argument("--brief", help="Optional path to topic_brief.md for canonical numbers/proper nouns")
    aw.add_argument("--out", help="Output path for aligned words.json (defaults to stdout)")
    args = ap.parse_args()

    if args.cmd == "align-words":
        with open(args.words_raw, "r", encoding="utf-8") as f:
            raw_words = _load_raw_words(json.load(f))
        with open(args.script, "r", encoding="utf-8") as f:
            script_text = f.read()
        brief_text = None
        if args.brief:
            with open(args.brief, "r", encoding="utf-8") as f:
                brief_text = f.read()
        aligned = align_words_to_script(raw_words, script_text, brief_text=brief_text)
        payload = json.dumps(aligned, indent=2, ensure_ascii=False)
        if args.out:
            out_dir = os.path.dirname(args.out)
            if out_dir:
                os.makedirs(out_dir, exist_ok=True)
            with open(args.out, "w", encoding="utf-8") as f:
                f.write(payload + "\n")
            print(f"Aligned {len(aligned)} words -> {args.out}")
        else:
            print(payload)


if __name__ == "__main__":
    main()
`

---

## .agents/skills/animator\scripts\chroma.py

`python
#!/usr/bin/env python3
"""
chroma.py - #FF00FF and warm-paper keying for 2D sprites.

  magenta_score = min(R, B) - G          (255 on pure magenta, ~0 on ink, cream, white)
  key_magenta   = smoothstep alpha + magenta despill + speck cleanup
  key_paper     = border-connected flood-fill against sampled corner paper RGB
                  (preserves interior white eyes/teeth inside closed ink outlines)
  slice         = horizontal sheet -> N tight RGBA frames on a shared baseline

CLI:
  python chroma.py key       in.png out.png
  python chroma.py key-paper in.png out.png
  python chroma.py slice     in.png outdir --frames 4
  python chroma.py check     in.png            # leak report (use on the narrator hoodie before batch work)
"""
import argparse, json, os, sys
import cv2
import numpy as np

MAGENTA = np.array([255, 0, 255], dtype=np.float32)


def magenta_score(rgb):
    r, g, b = (rgb[..., i].astype(np.int16) for i in range(3))
    return np.minimum(r, b) - g


def _strip_specks(alpha, h, w, min_area=None):
    if min_area is None:
        min_area = max(24, int(0.00002 * h * w))
    solid = (alpha > 0.5).astype(np.uint8)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(solid, connectivity=8)
    drop = np.zeros_like(solid)
    for i in range(1, n):
        if stats[i, cv2.CC_STAT_AREA] < min_area:
            drop[lab == i] = 1
    if drop.any():
        drop = cv2.dilate(drop, np.ones((3, 3), np.uint8))
        alpha[drop > 0] = 0
    return alpha


def _crop_rgba(rgba, alpha, h, w, pad=1):
    ys, xs = np.where(alpha > 0.02)
    if len(ys) == 0:
        raise ValueError("nothing left after keying (blank background?)")
    y0, y1 = max(ys.min() - pad, 0), min(ys.max() + 1 + pad, h)
    x0, x1 = max(xs.min() - pad, 0), min(xs.max() + 1 + pad, w)
    return rgba[y0:y1, x0:x1]


def key_magenta(rgb, lo=40, hi=200, min_area=None, crop=True, pad=1):
    """rgb uint8 HxWx3 -> RGBA uint8 (straight alpha), tight-cropped if crop."""
    h, w = rgb.shape[:2]
    s = magenta_score(rgb).astype(np.float32)
    t = np.clip((s - lo) / float(hi - lo), 0, 1)
    alpha = 1.0 - t * t * (3 - 2 * t)  # smoothstep, 1 = subject
    alpha = _strip_specks(alpha, h, w, min_area=min_area)

    # despill: un-mix the magenta from partially transparent pixels
    c = rgb.astype(np.float32)
    edge = (alpha > 0.0) & (alpha < 0.98)
    a3 = np.maximum(alpha, 0.1)[..., None]
    unmixed = (c - (1 - a3) * MAGENTA) / a3
    out = c.copy()
    out[edge] = np.clip(unmixed[edge], 0, 255)
    # safety clamp inside the edge band: no channel pair may re-introduce magenta
    g = out[..., 1]
    cap = g + 12
    for ch in (0, 2):
        band = edge & (out[..., ch] > cap)
        out[..., ch][band] = cap[band]
    rgba = np.dstack([np.clip(out, 0, 255), alpha * 255.0]).astype(np.uint8)
    rgba[alpha <= 0.0, :3] = 0

    if crop:
        rgba = _crop_rgba(rgba, alpha, h, w, pad=pad)
    return rgba


def sample_paper_rgb(rgb):
    """Sample 4 outer corners + border pixels to measure exact background paper RGB."""
    h, w = rgb.shape[:2]
    c16 = max(2, min(16, h // 8, w // 8))
    corners = np.vstack([
        rgb[:c16, :c16].reshape(-1, 3),
        rgb[:c16, -c16:].reshape(-1, 3),
        rgb[-c16:, :c16].reshape(-1, 3),
        rgb[-c16:, -c16:].reshape(-1, 3),
    ])
    border = np.vstack([rgb[0, :], rgb[-1, :], rgb[:, 0], rgb[:, -1]])
    samples = np.vstack([corners, border]).astype(np.float32)
    lum = samples.mean(axis=1)
    # Use upper 75% luminance samples so ink touching an edge doesn't bias the paper color
    bright = samples[lum >= np.percentile(lum, 25)]
    return np.median(bright, axis=0).astype(np.float32)


def key_paper(rgb, lo=30.0, hi=72.0, min_area=None, crop=True, pad=1, clean_floor_shadow=True):
    """Key warm-cream / off-white paper via border-connected flood-fill so interior white eyes/teeth stay opaque.

    When clean_floor_shadow=True, low-chroma grey floor-shadow pixels connected to the outside
    background in the bottom 12% of the subject are also cleaned without touching enclosed shoe highlights.
    """
    h, w = rgb.shape[:2]
    paper_rgb = sample_paper_rgb(rgb)
    c = rgb.astype(np.float32)
    dist = np.linalg.norm(c - paper_rgb, axis=-1)

    # Strict border-connected mask of background paper
    bg_cand = (dist <= lo).astype(np.uint8)
    _, labels = cv2.connectedComponents(bg_cand, connectivity=4)
    edge_labels = np.unique(np.concatenate([
        labels[0, :], labels[-1, :], labels[:, 0], labels[:, -1]
    ]))
    edge_labels = edge_labels[edge_labels > 0]
    bg_mask = np.isin(labels, edge_labels)

    # Clean soft grey floor-shadow smudges directly beneath/outside shoe outlines in bottom 12%
    if clean_floor_shadow and (~bg_mask).any():
        fg_ys = np.where(~bg_mask)[0]
        y_bot = fg_ys.min() + int(0.88 * max(1, fg_ys.max() - fg_ys.min()))
        chroma_span = c.max(axis=-1) - c.min(axis=-1)
        bright = c.max(axis=-1)
        grey_shadow = (chroma_span <= 28.0) & (bright >= 115.0) & (dist <= 135.0)
        grey_shadow[:y_bot, :] = False
        sh_cand = (bg_mask | grey_shadow).astype(np.uint8)
        _, sh_labels = cv2.connectedComponents(sh_cand, connectivity=4)
        sh_edge = np.unique(np.concatenate([
            sh_labels[0, :], sh_labels[-1, :], sh_labels[:, 0], sh_labels[:, -1]
        ]))
        sh_edge = sh_edge[sh_edge > 0]
        bg_mask = np.isin(sh_labels, sh_edge)

    # Initial alpha: interior (non-border-connected) starts at 1.0, edge band smoothsteps
    alpha = np.ones((h, w), dtype=np.float32)
    alpha[bg_mask] = 0.0
    near_bg = cv2.dilate(bg_mask.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    edge_band = near_bg & (~bg_mask) & (dist < hi)
    if edge_band.any():
        t = np.clip((dist[edge_band] - lo) / float(max(hi - lo, 1e-3)), 0.0, 1.0)
        alpha[edge_band] = t * t * (3.0 - 2.0 * t)

    alpha = _strip_specks(alpha, h, w, min_area=min_area)
    # Remove isolated faint paper-grain specks not adjacent to solid foreground
    solid = (alpha > 0.5).astype(np.uint8)
    near_solid = cv2.dilate(solid, np.ones((5, 5), np.uint8)) > 0
    alpha[~near_solid] = 0.0

    # Despill paper color along the 1-2px silhouette edge
    edge = (alpha > 0.0) & (alpha < 0.98)
    a3 = np.maximum(alpha, 0.1)[..., None]
    unmixed = (c - (1.0 - a3) * paper_rgb) / a3
    out = c.copy()
    out[edge] = np.clip(unmixed[edge], 0, 255)

    rgba = np.dstack([np.clip(out, 0, 255), alpha * 255.0]).astype(np.uint8)
    rgba[alpha <= 0.0, :3] = 0

    if crop:
        rgba = _crop_rgba(rgba, alpha, h, w, pad=pad)
    return rgba


def slice_sheet(rgb, frames=4, **kw):
    """Slice a horizontal strip into `frames` equal-size RGBA cutouts (shared baseline, centered)."""
    full = key_magenta(rgb, crop=False, **kw)
    a = full[..., 3] > 127
    cols = a.any(axis=0)
    runs, start = [], None
    for x, v in enumerate(cols):
        if v and start is None:
            start = x
        elif not v and start is not None:
            runs.append([start, x]); start = None
    if start is not None:
        runs.append([start, len(cols)])
    # merge the smallest gaps until `frames` runs remain
    while len(runs) > frames:
        gaps = [runs[i + 1][0] - runs[i][1] for i in range(len(runs) - 1)]
        i = int(np.argmin(gaps))
        runs[i] = [runs[i][0], runs[i + 1][1]]
        del runs[i + 1]
    if len(runs) != frames:
        raise ValueError(f"found {len(runs)} sprite groups, expected {frames}: widen the #FF00FF gaps")
    rows = np.where(a.any(axis=1))[0]
    y0, y1 = rows.min(), rows.max() + 1  # shared vertical extent keeps the ground line steady
    cw = max(r[1] - r[0] for r in runs) + 2
    out = []
    for x0, x1 in runs:
        cell = np.zeros((y1 - y0, cw, 4), np.uint8)
        piece = full[y0:y1, x0:x1]
        ox = (cw - (x1 - x0)) // 2
        cell[:, ox:ox + (x1 - x0)] = piece
        out.append(cell)
    return out


def leak_report(rgb, **kw):
    """How much magenta survives in the keyed result? Run on the narrator before batch rendering."""
    rgba = key_magenta(rgb, crop=False, **kw)
    a = rgba[..., 3].astype(np.float32) / 255
    sc = magenta_score(rgba[..., :3]).astype(np.float32)
    solid = a > 0.9
    edge = (a > 0.05) & (a <= 0.9)
    leak_solid = float(((sc > 25) & solid).sum() / max(solid.sum(), 1))
    leak_edge = float(((sc > 25) & edge).sum() / max(edge.sum(), 1))
    return {"solid_leak_pct": round(100 * leak_solid, 3), "edge_leak_pct": round(100 * leak_edge, 3),
            "pass": leak_solid < 0.002 and leak_edge < 0.05}


def is_paper_border(rgb):
    """Detect whether an opaque sprite border is warm paper (True) vs magenta chroma (False)."""
    border = np.vstack([rgb[0, :], rgb[-1, :], rgb[:, 0], rgb[:, -1]])
    if float(np.median(magenta_score(border))) > 60.0:
        return False
    return float(np.median(border.mean(axis=1))) >= 180.0


def read_unchanged(path):
    if not os.path.exists(path):
        raise FileNotFoundError(path)
    buf = np.fromfile(path, dtype=np.uint8)
    im = cv2.imdecode(buf, cv2.IMREAD_UNCHANGED)
    if im is None:
        raise FileNotFoundError(path)
    return im


def read_rgb(path):
    im = read_unchanged(path)
    if im.ndim == 2:
        return cv2.cvtColor(im, cv2.COLOR_GRAY2RGB)
    return cv2.cvtColor(im[..., :3], cv2.COLOR_BGR2RGB)


def write_rgba(path, rgba):
    parent = os.path.dirname(os.path.abspath(path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    ok, buf = cv2.imencode(".png", cv2.cvtColor(rgba, cv2.COLOR_RGBA2BGRA))
    if not ok:
        raise RuntimeError(f"Failed to encode PNG: {path}")
    buf.tofile(path)


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    k = sp.add_parser("key"); k.add_argument("src"); k.add_argument("dst")
    kp = sp.add_parser("key-paper"); kp.add_argument("src"); kp.add_argument("dst")
    s = sp.add_parser("slice"); s.add_argument("src"); s.add_argument("outdir"); s.add_argument("--frames", type=int, default=4)
    c = sp.add_parser("check"); c.add_argument("src")
    a = ap.parse_args()
    rgb = read_rgb(a.src)
    if a.cmd == "key":
        write_rgba(a.dst, key_magenta(rgb))
    elif a.cmd == "key-paper":
        write_rgba(a.dst, key_paper(rgb))
    elif a.cmd == "slice":
        os.makedirs(a.outdir, exist_ok=True)
        for i, f in enumerate(slice_sheet(rgb, a.frames)):
            write_rgba(os.path.join(a.outdir, f"frame_{i}.png"), f)
    else:
        r = leak_report(rgb)
        print(json.dumps(r, indent=2))
        sys.exit(0 if r["pass"] else 1)


if __name__ == "__main__":
    main()
`

---

## .agents/skills/animator\scripts\index_narrator.py

`python
#!/usr/bin/env python3
"""
index_narrator.py - Key and index Sep 30 - 13_12 strictly as the Narrator Pose Library (global_assets/narrator_poses/).

Scans --src (default: "Sep 30 - 13_12"), keys warm cream paper backgrounds via
chroma.key_paper(clean_floor_shadow=True), saves transparent RGBA PNGs into
global_assets/narrator_poses/keyed/, tags every entry with role="narrator",
mouthless=false (baked-in drawn expressions), hoodie_color, emotion, action,
has_baked_shadow, and facing="unverified" (unless explicit in filename), and writes
global_assets/narrator_poses/manifest.json.

Usage:
  python .agents/skills/animator/scripts/index_narrator.py
  python .agents/skills/animator/scripts/index_narrator.py --src "E:\\google vids\\Sep 30 - 13_12" --out global_assets/narrator_poses
"""
import argparse
import collections
import json
import os
import re
import sys

import cv2
import numpy as np

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from chroma import key_paper, read_rgb, read_unchanged, write_rgba

COLOR_ALIAS = {
    "teal": "teal",
    "turquoise": "teal",
    "cyan": "cyan",
    "blue": "blue",
    "royal_blue": "blue",
    "red": "red",
    "scarlet": "red",
    "crimson": "red",
    "vermilion": "red",
    "maroon": "maroon",
    "burgundy": "maroon",
    "amber": "amber",
    "orange": "amber",
    "peach": "amber",
    "terracotta": "amber",
    "golden": "amber",
    "yellow": "yellow",
    "olive": "olive",
    "green": "olive",
    "neon": "olive",
    "purple": "purple",
    "magenta": "purple",
    "pink": "purple",
    "dark": "dark",
}

EMOTION_KEYWORDS = [
    ("annoyed", ("annoyed", "rolling_eyes", "tapping_foot", "frustration", "inflating")),
    ("bored", ("bored", "sighing", "yawning", "sleeping", "waiting", "leaning_forward_bored")),
    ("nervous", ("nervous", "nervously", "sweating", "biting_nails", "hesitating", "fidgeting", "guilty", "shivering", "hyperventilating", "paranoid")),
    ("angry", ("angry", "rage", "fury", "furiously", "glaring", "growling", "snarling", "stomping", "clenching", "roaring", "punching", "kicking", "burning", "meltdown", "tearing")),
    ("shocked", ("shocked", "shock", "surprise", "gasping", "disbelief", "wide_eyes", "spooked", "head_exploding", "spitting_out_drink", "screaming", "terrified", "fright", "panic", "panicked", "dread")),
    ("happy", ("happy", "smiling", "grin", "joyful", "celebrating", "laughing", "chuckling", "clapping", "excitement", "thumbs_up", "merrily", "skipping", "bouncing", "fist_pump", "chef_kiss", "lovesick", "adoringly")),
    ("thinking", ("thinking", "deliberating", "debating", "observing", "reading", "counting", "adjusting_glasses", "plotting", "planning", "lightbulb", "magnifying", "writing", "squinting", "asking")),
    ("sad", ("crying", "slumped", "despair", "melting", "exhaust", "sinking", "defeated", "bandaged", "rain", "soul_leaving", "hanging_upside")),
    ("crouching", ("crouching", "squatting", "ducking", "crawling", "sneaking", "curled")),
    ("hunched", ("hunched", "slouching", "peeking", "hiding")),
    ("confident", ("smirking", "flexing", "hero_pose", "keynote", "lecturing", "saluting", "struts", "sunglasses", "waving", "finger_gun", "nodding", "explaining", "giving_advice", "casual_recap")),
    ("action", ("running", "sprinting", "walking", "marching", "jogging", "leaping", "jumping", "diving", "blocking", "dodging", "charging", "backflip", "cartwheel", "vaulting", "skidding", "sliding")),
]

ACTION_PATTERNS = [
    "tapping_foot", "biting_nails", "biting", "sweating", "blocking", "pointing", "walking",
    "running", "sprinting", "jogging", "marching", "power_walking", "sneaking", "pacing",
    "standing", "sitting", "crouching", "squatting", "ducking", "crawling", "hunched", "slumped",
    "leaning", "jumping", "leaping", "diving", "dodging", "charging", "punching", "kicking",
    "slashing", "catching", "throwing", "tossing", "holding", "reading", "writing", "typing",
    "sipping", "drinking", "eating", "laughing", "crying", "screaming", "roaring", "snarling",
    "growling", "smiling", "smirking", "glaring", "squinting", "staring", "peeking", "waving",
    "shrugging", "nodding", "shaking_head", "clapping", "flexing", "facepalm", "whispering",
    "explaining", "lecturing", "debating", "deliberating", "counting", "calling_out",
    "announcing", "asking", "confessing", "celebrating", "falling", "tripping", "skidding",
    "sliding", "spinning", "swaying", "bouncing", "saluting", "waiting",
]


def slugify(stem):
    s = stem.lower().replace("…", "")
    s = re.sub(r"[^a-z0-9]+", "_", s).strip("_")
    return s


def parse_filename(fname):
    stem = os.path.splitext(fname)[0]
    m_hash = re.search(r"_([0-9a-f]{6,10})$", stem.lower())
    short_hash = m_hash.group(1) if m_hash else ""
    base_no_hash = stem[:m_hash.start()] if m_hash else stem
    clean_slug = slugify(base_no_hash)
    low = base_no_hash.lower().replace("…", "_")

    fn_color = None
    m_col = re.search(r"(?:in|wearing)_([a-z_]+?)_ho", low)
    if m_col:
        raw_c = m_col.group(1)
        for k, v in COLOR_ALIAS.items():
            if k in raw_c:
                fn_color = v
                break

    emotion = "neutral"
    for emo, kws in EMOTION_KEYWORDS:
        if any(kw in low for kw in kws):
            emotion = emo
            break

    action = "posing"
    low_sp = low.replace("_", " ")
    for act in ACTION_PATTERNS:
        if re.search(rf"\b{re.escape(act.replace('_', ' '))}\b", low_sp):
            action = act
            break
    if action == "posing":
        trimmed = re.sub(r"^(?:annoyed|bored|crouching|hunched|nervous|slumped|terrified)?_?stickman_(?:character_)?", "", low)
        trimmed = re.sub(r"_(?:in|wearing)_[a-z_]*hoodie.*$", "", trimmed)
        trimmed = re.sub(r"_illustration.*$", "", trimmed).strip("_")
        if trimmed:
            action = "_".join(trimmed.split("_")[:3])

    return clean_slug, short_hash, fn_color, emotion, action


def classify_hoodie_hsv(rgba):
    """Classify dominant interior hoodie chroma from torso region [0.28..0.68] Y, [0.20..0.80] X."""
    h, w = rgba.shape[:2]
    torso = rgba[int(h * 0.28):int(h * 0.68), int(w * 0.20):int(w * 0.80)]
    opaque = torso[..., 3] > 200
    if not opaque.any():
        return "dark"
    pts = torso[..., :3][opaque]
    hsv = cv2.cvtColor(pts.reshape(-1, 1, 3), cv2.COLOR_RGB2HSV).reshape(-1, 3)
    H, S, V = hsv[:, 0], hsv[:, 1], hsv[:, 2]
    colored = (S >= 40) & (V >= 45)
    if colored.sum() < max(40, int(0.08 * len(pts))):
        return "dark"
    mh = float(np.median(H[colored]))
    ms = float(np.median(S[colored]))
    mv = float(np.median(V[colored]))

    if ms < 42 or mv < 68:
        return "dark"
    if mh <= 10 or mh >= 172:
        return "maroon" if mv < 102 else "red"
    if 10 < mh <= 20:
        return "amber"
    if 20 < mh <= 33:
        return "yellow" if mv >= 170 else "olive"
    if 33 < mh <= 80:
        return "olive"
    if 80 < mh <= 95:
        return "teal"
    if 95 < mh <= 103:
        return "cyan" if mv >= 175 else "teal"
    if 103 < mh <= 128:
        return "blue"
    if 128 < mh <= 160:
        return "purple"
    return "maroon"


def measure_anchor(rgba):
    """Measure tight feet anchor [ax, 0.99] from bottom 8% of keyed alpha mask."""
    h, w = rgba.shape[:2]
    y0 = max(0, int(h * 0.92))
    mask = rgba[y0:, :, 3] > 127
    if not mask.any():
        mask = rgba[..., 3] > 127
    if not mask.any():
        return [0.5, 0.99]
    xs = np.where(mask)[1]
    ax = float(np.median(xs)) / max(w, 1)
    ax = min(0.88, max(0.12, ax))
    return [round(ax, 3), 0.99]


def detect_baked_shadow(rgba):
    """Check whether residual soft grey floor-shadow pixels remain in bottom 8% of the keyed sprite."""
    h, _ = rgba.shape[:2]
    y0 = max(0, int(h * 0.92))
    bot = rgba[y0:]
    a = (bot[..., 3] > 20) & (bot[..., 3] < 180)
    if int(a.sum()) < 250:
        return False
    pts = bot[..., :3][a].astype(np.int16)
    chroma_span = pts.max(axis=1) - pts.min(axis=1)
    bright = pts.max(axis=1)
    grey = (chroma_span <= 28) & (bright >= 115) & (bright <= 235)
    return int(grey.sum()) >= 250 and (float(grey.sum()) / max(bot.shape[0] * bot.shape[1], 1)) >= 0.015


def parse_explicit_facing(fname_low):
    """Do NOT guess facing from alpha masks; return 'unverified' unless explicitly named in filename."""
    if any(k in fname_low for k in ("facing_left", "left_profile")):
        return "left"
    if any(k in fname_low for k in ("facing_right", "right_profile")):
        return "right"
    if any(k in fname_low for k in ("at_camera", "at_viewer", "taunting_viewer", "looking_through_viewer", "facing_front")):
        return "front"
    return "unverified"


def main():
    ap = argparse.ArgumentParser(description="Key and index Sep 30 - 13_12 strictly as the Narrator Pose Library.")
    ap.add_argument("--src", default="Sep 30 - 13_12", help="Source directory of raw narrator pose PNGs")
    ap.add_argument("--out", default=os.path.join("global_assets", "narrator_poses"), help="Output directory for manifest.json & keyed/")
    ap.add_argument("--skip-existing", action="store_true", help="Skip re-keying if keyed PNG already exists")
    args = ap.parse_args()

    if not os.path.isdir(args.src):
        sys.exit(f"Source directory not found: {args.src}")

    keyed_dir = os.path.join(args.out, "keyed")
    os.makedirs(keyed_dir, exist_ok=True)

    files = sorted(f for f in os.listdir(args.src) if f.lower().endswith(".png"))
    if not files:
        sys.exit(f"No PNG files found in {args.src}")

    used_ids = {}
    entries = []
    for fname in files:
        src_abs = os.path.join(args.src, fname)
        clean_slug, short_hash, fn_color, emotion, action = parse_filename(fname)
        sid = clean_slug
        if sid in used_ids:
            used_ids[sid] += 1
            sid = f"{clean_slug}_{short_hash or used_ids[sid]}"
        else:
            used_ids[sid] = 1

        keyed_rel = os.path.join(args.out, "keyed", f"{sid}.png").replace("\\", "/")
        keyed_abs = os.path.join(keyed_dir, f"{sid}.png")

        if args.skip_existing and os.path.exists(keyed_abs):
            im = read_unchanged(keyed_abs)
            rgba = cv2.cvtColor(im, cv2.COLOR_BGRA2RGBA)
        else:
            rgb = read_rgb(src_abs)
            rgba = key_paper(rgb, clean_floor_shadow=True)
            write_rgba(keyed_abs, rgba)

        hoodie_color = fn_color or classify_hoodie_hsv(rgba)
        anchor = measure_anchor(rgba)
        facing = parse_explicit_facing(fname.lower())
        has_baked_shadow = detect_baked_shadow(rgba)

        src_rel = os.path.relpath(src_abs, os.getcwd()).replace("\\", "/")
        if src_rel.startswith(".."):
            src_rel = src_abs.replace("\\", "/")

        entries.append({
            "id": sid,
            "role": "narrator",
            "mouthless": False,
            "src_path": src_rel,
            "keyed_path": keyed_rel,
            "emotion": emotion,
            "action": action,
            "hoodie_color": hoodie_color,
            "has_baked_shadow": has_baked_shadow,
            "anchor": anchor,
            "facing": facing,
            "world_h": 0.38,
            "size": [int(rgba.shape[1]), int(rgba.shape[0])],
        })

    manifest = {
        "source_dir": args.src.replace("\\", "/"),
        "role": "narrator",
        "count": len(entries),
        "by_hoodie_color": dict(sorted(collections.Counter(e["hoodie_color"] for e in entries).items())),
        "by_emotion": dict(sorted(collections.Counter(e["emotion"] for e in entries).items())),
        "poses": entries,
    }

    manifest_path = os.path.join(args.out, "manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as mf:
        json.dump(manifest, mf, indent=2)

    baked_cnt = sum(1 for e in entries if e["has_baked_shadow"])
    print(f"Indexed {len(entries)} narrator poses -> {manifest_path} (role=narrator, mouthless=false, baked_shadow={baked_cnt})")
    print("\n--- Narrator Poses by hoodie_color (Retention Palette) ---")
    by_col = collections.defaultdict(list)
    for e in entries:
        by_col[e["hoodie_color"]].append(e)
    for col in sorted(by_col, key=lambda k: -len(by_col[k])):
        emos = collections.Counter(x["emotion"] for x in by_col[col])
        top_emo = ", ".join(f"{ek}:{ev}" for ek, ev in emos.most_common(5))
        print(f"  {col:10s} : {len(by_col[col]):3d}  ({top_emo})")

    print("\n--- Narrator Poses by emotion ---")
    by_emo = collections.Counter(e["emotion"] for e in entries)
    for emo, cnt in by_emo.most_common():
        print(f"  {emo:12s} : {cnt:3d}")


if __name__ == "__main__":
    main()
`

---

## .agents/skills/animator\scripts\index_stickmen.py

`python
#!/usr/bin/env python3
"""
index_stickmen.py - Deprecated wrapper; Sep 30 - 13_12 is now strictly the Narrator Pose Library.
Delegates directly to index_narrator.py -> global_assets/narrator_poses/.
"""
import os
import sys

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from index_narrator import main

if __name__ == "__main__":
    main()
`

---

## .agents/skills/animator\scripts\qa_sheets.py

`python
#!/usr/bin/env python3
"""qa_sheets.py - Generate 6-frame contact sheet + onion-skin trail, or 4x3 --batch mega-contact-sheets."""
import argparse
import json
import os
import re
import cv2
import numpy as np

ONION_CLASSES = {"PATH_MOVE", "STEP_WALK", "DISINTEGRATE"}


def _read_frames(video_path, n_grid=6, n_onion=12, make_onion=True, fracs=None):
    cap = cv2.VideoCapture(video_path)
    try:
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        if total < 2:
            raise ValueError(f"Video too short for QA sheets ({total} frames): {video_path}")

        def read_at(idx):
            target = max(0, min(idx, total - 1))
            cap.set(cv2.CAP_PROP_POS_FRAMES, target)
            ok, frame = cap.read()
            while not ok and target > 0:
                target -= 1
                cap.set(cv2.CAP_PROP_POS_FRAMES, target)
                ok, frame = cap.read()
            if not ok or frame is None:
                raise RuntimeError(f"Failed to read frame {idx} from {video_path}")
            return frame

        if fracs is not None:
            idxs = [int(round(f * (total - 1))) for f in fracs]
        else:
            idxs = np.linspace(0, total - 1, n_grid, dtype=int)
        tiles = []
        for i in idxs:
            f = read_at(int(i)).copy()
            tiles.append((int(i), int(i) / fps, f))

        onion = None
        if make_onion:
            o_idxs = np.linspace(0, total - 1, n_onion, dtype=int)
            acc = None
            for i in o_idxs:
                f = read_at(int(i)).astype(np.float32)
                acc = f if acc is None else (acc + f)
            onion = np.clip(acc / len(o_idxs), 0, 255).astype(np.uint8)
        return tiles, onion
    finally:
        cap.release()


def _stamp_label(img, label):
    cv2.putText(img, label, (12, 32), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 4, cv2.LINE_AA)
    cv2.putText(img, label, (12, 32), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2, cv2.LINE_AA)
    return img


def build_qa_images(video_path, out_prefix, n_grid=6, n_onion=12, make_onion=True):
    """Read a preview MP4 and emit <out_prefix>_contact.png (and optionally <out_prefix>_onion.png)."""
    out_dir = os.path.dirname(out_prefix)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    raw_tiles, onion = _read_frames(video_path, n_grid=n_grid, n_onion=n_onion, make_onion=make_onion)
    tiles = [_stamp_label(f, f"t={ts:.2f}s (f{idx})") for idx, ts, f in raw_tiles]
    row1 = np.hstack(tiles[:3])
    row2 = np.hstack(tiles[3:6])
    cv2.imwrite(f"{out_prefix}_contact.png", np.vstack([row1, row2]))
    if onion is not None:
        cv2.imwrite(f"{out_prefix}_onion.png", onion)


def _scene_id_from_path(path, fallback_idx):
    m = re.search(r"(s\d+[a-z]?)", os.path.basename(path), re.I)
    return m.group(1) if m else f"s{fallback_idx:02d}"


def build_batch_qa(videos, out_prefix, blueprint_path=None):
    """Stitch up to 4 scenes onto a 4x3 mega-contact-sheet PNG (start/mid/end per scene) + selective onions."""
    if not videos:
        raise ValueError("No preview videos provided for --batch")

    onion_scenes = set()
    if blueprint_path and os.path.exists(blueprint_path):
        with open(blueprint_path, "r", encoding="utf-8") as bf:
            bp = json.load(bf)
        for s in bp.get("scenes", []):
            if any(a.get("class") in ONION_CLASSES for a in s.get("actors", [])):
                onion_scenes.add(s["id"].lower())

    out_dir = os.path.dirname(out_prefix)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    # Chunk into groups of 4 scenes -> 4x3 sheets
    chunks = [videos[i:i + 4] for i in range(0, len(videos), 4)]
    created = []
    for c_idx, chunk in enumerate(chunks):
        rows = []
        base_h, base_w = None, None
        for v_idx, vp in enumerate(chunk):
            sid = _scene_id_from_path(vp, c_idx * 4 + v_idx + 1)
            need_onion = (sid.lower() in onion_scenes) if blueprint_path else False
            raw_tiles, onion = _read_frames(vp, n_grid=3, n_onion=12, make_onion=need_onion, fracs=(0.12, 0.50, 0.88))
            row_imgs = []
            for _, ts, f in raw_tiles:
                if base_h is None:
                    base_h, base_w = f.shape[:2]
                elif f.shape[:2] != (base_h, base_w):
                    f = cv2.resize(f, (base_w, base_h), interpolation=cv2.INTER_AREA)
                row_imgs.append(_stamp_label(f, f"{sid} t={ts:.2f}s"))
            rows.append(np.hstack(row_imgs))
            if onion is not None:
                onion_path = os.path.join(out_dir or ".", f"qa_{sid}_onion.png")
                cv2.imwrite(onion_path, onion)
                created.append(onion_path)

        # Pad to 4 rows with warm paper border if < 4 scenes? Or stack actual rows (1..4 x 3)
        sheet = np.vstack(rows)
        if len(chunks) == 1:
            contact_path = f"{out_prefix}_contact.png" if not out_prefix.endswith(".png") else out_prefix
        else:
            stem = out_prefix[:-4] if out_prefix.endswith(".png") else out_prefix
            contact_path = f"{stem}_b{c_idx + 1:02d}_contact.png"
        cv2.imwrite(contact_path, sheet)
        created.append(contact_path)
    return created


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Generate QA contact sheet (+ optional onion-skin trail) or 4x3 --batch sheets.")
    ap.add_argument("videos", nargs="+", help="one preview MP4 (single mode) or up to 4+ MP4s (--batch mode)")
    ap.add_argument("--out-prefix", default="qa", help="output prefix for _contact.png / _onion.png")
    ap.add_argument("--batch", action="store_true", help="stitch up to 4 scenes per 4x3 mega-contact-sheet PNG (start/mid/end)")
    ap.add_argument("--blueprint", help="optional animation_blueprint.json to emit _onion.png ONLY for PATH_MOVE/STEP_WALK/DISINTEGRATE")
    ap.add_argument("--skip-onion", action="store_true", help="skip _onion.png in single-scene mode")
    a = ap.parse_args()

    if a.batch or len(a.videos) > 1:
        outs = build_batch_qa(a.videos, a.out_prefix, blueprint_path=a.blueprint)
        for p in outs:
            print(f"QA sheet -> {p}")
    else:
        build_qa_images(a.videos[0], a.out_prefix, make_onion=not a.skip_onion)
        print(f"QA sheet -> {a.out_prefix}_contact.png")
`

---

## .agents/skills/animator\scripts\render.py

`python
#!/usr/bin/env python3
"""
render.py - 2.5D programmatic video renderer for the Honey Badger Stickman pipeline.

Reads animation_blueprint.json, validates it via validate_blueprint.lint(), keys #FF00FF
sprites (including Google Flow PNG/JPG exports), composites Layer 0 / Layer 1 / Layer 2 +
Honey Badger + Rhubarb Lip Sync + PIL kinetic stamps + transitions, pipes raw RGB frames
directly to FFmpeg (zero temp PNGs), and exports frame-snapped events.json for audio-designer.

Usage:
  # Full production render + audio events export:
  python render.py animation_blueprint.json --assets-dir assets --out silent.mp4 --events events.json

  # Fast single-scene half-res preview:
  python render.py animation_blueprint.json --assets-dir assets --scene s01 --scale 0.5 --out preview_s01.mp4

Needs: opencv-python, numpy, pillow, ffmpeg on PATH.
"""
import argparse
import json
import math
import os
import subprocess
import sys
import zlib

import cv2
import numpy as np

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from animlib import (
    LAYER_FACTOR,
    TRANSITIONS,
    blink_times,
    cam_at,
    cam_state,
    chunk_params,
    contrast,
    derive_events,
    draw_bars,
    draw_disint,
    draw_glow,
    draw_puff,
    draw_rain,
    draw_shadow,
    draw_trail,
    eval_actor,
    hex2rgb,
    iter_subtitles,
    load_mouth_cues,
    mouth_at,
    normalize_camera,
    premult,
    render_text,
    sample_plate,
    scene_windows,
    stamp_pose,
    subtitle_pose,
    world_to_screen,
    xform,
)
from chroma import is_paper_border, key_magenta, key_paper, magenta_score, read_rgb, read_unchanged, slice_sheet
from validate_blueprint import lint


def load_rgba_sprite(full_path, key_mode="auto", crop=True):
    """Load a PNG/JPG/WEBP sprite as straight RGBA uint8 (auto-detecting alpha, paper, or #FF00FF)."""
    if not os.path.exists(full_path):
        raise FileNotFoundError(full_path)
    if key_mode == "paper":
        return key_paper(read_rgb(full_path), crop=crop)
    if key_mode == "force":
        return key_magenta(read_rgb(full_path), crop=crop)
    im = read_unchanged(full_path)
    if im.ndim == 3 and im.shape[2] == 4 and (im[:, :, 3] < 250).any():
        return cv2.cvtColor(im, cv2.COLOR_BGRA2RGBA)
    rgb = cv2.cvtColor(im[..., :3], cv2.COLOR_BGR2RGB) if im.ndim == 3 else cv2.cvtColor(im, cv2.COLOR_GRAY2RGB)
    if is_paper_border(rgb):
        return key_paper(rgb, crop=crop)
    return key_magenta(rgb, crop=crop)


def load_plate_mid(full_path, has_sky):
    """Load Layer 1 plate; when Layer 0 sky exists, preserve alpha or key #FF00FF sky cutouts without cropping."""
    if not has_sky:
        return read_rgb(full_path)
    im = read_unchanged(full_path)
    if im is not None and im.ndim == 3 and im.shape[2] == 4 and (im[:, :, 3] < 250).any():
        rgba = cv2.cvtColor(im, cv2.COLOR_BGRA2RGBA)
        return premult(rgba)
    rgb = read_rgb(full_path)
    if (magenta_score(rgb) > 40).any():
        return premult(key_magenta(rgb, crop=False))
    alpha = np.full(rgb.shape[:2] + (1,), 255, dtype=np.uint8)
    return premult(np.concatenate([rgb, alpha], axis=-1))


def load_assets(bp, assets_dir, font_path, render_h=None):
    """Preload and premultiply all plates, sprites, 4-frame sheets, Rhubarb mouths, and PIL stamps."""
    plates = {}
    for pid, pl in bp.get("assets", {}).get("plates", {}).items():
        base_path = os.path.join(assets_dir, pl["path"]) if assets_dir else pl["path"]
        sky_img = None
        if pl.get("sky_path"):
            sp = os.path.join(assets_dir, pl["sky_path"]) if assets_dir else pl["sky_path"]
            sky_img = read_rgb(sp)
        plates[pid] = {
            "meta": pl,
            "mid": load_plate_mid(base_path, sky_img is not None),
            "sky": sky_img,
        }

    sprites = {}
    for sid, sp in bp.get("assets", {}).get("sprites", {}).items():
        full_path = os.path.join(assets_dir, sp["path"]) if assets_dir else sp["path"]
        key_mode = sp.get("key", "auto")
        if sp.get("type") == "sheet4":
            rgb = read_rgb(full_path)
            raw_frames = slice_sheet(rgb, frames=4)
            frames = [premult(f) for f in raw_frames]
        else:
            rgba = load_rgba_sprite(full_path, key_mode=key_mode)
            frames = [premult(rgba)]
        sprites[sid] = {"meta": sp, "frames": frames}

    mouths = {}
    for mset, mapping in bp.get("assets", {}).get("mouths", {}).items():
        mouths[mset] = {}
        for code, rel_path in mapping.items():
            full_path = os.path.join(assets_dir, rel_path) if assets_dir else rel_path
            mouths[mset][code] = premult(load_rgba_sprite(full_path, key_mode="auto"))

    stamps = {}
    for s in bp.get("scenes", []):
        sid = s["id"]
        stamps[sid] = []
        stamp_h = render_h or bp["meta"]["size"][1]
        for idx, st in enumerate(s.get("stamps", [])):
            px = max(12, int(round(stamp_h * st.get("size_frac", 0.09))))
            chip = hex2rgb(st["chip"]) + (235,) if st.get("chip") else None
            img = render_text(
                st["text"],
                st.get("font") or font_path,
                px,
                color=st.get("color") or "#111111",
                accent_word=st.get("accent_word"),
                accent=st.get("accent") or "#C62828",
                chip=chip,
            )
            stamps[sid].append(img)

    return plates, sprites, mouths, stamps


def render_narrator(canvas, narr, local_t, global_t, cam2, sprites, mouths, cues, blinks, W, H):
    if not narr or not narr.get("present"):
        return
    pose_id = narr["pose"]
    for pc in sorted(narr.get("pose_changes", []), key=lambda x: x["at"]):
        if local_t >= pc["at"] and pc.get("pose"):
            pose_id = pc["pose"]

    # Deterministic blink swap (0.11s duration)
    blink_pose = narr.get("blink_pose")
    if blink_pose and blink_pose in sprites:
        for bt in blinks:
            if 0.0 <= global_t - bt <= 0.11:
                pose_id = blink_pose
                break

    sp_entry = sprites[pose_id]
    sp_meta = sp_entry["meta"]
    spr_img = sp_entry["frames"][0]
    sh, sw = spr_img.shape[:2]

    px_scale = H / 720.0
    breath_y = 3.0 * px_scale * math.sin(2 * math.pi * 0.45 * global_t)
    tilt_deg = 1.6 * math.sin(2 * math.pi * 0.28 * global_t)

    wx = narr.get("wx", 0.22)
    wy = narr.get("wy", 0.96)
    n_scale = narr.get("scale", 1.0)
    flip = bool(narr.get("flip", False))

    if narr.get("screen_locked", False):
        bx, by = wx * W, wy * H
        z_eff = 1.0
    else:
        bx, by = world_to_screen(wx, wy, cam2, W, H)
        z_eff = cam2[0]

    th = sp_meta["world_h"] * n_scale * z_eff * H
    tw = th * (sw / max(sh, 1))
    anchor = narr.get("anchor") or sp_meta.get("anchor") or [0.5, 1.0]

    # Contact shadow stays grounded under feet while body breathes (skip if pose has baked shadow)
    if not sp_meta.get("has_baked_shadow"):
        draw_shadow(canvas, bx, by, tw * 0.32, max(2, th * 0.04), 0.28)

    # Optional mad aura behind narrator
    mood_fx = narr.get("mood_fx")
    if mood_fx and mood_fx in sprites:
        fx_img = sprites[mood_fx]["frames"][0]
        fh, fw = fx_img.shape[:2]
        f_th = th * 1.18
        f_tw = f_th * (fw / max(fh, 1))
        pulse = 1.0 + 0.04 * math.sin(2 * math.pi * 6.0 * global_t)
        f_out, fax, fay = xform(fx_img, f_tw * pulse, f_th * pulse, [0.5, 0.95], angle=-tilt_deg * 0.5)
        from animlib import blit
        blit(canvas, f_out, bx - fax, by + breath_y - fay, alpha=0.92)

    body_out, bax, bay = xform(spr_img, tw, th, anchor, angle=tilt_deg, flip=flip)
    from animlib import blit
    blit(canvas, body_out, bx - bax, by + breath_y - bay, alpha=1.0)

    # Rhubarb Lip Sync mouth overlay ONLY when active pose explicitly has mouthless=true AND head anchor
    mset_name = narr.get("mouth_set")
    head = sp_meta.get("head")
    if sp_meta.get("mouthless") is True and mset_name and mset_name in mouths and head:
        phoneme = mouth_at(cues, global_t)
        m_dict = mouths[mset_name]
        m_img = m_dict.get(phoneme)
        if m_img is None:
            m_img = m_dict.get("X")
        if m_img is not None:
            mh, mw = m_img.shape[:2]
            hx = (1.0 - head["x"]) if flip else head["x"]
            hy = head["y"]
            # Offset from body anchor in scaled sprite coordinates, rotated by tilt_deg
            dx = (hx - anchor[0]) * tw
            dy = (hy - anchor[1]) * th
            rad = math.radians(tilt_deg)
            rx = dx * math.cos(rad) - dy * math.sin(rad)
            ry = dx * math.sin(rad) + dy * math.cos(rad)

            target_mw = head.get("w", 0.22) * tw
            target_mh = target_mw * (mh / max(mw, 1))
            m_out, max_x, max_y = xform(m_img, target_mw, target_mh, [0.5, 0.5], angle=tilt_deg, flip=flip)
            blit(canvas, m_out, bx + rx - max_x, by + breath_y + ry - max_y, alpha=1.0)


def resolve_disint_sprites(bp):
    """Map (scene_id, actor_id) -> inherited sprite_id for DISINTEGRATE actors that omit sprite."""
    formed = {}
    resolved = {}
    for s in bp.get("scenes", []):
        smap = {}
        for a in s.get("actors", []):
            cls = a.get("class")
            if cls in ("FORMATION_ENTER", "FORMATION_DROP", "PROP_REACT") and a.get("sprite"):
                formed[a["id"]] = a["sprite"]
            elif cls == "POSE_SEQUENCE":
                psname = a.get("sprite") or ((a.get("poses") or [{}])[0].get("sprite"))
                if psname:
                    formed.setdefault(a["id"], psname)
            elif cls == "STATIC_WORLD" and a.get("sprite"):
                formed.setdefault(a["id"], a["sprite"])
            elif cls == "DISINTEGRATE":
                sname = a.get("sprite") or formed.get(a["id"])
                if sname:
                    smap[a["id"]] = sname
        resolved[s["id"]] = smap
    return resolved


def has_active_legacy_stamp(scene, local_t):
    for st in scene.get("stamps", []):
        if stamp_pose(local_t - st["at"], st.get("hold", 1.4)) is not None:
            return True
    return False


def render_subtitles_on_frame(canvas, global_t, active_scenes, wins_by_id, subtitles, sub_cache, font_path, W, H):
    """Render unified word-synced subtitles[] (zero black box, halo stroke, inline highlight_words only)."""
    if not subtitles:
        return
    from animlib import blit

    active_subs = [
        (idx, sub) for idx, sub in enumerate(subtitles)
        if sub["start"] <= global_t <= sub["end"]
    ]
    if not active_subs:
        return

    # Scene mood accent & visual_mode from first active scene
    scene_mood = None
    vmode = "STAGE"
    if active_scenes:
        s0 = active_scenes[0][0]
        scene_mood = s0.get("mood_accent")
        vmode = s0.get("visual_mode", "STAGE")

    normal_frac = 0.032 if H > W else 0.038
    default_y = 0.78 if H > W else 0.88
    is_full_art = (vmode == "FULL_ART")

    for idx, sub in active_subs:
        dur = max(0.05, sub["end"] - sub["start"])
        pose = subtitle_pose(global_t - sub["start"], dur, style="normal")
        if pose is None:
            continue
        sc, alpha = pose

        words_list = sub.get("words") or []
        tokens = sub["text"].split()
        active_word_idx = None
        if words_list:
            for wi, w in enumerate(words_list):
                if w["start"] <= global_t <= w["end"]:
                    active_word_idx = wi
                    break
            if active_word_idx is None:
                for wi, w in enumerate(words_list):
                    if w["start"] <= global_t:
                        active_word_idx = wi
            if active_word_idx is None:
                active_word_idx = 0
        elif tokens:
            frac = max(0.0, min(0.999, (global_t - sub["start"]) / dur))
            active_word_idx = int(frac * len(tokens))

        cache_key = (idx, active_word_idx, is_full_art, scene_mood)
        if cache_key not in sub_cache:
            px = max(12, int(round(H * sub.get("size_frac", normal_frac))))
            sw_stroke = max(2, int(px * 0.10))
            if is_full_art:
                color = sub.get("color") or (255, 255, 255, 220)
                stroke_fill = (17, 17, 17, 220)
            else:
                color = sub.get("color") or (17, 17, 17, 220)
                stroke_fill = (244, 239, 230, 215)
            accent = sub.get("accent") or scene_mood or "#C62828"
            accent_norm = accent.upper() if isinstance(accent, str) else ""
            if accent_norm == "#D97706":
                active_color = (255, 255, 255, 255) if is_full_art else (17, 17, 17, 255)
                active_stroke_fill = (17, 17, 17, 235) if is_full_art else (244, 239, 230, 235)
            else:
                active_color = "#C89B3C"
                active_stroke_fill = (17, 17, 17, 235)
            sub_cache[cache_key] = render_text(
                sub["text"],
                sub.get("font") or font_path,
                px,
                color=color,
                accent_word=sub.get("accent_word"),
                accent=accent,
                active_color=active_color,
                active_stroke_fill=active_stroke_fill,
                highlight_stroke_fill=(244, 239, 230, 235),
                chip=None,
                active_idx=active_word_idx,
                highlight_words=sub.get("highlight_words"),
                stroke_fill=stroke_fill,
                stroke_width=sw_stroke,
                highlight_scale=1.10,
            )

        simg = sub_cache[cache_key]
        sh, sw = simg.shape[:2]
        out_img, ax, ay = xform(simg, sw * sc, sh * sc, [0.5, 0.5])
        cx, cy = sub.get("pos", [0.5, default_y])
        blit(canvas, out_img, cx * W - ax, cy * H - ay, alpha=alpha)


def render_scene_frame(
    scene, win, global_t, bp, plates, sprites, mouths, stamp_imgs, cues, blinks, grid_cache, resolved_disint, W, H
):
    from animlib import blit

    local_t = max(0.0, global_t - win["vstart"])
    dur = max(win["vend"] - win["vstart"], 1e-3)
    keys = normalize_camera(scene.get("camera"), dur)
    z, px, py = cam_at(keys, local_t)

    cam0 = cam_state(z, px, py, LAYER_FACTOR[0])
    cam1 = cam_state(z, px, py, LAYER_FACTOR[1])
    cam2 = cam_state(z, px, py, LAYER_FACTOR[2])

    plate_entry = plates[scene["plate"]]
    # Layer 0 (0.2x) + Layer 1 (1.0x)
    if plate_entry["sky"] is not None:
        canvas = sample_plate(plate_entry["sky"], cam0, W, H)
        mid_rgba = sample_plate(plate_entry["mid"], cam1, W, H)
        blit(canvas, mid_rgba, 0, 0, alpha=1.0)
    else:
        canvas = sample_plate(plate_entry["mid"], cam1, W, H)

    actors = scene.get("actors", [])
    actors_map = {a["id"]: a for a in actors}
    sprites_meta = {k: v["meta"] for k, v in sprites.items()}
    seed = bp["meta"].get("seed", 1)

    # Partition actors into Layer 1 (midground) and Layer 2 (foreground), sorted back-to-front by wy
    l1_actors = sorted([a for a in actors if a.get("layer", 1) == 1], key=lambda a: a.get("wy", 0.5))
    l2_actors = sorted([a for a in actors if a.get("layer", 1) == 2], key=lambda a: a.get("wy", 0.5))

    def draw_actor_list(alist, cam_layer):
        for a in alist:
            st = eval_actor(a, local_t, actors_map, sprites_meta, H, W=W)
            if not st["visible"]:
                continue
            sname = st.get("sprite_override") or a.get("sprite") or resolved_disint.get(scene["id"], {}).get(a["id"])
            if not sname or sname not in sprites:
                continue
            sp_entry = sprites[sname]
            sp_meta = sp_entry["meta"]
            frames = sp_entry["frames"]
            src = frames[st["frame"] % len(frames)]
            sh, sw = src.shape[:2]

            bx, by_ground = world_to_screen(st["wx"], st["wy"], cam_layer, W, H)
            th = sp_meta["world_h"] * st["scale"] * cam_layer[0] * H
            tw = th * (sw / max(sh, 1))
            by = by_ground + st["yoff"] + st.get("rise_frac", 0.0) * th
            is_center = (a["class"] == "ROTATE_CENTER") or bool(a.get("orient_to_path"))
            default_anchor = [0.5, 0.5] if is_center else [0.5, 1.0]
            anchor = st.get("anchor_override") or a.get("anchor") or sp_meta.get("anchor") or default_anchor

            img, ax, ay = xform(
                src, tw, th, anchor, angle=st["angle"], flip=st["flip"], sx=st["sx"], sy=st["sy"]
            )

            # Contact shadow under grounded sprites (omitted on rotating parts, oriented mid-air flows, baked shadows, and airborne/floating props)
            is_floating = bool(a.get("airborne")) or (st["wy"] < 0.42 and a["class"] not in ("FORMATION_ENTER", "FORMATION_DROP"))
            default_shadow = (
                (a["class"] != "ROTATE_CENTER")
                and not bool(a.get("orient_to_path"))
                and not bool(sp_meta.get("has_baked_shadow"))
                and not is_floating
            )
            if a.get("shadow", default_shadow) and st["disint"] is None:
                draw_shadow(
                    canvas,
                    bx,
                    by_ground,
                    tw * 0.34 * st["shadow_k"],
                    max(2, th * 0.045 * st["shadow_k"]),
                    0.28 * st["alpha"] * st["shadow_k"],
                )

            # Water / ice / marble reflection
            if a.get("reflect") and st["disint"] is None and not st.get("clip_ground"):
                refl = np.ascontiguousarray(img[::-1])
                blit(canvas, refl, bx - ax, by_ground - (img.shape[0] - ay), alpha=0.22 * st["alpha"])

            # Main sprite or disintegration chunks
            if st["disint"] is not None and st["disint"]["t_rel"] >= 0:
                key = (scene["id"], a["id"])
                if key not in grid_cache:
                    grid_cache[key] = chunk_params(a, seed)
                draw_disint(
                    canvas,
                    img,
                    ax,
                    ay,
                    bx,
                    by,
                    st["disint"]["t_rel"],
                    grid_cache[key],
                    H,
                    W,
                    style=st["disint"].get("style", "shatter_fall"),
                    fold_deg=st["disint"].get("fold_deg", 18.0),
                    seed=zlib.crc32(a["id"].encode()) + seed,
                )
            else:
                blit(
                    canvas,
                    img,
                    bx - ax,
                    by - ay,
                    alpha=st["alpha"],
                    clip_bottom_y=by_ground if st.get("clip_ground") else None,
                )

            # Landing dust puff for FORMATION_ENTER / FORMATION_DROP drop_in
            if st["land_t"] is not None:
                tau_puff = local_t - st["land_t"]
                if 0.0 <= tau_puff <= 0.55:
                    p_seed = zlib.crc32(a["id"].encode()) + seed
                    draw_puff(canvas, bx, by_ground, tau_puff / 0.55, size_px=max(14, tw * 0.22), seed=p_seed)

    draw_actor_list(l1_actors, cam1)
    draw_actor_list(l2_actors, cam2)

    # Honey Badger narrator on Layer 2
    render_narrator(canvas, scene.get("narrator"), local_t, global_t, cam2, sprites, mouths, cues, blinks, W, H)

    # Procedural FX
    for idx, f in enumerate(scene.get("fx", [])):
        if not (f.get("start", 0.0) <= local_t <= f.get("end", dur)):
            continue
        kind = f["kind"]
        if kind == "rain":
            draw_rain(canvas, global_t, f, seed=seed + idx)
        elif kind == "glow":
            gx, gy = world_to_screen(f.get("wx", 0.5), f.get("wy", 0.5), cam1, W, H)
            draw_glow(
                canvas,
                gx,
                gy,
                f.get("r_frac", 0.08) * H * cam1[0],
                hex2rgb(f.get("color", "#D97706")),
                f.get("alpha", 0.35),
            )
        elif kind == "puff":
            px_w, py_w = world_to_screen(f.get("wx", 0.5), f.get("wy", 0.5), cam1, W, H)
            u = (local_t - f.get("start", 0.0)) / max(f.get("end", dur) - f.get("start", 0.0), 1e-3)
            draw_puff(canvas, px_w, py_w, u, f.get("size_frac", 0.06) * H, seed=seed + idx)
        elif kind == "trail":
            t_cam = cam2 if (f.get("actor_id") and actors_map.get(f["actor_id"], {}).get("layer", 1) == 2) else cam1
            draw_trail(canvas, f, local_t, t_cam, actors_map, sprites_meta, W, H)

    # Growing bar charts
    for ch in scene.get("charts", []):
        draw_bars(canvas, ch, local_t)

    # PIL kinetic stamps
    for st, simg in zip(scene.get("stamps", []), stamp_imgs.get(scene["id"], [])):
        pose = stamp_pose(local_t - st["at"], st.get("hold", 1.4))
        if pose is None:
            continue
        sc, alpha = pose
        sh, sw = simg.shape[:2]
        out_img, ax, ay = xform(simg, sw * sc, sh * sc, [0.5, 0.5])
        cx, cy = st.get("pos", [0.5, 0.2])
        blit(canvas, out_img, cx * W - ax, cy * H - ay, alpha=alpha)

    return canvas


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("blueprint", help="path to animation_blueprint.json")
    ap.add_argument("--assets-dir", default="", help="base directory for relative asset paths")
    ap.add_argument("--out", default="silent.mp4", help="output video path")
    ap.add_argument("--events", help="optional path to write frame-snapped events.json for audio-designer")
    ap.add_argument("--scene", help="render only a single scene id (fast preview)")
    ap.add_argument("--scale", type=float, default=1.0, help="resolution multiplier (e.g. 0.5 for fast preview)")
    ap.add_argument("--font", default=None, help="TTF font path for PIL stamps/subtitles (overrides meta.font)")
    ap.add_argument("--force", action="store_true", help="render even if validate_blueprint reports errors")
    a = ap.parse_args()

    with open(a.blueprint, "r", encoding="utf-8") as f:
        bp = json.load(f)

    eff_font = a.font or bp.get("meta", {}).get("font") or "Inter-ExtraBold.ttf"
    errors, warnings, stats = lint(bp, a.assets_dir or None, font_path=eff_font)
    for w in warnings:
        print("WARN ", w)
    for e in errors:
        print("ERROR", e)
    print("STATS", json.dumps(stats))
    if errors and not a.force:
        sys.exit(f"Aborting render: {len(errors)} validation error(s). Fix them or pass --force.")

    meta = bp["meta"]
    fps = int(meta["fps"])
    base_w, base_h = meta["size"]
    W = max(16, int(round(base_w * a.scale)) // 2 * 2)
    H = max(16, int(round(base_h * a.scale)) // 2 * 2)

    plates, sprites, mouths, stamp_imgs = load_assets(bp, a.assets_dir, eff_font, render_h=H)
    rhubarb_path = meta.get("rhubarb_json")
    if rhubarb_path and not os.path.exists(rhubarb_path):
        bp_rel = os.path.join(os.path.dirname(os.path.abspath(a.blueprint)), rhubarb_path)
        if os.path.exists(bp_rel):
            rhubarb_path = bp_rel
        elif a.assets_dir:
            ad_rel = os.path.join(a.assets_dir, rhubarb_path)
            if os.path.exists(ad_rel):
                rhubarb_path = ad_rel
    cues = load_mouth_cues(rhubarb_path) if meta.get("lipsync") and rhubarb_path else None

    wins = scene_windows(bp)
    scenes = bp["scenes"]
    tail_s = float(meta.get("tail_s", 0.0)) if meta.get("format") in ("B", "C") else 0.0
    if wins and tail_s > 0:
        wins[-1]["trans_start"] += tail_s
        wins[-1]["vend"] += tail_s

    total_runtime = wins[-1]["vend"] if wins else float(meta["runtime_s"])
    blinks = blink_times(meta.get("seed", 1), total_runtime + 1.0)
    grid_cache = {}
    resolved_disint = resolve_disint_sprites(bp)
    subtitles = list(iter_subtitles(bp, wins))
    wins_by_id = {w["id"]: w for w in wins}
    sub_cache = {}
    sub_font = eff_font

    match_single = None
    if a.scene:
        match = [(s, w) for s, w in zip(scenes, wins) if s["id"] == a.scene]
        if not match:
            sys.exit(f"Scene '{a.scene}' not found in blueprint.")
        match_single = match[0]
        w_m = match_single[1]
        t_start = w_m["vstart"]
        t_end = w_m["trans_start"] if w_m["trans_start"] > w_m["vstart"] else w_m["vend"]
    else:
        t_start, t_end = 0.0, total_runtime

    n_frames = max(1, int(round((t_end - t_start) * fps)))
    log_path = os.path.splitext(a.out)[0] + "_ffmpeg.log"

    cmd = [
        "ffmpeg",
        "-y",
        "-hide_banner",
        "-f",
        "rawvideo",
        "-vcodec",
        "rawvideo",
        "-s",
        f"{W}x{H}",
        "-r",
        str(fps),
        "-pix_fmt",
        "rgb24",
        "-i",
        "pipe:0",
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        a.out,
    ]

    with open(log_path, "w", encoding="utf-8") as logf:
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=logf)
        try:
            for f_idx in range(n_frames):
                global_t = t_start + f_idx / fps
                # Find active scene(s); single-scene QA preview isolates match_single to avoid incoming/outgoing transition bleed
                if match_single is not None:
                    active = [match_single]
                else:
                    active = [
                        (s, w)
                        for s, w in zip(scenes, wins)
                        if w["vstart"] - 1e-6 <= global_t <= w["vend"] + 1e-6
                    ]
                    if not active:
                        active = [(scenes[-1], wins[-1])]

                if len(active) == 1:
                    s0, w0 = active[0]
                    frame = render_scene_frame(
                        s0, w0, global_t, bp, plates, sprites, mouths, stamp_imgs, cues, blinks, grid_cache, resolved_disint, W, H
                    )
                else:
                    # Overlapping transition window between outgoing (active[0]) and incoming (active[1])
                    (s_out, w_out), (s_in, w_in) = active[0], active[1]
                    u = (global_t - w_out["trans_start"]) / max(w_out["trans_dur"], 1e-6)
                    u = max(0.0, min(1.0, u))
                    img_a = render_scene_frame(
                        s_out, w_out, global_t, bp, plates, sprites, mouths, stamp_imgs, cues, blinks, grid_cache, resolved_disint, W, H
                    )
                    img_b = render_scene_frame(
                        s_in, w_in, global_t, bp, plates, sprites, mouths, stamp_imgs, cues, blinks, grid_cache, resolved_disint, W, H
                    )
                    tr_fn = TRANSITIONS.get(w_out["type"], TRANSITIONS["crossfade"])
                    frame = tr_fn(img_a, img_b, u)

                render_subtitles_on_frame(frame, global_t, active, wins_by_id, subtitles, sub_cache, sub_font, W, H)
                proc.stdin.write(frame.tobytes())
        finally:
            if proc.stdin:
                proc.stdin.close()
            rc = proc.wait()
            if rc != 0:
                sys.exit(f"FFmpeg failed with exit code {rc}. Check {log_path}")

    print(f"Rendered {n_frames} frames ({W}x{H} @ {fps}fps) -> {a.out}")

    if a.events:
        ev = derive_events(bp)
        with open(a.events, "w", encoding="utf-8") as ef:
            json.dump(ev, ef, indent=2)
        print(f"Exported {len(ev)} audio cues -> {a.events}")


if __name__ == "__main__":
    main()
`

---

## .agents/skills/animator\scripts\validate_blueprint.py

`python
#!/usr/bin/env python3
"""
validate_blueprint.py - the animator's guardrails, as code.

  python validate_blueprint.py animation_blueprint.json [--assets-dir DIR]

Exit code 1 if any ERROR. Warnings are reported but allowed (justify them in the report).
The renderer refuses to run on a blueprint with errors unless --force is given.
"""
import argparse, collections, json, math, os, re, sys
_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)
from animlib import (ANIMATED_CLASSES, CLASSES, DISINT_STYLES, ENTER_STYLES, SURFACES_REFLECTIVE,
                     camera_resets, contrast, disint_end, eval_actor, hex2rgb, iter_subtitles,
                     normalize_camera, render_text, scene_windows)

PAPER = "#F4EFE6"
NEUTRAL = {"#111111", "#2E2E2E", "#FFFFFF", "#F4EFE6", "#C89B3C"}
MOOD = {"#C62828", "#2E7D32", "#1E5A8A", "#D97706"}
PALETTE = NEUTRAL | MOOD
STATIC_FORBIDDEN = ("enter_at", "p0", "p1", "t0", "t1", "deg_per_sec", "amp_deg", "start_at", "fps", "parent", "orient_to_path")
TRANSITIONS = {"cut", "wipe", "crossfade", "pan"}
MODES = {"formation", "simple", "disintegration"}
VISUAL_MODES = {"STAGE", "FULL_ART", "NARRATOR_CUT"}
REACT_STYLES = {"bob", "beat_pop", "shake", "slide_in"}


def hexn(h):
    return h.upper() if h else h


def _sprite_aspect(sp, assets_dir):
    """Best-effort width/height aspect ratio for bounding-box overlap checks."""
    if sp.get("size") and len(sp["size"]) == 2 and sp["size"][1] > 0:
        return sp["size"][0] / float(sp["size"][1])
    if assets_dir and sp.get("path"):
        p = os.path.join(assets_dir, sp["path"])
        if os.path.exists(p):
            try:
                from PIL import Image
                with Image.open(p) as im:
                    w, h = im.size
                    if h > 0:
                        return w / float(h)
            except Exception:
                pass
    return 0.55


def _bbox_norm(wx, wy, world_h, scale, anchor, aspect, Wpx, Hpx):
    nh = world_h * scale
    nw = nh * aspect * (Hpx / max(Wpx, 1))
    ax, ay = anchor[0], anchor[1]
    x0 = wx - ax * nw
    y0 = wy - ay * nh
    return x0, y0, x0 + nw, y0 + nh


def _overlap_frac(box_a, box_b):
    """Fraction of box_b's area covered by box_a."""
    ix0, iy0 = max(box_a[0], box_b[0]), max(box_a[1], box_b[1])
    ix1, iy1 = min(box_a[2], box_b[2]), min(box_a[3], box_b[3])
    if ix1 <= ix0 or iy1 <= iy0:
        return 0.0
    inter = (ix1 - ix0) * (iy1 - iy0)
    area_b = max((box_b[2] - box_b[0]) * (box_b[3] - box_b[1]), 1e-9)
    return inter / area_b


def lint(bp, assets_dir=None, font_path=None):
    E, W = [], []
    err = lambda sid, m: E.append(f"[{sid}] {m}")
    warn = lambda sid, m: W.append(f"[{sid}] {m}")

    # ---- structure
    meta = bp.get("meta", {})
    for k in ("fps", "size", "runtime_s", "format"):
        if k not in meta:
            err("meta", f"missing meta.{k}")
    if E:
        return E, W, {}
    fmt, runtime, fps = meta["format"], meta["runtime_s"], meta["fps"]
    Wpx, Hpx = meta["size"]
    portrait = Hpx > Wpx
    ceiling = meta.get("hold_ceiling_s", 5 if runtime <= 300 else 6)
    if fmt in ("B", "C") and ceiling != (5 if runtime <= 300 else 6):
        err("meta", f"hold_ceiling_s must be {5 if runtime <= 300 else 6} for a {runtime/60:.1f} min video")
    sprites = bp.get("assets", {}).get("sprites", {})
    plates = bp.get("assets", {}).get("plates", {})
    scenes = bp.get("scenes", [])
    if not scenes:
        err("meta", "no scenes")
        return E, W, {}
    ids = [s["id"] for s in scenes]
    if len(set(ids)) != len(ids):
        err("meta", "duplicate scene ids")

    def color_ok(sid, c, what):
        c = hexn(c)
        if c not in PALETTE:
            err(sid, f"{what} color {c} is outside the locked palette {sorted(PALETTE)}")
        r, g, b = hex2rgb(c)
        if min(r, b) - g > 40:
            err(sid, f"{what} color {c} is magenta/pink/purple-like and will fight the #FF00FF key")

    # ---- assets
    aspects = {}
    for sid, sp in sprites.items():
        if "world_h" not in sp:
            err(f"asset:{sid}", "sprite needs world_h (fraction of frame height)")
        if "camera_angle" not in sp:
            warn(f"asset:{sid}", "no camera_angle: perspective match cannot be verified")
        if assets_dir and sp.get("path") and not os.path.exists(os.path.join(assets_dir, sp["path"])):
            err(f"asset:{sid}", f"missing file {sp['path']}")
        aspects[sid] = _sprite_aspect(sp, assets_dir)
    for pid, pl in plates.items():
        if assets_dir and pl.get("path") and not os.path.exists(os.path.join(assets_dir, pl["path"])):
            err(f"plate:{pid}", f"missing file {pl['path']}")
    if meta.get("lipsync"):
        if not meta.get("rhubarb_json"):
            err("meta", "lipsync enabled but meta.rhubarb_json missing")
        for s in scenes:
            n = s.get("narrator") or {}
            if n.get("present"):
                poses = [n.get("pose")] + [pc.get("pose") for pc in n.get("pose_changes", [])]
                needs_mouth = False
                for p in poses:
                    sp = sprites.get(p, {}) if p else {}
                    if sp.get("mouthless") is True:
                        needs_mouth = True
                        if not sp.get("head"):
                            err(s["id"], f"lip sync needs head anchor {{x,y,w}} on mouthless narrator pose '{p}'")
                if needs_mouth:
                    ms = n.get("mouth_set")
                    if not ms or ms not in bp["assets"].get("mouths", {}):
                        err(s["id"], "lip sync needs narrator.mouth_set that exists in assets.mouths")

    W_ = scene_windows(bp)
    all_subs = sorted(iter_subtitles(bp, W_), key=lambda x: (x["start"], x["end"]))
    # Load narrator_poses manifest (strictly banned from scenes[].actors[])
    narrator_manifest = {}
    for cand in (
        os.path.join(os.getcwd(), "global_assets", "narrator_poses", "manifest.json"),
        os.path.abspath(os.path.join(_SCRIPT_DIR, "..", "..", "..", "..", "global_assets", "narrator_poses", "manifest.json")),
    ):
        if os.path.exists(cand):
            try:
                with open(cand, "r", encoding="utf-8") as nf:
                    narrator_manifest = json.load(nf)
                break
            except Exception:
                pass
    narrator_pose_ids = {p["id"] for p in narrator_manifest.get("poses", [])}

    used_sprites, formed = set(), {}
    char_signatures = {}  # character_id -> (hoodie_color, outfit, accent)
    untagged_char_scenes = {}  # actor_id -> set(scene_id)
    narr_time = {"formation": 0.0, "simple": 0.0, "disintegration": 0.0}
    mode_time = dict(narr_time)
    narr_total = 0.0
    prev_narr = None
    total_formation_actors = 0
    drop_in_actors = 0
    fallback_font = font_path or meta.get("font") or "Inter-ExtraBold.ttf"

    for s, w in zip(scenes, W_):
        sid = s["id"]
        dur = w["vend"] - w["vstart"]
        solo = w["trans_start"] - w["vstart"]
        mode = s.get("mode", "simple")
        if mode not in MODES:
            err(sid, f"mode '{mode}' invalid")
            continue
        vmode = s.get("visual_mode")
        if vmode is None:
            warn(sid, "missing visual_mode (expected 'STAGE', 'FULL_ART', or 'NARRATOR_CUT'; defaulting to 'STAGE')")
            vmode = "STAGE"
        elif vmode not in VISUAL_MODES:
            err(sid, f"visual_mode '{vmode}' invalid (must be STAGE, FULL_ART, or NARRATOR_CUT)")
            vmode = "STAGE"

        mode_time[mode] += solo
        plate = plates.get(s.get("plate"))
        if not plate:
            err(sid, f"unknown plate '{s.get('plate')}'")
            plate = {}
        actors = s.get("actors", [])
        aid = {a["id"]: a for a in actors}
        if len(aid) != len(actors):
            err(sid, "duplicate actor ids in scene")
        narr = s.get("narrator") or {}
        present = bool(narr.get("present"))

        # ---- strict visual_mode rules
        if vmode == "FULL_ART":
            if actors:
                err(sid, f"visual_mode='FULL_ART' requires actors=[] (found {len(actors)} actors)")
            if present:
                err(sid, "visual_mode='FULL_ART' requires narrator.present=false (zero overlays)")
        elif vmode == "NARRATOR_CUT":
            if not present:
                err(sid, "visual_mode='NARRATOR_CUT' requires narrator.present=true")

        tr = s.get("transition_out") or {}
        if tr.get("type", "cut") not in TRANSITIONS:
            err(sid, f"transition '{tr.get('type')}' invalid")
        if abs(tr.get("offset", 0)) > 1.0:
            err(sid, "transition offset beyond +/-1.0s (J/L cuts are 0.3-1.0s)")
        if tr.get("type") == "wipe" and abs(tr.get("dur", 0.14) - 0.14) > 0.05:
            warn(sid, "wipe duration should be about 0.14s")
        if tr.get("type") == "crossfade" and abs(tr.get("dur", 0.35) - 0.35) > 0.1:
            warn(sid, "crossfade duration should be about 0.35s")

        # ---- actors
        drops, dis_actors, anim_windows, formation_windows = [], [], [], []
        has_stage_actor_motion = False
        single_pose_seqs = []
        for a in actors:
            cls = a.get("class")
            if cls not in CLASSES:
                err(sid, f"actor {a.get('id')}: unknown class {cls}")
                continue
            if cls in ANIMATED_CLASSES and cls != "POSE_SEQUENCE":
                has_stage_actor_motion = True

            # Hard ban on narrator_poses/ or type=='narrator_pose' inside scenes[].actors[]
            actor_sprite_refs = []
            if a.get("sprite"):
                actor_sprite_refs.append(a["sprite"])
            if cls == "POSE_SEQUENCE":
                actor_sprite_refs.extend(p.get("sprite") for p in (a.get("poses") or []) if p.get("sprite"))
            elif cls == "STEP_WALK":
                actor_sprite_refs.extend(wsp for wsp in (a.get("walk_sprites") or []) if wsp)
            for ref_sp in actor_sprite_refs:
                sp_ref_m = sprites.get(ref_sp, {})
                sp_ref_path = str(sp_ref_m.get("path", "")).replace("\\", "/")
                if (
                    sp_ref_m.get("type") == "narrator_pose"
                    or sp_ref_m.get("role") == "narrator"
                    or "narrator_poses/" in sp_ref_path
                    or "narrator/" in sp_ref_path
                    or ref_sp in narrator_pose_ids
                ):
                    err(sid, f"actor '{a.get('id')}' uses narrator pose '{ref_sp}' from narrator_poses/: narrator library is strictly for scene.narrator")

            # Validate base or sequence/walk sprites
            if cls == "POSE_SEQUENCE":
                poses = a.get("poses") or []
                if not poses:
                    err(sid, f"POSE_SEQUENCE '{a['id']}' needs non-empty poses[]")
                    continue
                hoodie_colors = set()
                outfits = set()
                pose_accents = set()
                for pi, p in enumerate(poses):
                    ps = p.get("sprite")
                    if not ps or ps not in sprites:
                        err(sid, f"POSE_SEQUENCE '{a['id']}' pose[{pi}] unknown sprite '{ps}'")
                    else:
                        used_sprites.add(ps)
                        if sprites[ps].get("hoodie_color"):
                            hoodie_colors.add(sprites[ps]["hoodie_color"])
                        if sprites[ps].get("outfit"):
                            outfits.add(sprites[ps]["outfit"])
                        if sprites[ps].get("accent"):
                            pose_accents.add(hexn(sprites[ps]["accent"]))
                    if not (0 <= p.get("at", 0.0) <= dur + 0.01):
                        err(sid, f"POSE_SEQUENCE '{a['id']}' pose[{pi}] 'at' outside scene (0..{dur:.2f})")
                if len(hoodie_colors) > 1 or len(outfits) > 1 or len(pose_accents) > 1:
                    err(sid, f"POSE_SEQUENCE '{a['id']}' changes outfit/accent/hoodie color mid-sequence (hoodie={sorted(hoodie_colors)}, outfit={sorted(outfits)}, accent={sorted(pose_accents)})")
                sname = a.get("sprite") or poses[0].get("sprite")
                spr = sprites.get(sname, {})
                if sname:
                    formed.setdefault(a["id"], sname)
                if len(poses) < 2:
                    single_pose_seqs.append(a["id"])
                else:
                    has_stage_actor_motion = True
                    anim_windows.append((0.0, dur, a["id"]))
            elif cls == "STEP_WALK":
                ws = a.get("walk_sprites") or []
                if not ws:
                    err(sid, f"STEP_WALK '{a['id']}' needs non-empty walk_sprites[]")
                    continue
                ws_outfits = set()
                ws_accents = set()
                ws_hoodies = set()
                for wi, wsp in enumerate(ws):
                    if wsp not in sprites:
                        err(sid, f"STEP_WALK '{a['id']}' walk_sprites[{wi}] unknown sprite '{wsp}'")
                    else:
                        used_sprites.add(wsp)
                        wsp_m = sprites[wsp]
                        if wsp_m.get("outfit"):
                            ws_outfits.add(wsp_m["outfit"])
                        if wsp_m.get("accent"):
                            ws_accents.add(hexn(wsp_m["accent"]))
                        if wsp_m.get("hoodie_color"):
                            ws_hoodies.add(wsp_m["hoodie_color"])
                if len(set(ws)) < 2:
                    err(sid, f"STEP_WALK '{a['id']}' requires >= 2 distinct walk/run poses in walk_sprites[]; use FORMATION_ENTER (slide_in) + POSE_SEQUENCE instead")
                if len(ws_outfits) > 1 or len(ws_accents) > 1 or len(ws_hoodies) > 1:
                    err(sid, f"STEP_WALK '{a['id']}' mixes outfit/accent/hoodie_color in walk_sprites[] (outfit={sorted(ws_outfits)}, accent={sorted(ws_accents)}, hoodie={sorted(ws_hoodies)})")
                sname = a.get("sprite") or ws[0]
                spr = sprites.get(sname, {})
                if not a.get("p0") or not a.get("p1"):
                    err(sid, f"STEP_WALK '{a['id']}' needs p0 and p1")
                else:
                    if not (0 <= a.get("t0", 0) < a.get("t1", 0) <= dur + 0.01):
                        err(sid, f"STEP_WALK '{a['id']}' t0..t1 outside scene (0..{dur:.2f})")
                    anim_windows.append((a.get("t0", 0), a.get("t1", dur), a["id"]))
            else:
                sname = a.get("sprite") or (formed.get(a["id"]) if cls == "DISINTEGRATE" else None)
                spr = sprites.get(sname)
                if not spr:
                    err(sid, f"actor {a['id']}: unknown sprite '{sname}'")
                    continue
                used_sprites.add(sname)

            layer = a.get("layer", 1)
            if cls == "STATIC_WORLD":
                bad = [k for k in STATIC_FORBIDDEN if k in a]
                if bad:
                    err(sid, f"STATIC_WORLD '{a['id']}' must not animate (found {bad}). Rigid architecture only moves with the camera")
                if layer != 1:
                    err(sid, f"STATIC_WORLD '{a['id']}' belongs on layer 1")
                formed.setdefault(a["id"], a["sprite"])
            if cls == "PROP_REACT":
                rs = a.get("react_style", "bob")
                if rs not in REACT_STYLES:
                    err(sid, f"PROP_REACT '{a['id']}' unknown react_style '{rs}' (expected {sorted(REACT_STYLES)})")
                trig = float(a.get("trigger_at", a.get("enter_at", 0.0)))
                if not 0.0 <= trig <= dur + 0.01:
                    err(sid, f"PROP_REACT '{a['id']}' trigger_at outside scene")
                formed.setdefault(a["id"], a.get("sprite"))
                prefix = "ambient:" if a.get("ambient") else ""
                anim_windows.append((0.0 if rs == "bob" else trig, dur, prefix + a["id"]))
            if cls == "SWAY_BOTTOM":
                if layer != 2:
                    err(sid, f"SWAY_BOTTOM '{a['id']}' must be layer 2 (foreground)")
                if a.get("amp_deg", 2) > 4:
                    err(sid, f"SWAY_BOTTOM '{a['id']}' amp_deg {a['amp_deg']} > 4")
                if not 0.3 <= a.get("freq", 0.4) <= 0.6:
                    warn(sid, f"SWAY_BOTTOM '{a['id']}' freq outside 0.3-0.6 Hz")
                anim_windows.append((0, dur, "ambient:" + a["id"]))
            if cls == "ROTATE_CENTER":
                if abs(a.get("deg_per_sec", 90)) > 720:
                    err(sid, f"ROTATE_CENTER '{a['id']}' faster than 720 deg/s (strobing)")
                if a.get("parent") and a["parent"]["id"] not in aid:
                    err(sid, f"ROTATE_CENTER '{a['id']}' parent '{a['parent']['id']}' not in this scene")
                if not a.get("parent"):
                    prefix = "ambient:" if a.get("ambient") else ""
                    anim_windows.append((0, dur, prefix + a["id"]))
            if cls == "SPRITE_SHEET_4":
                if spr.get("type") != "sheet4":
                    err(sid, f"SPRITE_SHEET_4 '{a['id']}' needs a sprite of type 'sheet4'")
                if not 7.0 <= a.get("fps", 8) <= 8.5:
                    warn(sid, f"sheet '{a['id']}' fps {a.get('fps')} outside 7.5-8")
            if cls in ("PATH_MOVE", "SPRITE_SHEET_4", "STEP_WALK") and a.get("p0") and a.get("p1"):
                if not (0 <= a["t0"] < a["t1"] <= dur + 0.01):
                    err(sid, f"actor '{a['id']}' path times outside scene (0..{dur:.2f})")
                s0, s1 = a.get("s0", a.get("scale", 1)), a.get("s1", a.get("scale", 1))
                persp = plate.get("perspective", "side")
                if abs(s1 - s0) > 0.02 and persp == "side":
                    err(sid, f"'{a['id']}' changes scale on a side-profile plate: keep s0 == s1 unless the plate has a vanishing line")
                if abs(s1 - s0) > 0.02 and not plate.get("vanishing"):
                    err(sid, f"'{a['id']}' scales along a path but plate '{s['plate']}' has no vanishing point")
                v = plate.get("vanishing")
                if v and abs(s1 - s0) > 0.02:
                    dx, dy = a["p1"][0] - a["p0"][0], a["p1"][1] - a["p0"][1]
                    vx, vy = v[0] - a["p0"][0], v[1] - a["p0"][1]
                    n1, n2 = math.hypot(dx, dy), math.hypot(vx, vy)
                    if n1 > 1e-6 and n2 > 1e-6:
                        ang = math.degrees(math.acos(max(-1, min(1, (dx * vx + dy * vy) / (n1 * n2)))))
                        if min(ang, 180 - ang) > 15:
                            err(sid, f"'{a['id']}' path is {min(ang, 180-ang):.0f} deg off the plate's vanishing line (max 15)")
                if spr.get("camera_angle") and plate.get("camera_angle") and spr["camera_angle"] != plate["camera_angle"]:
                    err(sid, f"camera-angle mismatch: sprite '{sname}' is {spr['camera_angle']} but plate is {plate['camera_angle']}")
                if cls != "STEP_WALK":
                    prefix = "ambient:" if (cls == "SPRITE_SHEET_4" and a.get("ambient")) else ""
                    anim_windows.append((a["t0"], a["t1"], prefix + a["id"]))
            elif cls == "SPRITE_SHEET_4":
                prefix = "ambient:" if a.get("ambient") else ""
                anim_windows.append((0, dur, prefix + a["id"]))

            if cls in ("FORMATION_ENTER", "FORMATION_DROP"):
                if mode != "formation":
                    err(sid, f"{cls} '{a['id']}' only allowed in formation scenes (mode={mode})")
                enter_at = a.get("enter_at", 0.0)
                if not 0 <= enter_at <= dur:
                    err(sid, f"formation '{a['id']}' enter_at outside scene")
                edur = a.get("drop_dur", a.get("enter_dur", 0.35))
                if not 0.25 <= edur <= 0.60:
                    warn(sid, f"formation '{a['id']}' enter duration {edur}s outside 0.25-0.60s")
                estyle = a.get("enter_style", "drop_in" if cls == "FORMATION_DROP" else "rise_up")
                if estyle not in ENTER_STYLES:
                    err(sid, f"{cls} '{a['id']}' invalid enter_style '{estyle}'")
                total_formation_actors += 1
                if estyle == "drop_in":
                    drop_in_actors += 1
                drops.append(a)
                formation_windows.append((enter_at, enter_at + edur + 0.45))
                if a.get("sprite"):
                    formed[a["id"]] = a["sprite"]
                if a.get("reflect") and plate.get("surface") not in SURFACES_REFLECTIVE:
                    err(sid, f"reflection on '{a['id']}' but plate surface is '{plate.get('surface')}' (only water/ice/marble)")
                if spr.get("camera_angle") and plate.get("camera_angle") and spr["camera_angle"] != plate["camera_angle"]:
                    err(sid, f"camera-angle mismatch: sprite '{a['sprite']}' is {spr['camera_angle']} but plate is {plate['camera_angle']}")

            if cls == "DISINTEGRATE":
                if mode != "disintegration":
                    err(sid, f"DISINTEGRATE '{a['id']}' only allowed in disintegration scenes")
                if a["id"] not in formed:
                    err(sid, f"DISINTEGRATE '{a['id']}' was never formed earlier: never destroy a brand-new one-off sprite")
                elif a.get("sprite") and a["sprite"] != formed[a["id"]]:
                    err(sid, f"DISINTEGRATE '{a['id']}' uses a different sprite than it was formed with")
                dstyle = a.get("disint_style", "shatter_fall")
                if dstyle not in DISINT_STYLES:
                    err(sid, f"DISINTEGRATE '{a['id']}' invalid disint_style '{dstyle}'")
                dis_actors.append(a)
                anim_windows.append((a["start_at"], min(dur, disint_end(a)), a["id"]))
            if a.get("accent"):
                color_ok(sid, a["accent"], f"actor {a['id']} accent")

        for ps_id in single_pose_seqs:
            if vmode == "STAGE" and solo > 2.0 and not has_stage_actor_motion:
                err(sid, f"POSE_SEQUENCE '{ps_id}' has < 2 poses on STAGE scene > 2.0s with no other animated actors (cannot spoof non-frozen gate with a 1-pose sticker)")
            else:
                warn(sid, f"POSE_SEQUENCE '{ps_id}' has < 2 poses (add >= 2 poses for visible acting)")

        if mode == "disintegration":
            if len(dis_actors) < 3:
                warn(sid, f"disintegration scene has only {len(dis_actors)} DISINTEGRATE actor(s) (recommend >= 3 staggered 0.06-0.15s)")
            if len(actors) > 10:
                warn(sid, "more than 10 pieces disintegrating at once is visual noise")
            ds_dis = sorted(dis_actors, key=lambda x: x["start_at"])
            for da, db in zip(ds_dis[:-1], ds_dis[1:]):
                dgap = db["start_at"] - da["start_at"]
                if dgap < 0.04:
                    warn(sid, f"DISINTEGRATE '{da['id']}' and '{db['id']}' only {dgap:.2f}s apart (target 0.06-0.15s stagger)")

        # ---- formation stagger + simultaneous drops
        ds = sorted(drops, key=lambda a: a.get("enter_at", 0.0))
        for a, b in zip(ds[:-1], ds[1:]):
            gap = b.get("enter_at", 0.0) - a.get("enter_at", 0.0)
            if gap < 0.10:
                err(sid, f"formations '{a['id']}' and '{b['id']}' only {gap:.2f}s apart (min 0.12s stagger)")
            elif gap < 0.12:
                warn(sid, f"formations '{a['id']}' and '{b['id']}' {gap:.2f}s apart (target 0.12-0.25s)")
            elif gap > 0.6:
                warn(sid, f"formations '{a['id']}' and '{b['id']}' {gap:.2f}s apart: formation will feel slow")
        for a in ds:
            edur = a.get("drop_dur", a.get("enter_dur", 0.35))
            t_mid = a.get("enter_at", 0.0) + edur * 0.5
            n = sum(1 for b in ds if b.get("enter_at", 0.0) <= t_mid < b.get("enter_at", 0.0) + b.get("drop_dur", b.get("enter_dur", 0.35)) + 0.25)
            if n > 3:
                err(sid, f"{n} formation entries in flight at once (max 3)")
                break

        # ---- restraint (anti-clutter), sampled every 0.1 s
        max_anim = 3 if mode == "formation" else 2
        worst, wt = 0, 0
        t = 0.0
        while t < solo:
            n = sum(1 for (a0, a1, i) in anim_windows if a0 <= t <= a1 and not i.startswith("ambient:"))
            if mode == "formation":
                n += sum(1 for d in ds if d.get("enter_at", 0.0) <= t < d.get("enter_at", 0.0) + d.get("drop_dur", d.get("enter_dur", 0.35)) + 0.4)
            if n > worst:
                worst, wt = n, t
            t += 0.1
        if mode != "disintegration" and worst > max_anim:
            err(sid, f"{worst} simultaneous foreground animations at t={wt:.1f}s (max {max_anim} in {mode} scenes)")
        if sum(1 for a in actors if a["class"] == "SWAY_BOTTOM") > 3:
            warn(sid, "more than 3 swaying foreground props")
        onscreen = len(actors)
        if onscreen > 12:
            warn(sid, f"{onscreen} sprites in one scene (visual clutter)")

        # ---- zero-token geometry checks (narrator-character/prop overlap, cast consistency, interacting facing vectors)
        t_sample = min(solo * 0.5, max(0.0, dur * 0.5))
        char_boxes = []
        prop_boxes = []
        for a in actors:
            # Cast consistency lock applies to every actor regardless of visibility at t_sample
            cid_lock = a.get("character_id")
            base_sname = a.get("sprite") or formed.get(a["id"])
            seq_snames = []
            if a.get("class") == "POSE_SEQUENCE":
                seq_snames = [p.get("sprite") for p in (a.get("poses") or []) if p.get("sprite")]
                if not base_sname and seq_snames:
                    base_sname = seq_snames[0]
            elif a.get("class") == "STEP_WALK":
                seq_snames = [wsp for wsp in (a.get("walk_sprites") or []) if wsp]
                if not base_sname and seq_snames:
                    base_sname = seq_snames[0]
            if base_sname and base_sname not in seq_snames:
                seq_snames = [base_sname] + seq_snames
            base_spm = sprites.get(base_sname, {}) if base_sname else {}
            if cid_lock and (seq_snames or base_spm):
                for sname_i in (seq_snames or [base_sname]):
                    spm_i = sprites.get(sname_i, {})
                    if not spm_i:
                        continue
                    sig = (
                        spm_i.get("hoodie_color"),
                        spm_i.get("outfit"),
                        hexn(a.get("accent") or spm_i.get("accent") or ""),
                    )
                    if cid_lock not in char_signatures:
                        char_signatures[cid_lock] = sig
                    else:
                        prev_sig = char_signatures[cid_lock]
                        for idx_k, lbl in enumerate(("hoodie_color", "outfit", "accent")):
                            if prev_sig[idx_k] and sig[idx_k] and prev_sig[idx_k] != sig[idx_k]:
                                err(sid, f"character_id '{cid_lock}' changed {lbl} mid-video ('{prev_sig[idx_k]}' -> '{sig[idx_k]}')")
            elif base_spm.get("type") in ("stickman", "story_stickman") or a.get("class") in ("POSE_SEQUENCE", "STEP_WALK"):
                norm_aid = re.sub(r"^s\d+_", "", str(a["id"]))
                untagged_char_scenes.setdefault(norm_aid, set()).add(sid)

            # Evaluate at t_sample; if not yet visible (e.g. late FORMATION_ENTER or PATH_MOVE), also sample its active/settled time
            t_eval = t_sample
            st = eval_actor(a, t_eval, aid, sprites, Hpx, W=Wpx)
            if not st["visible"]:
                cls_a = a.get("class")
                if cls_a in ("FORMATION_ENTER", "FORMATION_DROP"):
                    edur_a = a.get("drop_dur", a.get("enter_dur", 0.35))
                    t_eval = min(dur, a.get("enter_at", 0.0) + edur_a + 0.05)
                elif cls_a in ("PATH_MOVE", "STEP_WALK", "SPRITE_SHEET_4") and "t0" in a and "t1" in a:
                    t_eval = 0.5 * (a["t0"] + a["t1"])
                elif cls_a == "DISINTEGRATE":
                    t_eval = max(0.0, a.get("start_at", 0.0) - 0.05)
                st = eval_actor(a, t_eval, aid, sprites, Hpx, W=Wpx)
            if not st["visible"]:
                continue
            sname = st.get("sprite_override") or base_sname
            sp_m = sprites.get(sname)
            if not sp_m:
                continue
            is_char = bool(cid_lock) or (sp_m.get("type") in ("stickman", "story_stickman")) or (
                sp_m.get("world_h", 0.0) >= 0.26 and sp_m.get("facing") in ("left", "right", "front", "unverified")
            )
            anc = st.get("anchor_override") or a.get("anchor") or sp_m.get("anchor") or [0.5, 1.0]
            box = _bbox_norm(st["wx"], st["wy"], sp_m["world_h"], st["scale"], anc, aspects.get(sname, 0.55), Wpx, Hpx)
            if not is_char:
                if not a.get("ambient"):
                    prop_boxes.append((a["id"], box))
                continue
            if sp_m.get("facing") == "unverified":
                warn(sid, f"actor '{a['id']}' sprite '{sname}' has facing='unverified': spatial-planner must confirm facing from keyed PNG pixels")
            char_boxes.append((a["id"], st["wx"], sp_m.get("facing"), st["flip"], box))

        for i_c in range(len(char_boxes)):
            id1, wx1, fac1, flp1, _ = char_boxes[i_c]
            if fac1 not in ("left", "right"):
                continue
            dir1 = (-1 if fac1 == "left" else 1) * (-1 if flp1 else 1)
            for j_c in range(i_c + 1, len(char_boxes)):
                id2, wx2, fac2, flp2, _ = char_boxes[j_c]
                if fac2 not in ("left", "right") or abs(wx1 - wx2) < 0.05:
                    continue
                dir2 = (-1 if fac2 == "left" else 1) * (-1 if flp2 else 1)
                if (wx1 < wx2 and dir1 < 0 and dir2 > 0) or (wx2 < wx1 and dir2 < 0 and dir1 > 0):
                    err(sid, f"interacting characters '{id1}' and '{id2}' face away from each other (back-to-back); adjust flip")

        # ---- narrator
        keys = normalize_camera(s.get("camera"), dur)
        resets = camera_resets(keys)
        if present:
            narr_total += solo
            for p in [narr.get("pose")] + [pc.get("pose") for pc in narr.get("pose_changes", [])]:
                if p not in sprites:
                    err(sid, f"narrator pose '{p}' not in assets.sprites")
            if narr.get("layer", 2) != 2:
                warn(sid, "narrator normally sits on layer 2")
            cuts = sorted([pc["at"] for pc in narr.get("pose_changes", [])] + [r[0] for r in resets if r[2] > 0] + [r[0] for r in resets if r[2] < 0])
            pts = [0.0] + [c for c in cuts if 0 < c < solo] + [solo]
            for a0, a1 in zip(pts[:-1], pts[1:]):
                if a1 - a0 > ceiling + 1e-6:
                    err(sid, f"narrator on screen {a1 - a0:.1f}s without a cut, pose change or camera reset (ceiling {ceiling}s)")
            if solo > 4 and not narr.get("blink_pose"):
                warn(sid, "no blink_pose: held narrator shots look frozen (add a blink frame)")
            cur = (narr.get("pose"), round(narr.get("scale", 1.0), 2), s.get("plate"))
            if prev_narr and cur == prev_narr:
                warn(sid, "narrator shot identical in pose, scale and plate to the previous scene (accidental jump cut: change scale by >= 0.25 or pose)")
            prev_narr = cur

            np_id = narr.get("pose")
            if np_id in sprites and (char_boxes or prop_boxes):
                np_m = sprites[np_id]
                n_anc = narr.get("anchor") or np_m.get("anchor") or [0.5, 1.0]
                n_box = _bbox_norm(narr.get("wx", 0.22), narr.get("wy", 0.96), np_m["world_h"],
                                   narr.get("scale", 1.0), n_anc, aspects.get(np_id, 0.7), Wpx, Hpx)
                for cid, _, _, _, cbox in char_boxes:
                    ov = _overlap_frac(n_box, cbox)
                    if ov > 0.35:
                        err(sid, f"narrator overlaps {ov:.0%} of character '{cid}' bounding box (max 35%)")
                for pid, pbox in prop_boxes:
                    ov = _overlap_frac(n_box, pbox)
                    if ov > 0.25:
                        err(sid, f"narrator overlaps {ov:.0%} of prop '{pid}' bounding box (max 25%)")
        else:
            prev_narr = None

        # ---- camera
        for k in keys:
            if not 1.0 <= k["zoom"] <= 1.6:
                err(sid, f"camera zoom {k['zoom']} outside 1.0-1.6")
            hh = 0.5 / k["zoom"]
            if not (hh - 0.01 <= k["pan"][0] <= 1 - hh + 0.01 and hh - 0.01 <= k["pan"][1] <= 1 - hh + 0.01):
                warn(sid, f"camera pan {k['pan']} at zoom {k['zoom']} is outside the clamp [{hh:.2f},{1-hh:.2f}] and will be clamped")
        if max(k["zoom"] for k in keys) > 1.4:
            warn(sid, "zoom above 1.4 will show sprite softness; use a higher-res plate")
        drift = sum(abs(b["zoom"] - a["zoom"]) for a, b in zip(keys[:-1], keys[1:]) if not (abs(b["zoom"] - a["zoom"]) >= 0.15 and b["t"] - a["t"] <= 0.3))
        if mode == "simple" and drift > 0.12:
            warn(sid, f"drift of {drift:.2f} zoom on a simple scene (keep slow pushes <= 0.12, typically 1.00 -> 1.06)")

        # ---- frozen frames (strict STAGE non-frozen gate)
        fx = s.get("fx", [])
        moving_cam = any(abs(b["zoom"] - a["zoom"]) > 0.015 or abs(b["pan"][0] - a["pan"][0]) > 0.008 or abs(b["pan"][1] - a["pan"][1]) > 0.008
                         for a, b in zip(keys[:-1], keys[1:]))
        stamps = s.get("stamps", [])
        charts = s.get("charts", [])
        if vmode == "STAGE" and solo > 1.5 and not has_stage_actor_motion and not (solo > 2.0 and single_pose_seqs):
            err(sid, "STAGE scene > 1.5s has zero animated actors (camera drift alone is forbidden; use POSE_SEQUENCE, STEP_WALK, PROP_REACT, PATH_MOVE, FORMATION_ENTER, etc.)")
        cam_counts_as_motion = moving_cam and (vmode != "STAGE")
        narr_counts_as_motion = present and (vmode != "STAGE" or has_stage_actor_motion)
        run, longest, t = 0.0, 0.0, 0.0
        while t < solo:
            active = cam_counts_as_motion or narr_counts_as_motion or any(a0 <= t <= a1 for a0, a1, _ in anim_windows) or any(
                f0 <= t <= f1 for f0, f1 in formation_windows) or any(
                f.get("start", 0) <= t <= f.get("end", dur) for f in fx) or any(
                st["at"] <= t <= st["at"] + st.get("hold", 1.4) + 0.15 for st in stamps) or any(
                c["at"] <= t <= c["at"] + c.get("dur", 1) + c.get("hold", 2) for c in charts)
            run = 0.0 if active else run + 0.25
            longest = max(longest, run)
            t += 0.25
        if longest > 2.0:
            err(sid, f"frozen frame: {longest:.1f}s with no actor motion/FX (max 2s)")

        # ---- standalone word stamps[] banned; charts / accent
        if stamps:
            err(sid, f"standalone word stamps[] are banned ({len(stamps)} found): use inline highlight_words inside subtitles[]")
        spans = []
        for c in charts:
            spans.append((c["at"], c["at"] + c.get("dur", 1) + c.get("hold", 2), "chart"))
            for col in (c.get("color", "#111111"), c.get("accent")):
                if col:
                    color_ok(sid, col, "chart")
        spans.sort()
        for (a0, a1, n1), (b0, b1, n2) in zip(spans[:-1], spans[1:]):
            if b0 < a1:
                err(sid, f"'{n1}' and '{n2}' overlap: one kinetic overlay at a time")
        accents = {hexn(a["accent"]) for a in actors if a.get("accent")}
        accents |= {hexn(c["accent"]) for c in charts if c.get("accent")} | {hexn(f["color"]) for f in fx if f.get("color")}
        for sub in all_subs:
            sub_mid = 0.5 * (sub["start"] + sub["end"])
            if (sub.get("highlight_words") or sub.get("accent_word")) and (w["vstart"] <= sub_mid <= w["vend"]):
                sub_acc = sub.get("accent") or s.get("mood_accent")
                if sub_acc:
                    accents.add(hexn(sub_acc))
                else:
                    accents.add("#C62828")
        accents -= NEUTRAL
        if len(accents) > 1:
            err(sid, f"{len(accents)} mood accent colors on screen ({sorted(accents)}): one at a time")
        if narr.get("mood_fx") and narr["mood_fx"] not in sprites:
            err(sid, "mood_fx sprite not registered")
        for f in fx:
            if f.get("kind") not in ("rain", "glow", "puff", "trail"):
                err(sid, f"unknown fx kind '{f.get('kind')}'")
            if f.get("kind") == "trail" and f.get("actor_id") and f["actor_id"] not in aid:
                err(sid, f"trail fx actor_id '{f['actor_id']}' not in this scene")
            if f.get("color"):
                color_ok(sid, f["color"], "fx")

    # ---- cast consistency lock: require character_id on recurring story characters
    for aid_untagged, sc_set in untagged_char_scenes.items():
        if len(sc_set) >= 2:
            err("meta", f"recurring story character '{aid_untagged}' appears in {sorted(sc_set)} without 'character_id' lock")

    # ---- plate and prop reuse caps
    plate_scenes = collections.defaultdict(list)
    prop_scenes = collections.defaultdict(set)
    formed_caps = {}

    for idx, s in enumerate(scenes):
        sid = s["id"]
        pid = s.get("plate")
        if pid:
            plate_scenes[pid].append((idx, sid))
        for a in s.get("actors", []):
            cls = a.get("class")
            aid_val = a.get("id")
            actor_refs = []
            if a.get("sprite"):
                actor_refs.append(a["sprite"])
                if cls in ("FORMATION_ENTER", "FORMATION_DROP", "STATIC_WORLD", "PROP_REACT") and aid_val:
                    formed_caps[aid_val] = a["sprite"]
            if cls == "POSE_SEQUENCE":
                poses = a.get("poses") or []
                actor_refs.extend(p.get("sprite") for p in poses if p.get("sprite"))
                if not a.get("sprite") and poses and poses[0].get("sprite") and aid_val:
                    formed_caps.setdefault(aid_val, poses[0]["sprite"])
            elif cls == "STEP_WALK":
                actor_refs.extend(wsp for wsp in (a.get("walk_sprites") or []) if wsp)
            elif cls == "DISINTEGRATE" and not a.get("sprite") and aid_val in formed_caps:
                actor_refs.append(formed_caps[aid_val])

            if cls != "DISINTEGRATE" and not a.get("character_id"):
                for spr_id in actor_refs:
                    # Exclude narrator poses, story characters, and generic ambient micro-fx
                    if sprites.get(spr_id, {}).get("type") not in ("narrator_pose", "mouth_set", "fx_overlay", "story_stickman", "stickman"):
                        prop_scenes[spr_id].add(sid)

    # 1. Enforce Plate Cap: Strictly 1 scene per plate (zero reuse)
    for pid, occs in plate_scenes.items():
        sids = [sid for _, sid in occs]
        if len(occs) > 1:
            err("meta", f"plate '{pid}' is reused across {len(occs)} scenes ({sids}). Each scene must have a unique plate (max 1 scene per plate).")

    # 2. Enforce Prop / Object Cap: Max 2 scenes across the entire video
    for spr_id, sids in prop_scenes.items():
        if len(sids) > 2:
            err("meta", f"object/prop '{spr_id}' is reused in {len(sids)} scenes ({sorted(sids)}). Max allowed reuse is 2 scenes total.")

    # ---- unified subtitles[] validation (chip: null, size_frac <= 0.036 on 9:16, no style='big', bounds at 1.05x pop)
    normal_frac = 0.032 if portrait else 0.038
    default_y = 0.78 if portrait else 0.88
    for prev_sub, curr_sub in zip(all_subs[:-1], all_subs[1:]):
        if prev_sub["end"] > curr_sub["start"] + 0.02:
            err(
                curr_sub.get("scene_id", "subtitles"),
                f"subtitles overlap: '{prev_sub.get('text', '')}' ({prev_sub['start']:.2f}..{prev_sub['end']:.2f}s) overlaps '{curr_sub.get('text', '')}' ({curr_sub['start']:.2f}..{curr_sub['end']:.2f}s)",
            )

    for sub in all_subs:
        st_txt = sub.get("text", "").strip()
        if not st_txt:
            err("subtitles", "empty subtitle text")
            continue
        sub_id = sub.get("scene_id", "subtitles")
        style = sub.get("style") or "normal"
        if style != "normal":
            err(sub_id, f"subtitle '{st_txt}' uses forbidden style '{style}' (only 'normal' with inline highlight_words is allowed)")
            continue
        if sub.get("chip") is not None:
            err(sub_id, f"subtitle '{st_txt}' sets chip={sub.get('chip')!r} (must be null/omitted; black boxes are banned)")
        size_frac = sub.get("size_frac", normal_frac)
        if portrait and size_frac > 0.036:
            err(sub_id, f"subtitle '{st_txt}' size_frac={size_frac:.3f} exceeds 0.036 max on 9:16 Shorts")
        px_sub = max(12, int(round(Hpx * size_frac)))
        cx_s, cy_s = sub.get("pos", [0.5, default_y])
        if portrait and not 0.10 <= cy_s <= 0.82:
            warn(sub_id, f"subtitle '{st_txt}' y={cy_s:.2f} sits outside Shorts safe zone (0.10..0.82)")
        if sub.get("accent"):
            color_ok(sub_id, sub["accent"], "subtitle accent")
        simg = render_text(
            st_txt,
            sub.get("font") or fallback_font,
            px_sub,
            color=sub.get("color") or (17, 17, 17, 235),
            accent_word=sub.get("accent_word"),
            accent=sub.get("accent") or "#C62828",
            chip=None,
            highlight_words=sub.get("highlight_words"),
            stroke_fill=(244, 239, 230, 210),
            stroke_width=max(2, int(px_sub * 0.10)),
            highlight_scale=1.10,
        )
        sh_s, sw_s = simg.shape[:2]
        sw_pop, sh_pop = sw_s * 1.05, sh_s * 1.05
        x0_s, x1_s = cx_s * Wpx - sw_pop / 2.0, cx_s * Wpx + sw_pop / 2.0
        y0_s, y1_s = cy_s * Hpx - sh_pop / 2.0, cy_s * Hpx + sh_pop / 2.0
        if x0_s < 0 or x1_s > Wpx:
            err(sub_id, f"subtitle '{st_txt}' overflows horizontal edges at 1.05x pop (x={x0_s:.0f}..{x1_s:.0f}, width={Wpx})")
        if y0_s < 0 or y1_s > Hpx:
            err(sub_id, f"subtitle '{st_txt}' overflows vertical edges at 1.05x pop (y={y0_s:.0f}..{y1_s:.0f}, height={Hpx})")

    # ---- formation drop_in diversity restraint
    if total_formation_actors > 0:
        drop_ratio = drop_in_actors / float(total_formation_actors)
        if drop_ratio > 0.40:
            warn("meta", f"formation uses 'drop_in' for {drop_ratio:.0%} of formation actors ({drop_in_actors}/{total_formation_actors}, max 40%): mix rise_up, paper_unfold, slide_in, pop_scale")

    # ---- global runtime shares (no sprite count caps; relaxed to WARN when FULL_ART scenes are present)
    has_full_art = any(s.get("visual_mode") == "FULL_ART" for s in scenes)
    nonnarr = {u for u in used_sprites if sprites.get(u, {}).get("type") not in ("narrator_pose", "mouth_set", "fx_overlay")}
    total = max(sum(mode_time.values()), 1e-6)
    share = {k: v / total for k, v in mode_time.items()}
    if share["disintegration"] > 0.11:
        err("meta", f"disintegration is {share['disintegration']:.0%} of runtime (max 10%)")
    for k, target in (("formation", 0.30), ("simple", 0.60)):
        if abs(share[k] - target) > 0.03:
            note = " (relaxed for FULL_ART)" if has_full_art else ""
            warn("meta", f"{k} is {share[k]:.0%} of runtime (target {target:.0%} +/- 3%){note}")
    pres = narr_total / total
    if not 0.45 <= pres <= 0.65:
        if has_full_art:
            warn("meta", f"narrator on screen {pres:.0%} of runtime (target 50-60%, relaxed to WARN because FULL_ART scenes forbid narrator overlays)")
        else:
            err("meta", f"narrator on screen {pres:.0%} of runtime (required 50-60%)")
    elif not 0.50 <= pres <= 0.60:
        warn("meta", f"narrator presence {pres:.0%} (target 50-60%)")
    stats = {"mode_share": {k: round(v, 3) for k, v in share.items()}, "narrator_presence": round(pres, 3),
             "unique_sprites": len(nonnarr), "scenes": len(scenes),
             "drop_in_share": round(drop_in_actors / max(total_formation_actors, 1), 3),
             "has_full_art": has_full_art}
    return E, W, stats


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("blueprint")
    ap.add_argument("--assets-dir")
    a = ap.parse_args()
    with open(a.blueprint, "r", encoding="utf-8") as f:
        bp = json.load(f)
    E, W, stats = lint(bp, a.assets_dir)
    for w in W:
        print("WARN ", w)
    for e in E:
        print("ERROR", e)
    print(json.dumps(stats))
    print(f"{len(E)} error(s), {len(W)} warning(s)")
    sys.exit(1 if E else 0)


if __name__ == "__main__":
    main()
`

---

## .agents/skills/audio-designer/SKILL.md

`markdown
---
name: audio-designer
description: Standalone 100% local-only audio engine for stickman explainer videos. Indexes and reads audio_library/manifest.json alongside scene_blueprint.json/events.json, voiceover .wav, and word timestamps, then plans and renders background music, sound effects, ambience, silence drops, ducking, and the final -14 LUFS master strictly from local assets. Outputs audio_plan.json, a mastered final_audio.wav, and final_audio_report.json. Use whenever the user wants SFX, BGM, music, sound design, ambience, audio mixing, ducking, loudness mastering, or to add sound to a finished scene blueprint. Does NOT write scripts, design visuals, fetch external audio, synthesize fallback cues, or generate the TTS voiceover.
---

# Audio Designer

Turns the designer's visual plan into sound. Pipeline position: `script-writer` -> TTS voiceover (`.wav` + word timestamps) -> `designer` (`scene_blueprint.json`) -> `audio-designer` -> renderer mux.

## Scope

- **In scope:** local library indexing (`index_library.py`), choosing and placing local music/SFX/ambience from `audio_library/manifest.json`, creative pitch/filter/reverb variation, silence drops, ducking, levels, mastering, and audio audit.
- **Out of scope:** writing the script, designing scenes or prompts, generating the voiceover, lip sync, fetching external APIs, or synthesizing fallback audio. If the blueprint is missing or lacks timestamps, ask the designer step to supply them; do not invent visuals.

## Inputs and Outputs

| Input | Notes |
| :--- | :--- |
| `scene_blueprint.json` / `events.json` | Reads `meta`, `scenes[]`, and frame-snapped `events[]`. If `events.json` is missing, derive events (see Section 9). |
| Voiceover `.wav` | The locked take, the same one the designer used. |
| Word timestamps | `[{word, start, end}]`. Needed to find key words (numbers, punchlines) and gaps. If missing, estimate and flag `timestamps_estimated: true`. |
| `audio_library/manifest.json` | 100% local sound library indexed by `index_library.py` (see Section 1). |

**Outputs:** `audio_plan.json`, `final_audio.wav` (-14 LUFS, -1.0 dBTP), `final_audio_report.json`, and optionally the muxed video.

## 1. Sound Library (100% Local-Only)

Operate **strictly from local audio files** cataloged in `audio_library/manifest.json`. Always run `index_library.py` first whenever new `.mp3`, `.wav`, `.ogg`, `.flac`, or `.m4a` files are dropped into `audio_library/sfx/`, `audio_library/music/`, `audio_library/ambience/` (or `sound_design/`):

```bash
python .agents/skills/audio-designer/scripts/index_library.py
```

`index_library.py` measures exact `duration_s`, infers `type`, `tags`, and `intensity` (`1`, `2`, `3`), sets `"source": "local"`, `"license": "local"`, `"reviewed": true`, `"has_vocals": false`, and preserves any existing custom `tags` and `last_used_video`.

Manifest entry schema:

```json
{
  "id": "simple_whoosh",
  "path": "audio_library/sfx/simple-whoosh.mp3",
  "type": "sfx",
  "tags": ["whoosh", "transition", "simple", "short"],
  "intensity": 1,
  "duration_s": 0.58,
  "source": "local",
  "license": "local",
  "reviewed": true,
  "has_vocals": false,
  "loopable": false,
  "last_used_video": null
}
```

Local library rules:

- **Strictly local only:** Never call external APIs, never download tracks from the web, and never synthesize procedural fallback audio (`source: "synth"`).
- **Never leave `music` or `sfx` empty:** If an exact tag name is missing from `audio_library/manifest.json`, select the closest matching available local SFX, whoosh, ambience, and BGM using tag overlap, intensity, duration fit, and least-recently-used rotation (`last_used_video`).
- **Creative variation on local assets:** Re-use existing local files naturally across scenes using `pitch_pct`, `pitch_jitter_pct`, `lowpass_hz`, `max_len_s`, and `reverb` in `mix_audio.py` so repeated drops, stamps, or hits never sound robotic or identical.
- Prefer instrumental music beds (`type == "music"`, `has_vocals: false`, `reviewed: true`): ambient pads, minimal plucks, rhythmic bass, and lo-fi grooves. Carve 2 kHz (-3 dB default in `mix_audio.py`) so music never fights the voice.
- **Vocal SFX (`vocal_sfx`):** Short reaction clips in `sound_design/vocals/` are indexed as `"type": "sfx"` (`"has_vocals": false`) with tag `"vocal_sfx"`. Place laughs, gasps, or screams cleanly on reaction beats and speech pauses — never overlapping active narration syllables.
- Intra-video cooldown: avoid repeating the exact same unvaried SFX file within 20 seconds when another local variant exists; when reusing the same file, apply `pitch_pct` / `pitch_jitter_pct` / `lowpass_hz` variation.
- Cross-video rotation: record the video ID in `last_used_video` when planning, and prefer primary BGM tracks not used in the last 3 videos (or least-recently-used if fewer tracks exist).

## 2. Priority Hierarchy

1. Voiceover, always intelligible.
2. Story SFX tied to on-screen action.
3. Background music.
4. Ambience.

The lower element always yields: duck it, carve it with EQ, or remove it.

## 3. Event to Cue Mapping

The designer specifies what happens and when; this engine picks the sound. Timings follow the designer's cut table.

| Designer Event | Cue | Timing | Level (vs VO) |
| :--- | :--- | :--- | :--- |
| `wipe` (0.14s, cold open) | short whoosh | peak centered on the cut (`align: "peak"`) | -10 dB |
| `cut` with J-cut | next scene's ambience/music enters early | 0.3-1.0s before the visual cut | per bed levels |
| `cut` with L-cut / `punch_in` | tension riser (1-2s, ends on cut) or comic pop | riser ends exactly on the visual frame | -10 dB |
| `crossfade` / `chapter_break` | music swap: new track fades in 0.5-1.5s early, old fades out over crossfade | overlap with 0.35s crossfade | bed |
| `formation_drop` | pop (scale < 0.5), thud (0.5-1.0), heavy thud + sub layer (> 1.0) | peak on the landing frame, up to 1 frame early | -6 to -3 dB |
| `disintegration_start` -> `_end` | low rumble + debris scatter building across the collapse | start at first chunk detach | -8 dB |
| `disintegration_end` | silence drop 0.4-0.8s on music and ambience | right after the last chunk lands | n/a |
| `stamp` | UI pop or stamp hit | frame-exact on pop start | -12 to -8 dB |
| `key_number` / shock banter | silence drop (music dead 0.2s before the word), then low thud in the gap | thud lands before the word, never on the syllable | -6 dB |
| `narrator_enter` | tiny comic pop, optional | at entry, max one per 20s | -12 dB |
| `mood_switch` (mad) | short tension hit or low drone | at the switch | -10 dB |
| `prop_move` (vehicle, boat) | foley loop for the move's duration | pan from `wx`, volume and low-pass fall as scale shrinks | -14 to -8 dB |
| plain cut | silence | none | n/a |

Layering for weight (intensity 3 only): sub-bass layer (40-80 Hz) + mid thud + high texture. Sound size follows scale: bigger objects get lower pitch (negative `pitch_pct`) and a sub layer; smaller ones get higher pitch and thinner weight.

## 4. Music Rules

- Choose by chapter, not by video. Format A: one track. Format B: one or two. Format C: one per chapter (4-6), allowed to return for callbacks. Change track at `chapter_break` or a clear mood shift, never mid-arc.
- Intensity by beat: `HOOK` 2-3, `STORY_70` 1-2, `BANTER_30` 2 (lighter, more playful), `MINI_REVEAL` swell, `FINAL_PAYOFF` 2 then resolve.
- Hook entry variety: default to entering at 0:00 (at `open_db` -8 dB if there is a lead-in gap over 0.3s, then ducking when VO starts). For Absurd Scientific Verdict or Impossible Premise hooks, allow a dry VO cold-open (0.5-1.5s of solo voice) where BGM drops in right on the contradiction or reveal word so consecutive videos do not share the exact same opening shape.
- Silence drop: cut music and ambience dead (15 ms ramp), hold for the drop, return with an 80 ms release. Use only for `key_number`, banter punchlines, and collapse endings. Cap at one per 40s and at least 8s apart, otherwise the effect disappears.
- Outro: Format B/C get a 1.5-3.0s tail after the last word (`meta.tail_s`): music swells to open level then fades with `out_fade` 2-3s. Tell the user the renderer must hold the last frame for the tail. Format A (Shorts) gets no tail: use a loopable track and end on a 0.3s fade so the replay loop is clean.
- Beat sync (optional): if `librosa` is installed, find the track's downbeats and set `src_offset` so a downbeat lands on the first major cut or chapter break. Otherwise skip.
- Loops: tracks shorter than their slot loop with a 1.5s crossfade (handled by the mixer). Prefer tracks tagged `loopable`.

## 5. SFX Rules

- **Anti-clutter & Restraint:** Plain cuts stay silent. Skip SFX on routine `"normal"` subtitles — place hits strictly on inline `highlight_words[]` beats inside `"style": "normal"` subtitles (`stamp` / `key_number`), world composition (`formation_drop`), disintegration (`disintegration_start` / `_end`), and non-cut transitions (`wipe`, `pan`, `chapter_break`). At least 40% of cuts have no SFX. Enforce a ceiling of **~1 SFX per 2.0–2.5s** on average in Format A (1 per 3s in B and C), with at least 1.5s between transition SFX so the mix breathes cleanly.
- **Never step on key words:** Do not put sharp, loud, or high-frequency SFX on the syllable of a stressed word. Use the word timestamps to move the hit into the gap before it, or soften it with `lowpass_hz: 6000` and an extra -6 dB.
- **Variation:** Repeated SFX (a row of formation drops or stamps) get `pitch_jitter_pct: 5` and a different file when the library has one.
- **Space:** Set `pan` from `wx` (`pan = 2 * wx - 1`, clipped to `-0.8..0.8`). For receding objects, lower `gain_db` and `lowpass_hz` as scale falls (for example, scale 0.44 -> 0.20 means about -6 dB and a low-pass around 3 kHz).
- **Tails:** Hits, stamps, and drops get `reverb: 0.2-0.4`. UI ticks stay dry.
- **Recurring signatures:** Keep the same disintegration recipe every time (rumble, scatter, silence drop) so the audience learns it, and a consistent pop/thud family with pitch variation for formation drops.
- **Mood sounds:** Keep a small fixed palette per narrator mood (`mad` = low tension hit, `bored` = single deadpan sound, `talking` = none).

## 6. Ambience

Use one bed per scene environment (rain, river, city, room tone) with `gain_db` around -24 relative to VO RMS. Never hard-cut at scene boundaries: the incoming bed starts 1-2s early (J-cut) or the outgoing one extends 1-2s (L-cut), with 1.5s fades. Formation scenes can crossfade the bed as the world assembles. Ambience goes silent during a silence drop.

## 7. Levels and Mix Chain

All plan levels are dB relative to the voiceover. The mixer RMS-matches music and ambience to the VO's speech RMS, peak-matches SFX to the VO peak, then applies your offsets, so the plan stays valid for any voiceover loudness.

| Layer | Level | Processing |
| :--- | :--- | :--- |
| Voiceover | 0 dB anchor | high-pass 80 Hz, gentle 3:1 compression |
| Music under speech (`bed_db`) | -16 dB (range -14 to -18) | ducked by VO activity (80 ms attack, 400 ms release); high-pass 35 Hz; -3 dB dip at 2 kHz |
| Music in pauses, intro, outro (`open_db`) | -8 dB | ramps up and down automatically with the ducking |
| Impact / story SFX | -6 to -3 dB | high-pass 40 Hz |
| Transition / UI SFX | -12 to -8 dB | keep highs soft (low-pass if harsh) |
| Ambience | -26 to -22 dB | high-pass 40 Hz, optional low-pass |
| Master | -14 LUFS, -1.0 dBTP | single two-pass `loudnorm` at the end, never per layer |

Do not normalize layers separately and do not stack extra limiters. Run one `loudnorm` pass on the final mix.

## 8. `audio_plan.json` Schema

```json
{
  "meta": {
    "vo_path": "voiceover.wav",
    "runtime_s": 180.0,
    "tail_s": 2.0,
    "seed": 1,
    "format": "B",
    "timestamps_estimated": false
  },
  "music": [
    {
      "file": "audio_library/music/normal_bgm.mp3",
      "start": 0.0,
      "end": 92.0,
      "bed_db": -16,
      "open_db": -8,
      "in_fade": 0.3,
      "out_fade": 1.5,
      "src_offset": 0.0
    }
  ],
  "ambience": [
    {
      "file": "audio_library/ambience/rain.mp3",
      "start": 0.0,
      "end": 30.0,
      "gain_db": -24,
      "in_fade": 1.5,
      "out_fade": 1.5
    }
  ],
  "silence_drops": [
    {
      "t_start": 41.3,
      "t_end": 41.9,
      "reason": "key_number $440M"
    }
  ],
  "sfx": [
    {
      "t": 4.20,
      "file": "audio_library/sfx/simple_whoosh.mp3",
      "gain_db": -10,
      "align": "peak",
      "pan": 0.2,
      "pitch_jitter_pct": 5,
      "event_ref": "s02_cut"
    },
    {
      "t": 0.62,
      "file": "audio_library/sfx/heavy_impact.mp3",
      "gain_db": -4,
      "align": "peak",
      "pan": 0.0,
      "pitch_pct": -12,
      "reverb": 0.3,
      "event_ref": "bridge_drop"
    }
  ]
}
```

`align` is `start`, `peak` (default for hits and whooshes), or `end`. Optional SFX fields: `pitch_pct`, `pitch_jitter_pct`, `lowpass_hz`, `max_len_s`, `reverb`, `reverb_len_s`.

## 9. Workflow

1. Run `index_library.py` first if any new files were added to `audio_library/` (or `sound_design/`), then load `events.json` / `scene_blueprint.json`, word timestamps, and `audio_library/manifest.json`. Read `meta.format` and every scene's mode.
2. Derive events if `events.json` is missing: formation scenes -> one `formation_drop` per sprite `enter.at`; `transition_out` -> `wipe`/`crossfade`/`cut`; inline `highlight_words[]` subtitles -> `stamp`; `highlight_words[]` with a number or currency and `MINI_REVEAL` beats -> `key_number` (anchor `key_number` silence drops to the highlighted word's aligned timestamp or spoken phonetic span, because `script-writer` spells numbers out phonetically without digits); narrator presence changes -> `narrator_enter`; `disintegration` mode -> start/end events; chapter changes -> `chapter_break`.
3. Plan music (tracks per chapter, least-recently-used cross-video rotation, silence drops, tail), then ambience, then SFX using Sections 3 through 6.
4. Pick strictly from `audio_library/manifest.json`. Match tags, intensity, and duration; never leave `music` or `sfx` empty because an exact tag name wasn't found—pick the closest fitting local asset and shape it with `pitch_pct`, `pitch_jitter_pct`, `lowpass_hz`, `max_len_s`, and `reverb`.
5. Write `audio_plan.json` and run the Section 10 audit on the plan before rendering.
6. Render using `scripts/mix_audio.py` (requires `numpy`, `scipy`, `soundfile`, `ffmpeg`; enforces non-empty `music` and `sfx` plus file existence unless `--allow-vo-only` is passed):

```bash
python .agents/skills/audio-designer/scripts/mix_audio.py audio_plan.json --vo voiceover.wav --out final_audio.wav
# optional mux into the silent render:
python .agents/skills/audio-designer/scripts/mix_audio.py audio_plan.json --vo voiceover.wav --out final_audio.wav \
       --video silent.mp4 --out-video final.mp4
```

7. Read `final_audio_report.json`, fix anything failing the audit, re-render, and update `last_used_video` in `audio_library/manifest.json`.

## 10. Audit (Pass/Fail, Report Every Line)

1. **Loudness:** master within -14 +/- 1 LUFS, true peak at or below -1.0 dBTP, no clipping.
2. **Voice first:** `music_under_vo_db_rel_vo` in the report is -14 or lower. No SFX peak rises above the VO during speech.
3. **Local Library Integrity:** every asset is a local file present in `audio_library/manifest.json` and on disk, `music` and `sfx` are both non-empty, `reviewed: true`, `has_vocals: false` on all `type == "music"` tracks (`vocal_sfx` entries are `"type": "sfx"`), and `last_used_video` rotation is respected.
4. **Anti-clutter:** SFX density within limits, at least 40% of cuts silent, 1.5s minimum between transition SFX, no whoosh on plain cuts.
5. **Key words:** no sharp SFX lands on a stressed word's syllable.
6. **Coverage:** every `disintegration`, `highlight_words[]` `stamp`, `key_number`, `chapter_break`, and primary `formation_drop` event has a cue or an explicit reason for silence; routine micro-entries or secondary `formation_drop` events may stay silent to respect Section 5's ~1 SFX per 2.0–2.5s restraint ceiling.
7. **Silence drops:** at most one per 40s, at least 8s apart, each tied to a real event.
8. **Bridges:** every scene boundary has an ambience/music bridge of 1s or more, with no hard cuts.
9. **Sync:** cue times fall within one frame (about 33 ms at 30 fps) of their event; whoosh and hit peaks are aligned to the cut or landing frame.
10. **Ending:** Format A loops cleanly with no tail; Format B/C has the tail and the music resolves.

## Gotchas

- Always run `index_library.py` after dropping new local audio files so `audio_library/manifest.json` stays current without wiping custom tags or `last_used_video`.
- Never leave `music` or `sfx` empty (`mix_audio.py` rejects VO-only plans by default); choose the closest matching local asset in `manifest.json` and vary it with `pitch_pct`, `pitch_jitter_pct`, `lowpass_hz`, `max_len_s`, and `reverb`.
- Do not search word timestamps for digits (`$440M`) when placing `key_number` cues; `script-writer` spells numbers out phonetically, so anchor to `align-words` / `highlight_words[]` timestamps or the spoken phonetic span instead.
- Cutting sound exactly at the video cut sounds fake. Always bridge with J/L cuts or crossfades.
- A whoosh on every cut is the most common amateur tell. Silence is a valid choice.
- Do not renormalize layers or add a second limiter. Mix against the VO, then run `loudnorm` once.
- Do not put a loud SFX on a key number's syllable. Land it in the gap before.
- Silence drops lose their power if used more than every 40 seconds.
`

---

## .agents/skills/audio-designer\scripts\index_library.py

`python
#!/usr/bin/env python3
"""
index_library.py - Index local audio assets into audio_library/manifest.json.

Scans audio_library/sfx/, audio_library/music/, and audio_library/ambience/
(plus sound_design/ if present in the workspace) for .mp3, .wav, .ogg, .flac,
and .m4a files, measures exact duration_s via soundfile or ffprobe, infers
type, descriptive tags, and intensity (1-3), preserves existing custom tags and
last_used_video values, and writes audio_library/manifest.json.

Usage:
  python .agents/skills/audio-designer/scripts/index_library.py
  python .agents/skills/audio-designer/scripts/index_library.py --lib audio_library --extra sound_design
"""
import argparse
import json
import os
import re
import subprocess

import soundfile as sf

AUDIO_EXTS = {".mp3", ".wav", ".ogg", ".flac", ".m4a"}
STOP_WORDS = {
    "a", "an", "and", "at", "by", "common", "effect", "for", "from", "in",
    "into", "like", "no", "of", "on", "sound", "sounds", "the", "to", "too",
    "very", "with",
}

TAG_SYNONYMS = {
    "whoosh": ["whoosh", "transition"],
    "swoosh": ["whoosh", "transition"],
    "pass": ["whoosh", "transition"],
    "riser": ["riser", "tension", "transition"],
    "boom": ["impact", "thud", "boom", "heavy"],
    "impact": ["impact", "thud"],
    "thud": ["impact", "thud"],
    "hit": ["impact", "hit"],
    "punch": ["impact", "hit"],
    "slap": ["impact", "slap"],
    "smash": ["impact", "heavy", "smash"],
    "slam": ["impact", "heavy", "slam"],
    "explosion": ["impact", "heavy", "explosion", "collapse"],
    "blast": ["impact", "heavy", "explosion"],
    "shatter": ["debris", "collapse", "glass"],
    "glass": ["debris", "glass"],
    "rip": ["debris", "paper"],
    "ripping": ["debris", "paper"],
    "tear": ["debris", "paper"],
    "tearing": ["debris", "paper"],
    "pop": ["ui", "pop"],
    "bubble": ["ui", "pop"],
    "click": ["ui", "tick"],
    "ding": ["ui", "idea", "pop"],
    "sparkle": ["ui", "reveal"],
    "wink": ["ui", "comic"],
    "buzzer": ["ui", "error", "banter"],
    "error": ["ui", "error"],
    "stamp": ["stamp", "paper"],
    "paper": ["paper", "foley"],
    "page": ["paper", "foley"],
    "pages": ["paper", "foley"],
    "rustle": ["paper", "foley"],
    "suspense": ["tension", "suspense", "dark"],
    "suspenseful": ["tension", "suspense", "dark"],
    "thriller": ["tension", "dark"],
    "mystery": ["tension", "mystery"],
    "danger": ["tension", "dark", "danger"],
    "dark": ["dark", "tension"],
    "warning": ["tension", "warning"],
    "braam": ["rumble", "tension", "impact"],
    "rumble": ["rumble", "tension"],
    "comedy": ["upbeat", "comic", "banter"],
    "meme": ["comic", "banter"],
    "funny": ["comic", "banter"],
    "whistle": ["comic", "slide"],
    "scratch": ["comic", "scratch", "transition"],
    "failhorn": ["comic", "fail", "banter"],
    "sucess": ["upbeat", "success", "payoff"],
    "success": ["upbeat", "success", "payoff"],
    "hiphop": ["upbeat", "groove"],
    "sad": ["sad", "emotional"],
    "crying": ["sad", "emotional"],
    "educational": ["neutral", "bed", "minimal"],
    "presentation": ["neutral", "bed"],
    "study": ["neutral", "minimal", "bed"],
    "normal": ["neutral", "bed"],
    "ambient": ["ambience", "bed"],
    "background": ["ambience", "bed"],
    "fire": ["ambience", "fire"],
    "crackling": ["ambience", "fire"],
    "cicadas": ["ambience", "night"],
    "clock": ["tick", "tension"],
    "ticking": ["tick", "tension"],
    "heartbeat": ["tension", "heartbeat"],
    "heart": ["tension", "heartbeat"],
    "gavel": ["legal", "stamp", "impact"],
    "cash": ["money", "ui"],
    "coin": ["money", "ui"],
    "bank": ["money", "foley"],
    "footsteps": ["foley", "footsteps"],
    "running": ["foley", "footsteps"],
    "walking": ["foley", "footsteps"],
    "door": ["foley", "door"],
    "laugh": ["vocal", "comic"],
    "laughter": ["vocal", "comic"],
    "gasp": ["vocal", "shock"],
    "shock": ["tension", "shock"],
    "yell": ["vocal", "angry"],
    "scream": ["vocal", "angry"],
    "screaming": ["vocal", "angry"],
}

SUBSTRING_SYNONYMS = {
    "explosion": ["explosion", "impact", "heavy", "collapse"],
    "bomb": ["explosion", "impact", "heavy", "collapse"],
    "blast": ["explosion", "impact", "heavy", "collapse"],
    "boomlong": ["boom", "impact", "heavy", "long"],
    "groundthud": ["thud", "impact", "heavy"],
    "heartbeat": ["heartbeat", "tension"],
}

HIGH_INTENSITY = {
    "heavy", "loud", "explosion", "bomb", "blast", "boom", "smash", "slam",
    "shatter", "scream", "screaming", "yell", "climax", "danger", "trailer",
    "dramatic", "braam", "shock", "electric", "shotgun", "failhorn", "demonic",
    "angry", "crazy", "police", "siren",
}
LOW_INTENSITY = {
    "light", "soft", "simple", "small", "single", "click", "tick", "pop",
    "bubble", "paper", "page", "pages", "rustle", "inhale", "exhale", "calm",
    "normal", "study", "sad", "educational", "ambient", "background", "cicadas",
    "fire", "crackling", "walking", "cloth", "searching", "wink", "satisfied",
}
AMBIENCE_KEYWORDS = {
    "ambient", "background", "cicadas", "crackling", "fire", "rain", "wind",
    "room", "city", "river", "suspense", "thriller", "mystery",
}


def probe_duration(path):
    """Measure exact duration in seconds using soundfile, falling back to ffprobe."""
    try:
        info = sf.info(path)
        if info.duration and info.duration > 0:
            return round(float(info.duration), 2)
    except Exception:
        pass
    try:
        r = subprocess.run(
            [
                "ffprobe", "-v", "error", "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1", path,
            ],
            capture_output=True,
            text=True,
            timeout=15,
        )
        if r.returncode == 0 and r.stdout.strip():
            return round(float(r.stdout.strip()), 2)
    except Exception:
        pass
    return 0.0


def infer_type(root_kind, subfolder, tokens, dur, stem_low=""):
    """Infer 'sfx', 'music', or 'ambience' from subfolder and asset characteristics."""
    sub = subfolder.lower()
    is_heartbeat_sfx = ("heartbeat" in stem_low or "flatline" in stem_low or ("heart" in tokens and "beat" in tokens))
    if root_kind == "music" or sub == "music":
        if dur < 20.0 or is_heartbeat_sfx:
            return "sfx"
        return "music"
    if root_kind in ("sfx", "ambience"):
        return root_kind
    if sub == "ambience":
        return "ambience"
    if sub == "ambience_and_story":
        if dur >= 8.0 and (tokens & AMBIENCE_KEYWORDS):
            return "ambience"
        return "sfx"
    if dur >= 15.0 and (tokens & {"cicadas", "rain", "wind", "fire", "ambient"}):
        return "ambience"
    return "sfx"


def infer_tags(atype, subfolder, stem, dur):
    """Infer descriptive tags from subfolder, filename tokens, and duration."""
    stem_low = stem.lower()
    words = [
        w for w in re.split(r"[^a-z0-9]+", stem_low)
        if w and not w.isdigit() and w not in STOP_WORDS
    ]
    tags = []
    sub_clean = subfolder.lower()
    if sub_clean in ("whooshes",):
        tags.extend(["whoosh", "transition"])
    elif sub_clean in ("impacts",):
        if not any(k in stem_low for k in ("squeak", "whiteboard", "marker")):
            tags.extend(["impact", "thud"])
    elif sub_clean in ("ui",):
        tags.append("ui")
    elif sub_clean in ("foley",):
        tags.append("foley")
    elif sub_clean in ("vocals",):
        tags.extend(["vocal", "vocal_sfx"])
    elif sub_clean in ("music",):
        tags.append("music")
    elif sub_clean in ("ambience", "ambience_and_story"):
        tags.append(atype)

    for w in words:
        tags.append(w)
        tags.extend(TAG_SYNONYMS.get(w, []))
    for sub_kw, extra_tags in SUBSTRING_SYNONYMS.items():
        if sub_kw in stem_low:
            tags.extend(extra_tags)

    if atype == "sfx":
        if "whoosh" in tags or "swoosh" in tags:
            tags.append("short" if dur <= 1.2 else "long")
        if ("impact" in tags or "thud" in tags) and "heavy" not in tags and "light" not in tags:
            tags.append("heavy" if dur >= 1.5 else "light")
    elif atype == "music" and "sad" not in tags and "tension" not in tags and "upbeat" not in tags:
        tags.append("neutral")

    return list(dict.fromkeys(tags))


def infer_intensity(tokens, stem_low, dur, atype):
    """Infer intensity 1 (low), 2 (medium), or 3 (high) from filename and duration."""
    if (tokens & HIGH_INTENSITY) or any(k in stem_low for k in ("explosion", "bomb", "blast", "boom")):
        return 3
    if tokens & LOW_INTENSITY:
        return 1
    if atype == "sfx" and dur >= 2.5 and ("riser" in tokens):
        return 3
    return 2


def make_id(rel_path, used_ids):
    """Create a deterministic unique ID from filename stem (disambiguating collisions)."""
    stem = os.path.splitext(os.path.basename(rel_path))[0].lower()
    slug = re.sub(r"[^a-z0-9]+", "_", stem).strip("_") or "asset"
    if slug not in used_ids:
        used_ids.add(slug)
        return slug
    parent = os.path.basename(os.path.dirname(rel_path)).lower()
    pslug = re.sub(r"[^a-z0-9]+", "_", f"{parent}_{slug}").strip("_")
    cand = pslug
    n = 2
    while cand in used_ids:
        cand = f"{pslug}_{n}"
        n += 1
    used_ids.add(cand)
    return cand


def collect_audio_files(lib_dir, extra_dirs):
    """Collect (rel_path, abs_path, root_kind, subfolder) tuples sorted deterministically."""
    found = []
    seen_abs = set()
    repo_root = os.path.dirname(os.path.abspath(lib_dir))

    for kind in ("sfx", "music", "ambience"):
        sub = os.path.join(lib_dir, kind)
        if not os.path.isdir(sub):
            continue
        for dp, _, fns in os.walk(sub):
            for fn in sorted(fns):
                if os.path.splitext(fn)[1].lower() not in AUDIO_EXTS:
                    continue
                ap = os.path.abspath(os.path.join(dp, fn))
                if ap in seen_abs:
                    continue
                seen_abs.add(ap)
                rel = os.path.relpath(ap, repo_root).replace("\\", "/")
                found.append((rel, ap, kind, kind))

    for ed in extra_dirs:
        if not os.path.isdir(ed):
            continue
        for dp, _, fns in os.walk(ed):
            for fn in sorted(fns):
                if os.path.splitext(fn)[1].lower() not in AUDIO_EXTS:
                    continue
                ap = os.path.abspath(os.path.join(dp, fn))
                if ap in seen_abs:
                    continue
                seen_abs.add(ap)
                rel = os.path.relpath(ap, repo_root).replace("\\", "/")
                rel_to_ed = os.path.relpath(dp, ed).replace("\\", "/")
                subfolder = rel_to_ed.split("/")[0] if rel_to_ed != "." else os.path.basename(ed)
                found.append((rel, ap, None, subfolder))

    found.sort(key=lambda item: item[0].lower())
    return found


def index_library(lib_dir="audio_library", extra_dirs=None):
    lib_abs = os.path.abspath(lib_dir)
    os.makedirs(lib_abs, exist_ok=True)
    for kind in ("sfx", "music", "ambience"):
        os.makedirs(os.path.join(lib_abs, kind), exist_ok=True)

    if extra_dirs is None:
        default_extra = os.path.join(os.path.dirname(lib_abs), "sound_design")
        extra_dirs = [default_extra] if os.path.isdir(default_extra) else []

    mpath = os.path.join(lib_abs, "manifest.json")
    existing = []
    if os.path.exists(mpath):
        with open(mpath, "r", encoding="utf-8-sig") as f:
            raw = json.load(f)
            if isinstance(raw, list):
                existing = raw

    by_path = {e.get("path", "").replace("\\", "/"): e for e in existing if isinstance(e, dict)}
    files = collect_audio_files(lib_abs, extra_dirs)
    used_ids = set()
    entries = []

    for rel, ap, root_kind, subfolder in files:
        prev = by_path.get(rel, {})
        stem = os.path.splitext(os.path.basename(rel))[0]
        if stem != stem.rstrip():
            print(f"WARN: trailing space before extension in audio filename (preserved exact path): {rel}")
        stem_low = stem.lower()
        tokens = {w for w in re.split(r"[^a-z0-9]+", stem_low) if w}
        dur = probe_duration(ap)
        atype = infer_type(root_kind, subfolder, tokens, dur, stem_low=stem_low)
        inferred_tags = infer_tags(atype, subfolder, stem, dur)
        prev_tags = prev.get("tags") if isinstance(prev.get("tags"), list) else []
        if any(k in stem_low for k in ("squeak", "whiteboard", "marker")):
            prev_tags = [t for t in prev_tags if t not in ("impact", "thud", "heavy")]
        merged_tags = list(dict.fromkeys(list(prev_tags) + inferred_tags))
        intensity = infer_intensity(tokens, stem_low, dur, atype)

        prev_id = prev.get("id")
        if prev_id and prev_id not in used_ids:
            aid = prev_id
            used_ids.add(aid)
        else:
            aid = make_id(rel, used_ids)

        loopable = prev.get("loopable")
        if loopable is None:
            loopable = atype in ("music", "ambience")

        entries.append({
            "id": aid,
            "path": rel,
            "type": atype,
            "tags": merged_tags,
            "intensity": intensity,
            "duration_s": dur,
            "source": "local",
            "license": "local",
            "reviewed": True,
            "has_vocals": False,
            "loopable": loopable,
            "last_used_video": prev.get("last_used_video"),
        })

    with open(mpath, "w", encoding="utf-8") as f:
        json.dump(entries, f, indent=2)

    return mpath, entries


def print_table(entries):
    if not entries:
        print("(no audio files found)")
        return
    headers = ("id", "type", "path", "duration_s", "tags", "intensity")
    rows = [
        (
            e["id"],
            e["type"],
            e["path"],
            f"{e['duration_s']:.2f}",
            ",".join(e["tags"]),
            str(e["intensity"]),
        )
        for e in entries
    ]
    widths = [max(len(h), *(len(r[i]) for r in rows)) for i, h in enumerate(headers)]
    fmt = " | ".join(f"{{:<{w}}}" for w in widths)
    print(fmt.format(*headers))
    print("-+-".join("-" * w for w in widths))
    for r in rows:
        print(fmt.format(*r))


def main():
    ap = argparse.ArgumentParser(description="Index local audio files into audio_library/manifest.json.")
    ap.add_argument("--lib", default="audio_library", help="path to audio_library directory")
    ap.add_argument("--extra", nargs="*", default=None, help="optional extra local audio folders to scan")
    a = ap.parse_args()
    mpath, entries = index_library(a.lib, extra_dirs=a.extra)
    print_table(entries)
    print(f"\nIndexed {len(entries)} local audio file(s) -> {mpath}")


if __name__ == "__main__":
    main()
`

---

## .agents/skills/audio-designer\scripts\mix_audio.py

`python
#!/usr/bin/env python3
"""
mix_audio.py - render audio_plan.json (+ voiceover .wav) into a mastered track.

All levels in the plan are in dB RELATIVE TO THE VOICEOVER:
  music/ambience are RMS-matched to the VO's speech RMS, SFX are peak-matched to the VO peak,
  then the plan's gain_db / bed_db / open_db offsets are applied.
Mastering is one FFmpeg two-pass loudnorm (-14 LUFS, -1.0 dBTP) at the very end.

Usage:
  python mix_audio.py audio_plan.json --vo voiceover.wav --out final_audio.wav
  python mix_audio.py audio_plan.json --vo voiceover.wav --out final_audio.wav \
         --video silent.mp4 --out-video final.mp4

Needs: numpy, scipy, soundfile, ffmpeg on PATH.
"""
import argparse
import json
import math
import os
import re
import subprocess
import sys
import tempfile
from fractions import Fraction

import numpy as np
import soundfile as sf
from scipy import signal

SR = 48000
TARGET_I = -14.0
TARGET_TP = -1.0


# ---------- helpers ----------
def db2g(db):
    return 10 ** (db / 20.0)


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def load(path):
    try:
        x, sr = sf.read(path, always_2d=True, dtype="float32")
    except Exception:
        fd, tmp = tempfile.mkstemp(suffix=".wav")
        os.close(fd)
        try:
            r = run(["ffmpeg", "-y", "-v", "error", "-i", path, "-ar", str(SR), "-c:a", "pcm_f32le", tmp])
            if r.returncode:
                raise RuntimeError(f"cannot decode {path}: {r.stderr}")
            x, sr = sf.read(tmp, always_2d=True, dtype="float32")
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)
    if x.shape[1] == 1:
        x = np.repeat(x, 2, axis=1)
    elif x.shape[1] > 2:
        x = x[:, :2]
    if sr != SR:
        f = Fraction(SR, sr).limit_denominator(1000)
        x = signal.resample_poly(x, f.numerator, f.denominator, axis=0).astype("float32")
    return x


def active_rms_db(x):
    """RMS (dB) over the active frames only, so silence does not drag the level down."""
    if len(x) == 0:
        return -60.0
    mono = x.mean(axis=1)
    hop = int(0.05 * SR)
    n = len(mono) // hop
    if n == 0:
        return 20 * math.log10(np.sqrt((mono ** 2).mean()) + 1e-9)
    p = (mono[: n * hop].reshape(n, hop) ** 2).mean(axis=1) + 1e-12
    db = 10 * np.log10(p)
    sel = p[db > db.max() - 35]
    if len(sel) == 0:
        return -60.0
    return float(10 * np.log10(sel.mean()))


def hp(x, f, order=2):
    if len(x) == 0:
        return x
    sos = signal.butter(order, f, "highpass", fs=SR, output="sos")
    return signal.sosfilt(sos, x, axis=0).astype("float32")


def lp(x, f, order=2):
    if len(x) == 0:
        return x
    sos = signal.butter(order, f, "lowpass", fs=SR, output="sos")
    return signal.sosfilt(sos, x, axis=0).astype("float32")


def peaking(x, f0, gain_db, q):
    if len(x) == 0:
        return x
    A = 10 ** (gain_db / 40)
    w0 = 2 * math.pi * f0 / SR
    alpha = math.sin(w0) / (2 * q)
    b = [1 + alpha * A, -2 * math.cos(w0), 1 - alpha * A]
    a = [1 + alpha / A, -2 * math.cos(w0), 1 - alpha / A]
    return signal.lfilter(b, a, x, axis=0).astype("float32")


def loop_to(x, n, xfade=1.5):
    if n <= 0 or len(x) == 0:
        return np.zeros((max(0, n), 2), dtype="float32")
    if len(x) >= n:
        return x[:n]
    xf = max(1, min(int(xfade * SR), len(x) // 2))
    out = x.copy()
    while len(out) < n:
        fo = np.linspace(1, 0, xf, dtype="float32")[:, None]
        out[-xf:] = out[-xf:] * fo + x[:xf] * (1 - fo)
        out = np.concatenate([out, x[xf:]])
    return out[:n]


def fade(x, fin, fout):
    if len(x) == 0:
        return x
    x = x.copy()
    a = min(int(fin * SR), len(x))
    b = min(int(fout * SR), len(x))
    if a > 0:
        x[:a] *= np.linspace(0, 1, a, dtype="float32")[:, None]
    if b > 0:
        x[-b:] *= np.linspace(1, 0, b, dtype="float32")[:, None]
    return x


def place(bus, x, start):
    if len(x) == 0:
        return
    s = int(round(start * SR))
    if s < 0:
        x = x[-s:]
        s = 0
    e = min(len(bus), s + len(x))
    if e > s:
        bus[s:e] += x[: e - s]


# ---------- ducking and silence drops ----------
def duck_curve(vo, n_total, attack=0.08, release=0.40, merge_gap=0.35, pad=0.05):
    """1.0 while the voiceover is speaking, 0.0 in pauses, smoothed (fast attack, slow release)."""
    mono = vo.mean(axis=1)
    hop = int(0.01 * SR)
    n = len(mono) // hop
    if n == 0:
        return np.zeros(n_total, dtype="float32")
    p = (mono[: n * hop].reshape(n, hop) ** 2).mean(axis=1) + 1e-12
    act = 10 * np.log10(p) > (active_rms_db(vo) - 22)
    idx = np.flatnonzero(act)
    gap = int(merge_gap / 0.01)
    merged = act.copy()
    for a, b in zip(idx[:-1], idx[1:]):
        if 1 < b - a <= gap:
            merged[a:b] = True
    pf = int(pad / 0.01)
    merged = np.convolve(merged.astype(float), np.ones(2 * pf + 1), "same") > 0
    ca = 1 - math.exp(-0.01 / attack)
    cr = 1 - math.exp(-0.01 / release)
    y, env = 0.0, np.zeros(n)
    for i, v in enumerate(merged):
        c = ca if v > y else cr
        y += c * (float(v) - y)
        env[i] = y
    t = (np.arange(n) + 0.5) * hop
    return np.interp(np.arange(n_total), t, env).astype("float32")


def drop_env(n, drops, ramp=0.015, release=0.08):
    """Hard silence drop: music/ambience go dead (15 ms ramp) and return after t_end."""
    env = np.ones(n, dtype="float32")
    r = int(ramp * SR)
    for d in drops:
        a = min(n, max(0, int(d["t_start"] * SR)))
        b = min(n, max(0, int(d["t_end"] * SR)))
        if b <= a:
            continue
        a0 = max(0, a - r)
        if a > a0:
            env[a0:a] = np.minimum(env[a0:a], np.linspace(1, 0, a - a0, endpoint=False, dtype="float32"))
        env[a:b] = 0
        b1 = min(n, b + int(d.get("release", release) * SR))
        if b1 > b:
            env[b:b1] = np.minimum(env[b:b1], np.linspace(0, 1, b1 - b, dtype="float32"))
    return env


# ---------- renderers ----------
def render_music(items, n, duck, vo_rms_db):
    bus = np.zeros((n, 2), dtype="float32")
    for m in items:
        dur_n = int(round((m["end"] - m["start"]) * SR))
        if dur_n <= 0:
            continue
        x = load(m["file"])
        x = x * db2g(vo_rms_db - active_rms_db(x))
        off = int(m.get("src_offset", 0) * SR)
        x = x[off:] if 0 < off < len(x) else x
        x = loop_to(x, dur_n, m.get("loop_xfade", 1.5))
        x = fade(x, m.get("in_fade", 0.5), m.get("out_fade", 1.0))
        x = hp(x, 35)
        x = peaking(x, 2000, m.get("eq_dip_db", -3.0), 0.7)

        start_s = m["start"]
        s = int(round(start_s * SR))
        if s < 0:
            x = x[-s:]
            s = 0
            start_s = 0.0
        if s >= n or len(x) == 0:
            continue
        avail = min(len(x), n - s)
        x = x[:avail]
        bed, opn = m.get("bed_db", -16.0), m.get("open_db", -8.0)
        d = duck[s: s + avail] if m.get("duck", True) else np.zeros(avail, dtype="float32")
        gain = 10 ** ((opn + (bed - opn) * d) / 20.0)
        place(bus, x * gain[:, None], start_s)
    return bus


def render_ambience(items, n, vo_rms_db):
    bus = np.zeros((n, 2), dtype="float32")
    for a in items:
        dur_n = int(round((a["end"] - a["start"]) * SR))
        if dur_n <= 0:
            continue
        x = load(a["file"])
        x = x * db2g(vo_rms_db - active_rms_db(x) + a.get("gain_db", -24.0))
        x = loop_to(x, dur_n, a.get("loop_xfade", 2.0))
        x = fade(x, a.get("in_fade", 1.5), a.get("out_fade", 1.5))
        x = hp(x, 40)
        if a.get("lowpass_hz"):
            x = lp(x, a["lowpass_hz"])
        place(bus, x, a["start"])
    return bus


def make_ir(length=0.45, seed=7):
    rng = np.random.default_rng(seed)
    n_ir = max(1, int(length * SR))
    t = np.arange(n_ir) / SR
    ir = rng.standard_normal(len(t)) * np.exp(-t / max(length / 5.0, 1e-4))
    return (ir / (np.abs(ir).max() + 1e-9)).astype("float32")


def render_sfx(items, n, vo_peak, seed=1):
    rng = np.random.default_rng(seed)
    ir_cache = {}
    bus = np.zeros((n, 2), dtype="float32")
    for s in items:
        x = load(s["file"])
        if len(x) == 0:
            continue
        pitch = float(s.get("pitch_pct", 0.0))
        if s.get("pitch_jitter_pct"):
            pitch += rng.uniform(-s["pitch_jitter_pct"], s["pitch_jitter_pct"])
        if pitch:
            ratio = max(0.25, min(4.0, 1.0 / max(0.1, 1.0 + pitch / 100.0)))
            f = Fraction(ratio).limit_denominator(1000)
            x = signal.resample_poly(x, f.numerator, f.denominator, axis=0).astype("float32")
        if s.get("max_len_s") and len(x) > int(s["max_len_s"] * SR):
            x = fade(x[: int(s["max_len_s"] * SR)], 0, 0.05)
        x = hp(x, 40)
        if s.get("lowpass_hz"):
            x = lp(x, s["lowpass_hz"])
        x = x * (vo_peak / (np.abs(x).max() + 1e-9)) * db2g(s.get("gain_db", -6.0))
        wet = float(s.get("reverb", 0.0))
        if wet > 0:
            rev_len = float(s.get("reverb_len_s", 0.45))
            if rev_len not in ir_cache:
                ir_cache[rev_len] = make_ir(rev_len)
            mono = x.mean(axis=1)
            tail = signal.fftconvolve(mono, ir_cache[rev_len])[: len(mono) + int(rev_len * SR)]
            dry = np.pad(mono, (0, len(tail) - len(mono)))
            mono = dry + wet * tail * 0.35
            x = np.stack([mono, mono], axis=1).astype("float32")
        if "pan" in s:
            mono = x.mean(axis=1)
            ang = (float(np.clip(s["pan"], -1, 1)) + 1) * math.pi / 4
            x = np.stack([mono * math.cos(ang), mono * math.sin(ang)], axis=1).astype("float32")
        align = s.get("align", "start")
        t = float(s["t"])
        if align == "peak":
            t -= int(np.abs(x).max(axis=1).argmax()) / SR
        elif align == "end":
            t -= len(x) / SR
        place(bus, x, t)
    return bus


# ---------- mastering ----------
def loudnorm_measure(path, i=TARGET_I, tp=TARGET_TP):
    r = run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af",
             f"loudnorm=I={i}:TP={tp}:LRA=11:print_format=json", "-f", "null", "-"])
    blocks = re.findall(r"\{.*?\}", r.stderr, re.S)
    if not blocks:
        raise RuntimeError("loudnorm measurement failed:\n" + r.stderr[-800:])
    return json.loads(blocks[-1])


def master(pre, out, tp=TARGET_TP):
    m = loudnorm_measure(pre, i=TARGET_I, tp=tp)
    af = (f"loudnorm=I={TARGET_I}:TP={tp}:LRA=11:measured_I={m['input_i']}:"
          f"measured_LRA={m['input_lra']}:measured_TP={m['input_tp']}:"
          f"measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    r = run(["ffmpeg", "-y", "-hide_banner", "-v", "error", "-i", pre, "-af", af,
             "-ar", str(SR), "-c:a", "pcm_s24le", out])
    if r.returncode:
        raise RuntimeError(r.stderr)
    f = loudnorm_measure(out, i=TARGET_I, tp=tp)
    return {
        "integrated_lufs": float(f["input_i"]),
        "true_peak_dbtp": float(f["input_tp"]),
        "lra": float(f["input_lra"]),
    }


# ---------- main ----------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("plan")
    ap.add_argument("--vo", help="voiceover wav (overrides plan meta.vo_path)")
    ap.add_argument("--out", default="final_audio.wav")
    ap.add_argument("--premaster", default=None, help="optional path to keep premaster WAV (defaults to temporary directory)")
    ap.add_argument("--no-vo-process", action="store_true", help="skip 80 Hz high-pass + 3:1 compression")
    ap.add_argument("--allow-vo-only", action="store_true", help="allow rendering even if music or sfx lists are empty")
    ap.add_argument("--video")
    ap.add_argument("--out-video", default="final.mp4")
    ap.add_argument("--tp", type=float, default=TARGET_TP, help="loudnorm target true peak dBTP")
    a = ap.parse_args()

    with open(a.plan, "r", encoding="utf-8") as f:
        plan = json.load(f)
    meta = plan.get("meta", {})
    vo_path = a.vo or meta.get("vo_path")
    if not vo_path:
        sys.exit("need --vo or meta.vo_path")
    if not os.path.exists(vo_path):
        sys.exit(f"missing voiceover file: {vo_path}")

    music_items = plan.get("music") or []
    amb_items = plan.get("ambience") or []
    sfx_items = plan.get("sfx") or []
    if not a.allow_vo_only:
        if not music_items:
            sys.exit("ERROR: audio_plan.json 'music' is empty (pass --allow-vo-only to override).")
        if not sfx_items:
            sys.exit("ERROR: audio_plan.json 'sfx' is empty (pass --allow-vo-only to override).")

    missing_files = []
    for grp_name, grp in (("music", music_items), ("ambience", amb_items), ("sfx", sfx_items)):
        for it in grp:
            fpath = it.get("file")
            if not fpath or not os.path.exists(fpath):
                missing_files.append(f"{grp_name}: {fpath}")
    if missing_files:
        sys.exit("ERROR: missing audio file(s) referenced in audio_plan.json:\n  " + "\n  ".join(missing_files))

    if not a.no_vo_process:
        fd, tmp = tempfile.mkstemp(suffix=".wav")
        os.close(fd)
        try:
            r = run(["ffmpeg", "-y", "-v", "error", "-i", vo_path, "-af",
                     "highpass=f=80,acompressor=threshold=-20dB:ratio=3:attack=10:release=150:makeup=2",
                     "-ar", str(SR), "-c:a", "pcm_f32le", tmp])
            if r.returncode:
                sys.exit(r.stderr)
            vo = load(tmp)
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)
    else:
        vo = load(vo_path)

    vo_rms_db = active_rms_db(vo)
    vo_peak = float(np.abs(vo).max())
    ends = [m["end"] for m in plan.get("music", [])] + [x["end"] for x in plan.get("ambience", [])]
    runtime = max([len(vo) / SR, meta.get("runtime_s", 0) + meta.get("tail_s", 0)] + ends)
    n = max(1, int(round(runtime * SR)))

    duck = duck_curve(vo, n)
    dropenv = drop_env(n, plan.get("silence_drops", []))
    music = render_music(plan.get("music", []), n, duck, vo_rms_db) * dropenv[:, None]
    amb = render_ambience(plan.get("ambience", []), n, vo_rms_db) * dropenv[:, None]
    sfx = render_sfx(plan.get("sfx", []), n, vo_peak, meta.get("seed", 1))

    mix = music + amb + sfx
    n_vo = min(len(vo), n)
    mix[:n_vo] += vo[:n_vo]
    peak = float(np.abs(mix).max())
    if peak > 0.98:
        mix *= 0.98 / peak
    if a.premaster:
        sf.write(a.premaster, mix, SR, subtype="FLOAT")
        result = master(a.premaster, a.out, tp=a.tp)
    else:
        with tempfile.TemporaryDirectory() as premaster_dir:
            premaster_path = os.path.join(premaster_dir, "premaster.wav")
            sf.write(premaster_path, mix, SR, subtype="FLOAT")
            result = master(premaster_path, a.out, tp=a.tp)
    speaking = duck > 0.95
    if speaking.any() and music.any():
        pw = (music[speaking] ** 2).mean() + 1e-12
        result["music_under_vo_db_rel_vo"] = round(float(10 * math.log10(pw)) - vo_rms_db, 1)
    result.update({
        "sfx_count": len(plan.get("sfx", [])),
        "silence_drops": len(plan.get("silence_drops", [])),
        "premaster_peak": round(peak, 3),
        "duration_s": round(runtime, 2),
    })

    creds = []
    for grp in ("music", "sfx", "ambience"):
        for it in plan.get(grp, []):
            if it.get("attribution") and it["attribution"] not in creds:
                creds.append(it["attribution"])
    creds += [c for c in plan.get("credits", []) if c not in creds]
    if creds:
        with open(os.path.splitext(a.out)[0] + "_credits.txt", "w", encoding="utf-8") as f:
            f.write("\n".join(creds) + "\n")

    with open(os.path.splitext(a.out)[0] + "_report.json", "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2)
    print(json.dumps(result, indent=2))

    if a.video:
        r = run(["ffmpeg", "-y", "-v", "error", "-i", a.video, "-i", a.out, "-map", "0:v", "-map", "1:a",
                 "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", a.out_video])
        if r.returncode:
            sys.exit(r.stderr)
        print("muxed ->", a.out_video)


if __name__ == "__main__":
    main()
`

