---
name: topic-selector
description: Discover, score, and validate genuinely obscure, un-covered, high-retention video topics for Mixed-Media Kinetic Collage YouTube Shorts & explainers using untapped live sources (regional non-US stories, 2024-2026 bizarre news, Atlas Obscura, Rest of World, r/HobbyDrama, niche sports/municipal feuds — banning r/todayilearned and LLM memory recycling), a 3-Keyword YouTube Saturation Kill-Switch (run 3 different keyword searches per topic; drop if > 2 videos exist), covered_topics.md deduplication, a 5-Micro-Detail visual gate, and a 40-point rubric. Use whenever the user asks to find a video topic, pick what video to make next, research fresh YouTube ideas, or generate a topic brief for script-writer. Does NOT write the full script or design scenes.
---
# Topic Selector

Discovers genuinely obscure, un-covered, scroll-stopping true stories—never recycled LLM listicle clichés or `r/todayilearned` repeats—and turns the top validated candidate into a micro-detail-rich brief for `script-writer`. Pipeline position: Stage 1 (`topic-selector`) -> Stage 2 (`script-writer`) -> Stage 3–4 (VO + `words.json`) -> Stage 5 (`designer` + Gatekeeper) -> Stage 6–7.5 (Gen + Asset QC) -> Stage 8 (`animator`) -> Stage 9 (`audio-designer`) -> Stage 9.5 (Mute-Test Audit).

## Step 1 - Untapped Live Discovery (BAN `r/todayilearned` & Memory Recycling)

**NEVER brainstorm topics from parametric memory, and NEVER scrape `r/todayilearned` or "top 50 weird history facts" listicles** (every Shorts channel has already milked them). Always run live web searches across **untapped, low-saturation sources** to surface **6–8 genuinely fresh candidates**:

1. **Non-US / Regional Stories Untouched by English Shorts:** Bizarre true incidents from Japan, South Korea, India, Brazil, Eastern Europe, Scandinavia, Australia, or Latin America that were huge locally but barely exist on English YouTube Shorts.
2. **Recent Bizarre Real-World Incidents (Last 12–36 Months):** Verified wild news from 2024–present (*The Guardian*, *AP*, *BBC*, *Rest of World*, *Reuters*) that has NOT entered the recycled history canon yet.
3. **Deep-Cut Archives & Niche Feuds:** *Atlas Obscura*, *Damn Interesting*, *Smithsonian Magazine*, *r/HobbyDrama*, obscure trademark/patent wars, bizarre sports rulebook exploits, maritime/aviation quirks, and petty small-town municipal feuds.

**High-Retention Story Lanes:**
- **Petty Obsessions & Bureaucratic Absurdity:** Leaders, towns, or companies going to hilariously specific extremes over a tiny goal (and doubling down when it backfires).
- **Clever Loopholes & Rulebook Exploits:** Everyday people legally outsmarting sports leagues, contests, transit systems, banks, or governments using obscure fine print.
- **Audacious Impostors, Feuds & Revenge:** Real rivalries, fake-it-till-you-make-it schemes, or hilariously petty public revenge backed by verified records.

### Hard Overdone-Cliché Blacklist & `covered_topics.md` Check (Automatic REJECT)
- **Check `covered_topics.md` (and `projects/`) in the repo FIRST** — never suggest any topic already produced or rejected on this channel.
- **BANNED unless explicitly requested:**
  - *Recycled 3D-science trivia:* holding in a sneeze, cracking knuckles, swallowing gum, brain freeze, yawning.
  - *Over-milked viral Shorts clichés:* Pigeon Poop Big Bang (Penzias & Wilson), American Airlines AAirpass (Steve Rothstein), Phoebus Lightbulb Cartel, Hoover Free Flights, Pepsi Harrier Jet, Balloonfest '86, Great Emu War, Victor Lustig / Eiffel Tower, D.B. Cooper, Tarrare, Man Who Bought Google.com for $12, Reg Spiers Mailing Himself in a Crate, Longyearbyen Illegal to Die, Andrew Carlssin Time Traveler, Pizza Bomber, McDonald's Coffee Lawsuit, Operation Paul Bunyan, Michael Malloy, David Phillips Pudding Guy, 1904 St. Louis Olympic Marathon, Fanta / Nazi Coca-Cola, Red Bull Gives You Wings Lawsuit, Michel Lotito Man Who Ate a Plane, Killdozer, Action Park, Pepsi Navy, Tanganyika Laughter Epidemic, Dancing Plague of 1518, Kim Jong Il Ostriches / Fast Food.

## Step 2 - 3-Keyword YouTube Saturation Kill-Switch (BEFORE Nomination)

For EVERY shortlisted candidate (top 4–5), run **3 different keyword searches** about the same topic via `youtube_research.py "<kw1>" "<kw2>" "<kw3>"` (or 3 `youtube_mcp:search` calls when no API key is set) using varied angles (e.g., protagonist/entity name, core object/loophole, and `<topic> shorts` or `<topic> story`), then deduplicate matching videos across all 3 searches.

| YouTube Saturation Check (Across 3 Keyword Searches) | Decision |
| :--- | :--- |
| **0–2** total videos exist about that exact story | **PASS (Fresh / Un-Covered)** — eligible for production |
| **More than 2 (`> 2`)** videos ALREADY exist about that exact story (regardless of view count) | **AUTOMATIC DROP** — too saturated. Drop it and pull a fresher candidate. |

*(Do NOT require a 1M+ view proof video on the exact same story—that only guarantees the story is already saturated. Look for proven human-interest appeal in journalism/regional news/niche forums + wide-open YouTube Shorts territory.)*

## Step 3 - 5-Micro-Detail Gate & 40-Point Rubric

Before scoring, apply the **5-Micro-Detail Gate** (matched to `script-writer`'s Deadpan Snowball style):
- Can you list **at least 5 concrete, weird, instantly drawable micro-details** from verified sources (specific objects, petty rules, funny measurements, absurd reactions—not just 1 headline fact)? If NO -> **REJECT**.

Score the surviving top 3 candidates strictly out of **40 points** (**greenlight ONLY `32+/40`**):

1. **2-Second Absurd Premise Hook (`/10`):** Does sentence 1 immediately hook via an outrageous goal, petty feud, or loophole—with zero leading date and without spoiling the ending?
2. **Escalating Snowball & Ironic Payoff (`/10`):** Does it have **5+ escalating absurd micro-details** leading to a sharp midpoint twist/consequence and a gut-punch deadpan ironic closer (never a dry legal footnote)?
3. **Mixed-Media Visual Playground (`/10` — CRITICAL):** Does it naturally supply **6+ distinct, hyper-visual physical settings, crowds, vehicles, maps, or props** for our 2.5D collage pipeline?
4. **True Freshness & Zero Shorts Saturation (`/10`):** Passed the 3-Keyword YouTube Kill-Switch (`<= 2` existing videos across 3 searches), zero blacklist overlap, zero `covered_topics.md` overlap.

## Step 4 - Build the Verified Micro-Detail Fact Bank

For the #1 winning topic (`>= 32/40`), verify **6+ concrete, visualizable micro-details** from primary/reputable web sources so `script-writer` and `designer` never guess:
- Exact real-world names, places, amounts, and quirky physical details (translated into simple everyday visual English—zero corporate/legal jargon).
- The exact 3-beat narrative handoff for `script-writer`: **Absurd-Premise Hook Seed** -> **5+ Escalating Micro-Details** -> **Midpoint Turn & Gut-Punch Deadpan Closer Seed**.
- **6+ Concrete Visual Props / Settings** mapped directly for `designer`.
- Reminder: Once the user approves a topic, append it to `covered_topics.md` so it is never pitched again.

## Step 5 - Output Format

1. **Candidate Evaluation Table:** Compare the top 3 live-discovered candidates side-by-side (`Topic`, `Source/Region`, `YouTube Shorts Count`, `Hook /10`, `Snowball /10`, `Visual /10`, `Fresh /10`, `Total /40`, `Decision`).
2. **Winning `script-writer` Brief:**
   - **Topic Title & Lane**
   - **YouTube Saturation Proof:** All 3 keyword queries + total unique matching YouTube videos (`0`, `1`, or `2`).
   - **Target Format:** `Format A (45–60s)`, `Format B (3–5 min)`, or `Format C (10–15 min)`.
   - **Absurd-Premise Hook Seed (Zero Leading Date)**
   - **Midpoint Escalation & Gut-Punch Ironic Closer Seed**
   - **Verified Micro-Detail Fact Bank (6+ Concrete Drawable Details + Source URLs)**
   - **Visual Playground Preview:** 6+ distinct physical scenes/props ready for Mixed-Media Kinetic Collage.

## Gotchas

- Never fabricate YouTube search counts or view counts—report only verified tool outputs.
- Never pull from `r/todayilearned` top-of-all-time or brainstorm from memory alone.
- Never approve a topic with `> 2` existing YouTube videos across the 3 keyword searches or `< 5` drawable micro-details.
- Never write the full spoken script inside `topic-selector`; hand off the structured brief to `script-writer`.
