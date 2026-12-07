---
name: animator
description: Compile frame-accurate 2.5D mixed-media animation blueprints (animation_blueprint.json), motion class assignments, Layer 1 photo-body + Layer 2 2D cartoon-head rigging, kinetic 3-layer camera punch-ins, procedural motion cards (doc_card without stamps, flip_counter, comic_bubble), particle/stack emitters, Rhubarb lip-sync narrator anchors, crisp dark-outlined word-synced subtitles, and FFmpeg render commands built on OpenCV, NumPy, PIL, and FFmpeg. Does NOT write scripts, generate audio, or write image generation prompts.
---
# Animator

Turns `designer`'s storyboard (`scene_blueprint.json`) and pre-keyed/Google Flow images into a validated `animation_blueprint.json`, a piped `silent.mp4` video render, and frame-snapped `events.json` for `audio-designer`. Pipeline position: `topic-selector` -> `script-writer` -> TTS -> `designer` -> Stage 5 Gatekeeper -> `animator` -> `audio-designer` mux.

## Scope

- **In scope:** Assigning per-actor motion classes, rigging Layer 2 2D cartoon heads onto Layer 1 photographic bodies (`attach_to`), calculating normalized world coordinates `(wx, wy)` and trajectories, setting kinetic 3-layer parallax camera keyframes (punch-ins, lateral pans, zoom-throughs), configuring clean `cards[]` (`doc_card` without stamps, `flip_counter`, `comic_bubble`) and `fx[]` (`particle_rain`, `stack_pile`), configuring Rhubarb mouth anchors for narrator-only cuts, running pre-render validation, and generating `render.py` / `chroma.py` execution commands.
- **Out of scope:** Writing spoken scripts, designing new visual concepts or image prompts, generating TTS voiceovers, or mixing audio.

## Updated Pipeline Flow

1. `chroma.py check/key/slice` + `global_assets/narrator/manifest.json` -> Clean premultiplied sprites (Layer 1 photo bodies/props + Layer 2 cartoon heads + narrator-only stickman poses).
2. **Local Zero-Token Spatial & Subtitle Solvers** -> Run `spatial_engine.py` AND `build_subtitles.py` locally (never hand-type `subtitles[]`):
   ```bash
   python .agents/skills/animator/scripts/spatial_engine.py projects/<slug>/scene_blueprint.json --assets-dir projects/<slug>/assets --out projects/<slug>/spatial_seed.json
   python .agents/skills/animator/scripts/build_subtitles.py projects/<slug>/words.json --format A --out projects/<slug>/subtitles_seed.json
   ```
   *(Format A defaults to snappy 1–2 word cues; Format B/C defaults to 3–4 words.)*
3. **Animator** -> Compiles `animation_blueprint.json` from `scene_blueprint.json`, `spatial_seed.json`, `subtitles_seed.json`, `"lipsync": true` + `"rhubarb_json": "mouths.json"`, elastic `KEYFRAME_TRACK` (`"ease": "ease_out_back"`), `attach_to` head-to-neck rigs, `cards[]` (`doc_card` with zero stamps, `flip_counter`, `comic_bubble`), `fx[]` (`particle_rain`, `stack_pile`), `plate_fx`, `camera.shakes`, and `whip_pan` transitions (strictly zero `widgets[]`/`overlays[]`/`stamps[]`/`enter: "slam"`).
4. `validate_blueprint.py` -> Hard deterministic gate (must pass with `0 error(s)`, NEVER pass `--force`).
5. `render.py --scene sXX --scale 0.5` + `qa_sheets.py --batch` + batched `visual-qa-director` (max **2 retries**), then full render `silent.mp4` + `events.json`.

## Step 1 - Scene Modes, Pacing Ceiling & Actor Motion Classes

- **Format A Pacing Ceiling:** Every scene MUST be **0.8s–2.0s** (target 1.2s–1.5s). Never allow a static hold > 2.0s.
- **Mixed-Media Character Rig:** Place the real photographic body on `layer: 1` and the 2D expressive cartoon head on `layer: 2` pinned via `attach_to: {"id": "<body_id>", "offset": [0.0, -0.22]}`. Use `POSE_SEQUENCE` on the head actor to snap between expressions on exact narration words.
- **Narrator Budget:** Classic stickman (`scene.narrator`) capped at **<= 10% on Format A Shorts** and **<= 30% on Format B/C**, always over blurred active story plate (`plate_fx: {"blur": 12}`). Never place narrator sprites in `scenes[].actors[]`.

Every scene declares `"visual_mode": "INTERACTIVE_SCENE" | "NARRATOR_BEAT" | "STAGE" | "FULL_ART" | "NARRATOR_CUT"`.
Assign every actor to one motion class from `animlib.py` (prefer `"ease": "ease_out_back"` on `KEYFRAME_TRACK` pop-ins and reaction beats for snappy spring overshoot):

| Motion Class | Use For | Parameters & Restraint Rules |
| :--- | :--- | :--- |
| `KEYFRAME_TRACK` | Travel, hinge swings (`sx`/`sy`/`rot`), elastic pop-ins (`"ease": "ease_out_back"`), head bob/sway, and reaction kicks | `{"class": "KEYFRAME_TRACK", "anchor": [0.5, 0.5], "keys": [{"t": 0.0, "wx": 0.5, "wy": 0.44, "sx": 0.0, "sy": 0.0}, {"t": 0.16, "wx": 0.5, "wy": 0.44, "sx": 1.0, "sy": 1.0, "ease": "ease_out_back"}]}`. Supports `attach_to`. |
| `POSE_SEQUENCE` | 2D cartoon head expression swaps OR in-place prop state swaps synced to `words.json` | Swaps `poses: [{"at": 0.0, "sprite": "...", "flip": false}, ...]` in place with `0.10s` squash/stretch pop. Always pin via `attach_to` or matched `(wx, wy)` — never spawn duplicate floating copies. |
| `STEP_WALK` | Story character walking along a path | Requires `>= 2` distinct sprites in `walk_sprites[]`, valid `p0`/`p1`/`t0`/`t1`. |
| `PROP_REACT` | Living props or hands reacting to narration beats | `react_style`: `"bob"`, `"beat_pop"`, `"shake"`, or `"slide_in"`. |
| `FORMATION_ENTER` | Staggered entry (`rise_up` grounded-only, `paper_unfold`, `slide_in`, `pop_scale`, `drop_in`) | Never use `rise_up` on `airborne: true` or elevated sprites. Stagger `0.12-0.25s`, max 3 in flight. |
| `DISINTEGRATE` | Collapse/crash beats (`mode: "disintegration"`, <=10% budget) | `>= 3` formed actors staggered `0.06-0.15s`. |
| `PATH_MOVE` / `SPRITE_SHEET_4` | Vehicles, projectiles, flying loops | `p0 -> ctrl -> p1`, `orient_to_path: true` on curved paths. |
| `ROTATE_CENTER` / `SWAY_BOTTOM` / `STATIC_WORLD` | Wheels/gears, foreground sway (`layer: 2`), rigid architecture (`layer: 1`) | Rigid architecture moves solely with camera. |

## Step 2 - Procedural Motion Cards (`cards[]`, Zero Stamps) & Emitters (`fx[]`)

Aim for **~1 visual hit every 1.0–1.5s** on Format A Shorts using these procedural primitives (`motion_cards.py`, auto-exporting synced SFX cues to `events.json`):

- **`doc_card` (`cards[]`):** Clean document, receipt, law book, sign, or screen card with animated red-pen `underline`, `circle`, or `strikethrough` (+ optional `replace_with`). **NEVER use `stamp` annotations or `enter: "slam"`:**
  ```json
  {
    "kind": "doc_card", "at": 0.15, "dur": 1.4, "enter": "pop", "pos": [0.5, 0.36],
    "title": "OFFICIAL NOTICE", "lines": ["RULE LINE ONE", "KEY FIGURE"],
    "annotations": [
      {"type": "underline", "line_idx": 0, "at": 0.3, "dur": 0.22},
      {"type": "circle", "line_idx": 1, "at": 0.65, "dur": 0.25}
    ]
  }
  ```
- **`flip_counter` (`cards[]`):** Split-flap / calendar / odometer counter:
  ```json
  {"kind": "flip_counter", "at": 0.1, "dur": 0.9, "hold": 0.6, "label": "TOTAL", "from_val": 1, "to_val": 70, "pos": [0.5, 0.26]}
  ```
- **`comic_bubble` (`cards[]`):** Speech (`"speech"`) or thought (`"thought"`) bubble pinned above an actor (`attach_to`) or at `pos`, holding 1–4 bold words and/or sequential pop-in icon `sprites`.
- **`particle_rain` (`fx[]`):** Raining (`"mode": "rain"`) or exploding (`"mode": "burst"`, `"origin": [0.5, 0.45]`) copies of any registered sprite.
- **`stack_pile` (`fx[]`):** Staggered vertical stacking drop of any registered sprite with squash-on-land.

## Step 3 - Kinetic 3-Layer Camera Presets & Crisp Subtitles

- **Camera Presets:**
  - **Reaction Punch-In:** Instantaneous `0.12s` zoom snap (`1.0 -> 1.25–1.35x`) right on a shock/comedic reveal word + optional micro `camera.shakes`.
  - **Lateral Room / Desk Pan:** Smooth horizontal `pan` (`[0.32, 0.5] -> [0.68, 0.5]` at `zoom: 1.30`) to reveal a second character or prop without a cut.
  - **Zoom-Through Cut:** Fast push into a screen/prop (`1.0 -> 1.50`) over the last `0.20s`, then hard `cut` into the next shot.
- **Crisp Zero-Fade Subtitles (`subtitles[]`):** Always load 100% of cues from `build_subtitles.py` (`words.json`). Solid `alpha = 1.0`, thick dark outline `(16, 16, 16, 255)`, `#FFD166` active word, `size_frac <= 0.062` on `9:16` (`y = 0.74`), `0.048` on `16:9` (`y = 0.87`).

## Gotchas

- Never hand-type `subtitles[]` from scratch — always run `build_subtitles.py`.
- Never include `widgets[]`, `overlays[]`, `stamps[]`, `enter: "slam"`, or `doc_card` stamp annotations.
- Keep Format A scenes strictly within **0.8s–2.0s**.
- Keep `cards[]` strictly above the bottom subtitle zone (`pos[1] < 0.68` on 9:16, `< 0.80` on 16:9).
- Never float grounded characters `> 0.07` above `plate.ground_y`, never use `rise_up` on airborne sprites, and never pass `--force` to `render.py`.
