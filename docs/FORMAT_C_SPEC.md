# Format C Long-Form Engine Specification (v3.0 — Format B Retired)

This document defines the **Format C (8–10 Minute Long-Form)** overrides for `bananasingh301-hub/change-`. Shared visual, baked-head cutout, subtitle, and audio mastering rules live in `GEMINI.md` (Single Source of Truth). **Format B (1–5 min Mid-Form) is retired** and must not be used.

## 1. Format C Core Parameters
- **Resolution & Aspect:** `1920x1080` (`16:9`)
- **Target Runtime:** **8–10 minutes** (`480–600s`; unlocks YouTube mid-roll ads)
- **Spoken Word Count:** **1,400–1,750 words**
- **Pacing Ceilings:** Standard scenes **`<= 4.0s`**; rich animated beats **`<= 4.5s`** (`hold_ceiling_s <= 4.5`).
- **Mandatory Hero Clip Cadence:** At least **1 dedicated scene-level 3-second hero video clip (`360p`, `1 take` only, `Omni 1.2 Flash`) every 1 minute** (~8–10 hero clips spaced evenly across the timeline to re-hook the viewer).
- **DSLR Location / Plate Reuse Cap:** **Max 3 uses per DSLR location/plate across the entire video.** Any 4th use of the same DSLR location is a hard failure — generate a fresh location or distinct camera setup.
- **Voice Cast & Music:** `[NARRATOR: Puck]` + **3+ reaction-only secondary character voices** (`Charon`, `Fenrir`, `Kore`, `Aoede`); **4–6 mood-matched BGM tracks** switching at chapter pivots.

## 2. Format C Topic Sourcing (YouTube Outlier Hunt + Creative Angle Twist)
1. **Hunt Proven Outliers:** Search YouTube live for stickman explainers or hypothetical/made-up "What If" & weird-scenario videos with **700,000+ to 1,100,000+ views**.
2. **Genuine Creative Angle Twist (NOT Just Flipping Duration):** Never copy an outlier verbatim, and **do NOT settle for lazy number/duration swaps** (e.g., changing "30 days" to "100 days" alone). Reframe the premise boldly across meaningful creative dimensions:
   - **Premise Reversal / Opposite Force:** Flip the core rule or mechanism.
   - **POV / Scale Shift:** Zoom from a global event into one person's minute-by-minute survival, or flip from human to animal/system/economy POV.
   - **Hidden Aftermath / Recovery:** Start *after* the viral event ends — what breaks when the world tries to go back to normal?
   - **World / Era Collision:** Drop the hypothetical into a radically different setting, profession, or modern infrastructure chain.
   - **Escalated Constraint / Rule Stack:** Layer a concrete physical, biological, or social twist onto the proven hook to create fresh domino effects.
3. **Saturation Check:** Run 3 keyword searches on the twisted angle; reject if `>= 5` all-time animated explainers or `> 2` recent (6-month) animated explainers already cover that exact twist.
4. **Packaging-First Gate (`TOPIC_GATE`):** Present 3–5 candidates with Outlier Proof (URL + views), Creative Twisted Angle, 2–3 Title Options, Thumbnail Concept, a **1-line comment prompt** (`pinned_comment.txt` engagement trigger), and Saturation `PASS` before writing any script.
   - **Clean Title Rule:** `<= 60 chars`, zero hashtags.
   - **Anti-Suppression Safety Gate:** No firearms/weapons aimed at camera and no `"shoot"`, `"shot"`, `"gun"`, or `"kill"` in titles, thumbnails, or the opening `10s`.

## 3. 5-Chapter Long-Form Retention Architecture
Structure every Format C video into **5 escalating chapters** with a re-hook / tension spike every **90–120 seconds**:
1. **Chapter 1 (0:00–1:45):** Kinetic `0.00s` cold open + instant chaos validating the title/thumbnail click.
2. **Chapter 2 (1:45–3:30):** First hidden domino effect the viewer did not expect.
3. **Chapter 3 (3:30–5:30):** Midpoint reversal or systemic breakdown raising the stakes.
4. **Chapter 4 (5:30–7:45):** Worst-case escalation or race-against-the-clock survival problem.
5. **Chapter 5 (7:45–9:30):** Double-reversal payoff and lasting twist.
