# Canonical Pipeline JSON Schemas & Blueprint Merge Rules

This document specifies the exact JSON structures produced and consumed across Stages 3–9.

---

## 1. `prompts.json` (Stage 5 -> Stage 6 Image Generation)

```json
{
  "format": "A",
  "aspect": "9:16",
  "assets": [
    {
      "id": "city_street_plate",
      "kind": "plate",
      "template": "W1",
      "aspect": "9:16",
      "prompt": "Photorealistic DSLR wide-angle photograph...",
      "out": "raw_assets/plates/city_street_plate.png"
    },
    {
      "id": "hero_body_suit",
      "kind": "sprite",
      "template": "W2A",
      "aspect": "3:4",
      "prompt": "Solid flat uniform neon magenta (#FF00FF)...",
      "out": "raw_assets/sprites/hero_body_suit.png"
    },
    {
      "id": "hero_walk",
      "kind": "sprite_sheet",
      "template": "W2C",
      "aspect": "4:3",
      "reference_image": "raw_assets/sprites/hero_talk_sheet.png",
      "prompt": "Using the EXACT SAME character...",
      "out": "raw_assets/sprites/hero_walk.png"
    }
  ]
}
```

---

## 2. `vo_manifest.json` (Stage 3 `tools/merge_vo.py` Output)

Emitted alongside `voiceover.wav` so Stage 7/8 deterministically populate `speaking_windows[]`:

```json
[
  {
    "index": 0,
    "file": "01_puck.wav",
    "speaker": "Puck",
    "start_s": 0.0,
    "end_s": 4.215,
    "dur_s": 4.215
  },
  {
    "index": 1,
    "file": "02_fenrir.wav",
    "speaker": "Fenrir",
    "start_s": 4.215,
    "end_s": 5.890,
    "dur_s": 1.675
  }
]
```

- `start_s` / `end_s` are cumulative timeline timestamps in seconds after silence trimming and loudness matching.
- For a scene `[scene.start, scene.end]`, convert a character chunk's global `[start_s, end_s]` into local scene seconds via `[max(0.0, start_s - scene.start), min(scene.end - scene.start, end_s - scene.start)]`.

---

## 3. `scene_blueprint.json` (Stage 5 Visual Staging)

```json
{
  "meta": {
    "format": "A",
    "fps": 30,
    "size": [1080, 1920],
    "runtime_s": 40.2,
    "tail_s": 0.2,
    "hold_ceiling_s": 3.5,
    "topic_research_verified": true
  },
  "assets": {
    "plates": {
      "city_street": {"path": "plates/city_street.png", "camera_angle": "eye_level", "plate_motion_axis": "X_LATERAL"}
    },
    "sprites": {
      "hero_body": {"path": "keyed/hero_body.png", "world_h": 0.56, "camera_angle": "eye_level", "neck_uv": [0.5, 0.04]},
      "hero_neutral_listen": {"path": "keyed/hero_neutral_listen.png", "world_h": 0.17, "camera_angle": "eye_level"},
      "hero_walk": {"type": "sprite_sheet", "dir": "sheets/hero_walk", "world_h": 0.58}
    }
  },
  "scenes": [
    {
      "id": "s01",
      "start": 0.0,
      "end": 2.0,
      "mode": "simple",
      "visual_mode": "STAGE",
      "plate": "city_street",
      "plate_blur": "auto",
      "camera": {
        "keys": [
          {"t": 0.0, "zoom": 1.8, "focus_target": "hero_head:mouth"},
          {"t": 0.8, "zoom": 1.0, "pan": [0.5, 0.5], "ease": "ease_out_cubic"}
        ]
      },
      "actors": [
        {"id": "hero_body", "role": "character", "class": "STATIC_WORLD", "sprite": "hero_body", "slot": "center", "framing": "full_body"},
        {"id": "hero_head", "role": "character_head", "class": "POSE_SEQUENCE", "attach_to": {"id": "hero_body", "use_neck_uv": true, "lock_camera": true, "neck_pad_frac": 0.0}, "poses": [{"at": 0.0, "sprite": "hero_neutral_listen"}], "speaking_windows": [[0.1, 1.5]]}
      ],
      "transition_out": {"type": "cut", "dur": 0.0}
    }
  ]
}
```

Native 2-way `split_screen` scenes replace top-level `plate` / `actors` / `camera` with:

```json
{
  "id": "s07",
  "start": 16.0,
  "end": 18.8,
  "mode": "simple",
  "split_screen": {
    "orientation": "horizontal",
    "ratio": 0.5,
    "divider_px": 8,
    "divider_color": "#111111",
    "top": {"plate": "plate_a", "actors": [], "camera": {}},
    "bottom": {"plate": "plate_b", "actors": [], "camera": {}}
  }
}
```

---

## 4. `spatial_seed.json` (Stage 8 `spatial_engine.py` Output)

```json
[
  {
    "scene_id": "s01",
    "plate": "city_street",
    "ground_y": 0.78,
    "actors": [
      {
        "id": "hero_body",
        "wx": 0.5,
        "wy": 1.01,
        "anchor": [0.5, 1.0],
        "airborne": false,
        "layer": 1,
        "framing": "full_body",
        "world_h": 0.44
      },
      {
        "id": "hero_head",
        "wx": 0.5,
        "wy": 0.59,
        "anchor": [0.5, 0.96],
        "airborne": false,
        "layer": 2,
        "attach_to": {
          "id": "hero_body",
          "use_neck_uv": true,
          "lock_camera": true,
          "neck_pad_frac": 0.0,
          "offset": [0.0, -0.42]
        }
      }
    ],
    "safe_overlay_pos": [0.5, 0.2]
  }
]
```

For `split_screen` scenes, `spatial_seed.json` emits `{"scene_id": ..., "split_screen": {"orientation": ..., "ratio": ..., "top": {...}, "bottom": {...}}}` (or `"left"` / `"right"` for vertical orientation).

---

## 5. `subtitles_seed.json` (Stage 8 `build_subtitles.py` Output)

```json
[
  {
    "start": 0.03,
    "end": 0.54,
    "text": "He walked",
    "style": "normal",
    "size_frac": 0.05,
    "words": [
      {"word": "He", "start": 0.03, "end": 0.21},
      {"word": "walked", "start": 0.22, "end": 0.54}
    ]
  }
]
```

- Auto-generated cues intentionally omit `"y"` so per-scene `scene.subtitle_y` dodge overrides in `animation_blueprint.json` always take effect in `render.py` (`0.74` default portrait, `0.87` default landscape).

---

## 6. Merge Rules into `animation_blueprint.json`

1. Start from `scene_blueprint.json` as the base document.
2. **Plates (`assets.plates`):** Merge detected `ground_y` from `spatial_seed.json` into each referenced plate unless explicitly overridden.
3. **Actors (`scenes[i].actors` or `split_screen.{top,bottom,left,right}.actors`):**
   - For each actor, apply `wx`, `wy`, `layer`, `anchor` (preserving `neck_anchors.json` `chin_anchor` on `character_head` actors), and `attach_to` (`neck_pad_frac: 0.0`) from `spatial_seed.json` whenever the scene actor did not manually lock coordinates.
   - Ensure cropped (`thigh_up` / `waist_up`) bodies have `wy >= 1.00`.
   - Ensure every speaking actor populates `speaking_windows: [[t0, t1], ...]` in local scene seconds from `vo_manifest.json` / `words.json`.
   - Ensure actor IDs across `split_screen` panels are globally unique within the scene.
4. **Subtitles (`subtitles[]`):** Attach `subtitles_seed.json` cues at top-level `bp["subtitles"]`, adding `highlight_words` / `key_number` emphasis and setting per-scene `subtitle_y` where lower-third cards or framing require vertical dodging.
5. **Outro Tail (`meta.tail_s` & `meta.runtime_s`):**
   - Set `scenes[-1]["end"]` to the final scene's content end and `meta.runtime_s = scenes[-1]["end"] + eff_tail` (or include `tail_s` in `scenes[-1]["end"]` with `meta.runtime_s == scenes[-1]["end"]`; `render.py` guarantees `tail_s <= 0.25s` is never double-added).
6. **Validate before rendering:**
   ```bash
   python .agents/skills/animator/scripts/validate_blueprint.py projects/<slug>/animation_blueprint.json --assets-dir projects/<slug>/assets
   ```
