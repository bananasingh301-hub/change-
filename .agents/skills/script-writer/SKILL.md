---
name: script-writer
description: Write high-retention, TTS-safe spoken scripts for kinetic mixed-media explainer videos across Format A Shorts (strictly 35-45s), Format B Mid-Form (1-5 min), and Format C Long-Form (10 min) using deadpan snowball storytelling, zero leading dates, <= 3-second (7-11 word) direct-action hooks, human-paced narration, verified facts only, currency-safe TTS phrasing, and <= 10-word gut-punch snap-cut or loop closers. Output raw TTS-ready paragraphs saved as script.txt.
---
# Script Writer

Write high-retention, TTS-safe spoken scripts engineered for **kinetic mixed-media storytelling** (visualizable absurd micro-details, acting characters, crisp UI/data reveals, and deadpan comedic irony). Output **100% raw spoken paragraphs only** — zero headers, zero chapter titles, zero bold labels, zero beat tags, zero camera/lighting metadata, and zero JSON. Ready to copy-paste straight into a voice generator.

## Step 1 - Format, Pacing & Narrative Engine

- **Format A (Short-Form, strictly 35–45s):** 95–130 spoken words (**~2.6–2.9 words/sec** — NEVER exceed 45 seconds; punchy, human-paced deadpan storytelling with zero bloat).
- **Format B (Mid-Form, 1–5 min, every 2 days):** 260–850 spoken words (~2.6–2.8 words/sec).
- **Format C (Long-Form, 10 min target, every 4 days):** 1,550–1,750 spoken words (~2.6–2.8 words/sec; ideal for 8+ min mid-roll ads or bundling 3–4 related stories under one cohesive theme).

**The Deadpan Snowball Engine (BAN Choppy AI Summaries, Legal Jargon & Forced Slang):**
- **Simple, Everyday Visual English (Zero Corporate/Legal Jargon):** Write the way a sharp friend actually speaks. Never use stiff words like *"revenue integrity unit"*, *"paragraph twelve"*, *"revoking"*, or *"companion pass"* — translate them into plain, vivid speech (*"a secret team"*, *"banning him for life"*, *"bring a guest on every flight"*).
- **Deadpan Over Slang:** Never force cringe internet slang or try-hard profanity. Deliver absurd, outrageous true facts completely straight-faced—the contrast between the calm narrator and the unhinged behavior is what makes it hit.
- **Unstoppable Causal Snowball Flow:** Chain beats relentlessly with natural storytelling connectors (`so`, `because`, `which is why`, `except`, `then`, `whenever`, `on top of that`, `once`, `and when`) so the viewer's brain never hits a dead stop.
- **Hyper-Specific Visualizable Micro-Details (THE #1 RULE):** Stack **5–8 concrete, ridiculous, instantly drawable micro-details** back-to-back so every clause hands the animator a clear visual gag.

## Step 2 - Universal Script Rules (All Formats)

1. **Raw Spoken Script Only:** Clean narration paragraphs ready for direct TTS paste. Zero headers, bold labels, or JSON.
2. **Zero Leading Dates + Hard `7–11 Word` (`<= 3.0s`) Direct-Action Hook:**
   - Sentence 1 MUST be **7 to 11 words max** so the hook finishes and cuts cleanly before `3.0 seconds`.
   - Open directly on an **active physical verb + unmistakable visual** that any viewer understands instantly—never open with a year/date, passive bio setup, or *"Have you ever wondered..."* filler.
3. **Escalating Micro-Detail Stack (Middle 60%):** Each new beat escalates absurdity higher than the last, in crisp, single-breath clauses.
4. **Sharp Midpoint Escalation / Reversal (45–55% Runtime):** Pivot from obsession/scheme to consequence/confrontation (`once...`, `so when...`, `until...`). Ban hype filler (*"Wait, it gets crazier"*).
5. **Show-Don't-Duplicate Visual Economy:** Describe exact absurd actions, never cheesy clipart similes or robotic LLM tropes (*"Little did they know"*, *"In a world where"*).
6. **TTS-Safe Text Only & Currency Disambiguation:** Spell every number phonetically; zero digits (`0-9`), zero symbols (`$ £ € ¥ % & @ / #`), zero em/en-dashes. Spell *"British pounds"* explicitly so TTS never reads `lb`.
7. **Verified Facts Only:** Every outrageous micro-detail must be 100% real and verified from `topic_brief.md` or primary sources.
8. **Gut-Punch Snap-Cut or Loop Closer (`<= 10 Words`, Zero Legal Footnotes):** End on a hard punchline word (`<= 10 words`) so audio snap-cuts within `0.20–0.25s`, with zero morals or *"Now you know!"* endings.

## Step 3 - Final Pre-Delivery Scrub & Pinned Comment Seed

Before saving `script.txt`, verify every item:
- Zero headers, labels, digits (`0-9`), symbols (`$ £ € ¥ % & @ / #`), or em/en-dashes.
- Format A word count sits cleanly in **95–130 words (`35–45s` strict)**; Format C targets **1,550–1,750 words (`10 min`)**.
- Sentence 1 is strictly **`7–11 words`**, has NO leading date, and drops straight into direct physical action (`<= 3.0s`).
- Contains **5+ hyper-specific, instantly visualizable absurd micro-details** and ends on a `<= 10-word` punchline.
- **Pinned Dilemma Comment (`pinned_comment.txt`):** Alongside `script.txt`, write **one sharp dilemma question** to pin in the YouTube comments (e.g., *"Would you have returned the $180,000 payroll error?"*) instead of generic "subscribe" pleas.

## Human-Tuned Google TTS Voiceover
- **Voice:** Use human-tuned `Puck` (or `Charon`) via `text_to_speech:generate_speech` (`en-US`) with style: `"Natural, dry, human conversational storyteller, like a witty friend telling an unbelievable true story, relaxed clear phrasing with natural micro-pauses and subtle vocal emphasis, never robotic or announcer-like"`.
- **Pacing:** Use inline `<short pause>` tags before punchlines and keep any FFmpeg speedup at `atempo=1.02–1.05` max (never robotic `1.10+` speedup).
