---
name: script-writer
description: Write high-retention, emotion-first, TTS-safe spoken scripts for Mixed-Media Photorealistic DSLR videos with clear, complete contradiction/emotion hooks (no artificial 8-12 word cap, zero leading dates, no question spam), natural emotion-driven engagement (no forced thriller urgency or 5s rehook clutter), causal escalation, 5-Micro-Detail Gate, independent topic-script-director QA, seamless replay loop, and mandatory multi-voice TTS (reaction-only secondary voices).
---
# Script Writer

Write high-retention, emotion-first, TTS-safe spoken scripts strictly following `GEMINI.md` (Single Source of Truth).

## Step 1 - Format Durations & Narrative Engine
- **Format A (Shorts, 9:16, strictly 35–45s):** **95–130 spoken words** total across narrator + character lines (NEVER exceed 45s).
- **Format B (Mid-Form, 16:9, 1–5 min):** **260–850 spoken words**.
- **Format C (Long-Form, 16:9, 10 min):** **1,550–1,750 spoken words**.

**Non-Negotiable Storytelling Rules:**
1. **Complete Contradiction / Emotion Hook (No Artificial Word Cap, Zero Leading Dates, No Question Spam):** Open with a sharp, complete, concrete direct-action statement that immediately triggers the viewer's pre-existing emotion (hate, love, fear, amusement, curiosity, or overthinking) or drops a vivid contradiction. Do **NOT** artificially compress the opener to 8–12 words if it makes the hook vague—use as many words as needed to make the scenario instantly visual and clear. NEVER start with a date/year, NEVER explain away the twist in sentence 1, and NEVER put a question after every narration line.
2. **Natural Emotion-Driven Engagement (No Forced Thriller Urgency):** Do NOT force fake thriller melodrama onto comedic, relatable, or absurd topics. Match the tone to the topic's real emotion (relatable annoyance, deadpan absurdity, playful overthinking, awe) so the script sounds sharp and human.
3. **2–3 Clean Causal Escalations (No 5s Rehook Clutter):** Skip robotic 5-second rehook checklists. Connect 2–3 escalating beats (setup -> weird twist -> unforgettable payoff) with smooth causal flow (`because`, `which meant`, `so`, `until`, `while`, `yet somehow`) so speech never feels choppy or over-stuffed.
4. **5-Micro-Detail Gate & Independent `topic-script-director` QA Gate:** Include at least 5 concrete, verifiable micro-details from `topic_brief.md`. Do **NOT** self-grade — submit `script.txt` and `pinned_comment.txt` to `.agents/plugins/honey-badger-qa/agents/topic-script-director.md` and revise until `VERDICT: APPROVED` before presenting to the user (`SCRIPT_GATE`).
5. **Seamless Replay Loop (Format A):** The final spoken line MUST grammatically and conceptually connect directly back into the opening line on replay.
6. **Mandatory Multi-Voice TTS (Reaction-Only Secondary Voices):** Every Format A Short MUST include **at least 1–2 distinct secondary character TTS voices** (`Charon`, `Fenrir`, `Kore`, `Aoede`) alongside `Puck` (3+ in Format B/C). Secondary voices MUST only speak when genuinely needed for brief, in-scene character reactions or dialogue—they MUST NEVER explain facts or handle exposition (all storytelling stays with `[NARRATOR: Puck]`).

## Step 2 - Speaker-Tagged Script Format
- `[NARRATOR: Puck]` — Main engaging conversational storyteller.
- `[CHARACTER: Charon — angry/deadpan/authority]` — Furious boss, ruler, teacher, or official.
- `[CHARACTER: Fenrir — smug/shocked]` — Rival, billionaire, or foil.
- `[CHARACTER: Kore]` or `[CHARACTER: Aoede]` — Female character roles.

## Step 3 - TTS-Safety & Pre-Delivery Scrub
- Use ONLY `[NARRATOR: ...]` and `[CHARACTER: ...]` tags (`animlib.align_words_to_script` strips both speaker tags and `<short pause>` automatically).
- Spell out all numbers in spoken words; zero digits (`0-9`), zero symbols (`$ % & @ / #`), zero em/en-dashes inside spoken lines; explicitly disambiguate currency homophones so TTS and captions never confuse currency with weight.
- Save `script.txt` and `pinned_comment.txt` (1 sharp emotional/dilemma question — keep viewer questions in the pinned comment, not after every narration line).
- Stage 3 Handoff: Synthesize via `text_to_speech:generate_speech` (`atempo=1.02–1.05` max), stitch via `tools/merge_vo.py` (`-15 LUFS`/chunk, `48 kHz` mono PCM, `<= 0.03s` Frame-0 lead, `<= 0.10s` final tail).
