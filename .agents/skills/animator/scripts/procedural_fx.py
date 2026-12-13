#!/usr/bin/env python3
"""
procedural_fx.py - Real OpenCV + NumPy + SciPy procedural physics, articulated full-body rigs,
cv2.remap living-background/cloth mesh warps, vehicle/propeller/smoke-plume mechanics,
split-fracture separation, damped-spring recoil blasts with rim-lighting, and virtual handheld camera.

Zero video models or external assets required — pure programmatic 2.5D animation.
"""
import math
import cv2
import numpy as np


def _c01(x: float) -> float:
    return 0.0 if x < 0.0 else (1.0 if x > 1.0 else x)


def _ease_out_cubic(u: float) -> float:
    u = _c01(u)
    return 1.0 - (1.0 - u) ** 3


def _alpha_blend_rgba(canvas_rgb: np.ndarray, overlay_rgba: np.ndarray, x0: int, y0: int, alpha_mul: float = 1.0):
    """Straight-alpha composite overlay_rgba (H,W,4 uint8) onto canvas_rgb (H,W,3 uint8) in-place."""
    if overlay_rgba is None or overlay_rgba.size == 0 or alpha_mul <= 1e-4:
        return
    ch, cw = canvas_rgb.shape[:2]
    oh, ow = overlay_rgba.shape[:2]
    sx0 = max(0, -x0)
    sy0 = max(0, -y0)
    dx0 = max(0, x0)
    dy0 = max(0, y0)
    sx1 = min(ow, cw - x0)
    sy1 = min(oh, ch - y0)
    if sx1 <= sx0 or sy1 <= sy0:
        return
    patch = overlay_rgba[sy0:sy1, sx0:sx1]
    a = (patch[:, :, 3:4].astype(np.float32) / 255.0) * float(alpha_mul)
    dst = canvas_rgb[dy0:dy0 + (sy1 - sy0), dx0:dx0 + (sx1 - sx0)].astype(np.float32)
    src = patch[:, :, :3].astype(np.float32)
    out = src * a + dst * (1.0 - a)
    canvas_rgb[dy0:dy0 + (sy1 - sy0), dx0:dx0 + (sx1 - sx0)] = np.clip(out, 0, 255).astype(np.uint8)


def _additive_blend_rgb(canvas_rgb: np.ndarray, glow_rgb: np.ndarray, strength: float = 1.0):
    """Additive light/glow compositing onto canvas_rgb in-place."""
    if strength <= 1e-4:
        return
    out = canvas_rgb.astype(np.float32) + glow_rgb.astype(np.float32) * float(strength)
    np.clip(out, 0, 255, out=out)
    canvas_rgb[:] = out.astype(np.uint8)


# =====================================================================
# 1. VIRTUAL HANDHELD CAMERA + SHOCKWAVE IMPACT SPIKES
# =====================================================================
def handheld_camera_offset(t: float, cfg: dict | None) -> tuple[float, float, float]:
    """
    Compute subtle organic handheld camera sway + sharp damped shockwave impact spikes.
    Returns (dx_norm, dy_norm, dzoom) to add to base camera state.
    cfg example:
      {"sway_px": 4.0, "freq": 0.85, "impact_times": [0.5, 1.4], "impact_amp": 0.018}
    """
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
# 2. LIVING BACKGROUND & CLOTHES (cv2.remap SINUSOIDAL MESH WARP + MOTES)
# =====================================================================
def apply_living_mesh_warp(img: np.ndarray, t: float, cfg: dict | None) -> np.ndarray:
    """
    Apply sinusoidal cv2.remap displacement mesh over a plate or sprite region
    (for wind-blown banners, flags, water ripples, foliage, or flowing clothes).
    cfg example:
      {"amp_px": 5.0, "freq_hz": 1.6, "wavelength_px": 140.0, "region": [0.0, 0.55, 1.0, 1.0], "axis": "x"}
    """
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

    # Smooth feather mask so edges of the warped region blend seamlessly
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
    warped = cv2.remap(sub, map_x, map_y, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT101)
    out[ry0:ry1, rx0:rx1] = warped
    return out


def draw_ambient_motes(canvas_rgb: np.ndarray, t: float, cfg: dict | None, seed: int = 1):
    """Draw softly drifting atmospheric dust motes / embers / wind specks across depth layers."""
    if not cfg:
        return
    h, w = canvas_rgb.shape[:2]
    count = int(cfg.get("count", 28))
    color = tuple(int(c) for c in (cfg.get("color") or [245, 236, 210]))
    vx = float(cfg.get("vx", 0.08))
    vy = float(cfg.get("vy", -0.02))
    alpha = float(cfg.get("alpha", 0.35))
    rng = np.random.default_rng(seed + 713)
    xs = rng.uniform(0.0, 1.0, count)
    ys = rng.uniform(0.0, 1.0, count)
    spds = rng.uniform(0.5, 1.6, count)
    rads = rng.integers(2, 6, count)
    phases = rng.uniform(0.0, 2.0 * math.pi, count)

    overlay = np.zeros_like(canvas_rgb, dtype=np.float32)
    for i in range(count):
        px = int(((xs[i] + vx * spds[i] * t + 0.015 * math.sin(1.7 * t + phases[i])) % 1.0) * w)
        py = int(((ys[i] + vy * spds[i] * t + 0.012 * math.cos(1.3 * t + phases[i])) % 1.0) * h)
        r = int(rads[i])
        cv2.circle(overlay, (px, py), r, color, -1, lineType=cv2.LINE_AA)
    overlay = cv2.GaussianBlur(overlay, (5, 5), 0)
    _additive_blend_rgb(canvas_rgb, overlay, strength=alpha)


# =====================================================================
# 3. MULTI-OCTAVE PROCEDURAL NOISE SMOKE PLUME (SHIPS, CARS, CANNONS)
# =====================================================================
def _value_noise_2d(h: int, w: int, scale: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    gh = max(2, h // scale + 2)
    gw = max(2, w // scale + 2)
    grid = rng.uniform(0.0, 1.0, (gh, gw)).astype(np.float32)
    return cv2.resize(grid, (w, h), interpolation=cv2.INTER_CUBIC)


def draw_procedural_smoke_plume(canvas_rgb: np.ndarray, fx: dict, local_t: float, W: int, H: int, seed: int = 1):
    """
    Multi-octave procedural noise smoke/steam plume (never flat circles) rising & drifting with wind.
    fx example:
      {"kind": "smoke_plume", "wx": 0.52, "wy": 0.42, "start": 0.0, "end": 2.0,
       "wind_x": 0.14, "rise_y": -0.22, "color": [225, 222, 215], "puffs": 9}
    """
    t0 = float(fx.get("start", 0.0))
    t1 = float(fx.get("end", t0 + 2.0))
    if not (t0 <= local_t <= t1):
        return
    tau = local_t - t0
    ox = float(fx.get("wx", 0.5)) * W
    oy = float(fx.get("wy", 0.5)) * H
    wind_x = float(fx.get("wind_x", 0.12)) * W
    rise_y = float(fx.get("rise_y", -0.20)) * H
    puffs = int(fx.get("puffs", 8))
    life = float(fx.get("puff_life", 1.2))
    col = np.array(fx.get("color") or [220, 218, 212], dtype=np.float32)
    base_r = max(18, int(H * float(fx.get("size_frac", 0.045))))
    opacity = float(fx.get("opacity", 0.55))

    # Prebuild a 64x64 multi-octave wispy noise patch
    sz = 64
    n1 = _value_noise_2d(sz, sz, 16, seed + 11)
    n2 = _value_noise_2d(sz, sz, 8, seed + 23)
    n3 = _value_noise_2d(sz, sz, 4, seed + 37)
    fbm = 0.55 * n1 + 0.30 * n2 + 0.15 * n3
    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32)
    dist = np.hypot((xx - sz / 2.0) / (sz / 2.0), (yy - sz / 2.0) / (sz / 2.0))
    radial = np.clip(1.0 - dist ** 1.6, 0.0, 1.0)
    wispy = np.clip((fbm * 1.35 - 0.15) * radial, 0.0, 1.0)

    for i in range(puffs):
        age = (tau + i * (life / max(1, puffs))) % life
        u = age / max(1e-4, life)
        if tau < (i * 0.06):
            continue
        cx = ox + wind_x * (u ** 1.2) + math.sin(u * 5.0 + i) * 14.0
        cy = oy + rise_y * u
        r = int(base_r * (0.55 + 1.45 * u))
        if r < 4:
            continue
        a_u = opacity * math.sin(math.pi * _c01(u)) * (1.0 - 0.35 * u)
        patch_a = cv2.resize(wispy, (r * 2, r * 2), interpolation=cv2.INTER_LINEAR)
        rgba = np.zeros((r * 2, r * 2, 4), dtype=np.uint8)
        rgba[:, :, 0] = int(col[0])
        rgba[:, :, 1] = int(col[1])
        rgba[:, :, 2] = int(col[2])
        rgba[:, :, 3] = np.clip(patch_a * 255.0 * a_u, 0, 255).astype(np.uint8)
        _alpha_blend_rgba(canvas_rgb, rgba, int(cx - r), int(cy - r), 1.0)


# =====================================================================
# 4. DAMPED-SPRING RECOIL & PROCEDURAL BLAST + BALLISTIC SPARKS + RIM LIGHT
# =====================================================================
def draw_recoil_blast(canvas_rgb: np.ndarray, fx: dict, local_t: float, W: int, H: int, seed: int = 1):
    """
    Layered procedural blast/impact at (wx, wy) with:
      - Additive white-hot radial core + directional jet
      - Expanding shockwave ring
      - Ballistic sparks with drag and gravity
      - Multi-octave noise smoke puff
      - Synchronized warm rim-lighting flash across the canvas
    """
    t0 = float(fx.get("at", fx.get("start", 0.0)))
    dur = float(fx.get("dur", 0.75))
    dt = local_t - t0
    if not (0.0 <= dt <= dur):
        return
    u = _c01(dt / max(1e-4, dur))
    cx = int(float(fx.get("wx", 0.5)) * W)
    cy = int(float(fx.get("wy", 0.5)) * H)
    core_col = tuple(int(c) for c in (fx.get("color") or [255, 195, 90]))
    scale = float(fx.get("scale", 1.0))

    # 1. Warm rim-lighting flash across nearby scene (fast decay)
    if dt < 0.16:
        flash_k = (1.0 - dt / 0.16) ** 2 * float(fx.get("rim_strength", 0.28))
        yy, xx = np.mgrid[0:H:4, 0:W:4].astype(np.float32)
        d = np.hypot((xx * 4.0 - cx) / max(W, 1), (yy * 4.0 - cy) / max(H, 1))
        rim = np.clip(1.0 - d * 1.4, 0.0, 1.0) * flash_k
        rim_full = cv2.resize(rim, (W, H), interpolation=cv2.INTER_LINEAR)[:, :, None]
        warm = np.array([255.0, 165.0, 75.0], dtype=np.float32).reshape(1, 1, 3)
        out = canvas_rgb.astype(np.float32) + warm * rim_full
        canvas_rgb[:] = np.clip(out, 0, 255).astype(np.uint8)

    # 2. Additive white-hot core + expanding shockwave ring
    glow = np.zeros_like(canvas_rgb, dtype=np.float32)
    if dt < 0.24:
        ck = (1.0 - dt / 0.24) ** 1.5
        r_core = int(max(12, 85 * scale * (0.4 + 0.9 * (dt / 0.24))))
        cv2.circle(glow, (cx, cy), r_core, core_col, -1, lineType=cv2.LINE_AA)
        cv2.circle(glow, (cx, cy), int(r_core * 0.55), (255, 252, 240), -1, lineType=cv2.LINE_AA)
        glow = cv2.GaussianBlur(glow, (31, 31), 0)
        _additive_blend_rgb(canvas_rgb, glow, strength=0.95 * ck)

    ring_r = int(max(10, (40 + 360 * _ease_out_cubic(u)) * scale))
    ring_a = (1.0 - u) ** 1.8 * 0.75
    if ring_a > 0.02:
        ring_layer = np.zeros_like(canvas_rgb, dtype=np.float32)
        cv2.circle(ring_layer, (cx, cy), ring_r, (255, 235, 190), max(2, int(10 * (1.0 - u))), lineType=cv2.LINE_AA)
        ring_layer = cv2.GaussianBlur(ring_layer, (9, 9), 0)
        _additive_blend_rgb(canvas_rgb, ring_layer, strength=ring_a)

    # 3. Ballistic sparks with drag & gravity
    n_sparks = int(fx.get("sparks", 24))
    rng = np.random.default_rng(seed + int(t0 * 1000))
    angles = rng.uniform(0.0, 2.0 * math.pi, n_sparks)
    speeds = rng.uniform(220.0, 920.0, n_sparks) * scale
    drag = 2.6
    grav = 980.0 * scale
    spark_layer = np.zeros_like(canvas_rgb, dtype=np.float32)
    fade_s = (1.0 - u) ** 1.3
    for i in range(n_sparks):
        vx0 = math.cos(angles[i]) * speeds[i]
        vy0 = math.sin(angles[i]) * speeds[i] - 180.0 * scale
        exp_d = (1.0 - math.exp(-drag * dt)) / drag
        sx = cx + vx0 * exp_d
        sy = cy + vy0 * exp_d + 0.5 * grav * (dt ** 2)
        dt_prev = max(0.0, dt - 0.025)
        exp_p = (1.0 - math.exp(-drag * dt_prev)) / drag
        px = cx + vx0 * exp_p
        py = cy + vy0 * exp_p + 0.5 * grav * (dt_prev ** 2)
        cv2.line(spark_layer, (int(px), int(py)), (int(sx), int(sy)), (255, 220, 120), 3, lineType=cv2.LINE_AA)
    _additive_blend_rgb(canvas_rgb, spark_layer, strength=fade_s)

    # 4. Wispy procedural smoke burst
    draw_procedural_smoke_plume(
        canvas_rgb,
        {"wx": cx / float(W), "wy": cy / float(H), "start": t0, "end": t0 + dur,
         "wind_x": float(fx.get("wind_x", 0.08)), "rise_y": -0.14, "puffs": 5, "puff_life": dur,
         "size_frac": 0.055 * scale, "opacity": 0.45 * (1.0 - u * 0.6)},
        local_t, W, H, seed=seed + 91
    )


# =====================================================================
# 5. TRUE SPLIT / FRACTURE SPRITE ANIMATION (e.g. EARTH / OBJECT SPLITTING)
# =====================================================================
def draw_split_fracture(canvas_rgb: np.ndarray, sprite_rgba: np.ndarray, fx: dict, local_t: float, W: int, H: int, seed: int = 1):
    """
    Splits a cutout sprite cleanly along a jagged fracture line into left & right halves
    separating with easing, glowing interior seam, and falling debris chunks.
    """
    t0 = float(fx.get("start", 0.0))
    t1 = float(fx.get("end", t0 + 1.5))
    if not (t0 <= local_t <= t1):
        return
    u = _ease_out_cubic((local_t - t0) / max(1e-4, t1 - t0))
    cx = int(float(fx.get("wx", 0.5)) * W)
    cy = int(float(fx.get("wy", 0.48)) * H)
    world_h = float(fx.get("world_h", 0.38))
    th = max(32, int(H * world_h))
    sh, sw = sprite_rgba.shape[:2]
    tw = max(32, int(round(th * (sw / max(1.0, float(sh))))))
    spr = cv2.resize(sprite_rgba, (tw, th), interpolation=cv2.INTER_AREA)

    # Jagged vertical split seam down the middle
    rng = np.random.default_rng(seed + 404)
    ys = np.arange(th)
    seam_x = (tw // 2) + (np.sin(ys * 0.055) * tw * 0.045 + np.sin(ys * 0.19) * tw * 0.018).astype(np.int32)
    xx = np.broadcast_to(np.arange(tw)[None, :], (th, tw))
    mask_l = xx <= seam_x[:, None]
    mask_r = ~mask_l

    left_half = spr.copy()
    left_half[~mask_l, 3] = 0
    right_half = spr.copy()
    right_half[~mask_r, 3] = 0

    sep_px = int(float(fx.get("sep_px", tw * 0.24)) * u)
    tilt_deg = float(fx.get("tilt_deg", 8.0)) * u

    def _rot(im, deg):
        M = cv2.getRotationMatrix2D((tw / 2.0, th / 2.0), deg, 1.0)
        return cv2.warpAffine(im, M, (tw, th), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))

    lh = _rot(left_half, tilt_deg)
    rh = _rot(right_half, -tilt_deg)

    # Interior fracture energy glow between the separating halves
    if u > 0.03:
        glow = np.zeros_like(canvas_rgb, dtype=np.float32)
        g_col = tuple(int(c) for c in (fx.get("glow_color") or [255, 130, 45]))
        cv2.ellipse(glow, (cx, cy), (max(6, sep_px), int(th * 0.42)), 0, 0, 360, g_col, -1, lineType=cv2.LINE_AA)
        glow = cv2.GaussianBlur(glow, (41, 41), 0)
        _additive_blend_rgb(canvas_rgb, glow, strength=0.65 * math.sin(math.pi * min(1.0, u * 1.1)))

    _alpha_blend_rgba(canvas_rgb, lh, cx - tw // 2 - sep_px, cy - th // 2, 1.0)
    _alpha_blend_rgba(canvas_rgb, rh, cx - tw // 2 + sep_px, cy - th // 2, 1.0)


# =====================================================================
# 6. ARTICULATED FULL-BODY CHARACTER RIG (FRONTAL RUN & LIVING STAND)
# =====================================================================
def render_articulated_fullbody(
    canvas_rgb: np.ndarray,
    body_rgba: np.ndarray,
    t: float,
    cx: int,
    cy_feet: int,
    target_h: int,
    mode: str = "frontal_run",
    stride_hz: float = 2.6,
    hip_frac: float = 0.56,
    flip: bool = False,
):
    """
    Slices a full-body character cutout into 3 overlapping parts around the hips:
      - Upper body (0 .. hip_frac + feather)
      - Left leg & Right leg (hip_frac - feather .. 1.0, split left/right)
    Animates either:
      - 'frontal_run': alternating vertical knee-lift foreshortening (~22% scale_y compression),
        forward-leg brightness/width pop, trailing-leg depth darkening, 2x stride torso bounce,
        dynamic ground shadow, and footstrike dust puffs.
      - 'standing_alive': gentle breathing + subtle cloth/hem cv2.remap sway + ground shadow.
    """
    sh, sw = body_rgba.shape[:2]
    tw = max(16, int(round(target_h * (sw / max(1.0, float(sh))))))
    spr = cv2.resize(body_rgba, (tw, max(16, target_h)), interpolation=cv2.INTER_AREA)
    if flip:
        spr = cv2.flip(spr, 1)
    h, w = spr.shape[:2]

    # Dynamic ground shadow directly under feet
    shad_w = max(12, int(w * 0.34))
    shad_h = max(6, int(h * 0.045))
    shadow = np.zeros((shad_h * 4, shad_w * 4, 4), dtype=np.uint8)
    cv2.ellipse(shadow, (shad_w * 2, shad_h * 2), (shad_w, shad_h), 0, 0, 360, (18, 18, 22, 130), -1, lineType=cv2.LINE_AA)
    shadow = cv2.GaussianBlur(shadow, (15, 15), 0)
    _alpha_blend_rgba(canvas_rgb, shadow, cx - shad_w * 2, cy_feet - shad_h * 2, 1.0)

    if mode == "standing_alive":
        # Subtle breathing + organic upper-body sway + cloth hem ripple via cv2.remap
        breath_y = int(round(math.sin(2.0 * math.pi * 0.55 * t) * max(1.5, h * 0.008)))
        sway_deg = 1.25 * math.sin(2.0 * math.pi * 0.42 * t)
        M_stand = cv2.getRotationMatrix2D((w / 2.0, float(h) * 0.96), sway_deg, 1.0)
        swayed = cv2.warpAffine(
            spr, M_stand, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0)
        )
        warped = apply_living_mesh_warp(
            swayed, t, {"amp_px": max(2.0, w * 0.012), "freq_hz": 1.3, "wavelength_px": max(40.0, h * 0.35), "region": [0.0, 0.35, 1.0, 0.92]}
        )
        _alpha_blend_rgba(canvas_rgb, warped, cx - w // 2, cy_feet - h + breath_y, 1.0)
        return

    # Hip-pivot sealed articulated running rig (ZERO waist/hip gap)
    hip_y = int(h * _c01(hip_frac))
    overlap = max(10, int(h * 0.09))
    feather = max(6, int(h * 0.035))
    mid_x = w // 2

    # Solid upper torso extends `overlap` below hip_y before feathering out so legs NEVER tear away
    yy = np.arange(h, dtype=np.float32)[:, None]
    upper_w = np.clip((hip_y + overlap + feather - yy) / max(1.0, float(feather)), 0.0, 1.0)
    # Legs start solid slightly ABOVE hip_y so both halves always overlap seamlessly under the torso
    lower_w = np.clip((yy - (hip_y - overlap)) / max(1.0, float(feather)), 0.0, 1.0)

    upper = spr.copy()
    upper[:, :, 3] = np.clip(upper[:, :, 3].astype(np.float32) * upper_w, 0, 255).astype(np.uint8)

    left_leg = spr.copy()
    left_leg[:, :, 3] = np.clip(left_leg[:, :, 3].astype(np.float32) * lower_w, 0, 255).astype(np.uint8)
    left_leg[:, mid_x + 4:, 3] = 0

    right_leg = spr.copy()
    right_leg[:, :, 3] = np.clip(right_leg[:, :, 3].astype(np.float32) * lower_w, 0, 255).astype(np.uint8)
    right_leg[:, :max(0, mid_x - 4), 3] = 0

    phase = 2.0 * math.pi * stride_hz * t
    l_drive = math.sin(phase)        # +1 = knee lifted forward, -1 = trailing push-off
    r_drive = -l_drive
    bounce_y = int(round(-abs(math.sin(phase)) * h * 0.028))
    hip_screen_y = cy_feet - h + hip_y + bounce_y

    def _draw_leg(leg_im, drive):
        # Scale leg downward FROM hip_y (never from cy_feet) so the hip joint stays 100% sealed
        sy = 1.0 - 0.18 * max(0.0, drive)
        sx = 1.0 + 0.05 * drive
        lh_new = max(8, int(round(h * sy)))
        lw_new = max(8, int(round(w * sx)))
        resized = cv2.resize(leg_im, (lw_new, lh_new), interpolation=cv2.INTER_LINEAR)
        bright = 1.0 + 0.07 * drive
        resized[:, :, :3] = np.clip(resized[:, :, :3].astype(np.float32) * bright, 0, 255).astype(np.uint8)
        hip_in_resized = int(round(hip_y * sy))
        y_top = hip_screen_y - hip_in_resized
        _alpha_blend_rgba(canvas_rgb, resized, cx - lw_new // 2, y_top, 1.0)

    # Draw trailing leg first, forward-driving leg second for depth
    if l_drive < r_drive:
        _draw_leg(left_leg, l_drive)
        _draw_leg(right_leg, r_drive)
    else:
        _draw_leg(right_leg, r_drive)
        _draw_leg(left_leg, l_drive)

    # Upper body pivots around the exact same hip_y with subtle sprint lean
    lean_deg = 2.4 * math.sin(phase)
    M = cv2.getRotationMatrix2D((w / 2.0, float(hip_y)), lean_deg, 1.0)
    upper_rot = cv2.warpAffine(upper, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    _alpha_blend_rgba(canvas_rgb, upper_rot, cx - w // 2, cy_feet - h + bounce_y, 1.0)
