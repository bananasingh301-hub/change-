---
name: animator
description: Compile frame-accurate 2.5D animation blueprints (animation_blueprint.json), motion class assignments, 3-layer camera keyframes, optional Rhubarb lip-sync anchors, procedural FX, two-color word-synced subtitles, and FFmpeg render commands for stickman explainer videos built on OpenCV, NumPy, PIL, and FFmpeg. Use whenever the user wants to animate a scene blueprint, map motion curves for pre-generated or Google Flow images, key #FF00FF sprites, generate animation_blueprint.json, export events.json for audio-designer, or render silent.mp4. Does NOT write scripts, generate audio, or write image generation prompts.
---
# Animator

Turns `designer`'s storyboard (`scene_blueprint.json`) and pre-keyed/Google Flow images into a validated `animation_blueprint.json`, a piped `silent.mp4` video render, and frame-snapped `events.json` for `audio-designer`. Pipeline position: `topic-selector` -> `script-writer` -> TTS -> `designer` -> `animator` -> `audio-designer` mux.

## Scope

- **In scope:** Assigning per-actor motion classes, calculating normalized world coordinates `(wx, wy)` and trajectories, setting 3-layer parallax camera keyframes, configuring Rhubarb mouth anchors and idle motion, parameterizing procedural FX and PIL stamps, running pre-render validation, and generating `render.py` / `chroma.py` execution commands.
- **Out of scope:** Writing spoken scripts, designing new visual concepts or image prompts, generating TTS voiceovers, or mixing audio.

## Inputs and Outputs

| Input | Notes |
| :--- | :--- |
| `scene_blueprint.json` | Visual storyboard, scene timings, modes (`formation`, `simple`, `disintegration`), transitions, and stamps from `designer`. |
| Asset folder (`plates/` and `sprites/`) | Pre-generated plates and `#FF00FF` sprites (including Google Flow exports). |
| `mouths.json` | Rhubarb Lip Sync JSON (`A–H`, `X`) — enabled by default (`"lipsync": true`) with mouthless narrator poses (`"mouthless": true`). |

**Outputs:** `animation_blueprint.json`, `silent.mp4` (piped directly to FFmpeg at `1080x1920` or `1920x1080`, `yuv420p`, `libx264`), and frame-snapped `events.json` for `audio-designer`.

## Updated Pipeline Flow

1. `chroma.py check/key/key-paper/slice` + `global_assets/narrator/manifest.json` -> Clean premultiplied sprites (mouthless narrator poses in `global_assets/narrator/` + Flow-generated `#FF00FF` props & story characters).
2. **Local Zero-Token Spatial Solver** -> Run `spatial_engine.py` on `scene_blueprint.json`:
   ```bash
   python .agents/skills/animator/scripts/spatial_engine.py projects/<slug>/scene_blueprint.json --assets-dir projects/<slug>/assets --out projects/<slug>/spatial_seed.json
   ```
3. **Animator** -> Aligns `words.json` via `align_words_to_script()` (if not already aligned) and compiles `animation_blueprint.json` from `scene_blueprint.json`, `spatial_seed.json`, `words.json`, `"lipsync": true` + `"rhubarb_json": "mouths.json"` (referencing mouthless poses from `global_assets/narrator/manifest.json` with `mouthless: true` and calibrated `head: {x, y, w}`), `KEYFRAME_TRACK`/`attach_to`/`plate_fx`/`camera.shakes`/`whip_pan`/`widgets[]`, and unified two-color `subtitles[]` (`"style": "normal"`, required `words[]`, inline `highlight_words[]`).
4. `validate_blueprint.py` -> Hard deterministic gate (exit code `0`: enforces Format A `9:16` / Format B-C `16:9` aspect lock, `INTERACTIVE_SCENE`/`STAGE` non-frozen actor motion, `narrator/` ban in `actors[]`, `character_id` consistency lock, narrator overlap `<= 35%` characters / `<= 25%` props, facing vectors, `size_frac <= 0.062` on `9:16`, anti-spam plate/prop cooldowns, and subtitle bounds).
5. `render.py --scene sXX --scale 0.5` + `qa_sheets.py --batch` -> Generates 4x3 mega-contact-sheets (up to 4 scenes per PNG, start/mid/end) + selective `_onion.png` ONLY for scenes containing `PATH_MOVE`, `STEP_WALK`, or `DISINTEGRATE`.
6. **QA Sub-Agent (Batched)** -> Evaluates each 4-scene batch (`QAVerdict[]`). If any scenes `FAIL`, apply `patches[]`, re-validate, re-render ONLY the failed scenes into 1 fresh batch, and run 1 fresh QA check (max **2 retries**). Once all pass, render `silent.mp4` + `events.json`.

## Step 1 - Pre-Key and Audit Sprites

Run `chroma.py` on any newly generated `#FF00FF` prop sprites or Template W2 story characters (`key`), while reusing pre-keyed mouthless narrator poses from `global_assets/narrator/poses/` (never placed in `scenes[].actors[]`):

```bash
python .agents/skills/animator/scripts/chroma.py check assets/sprites/hero_stand.png
python .agents/skills/animator/scripts/chroma.py key assets/sprites/prop_server.png assets/keyed/prop_server.png
python .agents/skills/animator/scripts/chroma.py key-paper raw_prop.png assets/keyed/raw_prop.png
python .agents/skills/animator/scripts/chroma.py slice assets/sprites/bird_sheet.png assets/keyed/bird_sheet --frames 4
```

- `render.py` `load_rgba_sprite()` supports `"key": "paper"`, `"key": "force"`, and `"key": "auto"` (auto-detecting existing alpha, warm-paper border, or `#FF00FF` magenta border).
- Keep all keyed sprites in premultiplied RGBA in memory (`animlib.py`) so scaling and rotation never bleed halos.

## Step 2 - Scene Modes & Actor Motion Classes

Every scene declares `"visual_mode": "INTERACTIVE_SCENE" | "NARRATOR_BEAT" | "STAGE" | "FULL_ART" | "NARRATOR_CUT"`:
- **`INTERACTIVE_SCENE` / `STAGE`:** Scenes > 1.5s MUST have at least one genuine actor/world motion or animated `widgets[]` (camera drift alone fails `validate_blueprint.py`). Format A scenes must not exceed `3.5s`.
- **`NARRATOR_BEAT` / `NARRATOR_CUT`:** Dedicated narrator spotlight (`narrator.present: true`).
- **`FULL_ART`:** Standalone illustrated plate (`actors` and `narrator.present` are warning-only).

Assign every actor in `STAGE` / `NARRATOR_CUT` scenes to one motion class from `animlib.py`:

| Motion Class | Use For | Parameters & Restraint Rules |
| :--- | :--- | :--- |
| `KEYFRAME_TRACK` | General-purpose travel, hinge swings (`sx`/`sy`/`rot`), scale/alpha keyframes, and post-keyframe `idle_bob` / `idle_sway` | `{"class": "KEYFRAME_TRACK", "anchor": [0.0, 0.5], "idle_bob": 2.5, "keys": [{"t": 0.0, "wx": 0.4, "wy": 0.6, "sx": 1.0, "rot": 0}, {"t": 0.6, "wx": 0.4, "wy": 0.6, "sx": 0.15, "rot": -6, "ease": "ease_out_cubic"}]}`. Supports `attach_to: {"id": "target_actor_id", "offset": [0.0, -0.18]}` (works on any actor class). |
| `STATIC_WORLD` | Terrain, buildings, bridges, desks | Layer 1 only. Moves solely via camera projection (`world_to_screen`). Never attach bounce, sway, or path fields. |
| `FORMATION_ENTER` (`FORMATION_DROP` alias) | Props/characters entering in `mode: "formation"` (30% runtime budget; relaxed to `WARN` when `FULL_ART` scenes are used) | Supports 5 `enter_style` modes: `"rise_up"` (passes `clip_bottom_y=by_ground` to `blit()` so sprites emerge cleanly out of `wy`), `"paper_unfold"` (`[0.5, 1.0]` flip-up), `"slide_in"` (`from_side: "left"|"right"`), `"pop_scale"`, and `"drop_in"` (`-180px` gravity drop + puff). Keep `"drop_in"` <= 40% of formation actors across the video. Stagger `0.12-0.25s`, max 3 in flight. |
| `POSE_SEQUENCE` | Stickman character acting synced to `words.json` | Swaps `poses: [{"at": 0.0, "sprite": "...", "flip": false}, ...]` (same `character_id`, consistent `outfit`/`accent`) with a crisp `0.10s` squash/stretch pop on swap + continuous `2px` Y-sine breathing. |
| `STEP_WALK` | Story stickman walking along a path | Requires `>= 2` distinct registered sprites in `walk_sprites[]` (with consistent `outfit`/`accent` if set), valid `p0`/`p1`/`t0`/`t1`. Moves `p0 -> ctrl -> p1` (`t0..t1`) cycling `walk_sprites: [...]` proportionally to distance traveled + `abs(sin)` step-hop bounce + auto `flip` matching horizontal travel. |
| `PROP_REACT` | Living props reacting to narration beats | `react_style`: `"bob"`, `"beat_pop"` (at `trigger_at`), `"shake"` (at `trigger_at`), or `"slide_in"`. |
| `DISINTEGRATE` | Collapse/crash beats in `mode: "disintegration"` (<=10% budget) | Requires a full assembled group (`>= 3` world/prop actors staggered by `0.06-0.15s`, reusing exact formed `id` & `sprite`). Supports 3 `disint_style` modes: `"shatter_fall"`, `"collapse_fold"`, `"scatter_out"`. |
| `PATH_MOVE` | Vehicles, ships, planes, moving objects | Moves `p0 -> ctrl -> p1` (`t0..t1`) with `ease_out_cubic`, `1.5px` suspension bounce, auto-flip, optional `orient_to_path: true`, and vanishing-line scaling (`s0 -> s1` within 15 deg of `plate.vanishing`). |
| `SPRITE_SHEET_4` | Flying birds, flickering fire | Cycles 4 pre-sliced shared-baseline frames at `7.5-8 fps`, optionally along `p0 -> p1`. |
| `ROTATE_CENTER` | Wheels, propellers, gears | Rotates around center (`deg_per_sec <= 720`). Attach via `parent: {"id": "...", "offset": [dx, dy]}`. |
| `SWAY_BOTTOM` | Foreground trees, flags, hanging lamps | Layer 2 only. `amp_deg <= 4.0`, `freq` 0.3-0.6 Hz, max 3 per scene. |

### Anti-Clutter and Narrator Rules

- **Foreground Motion Cap:** Allow at most **2** simultaneous foreground animations in `simple` scenes and **3** in `formation` scenes. Secondary background loops marked `"ambient": true` are excluded from the cap.
- **Overlap, Shadows & Facing Guardrails:** Narrator must never overlap >35% of a story character's bounding box OR >25% of a non-ambient prop's bounding box. Interacting characters on the same scene must face each other (`validate_blueprint.py` blocks back-to-back placements). Use `spatial_engine.py` for deterministic placement and verify facing before setting `flip`. `render.py` only draws contact shadows on grounded actors near `plate.ground_y` (`abs(wy - plate.ground_y) <= 0.08`) and skips `draw_shadow()` when `has_baked_shadow: true`, `airborne: true`, `ROTATE_CENTER`, or `orient_to_path: true`.
- **Narrator Rig & Active Rhubarb Lip Sync:** Keep narrator presence intentional (~35–55% of runtime, relaxed to `WARN` when `FULL_ART` scenes are present). Never exceed a **5s** continuous hold (<= 5 min) or **6s** hold (> 5 min) without a cut, `pose_changes` (every 1.5–3.0s), or camera reset. Set `"lipsync": true` and `"rhubarb_json": "mouths.json"` in `animation_blueprint.json`, referencing mouthless poses from `global_assets/narrator/manifest.json` (`mouthless: true`, calibrated `head: {x, y, w}`).
- **Cast Consistency Lock & Anti-Spam Cooldowns:** Assign `"character_id"` to recurring Flow-generated story characters; never change their outfit or accent color mid-video or inside a `POSE_SEQUENCE`. Enforce anti-spam plate caps (max 2 in Format A / 4 in Format B–C, never identical back-to-back without `plate_fx` or camera reframe) and prop cooldowns (max 2 scenes in Format A, zero consecutive reuse, `>= 60s` callback cooldown in Format B–C).

## Step 2A - Zero-Token Local Spatial Solver (`spatial_engine.py`)

Before writing `animation_blueprint.json`, run `spatial_engine.py` locally (zero LLM tokens) to measure plate `ground_y`, saliency open spaces, and sprite anchors into `spatial_seed.json`:

```bash
python .agents/skills/animator/scripts/spatial_engine.py projects/<slug>/scene_blueprint.json --assets-dir projects/<slug>/assets --out projects/<slug>/spatial_seed.json
```

## Step 3 - 3-Layer Camera, New Primitives, Unified Subtitles & Transitions

- **3-Layer Parallax:** Layer 0 (`0.2x`), Layer 1 (`1.0x` clamped), Layer 2 (`1.4x`). Keep `zoom` in `1.0-1.6` (<= `1.4` recommended).
- **New Primitives Available in `animation_blueprint.json`:**
  - `KEYFRAME_TRACK`: `{"class": "KEYFRAME_TRACK", "anchor": [0.0, 0.5], "idle_bob": 2.5, "keys": [{"t": 0.0, "wx": 0.4, "wy": 0.6, "sx": 1.0, "rot": 0}, {"t": 0.6, "wx": 0.4, "wy": 0.6, "sx": 0.15, "rot": -6, "ease": "ease_out_cubic"}]}`.
  - `attach_to`: `{"id": "target_actor_id", "offset": [0.0, -0.18]}`.
  - `plate_fx`: `{"blur": 15, "tint": "dusk"}` (`"dusk"`, `"night"`, `"warm"`, `"cool"`, or `#RRGGBB`).
  - `camera.shakes`: `[{"at": 1.2, "dur": 0.22, "amp_px": 7}]`.
  - `transition_out`: `{"type": "whip_pan", "dur": 0.12}`.
  - `widgets[]` (replaces banned `overlays[]`/`stamps[]`): Procedural 30 fps Colored Pencil & Ink Wash gauges and meters rendered on Layer 2 above the bottom subtitle zone (`y < 0.68` on `9:16`, `y < 0.80` on `16:9`):
    - Gauge: `{"kind": "gauge", "at": 0.2, "dur": 1.4, "from_val": 0.2, "to_val": 0.9, "min_val": 0.0, "max_val": 1.0, "label": "PRESSURE", "unit": "%", "pos": [0.5, 0.30], "threshold": 0.75, "danger_color": "#C62828"}`
    - Meter: `{"kind": "meter", "orientation": "vertical"|"horizontal", "at": 0.2, "dur": 1.4, "from_val": 0.1, "to_val": 0.85, "low_label": "LOW", "high_label": "HIGH", "pos": [0.76, 0.36], "color": "#1E5A8A", "danger_color": "#C62828"}`
- **Unified Two-Color Subtitles (`subtitles[]`):** Render 2-to-4-word rhythmic phrases from `0:00` synced to script-aligned `words.json` (`align_words_to_script()`). Every entry in `subtitles[]` MUST include a non-empty `words[]` array. Use `"style": "normal"` (`size_frac: 0.050` on `9:16` Shorts with max `0.062`, `0.048` on `16:9`; `y = 0.74` on `9:16`, `y = 0.87` on `16:9`). High-contrast white text (`#FFFFFF`) with a thick dark ink outline (`(20, 20, 20, 245)`) on every scene; active spoken words highlight in `#FFD166`; and `highlight_words[]` light up in the scene's mood accent (`1.10x` scale). `derive_events()` emits `"stamp"` and `"key_number"` from `highlight_words[]`, and `"prop_react"` / `"chart_tick"` from `widgets[]`.

## Step 4 - Validate, Batched Visual QA Loop, and Render

1. Write `animation_blueprint.json` and run hard deterministic validation:
   ```bash
   python .agents/skills/animator/scripts/validate_blueprint.py animation_blueprint.json --assets-dir assets
   ```
2. Render half-res previews (`--scene sXX --scale 0.5`) and build batched 4x3 mega-contact-sheets + selective `_onion.png` (only for scenes with `PATH_MOVE`, `STEP_WALK`, or `DISINTEGRATE`):
   ```bash
   python .agents/skills/animator/scripts/qa_sheets.py preview_s01.mp4 preview_s02.mp4 preview_s03.mp4 preview_s04.mp4 --batch --blueprint animation_blueprint.json --out-prefix qa_batch_01
   ```
3. Spawn a **fresh** `visual-qa-director` subagent per 4-scene batch (`QAVerdict[]`). If any scenes `FAIL`, patch `animation_blueprint.json`, re-validate, re-render ONLY the failed scenes into 1 fresh batch, and re-verify (max **2 retries**).
4. Render the full silent video + frame-snapped `events.json`:
   ```bash
   python .agents/skills/animator/scripts/render.py animation_blueprint.json --assets-dir assets --out silent.mp4 --events events.json
   ```

## Gotchas

- Never use negative phrasing or magenta/pink/purple tones (`min(R, B) - G > 40`) in any sprite or subtitle accent color.
- Never scale a `PATH_MOVE` actor (`s0 != s1`) on a `side` perspective plate or move more than 15 degrees off `plate.vanishing`.
- Never place a subtitle whose `render_text()` width overflows `meta.size[0]` (especially on `1080x1920` vertical Shorts — keep 2–4 words per cue and `size_frac <= 0.062`).
- Never leave interacting `STATIC_WORLD` or `FORMATION_DROP` characters facing back-to-back; set `flip: true` on the opposing actor and verify in `_contact.png`.
- Never leave curved `PATH_MOVE` projectiles un-rotated; set `orient_to_path: true` and verify trajectory + axis alignment in `_onion.png`.
- Never enable `reflect: true` on dirt, grass, or plain paper plates; restrict reflections strictly to `water`, `ice`, or `marble`.
- Never disintegrate a newly created sprite; always disintegrate the exact actor `id` formed earlier in the video.
- Never dump temp PNGs to disk during full renders; pipe `rgb24` frames directly into FFmpeg `stdin` via `render.py`.
