---
name: animator
description: Compile frame-accurate 2.5D animation blueprints (animation_blueprint.json), motion class assignments, 3-layer camera keyframes, optional Rhubarb lip-sync anchors, procedural FX, crisp dark-outlined word-synced subtitles, and FFmpeg render commands for stickman explainer videos built on OpenCV, NumPy, PIL, and FFmpeg. Use whenever the user wants to animate a scene blueprint, map motion curves for pre-generated or Google Flow images, key #FF00FF sprites, generate animation_blueprint.json, export events.json for audio-designer, or render silent.mp4. Does NOT write scripts, generate audio, or write image generation prompts.
---
# Animator

Turns `designer`'s storyboard (`scene_blueprint.json`) and pre-keyed/Google Flow images into a validated `animation_blueprint.json`, a piped `silent.mp4` video render, and frame-snapped `events.json` for `audio-designer`. Pipeline position: `topic-selector` -> `script-writer` -> TTS -> `designer` -> `animator` -> `audio-designer` mux.

## Scope

- **In scope:** Assigning per-actor motion classes, calculating normalized world coordinates `(wx, wy)` and trajectories, setting 3-layer parallax camera keyframes, configuring Rhubarb mouth anchors and idle motion, parameterizing procedural FX and crisp word-synced subtitles, running pre-render validation, and generating `render.py` / `chroma.py` execution commands.
- **Out of scope:** Writing spoken scripts, designing new visual concepts or image prompts, generating TTS voiceovers, or mixing audio.

## Inputs and Outputs

| Input | Notes |
| :--- | :--- |
| `scene_blueprint.json` | Approved visual storyboard, scene timings, modes (`formation`, `simple`, `disintegration`), and transitions from `designer`. |
| Asset folder (`plates/` and `sprites/`) | Pre-generated plates and `#FF00FF` sprites (including Google Flow exports). |
| `mouths.json` | Rhubarb Lip Sync JSON (`A–H`, `X`) — enabled by default (`"lipsync": true`) with mouthless narrator poses (`"mouthless": true`). |

**Outputs:** `animation_blueprint.json`, `silent.mp4` (piped directly to FFmpeg at `1080x1920` or `1920x1080`, `yuv420p`, `libx264`), and frame-snapped `events.json` for `audio-designer`.

## Updated Pipeline Flow

1. `chroma.py check/key/key-paper/slice` + `global_assets/narrator/manifest.json` -> Clean premultiplied sprites (mouthless narrator poses in `global_assets/narrator/` + Flow-generated `#FF00FF` props & story characters).
2. **Local Zero-Token Spatial & Subtitle Solvers** -> Run `spatial_engine.py` AND `build_subtitles.py` locally (never hand-type `subtitles[]` from scratch):
   ```bash
   python .agents/skills/animator/scripts/spatial_engine.py projects/<slug>/scene_blueprint.json --assets-dir projects/<slug>/assets --out projects/<slug>/spatial_seed.json
   python .agents/skills/animator/scripts/build_subtitles.py projects/<slug>/words.json --format A --out projects/<slug>/subtitles_seed.json
   ```
3. **Animator** -> Compiles `animation_blueprint.json` from `scene_blueprint.json`, `spatial_seed.json`, `subtitles_seed.json` (preserving 100% of cues and `words[]`, optionally adding `highlight_words[]`/`accent`), `"lipsync": true` + `"rhubarb_json": "mouths.json"` (referencing mouthless poses from `global_assets/narrator/manifest.json` with `mouthless: true` and calibrated `head: {x, y, w}`), `KEYFRAME_TRACK`/`attach_to`/`plate_fx`/`camera.shakes`/`whip_pan` (strictly zero `widgets[]`/`overlays[]`/`stamps[]`).
4. `validate_blueprint.py` -> Hard deterministic gate (exit code `0`: enforces Format A `9:16` <= 10% narrator / Format B-C `16:9` <= 30% narrator, zero consecutive `NARRATOR_BEAT` scenes, `widgets[]`/`overlays[]`/`stamps[]` ban, multi-frame top-edge clipping ban across ALL motions, grounded-character levitation & detached-shadow bans, 100% subtitle tail coverage & <= 2.0s max gap, `INTERACTIVE_SCENE`/`STAGE` non-frozen actor motion, `narrator/` ban in `actors[]`, `character_id` consistency lock, narrator overlap <= 35% characters / <= 25% props, facing vectors, `size_frac <= 0.062` on `9:16`, anti-spam plate/prop cooldowns, and subtitle bounds).
5. `render.py --scene sXX --scale 0.5` + `qa_sheets.py --batch` -> Generates 4x3 mega-contact-sheets (up to 4 scenes per PNG, start/mid/end) + selective `_onion.png` ONLY for scenes containing `PATH_MOVE`, `STEP_WALK`, `DISINTEGRATE`, or `KEYFRAME_TRACK`.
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
- **`INTERACTIVE_SCENE` / `STAGE`:** Scenes > 1.5s MUST have at least one genuine animated actor/prop (camera drift alone fails `validate_blueprint.py`). Format A scenes must not exceed `3.5s`.
- **`NARRATOR_BEAT` / `NARRATOR_CUT`:** Dedicated narrator spotlight (`narrator.present: true`) using the active story plate with `plate_fx: {"blur": 12}`. Never chain 2+ consecutive narrator-only scenes.
- **`FULL_ART`:** Standalone illustrated plate (`actors` and `narrator.present` are warning-only).

Assign every actor in `INTERACTIVE_SCENE` / `STAGE` / `NARRATOR_BEAT` scenes to one motion class from `animlib.py`:

| Motion Class | Use For | Parameters & Restraint Rules |
| :--- | :--- | :--- |
| `KEYFRAME_TRACK` | General-purpose travel, hinge swings (`sx`/`sy`/`rot`), scale/alpha keyframes, and post-keyframe `idle_bob` / `idle_sway` | `{"class": "KEYFRAME_TRACK", "anchor": [0.0, 0.5], "idle_bob": 2.5, "keys": [{"t": 0.0, "wx": 0.4, "wy": 0.6, "sx": 1.0, "rot": 0}, {"t": 0.6, "wx": 0.4, "wy": 0.6, "sx": 0.15, "rot": -6, "ease": "ease_out_cubic"}]}`. Supports `attach_to: {"id": "target_actor_id", "offset": [0.0, -0.18]}` (works on any actor class). |
| `STATIC_WORLD` | Terrain, buildings, bridges, desks | Layer 1 only. Moves solely via camera projection (`world_to_screen`). Never attach bounce, sway, or path fields. |
| `FORMATION_ENTER` (`FORMATION_DROP` alias) | Props/characters entering in `mode: "formation"` (30% runtime budget; relaxed to `WARN` when `FULL_ART` scenes are used) | Supports 5 `enter_style` modes: `"rise_up"` (passes `clip_bottom_y=by_ground` to `blit()` so sprites emerge cleanly out of `wy`), `"paper_unfold"` (`[0.5, 1.0]` flip-up), `"slide_in"` (`from_side: "left"|"right"`), `"pop_scale"`, and `"drop_in"` (`-180px` gravity drop + puff). Keep `"drop_in"` <= 40% of formation actors across the video. Stagger `0.12-0.25s`, max 3 in flight. |
| `POSE_SEQUENCE` | Story character acting OR in-place prop state swaps synced to `words.json` | Swaps `poses: [{"at": 0.0, "sprite": "...", "flip": false}, ...]` in place (same `character_id`, consistent `outfit`/`accent`) with a crisp `0.10s` squash/stretch pop on swap + continuous `2px` Y-sine breathing. Always use a single `POSE_SEQUENCE` (pinned via `attach_to` or matched `(wx, wy)`) instead of spawning multiple floating duplicate props. |
| `STEP_WALK` | Story stickman walking along a path | Requires `>= 2` distinct registered sprites in `walk_sprites[]` (with consistent `outfit`/`accent` if set), valid `p0`/`p1`/`t0`/`t1`. Moves `p0 -> ctrl -> p1` (`t0..t1`) cycling `walk_sprites: [...]` proportionally to distance traveled + `abs(sin)` step-hop bounce + auto `flip` matching horizontal travel. |
| `PROP_REACT` | Living props reacting to narration beats | `react_style`: `"bob"`, `"beat_pop"` (at `trigger_at`), `"shake"` (at `trigger_at`), or `"slide_in"`. |
| `DISINTEGRATE` | Collapse/crash beats in `mode: "disintegration"` (<=10% budget) | Requires a full assembled group (`>= 3` world/prop actors staggered by `0.06-0.15s`, reusing exact formed `id` & `sprite`). Supports 3 `disint_style` modes: `"shatter_fall"`, `"collapse_fold"`, `"scatter_out"`. |
| `PATH_MOVE` | Vehicles, ships, planes, moving objects | Moves `p0 -> ctrl -> p1` (`t0..t1`) with `ease_out_cubic`, `1.5px` suspension bounce, auto-flip, optional `orient_to_path: true`, and vanishing-line scaling (`s0 -> s1` within 15 deg of `plate.vanishing`). |
| `SPRITE_SHEET_4` | Flying birds, flickering fire | Cycles 4 pre-sliced shared-baseline frames at `7.5-8 fps`, optionally along `p0 -> p1`. |
| `ROTATE_CENTER` | Wheels, propellers, gears | Rotates around center (`deg_per_sec <= 720`). Attach via `parent: {"id": "...", "offset": [dx, dy]}`. |
| `SWAY_BOTTOM` | Foreground trees, flags, hanging lamps | Layer 2 only. `amp_deg <= 4.0`, `freq` 0.3-0.6 Hz, max 3 per scene. |

### Anti-Clutter, Grounding, and Narrator Rules

- **Foreground Motion Cap:** Allow at most **2** simultaneous foreground animations in `simple` scenes and **3** in `formation` scenes. Secondary background loops marked `"ambient": true` are excluded from the cap.
- **Overlap, Grounding, Shadows & Facing Guardrails:** Narrator must never overlap >35% of a story character's bounding box OR >25% of a non-ambient prop's bounding box. Interacting characters on the same scene must face each other (`validate_blueprint.py` blocks back-to-back placements). Use `spatial_engine.py` for deterministic placement (clamped to foreground ground band for grounded actors, centered `[0.5, 0.5]` at `wy = 0.42–0.44` with frame-boundary clamping for `airborne: true` actors). Never float a grounded character above `ground_y`, never straddle a visual container's outer border, and never set `shadow: true` on airborne or elevated props.
- **Narrator Rig & Active Rhubarb Lip Sync:** Keep narrator runtime **<= 10% on Format A Shorts** (0–10%) and **<= 30% on Format B–C** (0–30%, target 10–25%), with zero consecutive `NARRATOR_BEAT` scenes. Never exceed a **5s** continuous hold (<= 5 min) or **6s** hold (> 5 min) without a cut, `pose_changes` (every 1.5–3.0s), or camera reset. Set `"lipsync": true` and `"rhubarb_json": "mouths.json"` in `animation_blueprint.json`, referencing mouthless poses from `global_assets/narrator/manifest.json` (`mouthless: true`, calibrated `head: {x, y, w}`).
- **Cast Consistency Lock & Anti-Spam Cooldowns:** Assign `"character_id"` to recurring Flow-generated story characters; never change their outfit or accent color mid-video or inside a `POSE_SEQUENCE`. Enforce anti-spam plate caps (max 2 in Format A / 4 in Format B–C, never identical back-to-back without `plate_fx` or camera reframe) and prop cooldowns (max 2 scenes in Format A, zero consecutive reuse, `>= 60s` callback cooldown in Format B–C).

## Step 2A - Zero-Token Local Spatial & Subtitle Solvers

Before writing `animation_blueprint.json`, run BOTH local solvers (zero LLM tokens):

```bash
python .agents/skills/animator/scripts/spatial_engine.py projects/<slug>/scene_blueprint.json --assets-dir projects/<slug>/assets --out projects/<slug>/spatial_seed.json
python .agents/skills/animator/scripts/build_subtitles.py projects/<slug>/words.json --format A --out projects/<slug>/subtitles_seed.json
```

## Step 3 - 3-Layer Camera, Primitives, Crisp Subtitles & Transitions

- **3-Layer Parallax:** Layer 0 (`0.2x`), Layer 1 (`1.0x` clamped), Layer 2 (`1.4x`). Keep `zoom` in `1.0-1.6` (<= `1.4` recommended).
- **Primitives Available in `animation_blueprint.json`:**
  - `KEYFRAME_TRACK`: `{"class": "KEYFRAME_TRACK", "anchor": [0.0, 0.5], "idle_bob": 2.5, "keys": [{"t": 0.0, "wx": 0.4, "wy": 0.6, "sx": 1.0, "rot": 0}, {"t": 0.6, "wx": 0.4, "wy": 0.6, "sx": 0.15, "rot": -6, "ease": "ease_out_cubic"}]}`.
  - `attach_to`: `{"id": "target_actor_id", "offset": [0.0, -0.18]}`.
  - `plate_fx`: `{"blur": 12, "tint": "dusk"}` (`"dusk"`, `"night"`, `"warm"`, `"cool"`, or `#RRGGBB`).
  - `camera.shakes`: `[{"at": 1.2, "dur": 0.22, "amp_px": 7}]`.
  - `transition_out`: `{"type": "whip_pan", "dur": 0.12}`.
  - *(Strictly Banned: `widgets[]`, `overlays[]`, and `stamps[]` all fail `validate_blueprint.py` with `ERROR`.)*
- **Crisp Zero-Fade Subtitles (`subtitles[]`):** Always load the complete cue list generated by `build_subtitles.py` from `words.json` (never hand-type or truncate `subtitles[]`). Optionally annotate `highlight_words[]` and `accent` on key cues. `subtitle_pose()` holds solid `alpha = 1.0` for the entire `[0, dur]` window (zero fade-in/fade-out ghosting) with a snappy `0.06s` pop-in. Use `"style": "normal"` (`size_frac: 0.050` on `9:16` Shorts with max `0.062`, `0.048` on `16:9`; `y = 0.74` on `9:16`, `y = 0.87` on `16:9`). High-contrast white text (`#FFFFFF`), `#FFD166` active spoken words, and mood-accent `highlight_words[]` (`1.10x` scale) all render with a thick solid dark ink outline (`(16, 16, 16, 255)`).

## Step 4 - Validate, Batched Visual QA Loop, and Render

1. Write `animation_blueprint.json` and run hard deterministic validation:
   ```bash
   python .agents/skills/animator/scripts/validate_blueprint.py animation_blueprint.json --assets-dir assets
   ```
2. Render half-res previews (`--scene sXX --scale 0.5`) and build batched 4x3 mega-contact-sheets + selective `_onion.png` (only for scenes with `PATH_MOVE`, `STEP_WALK`, `DISINTEGRATE`, or `KEYFRAME_TRACK`):
   ```bash
   python .agents/skills/animator/scripts/qa_sheets.py preview_s01.mp4 preview_s02.mp4 preview_s03.mp4 preview_s04.mp4 --batch --blueprint animation_blueprint.json --out-prefix qa_batch_01
   ```
3. Spawn a **fresh** `visual-qa-director` subagent per 4-scene batch (`QAVerdict[]`). If any scenes `FAIL`, patch `animation_blueprint.json`, re-validate, re-render ONLY the failed scenes into 1 fresh batch, and re-verify (max **2 retries**).
4. Render the full silent video + frame-snapped `events.json`:
   ```bash
   python .agents/skills/animator/scripts/render.py animation_blueprint.json --assets-dir assets --out silent.mp4 --events events.json
   ```

## Gotchas

- Never hand-type `subtitles[]` from scratch — always generate 100%-coverage cues via `build_subtitles.py` from `words.json`.
- Never include `widgets[]`, `overlays[]`, or `stamps[]` in `animation_blueprint.json`.
- Never use negative phrasing or magenta/pink/purple tones (`min(R, B) - G > 40`) in any sprite or subtitle accent color.
- Never scale a `PATH_MOVE` actor (`s0 != s1`) on a `side` perspective plate or move more than 15 degrees off `plate.vanishing`.
- Never place a subtitle whose `render_text()` width overflows `meta.size[0]` (especially on `1080x1920` vertical Shorts — keep 2–4 words per cue and `size_frac <= 0.062`).
- Never leave interacting `STATIC_WORLD` or `FORMATION_DROP` characters facing back-to-back; set `flip: true` on the opposing actor and verify in `_contact.png`.
- Never leave curved `PATH_MOVE` projectiles un-rotated; set `orient_to_path: true` and verify trajectory + axis alignment in `_onion.png`.
- Never enable `reflect: true` on dirt, grass, or plain paper plates; restrict reflections strictly to `water`, `ice`, or `marble`.
- Never disintegrate a newly created sprite; always disintegrate the exact actor `id` formed earlier in the video.
- Never dump temp PNGs to disk during full renders; pipe `rgb24` frames directly into FFmpeg `stdin` via `render.py`.
