# Ground-Up Scene Director & Pre-Drive Mute-Test Audit Checklist

> **Purpose:** Reusable, topic-agnostic directorial ruleset and multi-subagent audit workflow for every Mixed-Media Kinetic Collage video across Format A (35–45s, 9:16), Format B (1–5 min, 16:9), and Format C (10 min, 16:9).

## Multi-Subagent Architecture (Build -> Audit -> Refine)

1. **Subagent 1 — Line-to-Scene Director (Stage 5, before prompts):** Builds each scene from its single spoken line, enforcing direct-action first 3 seconds, literal nouns, plurality, visual gags/banter, shot-scale variety, and continuity.
2. **Subagent 2 — Asset Noun-Integrity Auditor (Stage 7.5, before animation):** Verifies every generated plate/sprite depicts the requested nouns, plurality, watermark cleanliness, and editorial style cohesion before animation begins.
3. **Subagent 3 — Pre-Drive Mute-Test Story Critic (Stage 9.5, HARD BLOCKER before Drive upload):** Inspects 100% of rendered scenes (`25%` and `75%` frames) paired with their exact spoken lines and blocks delivery until every scene passes all 6 checks.

## Part 1: Ground-Up Scene Design Rules (Pre-Motion Checklist)

### 0. First 3 Seconds = Direct Action & Instant Clarity (Retention Gate)
- [ ] **Zero-Warmup Frame 0 (`t = 0.0s`):** `s01` MUST open **already mid-action** with direct physical action that any viewer understands instantaneously without reading dense text. Hard ban on empty-room waits, off-screen slide-in delays, or slow static portraits.
- [ ] **Format A Pacing (`35–45s` total, `2.0–2.5s` per scene):** Every Format A Short stays strictly `35–45s` total with `2.0–2.5s` cuts.
- [ ] **Zero Dead Outro Tail (`<= 0.25s`):** Snap-cut within `0.20–0.25s` of the last spoken word.

### 1. Literal Noun, Plurality & Location-Cut Lock
- [ ] Every concrete subject, location, object, and verb in the spoken line appears visibly on screen.
- [ ] Cut plates whenever physical location changes.
- [ ] Respect plurality literally (*"team/executives"* = multiple people; *"crowd/shoppers"* = real multi-person crowd).
- [ ] **No Mixed Real Faces + Cartoon Heads:** Keep human face styling consistent within every scene.
- [ ] Stage complete environments and counterparts (court = judge + bench + opposing sides; sale = buyer + seller).

### 2. Comedy, Visual Gags & Pattern-Interrupt Quota
- [ ] **3–4 Visual Gags / "Say A, Show B" Contrasts** per Short.
- [ ] **2–3 Short Character Banter / Reaction Bubbles (`comic_bubble`, 2–4 words max)** placed cleanly away from eyes/mouths.
- [ ] **At Least 1 Tight Deadpan Reaction Punch-In (`1.50–2.00x`)** and **1 Hard `0.3–0.8s` BGM Silence Drop** before the twist or punchline.

### 3. Dynamic Shot-Scale & Camera-Zoom Grammar (`1.0–2.4x`)
- [ ] **Panoramic / Multi-Zone Contrast Zoom Journey (`1.0–2.4x`):** Start zoomed in (`1.7–2.2x`) on Subject A -> zoom out to `1.0x` to reveal full contrast -> zoom in (`1.7–2.2x`) on Subject B.
- [ ] Mix smooth slow pushes (`1.00 -> 1.08`), tight speaker/reaction punch-ins (`1.45–2.00x`), macro detail inserts, and wide multi-person staging. No 3 identical shot sizes in a row.

### 4. Spatial Awareness, Real Neck-Pinning & Zero Collisions
- [ ] Move subjects *into/toward* their real destination with zero prop-on-head or FX-on-face collisions.
- [ ] **Flush Real Neck-Pinning (`use_neck_uv: true`, `lock_camera: true`):** Every 2D head locks to the real pixel neck of the body (`head_w / shoulder_w` ~ `0.36–0.44`) with zero hollow collar gaps or sideways drift.
- [ ] High foreground-to-background contrast and 100% scene-locked subtitles (`build_subtitles.py --blueprint`).

### 5. Handcrafted / No-Slop Pre-Publish Hygiene & Visual Cohesion
- [ ] **No Cheap Random 2D Stickman Cameos:** Do not drop random 2D stickman characters into the editorial collage world where they clash (`0` stickman scenes default in Format A; optional `0..3` in Format B and `0..6` in Format C only if visually cohesive).
- [ ] **Paper-Textured Editorial Plates (`AI use: No`):** Prompt all Google Flow plates as visibly paper-textured, editorial collage art—never photorealistic depictions of real people or fake news scenes.
- [ ] **Audio Licenses & Unlisted Check:** Save Pixabay `.txt` Content ID certificates in `audio_library/licenses/` (or use safelisted Epidemic Sound), upload every video **Unlisted** first for Studio Copyright Check, and pin **one sharp dilemma question** in the comments.

## Part 2: Pre-Animation Asset Noun-Integrity Gate (Stage 7.5)
- [ ] Verify every `"crowd"` / `"team"` asset contains multiple consistent figures, every `"newspaper"` / `"document"` / `"store"` plate shows the specific environment, and 100% of plates are watermark-free.

## Part 3: Mandatory Pre-Drive Mute-Test Frame-by-Frame Audit (Stage 9.5)

**HARD BLOCKER:** Never upload `final.mp4` to Google Drive until a Critic pass audits **100% of scenes (`25%` and `75%` frames)** against:
1. **First-3-Second Direct Action, Mute Comprehension & Visual Gags**
2. **Proportions, Real Neck-Pinning & Watermark Cleanliness**
3. **Shot-Scale & Zoom Variety (`1.0–2.4x`)**
4. **Spatial & Motion Logic**
5. **Zero Lazy Repetition & Crisp Snap-Cut End (`<= 0.25s`)**
6. **100% Scene-Locked Subtitles**
