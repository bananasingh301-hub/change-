---
name: topic-selector
description: Discover, score, and validate high-stakes, visceral video topics anchored in heavyweight human figures or iconic events (survival, danger, billionaire/founder egos, rulers/historical legends, betrayal, or jaw-dropping absurdity—never dry real-estate trivia, faceless corporate PR stunts, or science/science history/scientists unless strictly everyday science) using covered_topics.md deduplication, Flexible Anchor Reveal timing (Sentence 1 OR delayed reveal in Sentences 2-4), and a 3-Keyword 6-Month YouTube Saturation Filter (drop ONLY if > 2 animated/explainer Shorts were posted in the last 6 months). Use whenever the user asks to find a video topic, pick what video to make next, or generate a topic brief for script-writer.
---
# Topic Selector

Discovers high-retention true stories with **genuine human stakes, danger, ego, survival, betrayal, or jaw-dropping absurdity**—anchored in heavyweight human figures or iconic world events (either directly or through an unknown protagonist who collides with a major person, place, or historic happening). Never pitch dry real-estate/corporate trivia, faceless PR stunts, or science/science-history/scientist topics (unless strictly everyday science), and never repeat any topic in `covered_topics.md`.

## Mandatory 3 Tier-1 Content Pillars & Visceral Stakes Rule

1. **Billionaire & Founder Egos, Feuds & Obsessions** (visceral spite, rivalries, or unhinged obsessions—e.g., Enzo Ferrari vs. Lamborghini, Howard Hughes, Henry Ford—never dry real-estate or tax-filing trivia).
2. **Rulers, Dictators & Historical Legends Doing Unhinged Things** (e.g., Julius Caesar, Napoleon, Cleopatra, Genghis Khan, Kim Jong Il — always framed in advertiser-safe storytelling; avoid YouTube yellow-icon triggers).
3. **High-Stakes Survival, Betrayal & Wild History Colliding With an Iconic Event or Figure** — an unknown person or everyday protagonist is welcome **ONLY** when they collide with a massive historical event, legendary place, or famous figure with instant visceral stakes (e.g., Tsutomu Yamaguchi walking into work between Hiroshima and Nagasaki). **HARD BAN** on boring real-estate deals, dry legal paperwork, or faceless corporate ads with random employees.

- **HARD BAN on Science, Science History & Scientists (Everyday Science Exception Only):** Never pitch science topics, science history, lab discoveries, or stories about scientists (e.g., no Einstein, Tesla, astronomy, physics, or academic science). The **only** exception is **everyday science** tied directly to relatable everyday life or objects.
- **Flexible Reveal Timing (Do NOT Hardcode the Famous Name in Sentence 1):** Never force every video to start with a celebrity's name in Sentence 1. Open on an intriguing unknown protagonist or archetype in direct physical action and **drop the heavyweight person/place/event in Sentences 2–4** for a second retention spike—or open directly on the famous name only when the contrast itself is instant shock/comedy.
- **Zero-Repeat Rule (`covered_topics.md`):** Check `covered_topics.md` FIRST (also enforced automatically by `youtube_research.py`). Once a topic is marked `PRODUCED`, it must **never** be covered again.
- **Smart 6-Month Saturation Filter (`youtube_research.py`):** Run **3 distinct keyword searches** per candidate topic (`python .agents/skills/topic-selector/scripts/youtube_research.py "<q1>" "<q2>" "<q3>"`). Drop the topic (`decision: "DROP"`) **ONLY if more than 2 (`> 2`) animated/explainer Shorts** on that exact angle were posted **within the last 6 months (0.5 years)**. Older Shorts (`> 6 months` / `> 1 year`) or non-animated news clips do NOT disqualify the topic.

## Step 2 - 3-Keyword YouTube Saturation Kill-Switch (BEFORE Nomination)

For EVERY shortlisted candidate (top 4–5), run **3 different keyword searches** about the same topic via `youtube_research.py "<kw1>" "<kw2>" "<kw3>"` (or 3 `youtube_mcp:search` calls when no API key is set) using varied angles (e.g., protagonist/entity name, core event/conflict, and `<topic> animated explainer shorts`), then deduplicate matching videos across all 3 searches.

| YouTube Saturation Check (Across 3 Keyword Searches) | Decision |
| :--- | :--- |
| **0–2** animated/explainer Shorts posted in the **last 6 months** on that exact angle | **PASS (Fresh / Un-Covered)** — eligible for production |
| **More than 2 (`> 2`)** animated/explainer Shorts posted in the **last 6 months** on that exact angle | **AUTOMATIC DROP** — too saturated right now. Pull a fresher candidate. |

*(Older videos > 6 months or non-animated news/talking-head clips do NOT disqualify a topic.)*

## Step 3 - 5-Micro-Detail Gate & 40-Point Rubric

Before scoring, apply the **5-Micro-Detail Gate**:
- Can you list **at least 5 concrete, weird, instantly drawable micro-details** from verified sources (specific objects, vivid physical actions, absurd reactions—not just 1 headline fact)? If NO -> **REJECT**.

Score the surviving top 3 candidates strictly out of **40 points** (**greenlight ONLY `32+/40`**):

1. **Visceral Direct-Action Hook & Anchor Reveal (`/10`):** Does sentence 1 immediately freeze a scrolling thumb with high-stakes physical action (zero leading dates), connecting cleanly to a heavyweight person or iconic event in Sentence 1 or Sentences 2–4?
2. **Escalating Causal Chain, Stakes & Natural Dialogue (`/10`):** Does it have real tension, conflict, or absurdity, **5+ escalating micro-details**, and natural (never forced) character dialogue opportunities?
3. **Mixed-Media Visual Playground (`/10` — CRITICAL):** Does it naturally supply **6+ distinct, hyper-visual physical settings, crowds, vehicles, maps, or props** for our 2.5D collage pipeline?
4. **True Freshness & Low 6-Month Saturation (`/10`):** Passed the 3-Keyword 6-Month Saturation Filter (`<= 2` animated/explainer Shorts in last 6 months), zero `covered_topics.md` overlap, advertiser-safe framing, zero banned science/scientist topics.

## Step 4 - Build the Verified Micro-Detail Fact Bank

For the #1 winning topic (`>= 32/40`), verify **6+ concrete, visualizable micro-details** from primary/reputable web sources so `script-writer` and `designer` never guess:
- Exact real-world names, places, amounts, and vivid physical details (translated into simple everyday visual English—zero corporate/legal jargon).
- The exact 3-beat narrative handoff for `script-writer`: **Direct-Action Hook Seed + Anchor Reveal Timing (S1 or S2–4)** -> **5+ Escalating Micro-Details + Natural Character Line (if a real spoken moment exists)** -> **Midpoint Turn & Gut-Punch Closer Seed**.
- **6+ Concrete Visual Props / Settings** mapped directly for `designer`.
- Reminder: Once a topic is produced, append it to `covered_topics.md` so it is never pitched again.

## Step 5 - Output Format

1. **Candidate Evaluation Table:** Compare the top 3 live-discovered candidates side-by-side (`Topic`, `Heavyweight Anchor`, `6-Mo Animated Shorts`, `Hook /10`, `Stakes /10`, `Visual /10`, `Fresh /10`, `Total /40`, `Decision`).
2. **Winning `script-writer` Brief:**
   - **Topic Title & Pillar**
   - **Heavyweight Anchor & Reveal Timing** (Sentence 1 vs. Delayed Reveal in Sentences 2–4)
   - **YouTube Saturation Proof:** All 3 keyword queries + count of animated/explainer Shorts in the last 6 months (`0`, `1`, or `2`).
   - **Target Format:** `Format A (35–45s)`, `Format B (1–5 min)`, or `Format C (10 min)`.
   - **Direct-Action Hook Seed (Zero Leading Date)**
   - **Natural Character Dialogue Moment (if applicable) & Gut-Punch Closer Seed**
   - **Verified Micro-Detail Fact Bank (6+ Concrete Drawable Details + Source URLs)**
   - **Visual Playground Preview:** 6+ distinct physical scenes/props ready for Mixed-Media Kinetic Collage.

## Gotchas

- Never fabricate YouTube search counts or view counts—report only verified tool outputs.
- Never pitch science topics, science history, or scientists unless strictly everyday science.
- Never pitch dry real-estate/corporate trivia or faceless PR stunts starring random unnamed employees.
- Never hardcode the famous name into Sentence 1 when a delayed reveal in Sentences 2–4 creates a stronger curiosity gap.
- Never write the full spoken script inside `topic-selector`; hand off the structured brief to `script-writer`.
