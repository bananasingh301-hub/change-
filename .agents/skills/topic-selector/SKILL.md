---
name: topic-selector
description: Discover, score, and validate high-retention video topics anchored in heavyweight human figures or iconic events (billionaires, founders, rulers/dictators, historical legends, or unknown protagonists who directly collide with a major person, place, or event—never faceless corporate PR stunts about random employees) using covered_topics.md deduplication, Flexible Anchor Reveal timing (Sentence 1 OR delayed reveal in Sentences 2-4), and a 3-Keyword 6-Month YouTube Saturation Filter (drop ONLY if > 2 animated/explainer Shorts were posted in the last 6 months). Use whenever the user asks to find a video topic, pick what video to make next, or generate a topic brief for script-writer.
---
# Topic Selector

Discovers high-retention true stories anchored in **heavyweight human figures or iconic world events**—billionaires, founders, rulers, dictators, historical legends, or an unknown protagonist who directly collides with a famous person, place, or historic happening. Never pitch faceless corporate stunts about random employees, and never repeat any topic in `covered_topics.md`.

## Mandatory 3 Tier-1 Content Pillars & Heavyweight Anchor Rule

1. **Billionaire & Founder Egos, Feuds & Obsessions** (e.g., Walt Disney, Henry Ford, Enzo Ferrari vs. Lamborghini, Rockefeller, Steve Jobs, Jeff Bezos, Howard Hughes).
2. **Rulers, Dictators & Historical Legends Doing Unhinged Things** (e.g., Julius Caesar, Napoleon, Cleopatra, Genghis Khan, Kim Jong Il, Nikola Tesla, Einstein — always framed in advertiser-safe storytelling; avoid yellow-icon triggers like Nazi symbols or gratuitous violence).
3. **Iconic Blunders, Loopholes & Wild History Colliding With a Major Name or Event** — an unknown person or everyday protagonist is welcome **ONLY** when they directly collide with a famous billionaire, ruler, world leader, legendary landmark, or historic event (HARD BAN on faceless corporate ads or random unnamed employees with no heavyweight figure behind them).

- **Flexible Reveal Timing (Do NOT Hardcode the Famous Name in Sentence 1):** Never force every video to start with a celebrity's name in Sentence 1 (which makes the channel feel like generic biography trivia). Either open on an intriguing archetype/unknown protagonist taking direct physical action and **drop the heavyweight person/place/event in Sentences 2–4** for a second retention spike, OR open directly on the famous name when the contrast itself is instant comedy.
- **Zero-Repeat Rule (`covered_topics.md`):** Check `covered_topics.md` FIRST (also enforced automatically by `youtube_research.py`). Once a topic is marked `PRODUCED`, it must **never** be covered again.
- **Smart 6-Month Saturation Filter (`youtube_research.py`):** Run **3 distinct keyword searches** per candidate topic (`python .agents/skills/topic-selector/scripts/youtube_research.py "<q1>" "<q2>" "<q3>"`). Drop the topic (`decision: "DROP"`) **ONLY if more than 2 (`> 2`) animated/explainer Shorts** on that exact angle were posted **within the last 6 months (0.5 years)**. Older Shorts (`> 6 months` / `> 1 year`) or non-animated news clips do NOT disqualify the topic.

## Step 2 - 3-Keyword YouTube Saturation Kill-Switch (BEFORE Nomination)

For EVERY shortlisted candidate (top 4–5), run **3 different keyword searches** about the same topic via `youtube_research.py "<kw1>" "<kw2>" "<kw3>"` (or 3 `youtube_mcp:search` calls when no API key is set) using varied angles (e.g., protagonist/entity name, core object/loophole, and `<topic> animated explainer shorts`), then deduplicate matching videos across all 3 searches.

| YouTube Saturation Check (Across 3 Keyword Searches) | Decision |
| :--- | :--- |
| **0–2** animated/explainer Shorts posted in the **last 6 months** on that exact angle | **PASS (Fresh / Un-Covered)** — eligible for production |
| **More than 2 (`> 2`)** animated/explainer Shorts posted in the **last 6 months** on that exact angle | **AUTOMATIC DROP** — too saturated right now. Pull a fresher candidate. |

*(Older videos > 6 months or non-animated news/talking-head clips do NOT disqualify a topic.)*

## Step 3 - 5-Micro-Detail Gate & 40-Point Rubric

Before scoring, apply the **5-Micro-Detail Gate**:
- Can you list **at least 5 concrete, weird, instantly drawable micro-details** from verified sources (specific objects, petty rules, funny measurements, absurd reactions—not just 1 headline fact)? If NO -> **REJECT**.

Score the surviving top 3 candidates strictly out of **40 points** (**greenlight ONLY `32+/40`**):

1. **Direct-Action Hook & Anchor Reveal (`/10`):** Does sentence 1 launch straight into physical action (zero leading dates), with a heavyweight human/event anchor revealed cleanly in Sentence 1 or Sentences 2–4?
2. **Escalating Causal Chain, Bad Guys & Banter (`/10`):** Does it have clear antagonists/egos, emotional stakes, **5+ escalating absurd micro-details**, and 2–3 natural moments for multi-voice character interrupts?
3. **Mixed-Media Visual Playground (`/10` — CRITICAL):** Does it naturally supply **6+ distinct, hyper-visual physical settings, crowds, vehicles, maps, or props** for our 2.5D collage pipeline?
4. **True Freshness & Low 6-Month Saturation (`/10`):** Passed the 3-Keyword 6-Month Saturation Filter (`<= 2` animated/explainer Shorts in last 6 months), zero `covered_topics.md` overlap, advertiser-safe framing.

## Step 4 - Build the Verified Micro-Detail Fact Bank

For the #1 winning topic (`>= 32/40`), verify **6+ concrete, visualizable micro-details** from primary/reputable web sources so `script-writer` and `designer` never guess:
- Exact real-world names, places, amounts, and quirky physical details (translated into simple everyday visual English—zero corporate/legal jargon).
- The exact 3-beat narrative handoff for `script-writer`: **Direct-Action Hook Seed + Anchor Reveal Timing (S1 or S2–4)** -> **5+ Escalating Micro-Details + Multi-Voice Character Interrupt Ideas** -> **Midpoint Turn & Gut-Punch Closer Seed**.
- **6+ Concrete Visual Props / Settings** mapped directly for `designer`.
- Reminder: Once a topic is produced, append it to `covered_topics.md` so it is never pitched again.

## Step 5 - Output Format

1. **Candidate Evaluation Table:** Compare the top 3 live-discovered candidates side-by-side (`Topic`, `Heavyweight Anchor`, `6-Mo Animated Shorts`, `Hook /10`, `Drama /10`, `Visual /10`, `Fresh /10`, `Total /40`, `Decision`).
2. **Winning `script-writer` Brief:**
   - **Topic Title & Pillar**
   - **Heavyweight Anchor & Reveal Timing** (Sentence 1 vs. Delayed Reveal in Sentences 2–4)
   - **YouTube Saturation Proof:** All 3 keyword queries + count of animated/explainer Shorts in the last 6 months (`0`, `1`, or `2`).
   - **Target Format:** `Format A (35–45s)`, `Format B (1–5 min)`, or `Format C (10 min)`.
   - **Direct-Action Hook Seed (Zero Leading Date)**
   - **Multi-Voice Character Interrupt Opportunities & Gut-Punch Closer Seed**
   - **Verified Micro-Detail Fact Bank (6+ Concrete Drawable Details + Source URLs)**
   - **Visual Playground Preview:** 6+ distinct physical scenes/props ready for Mixed-Media Kinetic Collage.

## Gotchas

- Never fabricate YouTube search counts or view counts—report only verified tool outputs.
- Never pitch faceless corporate stunts starring random unnamed employees/actors with no heavyweight figure or iconic event.
- Never hardcode the famous name into Sentence 1 when a delayed reveal in Sentences 2–4 creates a stronger curiosity gap.
- Never write the full spoken script inside `topic-selector`; hand off the structured brief to `script-writer`.
