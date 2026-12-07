---
name: animator
description: Compile frame-accurate 2.5D animation blueprints (animation_blueprint.json), motion class assignments, 3-layer camera keyframes, procedural motion cards (doc_card, flip_counter, comic_bubble), particle/stack emitters, optional Rhubarb lip-sync anchors, crisp dark-outlined word-synced subtitles, and FFmpeg render commands for stickman explainer videos built on OpenCV, NumPy, PIL, and FFmpeg. Use whenever the user wants to animate a scene blueprint, map motion curves for pre-generated or Google Flow images, key #FF00FF sprites, generate animation_blueprint.json, export events.json for audio-designer, or render silent.mp4. Does NOT write scripts, generate audio, or write image generation prompts.
---
# Animator

Turns `designer`'s storyboard (`scene_blueprint.json`) and pre-keyed/Google Flow images into a validated `animation_blueprint.json`, a piped `silent.mp4` video render, and frame-snapped `events.json` for `audio-designer`. Pipeline position: `topic-selector` -> `script-writer` -> TTS -> `designer` -> Stage 5 Gatekeeper -> `animator` -> `audio-designer` mux.

## Scope

- **In scope:** Assigning per-actor motion classes, calculating normalized world coordinates `(wx, wy)` and trajectories, setting 3-layer parallax camera keyframes (including punch-ins and lateral pans), configuring procedural `cards[]` (`doc_card`, `flip_counter`, `comic_bubble`) and `fx[]` (`particle_rain`, `stack_pile`), configuring Rhubarb mouth anchors and idle motion, running pre-render validation, and generating `render.py` / `chroma.py` execution commands.
- **Out of scope:** Writing spoken scripts, designing new visual concepts or image prompts, generating TTS voiceovers, or mixing audio.

## Updated Pipeline Flow

1. `chroma.py check/key/key-paper/slice` + `global_assets/narrator/manifest.json` -> Clean premultiplied sprites.
2. **Local Zero-Token Spatial & Subtitle Solvers** -> Run `spatial_engine.py` AND `build_subtitles.py` locally (never hand-type `subtitles[]`):
   ```bash
   python .agents/skills/animator/scripts/spatial_engine.py projects/<slug>/scene_blueprint.json --assets-dir projects/<slug>/assets --out projects/<slug>/spatial_seed.json
   python .agents/skills/animator/scripts/build_subtitles.py projects/<slug>/words.json --format A --out projects/<slug>/subtitles_seed.json
   ```
   *(Format A defaults to snappy 1–2 word cues; Format B/C defaults to 3–4 words.)*
3. **Animator** -> Compiles `animation_blueprint.json` from `scene_blueprint.json`, `spatial_seed.json`, `subtitles_seed.json`, `"lipsync": true` + `"rhubarb_json": "mouths.json"`, elastic `KEYFRAME_TRACK` (`"ease": "ease_out_back"`), `cards[]` (`doc_card`, `flip_counter`, `comic_bubble`), `fx[]` (`particle_rain`, `stack_pile`), `attach_to`, `plate_fx`, `camera.shakes`, and `whip_pan` transitions (strictly zero `widgets[]`/`overlays[]`/`stamps[]`).
4. `validate_blueprint.py` -> Hard deterministic gate (must pass with `0 error(s)`, NEVER pass `--force`).
5. `render.py --scene sXX --scale 0.5` + `qa_sheets.py --batch` + batched `visual-qa-director` (max **2 retries**), then full render `silent.mp4` + `events.json`.

## Step 1 - Scene Modes & Actor Motion Classes

Every scene declares `"visual_mode": "INTERACTIVE_SCENE" | "NARRATOR_BEAT" | "STAGE" | "FULL_ART" | "NARRATOR_CUT"`.
Assign every actor to one motion class from `animlib.py` (prefer `"ease": "ease_out_back"` on `KEYFRAME_TRACK` pop-ins and reaction beats for snappy spring overshoot):

| Motion Class | Use For | Parameters & Restraint Rules |
| :--- | :--- | :--- |
| `KEYFRAME_TRACK` | Travel, hinge swings (`sx`/`sy`/`rot`), elastic pop-ins (`"ease": "ease_out_back"`), live `sx` inflation, and post-keyframe `idle_bob`/`idle_sway` | `{"class": "KEYFRAME_TRACK", "anchor": [0.5, 0.5], "keys": [{"t": 0.0, "wx": 0.5, "wy": 0.44, "sx": 0.0, "sy": 0.0}, {"t": 0.18, "wx": 0.5, "wy": 0.44, "sx": 1.0, "sy": 1.0, "ease": "ease_out_back"}]}`. Supports `attach_to`. |
| `POSE_SEQUENCE` | Story character expression/pose acting OR in-place prop state swaps synced to `words.json` | Swaps `poses: [{"at": 0.0, "sprite": "...", "flip": false}, ...]` in place with `0.10s` squash/stretch pop. Always use one `POSE_SEQUENCE` instead of spawning floating duplicate props. |
| `STEP_WALK` | Story character walking along a path | Requires `>= 2` distinct sprites in `walk_sprites[]`, valid `p0`/`p1`/`t0`/`t1`. |
| `PROP_REACT` | Living props reacting to narration beats | `react_style`: `"bob"`, `"beat_pop"`, `"shake"`, or `"slide_in"`. |
| `FORMATION_ENTER` | Staggered assembly (`rise_up` grounded-only, `paper_unfold`, `slide_in`, `pop_scale`, `drop_in`) | Never use `rise_up` on `airborne: true` or elevated sprites. Stagger `0.12-0.25s`, max 3 in flight. |
| `DISINTEGRATE` | Collapse/crash beats (`mode: "disintegration"`, <=10% budget) | `>= 3` formed actors staggered `0.06-0.15s`. |
| `PATH_MOVE` / `SPRITE_SHEET_4` | Vehicles, projectiles, flying loops | `p0 -> ctrl -> p1`, `orient_to_path: true` on curved paths. |
| `ROTATE_CENTER` / `SWAY_BOTTOM` / `STATIC_WORLD` | Wheels/gears, foreground sway (`layer: 2`), rigid architecture (`layer: 1`) | Rigid architecture moves solely with camera. |

## Step 2 - Procedural Story-Native Motion Cards (`cards[]`) & Emitters (`fx[]`)

Aim for **~1 visual hit every 1.0–1.5s** on Format A Shorts using these procedural primitives (`motion_cards.py`, auto-exporting synced SFX cues to `events.json`):

- **`doc_card` (`cards[]`):** Warm-paper ID card, law book, sign, fine slip, or chalkboard with animated red-pen `underline`, `circle`, `strikethrough` (+ optional `replace_with`), and slamming rubber `stamp`:
  ```json
  {
    "kind": "doc_card", "at": 0.2, "dur": 2.4, "enter": "pop", "pos": [0.5, 0.36],
    "title": "OFFICIAL NOTICE", "lines": ["UNDER 21: FOOD ONLY", "$500 FINE"],
    "annotations": [
      {"type": "underline", "line_idx": 0, "at": 0.4, "dur": 0.25},
      {"type": "circle", "line_idx": 1, "at": 0.8, "dur": 0.28},
      {"type": "stamp", "text": "DENIED", "at": 1.2, "angle": -14}
    ]
  }
  ```
- **`flip_counter` (`cards[]`):** Split-flap / calendar / odometer counter (`YEAR 1 -> 24`, `$0 -> $180,000`, `110 HOUSES`):
  ```json
  {"kind": "flip_counter", "at": 0.1, "dur": 1.1, "hold": 1.0, "label": "YEARS OPEN", "from_val": 1, "to_val": 70, "pos": [0.5, 0.26]}
  ```
- **`comic_bubble` (`cards[]`):** Speech (`"speech"`) or thought (`"thought"`) bubble pinned above an actor (`attach_to`) or at `pos`, holding 1–4 bold words and/or sequential pop-in icon `sprites`:
  ```json
  {"kind": "comic_bubble", "style": "thought", "at": 0.2, "dur": 2.0, "attach_to": {"id": "worker", "offset": [0.0, -0.36]}, "icons": [{"sprite": "icon_bank", "at": 0.2}, {"sprite": "icon_cash", "at": 0.6}]}
  ```
- **`particle_rain` (`fx[]`):** Raining (`"mode": "rain"`) or exploding (`"mode": "burst"`, `"origin": [0.5, 0.45]`) copies of any registered sprite (`$100` bills, red `X`s, sparks, coins):
  ```json
  {"kind": "particle_rain", "mode": "rain", "sprite": "dollar_bill", "start": 0.2, "end": 2.8, "count": 18, "size_frac": 0.08}
  ```
- **`stack_pile` (`fx[]`):** Staggered vertical stacking drop of any registered sprite with squash-on-land:
  ```json
  {"kind": "stack_pile", "sprite": "pizza_box", "start": 0.1, "end": 2.0, "count": 7, "wx": 0.62, "wy": 0.78, "size_frac": 0.11}
  ```

## Step 3 - 3-Layer Camera Presets & Crisp Subtitles

- **Camera Presets:**
  - **Reaction Punch-In:** Rapid `0.15s` zoom snap (`1.0 -> 1.32`) right on a comedic reveal word + optional micro `camera.shakes`.
  - **Lateral Room / Gallery Pan:** Smooth horizontal `pan` (`[0.32, 0.5] -> [0.68, 0.5]` at `zoom: 1.35`) to reveal a second character or portrait without a cut.
  - **Zoom-Through Cut:** Zoom into a TV/sign/phone (`1.0 -> 1.55`) over the last `0.25s`, then hard `cut` into the full-screen scene.
- **Crisp Zero-Fade Subtitles (`subtitles[]`):** Always load 100% of cues from `build_subtitles.py` (`words.json`). Solid `alpha = 1.0`, thick dark outline `(16, 16, 16, 255)`, `#FFD166` active word, `size_frac <= 0.062` on `9:16` (`y = 0.74`), `0.048` on `16:9` (`y = 0.87`).

## Gotchas

- Never hand-type `subtitles[]` from scratch — always run `build_subtitles.py`.
- Never include `widgets[]`, `overlays[]`, or `stamps[]` (use story-native `cards[]` instead).
- Keep `cards[]` strictly above the bottom subtitle zone (`pos[1] < 0.68` on 9:16, `< 0.80` on 16:9).
- Never float grounded characters `> 0.07` above `plate.ground_y`, never use `rise_up` on airborne sprites, and never pass `--force` to `render.py`.
