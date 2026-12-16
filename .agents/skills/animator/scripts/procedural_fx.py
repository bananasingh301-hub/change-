#!/usr/bin/env python3
"""
procedural_fx.py - Real OpenCV + NumPy procedural physics, auto subject shallow-DoF blur,
directional ground shadows, grounded ribcage breathing (zero flag sway), compact outer-temple
sweat drops, cv2.remap living-background warps, smoke plumes, recoil blasts, split fracture,
and virtual handheld camera.
"""
import math
import cv2
import numpy as np
from PIL import Image, ImageDraw


def _c01(x: float) -> float:
    return 0.0 if x < 0.0 else (1.0 if x > 1.0 else x)


def _ease_out_cubic(u: float) -> float:
    u = _c01(u)
    return 1.0 - (1.0 - u) ** 3


def _alpha_blend_rgba(
    canvas_rgb: np.ndarray,
    overlay_rgba: np.ndarray,
    x0: int,
    y0: int,
    alpha_mul: float = 1.0,
    premultiplied: bool = False,
):
    """Composite overlay_rgba (straight or premultiplied) onto canvas_rgb in-place without dark halos."""
    if overlay_rgba is None or overlay_rgba.size == 0 or alpha_mul <= 1e-4:
        return
    ch, cw = canvas_rgb.shape[:2]
    oh, ow = overlay_rgba.shape[:2]
    sx0, sy0 = max(0, -x0), max(0, -y0)
    dx0, dy0 = max(0, x0), max(0, y0)
    sx1, sy1 = min(ow, cw - x0), min(oh, ch - y0)
    if sx1 <= sx0 or sy1 <= sy0:
        return
    patch = overlay_rgba[sy0:sy1, sx0:sx1]
    a = (patch[:, :, 3:4].astype(np.float32) / 255.0) * float(alpha_mul)
    dst = canvas_rgb[dy0:dy0 + (sy1 - sy0), dx0:dx0 + (sx1 - sx0)].astype(np.float32)
    src = patch[:, :, :3].astype(np.float32)
    if dst.shape[2] == 4:
        dst_a = dst[:, :, 3:4] / 255.0
        out_rgb = (src * float(alpha_mul) if premultiplied else src * a) + dst[:, :, :3] * (1.0 - a)
        out_a = (a + dst_a * (1.0 - a)) * 255.0
        out = np.concatenate([out_rgb, out_a], axis=-1)
    elif premultiplied:
        out = src * float(alpha_mul) + dst * (1.0 - a)
    else:
        out = src * a + dst * (1.0 - a)
    canvas_rgb[dy0:dy0 + (sy1 - sy0), dx0:dx0 + (sx1 - sx0)] = np.clip(out, 0, 255).astype(np.uint8)


def _additive_blend_rgb(canvas_rgb: np.ndarray, glow_rgb: np.ndarray, strength: float = 1.0):
    if strength <= 1e-4:
        return
    out = canvas_rgb.astype(np.float32) + glow_rgb.astype(np.float32) * float(strength)
    np.clip(out, 0, 255, out=out)
    canvas_rgb[:] = out.astype(np.uint8)


# =====================================================================
# 0. AUTO CHARACTER SHALLOW-DoF BLUR, GROUNDED BREATHING & SHADOWS
# =====================================================================
def apply_subject_dof_blur(plate_rgb: np.ndarray, scene: dict, active_actors: list[dict]) -> np.ndarray:
    """
    Auto Shallow Depth-of-Field Blur:
      - Character visible in frame -> subtle Gaussian blur (sigma=4.8px) so focus locks onto subject.
      - No character in frame (establishing, vehicle, machine, map) -> 100% sharp photorealistic DSLR.
    Override per scene via scene["plate_blur"]: "auto" | 0 | float sigma.
    """
    blur_cfg = scene.get("plate_blur", "auto")
    if blur_cfg == "auto":
        has_character = any(
            a.get("role") in ("character", "character_head")
            or (a.get("class") == "SPRITE_SHEET" and a.get("is_human", True))
            for a in (active_actors or [])
        )
        sigma = 4.8 if has_character else 0.0
    else:
        sigma = float(blur_cfg or 0.0)
    if sigma <= 0.1:
        return plate_rgb
    return cv2.GaussianBlur(plate_rgb, (0, 0), sigmaX=sigma, sigmaY=sigma)


def eval_grounded_breathing(t: float, phase: float = 0.0) -> tuple[float, float, float]:
    """
    Replaces flag-like body sway (pendulum tilt).
    Returns (angle_deg=0.0, scale_x, scale_y) pinned at feet: zero lateral wobble, subtle ribcage breath.
    """
    breath = math.sin(2.0 * math.pi * 0.28 * t + phase)
    return 0.0, 1.0 - 0.0020 * breath, 1.0 + 0.0055 * breath


def composite_directional_shadow(
    canvas_rgb: np.ndarray,
    sprite_rgba: np.ndarray,
    foot_x: int,
    foot_y: int,
    shadow_dir: tuple[float, float] = (0.85, 0.18),
    opacity: float = 0.34,
) -> np.ndarray:
    """Project grounded boot contact AO + directional key-light cast shadow onto canvas_rgb."""
    H, W = canvas_rgb.shape[:2]
    sh, sw = sprite_rgba.shape[:2]
    if sh < 2 or sw < 2:
        return canvas_rgb
    alpha = sprite_rgba[:, :, 3].astype(np.float32) / 255.0

    ao_mask = np.zeros((H, W), dtype=np.float32)
    cv2.ellipse(
        ao_mask,
        (int(foot_x), int(foot_y)),
        (max(10, int(sw * 0.24)), max(4, int(sh * 0.032))),
        0, 0, 360, 0.45, -1,
    )
    ao_mask = cv2.GaussianBlur(ao_mask, (0, 0), 5.0)

    cast_h = max(8, int(sh * 0.24))
    skew_x = int(sh * 0.45 * float(shadow_dir[0]))
    src_pts = np.float32([[0, 0], [sw, 0], [0, sh], [sw, sh]])
    dst_pts = np.float32([
        [foot_x - sw * 0.5 + skew_x, foot_y - cast_h * float(shadow_dir[1])],
        [foot_x + sw * 0.5 + skew_x, foot_y - cast_h * float(shadow_dir[1])],
        [foot_x - sw * 0.5, foot_y],
        [foot_x + sw * 0.5, foot_y],
    ])
    M = cv2.getPerspectiveTransform(src_pts, dst_pts)
    cast = cv2.warpPerspective(alpha, M, (W, H))
    cast = cv2.GaussianBlur(cast, (0, 0), 7.0) * float(opacity)

    if canvas_rgb.ndim < 3 or canvas_rgb.shape[2] != 3:
        return canvas_rgb
    total_shadow = np.clip(np.maximum(ao_mask, cast), 0.0, 0.55)[:, :, None]
    canvas_rgb[:] = np.clip(canvas_rgb.astype(np.float32) * (1.0 - total_shadow), 0, 255).astype(np.uint8)
    return canvas_rgb


def draw_compact_sweat_drops(canvas, fx, local_t, actors_map, sprites_meta, cam_layer, W, H, cam_layers=None):
    """Compact outer-temple teardrop sweat_drops (0.40x head height, strictly positive dx so eyes stay clear)."""
    from animlib import blit, eval_actor, premult, world_to_screen

    t0 = float(fx.get("start", 0.0))
    t1 = float(fx.get("end", t0 + 1.5))
    if not (t0 <= local_t <= t1):
        return
    tau = local_t - t0

    att = fx.get("attach_to") or ({"id": fx["target"]} if fx.get("target") else None)
    if isinstance(att, dict) and att.get("id") in actors_map:
        t_act = actors_map[att["id"]]
        st_t = eval_actor(t_act, local_t, actors_map, sprites_meta, H, W=W)
        eff_cam = cam_layer
        if cam_layers is not None:
            t_layer = st_t.get("cam_layer_override") or t_act.get("layer", 2)
            eff_cam = cam_layers[0] if t_layer == 1 else cam_layers[1]
        t_sname = st_t.get("sprite_override") or t_act.get("sprite") or ((t_act.get("poses") or [{}])[0].get("sprite"))
        t_meta = sprites_meta.get(t_sname, {}) if (sprites_meta and t_sname) else {}
        t_wh = float(t_act.get("world_h") or t_meta.get("world_h") or 0.16) * float(st_t.get("scale", 1.0))
        is_head = (t_act.get("role") == "character_head") or (
            float((t_act.get("anchor") or t_meta.get("anchor") or [0.5, 0.5])[1]) >= 0.78
        )
        if "offset" in att and att["offset"]:
            off = [float(att["offset"][0]), float(att["offset"][1])]
        elif is_head:
            off = [t_wh * 0.48, -(t_wh * 0.62)]
        else:
            off = [0.06, -0.08]
        cx, cy = world_to_screen(st_t["wx"] + off[0], st_t["wy"] + off[1], eff_cam, W, H)
        cy += float(st_t.get("yoff", 0.0))
        zoom_k = float(eff_cam[0])
        if "size_frac" in fx:
            size = max(36, int(round(H * float(fx["size_frac"]) * zoom_k)))
        elif is_head:
            size = max(36, int(round(t_wh * zoom_k * H * 0.40)))
        else:
            size = max(36, int(round(H * 0.08 * zoom_k)))
    else:
        cx, cy = world_to_screen(float(fx.get("wx", 0.5)), float(fx.get("wy", 0.4)), cam_layer, W, H)
        size = max(36, int(round(H * float(fx.get("size_frac", 0.08)))))

    im = Image.new("RGBA", (size * 2, size * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im, "RGBA")
    mid = size
    for dx, phase in ((0.06, 0.0), (0.28, 0.34), (0.44, 0.68)):
        u = (tau * 1.55 + phase) % 1.0
        px = mid + int(dx * size)
        py = mid - int(0.12 * size) + int(u * 0.48 * size)
        r = max(4, int(size * (0.13 + 0.02 * math.sin(u * math.pi))))
        a = int(240 * (1.0 - 0.35 * u))
        pts = [(px, py - int(r * 1.85))]
        for step in range(1, 13):
            ang = (step / 12.0) * math.pi
            pts.append((px + int(round(r * math.sin(ang))), py + int(round(r * 0.45 - r * 0.95 * math.cos(ang)))))
        for step in range(1, 12):
            ang = math.pi - (step / 12.0) * math.pi
            pts.append((px - int(round(r * math.sin(ang))), py + int(round(r * 0.45 - r * 0.95 * math.cos(ang)))))
        d.polygon(pts, fill=(95, 200, 255, a), outline=(18, 22, 28, a))
        hr = max(2, r // 3)
        d.ellipse([px - r // 2, py - hr // 2, px - r // 2 + hr, py + hr // 2 + 1], fill=(255, 255, 255, min(255, int(a * 0.85))))

    blit(canvas, premult(np.array(im)), cx - mid, cy - mid, alpha=1.0)


# =====================================================================
# 1. VIRTUAL HANDHELD CAMERA + SHOCKWAVE IMPACT SPIKES
# =====================================================================
def handheld_camera_offset(t: float, cfg: dict | None) -> tuple[float, float, float]:
    if not cfg:
        return 0.0, 0.0, 0.0
    sway = float(cfg.get("sway_norm", float(cfg.get("sway_px", 3.5)) / 1080.0))
    freq = float(cfg.get("freq", 0.9))
    dx = sway * (0.65 * math.sin(2.0 * math.pi * freq * t + 0.4) + 0.35 * math.sin(2.0 * math.pi * (freq * 1.73) * t + 1.9))
    dy = sway * (0.60 * math.cos(2.0 * math.pi * (freq * 0.82) * t + 0.8) + 0.40 * math.sin(2.0 * math.pi * (freq * 1.41) * t))
    dz = 0.0
    imp_amp = float(cfg.get("impact_amp", 0.016))
    for it in (cfg.get("impact_times") or []):
        dt = t - float(it)
        if 0.0 <= dt <= 0.45:
            env = math.exp(-dt * 9.5)
            dx += imp_amp * env * math.sin(2.0 * math.pi * 24.0 * dt)
            dy += imp_amp * 0.85 * env * math.cos(2.0 * math.pi * 21.0 * dt)
            dz += 0.045 * env
    return dx, dy, dz


# =====================================================================
# 2. LIVING BACKGROUND (cv2.remap SINUSOIDAL MESH WARP + MOTES)
# =====================================================================
def apply_living_mesh_warp(img: np.ndarray, t: float, cfg: dict | None) -> np.ndarray:
    """Sinusoidal cv2.remap warp for flags, banners, water ripples, and foliage (never human torsos)."""
    if not cfg:
        return img
    h, w = img.shape[:2]
    amp = float(cfg.get("amp_px", 4.5))
    freq = float(cfg.get("freq_hz", 1.5))
    wl = max(20.0, float(cfg.get("wavelength_px", 160.0)))
    axis = str(cfg.get("axis", "x")).lower()
    reg = cfg.get("region") or [0.0, 0.0, 1.0, 1.0]
    rx0, ry0 = max(0, int(w * float(reg[0]))), max(0, int(h * float(reg[1])))
    rx1, ry1 = min(w, int(w * float(reg[2]))), min(h, int(h * float(reg[3])))
    if rx1 - rx0 < 8 or ry1 - ry0 < 8:
        return img

    out = img.copy()
    sub = out[ry0:ry1, rx0:rx1]
    sh, sw = sub.shape[:2]
    yy, xx = np.mgrid[0:sh, 0:sw].astype(np.float32)
    fy = np.minimum(yy / max(1.0, sh * 0.15), (sh - 1 - yy) / max(1.0, sh * 0.15))
    fx = np.minimum(xx / max(1.0, sw * 0.15), (sw - 1 - xx) / max(1.0, sw * 0.15))
    mask = np.clip(np.minimum(fx, fy), 0.0, 1.0)
    phase = 2.0 * math.pi * freq * t

    if axis == "y":
        dy = amp * mask * np.sin((2.0 * math.pi * xx / wl) - phase)
        dx = (amp * 0.35) * mask * np.cos((2.0 * math.pi * yy / wl) - phase * 0.7)
    else:
        dx = amp * mask * np.sin((2.0 * math.pi * yy / wl) - phase)
        dy = (amp * 0.30) * mask * np.cos((2.0 * math.pi * xx / wl) - phase * 0.8)

    map_x = np.clip(xx + dx, 0, sw - 1)
    map_y = np.clip(yy + dy, 0, sh - 1)
    out[ry0:ry1, rx0:rx1] = cv2.remap(sub, map_x, map_y, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT101)
    return out


def draw_ambient_motes(canvas_rgb: np.ndarray, t: float, cfg: dict | None, seed: int = 1):
    if not cfg:
        return
    h, w = canvas_rgb.shape[:2]
    count = int(cfg.get("count", 28))
    color = tuple(int(c) for c in (cfg.get("color") or [245, 236, 210]))
    vx, vy = float(cfg.get("vx", 0.08)), float(cfg.get("vy", -0.02))
    alpha = float(cfg.get("alpha", 0.35))
    rng = np.random.default_rng(seed + 713)
    xs, ys = rng.uniform(0.0, 1.0, count), rng.uniform(0.0, 1.0, count)
    spds, rads, phases = rng.uniform(0.5, 1.6, count), rng.integers(2, 6, count), rng.uniform(0.0, 2.0 * math.pi, count)

    overlay = np.zeros_like(canvas_rgb, dtype=np.float32)
    for i in range(count):
        px = int(((xs[i] + vx * spds[i] * t + 0.015 * math.sin(1.7 * t + phases[i])) % 1.0) * w)
        py = int(((ys[i] + vy * spds[i] * t + 0.012 * math.cos(1.3 * t + phases[i])) % 1.0) * h)
        cv2.circle(overlay, (px, py), int(rads[i]), color, -1, lineType=cv2.LINE_AA)
    _additive_blend_rgb(canvas_rgb, cv2.GaussianBlur(overlay, (5, 5), 0), strength=alpha)


# =====================================================================
# 3. MULTI-OCTAVE PROCEDURAL NOISE SMOKE PLUME
# =====================================================================
def _value_noise_2d(h: int, w: int, scale: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    grid = rng.uniform(0.0, 1.0, (max(2, h // scale + 2), max(2, w // scale + 2))).astype(np.float32)
    return cv2.resize(grid, (w, h), interpolation=cv2.INTER_CUBIC)


def draw_procedural_smoke_plume(
    canvas_rgb: np.ndarray,
    fx: dict,
    local_t: float,
    W: int,
    H: int,
    seed: int = 1,
    screen_origin: tuple[float, float] | None = None,
):
    t0 = float(fx.get("start", 0.0))
    t1 = float(fx.get("end", t0 + 2.0))
    if not (t0 <= local_t <= t1):
        return
    tau = local_t - t0
    if screen_origin is not None:
        ox, oy = float(screen_origin[0]), float(screen_origin[1])
    elif isinstance(fx.get("pos"), (list, tuple)) and len(fx["pos"]) == 2:
        ox, oy = float(fx["pos"][0]) * W, float(fx["pos"][1]) * H
    else:
        ox, oy = float(fx.get("wx", 0.5)) * W, float(fx.get("wy", 0.5)) * H
    wind_x, rise_y = float(fx.get("wind_x", 0.12)) * W, float(fx.get("rise_y", -0.20)) * H
    puffs, life = int(fx.get("puffs", 8)), float(fx.get("puff_life", 1.2))
    raw_col = fx.get("color")
    if isinstance(raw_col, str) and raw_col.startswith("#") and len(raw_col) in (4, 7):
        h_c = raw_col.lstrip("#")
        if len(h_c) == 3:
            h_c = "".join(c * 2 for c in h_c)
        col = np.array([int(h_c[0:2], 16), int(h_c[2:4], 16), int(h_c[4:6], 16)], dtype=np.float32)
    else:
        col = np.array(raw_col or [220, 218, 212], dtype=np.float32)
    base_r = max(18, int(H * float(fx.get("size_frac", 0.045))))
    opacity = float(fx.get("opacity", 0.55))

    sz = 64
    fbm = 0.55 * _value_noise_2d(sz, sz, 16, seed + 11) + 0.30 * _value_noise_2d(sz, sz, 8, seed + 23) + 0.15 * _value_noise_2d(sz, sz, 4, seed + 37)
    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32)
    radial = np.clip(1.0 - np.hypot((xx - sz / 2.0) / (sz / 2.0), (yy - sz / 2.0) / (sz / 2.0)) ** 1.6, 0.0, 1.0)
    wispy = np.clip((fbm * 1.35 - 0.15) * radial, 0.0, 1.0)

    for i in range(puffs):
        if tau < (i * 0.06):
            continue
        u = ((tau + i * (life / max(1, puffs))) % life) / max(1e-4, life)
        cx = ox + wind_x * (u ** 1.2) + math.sin(u * 5.0 + i) * 14.0
        cy = oy + rise_y * u
        r = int(base_r * (0.55 + 1.45 * u))
        if r < 4:
            continue
        a_u = opacity * math.sin(math.pi * _c01(u)) * (1.0 - 0.35 * u)
        patch_a = cv2.resize(wispy, (r * 2, r * 2), interpolation=cv2.INTER_LINEAR)
        rgba = np.zeros((r * 2, r * 2, 4), dtype=np.uint8)
        rgba[:, :, 0], rgba[:, :, 1], rgba[:, :, 2] = int(col[0]), int(col[1]), int(col[2])
        rgba[:, :, 3] = np.clip(patch_a * 255.0 * a_u, 0, 255).astype(np.uint8)
        _alpha_blend_rgba(canvas_rgb, rgba, int(cx - r), int(cy - r), 1.0, premultiplied=False)


# =====================================================================
# 4. DAMPED-SPRING RECOIL BLAST + BALLISTIC SPARKS + RIM LIGHT
# =====================================================================
def draw_recoil_blast(canvas_rgb: np.ndarray, fx: dict, local_t: float, W: int, H: int, seed: int = 1):
    t0 = float(fx.get("at", fx.get("start", 0.0)))
    dur = float(fx.get("dur", 0.75))
    dt = local_t - t0
    if not (0.0 <= dt <= dur):
        return
    u = _c01(dt / max(1e-4, dur))
    cx, cy = int(float(fx.get("wx", 0.5)) * W), int(float(fx.get("wy", 0.5)) * H)
    core_col = tuple(int(c) for c in (fx.get("color") or [255, 195, 90]))
    scale = float(fx.get("scale", 1.0))

    if dt < 0.16:
        flash_k = (1.0 - dt / 0.16) ** 2 * float(fx.get("rim_strength", 0.28))
        yy, xx = np.mgrid[0:H:4, 0:W:4].astype(np.float32)
        d = np.hypot((xx * 4.0 - cx) / max(W, 1), (yy * 4.0 - cy) / max(H, 1))
        rim_full = cv2.resize(np.clip(1.0 - d * 1.4, 0.0, 1.0) * flash_k, (W, H), interpolation=cv2.INTER_LINEAR)[:, :, None]
        canvas_rgb[:] = np.clip(canvas_rgb.astype(np.float32) + np.array([255.0, 165.0, 75.0], dtype=np.float32).reshape(1, 1, 3) * rim_full, 0, 255).astype(np.uint8)

    if dt < 0.24:
        ck = (1.0 - dt / 0.24) ** 1.5
        glow = np.zeros_like(canvas_rgb, dtype=np.float32)
        r_core = int(max(12, 85 * scale * (0.4 + 0.9 * (dt / 0.24))))
        cv2.circle(glow, (cx, cy), r_core, core_col, -1, lineType=cv2.LINE_AA)
        cv2.circle(glow, (cx, cy), int(r_core * 0.55), (255, 252, 240), -1, lineType=cv2.LINE_AA)
        _additive_blend_rgb(canvas_rgb, cv2.GaussianBlur(glow, (31, 31), 0), strength=0.95 * ck)

    ring_r = int(max(10, (40 + 360 * _ease_out_cubic(u)) * scale))
    ring_a = (1.0 - u) ** 1.8 * 0.75
    if ring_a > 0.02:
        rl = np.zeros_like(canvas_rgb, dtype=np.float32)
        cv2.circle(rl, (cx, cy), ring_r, (255, 235, 190), max(2, int(10 * (1.0 - u))), lineType=cv2.LINE_AA)
        _additive_blend_rgb(canvas_rgb, cv2.GaussianBlur(rl, (9, 9), 0), strength=ring_a)

    n_sparks = int(fx.get("sparks", 24))
    rng = np.random.default_rng(seed + int(t0 * 1000))
    angles, speeds = rng.uniform(0.0, 2.0 * math.pi, n_sparks), rng.uniform(220.0, 920.0, n_sparks) * scale
    drag, grav = 2.6, 980.0 * scale
    sl = np.zeros_like(canvas_rgb, dtype=np.float32)
    exp_d = (1.0 - math.exp(-drag * dt)) / drag
    dt_p = max(0.0, dt - 0.025)
    exp_p = (1.0 - math.exp(-drag * dt_p)) / drag
    for i in range(n_sparks):
        vx0, vy0 = math.cos(angles[i]) * speeds[i], math.sin(angles[i]) * speeds[i] - 180.0 * scale
        cv2.line(sl, (int(cx + vx0 * exp_p), int(cy + vy0 * exp_p + 0.5 * grav * dt_p * dt_p)),
                 (int(cx + vx0 * exp_d), int(cy + vy0 * exp_d + 0.5 * grav * dt * dt)), (255, 220, 120), 3, lineType=cv2.LINE_AA)
    _additive_blend_rgb(canvas_rgb, sl, strength=(1.0 - u) ** 1.3)

    draw_procedural_smoke_plume(
        canvas_rgb,
        {"wx": cx / float(W), "wy": cy / float(H), "start": t0, "end": t0 + dur,
         "wind_x": float(fx.get("wind_x", 0.08)), "rise_y": -0.14, "puffs": 5, "puff_life": dur,
         "size_frac": 0.055 * scale, "opacity": 0.45 * (1.0 - u * 0.6)},
        local_t, W, H, seed=seed + 91,
    )


# =====================================================================
# 5. TRUE SPLIT / FRACTURE SPRITE ANIMATION
# =====================================================================
def draw_split_fracture(canvas_rgb: np.ndarray, sprite_rgba: np.ndarray, fx: dict, local_t: float, W: int, H: int, seed: int = 1):
    """Splits a premultiplied sprite cleanly along a jagged seam into left & right halves."""
    t0 = float(fx.get("start", 0.0))
    t1 = float(fx.get("end", t0 + 1.5))
    if not (t0 <= local_t <= t1):
        return
    u = _ease_out_cubic((local_t - t0) / max(1e-4, t1 - t0))
    cx, cy = int(float(fx.get("wx", 0.5)) * W), int(float(fx.get("wy", 0.48)) * H)
    th = max(32, int(H * float(fx.get("world_h", 0.38))))
    sh, sw = sprite_rgba.shape[:2]
    tw = max(32, int(round(th * (sw / max(1.0, float(sh))))))
    spr = cv2.resize(sprite_rgba, (tw, th), interpolation=cv2.INTER_AREA)

    ys = np.arange(th)
    seam_x = (tw // 2) + (np.sin(ys * 0.055) * tw * 0.045 + np.sin(ys * 0.19) * tw * 0.018).astype(np.int32)
    mask_l = np.broadcast_to(np.arange(tw)[None, :], (th, tw)) <= seam_x[:, None]
    left_half, right_half = spr.copy(), spr.copy()
    left_half[~mask_l] = 0
    right_half[mask_l] = 0

    sep_px = int(float(fx.get("sep_px", tw * 0.24)) * u)
    tilt_deg = float(fx.get("tilt_deg", 8.0)) * u

    def _rot(im, deg):
        return cv2.warpAffine(im, cv2.getRotationMatrix2D((tw / 2.0, th / 2.0), deg, 1.0), (tw, th), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))

    if u > 0.03:
        glow = np.zeros_like(canvas_rgb, dtype=np.float32)
        g_col = tuple(int(c) for c in (fx.get("glow_color") or [255, 130, 45]))
        cv2.ellipse(glow, (cx, cy), (max(6, sep_px), int(th * 0.42)), 0, 0, 360, g_col, -1, lineType=cv2.LINE_AA)
        _additive_blend_rgb(canvas_rgb, cv2.GaussianBlur(glow, (41, 41), 0), strength=0.65 * math.sin(math.pi * min(1.0, u * 1.1)))

    _alpha_blend_rgba(canvas_rgb, _rot(left_half, tilt_deg), cx - tw // 2 - sep_px, cy - th // 2, 1.0, premultiplied=True)
    _alpha_blend_rgba(canvas_rgb, _rot(right_half, -tilt_deg), cx - tw // 2 + sep_px, cy - th // 2, 1.0, premultiplied=True)


# =====================================================================
# 6. GROUNDED STANDING & HIP-PIVOT SEALED FRONTAL RUN RIG
# =====================================================================
def render_articulated_fullbody(
    canvas_rgb: np.ndarray,
    body_rgba: np.ndarray,
    t: float,
    cx: int,
    cy_feet: int,
    target_h: int,
    mode: str = "standing_alive",
    stride_hz: float = 2.6,
    hip_frac: float = 0.56,
    flip: bool = False,
    draw_shadow: bool = True,
) -> tuple[int, int, int, int]:
    """
    Renders a grounded premultiplied full-body character and returns its rendered screen rect (x0, y0, w, h)
    so Layer 2 heads weld directly onto the exact live collar pixel.
    - standing_alive: ZERO flag sway (grounded ribcage breathing only + directional shadow).
    - frontal_run: hip-pivot sealed legs (strictly for symmetric front-facing poses; use SPRITE_SHEET for side walks).
    """
    sh, sw = body_rgba.shape[:2]
    tw = max(16, int(round(target_h * (sw / max(1.0, float(sh))))))
    spr = cv2.resize(body_rgba, (tw, max(16, target_h)), interpolation=cv2.INTER_AREA)
    if flip:
        spr = cv2.flip(spr, 1)
    h, w = spr.shape[:2]

    if draw_shadow:
        composite_directional_shadow(canvas_rgb, spr, cx, cy_feet)

    if mode == "standing_alive":
        _, sx, sy = eval_grounded_breathing(t)
        nw, nh = max(8, int(round(w * sx))), max(8, int(round(h * sy)))
        breathed = cv2.resize(spr, (nw, nh), interpolation=cv2.INTER_LINEAR)
        x0, y0 = cx - nw // 2, cy_feet - nh
        _alpha_blend_rgba(canvas_rgb, breathed, x0, y0, 1.0, premultiplied=True)
        return (x0, y0, nw, nh)

    hip_y = int(h * _c01(hip_frac))
    overlap = max(10, int(h * 0.09))
    feather = max(6, int(h * 0.035))
    mid_x = w // 2
    yy = np.arange(h, dtype=np.float32)[:, None]
    upper_w = np.clip((hip_y + overlap + feather - yy) / max(1.0, float(feather)), 0.0, 1.0)
    lower_w = np.clip((yy - (hip_y - overlap)) / max(1.0, float(feather)), 0.0, 1.0)

    # Scale all 4 premultiplied channels by the feather weight so RGB stays premultiplied
    upper = np.clip(spr.astype(np.float32) * upper_w[:, :, None], 0, 255).astype(np.uint8)
    left_leg = np.clip(spr.astype(np.float32) * lower_w[:, :, None], 0, 255).astype(np.uint8)
    left_leg[:, mid_x + 4:] = 0
    right_leg = np.clip(spr.astype(np.float32) * lower_w[:, :, None], 0, 255).astype(np.uint8)
    right_leg[:, :max(0, mid_x - 4)] = 0

    phase = 2.0 * math.pi * stride_hz * t
    l_drive = math.sin(phase)
    r_drive = -l_drive
    bounce_y = int(round(-abs(math.sin(phase)) * h * 0.028))
    hip_screen_y = cy_feet - h + hip_y + bounce_y

    def _draw_leg(leg_im, drive):
        sy_l = 1.0 - 0.18 * max(0.0, drive)
        sx_l = 1.0 + 0.05 * drive
        lh_new, lw_new = max(8, int(round(h * sy_l))), max(8, int(round(w * sx_l)))
        resized = cv2.resize(leg_im, (lw_new, lh_new), interpolation=cv2.INTER_LINEAR)
        resized[:, :, :3] = np.clip(resized[:, :, :3].astype(np.float32) * (1.0 + 0.07 * drive), 0, 255).astype(np.uint8)
        _alpha_blend_rgba(canvas_rgb, resized, cx - lw_new // 2, hip_screen_y - int(round(hip_y * sy_l)), 1.0, premultiplied=True)

    if l_drive < r_drive:
        _draw_leg(left_leg, l_drive)
        _draw_leg(right_leg, r_drive)
    else:
        _draw_leg(right_leg, r_drive)
        _draw_leg(left_leg, l_drive)

    x0, y0 = cx - w // 2, cy_feet - h + bounce_y
    _alpha_blend_rgba(canvas_rgb, upper, x0, y0, 1.0, premultiplied=True)
    return (x0, y0, w, h)
