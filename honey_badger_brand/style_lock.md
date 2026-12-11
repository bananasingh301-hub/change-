# Honey Badger — Brand Style Lock: Mixed-Media Comic Collage

Universal visual, animation, and narrative identity applied dynamically to every video produced by this pipeline.

## 1. World & Background Plates (Layer 0)

```text
STYLE LOCK (WORLD):
- Primary Plates: Crisp, realistic high-resolution photographic background plates or high-detail real-world environmental renders matching the exact story setting. Authentic depth, natural lighting, high contrast, subtle depth-of-field blur (radius: 8–12px) when foreground subjects take focus.
- Panoramic / Multi-Zone Contrast Plates: For contrast beats (small vs. huge, cause vs. effect, underdog vs. giant), compose ONE rich wide/split-composition plate with Subject A on one side and Subject B on the opposite side so the camera can start tightly zoomed in (1.7–2.2x) on Subject A, zoom out to 1.0x to reveal the full contrast, and punch in (1.7–2.2x) on Subject B.
- Solid Studio Reaction Backdrops: For punchline reactions, comparisons, or graphic beats, use clean solid studio color backdrops (deep magenta, cobalt blue, burnt orange, emerald, charcoal) with subtle radial vignette instead of cluttering a busy photo.
- STRICTLY BANNED: Watercolor washes, colored-pencil pastel picture-book art, plain textured cream paper, and unrelated random locations.
```

## 2. Main Story Cast: Flat-Vector 2D Head Sheets + Acting Photo Bodies (Layers 1–3)

```text
STYLE LOCK (MAIN STORY CAST):
- Layer 1 (Acting Photographic Bodies & Hands): Real editorial photographic cutouts of human bodies framed WAIST-UP or THIGH-UP (body world_h 0.36–0.44, cropped cleanly at the bottom edge — NOT tiny paper dolls or stiff identical black-suit mannequins). Bodies MUST actively gesture with a clean headless neck/collar cutoff and zero original head remaining. Grounded cutout drop shadows enabled in render.py.
- Layer 2 (Locked Flat-Vector 2D Cartoon Heads — ONE PNG SHEET PER CHARACTER): Every recurring character's facial expressions MUST be generated together on a SINGLE 2x2 or 3x2 expression sheet on #FF00FF so hair, skin tone, face shape, and uniform bold black ink outline (#000000, 3–4px) stay 100% identical across the entire video. STRICTLY CHIN-UP ONLY — zero scarves, collars, ties, or shoulders baked onto the head PNG. Always pin directly to the body's real pixel collar via live neck_uv (use_neck_uv: true, lock_camera: true) with calibrated head_w / shoulder_w = 0.36–0.44.
- Layer 3 (Foreground Occluders): Tables, desks, kitchen counters, computer monitors, takeout windows, prison bars, and doorframes sit IN FRONT of Layer 1/2 characters so characters physically sit behind desks, lean over counters, peek through windows, or stand behind bars.
```

## 3. Classic Stickman Narrator (Channel Differentiator — Strict Scene Quota)

```text
STYLE LOCK (STICKMAN NARRATOR): The classic mouthless stickman (`global_assets/narrator/manifest.json`, calibrated `head: {x, y, w}` anchors with active Rhubarb Lip Sync `A–H`, `X`) is kept strictly as a signature host differentiator — NEVER as the main story protagonist and NEVER inside `scenes[].actors[]`.
- Format A (Shorts, 9:16): 0 to 2 scenes total (`0` default for pure `@curiousmotionz` Shorts; `1–2` if using host beats, never consecutive, never on `s01`).
- Format B (Mid-Form, 16:9): Strictly 3 scenes total (never consecutive).
- Format C (Long-Form, 16:9): Strictly 5 to 6 scenes total (never consecutive).
- Always staged in-location over the active story plate with `plate_fx: {"blur": 12}`. Never write image prompts for the stickman narrator.
```

## 4. Kinetic Motion & Hard Bans

- **Everything That Moves MUST Move:** Planes/trains/vehicles use `PATH_MOVE` (`orient_to_path: true`, child `ROTATE_CENTER` wheels, `trail` FX); walking characters/crowds use `STEP_WALK` or `KEYFRAME_TRACK`; doors/shutters use `hinge_edge`; reactions use `POSE_SEQUENCE` + `comic_fx`. Never slide a flat 2D side-view sprite horizontally across a Z-axis vanishing-point road/track photo.
- **ZERO Legacy Banner/Overlay Slop:** No top-level `stamps[]`, `overlays[]`, `widgets[]`, or `enter: "slam"`. Use story-native `cards[]` (`doc_card`, `phone_ui`, `calendar_grid`, `calendar_flip`, `price_tag`, `ink_markup`, `flip_counter`, `vs_split`, `comic_bubble`).
- **ZERO AI-Generated Text Props:** Render all readable text UI/documents procedurally via `cards[]`.
- **ZERO Floating Clipart Metaphors:** Props interact with real hands/surfaces — never hover over chests or foreheads.
- **ZERO Surviving Watermarks:** Every plate and sprite must pass Stage 7.5 `asset_qc.py` zoomed bottom-right corner inspection (0 Gemini stars, 0 Flow `"AI"` badges).
