# Honey Badger — Brand Style Lock: Mixed-Media Comic Collage

Universal visual, animation, and narrative identity applied dynamically to every video produced by this pipeline. Canonical numeric rules live in `GEMINI.md`.

## 1. World & Background Plates (Layer 0)

```text
STYLE LOCK (WORLD):
- Primary Plates: Visibly paper-textured editorial collage background plates (halftone grain, magazine cutout texture — NEVER photorealistic, keeps YouTube AI use: No) matching the exact story setting. Authentic depth, natural lighting, high contrast, subtle depth-of-field blur (radius: 8–12px) when foreground subjects take focus.
- Panoramic / Multi-Zone Contrast Plates: For contrast beats (small vs. huge, cause vs. effect, underdog vs. giant), compose ONE rich wide/split-composition plate with Subject A on one side and Subject B on the opposite side so the camera can start tightly zoomed in (1.7–2.2x) on Subject A, zoom out to 1.0x to reveal the full contrast, and punch in (1.7–2.2x) on Subject B.
- Solid Studio Reaction Backdrops: For punchline reactions, comparisons, or graphic beats, use clean solid studio color backdrops (deep magenta, cobalt blue, burnt orange, emerald, charcoal) with subtle radial vignette instead of cluttering a busy photo.
- STRICTLY BANNED: Photorealistic AI depictions of real people/events, watercolor washes, colored-pencil pastel picture-book art, plain textured cream paper, and unrelated random locations.
```

## 2. Main Story Cast: Flat-Vector 2D Head Sheets + Acting Photo Bodies (Layers 1–3)

```text
STYLE LOCK (MAIN STORY CAST):
- Layer 1 (Acting Photographic Bodies & Hands): Real editorial photographic cutouts of human bodies framed WAIST-UP or THIGH-UP (body world_h 0.36–0.44, cropped cleanly at the bottom edge — NOT tiny paper dolls or stiff identical black-suit mannequins). Bodies MUST actively gesture with a clean, consistent headless collar cutoff and zero original head or uneven bare neck stump remaining. Grounded cutout drop shadows enabled in render.py.
- Layer 2 (Locked Flat-Vector 2D Cartoon Heads — ONE PNG SHEET PER CHARACTER): Every recurring character's facial expressions MUST be generated together on a SINGLE 2x2 or 3x2 expression sheet on #FF00FF so hair, skin tone, face shape, and uniform bold black ink outline (#000000, 3–4px) stay 100% identical across the entire video. STRICTLY CHIN-UP ONLY — zero scarves, collars, ties, or shoulders baked onto the head PNG. Always pin directly to the body's real pixel collar via live neck_uv (use_neck_uv: true, lock_camera: true) with calibrated head_w / shoulder_w = 0.36–0.44.
- Layer 3 (Foreground Occluders): Tables, desks, kitchen counters, computer monitors, takeout windows, prison bars, and doorframes sit IN FRONT of Layer 1/2 characters so characters physically sit behind desks, lean over counters, peek through windows, or stand behind bars.
```

## 3. Cohesive Editorial Collage (Zero Stickman Narrator)
- Format A Shorts use **0 stickman narrator scenes** (100% cohesive paper-textured editorial collage). Never drop random 2D stickman cameos into editorial scenes.
