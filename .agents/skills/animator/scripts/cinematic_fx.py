"""cinematic_fx.py - High-impact diegetic VFX & transitions for Mixed-Media Photorealistic DSLR videos.

Provides:
  - draw_pointer_label : Crisp white curved pointer arrow + bold label pointing at a world item
  - draw_spinning_clock: Translucent analog clock face with spinning hands for passing hours/days
  - draw_target_reticle: Red sniper/target lock-on crosshair + cached scope vignette
  - draw_fire_aura     : Procedural flame/ember or radioactive green aura glow
  - tr_smoke_wipe      : Volumetric billowing smoke-cloud wipe transition between scenes
"""
import math
import cv2
import numpy as np
from PIL import Image, ImageDraw

from animlib import (
    blit,
    c01,
    ease_in_out_cubic,
    ease_out_back,
    ease_out_cubic,
    eval_actor,
    hex2rgb,
    render_text,
    world_to_screen,
)

_GRID_CACHE: dict[tuple[int, int], tuple[np.ndarray, np.ndarray]] = {}


def _get_coord_grid(H: int, W: int) -> tuple[np.ndarray, np.ndarray]:
    key = (H, W)
    if key not in _GRID_CACHE:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        _GRID_CACHE[key] = (xx, yy)
    return _GRID_CACHE[key]


def _quad_bez(p0, ctrl, p1, u):
    q = 1.0 - u
    return (
        q * q * p0[0] + 2.0 * q * u * ctrl[0] + u * u * p1[0],
        q * q * p0[1] + 2.0 * q * u * ctrl[1] + u * u * p1[1],
    )


def draw_pointer_label(canvas, spec, local_t, font_path, W, H):
    """Crisp white curved pointer arrow + bold outlined label pointing at a world/screen item."""
    t0 = float(spec.get("start", 0.0))
    t1 = float(spec.get("end", t0 + 1.8))
    if not (t0 <= local_t <= t1):
        return
    tau = local_t - t0
    draw_u = ease_out_cubic(c01(tau / max(0.08, float(spec.get("draw_dur", 0.24)))))
    pop_s = 0.85 + 0.15 * ease_out_back(c01(tau / 0.16))
    fade = c01((t1 - local_t) / 0.14) if (t1 - local_t) < 0.14 else 1.0

    lpos = spec.get("label_pos") or [0.28, 0.30]
    tpos = spec.get("target_pos") or [0.55, 0.45]
    p0 = (float(lpos[0]) * W, float(lpos[1]) * H)
    p1 = (float(tpos[0]) * W, float(tpos[1]) * H)

    mx, my = (p0[0] + p1[0]) * 0.5, (p0[1] + p1[1]) * 0.5
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    bend = float(spec.get("curve", 0.28))
    ctrl = (mx - dy * bend, my + dx * bend)

    col = hex2rgb(spec.get("color", "#FFFFFF"))
    thick = max(3, int(round(H * 0.0045)))
    steps = max(8, int(round(24 * draw_u)))
    pts = [_quad_bez(p0, ctrl, p1, (i / 24.0)) for i in range(steps + 1)]

    if len(pts) >= 2:
        overlay = canvas.copy()
        arr_pts = np.array([[int(round(x)), int(round(y))] for x, y in pts], dtype=np.int32)
        cv2.polylines(overlay, [arr_pts], False, (16, 16, 16), thick + 4, cv2.LINE_AA)
        cv2.polylines(overlay, [arr_pts], False, col, thick, cv2.LINE_AA)

        if draw_u >= 0.72:
            tip = pts[-1]
            prev = pts[-2]
            ang = math.atan2(tip[1] - prev[1], tip[0] - prev[0])
            head_len = max(12.0, H * 0.016)
            for sgn in (-1.0, 1.0):
                a_wing = ang + math.pi + sgn * 0.52
                wx = int(round(tip[0] + math.cos(a_wing) * head_len))
                wy = int(round(tip[1] + math.sin(a_wing) * head_len))
                cv2.line(overlay, (int(round(tip[0])), int(round(tip[1]))), (wx, wy), (16, 16, 16), thick + 4, cv2.LINE_AA)
                cv2.line(overlay, (int(round(tip[0])), int(round(tip[1]))), (wx, wy), col, thick, cv2.LINE_AA)
        cv2.addWeighted(overlay, fade, canvas, 1.0 - fade, 0.0, dst=canvas)

    label = str(spec.get("text") or "").strip()
    if label:
        px_sz = max(16, int(round(H * float(spec.get("size_frac", 0.032)) * pop_s)))
        txt_pm = render_text(
            label.upper(),
            font_path,
            px_sz,
            color=spec.get("color", "#FFFFFF"),
            stroke_fill=(16, 16, 16, 255),
            stroke_width=max(3, int(px_sz * 0.15)),
        )
        th, tw = txt_pm.shape[:2]
        blit(canvas, txt_pm, p0[0] - tw * 0.5, p0[1] - th * 0.85, alpha=fade)


def draw_spinning_clock(canvas, spec, local_t, W, H):
    """Translucent analog clock overlay with spinning hour/minute hands for time-skip beats."""
    t0 = float(spec.get("start", 0.0))
    t1 = float(spec.get("end", t0 + 2.0))
    if not (t0 <= local_t <= t1):
        return
    tau = local_t - t0
    fade_in = c01(tau / 0.20)
    fade_out = c01((t1 - local_t) / 0.20) if (t1 - local_t) < 0.20 else 1.0
    alpha = float(spec.get("alpha", 0.58)) * min(fade_in, fade_out)
    if alpha <= 0.01:
        return

    pos = spec.get("pos") or [0.5, 0.24]
    cx, cy = int(round(float(pos[0]) * W)), int(round(float(pos[1]) * H))
    r = max(36, int(round(min(W, H) * float(spec.get("radius_frac", 0.16)))))

    pad = 12
    sz = (r + pad) * 2
    img = Image.new("RGBA", (sz, sz), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    c0 = r + pad
    rim_col = hex2rgb(spec.get("color", "#F4EFE6"))

    d.ellipse([c0 - r, c0 - r, c0 + r, c0 + r], fill=(20, 24, 32, 115), outline=rim_col + (235,), width=max(4, r // 18))
    for h_i in range(12):
        ang = math.radians(h_i * 30.0 - 90.0)
        r_in = r * (0.76 if h_i % 3 == 0 else 0.84)
        r_out = r * 0.92
        d.line(
            [(c0 + math.cos(ang) * r_in, c0 + math.sin(ang) * r_in),
             (c0 + math.cos(ang) * r_out, c0 + math.sin(ang) * r_out)],
            fill=rim_col + (230,),
            width=max(3, r // 24) if h_i % 3 == 0 else max(2, r // 36),
        )

    speed_rps = float(spec.get("speed_rps", 1.8))
    min_ang = math.radians(tau * 360.0 * speed_rps - 90.0)
    hr_ang = math.radians(tau * 360.0 * (speed_rps / 6.0) - 90.0)
    d.line([(c0, c0), (c0 + math.cos(hr_ang) * r * 0.52, c0 + math.sin(hr_ang) * r * 0.52)], fill=rim_col + (255,), width=max(4, r // 16))
    d.line([(c0, c0), (c0 + math.cos(min_ang) * r * 0.76, c0 + math.sin(min_ang) * r * 0.76)], fill=(255, 209, 102, 255), width=max(3, r // 22))
    d.ellipse([c0 - 6, c0 - 6, c0 + 6, c0 + 6], fill=(255, 209, 102, 255))

    arr = np.array(img)
    out = arr.astype(np.float32)
    out[..., :3] *= out[..., 3:4] / 255.0
    blit(canvas, out.astype(np.uint8), cx - c0, cy - c0, alpha=alpha)


def draw_target_reticle(canvas, spec, local_t, actors_map, sprites_meta, cam_layer, W, H):
    """Red sniper/target lock-on crosshair + cached scope vignette (tracks optional actor_id)."""
    t0 = float(spec.get("start", 0.0))
    t1 = float(spec.get("end", t0 + 1.5))
    if not (t0 <= local_t <= t1):
        return
    tau = local_t - t0
    lock_u = ease_out_back(c01(tau / 0.22))
    fade = c01((t1 - local_t) / 0.12) if (t1 - local_t) < 0.12 else 1.0

    aid = (
        spec.get("actor_id")
        or spec.get("target")
        or (spec.get("attach_to", {}).get("id") if isinstance(spec.get("attach_to"), dict) else None)
    )
    if aid and aid in actors_map:
        a = actors_map[aid]
        st = eval_actor(a, local_t, actors_map, sprites_meta, H, W=W)
        tx, ty = world_to_screen(st["wx"], st["wy"], cam_layer, W, H)
        sp_m = sprites_meta.get(st.get("sprite_override") or a.get("sprite") or "", {})
        wh = float(a.get("world_h") or sp_m.get("world_h") or 0.25) * float(st.get("scale", 1.0)) * cam_layer[0] * H
        ty -= wh * 0.55
    else:
        pos = spec.get("pos") or [0.5, 0.45]
        tx, ty = float(pos[0]) * W, float(pos[1]) * H

    drift = max(0.0, 1.0 - tau / 0.45)
    tx += math.sin(tau * 19.0) * 14.0 * drift
    ty += math.cos(tau * 15.0) * 10.0 * drift

    r_base = max(42, int(round(min(W, H) * float(spec.get("radius_frac", 0.14)))))
    r = max(20, int(round(r_base * (1.35 - 0.35 * lock_u))))
    col = hex2rgb(spec.get("color", "#E53935"))
    cx, cy = int(round(tx)), int(round(ty))

    if spec.get("scope_vignette", True):
        xx, yy = _get_coord_grid(H, W)
        dist = np.hypot(xx - cx, yy - cy) / max(float(min(W, H)) * 0.55, 1.0)
        vig = np.clip(1.0 - 0.38 * fade * np.clip(dist - 0.55, 0.0, 1.0) ** 1.5, 0.48, 1.0)[..., None]
        canvas[:] = np.clip(canvas.astype(np.float32) * vig, 0, 255).astype(np.uint8)

    overlay = canvas.copy()
    thick = max(2, int(round(min(W, H) * 0.004)))
    cv2.circle(overlay, (cx, cy), r, col, thick, cv2.LINE_AA)
    cv2.circle(overlay, (cx, cy), max(6, int(r * 0.45)), col, max(1, thick - 1), cv2.LINE_AA)
    cv2.circle(overlay, (cx, cy), max(3, thick + 1), col, -1, cv2.LINE_AA)

    gap = max(8, int(r * 0.22))
    ext = int(r * 1.45)
    cv2.line(overlay, (cx - ext, cy), (cx - gap, cy), col, thick, cv2.LINE_AA)
    cv2.line(overlay, (cx + gap, cy), (cx + ext, cy), col, thick, cv2.LINE_AA)
    cv2.line(overlay, (cx, cy - ext), (cx, cy - gap), col, thick, cv2.LINE_AA)
    cv2.line(overlay, (cx, cy + gap), (cx, cy + ext), col, thick, cv2.LINE_AA)
    cv2.addWeighted(overlay, fade * 0.90, canvas, 1.0 - fade * 0.90, 0.0, dst=canvas)


def draw_fire_aura(canvas, spec, local_t, W, H, seed=1):
    """Animated procedural fire/ember or green radioactive aura glow."""
    t0 = float(spec.get("start", 0.0))
    t1 = float(spec.get("end", t0 + 2.0))
    if not (t0 <= local_t <= t1):
        return
    style = str(spec.get("style", "fire")).lower()
    intensity = float(spec.get("intensity", 0.55))
    fade = min(c01((local_t - t0) / 0.18), c01((t1 - local_t) / 0.18))
    alpha = intensity * fade
    if alpha <= 0.01:
        return

    rng = np.random.default_rng(seed)
    flicker = 0.88 + 0.12 * math.sin(local_t * 21.0 + seed)
    glow = np.zeros((H, W, 3), dtype=np.float32)

    if style == "radiation":
        pos = spec.get("pos") or [0.5, 0.65]
        cx, cy = int(round(float(pos[0]) * W)), int(round(float(pos[1]) * H))
        r = max(40, int(round(min(W, H) * float(spec.get("radius_frac", 0.34)))))
        cv2.circle(glow, (cx, cy), r, (40.0, 255.0, 80.0), -1)
        cv2.circle(glow, (cx, cy), int(r * 0.55), (160.0, 255.0, 120.0), -1)
        k = max(31, (int(r * 0.75) | 1))
        glow = cv2.GaussianBlur(glow, (min(k, 151), min(k, 151)), 0)
    else:
        band_h = max(40, int(round(H * float(spec.get("height_frac", 0.28)))))
        n_tongues = 14
        for i in range(n_tongues):
            fx = int((i + 0.5) / n_tongues * W + math.sin(local_t * 6.5 + i * 1.7) * (W * 0.03))
            fh = int(band_h * (0.55 + 0.45 * abs(math.sin(local_t * 9.0 + i * 2.1 + seed))))
            fw = max(18, int(W / (n_tongues * 0.75)))
            cv2.ellipse(glow, (fx, H - fh // 4), (fw, fh), 0, 0, 360, (255.0, 110.0, 20.0), -1)
            cv2.ellipse(glow, (fx, H), (int(fw * 0.65), int(fh * 0.6)), 0, 0, 360, (255.0, 220.0, 70.0), -1)
        for i in range(18):
            ex = int((rng.random() * W + math.sin(local_t * 4.0 + i) * 24.0) % W)
            ey = int(H - ((local_t * 190.0 + rng.random() * H * 0.55) % (H * 0.55)))
            cv2.circle(glow, (ex, ey), max(2, int(W * 0.004)), (255.0, 235.0, 120.0), -1)
        glow = cv2.GaussianBlur(glow, (45, 45), 0)

    dst = canvas.astype(np.float32)
    blended = np.clip(dst + glow * (alpha * flicker), 0, 255)
    canvas[:] = blended.astype(np.uint8)


def tr_smoke_wipe(a, b, u):
    """Volumetric billowing smoke/explosion cloud wipe transition between scenes A and B."""
    H, W = a.shape[:2]
    u = c01(u)
    e = ease_in_out_cubic(u)
    xs = np.arange(W, dtype=np.float32)[None, :]
    ys = np.arange(H, dtype=np.float32)[:, None]

    wave = (
        np.sin(ys * 0.018 + 0.5) * (W * 0.07)
        + np.cos(ys * 0.041 + 1.9) * (W * 0.04)
        + np.sin(ys * 0.085) * (W * 0.02)
    )
    front_x = e * (W * 1.35) - (W * 0.175) + wave
    blend_w = max(24.0, W * 0.16)
    mask_b = np.clip((front_x - xs) / blend_w + 0.5, 0.0, 1.0)[..., None]

    out = a.astype(np.float32) * (1.0 - mask_b) + b.astype(np.float32) * mask_b

    seam_dist = np.abs(xs - front_x) / max(W * 0.18, 1.0)
    puff = np.exp(-seam_dist * seam_dist * 1.8) * math.sin(math.pi * u)
    puff_3 = np.clip(puff * 0.92, 0.0, 0.92)[..., None]
    smoke_col = np.array([218.0, 214.0, 208.0], dtype=np.float32)[None, None, :]
    out = out * (1.0 - puff_3) + smoke_col * puff_3
    return np.clip(out, 0, 255).astype(np.uint8)
