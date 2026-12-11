---
name: script-writer
description: Write high-retention, TTS-safe spoken scripts for Mixed-Media Kinetic Collage explainer videos using the Visceral Direct-Action Hook + Flexible Power-Anchor Reveal (S1 or S2-4) + Breathless Causal-Chain + Natural-Only Multi-Voice Character Interrupts format (0-2 character voices ONLY when a real character has an authentic, high-impact spoken moment—never forced bystander filler, zero leading dates, relentless causal-chain connectors, verified facts only, and <= 10-word gut-punch closers). Format A strictly 35-45s (95-130 words). Output speaker-tagged script.txt ready for Stage 3 TTS synthesis.
---
# Script Writer

Write high-retention, TTS-safe spoken scripts engineered for **Mixed-Media Kinetic Collage storytelling** using our finalized house format: **Visceral Direct-Action Hook + Flexible Power-Anchor Reveal (S1 or S2–4) + Breathless Causal-Chain Glue + Natural-Only Character Voice Interrupts**.

## Step 1 - Format Durations & Narrative Engine

- **Format A (Shorts, 9:16, strictly 35–45s):** **95–130 spoken words** total across narrator + character lines (**~2.6–2.9 words/sec** — NEVER exceed 45 seconds). Use **0–2 natural character interrupts** (4–10 words each) **ONLY** when a real spoken moment genuinely elevates the beat.
- **Format B (Mid-Form, 16:9, 1–5 min, every 2 days):** **260–850 spoken words** (~2.6–2.8 words/sec) with natural character interrupts where real dialogue or confrontation occurs.
- **Format C (Long-Form, 16:9, 10 min target, every 4 days):** **1,550–1,750 spoken words** (~2.6–2.8 words/sec; ideal for 8+ min mid-roll ads or bundling 3–4 related stories under one theme).

**The 4 Pillars of Our House Script Engine:**
1. **Visceral Direct-Action Hook + Flexible Power-Anchor Reveal (`<= 3.0s`, Zero Leading Dates):** Launch straight into high-stakes physical action (danger, shock, ego, survival, betrayal, or jaw-dropping absurdity) with instant visual clarity. Never open with a date/year (*"In 1945..."*), passive bio warmup (*"Meet Tsutomu..."*), or dry real-estate/corporate trivia.
   - **Never Hardcode a Famous Name Into Sentence 1:** Opening on an intriguing unknown protagonist or archetype (*"A bandaged man limped into his office..."*) builds curiosity and channel identity—then **dropping the heavyweight person, billionaire, ruler, place, or iconic event in Sentences 2–4** (*"...Hiroshima... Nagasaki..."*) triggers a huge second retention spike! Only name the famous figure in Sentence 1 when the contrast itself is instant shock/comedy.
2. **Breathless Causal-Chain Glue:** Chain every narrative beat relentlessly with forward-pulling connectors (`because`, `which meant`, `so`, `as soon as`, `until`, `while`, `yet somehow`) so the viewer never hits choppy period-stops where they swipe away.
3. **Natural-Only Character Voice Interrupts (`0–2` Max in Format A — NEVER Forced):**
   - **HARD BAN ON FORCED FILLER:** Never jam in fake bystander lines (*"Wait, who is buying all this mud?"*) just to hit a multi-voice quota, and never interrupt a sentence in a way that breaks the causal chain.
   - Only switch to a secondary character TTS voice (`Charon`, `Fenrir`, `Kore`, `Aoede`) when a **real character in the story actually has a sharp, authentic spoken moment** (4–10 words) that directly triggers the next beat—e.g., Yamaguchi's boss snapping right before the Nagasaki flash, or a judge throwing out a case. If **1 line** hits hardest—or even **0**—stop there.
4. **High Stakes, Clear Conflict & Vivid Micro-Details:** Every script must have genuine tension, ego, survival, or karma payoff—never dry Wikipedia summaries, stiff corporate/legal jargon, or cringe try-hard slang.

## Step 2 - Speaker-Tagged Script Format & Voice Casting

Format `script.txt` using clean speaker tags so Stage 3 can synthesize each chunk with its exact Google TTS voice and stitch them seamlessly via `tools/merge_vo.py` (`-15 LUFS` per-chunk loudness matching):

- `[NARRATOR: Puck]` — Main causal-chain storyteller (dry, witty, human conversational storyteller).
- `[CHARACTER: Charon — angry/deadpan/authority]` — Furious boss, judge, ruler, or official (`4–10 words`, natural only).
- `[CHARACTER: Fenrir — smug/shocked]` — Arrogant rival, billionaire, or foil (`4–10 words`, natural only).
- `[CHARACTER: Kore]` or `[CHARACTER: Aoede]` — Female character roles when applicable (`4–10 words`, natural only).

### Benchmark Reference Pattern (Delayed Event Reveal + 1 Natural Interrupt — Format A, 121 words, ~42s)
```text
[NARRATOR: Puck]
A bandaged man limped into his office and tried to explain that a single bomb had just erased an entire city, while his furious boss stared at him and snapped,

[CHARACTER: Charon — angry/scoffing]
One bomb cannot destroy a city. You have gone mad.

[NARRATOR: Puck]
And at that exact second, blinding white light exploded through the office window and blew the whole room over, because three days earlier Tsutomu Yamaguchi had survived the Hiroshima atomic bomb on a business trip, dragged himself onto a train home to Nagasaki, and still showed up for work that morning. He thought the mushroom cloud had literally followed him across Japan, yet somehow he survived the second nuclear blast too, crawled out of the rubble, and lived to ninety three.
```

## Step 3 - Universal Script & TTS-Safety Rules

1. **Clean Speaker Tags Only:** Use ONLY `[NARRATOR: ...]` and `[CHARACTER: ...]` tags to separate voice chunks. Zero chapter headers, zero camera/lighting directions, zero bold markdown, and zero JSON inside `script.txt`. (Strip `[...]` tags when sending each block to TTS.)
2. **Simple, Everyday Visual English:** Translate corporate or legal jargon into plain, vivid speech.
3. **Show-Don't-Duplicate Economy:** Describe exact vivid actions, not wooden color/texture audio-description of props already on screen. Hard ban on forced clipart similes.
4. **TTS-Safe Text & Currency Disambiguation:**
   - Spell out every number in spoken words. Zero digits (`0-9`), zero symbols (`$ £ € ¥ % & @ / #`), and zero em-dashes or en-dashes inside spoken lines. Use only periods, commas, and question marks.
   - Disambiguate currency homophones: write *"thirty five British pounds"* instead of *"thirty five pound..."* so TTS and captions never confuse currency with weight (`35lb`).
5. **Verified Facts Only & Advertiser-Safe Framing:** Every historical/biographical detail must be 100% real and verified from `topic_brief.md` or primary sources. Character lines should reflect documented remarks or stances without fabricating fake historical quotes. Keep framing advertiser-safe (avoid YouTube yellow-icon triggers).
6. **Gut-Punch Snap-Cut or Loop Closer (`<= 10 Words`):** End on a hard punchline or jaw-dropping final beat so audio snap-cuts within `0.20–0.25s`. Hard ban on morals, life lessons, *"Now you know!"*, or dry legal footnotes.

## Step 4 - Final Pre-Delivery Scrub & Pinned Comment Seed

Before saving `script.txt`, verify every item:
- Format A total word count (excluding `[...]` speaker tags) sits cleanly in **`95–130 spoken words`** (**35–45 seconds**, NEVER over 45s).
- Zero digits (`0-9`), zero symbols (`$ £ € ¥ % & @ / #`), zero em/en-dashes, and zero currency/weight homophones inside spoken text.
- Opening line launches straight into visceral physical action (`<= 3.0s`) with zero leading dates or passive bio warmups.
- Connects to a **heavyweight human figure or iconic event** (revealed in Sentence 1 OR delayed cleanly to Sentences 2–4 for a second retention spike)—never dry real-estate trivia or faceless corporate fluff.
- Relentless causal-chain glue (`because`, `which meant`, `so`, `as soon as`, `until`, `while`, `yet somehow`) links beats with zero choppy period-stops.
- Any character interrupt (`0–2` max) is **100% natural, authentic, and seamlessly connected** to the next beat—zero forced bystander filler.
- **Pinned Comment Seed (`pinned_comment.txt`):** Alongside `script.txt` (never inside spoken text), save **one sharp dilemma question** to pin in YouTube comments instead of generic "subscribe" pleas.

## Human-Tuned Google TTS Voiceover Direction (Stage 3 Handoff)

- **Narrator (`Puck`):** `"Natural, dry, human conversational storyteller, like a witty friend telling an unbelievable true story, relaxed clear phrasing with natural micro-pauses and subtle vocal emphasis, never robotic or announcer-like"`.
- **Character Voices (`Charon`, `Fenrir`, `Kore`, `Aoede`):** Match the emotion tag in the bracket (e.g., angry/scoffing boss, smug billionaire, deadpan judge) with snappy, natural delivery.
- **Pacing & Stitching:** Use inline `<short pause>` tags before punchlines where needed, cap any FFmpeg speedup at `atempo=1.02–1.05` max, and merge all speaker chunks with `tools/merge_vo.py` (`-15 LUFS` per-chunk loudness matching, `48 kHz` mono PCM).
