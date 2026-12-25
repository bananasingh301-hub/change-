---
name: script-writer
description: Write high-retention, TTS-safe spoken scripts for Mixed-Media Photorealistic DSLR videos (Format A Shorts 35-42s sweet spot / 45s cap and Format C Long-Form 8-10m; Format B retired) blending high-suspense emotional stakes (vivid 3-second hook, no artificial 8-12 word cap, zero leading dates, anti-suppression safety, hard ban on meta-filler) with unbroken clause-welded curiousmotions-style domino continuity (Format A 0:05-0:08 2-4 word causal pivot + ~0:20-0:25 midpoint twist beat, zero choppy standalone periods), Format C 5-chapter retention architecture (re-hooks every 90-120s), double-reversal punchline closers (not only... but...), 5-Micro-Detail Gate, zero-hashtag clean title & 3-part description packaging, polarizing pinned_comment.txt debate prompt, independent topic-script-director QA, seamless Format A replay loop, and reaction-only secondary TTS voices.
---

# Script Writer

Write high-retention, high-suspense, clause-welded TTS-safe spoken scripts strictly following `GEMINI.md` (Single Source of Truth).

## Step 1 - Format Durations & Hybrid Narrative Engine (Format B Retired)
- **Format A (Shorts, 9:16, 35–42s sweet spot / `<= 45s` hard cap, strictly under 60s):** **105–135 spoken words** total across narrator + character lines (tight enough to sustain `90%+` APV while preserving suspense, emotional stakes, and escalating payoff).
- **Format C (Long-Form, 16:9, 8–10 min):** **1,400–1,750 spoken words** structured across **5 escalating chapters** with a mandatory re-hook / tension spike every **90–120 seconds** (0:00 Instant Chaos -> 1:45 First Hidden Domino -> 3:30 Midpoint Reversal -> 5:30 Worst-Case Escalation -> 7:45 Double-Reversal Payoff).

**Non-Negotiable Hybrid Storytelling Rules (Suspense/Emotion + Unbroken Domino Chain):**
1. **Complete High-Suspense Contradiction / Emotion Hook (First 3 Seconds, No Artificial Word Cap):** Open with a punchy, complete, dramatized statement that puts real emotional stakes (danger, loyalty, ego, fear, power, survival, or absurd contradiction) on the table immediately. Exaggerate the tension vividly like a gripping storyteller—never a flat Wikipedia summary. Do **NOT** artificially compress the opener to 8–12 words if it hurts clarity. NEVER start with a date/year, NEVER explain away the twist in sentence 1, NEVER use `"shoot/shot/gun/kill"` trigger words in the opening 10 seconds, and NEVER put a question after every narration line.
2. **Hard Ban on Meta-Filler (Zero Announcer Delays):** **NEVER** write meta-filler lines like *"let me tell you in 20 seconds what actually happened"*, *"let me explain"*, *"here is what happens"*, or *"in this video"*. Jump straight from the opening hook into the physical domino chain.
3. **Format A Mandatory Retention Micro-Beats (`0:05–0:08` Pivot + `~0:20–0:25` Midpoint Twist):**
   - **`0:05–0:08` Causal Pivot (2–4 Words):** Drop a sharp 2–4 word causal pivot (e.g., *"Here's the catch..."*, *"Except it backfires..."*, *"Then physics wins..."*) right after the opening hook to lock viewers into the first hidden consequence.
   - **`~0:20–0:25` Midpoint Twist / Escalation Beat:** Flip or escalate the stakes past the midpoint so viewers cannot predict the ending and stay through the climax.
4. **Unbroken Clause-Welded Domino Chain (ZERO Choppy Standalone Periods):** Blend emotional suspense with `curiousmotions`-style breathless continuity—weld every story beat directly into the next using forward-pulling connectors (`because`, `so when`, `which is why`, `except`, `as soon as`, `then`, `until`, `and after`, `yet somehow`) so the viewer's brain never hits a dead full-stop exit.
   - **Cross-Interrupt Continuity:** Even after a `[CHARACTER]` reaction line, the very next `[NARRATOR: Puck]` line MUST grammatically continue the chain (e.g., `...frantically waved a white flag.` -> `[CHARACTER]` -> `Which should have ended it, except...`)—NEVER reset into a flat standalone summary sentence.
5. **Vivid Emotional Stakes + Double-Reversal Punchline Closer:** Dramatize the human stakes (panicked mistakes, fragile egos, escalating chaos) and close on a two-step ironic payoff (**`not only... but...`** or equivalent double-twist) that hits hard.
6. **5-Micro-Detail Gate & Independent `topic-script-director` QA Gate:** Include at least 5 concrete, verifiable micro-details from `topic_brief.md`. Do **NOT** self-grade — submit `script.txt`, zero-hashtag clean title/description packaging, and polarizing `pinned_comment.txt` to `.agents/plugins/honey-badger-qa/agents/topic-script-director.md` and revise until `VERDICT: APPROVED` before presenting to the user (`SCRIPT_GATE`).
7. **Seamless Replay Loop (Format A):** The final spoken line MUST grammatically and conceptually connect directly back into the opening line on replay.
8. **Mandatory Multi-Voice TTS (Reaction-Only Secondary Voices):** Every Format A Short MUST include **at least 1–2 distinct secondary character TTS voices** (`Charon`, `Fenrir`, `Kore`, `Aoede`) alongside `Puck` (**3+ in Format C**). Secondary voices MUST only speak when genuinely needed for brief, visceral in-scene character reactions or orders—they MUST NEVER explain facts or handle exposition (all storytelling stays with `[NARRATOR: Puck]`).

## Step 2 - Speaker-Tagged Script Format
- `[NARRATOR: Puck]` — Main high-suspense, unbroken-chain storyteller.
- `[CHARACTER: Charon — angry/deadpan/authority]` — Furious boss, ruler, officer, or official.
- `[CHARACTER: Fenrir — smug/shocked]` — Rival, panicked guard, passenger, or foil.
- `[CHARACTER: Kore]` or `[CHARACTER: Aoede]` — Female character roles.

## Step 3 - TTS-Safety, Zero-Hashtag Clean Packaging & Pre-Delivery Scrub
- Use ONLY `[NARRATOR: ...]` and `[CHARACTER: ...]` tags (`animlib.align_words_to_script` strips both speaker tags and `<short pause>` automatically).
- Spell out all numbers in spoken words; zero digits (`0-9`), zero symbols (`$ % & @ / #`), zero em/en-dashes inside spoken lines; explicitly disambiguate currency homophones so TTS and captions never confuse currency with weight.
- Save `script.txt`, clean packaging (title `< 55 chars` Format A / `<= 60 chars` Format C with **zero hashtags in title**, plus 3-part description: 1-line payoff tease + 1-line polarizing debate question + 3–5 hashtags at bottom), and `pinned_comment.txt` (1 sharp, polarizing emotional/dilemma debate prompt matching the description that drives viewers to pick a side or argue — keep viewer questions in the pinned comment, not after every narration line).
- Stage 3 Handoff: Synthesize via `text_to_speech:generate_speech` (`atempo=1.02–1.05` max), stitch via `tools/merge_vo.py` (`-15 LUFS`/chunk, `48 kHz` mono PCM, `<= 0.03s` Frame-0 lead, `<= 0.10s` final tail).
