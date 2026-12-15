---
name: topic-selector
description: Discover, score, and validate high-retention video topics anchored in widely accepted famous subjects (monuments, places, wars, absurd rules, animal habits) with hidden secrets — or 2-famous-things blended What-If collisions — using covered_topics.md deduplication and a 3-Keyword 6-Month + All-Time YouTube Saturation Filter.
---
# Topic Selector

Discovers high-retention topics following `GEMINI.md`: **widely accepted famous subjects people think they know** (monuments, historic places, wars, global icons, weird absurd rules/laws, bizarre hidden animal habits) revealing a shocking hidden truth. Do **NOT** default to solo generic "What If" clichés. Never repeat any topic in `covered_topics.md`.

## Content Pillars
1. **Widely Accepted Famous Thing + Hidden/Weird/Absurd Secret (Primary):** Famous monuments, places, wars, everyday icons, weird absurd rules/laws, or strange hidden animal habits where viewers feel they know the subject yet are missing the secret.
2. **2-Famous-Things Blended Absurd "What If" (Only if doing a What-If):** Never a solo generic What-If — MUST collide **two famous people, places, or icons in one absurd high-stakes situation**.
3. **Billionaire/Founder Egos, Historical Rulers & High-Stakes Survival Collisions:** High-stakes ego, rivalry, betrayal, and survival (advertiser-safe framing).
4. **Science Rule:** Ban dry academic lab biographies; allow everyday or visceral natural/animal/physical phenomena only when instantly relatable and visual.

## Step 2 - Mandatory 3-Keyword Saturation Filter (6-Month + All-Time Cliché Check)
Run 3 distinct keyword searches via `youtube_research.py "<kw1>" "<kw2>" "<kw3>"`. Drop the topic if:
- **More than 2 (`> 2`) animated/explainer Shorts** on that exact angle were posted **within the last 6 months**, **OR**
- **5 or more (`>= 5`) all-time animated/explainer videos** already exist on that exact angle (blocks overused evergreen YouTube clichés).

Save output to `topic_research.json` and set `meta.topic_research_verified: true` in `animation_blueprint.json`.

## Step 3 - 5-Micro-Detail Gate & 40-Point Rubric (`32+/40` to Greenlight)
Require at least 5 concrete, drawable micro-details from verified sources. Score out of 40:
1. **Curiosity Challenge & Visceral Hook (`/10`)**
2. **Thriller Urgency, Emotional Stakes & Multi-Voice Potential (`/10`)**
3. **Mixed-Media Photorealistic DSLR Visual Playground & Animation Potential (`/10`)**
4. **Freshness & Dual Saturation Pass (`/10`)**

## Step 4 - Output Format
1. Candidate Evaluation Table (top 3 candidates).
2. Winning `script-writer` Brief: Topic Title & Pillar, YouTube Saturation Proof (3 queries), Target Format (`A`, `B`, `C`), Complete Direct-Action Hook Seed + Replay-Loop Seed, Thriller Urgency + Emotion Angle, 1–2 Natural Character Voice Opportunities, Verified Micro-Detail Fact Bank (6+ concrete details + URLs), and 6+ Visual Props/Gags.
