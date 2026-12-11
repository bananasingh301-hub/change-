---
name: script-writer
description: Write high-retention, TTS-safe multi-voice spoken scripts for Mixed-Media Kinetic Collage explainer videos using the Hook + Breathless Causal-Chain + Multi-Voice Character Interrupts format (direct-action Frame-0 hook with zero leading dates, relentless causal-chain connectors, 2-3 punchy 4-10 word character voice interrupts using distinct Google TTS voices, clear bad guys, emotional stakes & banter, verified facts only, and <= 10-word gut-punch closers). Format A strictly 35-45s (95-130 words). Output speaker-tagged script.txt ready for Stage 3 multi-voice TTS synthesis.
---
# Script Writer

Write high-retention, TTS-safe spoken scripts engineered for **Mixed-Media Kinetic Collage storytelling** using our finalized house format: **Direct-Action Frame-0 Hook + Breathless Causal-Chain Glue + Multi-Voice Character Interrupts**.

## Step 1 - Format Durations & Narrative Engine

- **Format A (Shorts, 9:16, strictly 35–45s):** **95–130 spoken words** total across narrator + character lines (**~2.6–2.9 words/sec** — NEVER exceed 45 seconds). Include **2–3 punchy character interrupts** (4–10 words each).
- **Format B (Mid-Form, 16:9, 1–5 min, every 2 days):** **260–850 spoken words** (~2.6–2.8 words/sec) with recurring character interrupts across story beats.
- **Format C (Long-Form, 16:9, 10 min target, every 4 days):** **1,550–1,750 spoken words** (~2.6–2.8 words/sec; ideal for 8+ min mid-roll ads or bundling 3–4 related stories under one theme).

**The 4 Pillars of Our House Script Engine:**
1. **Direct-Action Frame-0 Hook (`<= 3.0s`, Zero Leading Dates):** Launch straight into physical action with instant visual clarity. Never open with a date/year (*"In 1997..."*), passive bio warmup (*"Meet Terry..."*), or filler (*"Did you know..."*).
2. **Breathless Causal-Chain Glue:** Chain every narrative beat relentlessly with forward-pulling connectors (`because`, `which meant`, `so`, `as soon as`, `until`, `not only... but...`, `except`, `which worked great until`) so the viewer never hits choppy period-stops where they swipe away.
3. **Multi-Voice Character Interrupts:** Hand the mic to story characters (lawyers, execs, judges, customers, officials) for **2–3 snappy 4–10 word lines** per Format A Short using distinct Google TTS voices. Every interrupt must inject smugness, panic, shock, or deadpan karma—never dry exposition.
4. **Clear Bad Guys, Emotional Stakes & Banter:** Every script must have clear antagonists/villains, real stakes or karma payoff, and sharp banter—never dry Wikipedia summaries, stiff corporate/legal jargon, or cringe try-hard slang (*"bro"*, *"losing their minds"*). Stack **4–6 hyper-specific, drawable micro-details** back-to-back.

## Step 2 - Multi-Voice Script Format & Voice Casting

Format `script.txt` using clean speaker tags so Stage 3 can synthesize each chunk with its exact Google TTS voice and stitch them seamlessly via `tools/merge_vo.py` (`-15 LUFS` per-chunk loudness matching):

- `[NARRATOR: Puck]` — Main causal-chain storyteller (dry, witty, human conversational storyteller).
- `[CHARACTER: Fenrir — smug/shocked]` — Antagonist, greedy exec, smug lawyer, or shocked customer (`4–10 words`).
- `[CHARACTER: Charon — deadpan/authority]` — Judge, official, regulator, or panicked executive (`4–10 words`).
- `[CHARACTER: Kore]` or `[CHARACTER: Aoede]` — Female character roles when applicable (`4–10 words`).

### Benchmark Reference Pattern (Format A — 116 words, ~40s)
```text
[NARRATOR: Puck]
Sony's lawyers walked into court, held up a PlayStation Two, and looked the judge dead in the eye,

[CHARACTER: Fenrir — smug]
Your Honor, this is not a game console.

[NARRATOR: Puck]
Because Europe taxed game consoles at the border while office computers walked in tax free, which meant Sony had fifty million euros on the line. At first customs officers laughed it off since it literally had play in the name, so Sony doubled down and slapped an official Linux keyboard and mouse onto the console.

[CHARACTER: Fenrir — smug]
See? It is a desktop PC now.

[NARRATOR: Puck]
And they dragged that fight out for five years, until a British judge finally snapped, throwing the case out,

[CHARACTER: Charon — deadpan]
Nice try. Keep the keyboard, and pay the bill.
```

## Step 3 - Universal Script & TTS-Safety Rules

1. **Clean Speaker Tags Only:** Use ONLY `[NARRATOR: ...]` and `[CHARACTER: ...]` tags to separate voice chunks. Zero chapter headers, zero camera/lighting directions, zero bold markdown, and zero JSON inside `script.txt`. (Strip `[...]` tags when sending each block to TTS.)
2. **Simple, Everyday Visual English:** Translate corporate or legal jargon into plain, vivid speech (*"a secret team"* instead of *"revenue integrity unit"*, *"banning him for life"* instead of *"revoking"*).
3. **Show-Don't-Duplicate Economy:** Describe exact absurd actions, not wooden color/texture audio-description of props already on screen. Hard ban on forced clipart similes (*"like stubborn wine corks"*).
4. **TTS-Safe Text & Currency Disambiguation:**
   - Spell out every number in spoken words. Zero digits (`0-9`), zero symbols (`$ £ € ¥ % & @ / #`), and zero em-dashes or en-dashes inside spoken lines. Use only periods, commas, and question marks.
   - Disambiguate currency homophones: write *"thirty five British pounds"* instead of *"thirty five pound..."* so TTS and captions never confuse currency with weight (`35lb`).
5. **Verified Facts Only:** Every historical/corporate detail must be 100% real and verified from `topic_brief.md` or primary sources. Character lines may dramatize the documented stance/reaction of a party in punchy 4–10 word banter without fabricating fake historical verbatim quotes as "exact quotes."
6. **Gut-Punch Snap-Cut or Loop Closer (`<= 10 Words`):** End on a hard punchline (either a deadpan character closer or a snappy narrator closer `<= 10 words`) so audio snap-cuts within `0.20–0.25s`. Hard ban on morals, life lessons, *"Now you know!"*, or dry legal footnotes.

## Step 4 - Final Pre-Delivery Scrub & Pinned Comment Seed

Before saving `script.txt`, verify every item:
- Format A total word count (excluding `[...]` speaker tags) sits cleanly in **`95–130 spoken words`** (**35–45 seconds**, NEVER over 45s).
- Zero digits (`0-9`), zero symbols (`$ £ € ¥ % & @ / #`), zero em/en-dashes, and zero currency/weight homophones inside spoken text.
- Opening line launches straight into direct physical action (`<= 3.0s`) with zero leading dates or passive bio warmups.
- Relentless causal-chain glue (`because`, `which meant`, `so`, `as soon as`, `until`) links beats with zero choppy period-stops.
- Contains **2–3 punchy `4–10 word` multi-voice character interrupts** with clear bad guys, emotional stakes, and banter.
- Ends on a `<= 10-word` gut-punch snap-cut or seamless loop closer.
- **Pinned Comment Seed (`pinned_comment.txt`):** Alongside `script.txt` (never inside spoken text), save **one sharp dilemma question** to pin in YouTube comments instead of generic "subscribe" pleas.

## Human-Tuned Google TTS Voiceover Direction (Stage 3 Handoff)

- **Narrator (`Puck`):** `"Natural, dry, human conversational storyteller, like a witty friend telling an unbelievable true story, relaxed clear phrasing with natural micro-pauses and subtle vocal emphasis, never robotic or announcer-like"`.
- **Character Voices (`Fenrir`, `Charon`, `Kore`, `Aoede`):** Match the emotion tag in the bracket (e.g., smug courtroom lawyer, disgusted shocked customer, deadpan British judge, panicked corporate exec) with snappy, natural delivery.
- **Pacing & Stitching:** Use inline `<short pause>` tags before punchlines where needed, cap any FFmpeg speedup at `atempo=1.02–1.05` max, and merge all speaker chunks with `tools/merge_vo.py` (`-15 LUFS` per-chunk loudness matching, `48 kHz` mono PCM).
