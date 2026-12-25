---
name: topic-selector
description: Discover and validate high-retention video topics for Honey Badger Mixed-Media Photorealistic DSLR videos (Format A Shorts 35-42s and Format C 8-10m Long-Form; Format B retired) strictly following GEMINI.md Section 2 as the Single Source of Truth. Enforces the Tell-a-Friend shareability filter on every candidate, zero-hashtag clean titles, and polarizing comment prompts. For Format C, hunts YouTube for 700K+/1.1M+ stickman explainers or made-up What-If/weird hypothetical outlier videos and crafts bold creative angle twists (not just tweaking duration) with clean packaging-first pitches. For Format A, pitches 5 high-stakes What-If, What Actually Happens, hidden-mechanics, and survival breakdown candidates for Male 25-34 across varied domains, prioritizing proven-demand 1M+ single-video outliers, covered_topics.md deduplication, the 3-Keyword Saturation Filter, anti-suppression safety, and independent topic-script-director QA.
---

# Topic Selector

Discovers and validates **brand-new, highest-probability hit topics** strictly following **`GEMINI.md` (Section 2 — Single Source of Truth)** and `docs/FORMAT_C_SPEC.md` for **Format A (Shorts)** and **Format C (8–10 min Long-Form; Format B retired)**. Never repeat any topic in `covered_topics.md`.

## Step 1A - Format C Outlier Hunt & Creative Angle-Twist Workflow (8–10 min Long-Form)
When researching for **Format C**, do NOT pitch obscure weird-history trivia:
1. **Live YouTube Outlier Hunt:** Search YouTube live for stickman explainers or hypothetical/made-up "What If" & weird-scenario videos with **700,000+ to 1,100,000+ views** (prioritizing hits with basic stickman/slideshow visuals or untapped sequel angles).
2. **Genuine Creative Angle Twist (NOT Just Flipping Duration):** Never copy the outlier verbatim, and **do NOT settle for lazy number/duration swaps** (changing "30 days" to "100 days" alone is not a real twist). Reframe the premise boldly via premise reversal, POV/scale shift, hidden aftermath/recovery, world/era collision, or an escalated physical/social constraint stack.
3. **Tell-a-Friend Shareability Filter (Mandatory):** Verify each twist triggers an immediate *"wait, really? I have to send this to my friend"* share or debate impulse. Drop passive trivia that viewers watch silently without sharing.
4. **Packaging-First Pitch (3–5 Candidates):** Present Outlier Proof (video title, URL, verified view count `>= 700K`), Creative Twisted Angle, Tell-a-Friend Shareability Hook, 2–3 Clean High-CTR Title Options (**zero hashtags**, no `"shoot/shot/gun/kill"` triggers), Thumbnail Concept (no weapons pointed at viewer), 1-line Polarizing Comment Prompt, and 3-Keyword Saturation Check (`PASS`).

## Step 1B - Format A High-Stakes 5-Topic Batch (Shorts, Defer Criteria & Examples to `GEMINI.md`)
- Read `GEMINI.md` Section 2 before brainstorming. All topic criteria, illustrative pattern examples, the Science Rule, anti-suppression safety rules, and user-override rules live exclusively in `GEMINI.md`.
- Treat any specific subjects or scenarios mentioned as examples in `GEMINI.md` strictly as pattern inspiration—**never pitch, copy, or get stuck on those example topics as-is** unless the user explicitly requested that specific subject.
- **Mandatory 5-Topic High-Stakes Batch (Consistent Male 25–34 Niche, Varied Domains):** When no single topic is locked by the user, invent **5 completely fresh, instantly recognizable probable hits** aligned with Honey Badger's core **high-stakes "What If", "What Actually Happens If...", hidden-mechanics, and survival/engineering** pillar across varied real-world domains (transport & aviation, law/police & security, engineering & infrastructure, extreme survival & nature, geopolitics & power). Do **NOT** cap What-Ifs at 1–2 or dilute batches with random art/weird-history trivia.
- **Tell-a-Friend Shareability Filter (Mandatory):** Every candidate MUST pass the *"would a 28-year-old guy actually text this to his group chat?"* test (shocking hidden rule, counterintuitive survival hack, or polarizing social dilemma). Drop passive facts with zero share impulse.

## Step 2 - Deduplication & Live 3-Keyword YouTube Saturation Filter
Check `covered_topics.md` first. Run 3 distinct keyword searches via `youtube_research.py "<kw1>" "<kw2>" "<kw3>" --out projects/<slug>/topic_research.json` (or live YouTube search fallback for Format C 700K+ outlier & long-form checks).
- Drop any candidate/twist with `> 2` recent (6-month) animated explainers OR `>= 5` all-time animated explainers.
- Flag lone `1M+` view low-saturation Format A candidates as `[PROVEN DEMAND: 1M+ OUTLIER]`.
- Save output to `topic_research.json` and set `meta.topic_research_verified: true` in `animation_blueprint.json`.

## Step 3 - 5-Micro-Detail Gate, Tell-a-Friend Filter, Anti-Suppression Safety & Independent `topic-script-director` QA Gate
Require at least 5 concrete, drawable micro-details from verified sources, verify the **Tell-a-Friend** shareability hook + **zero-hashtag clean title** (`< 55 chars` Format A / `<= 60 chars` Format C), and verify zero weapon-pointed-at-viewer or `"shoot/shot/gun/kill"` title/thumbnail/hook triggers. Do **NOT** self-grade — submit candidates to the independent `.agents/plugins/honey-badger-qa/agents/topic-script-director.md` subagent and iterate until `VERDICT: APPROVED` before presenting to the user (`TOPIC_GATE`).

## Step 4 - Output Format
1. Candidate Evaluation Table (Format C: 3–5 Packaging-First Creative Outlier Twists with Outlier Proof, Twisted Angle, Tell-a-Friend Hook, Clean Zero-Hashtag Titles, Thumbnail Concept, Polarizing Comment Prompt, Saturation Check; Format A: 5 high-stakes probable hits with Clean Zero-Hashtag Working Title `< 55 chars`, Domain, Universal Subject & Immediate Stakes, Tell-a-Friend Shareability Hook, Hook Seed, Saturation Check counts + `[PROVEN DEMAND: 1M+ OUTLIER]` flag if applicable, and `topic-script-director` verdict).
2. Winning `script-writer` Brief: Clean Zero-Hashtag Topic Title & Domain/Angle, YouTube Saturation & Proven-Demand Proof (3 queries), Target Format (`A` or `C`), Tell-a-Friend Shareability Angle + Polarizing Pinned-Comment Seed, Hook Seed + `0:05–0:08` Pivot Seed + `~0:20–0:25` Midpoint Twist Seed + Replay-Loop Seed (Format A) or 5-Chapter Retention Map (Format C), Core Emotion & Tone, Character Voice Opportunities, Verified Micro-Detail Fact Bank (6+ concrete details + URLs), and 6+ Visual Props/Gags.
