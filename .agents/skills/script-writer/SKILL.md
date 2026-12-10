---
name: script-writer
description: Write high-retention, TTS-safe spoken scripts for kinetic mixed-media explainer videos using tight literal cause-and-effect storytelling (third-person for true stories, second-person "you" for hypotheticals/brain glitches), <= 3-second open-loop hooks with zero leading dates, 8-16 word TTS-breath sentences at a natural 2.7-3.0 wps cadence, mandatory midpoint re-hooks, Show-Don't-Duplicate visual economy, verified facts only, and <= 10-word deadpan mic-drop closers. Output raw TTS-ready paragraphs saved as script.txt.
---
# Script Writer

Write high-retention, TTS-safe spoken scripts engineered for **kinetic mixed-media animation** (moving vehicles, acting characters, real physical props, and crisp UI/data reveals). Output **100% raw spoken paragraphs only** — zero headers, zero chapter titles, zero bold labels, zero beat tags, zero camera/lighting metadata, and zero JSON. Ready to copy-paste straight into a voice generator.

## Step 1 - Choose Format & Narrative POV

- **Format A (Short-Form, 40–60s):** 115–180 spoken words (**~2.7–3.0 words/sec** — punchy, clear, natural storyteller cadence that lets jokes and visuals breathe without sounding rushed).
- **Format B (Mid-Form, 3–5 min):** 450–850 spoken words (~2.5–2.8 words/sec).
- **Format C (Long-Form, 10–15 min):** 1,500–2,600 spoken words (~2.5–2.8 words/sec).

**POV Lock (Match the Topic):**
- **True Stories / Real-World Incidents / History / Blunders:** Use tight **third-person character storytelling** (*"A worker in Chile checked his paycheck and found..."*, *"A man booked one first class ticket and ate free for a year..."*). Chain every beat causally with `because`, `so`, `but when`, `until`, `however`.
- **Hypotheticals / Survival Math / Universal Brain Glitches:** Use **second-person `"you"`** immersion.

## Step 2 - Apply Universal Script Rules (All Formats)

1. **Raw Spoken Script Only:** Clean narration paragraphs ready for direct TTS paste. Zero headers, bold labels, or JSON.
2. **Zero Leading Dates + <= 3-Second Open-Loop Hook:**
   - **HARD BAN ON LEADING DATES:** NEVER open sentence 1 with a year or date (*"In nineteen sixty-four..."*, *"Back in nineteen eighty-six..."*). If a year matters, weave it in naturally *after* the hook lands — or omit it in Shorts.
   - **Open-Loop Withhold Rule:** Drop straight into the absurd action, stakes, or number in `<= 3 seconds` while **withholding the "how" or final twist** so Sentence 1 opens an unresolved curiosity loop instead of spoiling the payoff upfront.
   - **Banned Openings:** Never open with *"Have you ever wondered..."*, *"At three AM..."*, *"Did you know..."*, *"This is the story of..."*, or a year/date.
3. **TTS Breath & Scene-Boundary Rhythm (`8–16 words` per sentence):**
   - Keep sentences crisp at **`8–16 spoken words`** ending in clean periods so every sentence maps naturally to 1–2 visual beats.
   - **Ban 25-word run-on compound sentences:** Long unpunctuated runs prevent `Puck` TTS from taking clean breaths, causing awkward mid-sentence video cuts and cross-cut subtitle bleed.
4. **Mandatory Midpoint Re-Hook (45–50% Runtime Escalation):**
   - Every sentence must directly trigger the next (`because / so / but when / until / however`).
   - Right around **45–50% of runtime** (`~0:18–0:28` in a Short), hit a sharp **complication, reversal, or escalation** (*"Except..."*, *"But then..."*, *"Until the airline checked..."*) so retention never flatlines in the middle.
   - Ban generic hype filler (*"Pretty interesting, right?"*, *"Wait, it gets even crazier"*, *"And this is where things get wild"*) and crutches (*"How do you even..."*, *"sitting right in front of you"*).
5. **Show-Don't-Duplicate Visual Economy (BAN Clipart Similes):**
   - Every beat must ground cleanly in literal, stageable physical actions, moving subjects, character reactions, or crisp UI/data reveals.
   - **Never over-narrate what the screen already shows:** Avoid wooden audio-description (*"He opened a brown leather suitcase filled with stacked paper bills"*). Let the visuals and UI cards display exact props, counts, and labels while the voice carries motive, tension, stakes, and irony.
   - **HARD BAN ON FORCED CLIPART SIMILES:** Never write cheesy metaphors like *"like a walk-in meat locker"* or *"like stubborn wine corks"* that force random floating clipart onto the screen.
6. **TTS-Safe Text Only:** Write every number phonetically in spoken words. Zero digits (`0-9`), zero symbols (`$ % & @ / #`), and zero em-dashes or en-dashes. Use only periods, commas, and question marks.
7. **Verified Facts & Quotes Only:** Zero made-up pop-science myths, zero vague AI filler (*"doctors have documented cases"*, *"scientists say"*), and zero invented dialogue. Use real names, places, institutions, and verified numbers from `topic_brief.md`.
8. **Dry Wit — Never Forced Slop:** Let the absurdity of the real facts carry the comedy. Include at most 1–2 razor-sharp deadpan observations in a Short (or per arc in long-form) — never interrupt narrative momentum with corny jokes.
9. **Deadpan Mic-Drop or Seamless Loop Closer (`<= 10 words`, Zero PSA Endings):**
   - Hard ban on morals, advice, or *"Science is crazy!" / "Now you know!" / "To this day..."*.
   - End on a punchy final sentence of **`<= 10 words`** — either a dry ironic aftermath or a seamless loop-back line into Sentence 1 to trigger rewatches.

## Step 3 - Final Pre-Delivery Scrub

Before saving `script.txt`, verify every item:
- Zero headers, labels, digits (`0-9`), symbols (`$ % & @ / #`), or em/en-dashes.
- Format A word count stays within `115–180 words` (`~2.7–3.0 wps`, never rushed).
- Sentence 1 has NO leading date/year, lands in `<= 3 seconds`, and opens an unresolved curiosity loop without spoiling the twist.
- Sentences stay crisp (`8–16 words` with clean periods) so `Puck` breathes cleanly at scene boundaries with zero mid-sentence cut traps.
- Clear midpoint re-hook / reversal lands around 45–50% of the script.
- Zero clipart similes and zero wooden audio-description of props the visuals already show.
- Final sentence is `<= 10 words`, deadpan or seamless-loop, with zero PSA/moralizing endings.
