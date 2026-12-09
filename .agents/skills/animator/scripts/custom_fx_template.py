#!/usr/bin/env python3
"""
custom_fx_template.py - Starter template for per-video custom hero gags (the 15% bespoke layer).

Copy this file into your project directory as `custom_fx.py` beside `animation_blueprint.json`.
`render.py` automatically loads `custom_fx.py` when present and invokes any scene-level
`"custom_hook": "my_gag_fn"` (or `"custom_hooks": {"pre_actors": "...", "post_actors": "...", "post_cards": "..."}`)
or per-actor `"custom_transform": "my_actor_fn"`.

Function signatures:
  Scene hook:
    def my_gag_fn(canvas, local_t, dur, cam, sprites, actors_map, scene, W, H, state):
        # Draw directly onto `canvas` (RGB uint8, shape HxWx3) using animlib.blit/xform, OpenCV, or PIL.
        pass

  Actor transform hook:
    def my_actor_fn(st, local_t, dur, actor_spec, scene, W, H, state):
        # Mutate `st` in place (wx, wy, scale, sx, sy, angle, alpha, clip_rect, tint, visible).
        pass
"""
import math
import numpy as np
from PIL import Image, ImageDraw

from animlib import blit, c01, ease_in_out_cubic, ease_out_back, ease_out_cubic, lerp, premult, xform
from motion_cards import INK_RGBA, WHITE_RGBA, get_font


def merge_title_words(canvas, local_t, dur, cam, sprites, actors_map, scene, W, H, state):
    """Example Hero Gag 1 (Carcassonne style):
    Two words slide from opposite edges and slam together into one combined word.
    Configure via scene.custom_params = {"left": "CARCAS", "right": "SONNE", "at": 0.4, "dur": 0.9}."""
    params = scene.get("custom_params") or {}
    t0 = float(params.get("at", 0.3))
    move_dur = max(0.2, float(params.get("dur", 0.85)))
    if local_t < t0:
        return
    u = ease_in_out_cubic(c01((local_t - t0) / move_dur))
    left_txt = str(params.get("left", "CARCAS"))
    right_txt = str(params.get("right", "SONNE"))
    font_path = params.get("font") or "Inter-ExtraBold.ttf"
    px = max(32, int(round(H * float(params.get("size_frac", 0.068)))))
    f = get_font(font_path, px)
    lw = f.getlength(left_txt)
    rw = f.getlength(right_txt)
    total_w = lw + rw
    target_l = (W - total_w) * 0.5
    target_r = target_l + lw
    cur_l = lerp(-lw * 0.6, target_l, u)
    cur_r = lerp(W - rw * 0.4, target_r, u)
    cy = float(params.get("y", 0.36)) * H

    im = Image.new("RGBA", (W, int(px * 1.8)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im, "RGBA")
    sw = max(4, int(px * 0.14))
    d.text((cur_l, px * 0.25), left_txt, font=f, fill=WHITE_RGBA, stroke_width=sw, stroke_fill=INK_RGBA)
    d.text((cur_r, px * 0.25), right_txt, font=f, fill=WHITE_RGBA, stroke_width=sw, stroke_fill=INK_RGBA)
    blit(canvas, premult(np.array(im)), 0, cy - px * 0.9, alpha=1.0)


def crt_tv_collapse(canvas, local_t, dur, cam, sprites, actors_map, scene, W, H, state):
    """Example Hero Gag 2 (Burger King TV unplug style):
    Collapses a screen rectangle to a glowing white horizontal CRT line, then black.
    Configure via scene.custom_params = {"rect": [0.24, 0.24, 0.76, 0.44], "at": 1.2, "dur": 0.35}."""
    params = scene.get("custom_params") or {}
    t0 = float(params.get("at", 1.0))
    cdur = max(0.12, float(params.get("dur", 0.30)))
    if local_t < t0:
        return
    u = c01((local_t - t0) / cdur)
    rx0, ry0, rx1, ry1 = [float(v) for v in (params.get("rect") or [0.22, 0.24, 0.78, 0.44])]
    x0, y0, x1, y1 = int(rx0 * W), int(ry0 * H), int(rx1 * W), int(ry1 * H)
    canvas[y0:y1, x0:x1] = (14, 16, 20)
    if u < 0.88:
        cy = (y0 + y1) // 2
        half_h = max(1, int(round((y1 - y0) * 0.5 * (1.0 - ease_out_cubic(u)))))
        half_w = max(2, int(round((x1 - x0) * 0.5 * (1.0 - max(0.0, (u - 0.55) / 0.35)))))
        cx = (x0 + x1) // 2
        canvas[max(y0, cy - half_h):min(y1, cy + half_h + 1), max(x0, cx - half_w):min(x1, cx + half_w)] = (255, 255, 255)


def inflate_belly_transform(st, local_t, dur, actor_spec, scene, W, H, state):
    """Example Actor Transform Hook (Kim Jong Il fat ostrich style):
    Smoothly widens an actor's horizontal scale (sx) while keeping height anchored."""
    t0 = float(actor_spec.get("inflate_at", 0.2))
    idur = max(0.2, float(actor_spec.get("inflate_dur", 1.2)))
    max_sx = float(actor_spec.get("inflate_sx", 1.55))
    if local_t >= t0:
        u = ease_out_back(c01((local_t - t0) / idur), s=0.9)
        st["sx"] *= lerp(1.0, max_sx, u)
