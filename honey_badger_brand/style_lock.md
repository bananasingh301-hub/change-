# Honey Badger — Brand Style Lock: Mixed-Media Comic Collage

Universal visual, animation, and narrative identity applied dynamically to every video produced by this pipeline.

---

## 1. World & Background Plates (Layer 0)

```text
STYLE LOCK (WORLD):
- Primary Plates: Crisp, realistic high-resolution photographic background plates or high-detail real-world environmental renders matching the exact story setting. Authentic depth, natural lighting, high contrast, subtle depth-of-field blur (radius: 8–12px) when foreground subjects take focus.
- Solid Studio Reaction Backdrops: For punchline reactions, comparisons, or graphic beats, use clean solid studio color backdrops (deep magenta, cobalt blue, burnt orange, emerald, charcoal) with subtle radial vignette instead of cluttering a busy photo.
- STRICTLY BANNED: Watercolor washes, colored-pencil pastel picture-book art, plain textured cream paper, and unrelated random locations.
```

---

## 2. Main Story Cast: Flat-Vector 2D Head Sheets + Acting Photo Bodies (Layers 1–3)

```text
STYLE LOCK (MAIN STORY CAST):
- Layer 1 (Acting Photographic Bodies & Hands): Real photographic cutouts of human bodies framed WAIST-UP or THIGH-UP (40%–52% of frame height (body world_h 0.38–0.44, head 0.14–0.17), cropped cleanly at the bottom edge of the frame — NOT tiny full-body paper dolls standing at attention). Bodies MUST actively gesture (holding props, arms crossed, palms-up shrug, hand on chest, holding phone to ear, seated at a table, pointing, knocking, running). Clean neck/collar cutoff with zero original head remaining.
- Layer 2 (Locked Flat-Vector 2D Cartoon Heads — ONE PNG SHEET PER CHARACTER): Every recurring character's facial expressions MUST be generated together on a SINGLE 2x2 or 3x2 expression sheet in Google Flow so hair, skin tone, face shape, and line weight stay 100% identical across the entire video. Exact style: uniform bold black ink outline (#000000, 3–4px), flat unshaded cel skin, simple white oval eyes with black dot pupils, expressive eyebrows/mouths. STRICTLY CHIN-UP ONLY — zero scarves, zero collars, zero ties, zero shoulders baked onto the head PNG (eliminates double-collar seams).
- Layer 3 (Foreground Occluders): Tables, desks, kitchen counters, computer monitors, takeout windows, prison bars, and doorframes sit IN FRONT of Layer 1/2 characters so characters physically sit behind desks, lean over counters, peek through windows, or stand behind bars.
```

---

## 3. Classic Stickman Narrator (Channel Differentiator — Strict Scene Quota)

```text
STYLE LOCK (STICKMAN NARRATOR): The classic mouthless stickman (`global_assets/narrator/manifest.json`, calibrated `head: {x, y, w}` anchors with active Rhubarb Lip Sync `A–H`, `X`) is kept strictly as a signature host differentiator — NEVER as the main story protagonist and NEVER inside `scenes[].actors[]`.
- Format A (Shorts, 9:16): **0 to 2 scenes** total (`0` for pure `@curiousmotionz` Shorts; `1–2` if using Honey Badger host beats, never consecutive).
- Format B (Mid-Form, 16:9): Strictly **3 scenes** total in the entire video (never consecutive).
- Format C (Long-Form, 16:9): Strictly **5 to 6 scenes** total in the entire video (never consecutive).
- Always staged in-location over the active story plate with `plate_fx: {"blur": 12}` (never random unrelated rooms). Never write image prompts for the stickman narrator.
```

---

## 4. Anti-Slop Kinetic Motion Mandate (Everything That Moves MUST Move)

- **ZERO FACE-SWAP SLIDESHOW SLOP:** Changing faces on static backgrounds is NOT animation. If the script mentions or implies physical movement, the object or character MUST physically animate across the frame:
  - **Vehicles & Travel:** Planes fly left-to-right across skies/maps (`PATH_MOVE` + `orient_to_path: true` + `trail` FX); cars/trucks/vans drive across roads with spinning `ROTATE_CENTER` wheels; ships sail with wave bobbing; trains slide across frame.
  - **Character & Hand Action:** Characters walk (`STEP_WALK`), slide/lean in (`KEYFRAME_TRACK` with `ease_out_back`), shake, bounce, or recoil; real hands physically type, pour, hand over boxes, click buttons, knock on doors, or raise phones.
  - **Environment & Props:** Doors swing open (`HINGE`), window shutters part, steam/flames/hearts/sweat/tears animate (`comic_fx`), items stack (`stack_pile`) or rain/burst (`particle_rain`), counters flip (`flip_counter`), and cameras punch-in or pan across rooms.

---

## 5. Hard Bans (Zero Tolerance)

- **ZERO Legacy Banner/Overlay Slop:** No top-level `stamps[]`, `overlays[]`, `widgets[]`, or `enter: "slam"`. Use story-native `cards[]` (`ink_markup` `rubber_stamp`/`circle`/`underline`, `price_tag` with `stamp_text` & `chain_snap_at`, `calendar_flip`, borderless `flip_counter`) instead.
- **ZERO AI-Generated Text Props:** Never ask Google Flow to render boarding passes, ID cards, phone screens, receipts, calendars, or signs with readable text (AI hallucinates wrong cities/names). Render all text-bearing UI/documents procedurally via `cards[]` (`doc_card`, `phone_ui`, `calendar_grid`, `flip_counter`, `vs_split`).
- **ZERO Floating Clipart Metaphors:** Never paste disembodied floating coffins, wine corks, thermometers, or magnifying glasses hovering in empty sky/rooms. Stage literal human actions, physical props held by hands/resting on tables, or clean procedural UI/data graphics.
- **ZERO Surviving Watermarks:** Every plate and sprite must pass Stage 7.5 `asset_qc.py` zoomed bottom-right corner inspection (0 Gemini stars, 0 Flow `"AI"` badges).


## Mandatory Anti-Slop Checkpoint & CuriousMotions Craft
- Run `honey_badger_brand/ANTI_SLOP_CHECKPOINT.md` before Stage 6 generation AND before final delivery.
- **2D Projection Lock:** Never slide a 2D side-view sprite horizontally across a Z-axis vanishing-point photo.
- **Real Editorial Bodies & Grounded Shadows:** Use varied natural editorial photography (never stiff identical AI black-suit mannequins) with directional drop shadows enabled in `render.py`.
- **CuriousMotions Camera Craft:** Include >=1 macro-to-wide zoom-out reveal (e.g., close-up face zooming out to reveal the full scene).
- **100% Visual QA Coverage:** Inspect **2 frames per scene (25% and 75%) across 100% of scenes** plus verified Audio SNR (`VO_LUFS - BGM_ducked_LUFS >= 18 dB`).
