---
name: topic-selector
description: Research, validate, and select high-demand, low-competition video topics for stickman explainer videos prioritized around Unhinged True Blunders, Bureaucratic Absurdity, and Bizarre Real-World Incidents using live YouTube Data API v3 research (youtube_research.py) and strict anti-cliche filtering. Use whenever the user asks to find a video topic, pick what video to make next, research viral YouTube ideas, check YouTube format gaps (Shorts vs Long), or generate a topic brief for script-writer. Does NOT write the full script or design scenes.
---
# Topic Selector

Finds under-covered, high-retention topics using live YouTube Data API v3 data (`youtube_research.py`) and turns the best candidate into a verified brief for `script-writer`. Pipeline position: `topic-selector` -> `script-writer` -> TTS voiceover -> `designer` -> Stage 5 Gatekeeper -> `animator` -> `audio-designer` mux.

## Step 1 - Prioritize Unhinged True Blunders (Anti-Cliche Channel Pillars)

Prioritize **Pillar 1 (Primary Lane)** for 70%+ of uploads. Only pick Pillars 2–4 when they pass the strict Anti-Cliche Filter below:

1. **Unhinged True Blunders, Bureaucratic Absurdity & Bizarre Real-World Incidents (PRIMARY LANE):** Real historical, engineering, corporate, or everyday disasters where human logic or bureaucracy spiraled out of control (e.g., an athlete mailing himself across the world in a wooden crate, a charity releasing 1.5 million balloons that shut down an airport, a guy buying Google.com for $12, a town where it is literally illegal to die, a bank accidentally wiring $900M).
2. **Weird, Testable Brain & Perception Glitches:** Specific, lesser-known psychological experiments or sensory misfires viewers can test themselves (e.g., the Strange-Face Illusion, Choice Blindness, Upside-Down Goggles experiment).
3. **Absurd Survival Math:** Specific extreme survival edge cases driven by real engineering/physics math (e.g., surviving overnight locked inside a bank vault, living undetected inside a giant store, 60-day clockless cave isolation).
4. **Surreal Everyday Design Traps:** Hidden laws or psychological traps built into everyday spaces (e.g., the Gruen Transfer, fake elevator close-door buttons, why plane cabin lights dim before landing).

### Hard Anti-Cliche Ban (The Zack D. Films Filter)
- **REJECT** recycled "Top 100 Fun Facts" trivia that 3D medical/science Shorts channels have already squeezed dry (e.g., holding in a sneeze, cracking knuckles, swallowing gum, brain freeze, why we yawn, generic "time slows down when falling").
- If a candidate is a well-known trivia question, **kill it** unless it is rebuilt around a specific, obscure real-world incident with verifiable names, numbers, and absurd consequences.

## Step 2 - Live YouTube Data API v3 Validation (`youtube_research.py`)

Never guess view counts or Shorts saturation. Run the local YouTube Data API v3 tool on every candidate topic (it automatically reads `YOUTUBE_API_KEY_shivansh` from `E:\google vids`, repo root, or environment variables):

```bash
python .agents/skills/topic-selector/scripts/youtube_research.py "<candidate query>" --max 10
```

Evaluate every candidate against the **Format-Gap Matrix**:

| What `youtube_research.py` Shows | Decision & Target Format |
| :--- | :--- |
| Long video (8+ min) has 200K–5M+ views, `shorts_saturated: false` (no dominant <60s Short) | **GREENLIGHT Format A (Short, 45–60s)** |
| Viral Short exists, but NO deep 2D/storyteller Long breakdown (5–15 min) | **GREENLIGHT Format B (3–5 min) or Format C (10–15 min)** |
| `shorts_saturated: true` (2+ Shorts already >= 500K views from 3D trivia/explainer channels) | **REJECT for Format A** (either pivot to Format B/C deep story or pick a fresher topic) |
| Zero demand across YouTube AND web/Reddit threads | **REJECT** |

## Step 3 - Build the Verified Incident & Fact Bank

Run a focused research pass on the winning topic to collect **4 to 6 concrete, verifiable facts** so `script-writer` never relies on pop-science myths or vague filler ("doctors have documented cases"):
- Exact real-world people, organizations, locations, and mechanisms (never invent dialogue or fake stats).
- Concrete numbers (dollars, feet, minutes, PSI, temperatures, probabilities).
- Vivid visual scale comparisons and 4–5 concrete physical props/cutaways the 2D pipeline can animate.
- The final deadpan twist, loophole, or ironic aftermath.

## Step 4 - Output Format

Deliver two clear sections in every response:

1. **Candidate Evaluation Table:** Compare the top 3 API-checked candidates (`Topic`, `Pillar`, `API View Proof`, `Shorts Saturated?`, `Format Gap`, `Decision`).
2. **Winning `script-writer` Brief:**
   - **Topic Title and Pillar**
   - **YouTube API Validation Proof:** Exact top video title, channel, view count, duration, and format gap returned by `youtube_research.py`.
   - **Target Format:** `Format A (45–60s)`, `Format B (3–5 min)`, or `Format C (10–15 min)`.
   - **Opening Hook Angle (Zero Leading Date, Story-Matched POV):** A <= 3-second consequence/action hook matching `script-writer` POV (third-person for true stories; second-person `"you"` for hypotheticals/brain glitches) — **NEVER** opening with a year or date.
   - **Verified Fact Bank:** 4 to 6 concrete verifiable facts, numbers, physical props/gags, and the final deadpan payoff.

## Gotchas

- Never fabricate YouTube view counts or skip running `youtube_research.py`.
- Never greenlight recycled 3D-trivia clichés when `shorts_saturated: true`.
- Never write the full spoken script inside `topic-selector`; hand off the structured brief to `script-writer`.
