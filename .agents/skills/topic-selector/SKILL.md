---
name: topic-selector
description: Discover and validate fresh high-retention video topics for Mixed-Media Photorealistic DSLR videos strictly following GEMINI.md Section 2 as the Single Source of Truth, using covered_topics.md deduplication, the 3-Keyword Saturation Filter, and independent topic-script-director QA.
---
# Topic Selector

Discovers and validates **brand-new** high-retention topics strictly following **`GEMINI.md` (Section 2 — Single Source of Truth)**. Never repeat any topic in `covered_topics.md`.

## Step 1 - Invent Fresh Candidates (Defer All Criteria & Examples to `GEMINI.md`)
- Read `GEMINI.md` Section 2 before brainstorming. All topic criteria, illustrative pattern examples, the Science Rule, and user-override rules live exclusively in `GEMINI.md`.
- Treat any specific subjects or scenarios mentioned as examples in `GEMINI.md` strictly as pattern inspiration—**never pitch, copy, or get stuck on those example topics as-is** unless the user explicitly requested that specific subject.
- When no topic is specified by the user, invent **3–5 completely fresh, everyday-common, instantly recognizable topic candidates** in the spirit of `GEMINI.md`. If the user explicitly requested a subject, explore fresh angles on that subject without sticking to it on future runs.

## Step 2 - Mandatory 3-Keyword Saturation Filter (6-Month + All-Time Animation Cap)
Run 3 distinct keyword searches via `youtube_research.py "<kw1>" "<kw2>" "<kw3>"`. Drop the topic if:
- **More than 2 (`> 2`) animated/explainer Shorts** on that exact angle were posted **within the last 6 months**, **OR**
- **5 or more (`>= 5`) all-time animated/explainer videos** already exist on that exact angle (strict animation-specific matching so documentaries/news do not trigger false rejections).

Save output to `topic_research.json` and set `meta.topic_research_verified: true` in `animation_blueprint.json`.

## Step 3 - 5-Micro-Detail Gate & Independent `topic-script-director` QA Gate
Require at least 5 concrete, drawable micro-details from verified sources. Do **NOT** self-grade with a soft score — submit the top 3–5 candidates to the independent `.agents/plugins/honey-badger-qa/agents/topic-script-director.md` subagent and iterate until `VERDICT: APPROVED` before presenting to the user (`TOPIC_GATE`).

## Step 4 - Output Format
1. Candidate Evaluation Table (top 3–5 candidates with: Working Title, Universal Subject & Attached Emotion, 1.5s Hook Seed, Saturation Check counts, and `topic-script-director` verdict).
2. Winning `script-writer` Brief: Topic Title & Angle, YouTube Saturation Proof (3 queries), Target Format (`A`, `B`, `C`), Hook Seed + Replay-Loop Seed, Core Emotion & Tone, Character Voice Opportunities, Verified Micro-Detail Fact Bank (6+ concrete details + URLs), and 6+ Visual Props/Gags.
