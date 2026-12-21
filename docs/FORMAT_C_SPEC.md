# Format C Long-Form Engine Specification (v3.0 — Format B Retired)

This document defines the active **Format C (8–10 Minute Long-Form)** production rules for `bananasingh301-hub/change-`. **Format B (1–5 min Mid-Form) is retired** and must not be used.

## 1. Format C Core Parameters
- **Resolution & Aspect:** `1920x1080` (`16:9`)
- **Target Runtime:** **8–10 minutes** (`480–600s`; unlocks YouTube mid-roll ads)
- **Spoken Word Count:** **1,400–1,750 words**
- **Standard Scene Ceiling:** **`<= 4.0s`**
- **Rich Animated Beat Ceiling:** **`<= 4.5s`** (`hold_ceiling_s <= 4.5`)
- **Mandatory Hero Clip Cadence:** At least **1 dedicated 3-second hero video clip (`360p`, `1 take` only, `Omni 1.2 Flash`) every 1 minute** across the video (~8–10 hero clips spaced roughly every 60 seconds to re-hook the viewer).
- **DSLR Location / Plate Reuse Cap:** **Max 3 uses per DSLR location/plate across the entire video.** Any 4th use of the same DSLR location is a hard failure — generate a fresh location or distinct camera setup.
- **Voice Cast:** `[NARRATOR: Puck]` + **3+ reaction-only secondary character voices** (`Charon`, `Fenrir`, `Kore`, `Aoede`).
- **Music & Audio Master:** **4–6 mood-matched BGM tracks** switching at chapter pivots, `0.3–0.8s` silence drops before major twists, `-14.0 ± 0.5 LUFS`, `<= -1.0 dBTP`.
- **Zero Stickmen:** Pure Mixed-Media Photorealistic DSLR world with baked-head complete characters (`W2C`), grounded `PATH_MOVE` slides, Pose-0-locked `POSE_SEQUENCE` swaps, and `3s` `Omni 1.2 Flash` hero video clips.

## 2. Format C Topic Sourcing (YouTube Outlier Hunt + Angle Twist)
1. **Hunt Proven Outliers:** Search YouTube live for stickman explainers or hypothetical/made-up "What If" & weird-scenario videos with **700,000+ to 1,100,000+ views**.
2. **Twist the Angle:** Do not copy the outlier verbatim — twist the core constraint (duration, reversal, survival aftermath, or escalated stakes) to ride proven browse demand with a fresh hook.
3. **Saturation Check:** Run 3 keyword searches on the twisted angle; reject if `>= 5` all-time animated explainers or `> 2` recent (6-month) animated explainers already cover that exact twist.
4. **Packaging-First Gate (`TOPIC_GATE`):** Present 3–5 candidates with Outlier Proof (URL + views), Twisted Angle, 2–3 Title Options, Thumbnail Concept, and Saturation `PASS` before writing any script.

## 3. 5-Chapter Long-Form Retention Architecture
Structure every Format C video into **5 escalating chapters** with a re-hook / tension spike every **90–120 seconds**:
1. **Chapter 1 (0:00–1:45):** Kinetic `0.00s` cold open + instant chaos validating the title/thumbnail click.
2. **Chapter 2 (1:45–3:30):** First hidden domino effect the viewer did not expect.
3. **Chapter 3 (3:30–5:30):** Midpoint reversal or systemic breakdown raising the stakes.
4. **Chapter 4 (5:30–7:45):** Worst-case escalation or race-against-the-clock survival problem.
5. **Chapter 5 (7:45–9:30):** Double-reversal payoff and lasting twist.
