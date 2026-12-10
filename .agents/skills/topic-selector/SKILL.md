---
name: topic-selector
description: Discover, score, and validate genuinely fresh, high-retention video topics for Mixed-Media Kinetic Collage YouTube Shorts & explainers using live outlier discovery, YouTube format-gap + outlier-ratio analysis (youtube_research.py or youtube_mcp:search), an Overdone Weird-History Blacklist, and a 40-point Viral + Visual-Playground rubric. Use whenever the user asks to find a video topic, pick what video to make next, research viral YouTube ideas, check YouTube format gaps (Shorts vs Long), or generate a topic brief for script-writer. Does NOT write the full script or design scenes.
---
# Topic Selector

Discovers genuinely fresh, scroll-stopping, visually rich true stories—never recycled LLM listicle clichés—and turns the top validated candidate into a research-backed brief for `script-writer`. Pipeline position: `topic-selector` -> `script-writer` -> TTS voiceover -> `designer` -> Stage 5 Gatekeeper -> `animator` -> `audio-designer` mux.

## Step 1 - Live Discovery First (Zero Memory Recycling)

**NEVER brainstorm topics purely from parametric memory.** Always run live discovery searches first (web search across Reddit `r/todayilearned`, `r/HobbyDrama`, `r/UnresolvedMysteries`, court/news archives, consumer loophole threads, or recent breakout storytelling videos) to surface **5–8 genuinely fresh candidates** in our high-retention lanes:

1. **Clever Loopholes & System Exploits (PRIMARY LANE):** Everyday people who legally outsmarted airlines, banks, lotteries, governments, or corporations for absurd rewards (free flights, free VIP meals, tax/coin loopholes, glitch payouts).
2. **Unhinged Corporate & Bureaucratic Blunders:** Self-inflicted institutional disasters with an escalating twist and ironic public backlash.
3. **Audacious Cons, Heists & Impostors:** High-charm or hilariously sloppy real scams with vivid physical props and unmistakable human stakes.
4. **Absurd Survival, Endurance & Everyday Design Traps:** Lesser-known true survival edge cases or hidden psychological/design traps backed by a specific verifiable real-world incident.

### Hard Overdone-Cliché Blacklist (Automatic REJECT Unless User Explicitly Requests)
Kill BOTH recycled 3D-science trivia (holding in a sneeze, cracking knuckles, swallowing gum, brain freeze, yawning) AND the over-milked weird-history Shorts clichés that audiences have already seen 50+ times:
- **BANNED unless explicitly requested:** Hoover Free Flights, Pepsi Harrier Jet, Balloonfest '86, Great Emu War, Victor Lustig / Eiffel Tower, D.B. Cooper, Tarrare, Man Who Bought Google.com for $12, Reg Spiers Mailing Himself in a Crate, Longyearbyen Illegal to Die, Andrew Carlssin Time Traveler, Pizza Bomber, McDonald's Coffee Lawsuit, Operation Paul Bunyan, Michael Malloy.
- Also check `projects/` in the repo so you never repeat a topic already produced on this channel.

## Step 2 - Validate Format Gap & Outlier Velocity

Check the top 3–4 discovered candidates using `youtube_research.py` (when `YOUTUBE_API_KEY` is available) OR `youtube_mcp:search` + `google:search` (automatic cloud fallback — never guess view counts):

```bash
python .agents/skills/topic-selector/scripts/youtube_research.py "<candidate query>" --max 10
```

Do **NOT** enforce a rigid `1M+ views` floor that kills hidden gems. Instead, evaluate **Format Gap + Outlier Opportunity**:

| Signal Found | Decision & Target Format |
| :--- | :--- |
| Proven story interest (Reddit/web buzz OR Long video 50K–5M+ views OR small-channel outlier `views/subs >= 5x`), AND `shorts_saturated: false` (fewer than 2 dominant Shorts `>= 500K` views) | **GREENLIGHT Format A (Short, 45–60s)** |
| Viral Short exists, but NO deep Mixed-Media storytelling Long breakdown (6–15 min) | **GREENLIGHT Format B (3–5 min) or Format C (10–15 min)** |
| `shorts_saturated: true` (2+ high-production Shorts already `>= 500K` views) | **REJECT for Format A** (pivot to a fresher angle/format or pick another candidate) |

## Step 3 - Score Every Candidate on the 40-Point CuriousMotions Viral + Visual Rubric

Score each of the top 3 candidates strictly out of **40 points** (**greenlight ONLY `32+/40`**):

1. **2-Second "Wait, WHAT?!" Open-Loop Hook (`/10`):** Does sentence 1 immediately trigger curiosity via human greed, cleverness, humiliation, or an absurd number—with zero leading date and without spoiling the twist upfront?
2. **3-Beat Twist, Midpoint Re-Hook & Irony Payoff (`/10`):** Does the story have a sharp **Setup -> Midpoint Re-Hook/Reversal (45–50% mark) -> Deadpan Ironic Payoff** (reject flat "company made mistake -> lost money" summaries)?
3. **Mixed-Media Visual Playground (`/10` — CRITICAL):** Does the story naturally supply **6+ distinct, hyper-visual physical settings, crowds, vehicles, maps, or props** for our 2.5D collage pipeline? (Kill abstract legal/finance stories trapped in offices.)
4. **Freshness & Format-Gap Arbitrage (`/10`):** Is it genuinely under-covered in Shorts (zero blacklist clichés, low Shorts saturation, strong outlier or Reddit/web proof)?

## Step 4 - Build the Verified Incident & Visual Fact Bank

For the #1 winning topic (`>= 32/40`), verify **5 to 6 concrete facts** from primary/reputable web sources so `script-writer` and `designer` never guess:
- Exact real-world names, locations, dates (for context, never as sentence-1 opener), amounts, and mechanisms.
- The exact 3-beat narrative handoff for `script-writer`: **Open-Loop Hook Seed** (withholds the "how"/twist) -> **Midpoint Re-Hook / Reversal** (the 45–50% complication) -> **Deadpan Closer Seed (`<= 10 words`)**.
- **6+ Concrete Visual Props / Settings** mapped directly for `designer` (e.g., VIP airport lounge buffet, boarding-pass date-change loop, shocked airline clerk, 100% refund receipt).

## Step 5 - Output Format

1. **Candidate Evaluation Table:** Compare the top 3 live-discovered candidates side-by-side (`Topic`, `Lane`, `YouTube/Web Proof & Gap`, `Hook /10`, `Twist /10`, `Visual /10`, `Gap /10`, `Total /40`, `Decision`).
2. **Winning `script-writer` Brief:**
   - **Topic Title & Lane**
   - **Validation Proof:** Exact YouTube/web search proof and why the Shorts format gap is wide open.
   - **Target Format:** `Format A (45–60s)`, `Format B (3–5 min)`, or `Format C (10–15 min)`.
   - **Open-Loop Hook Seed (Zero Leading Date, Story-Matched POV):** A <= 3-second action/stakes opener that withholds the "how" or final twist.
   - **Midpoint Re-Hook & Deadpan Closer Seed:** The exact 45–50% reversal beat + a `<= 10-word` ironic payoff concept.
   - **Verified Fact Bank:** 5–6 concrete verified facts, numbers, and source-checked details.
   - **Visual Playground Preview:** 6+ distinct physical scenes/props ready for Mixed-Media Kinetic Collage.

## Gotchas

- Never fabricate YouTube view counts, subscriber counts, or Reddit upvote totals—report only verified tool outputs.
- Never approve a blacklisted overdone cliché unless the user explicitly asks for it.
- Never greenlight a visually dry office/contract story with `< 7/10` Visual Playground score.
- Never write the full spoken script inside `topic-selector`; hand off the structured brief to `script-writer`.
