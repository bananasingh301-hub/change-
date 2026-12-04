---
name: topic-selector
description: Research, validate, and select high-demand, low-competition video topics for stickman explainer videos across 5 Curiosity, Science & Nostalgia Pillars using YouTube curiosity-gap arbitrage, viral public curiosity threads, and real-time trend scoring. Use whenever the user asks to find a video topic, pick what video to make next, research viral YouTube ideas, check YouTube format gaps (Shorts vs Long), or generate a topic brief for script-writer. Does NOT write the full script or design scenes.
---
# Topic Selector

Finds high-demand, low-competition curiosity, science, and nostalgia topics and turns the best candidate into a research-backed brief for `script-writer`. Pipeline position: `topic-selector` -> `script-writer` -> TTS voiceover -> `designer` -> `animator` -> `audio-designer` mux.

## When to Use

- The user asks for video ideas, viral topics, niche research, or what video to make next.
- The user wants to check YouTube competition and format gaps (Short vs. Mid-Form vs. Long-Form) around a curiosity, science, survival, or universal human-habit topic.
- The user wants a research-backed topic brief with real-world physics, biology, or psychology mechanisms for `script-writer`.

## Step 1 - Filter by the 5 Stickman Curiosity, Science & Nostalgia Pillars

Restrict topic discovery **strictly** to these **5 high-retention Stickman Curiosity, Science & Nostalgia Pillars**:

1. **Absurd Survival ("Could You?"):** Wild survival hypotheticals tested with real biomechanics, physics, and math (e.g., outrunning a T-Rex, surviving bizarre falls, absurd animal matchups).
2. **Awkward 3 AM Brain & Body Glitches:** Hyper-relatable weird mental or physical sensations explained with real neuroscience and biology (e.g., sudden urges on high ledges, cringing at a 7-year-old memory at 2 AM, holding in a sneeze).
3. **Impossible Physics Escalations:** Breaking one rule of reality and simulating the real chain-reaction math (e.g., gravity flipping sideways for 3 seconds, everyone jumping at once, extreme speed/scale thought experiments).
4. **Everyday Paranoia & Myths (Scientifically Tested):** Childhood fears, weird "what if I never..." questions, and urban legends put through real numbers and physics.
5. **Universal Nostalgia & Unspoken Human Habits ("Things Everybody Does, Nobody Explains Why"):** Shared nostalgic quirks and weird unspoken behaviors everyone secretly does (e.g., racing raindrops on car windows, turning down the radio to see better while parking, childhood perception illusions, awkward universal social reflexes) explained through real psychology, perception science, or evolutionary biology.

Reject topics outside these 5 pillars (such as dry political commentary, celebrity gossip, or pure news recaps without a testable scientific, biomechanical, or psychological mechanism) unless the user explicitly requests another niche.

## Step 2 - Run Curiosity-Gap Demand & Format-Gap Validation

Use YouTube search and web search (including viral public curiosity threads on `r/AskScience`, `r/NoStupidQuestions`, `r/Showerthoughts`, and `r/DoesAnybodyElse`) to test every candidate topic under one of two tracks. Never guess view counts or invent social metrics.

### Track 1 - Evergreen Curiosity & Format-Gap Arbitrage

1. **Demand Proof (YouTube + Public Curiosity Threads):**
   - Search YouTube for the topic (target **1,000,000+ views** on at least one existing video OR strong multi-hundred-thousand-view demand paired with high-upvote viral public curiosity threads on `r/AskScience`, `r/NoStupidQuestions`, `r/Showerthoughts`, or `r/DoesAnybodyElse`).
   - Look specifically for **execution gaps** where existing videos are dry textbook lectures, stock-footage slideshows, or shallow 10-second memes with **zero scientific stickman breakdown**.
2. **Apply the Format-Gap Matrix:**

| What Exists on YouTube | What Is Missing / Weak | Selected Format |
| :--- | :--- | :--- |
| Long video (8+ min) or dry lecture exists, but NO punchy Short (<60s) | Tight 45-second second-person simulation + scientific twist | **Format A** (Short, 35-60s) |
| Viral Short (<60s) or 10-second meme exists, but NO deep Long explainer (10-15 min) | Escalating stickman simulation + full physics/neuroscience breakdown | **Format C** (Long, 10-15 min) |
| Both Long and Short exist with 1M+ views | Check for a **stickman-simulation gap** (existing videos are >2 years old, dry talking-head lectures, or stock-footage slideshows with zero visual math or deadpan banter) | **Format B** (Mid-Form, 3-5 min) ONLY if a clear gap exists; otherwise **REJECT** |

### Track 2 - Rising Viral Curiosity / Trend (0-14 Days Old)

Use Track 2 for fresh viral questions, viral challenges, or newly trending scientific findings that have not had time to reach 1M YouTube views:

1. **Check Public Velocity Signals:** Search recent YouTube upload spikes (smaller channels getting 5x-10x normal views), viral `r/AskScience` / `r/NoStupidQuestions` / `r/Showerthoughts` / `r/DoesAnybodyElse` threads, and mainstream science/news coverage. Report only verifiable public signals without fabricating private API counts.
2. **Score Momentum and Hook (1-10 Scale):**
   - **Trend Velocity (1-10):** Breadth of public curiosity + rapid view/thread growth.
   - **Hook Strength (1-10):** Presence of an instant second-person dilemma, counterintuitive scientific verdict, or universal habit call-out in sentence 1.
   - **Threshold:** Greenlight only if **both scores are 7/10 or higher**. Assign **Format A** for fast single-mechanism questions or **Format B (3-5 min)** for multi-step escalations.

## Step 3 - Build the Verified Science / Psychology Fact Bank

Before outputting the winning topic, run a focused research pass on the winner to collect **4 to 6 concrete, verifiable scientific or psychological facts** so `script-writer` never relies on made-up pop-science myths:

- Exact real-world mechanisms (neuroscience, biomechanics, physics, perception science, or evolutionary biology).
- Concrete numbers (forces, speeds, pressures, neural delays, probabilities, or thresholds).
- Relatable visual scale comparisons (so `script-writer` and `designer` can translate abstract units into stickman visuals).
- The final scientific twist, survival loophole, or evolutionary payoff.

## Step 4 - Output Format

Deliver two clear sections in every response:

1. **Candidate Evaluation Table:** Compare the top 3 searched candidates side-by-side (`Topic`, `Pillar`, `Track`, `YouTube & Thread Proof`, `Format Gap`, `Hook Score`, `Decision`).
2. **Winning `script-writer` Brief:** Provide a structured handoff block for the #1 greenlit topic containing:
   - **Topic Title and Pillar**
   - **Validation Proof:** Exact YouTube gap found (with top video title, view count, upload age, and/or viral public curiosity thread signals).
   - **Target Format:** `Format A (35-60s)`, `Format B (3-5 min)`, or `Format C (10-15 min)` and why this length wins.
   - **Recommended Hook Type:** Pick the best fit from `script-writer` (`Hook Type A: Mid-Scenario Drop-In`, `Hook Type B: Absurd Scientific Verdict`, `Hook Type C: Universal Habit Call-Out`, or `Hook Type D: Impossible Premise`) plus a 1-sentence opening angle.
   - **Verified Science / Psychology Fact Bank:** 4 to 6 bulleted concrete mechanisms, numbers, relatable scale comparisons, and the final scientific twist or survival loophole.

## Gotchas

- Never fabricate YouTube view counts, Reddit upvotes, or social metrics. Only cite metrics visible in search results.
- Never approve a topic outside the **5 Stickman Curiosity, Science & Nostalgia Pillars** unless the user explicitly requests another niche.
- Never approve pop-science myths without verifying the real underlying physics, biology, or psychology mechanism.
- Never write the full spoken script inside `topic-selector`; hand off the structured brief so `script-writer` handles prose and TTS formatting.
