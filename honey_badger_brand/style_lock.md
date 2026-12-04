# Honey Badger — Colored Pencil & Ink Wash Style Lock (Single Source of Truth)

All image generation uses pure text prompts only (no external reference sheet uploads).

---

## 1. World & Background Plates (Colored Pencil & Ink Wash)

```text
STYLE LOCK (WORLD): Soft, eye-soothing hand-drawn colored pencil and gentle ink wash illustration on warm textured cream paper (#F5EFE4). Low-glare, harmonious matte palette (sage green, dusty slate blue, warm ochre, soft terracotta, muted charcoal #2C2C2C ink outlines, soft cream highlights) with rich environmental depth and open functional action zones for composited characters and hinged/moving sprites. Zero digital gradients, zero 3D shading.
```

## 2. Narrator + Interactive Cast Style Lock

```text
STYLE LOCK (NARRATOR): The main cartoon host narrator is sourced strictly from `global_assets/narrator/manifest.json` (`poses/*.png`, `mouthless: true`, calibrated `head: {x, y, w}` anchors for active Rhubarb Lip Sync `A–H`, `X`), normalized to a single consistent outfit/hoodie color (`55,62,72`). Never write image prompts for the narrator. Keep narrator presence intentional (~35–55% of runtime, concentrated on hooks, reactions, and pivots).
```

---

## Chroma-Key Sprites (`#FF00FF`)

- **Interactive Props, Hinged Architectural Pieces & Story Characters:** Generated fresh in Google Flow on solid uniform `#FF00FF` using Template W2 (matte charcoal `#222222` outer ink contour meeting `#FF00FF` cleanly, colored pencil & soft ink wash strictly inside outlines).
- **Zero Magenta Inside Sprites:** Never include pink, purple, violet, magenta, or salmon anywhere inside a `#FF00FF` sprite (`min(R, B) - G` keying safety).
