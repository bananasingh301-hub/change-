---
name: topic-selector
description: Discover and validate 5 diverse, high-retention video topics for Mixed-Media Photorealistic DSLR videos strictly following GEMINI.md Section 2 as the Single Source of Truth, mixing weird/absurd unknown facts about people, places, wars, animals, and relatable everyday life (max 1-2 What-Ifs per batch), prioritizing proven-demand 1M+ single-video outliers, covered_topics.md deduplication, the 3-Keyword Saturation Filter, and independent topic-script-director QA.
---
# Topic Selector

Discovers and validates **5 brand-new, maximally diverse, highest-probability hit topics** strictly following **`GEMINI.md` (Section 2 — Single Source of Truth)**. Never repeat any topic in `covered_topics.md`.

## Step 1 - Invent 5 Diverse Fresh Candidates (Defer All Criteria & Examples to `GEMINI.md`)
- Read `GEMINI.md` Section 2 before brainstorming. All topic criteria, illustrative pattern examples, the Science Rule, and user-override rules live exclusively in `GEMINI.md`.
- Treat any specific subjects or scenarios mentioned as examples in `GEMINI.md` strictly as pattern inspiration—**never pitch, copy, or get stuck on those example topics as-is** unless the user explicitly requested that specific subject.
- **Mandatory 5-Topic Batch Diversity (Best Variety — Zero Same-Formula Batches):** When no single topic is locked by the user, invent **5 completely fresh, instantly recognizable probable hits** mixed across **at least 4 distinct categories**:
  1. Weird, absurd, or unknown facts about a **famous person**
  2. Hidden secrets or absurd twists about an **iconic place, monument, or historical war/event**
  3. **Super-relatable everyday life** or shared human experiences
  4. **Familiar animals** or natural quirks with an absurd hidden trick
  5. **Playful "What If" / absurd collisions** — **capped at MAX 1–2 per 5-topic batch** (NEVER repeat the same `"What happens if..."` formula across 3+ candidates)
- If the user explicitly requested a subject, explore 5 fresh, varied angles on that subject without sticking to it on future runs.

## Step 2 - Mandatory 3-Keyword Saturation Filter + Proven-Demand `1M+` Outlier Priority
Run 3 distinct keyword searches via `youtube_research.py "<kw1>" "<kw2>" "<kw3>"` (or built-in YouTube search fallback if `YOUTUBE_API_KEY` is unset). Drop the topic if:
- **More than 2 (`> 2`) animated/explainer Shorts** on that exact angle were posted **within the last 6 months**, **OR**
- **5 or more (`>= 5`) all-time animated/explainer videos** already exist on that exact angle (strict animation-specific matching so documentaries/news do not trigger false rejections).

**Proven-Demand Single-Video Outlier Priority Rule:**
- If a candidate has **only 1 lone (or 1–2) dedicated video(s)** and it reached **millions of views (`1M+`)** while staying under the saturation caps above, **prioritize and pick it as a top probable hit** (`[PROVEN DEMAND: 1M+ OUTLIER]`)—it proves massive audience demand that has not been consumed yet.

Save output to `topic_research.json` and set `meta.topic_research_verified: true` in `animation_blueprint.json`.

## Step 3 - 5-Micro-Detail Gate & Independent `topic-script-director` QA Gate
Require at least 5 concrete, drawable micro-details from verified sources. Do **NOT** self-grade with a soft score — submit all **5** candidates together as a batch to the independent `.agents/plugins/honey-badger-qa/agents/topic-script-director.md` subagent (verifying both individual gates and batch diversity) and iterate until `VERDICT: APPROVED` before presenting to the user (`TOPIC_GATE`).

## Step 4 - Output Format
1. Candidate Evaluation Table (all **5** diverse probable hits with: Working Title, Category, Universal Subject & Attached Emotion, Hook Seed, Saturation Check counts + `[PROVEN DEMAND: 1M+ OUTLIER]` flag if applicable, and `topic-script-director` verdict).
2. Winning `script-writer` Brief: Topic Title & Category/Angle, YouTube Saturation & Proven-Demand Proof (3 queries), Target Format (`A`, `B`, `C`), Hook Seed + Replay-Loop Seed, Core Emotion & Tone, Character Voice Opportunities, Verified Micro-Detail Fact Bank (6+ concrete details + URLs), and 6+ Visual Props/Gags.
