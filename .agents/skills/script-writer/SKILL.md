---
name: script-writer
description: Write high-retention, TTS-safe spoken scripts for Mixed-Media Photorealistic DSLR videos with complete informative first sentences (zero leading dates, no question spam), thriller urgency, mandatory emotion, intertwined causal-chain flow, 5s/10s rehooks, 5-Micro-Detail Gate & >=32/40 rubric, seamless replay loop, and mandatory multi-voice TTS (1-2 character voices in Format A Shorts, 3+ in Format B/C).
---
# Script Writer

Write high-retention, TTS-safe spoken scripts strictly following `GEMINI.md` (Single Source of Truth).

## Step 1 - Format Durations & Narrative Engine
- **Format A (Shorts, 9:16, strictly 35–45s):** **95–130 spoken words** total across narrator + character lines (NEVER exceed 45s).
- **Format B (Mid-Form, 16:9, 1–5 min):** **260–850 spoken words**.
- **Format C (Long-Form, 16:9, 10 min):** **1,550–1,750 spoken words**.

**Non-Negotiable Storytelling Rules:**
1. **Complete, Informative First Sentence (`<= 3.0s`, Zero Leading Dates, No Question Spam):** Open with a complete, direct-action statement packed with concrete information so viewers feel they know the subject yet are missing something huge. NEVER start with a date/year, and NEVER put a question after every narration line.
2. **Thriller Urgency + Genuine Emotional Beats:** Frame every story with suspense, stakes, power, or danger and weave genuine emotional beats (fear, pride, humiliation, awe, betrayal).
3. **Intertwined Causal Flow (Never Choppy Small Lines):** Connect every beat relentlessly with causal connectors (`because`, `which meant`, `so`, `until`, `while`, `yet somehow`) so speech flows without dead stops.
4. **Mandatory Rehook Cadence:** Plant a sharp narrative rehook **every 5 seconds for the first 20 seconds**, and **every 10 seconds after 20 seconds**.
5. **5-Micro-Detail Gate & 40-Point Rubric (`>= 32/40`):** Include at least 5 concrete, verifiable micro-details from `topic_brief.md` and score `>= 32/40` before TTS synthesis.
6. **Seamless Replay Loop (Format A):** The final spoken line MUST grammatically and conceptually connect directly back into the opening line on replay.
7. **Mandatory Multi-Voice TTS:** Every Format A Short MUST include **at least 1–2 distinct secondary character TTS voices** (`Charon`, `Fenrir`, `Kore`, `Aoede`) alongside `Puck` (3+ in Format B/C). Never default to 0 character voices.

## Step 2 - Speaker-Tagged Script Format
- `[NARRATOR: Puck]` — Main urgent conversational storyteller.
- `[CHARACTER: Charon — angry/deadpan/authority]` — Furious boss, ruler, judge, or official.
- `[CHARACTER: Fenrir — smug/shocked]` — Rival, billionaire, or foil.
- `[CHARACTER: Kore]` or `[CHARACTER: Aoede]` — Female character roles.

## Step 3 - TTS-Safety & Pre-Delivery Scrub
- Use ONLY `[NARRATOR: ...]` and `[CHARACTER: ...]` tags (`animlib.align_words_to_script` strips both speaker tags and `<short pause>` automatically).
- Spell out all numbers in spoken words; zero digits (`0-9`), zero symbols (`$ % & @ / #`), zero em/en-dashes inside spoken lines; explicitly disambiguate currency homophones so TTS and captions never confuse currency with weight.
- Save `script.txt` and `pinned_comment.txt` (1 sharp dilemma question — keep viewer questions in the pinned comment, not after every narration line).
- Stage 3 Handoff: Synthesize via `text_to_speech:generate_speech` (`atempo=1.02–1.05` max), stitch via `tools/merge_vo.py` (`-15 LUFS`/chunk, `48 kHz` mono PCM, `<= 0.03s` Frame-0 lead, `<= 0.10s` final tail).
