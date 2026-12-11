---
name: topic-selector
description: Discover, score, and validate mass-recognizable, un-covered, high-retention video topics across our 3 Tier-1 pillars (Absurd Corporate Backfires, Bizarre Legal & Tax Loopholes, Accidental Billion-Dollar Mistakes) using covered_topics.md deduplication (never repeat a covered topic), a Mass-Recognizable Anchor gate (famous brands/places/people/blunders only), and a 3-Keyword YouTube Saturation Filter (drop ONLY if > 2 animated/explainer Shorts were posted in the last 6 months). Use whenever the user asks to find a video topic, pick what video to make next, or generate a topic brief for script-writer.
---
# Topic Selector

Discovers high-retention true stories anchored in **famous, mass-recognizable brands, places, people, or blunders**—never obscure unknown local figures and never repeating any topic in `covered_topics.md`.

## Mandatory 3 Tier-1 Content Pillars & Mass-Recognizable Anchor Rule

1. **Absurd Corporate Backfires** (e.g., Hoover, Citibank, Burger King, Tesla, Domino's, Pepsi).
2. **Bizarre Legal & Tax Loopholes** (anchored in famous countries, landmarks, or major brands—e.g., France Wide Trains).
3. **Accidental Billion-Dollar Mistakes** (e.g., Pigeon Poop Big Bang, iconic everyday inventions/companies).

- **Mass-Recognizable Anchor Gate (HARD RULE):** Every topic MUST involve a famous brand, country, landmark, public figure, or universal everyday object immediately recognized by global English audiences. **Reject** obscure local characters nobody has heard of (e.g., an unknown cobbler or local village dispute with no famous anchor).
- **Zero-Repeat Rule (`covered_topics.md`):** Check `covered_topics.md` FIRST (also enforced automatically by `youtube_research.py`). Once a topic is marked `PRODUCED`, it must **never** be covered again.

## Step 2 - 3-Keyword YouTube Saturation Filter (BEFORE Nomination)

For EVERY shortlisted candidate (top 4–5), run **3 different keyword searches** about the same topic via `youtube_research.py "<kw1>" "<kw2>" "<kw3>"` (or 3 `youtube_mcp:search` calls when no API key is set) using varied angles (e.g., brand/entity name, core blunder/loophole, and `<topic> animated shorts`), then deduplicate matching videos across all 3 searches.

| YouTube Saturation Check (Across 3 Keyword Searches) | Decision |
| :--- | :--- |
| **0–2** animated/explainer Shorts posted **within the last 6 months (0.5 years)** | **PASS (Fresh / Un-Covered)** — eligible for production (older Shorts > 6–12 months or non-animated news clips do NOT disqualify) |
| **More than 2 (`> 2`)** animated/explainer Shorts posted **within the last 6 months** | **AUTOMATIC DROP** — too recently saturated (reused/inauthentic risk). Drop it and pull a fresher candidate. |

## Step 3 - 5-Micro-Detail Gate & 40-Point Rubric

Before scoring, apply the **5-Micro-Detail Gate** (matched to `script-writer`'s Deadpan Snowball style):
- Can you list **at least 5 concrete, weird, instantly drawable micro-details** from verified sources (specific objects, petty rules, funny measurements, absurd reactions—not just 1 headline fact)? If NO -> **REJECT**.

Score the surviving top 3 candidates strictly out of **40 points** (**greenlight ONLY `32+/40`**):

1. **Direct-Action 3-Second Hook (`/10`):** Does sentence 1 immediately hook via a famous anchor + outrageous physical action—with zero leading date and instant viewer clarity?
2. **Escalating Snowball & Ironic Payoff (`/10`):** Does it have **5+ escalating absurd micro-details** leading to a sharp midpoint twist/consequence and a gut-punch deadpan ironic closer?
3. **Mixed-Media Visual Playground (`/10` — CRITICAL):** Does it naturally supply **6+ distinct, hyper-visual physical settings, crowds, vehicles, maps, or props** for our 2.5D collage pipeline?
4. **Freshness & Mass-Anchor Fit (`/10`):** Passed the 6-month animated-Short filter (`<= 2` recent animated Shorts across 3 searches), famous mass anchor, zero `covered_topics.md` overlap.

## Step 4 - Build the Verified Micro-Detail Fact Bank

For the #1 winning topic (`>= 32/40`), verify **6+ concrete, visualizable micro-details** from primary/reputable web sources so `script-writer` and `designer` never guess:
- Exact real-world names, places, amounts, and quirky physical details (translated into simple everyday visual English—zero corporate/legal jargon).
- The exact 3-beat narrative handoff for `script-writer`: **Direct-Action Hook Seed** -> **5+ Escalating Micro-Details** -> **Midpoint Turn & Gut-Punch Deadpan Closer Seed**.
- **6+ Concrete Visual Props / Settings** mapped directly for `designer`.
- Reminder: Once produced, append the topic to `covered_topics.md` so it is never covered again.

## Step 5 - Output Format

1. **Candidate Evaluation Table:** Compare the top 3 live-discovered candidates side-by-side (`Topic`, `Pillar & Mass Anchor`, `Recent Animated Shorts (<=6m)`, `Hook /10`, `Snowball /10`, `Visual /10`, `Fresh /10`, `Total /40`, `Decision`).
2. **Winning `script-writer` Brief:**
   - **Topic Title, Pillar & Mass Anchor**
   - **YouTube Saturation Proof:** All 3 keyword queries + count of recent (`<= 6m`) animated/explainer Shorts (`0`, `1`, or `2`).
   - **Target Format:** `Format A (35–45s, 9:16)`, `Format B (1–5 min, 16:9)`, or `Format C (10 min, 16:9)`.
   - **Direct-Action Hook Seed (Zero Leading Date)**
   - **Midpoint Escalation & Gut-Punch Ironic Closer Seed**
   - **Verified Micro-Detail Fact Bank (6+ Concrete Drawable Details + Source URLs)**
   - **Visual Playground Preview:** 6+ distinct physical scenes/props ready for Mixed-Media Kinetic Collage.

## Gotchas

- Never fabricate YouTube search counts or view counts—report only verified tool outputs.
- Never pick an obscure local character unknown to the masses.
- Never approve a topic already in `covered_topics.md` or with `> 2` animated/explainer Shorts posted in the last 6 months.
- Never write the full spoken script inside `topic-selector`; hand off the structured brief to `script-writer`.
