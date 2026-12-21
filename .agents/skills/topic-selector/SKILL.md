---
name: topic-selector
description: Discover and validate high-retention video topics for Mixed-Media Photorealistic DSLR videos (Format A Shorts and Format C 8-10m Long-Form; Format B retired) strictly following GEMINI.md Section 2 as the Single Source of Truth. For Format C, hunts YouTube for 700K+/1.1M+ stickman explainers or made-up What-If/weird hypothetical outlier videos and twists their angle with packaging-first pitches. For Format A, mixes 5 diverse categories (max 1-2 What-Ifs), prioritizing proven-demand 1M+ single-video outliers, covered_topics.md deduplication, the 3-Keyword Saturation Filter, and independent topic-script-director QA.
---
# Topic Selector

Discovers and validates **brand-new, highest-probability hit topics** strictly following **`GEMINI.md` (Section 2 — Single Source of Truth)** for **Format A (Shorts)** and **Format C (8–10 min Long-Form; Format B retired)**. Never repeat any topic in `covered_topics.md`.

## Step 1A - Format C Outlier Hunt & Angle-Twist Workflow (8–10 min Long-Form)
When researching for **Format C**, do NOT pitch obscure weird-history trivia:
1. **Live YouTube Outlier Hunt:** Search YouTube live for stickman explainers or hypothetical/made-up "What If" & weird-scenario videos with **700,000+ to 1,100,000+ views** (prioritizing proven hits with basic stickman/slideshow visuals or untouched sequel/twist angles).
2. **Angle Twist:** Twist the core constraint (duration, reversal, survival/recovery aftermath, or escalated stakes) so the video rides proven browse demand while feeling fresh.
3. **Packaging-First Pitch (3–5 Candidates):** Present Outlier Proof (video title, URL, verified view count `>= 700K`), Twisted Angle, 2–3 High-CTR Title Options, Thumbnail Concept, and 3-Keyword Saturation Check (`PASS`).

## Step 1B - Format A Diverse 5-Topic Batch (Shorts, Defer All Criteria & Examples to `GEMINI.md`)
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
Require at least 5 concrete, drawable micro-details from verified sources. Do **NOT** self-grade with a soft score — submit candidates to the independent `.agents/plugins/honey-badger-qa/agents/topic-script-director.md` subagent and iterate until `VERDICT: APPROVED` before presenting to the user (`TOPIC_GATE`).

## Step 4 - Output Format
1. Candidate Evaluation Table (Format C: 3–5 Packaging-First Outlier Twists with Outlier Proof, Twisted Angle, Titles, Thumbnail Concept, Saturation Check; Format A: 5 diverse probable hits with Working Title, Category, Universal Subject & Attached Emotion, Hook Seed, Saturation Check counts + `[PROVEN DEMAND: 1M+ OUTLIER]` flag if applicable, and `topic-script-director` verdict).
2. Winning `script-writer` Brief: Topic Title & Category/Angle, YouTube Saturation & Proven-Demand Proof (3 queries), Target Format (`A` or `C`), Hook Seed + Replay-Loop Seed (Format A) or 5-Chapter Retention Map (Format C), Core Emotion & Tone, Character Voice Opportunities, Verified Micro-Detail Fact Bank (6+ concrete details + URLs), and 6+ Visual Props/Gags.
