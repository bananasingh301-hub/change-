---
name: topic-selector
description: Discover and validate high-retention video topics for Mixed-Media Photorealistic DSLR videos anchored in universal subjects everyone knows and already feels an emotion about (everyday objects, studying/life, girls/boys, animals, famous people/places) + hidden absurd truths or overthinking What-If collisions, using covered_topics.md deduplication, 3-Keyword Saturation Filter, and independent topic-script-director QA.
---
# Topic Selector

Discovers high-retention topics following `GEMINI.md`: **things everyone already knows and already has an emotion attached to** (hate, love, fear, curiosity, amusement, or overthinking), revealing the weird, absurd, or unknown truth they never realized. Never repeat any topic in `covered_topics.md`.

## Content Pillars
1. **Universal Thing + Pre-Existing Emotion + Hidden/Absurd Secret (Primary):** Everyday things and universal experiences everyone knows and already feels strongly about — laptops, studying/homework (every student hates it), girls/boys/human habits, early human evolution, animals/snakes, famous people, and famous places — revealing the shocking, funny, or absurd hidden part they don't know.
2. **Overthinking + Famous Person / Historical Fact "What If" Collisions:** Relatable late-night overthinking mixed with famous people, iconic places, or real historical facts in one absurd scenario (e.g., *"What if Kim Jong Un kidnaps you?"*).
3. **Absurd Rules, Egos & Survival Collisions:** Relatable human stakes, absurd rules, and high-stakes rivalry or survival (advertiser-safe framing).
4. **Science Rule:** Ban dry academic lab biographies; allow everyday, evolutionary, or animal/physical phenomena only when instantly relatable, emotional, and visual.

## Step 2 - Mandatory 3-Keyword Saturation Filter (6-Month + All-Time Animation Cap)
Run 3 distinct keyword searches via `youtube_research.py "<kw1>" "<kw2>" "<kw3>"`. Drop the topic if:
- **More than 2 (`> 2`) animated/explainer Shorts** on that exact angle were posted **within the last 6 months**, **OR**
- **5 or more (`>= 5`) all-time animated/explainer videos** already exist on that exact angle (strict animation-specific matching so documentaries/news do not trigger false rejections).

Save output to `topic_research.json` and set `meta.topic_research_verified: true` in `animation_blueprint.json`.

## Step 3 - 5-Micro-Detail Gate & Independent `topic-script-director` QA Gate
Require at least 5 concrete, drawable micro-details from verified sources. Do **NOT** self-grade with a soft score — submit the top 3–5 candidates to the independent `.agents/plugins/honey-badger-qa/agents/topic-script-director.md` subagent and iterate until `VERDICT: APPROVED` before presenting to the user (`TOPIC_GATE`).

## Step 4 - Output Format
1. Candidate Evaluation Table (top 3–5 candidates with: Working Title, Universal Subject & Attached Emotion, 1.5s Hook Seed, Saturation Check counts, and `topic-script-director` verdict).
2. Winning `script-writer` Brief: Topic Title & Pillar, YouTube Saturation Proof (3 queries), Target Format (`A`, `B`, `C`), 1.5–2.0s Emotional/Contradiction Hook Seed + Replay-Loop Seed, Core Emotion & Tone (natural, not forced thriller), 1–2 Natural Character Voice Opportunities, Verified Micro-Detail Fact Bank (6+ concrete details + URLs), and 6+ Visual Props/Gags.
