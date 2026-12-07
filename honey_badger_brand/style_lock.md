# Honey Badger — Brand Style Lock: Mixed-Media Comic Collage

Universal visual and narrative identity applied dynamically to every video produced by this pipeline.

---

## 1. World & Background Plates (Layer 0)

```text
STYLE LOCK (WORLD): Crisp, realistic photographic background plates or high-detail environmental renders matching the scene's real-world setting. High visual contrast, authentic depth, realistic natural lighting, and subtle depth-of-field blur (radius: 8–12px) when foreground characters or props are in focus. Never generate watercolor washes, colored-pencil pastel picture-book art, or blank cream paper backgrounds.
```

---

## 2. Main Story Cast vs. Narrator Boundary (Layer 1 & Layer 2)

```text
STYLE LOCK (MAIN STORY CAST):
- Layer 1 (Photographic Bodies & Props): Real photographic cutouts of human bodies (neck down) in context-accurate clothing, real human hands holding real physical objects, and authentic photographic props. Sharp premultiplied alpha edges with zero white or magenta fringe.
- Layer 2 (2D Expressive Cartoon Heads): 2D expressive cartoon caricature heads/faces mounted onto the photographic necks via `attach_to`. Bold opaque black ink outlines (#111111) with flat cell-shaded skin and exaggerated micro-expressions (jaw drops, sweat droplets, popped eyes, smirks, panic, chewing loops, streaming tears).
- Main Protagonist Rule: Story characters are ALWAYS photographic bodies paired with 2D expressive cartoon heads.
```

```text
STYLE LOCK (NARRATOR): The classic mouthless stickman (`global_assets/narrator/manifest.json`, calibrated `head: {x, y, w}` anchors with active Rhubarb Lip Sync `A–H`, `X`) is strictly reserved as an occasional host/commentator. Keep narrator presence <= 10% on Format A Shorts (at most 1 quick reaction/closer cut) and <= 30% on Format B/C Long-form, always in-location over the active story plate with `plate_fx: {"blur": 12}` (never random generic rooms). Never write image prompts for the narrator, and NEVER cast the stickman as the main story protagonist.
```

---

## 3. Chroma-Key Sprites (`#FF00FF`)

- **Layer 1 Photographic Bodies & Props (Template W2A):** Generated on solid uniform `#FF00FF` with crisp opaque contours.
- **Layer 2 Expressive Cartoon Heads (Template W2B):** Generated on solid uniform `#FF00FF` with bold `#111111` outer ink outlines and flat cell-shading.
- **Chroma-Safe Tones Only:** Never include pink, purple, violet, magenta, salmon, or cool grey-violet shadows inside any `#FF00FF` sprite (`min(R, B) - G` keying safety).

---

## 4. Permanent Ban on Graphic Stamps & Slam Overlays

- **ZERO GRAPHIC STAMPS:** Never render or design rubber stamps, slam stamps, `stamps[]`, `enter: "slam"`, or `doc_card` stamp annotations. Depict story outcomes naturally through photographic props, clean documents, and exaggerated character reactions.
