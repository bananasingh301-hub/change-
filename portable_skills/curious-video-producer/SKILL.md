---
name: curious-video-producer
description: End-to-end producer for Mixed-Media Kinetic Collage YouTube videos across Format A Shorts (35-45s, 9:16), Format B Mid-Form (1-5 min, 16:9), and Format C Long-Form (10 min, 16:9) using the Visceral Direct-Action Hook + Flexible Power-Anchor Reveal (S1 or S2-4) + Breathless Causal-Chain + Natural-Only Character Interrupts format, compulsory 3D motion cards, dynamic mood-matched BGM switching, the live GitHub engine (bananasingh301-hub/change-), and Google Drive asset/audio bus. Use whenever the user or Antigravity asks to produce a Short, Mid-Form, or Long-Form video, run Curious Video Producer Phase 1 (topic research, high-stakes causal-chain script, multi-speaker voiceover, shot list QA, prompts.json) or Phase 2 (fetch raw assets and audio_library from Drive, chroma key, animate, visual QA, master audio, deliver MP4).
---
# Curious Video Producer

Produces publication-ready Mixed-Media Kinetic Collage YouTube videos across all three formats—**Format A Shorts (35–45s, 9:16)**, **Format B Mid-Form (1–5 min, 16:9, every 2 days)**, and **Format C Long-Form (10 min, 16:9, every 4 days)**—using the finalized **Visceral Direct-Action Hook + Flexible Power-Anchor Reveal + Breathless Causal-Chain + Natural-Only Character Interrupts** format, cloning the live `bananasingh301-hub/change-` repository fresh in every session and using Google Drive as the asset and audio bridge.

## When to Use

- The user or Antigravity asks to produce a Format A Short (35–45s), Format B Mid-Form (1–5 min), or Format C Long-Form (10 min), or run `curious-video-producer` Phase 1.
- The user or Antigravity confirms Google Flow images are uploaded to Google Drive and asks to run Phase 2 to animate, QA, mix audio, and deliver the final MP4.

## Core Channel Pillars & Non-Negotiable Rules

1. **Three Tier-1 High-Stakes Heavyweight Pillars (Advertiser-Safe):**
   - **Billionaire & Founder Egos, Feuds & Obsessions** (visceral spite, rivalries, or unhinged obsessions—e.g., Ferrari vs. Lamborghini, Howard Hughes, Henry Ford—never dry real-estate or paperwork trivia).
   - **Rulers, Dictators & Historical Legends Doing Unhinged Things** (e.g., Julius Caesar, Napoleon, Cleopatra, Genghis Khan, Kim Jong Il — keep framing advertiser-safe and avoid YouTube yellow-icon triggers).
   - **High-Stakes Survival, Betrayal & Wild History Colliding With an Iconic Event or Figure** — an unknown protagonist is welcome **ONLY** when they collide with a massive historical event, legendary place, or famous figure with instant visceral stakes (e.g., Tsutomu Yamaguchi between Hiroshima and Nagasaki). **HARD BAN** on boring real-estate deals, dry corporate trivia, or faceless PR stunts about random employees.
2. **HARD BAN on Science, Science History & Scientists (Everyday Science Exception Only):** Never pitch science topics, science history, lab discoveries, or stories about scientists (no Einstein, Tesla, astronomy, physics, or academic science). The **only** exception is **everyday science** tied directly to relatable everyday life or objects.
3. **Flexible Anchor Reveal Timing (Sentence 1 OR Delayed Reveal in Sentences 2–4):** Never hardcode a famous name into Sentence 1. Open on visceral physical action (either an intriguing unknown protagonist with the heavyweight person/place/event revealed in **Sentences 2–4** for a second retention spike, OR directly on the power figure when the contrast itself is instant shock/comedy).
4. **Never Repeat a Covered Topic:** Always check `covered_topics.md` before pitching or scripting. Once a topic is produced, log it in `covered_topics.md` and never cover it again.
5. **Smart Saturation Filter (3 Keyword Searches):** Run 3 distinct keyword searches per topic via `youtube_research.py`. Drop the topic ONLY if **more than 2 (`> 2`) animated/explainer Shorts** on that exact angle were published **within the last 6 months (0.5 years)**. Older videos (`> 6 months` / `> 1 year`) or non-animated news clips do not disqualify a topic.
6. **House Script Format (Visceral Hook + Breathless Causal-Chain + Natural-Only Character Voices):**
   - **Direct-Action Frame-0 Hook (`<= 3.0s`):** Zero leading dates or passive bio warmups; open straight into high-stakes physical action.
   - **Breathless Causal-Chain Glue:** Link beats relentlessly (`because`, `which meant`, `so`, `as soon as`, `until`, `while`, `yet somehow`) so viewers never hit choppy period-stops.
   - **Natural-Only Character Interrupts (`0–2` max per Short — NEVER Forced):** Only switch to a secondary TTS voice (`Charon`, `Fenrir`, `Kore`, `Aoede`) when a real person in the story has an authentic, high-impact spoken moment (4–10 words) that seamlessly propels the next beat. Never jam in fake bystander filler just to hit a quota.
7. **Cohesive Editorial World & Compulsory 3D Motion Cards:**
   - Do not drop random 2D stickman characters into the editorial collage world where they clash (`0` stickman scenes by default in Format A; optional `0..3` in Format B and `0..6` in Format C only if visually unified).
   - **Compulsory 3D Text Boxes / Motion Cards:** Every motion card (`doc_card`, `flip_counter`, `price_tag`, `comic_bubble`, `phone_ui`, `calendar_flip`, `calendar_grid`, `vs_split`) MUST render with the compulsory 3D extruded bevel, perspective tilt, and soft elevated drop shadow (enforced automatically by `card_3d.py` in `render.py`; flat 2D boxes are strictly banned). Keep cards sparse—only key numeric/diegetic beats, never spamming a text box on every scene.
8. **Handcrafted / No-Slop Policy & Pre-Publish Hygiene:**
   - Keep all Google Flow plates visibly **paper-textured and editorial** (halftone, collage grain—never photorealistic depictions of real people/events) so uploads remain cleanly under YouTube `AI use: No`.
   - Store Pixabay `.txt` Content ID license certificates in `audio_library/licenses/` (or use safelisted Epidemic Sound).
   - Upload every video **Unlisted** first to clear YouTube Studio Copyright Check before publishing.
   - Pin **one sharp dilemma question** in the comments on every upload instead of generic "subscribe" pleas.

## Steps

### Phase 0: Clone Live Engine (Always First in a New Chat)

Clone `https://github.com/bananasingh301-hub/change-` into `repos/change-` inside the sandbox workspace:

```bash
git clone --depth 1 https://github.com/bananasingh301-hub/change- repos/change-
```

Read `GEMINI.md`, `PIPELINE_WORKFLOW.md`, `honey_badger_brand/style_lock.md`, `honey_badger_brand/SCENE_DIRECTOR_CHECKLIST.md`, `honey_badger_brand/animation_pipeline.md`, `covered_topics.md`, and `.agents/skills/*/SKILL.md` directly from the cloned repo.

### Phase 1: Pre-Production, Multi-Voice Audio & Prompt Batch

1. **Topic Selection:** Check `covered_topics.md`, apply the 3 High-Stakes Heavyweight Pillars (ban science/science history/scientists except everyday science, plus dry real-estate/corporate fluff), and run `youtube_research.py` (3 keyword searches; drop only if `> 2` animated/explainer Shorts posted within the last 6 months). Assign slug `YYYY-MM-DD_<slug>`.
2. **Script Writing:**
   - **Format A (Shorts, 9:16):** Strictly **35–45 seconds** (**95–130 spoken words** total across narrator + character lines, NEVER over 45s). Zero leading dates. Launch straight into visceral physical action, reveal the heavyweight person/place/event cleanly in Sentence 1 or Sentences 2–4, chain beats with relentless causal-chain glue, and include **0–2 natural `4–10 word` character interrupts ONLY when authentic** (`[NARRATOR: Puck]`, `[CHARACTER: Charon|Fenrir|Kore|Aoede]`).
   - **Format B (Mid-Form, 16:9):** **1–5 minutes** (~260–850 words).
   - **Format C (Long-Form, 16:9):** **10 minutes** (~1,550–1,750 words; ideal for 8+ min mid-roll ads and bundling 3–4 related stories).
   - TTS-safe spelled-out numbers, zero LLM clichés, high stakes & vivid micro-details. Save `script.txt` and `pinned_comment.txt`.
3. **Human-Tuned Voiceover Generation:** Synthesize each speaker chunk via `text_to_speech:generate_speech` (`en-US`):
   - **Narrator (`Puck`):** `"Natural, dry, human conversational storyteller, like a witty friend telling an unbelievable true story, relaxed clear phrasing with natural micro-pauses and subtle vocal emphasis, never robotic or announcer-like"`.
   - **Character Voices (`Charon`, `Fenrir`, `Kore`, `Aoede` — when present):** Match each bracketed acting cue (angry/scoffing boss, smug rival, deadpan judge) with snappy, natural delivery.
   - Use inline `<short pause>` tags before punchlines where needed, cap any FFmpeg speedup at `atempo=1.02–1.05`, and stitch all chunks with `tools/merge_vo.py` (`-15 LUFS` per-chunk loudness matching, `<= 0.03s` Frame-0 lead, `<= 0.10s` final tail, 48 kHz mono PCM `voiceover.wav`).
4. **Line-to-Scene Direction & Gatekeeper QA (Subagent 1):** Build every scene (`2.0–2.5s` for Format A) with direct-action, zero-confusion first-3-second visuals, **Character-Speaking Beat Sync** (hard-cut to a tight `1.4–2.0x` shot + expression swap + optional 2–4 word `comic_bubble` whenever a character voice speaks), real pixel `neck_uv` head pinning, dynamic zooms up to `2.4x` (including panoramic multi-zone contrast reveals), sparse 3D motion cards, and visibly paper-textured editorial plates. Spawn `@shot-list-gatekeeper` to audit before emitting prompts.
5. **Emit `prompts.json` & Stop for Asset Handoff:** Output Drive target `Video_Pipeline/projects/<slug>/raw_assets/` and `prompts.json` (`#FF00FF` chroma background for non-plate cutouts, paper-textured editorial style for all plates). Wait for upload confirmation.

### Phase 2: Fetch from Drive, Animate, Visual QA & Audio Master

1. **Fetch Assets:** Pull raw assets from Drive `Video_Pipeline/projects/<slug>/raw_assets/` and `Video_Pipeline/audio_library/manifest.json`.
2. **Prepare Plates & Key Sprites:** Clean watermarks (`watermark_remover.py`), size plates to `1080x1920` (Format A) or `1920x1080` (Format B/C), key `#FF00FF` cutouts (`chroma.py key`), slice head sheets (`asset_qc.py slice-grid`), and verify `qc_01_heads_grid.png` and `qc_02_rig_mounts.png` (Stage 7.5).
3. **Build Blueprint & Render:** Write `animation_blueprint.json` (`use_neck_uv: true`, `lock_camera: true`, scene-locked subtitles via `build_subtitles.py --blueprint`, sparse compulsory-3D motion cards), pass `validate_blueprint.py` (`0 error(s)`), and render `silent.mp4` via `render.py` (which enforces `card_3d.py` automatically).
4. **Audio Master (`mix_audio.py`):** Select mood-matched tracks from `audio_library/manifest.json` and **switch tracks cleanly via `0.30–0.40s` crossfade or right after a `silence_drops` beat when the narrative mood pivots** (1–2 tracks on Format A Shorts, 2–3 on Format B, 4–6 on Format C). Mix at clearly audible defaults (`bed_db: -11.5`, `open_db: -8.0`, `eq_dip_db: -2.8` at `2200 Hz`, `Q = 0.8`, master `-14.0 ± 0.5 LUFS`, `<= -1.0 dBTP`), output `final_audio_report.json`, and verify Pixabay `.txt` certificates in `audio_library/licenses/` or Epidemic Sound safelist.
5. **Stage 9.5 Full-Video Visual QA (Subagent 2 — HARD BLOCKER):** Run `qa_sheets.py --full-video`, inspect every scene's 25%/75% frames via `view_file` against the spoken line (especially the first 3 seconds and every character-speaking beat), and fix any defect before delivery.
6. **Deliver & Pre-Publish Checklist:** Upload `final_<slug>.mp4` to Drive `Video_Pipeline/outbox/`, present via `google:show_file`, log the topic in `covered_topics.md`, and include the pinned dilemma comment + Unlisted upload reminder.

## Gotchas

- Never touch or list any GitHub repository other than `bananasingh301-hub/change-`.
- Format A Shorts must NEVER exceed 45 seconds (`35–45s`, `95–130 words` strict); Format C targets `10 minutes`.
- Never pitch science, science history, or scientists unless strictly everyday science.
- Never force fake character-voice filler lines—use 0–2 character voices strictly when natural and authentic.
- Never render flat 2D text boxes or spam a text box on every scene.
- Never upload a topic already listed in `covered_topics.md`.
