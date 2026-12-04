#!/usr/bin/env python3
"""
animlib.py - motion, camera, FX, compositing and event-derivation primitives.

Conventions
  * Sprites live in memory as PREMULTIPLIED RGBA uint8 so resize/rotate never leaks magenta/black fringes.
  * Positions are normalized world coords (wx, wy) in [0,1] of the plate; wy is the sprite's BASE (feet) line.
  * Sprite size = world_h * scale * zoom * frame_height  (world_h is a fraction of frame height at zoom 1).
  * Times are seconds; scene-local times start at 0 on the scene's visual start.
"""
import bisect, difflib, math, re, zlib
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

LAYER_FACTOR = {0: 0.2, 1: 1.0, 2: 1.4}
CLASSES = [
    "STATIC_WORLD",
    "FORMATION_ENTER",
    "FORMATION_DROP",
    "DISINTEGRATE",
    "PATH_MOVE",
    "POSE_SEQUENCE",
    "STEP_WALK",
    "PROP_REACT",
    "SPRITE_SHEET_4",
    "ROTATE_CENTER",
    "SWAY_BOTTOM",
    "KEYFRAME_TRACK",
]
ANIMATED_CLASSES = {
    "FORMATION_ENTER",
    "FORMATION_DROP",
    "DISINTEGRATE",
    "PATH_MOVE",
    "POSE_SEQUENCE",
    "STEP_WALK",
    "PROP_REACT",
    "SPRITE_SHEET_4",
    "ROTATE_CENTER",
    "SWAY_BOTTOM",
    "KEYFRAME_TRACK",
}
ENTER_STYLES = {"rise_up", "paper_unfold", "slide_in", "pop_scale", "drop_in"}
DISINT_STYLES = {"shatter_fall", "collapse_fold", "scatter_out"}
SURFACES_REFLECTIVE = {"water", "ice", "marble"}
DISINT_SPREAD, DISINT_FALL = 0.8, 1.4


# ------------------------------------------------------------------ timing / easing
def snap(t, fps):
    return round(t * fps) / fps


def c01(x):
    return 0.0 if x < 0 else 1.0 if x > 1 else x


def lerp(a, b, u):
    return a + (b - a) * u


def ease_linear(u): return c01(u)
def ease_out_cubic(u): u = c01(u); return 1 - (1 - u) ** 3
def ease_in_cubic(u): u = c01(u); return u ** 3
def ease_in_out_cubic(u):
    u = c01(u)
    return 4 * u ** 3 if u < 0.5 else 1 - (-2 * u + 2) ** 3 / 2
def ease_out_back(u, s=1.70158):
    u = c01(u)
    return 1 + (s + 1) * (u - 1) ** 3 + s * (u - 1) ** 2


EASES = {"linear": ease_linear, "ease_out_cubic": ease_out_cubic, "ease_in_cubic": ease_in_cubic,
         "ease_in_out_cubic": ease_in_out_cubic, "ease_out_back": ease_out_back}


def hex2rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def luminance(rgb):
    def f(c):
        c /= 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (f(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(h1, h2):
    a, b = luminance(hex2rgb(h1)), luminance(hex2rgb(h2))
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)


# ------------------------------------------------------------------ camera
def cam_state(zoom, pan_x, pan_y, factor=1.0):
    """Layer-scaled camera, clamped so the sampled window never leaves the plate."""
    z = max(1.0, 1 + (zoom - 1) * factor)
    px = 0.5 + (pan_x - 0.5) * factor
    py = 0.5 + (pan_y - 0.5) * factor
    h = 0.5 / z
    return z, min(max(px, h), 1 - h), min(max(py, h), 1 - h)


def world_to_screen(wx, wy, cam, W, H):
    z, cx, cy = cam
    return ((wx - cx) * z + 0.5) * W, ((wy - cy) * z + 0.5) * H


def sample_plate(img, cam, W, H):
    z, cx, cy = cam
    ph, pw = img.shape[:2]
    sx, sy = z * W / pw, z * H / ph
    M = np.float32([[sx, 0, W / 2 - cx * pw * sx], [0, sy, H / 2 - cy * ph * sy]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def normalize_camera(cam, dur):
    """Accept {'from':[z,x,y],'to':[z,x,y]} or {'keys':[{t,zoom,pan,ease}]} -> keys list."""
    cam = cam or {}
    if "keys" in cam:
        return sorted(cam["keys"], key=lambda k: k["t"])
    a = cam.get("from", [1.0, 0.5, 0.5])
    b = cam.get("to", a)
    return [{"t": 0.0, "zoom": a[0], "pan": [a[1], a[2]]},
            {"t": max(dur, 1e-3), "zoom": b[0], "pan": [b[1], b[2]], "ease": cam.get("ease", "linear")}]


def cam_at(keys, t):
    if t <= keys[0]["t"]:
        k = keys[0]
        return k["zoom"], k["pan"][0], k["pan"][1]
    for a, b in zip(keys[:-1], keys[1:]):
        if t <= b["t"]:
            u = (t - a["t"]) / max(b["t"] - a["t"], 1e-6)
            e = EASES[b.get("ease", "ease_in_out_cubic")](u)
            return (lerp(a["zoom"], b["zoom"], e), lerp(a["pan"][0], b["pan"][0], e),
                    lerp(a["pan"][1], b["pan"][1], e))
    k = keys[-1]
    return k["zoom"], k["pan"][0], k["pan"][1]


def camera_resets(keys):
    """Segments that count as a 'camera reset' for the narrator hold ceiling: zoom step >= 0.15 within 0.3 s."""
    out = []
    for a, b in zip(keys[:-1], keys[1:]):
        if abs(b["zoom"] - a["zoom"]) >= 0.15 and (b["t"] - a["t"]) <= 0.3:
            out.append((a["t"], b["t"], b["zoom"] - a["zoom"]))
    return out


# ------------------------------------------------------------------ sprites
def premult(rgba):
    out = rgba.astype(np.float32)
    out[..., :3] *= out[..., 3:4] / 255.0
    return out.astype(np.uint8)


def resize_pm(img, w, h):
    w, h = max(1, int(round(w))), max(1, int(round(h)))
    interp = cv2.INTER_AREA if (w < img.shape[1] or h < img.shape[0]) else cv2.INTER_LINEAR
    return cv2.resize(img, (w, h), interpolation=interp)


def rotate_pm(img, angle_deg, anchor):
    """Rotate about anchor (px). Positive = clockwise. Returns (img, new_anchor)."""
    if abs(angle_deg) < 0.01:
        return img, anchor
    h, w = img.shape[:2]
    pad = int(math.hypot(w, h)) // 2 + 2
    canvas = np.zeros((h + 2 * pad, w + 2 * pad, 4), np.uint8)
    canvas[pad:pad + h, pad:pad + w] = img
    ax, ay = anchor[0] + pad, anchor[1] + pad
    M = cv2.getRotationMatrix2D((ax, ay), -angle_deg, 1.0)
    out = cv2.warpAffine(canvas, M, (canvas.shape[1], canvas.shape[0]), flags=cv2.INTER_LINEAR,
                         borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    return out, (ax, ay)


def xform(spr, w, h, anchor, angle=0.0, flip=False, sx=1.0, sy=1.0):
    """Scale to (w*sx, h*sy), flip, rotate about the anchor fraction. Returns (img, ax, ay)."""
    img = resize_pm(spr, w * sx, h * sy)
    if flip:
        img = np.ascontiguousarray(img[:, ::-1])
    ah, aw = img.shape[:2]
    fx = (1 - anchor[0]) if flip else anchor[0]
    a = (fx * aw, anchor[1] * ah)
    img, a = rotate_pm(img, angle, a)
    return img, a[0], a[1]


def blit(canvas, spr, x, y, alpha=1.0, clip_bottom_y=None):
    """Premultiplied-alpha blit with optional bottom ground-line clipping."""
    x, y = int(round(x)), int(round(y))
    h, w = spr.shape[:2]
    x0, y0 = max(x, 0), max(y, 0)
    x1, y1 = min(x + w, canvas.shape[1]), min(y + h, canvas.shape[0])
    if clip_bottom_y is not None:
        y1 = min(y1, int(round(clip_bottom_y)))
    if x1 <= x0 or y1 <= y0 or alpha <= 0:
        return
    s = spr[y0 - y:y1 - y, x0 - x:x1 - x].astype(np.float32)
    a = s[..., 3:4] / 255.0
    dst = canvas[y0:y1, x0:x1].astype(np.float32)
    canvas[y0:y1, x0:x1] = np.clip(s[..., :3] * alpha + dst * (1 - a * alpha), 0, 255).astype(np.uint8)


# ------------------------------------------------------------------ FX
def draw_shadow(canvas, cx, cy, rx, ry, alpha):
    """Flat darkened ellipse (contact shadow). alpha 0..1."""
    if alpha <= 0.01 or rx < 2:
        return
    H, W = canvas.shape[:2]
    x0, x1 = int(max(cx - rx - 3, 0)), int(min(cx + rx + 3, W))
    y0, y1 = int(max(cy - ry - 3, 0)), int(min(cy + ry + 3, H))
    if x1 <= x0 or y1 <= y0:
        return
    m = np.zeros((y1 - y0, x1 - x0), np.uint8)
    cv2.ellipse(m, (int(cx - x0), int(cy - y0)), (int(rx), max(int(ry), 1)), 0, 0, 360, 255, -1, cv2.LINE_AA)
    k = (m.astype(np.float32) / 255.0 * alpha)[..., None]
    reg = canvas[y0:y1, x0:x1].astype(np.float32)
    canvas[y0:y1, x0:x1] = (reg * (1 - k * 0.85)).astype(np.uint8)


def _blob(canvas, cx, cy, r, color, alpha):
    H, W = canvas.shape[:2]
    r = max(r, 2.0)
    x0, x1 = int(max(cx - 2.5 * r, 0)), int(min(cx + 2.5 * r, W))
    y0, y1 = int(max(cy - 2.5 * r, 0)), int(min(cy + 2.5 * r, H))
    if x1 <= x0 or y1 <= y0 or alpha <= 0.005:
        return
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    g = np.exp(-(((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * (r * 0.9) ** 2)))[..., None] * alpha
    reg = canvas[y0:y1, x0:x1].astype(np.float32)
    canvas[y0:y1, x0:x1] = (reg * (1 - g) + np.array(color, np.float32) * g).astype(np.uint8)


def draw_puff(canvas, x, y, u, size_px, seed=0, color=(120, 114, 102)):
    """Gaussian dust cluster. u = 0..1 progress. Expands, drifts up and sideways, fades."""
    if not 0 <= u <= 1:
        return
    rng = np.random.default_rng(seed)
    e = ease_out_cubic(u)
    for k in range(5):
        dx = rng.uniform(-1, 1) * size_px * (0.6 + 1.6 * e)
        dy = -size_px * (0.15 + 0.7 * e) * rng.uniform(0.4, 1.0)
        r = size_px * (0.35 + 0.55 * e) * rng.uniform(0.7, 1.2)
        _blob(canvas, x + dx, y + dy, r, color, 0.34 * (1 - u) ** 1.5)


def draw_glow(canvas, x, y, r, color, alpha):
    _blob(canvas, x, y, r, color, alpha)


def draw_trail(canvas, spec, local_t, cam, actors_map, sprites_meta, W, H):
    """Crisp tapered 2D hand-drawn ink motion streak following an actor_id or an explicit p0->ctrl->p1 path."""
    if local_t < spec.get("start", 0.0):
        return
    tail_s = max(0.02, float(spec.get("tail_s", 0.18)))
    n_pts = max(4, min(12, int(spec.get("steps", 8))))
    pts = []

    actor_id = spec.get("actor_id")
    if actor_id and actor_id in actors_map:
        actor = actors_map[actor_id]
        t_min = max(0.0, float(spec.get("start", 0.0)))
        t0_s = max(t_min, local_t - tail_s)
        for t_s in np.linspace(t0_s, local_t, n_pts):
            st = eval_actor(actor, float(t_s), actors_map, sprites_meta, H, W=W)
            if not st["visible"]:
                continue
            sx, sy = world_to_screen(st["wx"], st["wy"], cam, W, H)
            pts.append((sx, sy + st["yoff"]))
    else:
        p0, p1 = spec.get("p0"), spec.get("p1")
        if not p0 or not p1:
            return
        t0 = float(spec.get("start", 0.0))
        t1 = float(spec.get("end", t0 + 1.0))
        if local_t > t1 + tail_s:
            return
        t0_s = max(t0, local_t - tail_s)
        t1_s = min(t1, local_t)
        if t1_s <= t0_s:
            return
        ease_fn = EASES.get(spec.get("ease", "ease_out_cubic"), ease_out_cubic)
        for t_s in np.linspace(t0_s, t1_s, n_pts):
            u = c01((float(t_s) - t0) / max(t1 - t0, 1e-6))
            wx, wy = _bez(p0, spec.get("ctrl"), p1, ease_fn(u))
            pts.append(world_to_screen(wx, wy, cam, W, H))

    if len(pts) < 2:
        return
    if max(math.hypot(p[0] - pts[0][0], p[1] - pts[0][1]) for p in pts[1:]) < 1.0:
        return

    col = np.array(hex2rgb(spec.get("color", "#111111")), np.float32)
    max_w = max(2, int(round(spec.get("width_px", 5) * (H / 720.0))))
    max_a = float(spec.get("alpha", 0.78))
    n_seg = len(pts) - 1
    for i in range(n_seg):
        p_a, p_b = pts[i], pts[i + 1]
        if math.hypot(p_b[0] - p_a[0], p_b[1] - p_a[1]) < 0.5:
            continue
        frac = (i + 1) / n_seg
        seg_w = max(1, int(round(max_w * (0.25 + 0.75 * frac))))
        seg_a = max_a * (frac ** 1.3)
        pad = seg_w + 2
        x0 = max(0, int(min(p_a[0], p_b[0])) - pad)
        x1 = min(W, int(max(p_a[0], p_b[0])) + pad + 1)
        y0 = max(0, int(min(p_a[1], p_b[1])) - pad)
        y1 = min(H, int(max(p_a[1], p_b[1])) + pad + 1)
        if x1 <= x0 or y1 <= y0:
            continue
        m = np.zeros((y1 - y0, x1 - x0), np.uint8)
        cv2.line(m, (int(round(p_a[0] - x0)), int(round(p_a[1] - y0))),
                 (int(round(p_b[0] - x0)), int(round(p_b[1] - y0))), 255, seg_w, cv2.LINE_AA)
        k = (m.astype(np.float32) / 255.0 * seg_a)[..., None]
        reg = canvas[y0:y1, x0:x1].astype(np.float32)
        canvas[y0:y1, x0:x1] = (reg * (1 - k) + col * k).astype(np.uint8)


def draw_rain(canvas, t, spec, seed=3):
    H, W = canvas.shape[:2]
    rng = np.random.default_rng(seed)
    n = int(spec.get("density", 120))
    x0, y0 = rng.random(n), rng.random(n)
    ang = math.radians(spec.get("angle_deg", 15))
    speed, ln = spec.get("speed", 1.6), spec.get("len", 0.05)
    y = (y0 + speed * t) % 1.0
    x = (x0 + math.tan(ang) * speed * t * H / W) % 1.0
    m = np.zeros((H, W), np.uint8)
    for xi, yi in zip(x, y):
        p0 = (int(xi * W), int(yi * H))
        p1 = (int(xi * W - math.sin(ang) * ln * H), int(yi * H - math.cos(ang) * ln * H))
        cv2.line(m, p0, p1, 255, max(1, H // 360), cv2.LINE_AA)
    k = (m.astype(np.float32) / 255.0 * spec.get("alpha", 0.35))[..., None]
    col = np.array(hex2rgb(spec.get("color", "#2E2E2E")), np.float32)
    canvas[:] = (canvas.astype(np.float32) * (1 - k) + col * k).astype(np.uint8)


def draw_bars(canvas, spec, t):
    """Minimal growing bar chart. spec: values (0..1), labels (1-3 words), pos, size, color, accent_index, accent."""
    H, W = canvas.shape[:2]
    u = ease_out_cubic((t - spec["at"]) / spec.get("dur", 1.0))
    if t < spec["at"] or t > spec["at"] + spec.get("dur", 1.0) + spec.get("hold", 2.0):
        return
    cx, cy = spec.get("pos", [0.5, 0.6])
    w, h = spec.get("size", [0.4, 0.3])
    vals = spec["values"]
    n = len(vals)
    bw = w * W / (n * 1.5)
    base_y = int((cy + h / 2) * H)
    x_left = int((cx - w / 2) * W)
    for i, v in enumerate(vals):
        col = spec.get("accent") if i == spec.get("accent_index", -1) else spec.get("color", "#111111")
        bh = int(v * h * H * u)
        x0 = int(x_left + i * bw * 1.5)
        cv2.rectangle(canvas, (x0, base_y - bh), (int(x0 + bw), base_y), hex2rgb(col), -1)
        cv2.rectangle(canvas, (x0, base_y - bh), (int(x0 + bw), base_y), (17, 17, 17), max(1, H // 360), cv2.LINE_AA)
    cv2.line(canvas, (x_left - 6, base_y), (int(x_left + w * W + 6), base_y), (17, 17, 17), max(2, H // 240), cv2.LINE_AA)


# ------------------------------------------------------------------ text (PIL)
_font_cache = {}


def get_font(path, px):
    key = (path, px)
    if key not in _font_cache:
        import os
        candidates = [
            path,
            r"C:\Windows\Fonts\arialbd.ttf",
            r"C:\Windows\Fonts\seguisb.ttf",
            r"C:\Windows\Fonts\calibrib.ttf",
            r"C:\Windows\Fonts\impact.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
        loaded = None
        for cand in candidates:
            if cand and (os.path.exists(cand) or cand == path):
                try:
                    loaded = ImageFont.truetype(cand, px)
                    break
                except Exception:
                    pass
        _font_cache[key] = loaded if loaded is not None else ImageFont.load_default()
    return _font_cache[key]


def _to_rgba(col, default_alpha=255):
    if isinstance(col, (tuple, list)):
        if len(col) == 4:
            return tuple(int(c) for c in col)
        if len(col) == 3:
            return tuple(int(c) for c in col) + (default_alpha,)
    return hex2rgb(col) + (default_alpha,)


def render_text(
    text,
    font_path,
    px,
    color="#111111",
    accent_word=None,
    accent="#C62828",
    active_color="#C89B3C",
    active_stroke_fill="#111111",
    highlight_stroke_fill=None,
    chip=None,
    active_idx=None,
    highlight_words=None,
    stroke_fill=None,
    stroke_width=None,
    highlight_scale=1.10,
):
    """Pre-render once: bold text with thin outer halo stroke, separate active_color vs highlight_words (<=1.10x). Returns premultiplied RGBA."""
    font = get_font(font_path, px)
    hl_scale = min(1.10, max(1.0, float(highlight_scale or 1.0)))
    hl_px = max(px, int(round(px * hl_scale)))
    font_hl = get_font(font_path, hl_px) if hl_px != px else font
    words = text.split()
    if not words:
        return np.zeros((4, 4, 4), dtype=np.uint8)

    hl_set = set()
    for hw in (highlight_words or []):
        if not hw:
            continue
        for tok in str(hw).split():
            norm = tok.strip(".,!?;:\"'").upper()
            if norm:
                hl_set.add(norm)
    if accent_word:
        for tok in str(accent_word).split():
            norm = tok.strip(".,!?;:\"'").upper()
            if norm:
                hl_set.add(norm)

    word_fonts = []
    widths = []
    for idx, w in enumerate(words):
        w_norm = w.strip(".,!?;:\"'").upper()
        is_hl = (w_norm in hl_set)
        f_use = font_hl if is_hl else font
        word_fonts.append((f_use, is_hl))
        widths.append(f_use.getlength(w))

    space = font.getlength(" ")
    total = int(math.ceil(sum(widths) + space * (len(words) - 1)))
    asc, desc = font.getmetrics()
    asc_hl, desc_hl = font_hl.getmetrics()
    max_asc = max(asc, asc_hl)
    max_desc = max(desc, desc_hl)

    sw_base = max(2, int(px * 0.10)) if stroke_width is None else int(stroke_width)
    sw = sw_base if stroke_fill is not None else 0
    pad = max(int(px * 0.35), sw_base + 4)
    sh = max(2, int(px * 0.06)) if (chip is not None and stroke_fill is None) else 0
    img = Image.new("RGBA", (max(4, total + 2 * pad + sh), max(4, max_asc + max_desc + 2 * pad + sh)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    if chip is not None:
        d.rounded_rectangle([0, 0, img.width - 1, img.height - 1], radius=int(px * 0.25), fill=chip)

    color_rgba = _to_rgba(color, 255)
    accent_rgba = _to_rgba(accent, 255)
    active_rgba = _to_rgba(active_color, 255) if active_color is not None else accent_rgba
    sf_rgba = _to_rgba(stroke_fill, 210) if stroke_fill is not None else None
    act_sf_rgba = _to_rgba(active_stroke_fill, 235) if active_stroke_fill is not None else sf_rgba
    hl_sf_rgba = _to_rgba(highlight_stroke_fill, 235) if highlight_stroke_fill is not None else sf_rgba

    x = float(pad)
    for idx, (w, wd, (f_use, is_hl)) in enumerate(zip(words, widths, word_fonts)):
        is_active = (active_idx is not None and idx == active_idx)
        if is_hl:
            fill = accent_rgba
            w_sf = hl_sf_rgba
            w_sw = sw_base if w_sf is not None else 0
        elif is_active:
            fill = active_rgba
            w_sf = act_sf_rgba
            w_sw = sw_base if w_sf is not None else 0
        else:
            fill = color_rgba
            w_sf = sf_rgba
            w_sw = sw
        f_asc, _ = f_use.getmetrics()
        y_w = pad + (max_asc - f_asc)
        if w_sf is not None and w_sw > 0:
            d.text((x, y_w), w, font=f_use, fill=fill, stroke_width=w_sw, stroke_fill=w_sf)
        else:
            if sh > 0:
                d.text((x + sh, y_w + sh), w, font=f_use, fill=(0, 0, 0, 150))
            d.text((x, y_w), w, font=f_use, fill=fill)
        x += wd + space
    return premult(np.array(img))


def stamp_pose(t_since, hold, pop=0.16, fade=0.15):
    """(scale, alpha) for a stamp: ease_out_back pop, hold, fade."""
    if t_since < 0:
        return None
    if t_since > hold + fade:
        return None
    p = ease_out_back(t_since / pop)
    scale = 0.6 + 0.4 * p
    a = c01(t_since / 0.06)
    if t_since > hold:
        a *= 1 - c01((t_since - hold) / fade)
    return scale, a


def subtitle_pose(t_since, dur, style="normal"):
    """(scale, alpha) for unified subtitles: 0.08s pop for 'normal', 0.16s ease_out_back for 'big'."""
    if t_since < 0 or t_since > dur:
        return None
    if style == "big":
        p = ease_out_back(t_since / 0.16)
        scale = 0.62 + 0.38 * p
        a = c01(t_since / 0.05)
        if dur - t_since < 0.10:
            a *= c01((dur - t_since) / 0.10)
        return scale, a
    p = ease_out_back(t_since / 0.08)
    scale = 0.88 + 0.12 * p
    a = c01(t_since / 0.04)
    if dur - t_since < 0.06:
        a *= c01((dur - t_since) / 0.06)
    return scale, a


_overlay_cache = {}
_widget_cache = {}


def draw_widget(canvas, wg, local_t, font_path, W, H):
    """Render procedural Colored Pencil & Ink Wash animated widgets: 'gauge' or 'meter'."""
    t0 = float(wg.get("at", 0.0))
    if local_t < t0:
        return
    dur = max(0.05, float(wg.get("dur", 1.2)))
    hold = wg.get("hold")
    if hold is not None and local_t > t0 + dur + float(hold) + 0.14:
        return

    kind = wg.get("kind", "gauge")
    tau = local_t - t0
    alpha = c01(tau / 0.10)
    if hold is not None and local_t > t0 + dur + float(hold):
        alpha *= 1.0 - c01((local_t - (t0 + dur + float(hold))) / 0.14)
    if alpha <= 0.01:
        return

    ease_fn = EASES.get(wg.get("ease", "ease_in_out_cubic"), ease_in_out_cubic)
    u = ease_fn(c01(tau / dur))
    from_v = float(wg.get("from_val", 0.0))
    to_v = float(wg.get("to_val", 1.0))
    min_v = float(wg.get("min_val", 0.0))
    max_v = float(wg.get("max_val", 1.0))
    val = lerp(from_v, to_v, u)
    norm_v = c01((val - min_v) / max(max_v - min_v, 1e-6))

    size_spec = wg.get("size")
    if isinstance(size_spec, (list, tuple)) and len(size_spec) == 2:
        w_px = max(80, int(round(float(size_spec[0]) * W)))
        h_px = max(60, int(round(float(size_spec[1]) * H)))
    else:
        sf = float(wg.get("size_frac", 0.28 if H > W else 0.22))
        if kind == "gauge":
            w_px = max(120, int(round(sf * min(W, H) * 1.15)))
            h_px = max(90, int(round(w_px * 0.78)))
        else:
            orient = wg.get("orientation", "vertical")
            if orient == "horizontal":
                w_px = max(140, int(round(sf * W * 1.15)))
                h_px = max(64, int(round(w_px * 0.34)))
            else:
                h_px = max(140, int(round(sf * H * 1.05)))
                w_px = max(72, int(round(h_px * 0.48)))

    label = str(wg.get("label") or "")
    low_label = str(wg.get("low_label") or "")
    high_label = str(wg.get("high_label") or "")
    orient = wg.get("orientation", "vertical")
    base_col = wg.get("color", "#1E5A8A" if kind == "meter" else "#2E7D32")
    danger_col = wg.get("danger_color", "#C62828")
    thresh = float(wg.get("threshold", wg.get("danger_from", 0.75)))

    ckey = (kind, w_px, h_px, label, low_label, high_label, orient, base_col, danger_col, round(thresh, 2), font_path)
    if ckey not in _widget_cache:
        cream = (245, 239, 228, 245)  # #F5EFE4
        ink = (34, 34, 34, 255)       # #222222
        sw_line = max(2, int(round(min(w_px, h_px) * 0.025)))
        pil_im = Image.new("RGBA", (w_px, h_px), (0, 0, 0, 0))
        d = ImageDraw.Draw(pil_im, "RGBA")
        rad_box = max(10, int(round(min(w_px, h_px) * 0.12)))
        d.rounded_rectangle([2, 2, w_px - 3, h_px - 3], radius=rad_box, fill=cream, outline=ink, width=sw_line)

        if kind == "gauge":
            gcx = w_px // 2
            gcy = int(h_px * 0.74)
            gr = int(min(w_px * 0.38, h_px * 0.54))
            # Outer dial arc + danger zone arc
            bbox = [gcx - gr, gcy - gr, gcx + gr, gcy + gr]
            d.arc(bbox, start=180, end=360, fill=ink, width=max(3, sw_line + 1))
            d_ang = int(round(180 + 180 * thresh))
            d.arc(bbox, start=d_ang, end=360, fill=hex2rgb(danger_col) + (255,), width=max(4, sw_line + 2))
            # Tick marks
            for ti in range(9):
                ang = math.pi * (1.0 - ti / 8.0)
                r0 = gr * (0.80 if ti % 2 == 0 else 0.86)
                r1 = gr * 0.97
                p0 = (gcx + r0 * math.cos(ang), gcy - r0 * math.sin(ang))
                p1 = (gcx + r1 * math.cos(ang), gcy - r1 * math.sin(ang))
                d.line([p0, p1], fill=ink, width=max(2, sw_line if ti % 2 == 0 else 1))
            if label:
                f_px = max(12, int(round(h_px * 0.12)))
                fnt = get_font(font_path, f_px)
                tw = fnt.getlength(label)
                d.text((gcx - tw / 2, int(h_px * 0.07)), label, font=fnt, fill=ink)
        else:
            pad_x = max(12, int(w_px * 0.14))
            pad_y = max(12, int(h_px * 0.16))
            f_px = max(11, int(round(min(w_px, h_px) * 0.13)))
            fnt = get_font(font_path, f_px)
            if orient == "horizontal":
                bx0, bx1 = pad_x, w_px - pad_x
                by0, by1 = int(h_px * 0.40), int(h_px * 0.68)
                d.rounded_rectangle([bx0, by0, bx1, by1], radius=6, fill=(230, 222, 208, 255), outline=ink, width=sw_line)
                if label:
                    tw = fnt.getlength(label)
                    d.text(((w_px - tw) / 2, int(h_px * 0.10)), label, font=fnt, fill=ink)
                if low_label:
                    d.text((bx0, int(h_px * 0.72)), low_label, font=fnt, fill=ink)
                if high_label:
                    hw = fnt.getlength(high_label)
                    d.text((bx1 - hw, int(h_px * 0.72)), high_label, font=fnt, fill=hex2rgb(danger_col) + (255,))
            else:
                bx0, bx1 = int(w_px * 0.28), int(w_px * 0.58)
                by0, by1 = pad_y + (f_px + 4 if label else 0), h_px - pad_y
                d.rounded_rectangle([bx0, by0, bx1, by1], radius=6, fill=(230, 222, 208, 255), outline=ink, width=sw_line)
                if label:
                    tw = fnt.getlength(label)
                    d.text(((w_px - tw) / 2, 6), label, font=fnt, fill=ink)
                if high_label:
                    d.text((bx1 + 6, by0), high_label, font=fnt, fill=hex2rgb(danger_col) + (255,))
                if low_label:
                    d.text((bx1 + 6, by1 - f_px - 2), low_label, font=fnt, fill=ink)

        _widget_cache[ckey] = np.array(pil_im)

    base_rgba = _widget_cache[ckey].copy()
    ink_bgr = (34, 34, 34, 255)
    fill_rgb = hex2rgb(danger_col if norm_v >= thresh else base_col)
    fill_rgba = fill_rgb + (240,)

    if kind == "gauge":
        gcx = w_px // 2
        gcy = int(h_px * 0.74)
        gr = int(min(w_px * 0.38, h_px * 0.54))
        ang = math.pi * (1.0 - norm_v)
        n_len = gr * 0.84
        tip = (int(round(gcx + n_len * math.cos(ang))), int(round(gcy - n_len * math.sin(ang))))
        perp_x = -math.sin(ang) * max(3.0, gr * 0.055)
        perp_y = -math.cos(ang) * max(3.0, gr * 0.055)
        poly = np.array([
            [int(round(gcx + perp_x)), int(round(gcy + perp_y))],
            [tip[0], tip[1]],
            [int(round(gcx - perp_x)), int(round(gcy - perp_y))],
        ], dtype=np.int32)
        cv2.fillPoly(base_rgba, [poly], fill_rgba, cv2.LINE_AA)
        cv2.polylines(base_rgba, [poly], True, ink_bgr, max(1, w_px // 90), cv2.LINE_AA)
        cv2.circle(base_rgba, (gcx, gcy), max(4, int(gr * 0.09)), ink_bgr, -1, cv2.LINE_AA)
        unit = str(wg.get("unit") or "")
        if wg.get("show_value", bool(unit)):
            v_str = f"{int(round(val))}{unit}" if abs(max_v - min_v) >= 5 else f"{val:.1f}{unit}"
            cv2.putText(base_rgba, v_str, (gcx - len(v_str) * 5, min(h_px - 8, gcy + max(14, int(h_px * 0.16)))),
                        cv2.FONT_HERSHEY_SIMPLEX, max(0.42, h_px / 220.0), ink_bgr, max(1, h_px // 90), cv2.LINE_AA)
    else:
        pad_x = max(12, int(w_px * 0.14))
        pad_y = max(12, int(h_px * 0.16))
        f_px = max(11, int(round(min(w_px, h_px) * 0.13)))
        if orient == "horizontal":
            bx0, bx1 = pad_x + 3, w_px - pad_x - 3
            by0, by1 = int(h_px * 0.40) + 3, int(h_px * 0.68) - 3
            fx = int(round(bx0 + (bx1 - bx0) * norm_v))
            if fx > bx0:
                cv2.rectangle(base_rgba, (bx0, by0), (fx, by1), fill_rgba, -1)
            # Indicator triangle above bar
            tri = np.array([[fx, by0 - 2], [fx - 5, by0 - 10], [fx + 5, by0 - 10]], dtype=np.int32)
            cv2.fillPoly(base_rgba, [tri], ink_bgr, cv2.LINE_AA)
        else:
            bx0, bx1 = int(w_px * 0.28) + 3, int(w_px * 0.58) - 3
            by0, by1 = pad_y + (f_px + 4 if label else 0) + 3, h_px - pad_y - 3
            fy = int(round(by1 - (by1 - by0) * norm_v))
            if fy < by1:
                cv2.rectangle(base_rgba, (bx0, fy), (bx1, by1), fill_rgba, -1)
            # Indicator triangle to the left of bar
            tri = np.array([[bx0 - 2, fy], [bx0 - 10, fy - 5], [bx0 - 10, fy + 5]], dtype=np.int32)
            cv2.fillPoly(base_rgba, [tri], ink_bgr, cv2.LINE_AA)

    pm = premult(base_rgba)
    cx, cy = wg.get("pos", [0.5, 0.35])
    blit(canvas, pm, cx * W - w_px / 2.0, cy * H - h_px / 2.0, alpha=alpha)


def draw_overlay(canvas, ov, local_t, font_path, W, H):
    """Render procedural PIL overlays: 'speech_bubble', 'parchment_card', or 'slam_stamp'."""
    t0 = float(ov.get("at", 0.0))
    hold = float(ov.get("hold", 1.8))
    tau = local_t - t0
    if tau < 0.0 or tau > hold + 0.14:
        return

    kind = ov.get("kind", "parchment_card")
    px = max(16, int(round(H * float(ov.get("size_frac", 0.044 if H > W else 0.048)))))
    text = str(ov.get("text", ""))

    # Optional ticking counter (e.g. "DAY {val}" from_val=1 -> to_val=8)
    if "from_val" in ov and "to_val" in ov:
        tick_dur = max(0.1, float(ov.get("tick_dur", hold * 0.75)))
        u_t = ease_out_cubic(c01(tau / tick_dur))
        val = int(round(lerp(float(ov["from_val"]), float(ov["to_val"]), u_t)))
        text = text.replace("{val}", f"{val:,}") if "{val}" in text else f"{text} {val:,}".strip()

    if kind == "slam_stamp":
        u_s = c01(tau / 0.11)
        sc = lerp(2.1, 1.0, ease_out_cubic(u_s))
        alpha = c01(tau / 0.04) * (1.0 - c01((tau - hold) / 0.12))
        rot = float(ov.get("rot", -7.0))
        col = ov.get("color", "#C62828")
        ckey = (kind, text, int(px * 1.15), col, font_path)
        if ckey not in _overlay_cache:
            _overlay_cache[ckey] = render_text(text, font_path, int(px * 1.15), color=col, chip=(244, 239, 230, 235), stroke_fill=col, stroke_width=2)
        simg = _overlay_cache[ckey]
    elif kind == "speech_bubble":
        p = ease_out_back(c01(tau / 0.14))
        sc = 0.70 + 0.30 * p
        alpha = c01(tau / 0.05) * (1.0 - c01((tau - hold) / 0.12))
        rot = 0.0
        ckey = (kind, text, px, "#1E1E1E", font_path)
        if ckey not in _overlay_cache:
            _overlay_cache[ckey] = render_text(text, font_path, px, color="#1E1E1E", chip=(250, 246, 238, 242))
        simg = _overlay_cache[ckey]
    else:  # parchment_card
        p = ease_out_back(c01(tau / 0.14))
        sc = 0.80 + 0.20 * p
        alpha = c01(tau / 0.05) * (1.0 - c01((tau - hold) / 0.12))
        rot = float(ov.get("rot", 0.0))
        ckey = (kind, text, px, "#231F20", font_path)
        if ckey not in _overlay_cache:
            _overlay_cache[ckey] = render_text(text, font_path, px, color="#231F20", chip=(244, 236, 220, 240))
        simg = _overlay_cache[ckey]

    sh, sw = simg.shape[:2]
    out_img, ax, ay = xform(simg, sw * sc, sh * sc, [0.5, 0.5], angle=rot)
    cx, cy = ov.get("pos", [0.5, 0.18])
    blit(canvas, out_img, cx * W - ax, cy * H - ay, alpha=alpha)


# ------------------------------------------------------------------ transitions
def tr_crossfade(a, b, u):
    return cv2.addWeighted(a, 1 - u, b, u, 0)


def tr_wipe(a, b, u, band=None):
    """Dark-edge directional wipe, left -> right."""
    H, W = a.shape[:2]
    band = band or max(8, W // 90)
    x = int(ease_in_out_cubic(u) * (W + band))
    out = a.copy()
    out[:, :max(0, min(x, W))] = b[:, :max(0, min(x, W))]
    e0, e1 = max(0, x - band), min(W, x)
    if e1 > e0:
        out[:, e0:e1] = (out[:, e0:e1].astype(np.float32) * 0.35).astype(np.uint8)
    return out


def tr_pan(a, b, u):
    """Endless-paper rightward camera pan: outgoing slides left, incoming enters from the right."""
    H, W = a.shape[:2]
    off = int(ease_in_out_cubic(u) * W)
    out = np.empty_like(a)
    out[:, :W - off] = a[:, off:]
    out[:, W - off:] = b[:, :off]
    return out


def tr_whip_pan(a, b, u, blur_k=21):
    """Snappy horizontal whip-pan with 1D directional motion blur (~0.12s)."""
    H, W = a.shape[:2]
    e = ease_in_out_cubic(u)
    off = int(e * W)
    out = np.empty_like(a)
    out[:, :W - off] = a[:, off:]
    out[:, W - off:] = b[:, :off]
    # Peak motion blur at mid-transition (u = 0.5)
    strength = math.sin(math.pi * c01(u))
    k = max(3, int(round(blur_k * strength)) | 1)
    if k >= 3 and strength > 0.15:
        kernel = np.zeros((1, k), dtype=np.float32)
        kernel[0, :] = 1.0 / k
        out = cv2.filter2D(out, -1, kernel)
    return out


TRANSITIONS = {"crossfade": tr_crossfade, "wipe": tr_wipe, "pan": tr_pan, "whip_pan": tr_whip_pan}


def apply_plate_fx(img, plate_fx):
    """Apply optional background blur and soothing day/dusk/night tint to Layer 1 plate."""
    if not plate_fx:
        return img
    out = img.copy()
    blur = int(plate_fx.get("blur", 0))
    if blur >= 3:
        k = blur | 1
        out = cv2.GaussianBlur(out, (k, k), 0)
    tint = plate_fx.get("tint")
    if tint:
        presets = {
            "dusk": (1.06, 0.92, 0.84),
            "night": (0.68, 0.74, 0.90),
            "warm": (1.05, 1.01, 0.92),
            "cool": (0.92, 0.97, 1.06),
        }
        if isinstance(tint, str) and tint.lower() in presets:
            mult = np.array(presets[tint.lower()], dtype=np.float32)
            out = np.clip(out.astype(np.float32) * mult, 0, 255).astype(np.uint8)
        elif isinstance(tint, str) and tint.startswith("#"):
            tcol = np.array(hex2rgb(tint), dtype=np.float32)
            amt = float(plate_fx.get("tint_alpha", 0.22))
            out = np.clip(out.astype(np.float32) * (1.0 - amt) + tcol * amt, 0, 255).astype(np.uint8)
    return out


def cam_shake_offset(shakes, local_t, H):
    """Compute (dx_norm, dy_norm) camera shake offset from timestamped camera.shakes[]."""
    if not shakes:
        return 0.0, 0.0
    dx, dy = 0.0, 0.0
    for idx, sh in enumerate(shakes):
        at = float(sh.get("at", 0.0))
        dur = max(0.05, float(sh.get("dur", 0.22)))
        tau = local_t - at
        if 0.0 <= tau <= dur:
            decay = 1.0 - (tau / dur)
            amp = float(sh.get("amp_px", 7.0)) * (H / 720.0) / max(H, 1)
            dx += decay * amp * math.sin(2 * math.pi * 28.0 * tau + idx)
            dy += decay * amp * math.cos(2 * math.pi * 23.0 * tau + idx)
    return dx, dy


# ------------------------------------------------------------------ actor motion
def _bez(p0, c, p1, e):
    if c is None:
        return lerp(p0[0], p1[0], e), lerp(p0[1], p1[1], e)
    q = 1 - e
    return (q * q * p0[0] + 2 * q * e * c[0] + e * e * p1[0], q * q * p0[1] + 2 * q * e * c[1] + e * e * p1[1])


def _bez_len(p0, c, p1, steps=10):
    if c is None:
        return math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    total, prev = 0.0, p0
    for k in range(1, steps + 1):
        pt = _bez(p0, c, p1, k / steps)
        total += math.hypot(pt[0] - prev[0], pt[1] - prev[1])
        prev = pt
    return total


def eval_actor(a, t, actors, sprites, H, W=None, _visited=None):
    """Per-frame state of one actor at scene-local time t. Returns dict (visible False -> skip)."""
    cls = a["class"]
    px = H / 720.0
    st = dict(wx=a.get("wx", 0.5), wy=a.get("wy", 0.5), scale=a.get("scale", 1.0), sx=1.0, sy=1.0,
              angle=a.get("angle", 0.0), yoff=0.0, rise_frac=0.0, alpha=1.0, flip=bool(a.get("flip", False)),
              frame=0, visible=True, shadow_k=1.0, moving=False, disint=None, land_t=None,
              sprite_override=None, anchor_override=None, clip_ground=False)
    spr = sprites.get(a.get("sprite"), {})
    if cls == "STATIC_WORLD":
        pass
    elif cls in ("FORMATION_ENTER", "FORMATION_DROP"):
        t0 = a.get("enter_at", 0.0)
        D = a.get("drop_dur", a.get("enter_dur", 0.35))
        style = a.get("enter_style", "drop_in" if cls == "FORMATION_DROP" else "rise_up")
        if style == "drop_in":
            st["land_t"] = t0 + D
        if t < t0:
            st["visible"] = False
        else:
            u = (t - t0) / max(D, 1e-4)
            if style == "drop_in":
                if u < 1:
                    st.update(yoff=-180 * px * (1 - u * u), sx=1 - 0.03 * u, sy=1 + 0.06 * u,
                              alpha=min(1.0, u * 6), shadow_k=u * u)
                else:
                    tau = t - t0 - D
                    s = math.exp(-8 * tau) * math.cos(18 * tau)
                    st.update(sx=1 + 0.10 * s, sy=1 - 0.12 * s)
            elif style == "rise_up":
                if u < 1:
                    e = ease_out_back(u, s=1.15)
                    st["rise_frac"] = 1.0 - e
                    st["clip_ground"] = True
                    st["shadow_k"] = ease_out_cubic(c01(u))
                    st["alpha"] = min(1.0, u * 8.0)
                else:
                    tau = t - t0 - D
                    s = math.exp(-9 * tau) * math.cos(16 * tau)
                    st.update(sx=1 + 0.04 * s, sy=1 - 0.05 * s)
            elif style == "paper_unfold":
                st["anchor_override"] = [0.5, 1.0]
                if u < 1:
                    e = ease_out_back(u, s=1.45)
                    st["sy"] = max(0.02, e)
                    st["sx"] = 1.0 + 0.04 * (1.0 - c01(u))
                    st["alpha"] = min(1.0, u * 5.0)
                    st["shadow_k"] = c01(u)
                else:
                    tau = t - t0 - D
                    s = math.exp(-9 * tau) * math.cos(16 * tau)
                    st["sy"] = 1.0 - 0.04 * s
            elif style == "slide_in":
                side = a.get("from_side", "left")
                start_wx = -0.22 if side == "left" else 1.22
                if u < 1:
                    e = ease_out_cubic(u)
                    st["wx"] = lerp(start_wx, a.get("wx", 0.5), e)
                    tilt_sign = 1.0 if side == "left" else -1.0
                    st["angle"] += tilt_sign * 5.0 * (1.0 - e) * math.sin(math.pi * c01(u))
                    st["shadow_k"] = e
            elif style == "pop_scale":
                if u < 1:
                    e = max(0.02, ease_out_back(u, s=1.8))
                    st["sx"] = e
                    st["sy"] = e
                    st["alpha"] = min(1.0, u * 6.0)
                    st["shadow_k"] = c01(e)
    elif cls == "POSE_SEQUENCE":
        poses = sorted(a.get("poses") or [], key=lambda p: p.get("at", 0.0))
        active_pose = None
        for p in poses:
            if t >= p.get("at", 0.0):
                active_pose = p
        if active_pose is None and poses:
            active_pose = poses[0]
        if active_pose:
            if active_pose.get("sprite"):
                st["sprite_override"] = active_pose["sprite"]
            if "flip" in active_pose:
                st["flip"] = bool(active_pose["flip"])
            tau = t - active_pose.get("at", 0.0)
            if 0.0 <= tau <= 0.10:
                s_pop = math.sin(math.pi * (tau / 0.10))
                st["sx"] = 1.0 + 0.07 * s_pop
                st["sy"] = 1.0 - 0.06 * s_pop
        st["yoff"] += 2.0 * px * math.sin(2 * math.pi * 0.55 * t + a.get("phase", 0.0))
    elif cls == "STEP_WALK":
        p0, p1 = a.get("p0"), a.get("p1")
        walk_sprites = a.get("walk_sprites") or ([a["sprite"]] if a.get("sprite") else [])
        if p0 and p1:
            t0, t1 = a["t0"], a["t1"]
            u = c01((t - t0) / max(t1 - t0, 1e-6))
            ease_fn = EASES.get(a.get("ease", "linear"), ease_linear)
            e = ease_fn(u)
            st["wx"], st["wy"] = _bez(p0, a.get("ctrl"), p1, e)
            st["scale"] = lerp(a.get("s0", st["scale"]), a.get("s1", st["scale"]), e)
            st["moving"] = 0 < u < 1
            total_len = max(1e-4, _bez_len(p0, a.get("ctrl"), p1))
            dist = total_len * e
            stride = max(1e-4, float(a.get("stride", 0.08)))
            if walk_sprites:
                if st["moving"]:
                    idx = int((dist / stride) * len(walk_sprites)) % len(walk_sprites)
                    chosen = walk_sprites[idx]
                else:
                    chosen = a.get("idle_sprite") or (walk_sprites[-1] if u >= 1 else walk_sprites[0])
                st["sprite_override"] = chosen
                spr = sprites.get(chosen, spr)
            if st["moving"]:
                hop_px = float(a.get("hop_px", 5.5))
                st["yoff"] = -abs(math.sin(math.pi * (dist / max(stride * 0.5, 1e-4)))) * hop_px * px
            else:
                st["yoff"] = 1.5 * px * math.sin(2 * math.pi * 0.5 * t + a.get("phase", 0.0))
            if e < 0.99:
                nx, ny = _bez(p0, a.get("ctrl"), p1, min(1.0, e + 0.01))
                dx = nx - st["wx"]
            else:
                px_b, py_b = _bez(p0, a.get("ctrl"), p1, max(0.0, e - 0.01))
                dx = st["wx"] - px_b
            if abs(dx) > 1e-5 and spr.get("facing") in ("left", "right"):
                st["flip"] = (dx < 0) == (spr["facing"] == "right")
            if a.get("exit_after") and u >= 1:
                st["visible"] = False
    elif cls == "PROP_REACT":
        rstyle = a.get("react_style", "bob")
        trig = float(a.get("trigger_at", a.get("enter_at", 0.0)))
        if rstyle == "bob":
            amp = float(a.get("amp_px", 4.0))
            freq = float(a.get("freq", 0.8))
            st["yoff"] += amp * px * math.sin(2 * math.pi * freq * t + a.get("phase", 0.0))
        elif rstyle == "beat_pop":
            tau = t - trig
            if 0.0 <= tau <= 0.36:
                s = math.exp(-10.0 * tau) * math.sin(24.0 * tau)
                st["sx"] = 1.0 + 0.22 * s
                st["sy"] = 1.0 + 0.22 * s
                st["yoff"] -= 5.0 * px * max(0.0, s)
            else:
                st["yoff"] += 1.5 * px * math.sin(2 * math.pi * 0.6 * t)
        elif rstyle == "shake":
            sdur = float(a.get("shake_dur", 0.42))
            tau = t - trig
            if 0.0 <= tau <= sdur:
                decay = 1.0 - (tau / max(sdur, 1e-4))
                st["angle"] += decay * float(a.get("shake_deg", 6.0)) * math.sin(2 * math.pi * 18.0 * tau)
                st["wx"] += decay * float(a.get("shake_wx", 0.008)) * math.sin(2 * math.pi * 22.0 * tau)
        elif rstyle == "slide_in":
            sdur = float(a.get("enter_dur", a.get("drop_dur", 0.40)))
            side = a.get("from_side", "left")
            start_wx = -0.20 if side == "left" else 1.20
            if t < trig:
                st["visible"] = False
            else:
                u = c01((t - trig) / max(sdur, 1e-4))
                if u < 1.0:
                    e = ease_out_cubic(u)
                    st["wx"] = lerp(start_wx, a.get("wx", 0.5), e)
                    tilt_sign = 1.0 if side == "left" else -1.0
                    st["angle"] += tilt_sign * 4.5 * (1.0 - e) * math.sin(math.pi * u)
                    st["shadow_k"] = e
                else:
                    st["yoff"] += 2.0 * px * math.sin(2 * math.pi * 0.6 * (t - trig))
    elif cls in ("PATH_MOVE", "SPRITE_SHEET_4"):
        p0, p1 = a.get("p0"), a.get("p1")
        if p0 and p1:
            t0, t1 = a["t0"], a["t1"]
            u = c01((t - t0) / max(t1 - t0, 1e-6))
            ease_fn = EASES[a.get("ease", "ease_out_cubic")]
            e = ease_fn(u)
            st["wx"], st["wy"] = _bez(p0, a.get("ctrl"), p1, e)
            st["scale"] = lerp(a.get("s0", st["scale"]), a.get("s1", st["scale"]), e)
            st["moving"] = 0 < u < 1
            if st["moving"] and cls == "PATH_MOVE":
                default_bounce = 0.0 if a.get("orient_to_path") else 1.5
                st["yoff"] = a.get("bounce_px", default_bounce) * px * math.sin(2 * math.pi * 7 * t)
            if a.get("exit_after") and u >= 1:
                st["visible"] = False
            if "flip" not in a and spr.get("facing") in ("left", "right") and p1[0] != p0[0]:
                st["flip"] = (p1[0] < p0[0]) == (spr["facing"] == "right")
            if a.get("orient_to_path"):
                if e < 0.99:
                    nx, ny = _bez(p0, a.get("ctrl"), p1, min(1.0, e + 0.01))
                    dx, dy = nx - st["wx"], ny - st["wy"]
                else:
                    px_b, py_b = _bez(p0, a.get("ctrl"), p1, max(0.0, e - 0.01))
                    dx, dy = st["wx"] - px_b, st["wy"] - py_b
                dx_px = dx * (W if W is not None else H)
                dy_px = dy * H
                if abs(dx_px) > 1e-4 or abs(dy_px) > 1e-4:
                    facing = spr.get("facing")
                    if facing == "left":
                        if dx_px <= 0:
                            st["flip"] = False
                            st["angle"] = math.degrees(math.atan2(-dy_px, -dx_px))
                        else:
                            st["flip"] = True
                            st["angle"] = math.degrees(math.atan2(dy_px, dx_px))
                    else:
                        if dx_px >= 0:
                            st["flip"] = False
                            st["angle"] = math.degrees(math.atan2(dy_px, dx_px))
                        else:
                            st["flip"] = True
                            st["angle"] = math.degrees(math.atan2(-dy_px, -dx_px))
        if cls == "SPRITE_SHEET_4":
            st["frame"] = int(t * a.get("fps", 8)) % 4
    elif cls == "ROTATE_CENTER":
        st["angle"] = a.get("deg_per_sec", 90) * t + a.get("phase", 0)
        par = a.get("parent")
        if par and par["id"] in actors:
            ps = eval_actor(actors[par["id"]], t, actors, sprites, H, W=W)
            ox = -par["offset"][0] if ps["flip"] else par["offset"][0]
            st["wx"] = ps["wx"] + ox * ps["scale"]
            st["wy"] = ps["wy"] + par["offset"][1] * ps["scale"]
            st["scale"] = ps["scale"] * a.get("scale", 1.0)
            st["yoff"] = ps["yoff"]
            st["visible"] = ps["visible"]
    elif cls == "SWAY_BOTTOM":
        st["angle"] = a.get("amp_deg", 2.0) * math.sin(2 * math.pi * a.get("freq", 0.4) * t + a.get("phase", 0))
    elif cls == "DISINTEGRATE":
        dstyle = a.get("disint_style", "shatter_fall")
        st["disint"] = dict(start=a["start_at"], t_rel=t - a["start_at"], style=dstyle,
                            fold_deg=float(a.get("fold_deg", 18.0)))
    elif cls == "KEYFRAME_TRACK":
        keys = sorted(a.get("keys") or [], key=lambda k: k["t"])
        if keys:
            if t < keys[0]["t"] and a.get("hide_before_start", False):
                st["visible"] = False
            elif t <= keys[0]["t"]:
                k0 = keys[0]
                st.update(
                    wx=k0.get("wx", st["wx"]), wy=k0.get("wy", st["wy"]),
                    scale=k0.get("scale", st["scale"]), sx=k0.get("sx", 1.0), sy=k0.get("sy", 1.0),
                    angle=k0.get("rot", k0.get("angle", st["angle"])), alpha=k0.get("alpha", 1.0),
                )
            elif t >= keys[-1]["t"]:
                k1 = keys[-1]
                st.update(
                    wx=k1.get("wx", st["wx"]), wy=k1.get("wy", st["wy"]),
                    scale=k1.get("scale", st["scale"]), sx=k1.get("sx", 1.0), sy=k1.get("sy", 1.0),
                    angle=k1.get("rot", k1.get("angle", st["angle"])), alpha=k1.get("alpha", 1.0),
                )
                if a.get("idle_bob"):
                    st["yoff"] += float(a["idle_bob"]) * px * math.sin(2 * math.pi * 0.75 * t)
                if a.get("idle_sway"):
                    st["angle"] += float(a["idle_sway"]) * math.sin(2 * math.pi * 0.55 * t)
            else:
                for ka, kb in zip(keys[:-1], keys[1:]):
                    if ka["t"] <= t <= kb["t"]:
                        u = (t - ka["t"]) / max(kb["t"] - ka["t"], 1e-6)
                        e = EASES.get(kb.get("ease", "ease_in_out_cubic"), ease_in_out_cubic)(u)
                        st["wx"] = lerp(ka.get("wx", st["wx"]), kb.get("wx", st["wx"]), e)
                        st["wy"] = lerp(ka.get("wy", st["wy"]), kb.get("wy", st["wy"]), e)
                        st["scale"] = lerp(ka.get("scale", st["scale"]), kb.get("scale", st["scale"]), e)
                        st["sx"] = lerp(ka.get("sx", 1.0), kb.get("sx", 1.0), e)
                        st["sy"] = lerp(ka.get("sy", 1.0), kb.get("sy", 1.0), e)
                        st["angle"] = lerp(ka.get("rot", ka.get("angle", st["angle"])), kb.get("rot", kb.get("angle", st["angle"])), e)
                        st["alpha"] = lerp(ka.get("alpha", 1.0), kb.get("alpha", 1.0), e)
                        st["moving"] = True
                        break
            if st["alpha"] <= 0.01:
                st["visible"] = False

    # Generic attach_to parent pinning (works on any actor class, cycle-guarded)
    att = a.get("attach_to")
    if att and isinstance(att, dict) and att.get("id") in actors and att["id"] != a.get("id"):
        vis = set(_visited) if _visited is not None else set()
        if a.get("id") is not None:
            vis.add(a["id"])
        if att["id"] not in vis:
            vis.add(att["id"])
            ps = eval_actor(actors[att["id"]], t, actors, sprites, H, W=W, _visited=vis)
            off = att.get("offset", [0.0, 0.0])
            ox = -off[0] if ps["flip"] else off[0]
            st["wx"] = ps["wx"] + ox * ps["scale"]
            st["wy"] = ps["wy"] + off[1] * ps["scale"]
            st["yoff"] += ps["yoff"]
            st["visible"] = st["visible"] and ps["visible"]
    return st


def chunk_params(a, seed):
    cols, rows = a.get("grid", [3, 3])
    rng = np.random.default_rng(zlib.crc32(a["id"].encode()) + seed)
    dstyle = a.get("disint_style", "shatter_fall")
    out = []
    for j in range(rows):
        for i in range(cols):
            cx_f = (i + 0.5) / cols - 0.5
            cy_f = (j + 0.5) / rows - 0.5
            if dstyle == "scatter_out" or a.get("order", "top_down") == "center_out":
                d = math.hypot(cx_f, cy_f) / 0.71
            else:
                d = (j + rng.uniform(0, 0.6)) / max(rows, 1)
            mag = max(0.08, math.hypot(cx_f, cy_f))
            rx = (cx_f / mag) * rng.uniform(0.22, 0.45)
            ry = (cy_f / mag) * rng.uniform(0.22, 0.45) - 0.12
            out.append(dict(i=i, j=j, delay=c01(d) * DISINT_SPREAD,
                            omega=rng.choice([-1, 1]) * rng.uniform(45, 120),
                            vx=rng.uniform(-0.06, 0.06), rx=rx, ry=ry))
    return cols, rows, out


def draw_disint(canvas, spr, ax, ay, bx, by, t_rel, grid_params, H, W, style="shatter_fall", fold_deg=18.0, seed=1):
    cols, rows, params = grid_params
    h, w = spr.shape[:2]
    if style == "collapse_fold":
        total = DISINT_SPREAD * 0.5 + DISINT_FALL * 0.85
        u = c01(t_rel / max(total, 1e-4))
        alpha = 1.0 - c01((u - 0.72) / 0.28)
        if alpha <= 0.0:
            return
        e = ease_in_cubic(u)
        sy = max(0.03, 1.0 - e)
        tilt = fold_deg * e
        img, ax2, ay2 = xform(spr, w, h, [ax / max(w, 1), ay / max(h, 1)], angle=tilt, sx=1.0, sy=sy)
        blit(canvas, img, bx - ax2, by - ay2, alpha=alpha)
        if 0.15 <= u <= 0.98:
            draw_puff(canvas, bx, by, (u - 0.15) / 0.83, size_px=max(16, w * 0.32), seed=seed)
        return

    xtl, ytl = bx - ax, by - ay
    g = (1.1 if style == "scatter_out" else 2.4) * H
    for p in params:
        x0, x1 = int(p["i"] * w / cols), int((p["i"] + 1) * w / cols)
        y0, y1 = int(p["j"] * h / rows), int((p["j"] + 1) * h / rows)
        piece = spr[y0:y1, x0:x1]
        if piece.shape[0] == 0 or piece.shape[1] == 0 or piece[..., 3].max() == 0:
            continue
        delay = p["delay"] * (0.35 if style == "scatter_out" else 1.0)
        tau = t_rel - delay
        if tau <= 0:
            blit(canvas, piece, xtl + x0, ytl + y0)
            continue
        alpha = 1 - c01((tau - (DISINT_FALL - 0.4)) / 0.4)
        if alpha <= 0:
            continue
        cx, cy = (x1 - x0) / 2, (y1 - y0) / 2
        img, (ax2, ay2) = rotate_pm(piece, p["omega"] * tau, (cx, cy))
        if style == "scatter_out":
            dx_px = p["rx"] * W * tau
            dy_px = p["ry"] * H * tau + 0.5 * g * tau * tau
        else:
            dx_px = p["vx"] * W * tau
            dy_px = 0.5 * g * tau * tau
        blit(canvas, img, xtl + x0 + cx + dx_px - ax2, ytl + y0 + cy + dy_px - ay2, alpha)


def disint_end(a):
    return a["start_at"] + DISINT_SPREAD + DISINT_FALL


# ------------------------------------------------------------------ script-aligned words & subtitles
_NUM_WORDS = {
    "zero": 0, "oh": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
    "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13,
    "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19,
    "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70,
    "eighty": 80, "ninety": 90,
}
_SCALE_WORDS = {"hundred": 100, "thousand": 1000, "million": 1000000, "billion": 1000000000}


def _clean_tok(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def _parse_spoken_number(tokens, brief_nums=None):
    """Parse spoken English number phrase tokens (without punctuation) -> (numeric_val, is_currency) or (None, False)."""
    if not tokens:
        return None, False
    is_cur = any(t in ("dollar", "dollars", "cent", "cents") for t in tokens)
    num_toks = [
        t for t in tokens
        if t in _NUM_WORDS or t in _SCALE_WORDS or t in ("dollar", "dollars", "cent", "cents", "percent", "and", "point")
    ]
    if len(num_toks) != len(tokens):
        return None, False

    core_tokens = [t for t in tokens if t != "percent"]
    if not core_tokens:
        return None, False

    # Strip trailing currency/percent tokens for decimal ("point") handling like "seven point eight million dollars"
    if "point" in core_tokens:
        if core_tokens.count("point") != 1:
            return None, False
        core = [t for t in core_tokens if t not in ("dollar", "dollars", "cent", "cents")]
        p_idx = core.index("point")
        left_toks = [t for t in core[:p_idx] if t != "and"]
        right_toks = core[p_idx + 1:]
        if not left_toks or not right_toks:
            return None, False
        int_part = _eval_int_words(left_toks)
        if int_part is None:
            return None, False
        mult = 1
        if right_toks[-1] in ("thousand", "million", "billion"):
            mult = _SCALE_WORDS[right_toks[-1]]
            right_toks = right_toks[:-1]
        if not right_toks or any(t in _SCALE_WORDS or t in ("and", "point") for t in right_toks):
            return None, False
        if all(t in _NUM_WORDS and 0 <= _NUM_WORDS[t] <= 9 for t in right_toks):
            frac_str = "".join(str(_NUM_WORDS[t]) for t in right_toks)
        else:
            frac_int = _eval_int_words(right_toks)
            if frac_int is None or frac_int < 0:
                return None, False
            frac_str = str(frac_int)
        val = round(float(f"{int_part}.{frac_str}") * mult, 6)
        if val.is_integer():
            val = int(val)
        return val, is_cur

    # Explicit "dollars"/"dollar" or "cents"/"cent"
    if "dollar" in core_tokens or "dollars" in core_tokens:
        idx = core_tokens.index("dollars") if "dollars" in core_tokens else core_tokens.index("dollar")
        major = _eval_int_words([t for t in core_tokens[:idx] if t != "and"])
        minor_toks = [t for t in core_tokens[idx + 1:] if t not in ("and", "cent", "cents")]
        if major is not None and not minor_toks:
            return major, True
        if major is not None and minor_toks:
            minor = _eval_int_words(minor_toks)
            if minor is not None and 0 <= minor < 100:
                return round(major + minor / 100.0, 2), True
        return None, False
    if "cent" in core_tokens or "cents" in core_tokens:
        idx = core_tokens.index("cents") if "cents" in core_tokens else core_tokens.index("cent")
        minor = _eval_int_words([t for t in core_tokens[:idx] if t != "and"])
        if minor is not None and 0 <= minor < 100 and idx == len(core_tokens) - 1:
            return round(minor / 100.0, 2), True
        return None, False

    # Spoken 4-digit years BEFORE currency shorthand (no scale words / "and" in tail)
    if len(core_tokens) >= 2 and core_tokens[0] in _NUM_WORDS and not any(t in _SCALE_WORDS or t == "and" for t in core_tokens[1:]):
        n0 = _NUM_WORDS[core_tokens[0]]
        if len(core_tokens) == 3 and core_tokens[1] in ("oh", "zero") and core_tokens[2] in _NUM_WORDS and 1 <= _NUM_WORDS[core_tokens[2]] <= 9:
            if 11 <= n0 <= 20:
                return n0 * 100 + _NUM_WORDS[core_tokens[2]], False
        rest_val = _eval_int_words(core_tokens[1:])
        if rest_val is not None:
            # 20 + 10..29 -> 2010..2029 (e.g. "twenty twelve", "twenty twenty", "twenty twenty six")
            if n0 == 20 and 10 <= rest_val <= 29:
                return 2000 + rest_val, False
            # 11..19 + 10..99 -> year (e.g. 1992) unless brief_nums explicitly has $N.CC (and not the year itself)
            if 11 <= n0 <= 19 and 10 <= rest_val <= 99:
                year_candidate = n0 * 100 + rest_val
                cur_candidate = round(n0 + rest_val / 100.0, 2)
                has_cur_in_brief = bool(brief_nums and any(
                    raw.lstrip().startswith("$") and abs(bv - cur_candidate) <= 1e-3
                    for bv, raw in brief_nums
                ))
                has_year_in_brief = bool(brief_nums and any(
                    not raw.lstrip().startswith("$") and abs(bv - year_candidate) <= 1e-3
                    for bv, raw in brief_nums
                ))
                if has_cur_in_brief and not has_year_in_brief:
                    return cur_candidate, True
                return year_candidate, False
            # Spoken currency shorthand when N <= 9 (e.g. "two sixty one" -> $2.61, "three seventeen" -> $3.17)
            if 1 <= n0 <= 9 and 10 <= rest_val <= 99 and "percent" not in tokens:
                return round(n0 + rest_val / 100.0, 2), True

    val = _eval_int_words([t for t in core_tokens if t != "and"])
    return val, is_cur


def _eval_int_words(tokens):
    if not tokens:
        return None
    total, cur = 0, 0
    seen = False
    last_kind = None  # None | 'zero' | 'unit' | 'teen' | 'tens' | 'hundred' | 'scale'
    for t in tokens:
        if t in _NUM_WORDS:
            v = _NUM_WORDS[t]
            if v == 0:
                if last_kind is not None or len(tokens) != 1:
                    return None
                last_kind = "zero"
            elif 1 <= v <= 9:
                if last_kind not in (None, "hundred", "scale", "tens"):
                    return None
                last_kind = "unit"
            elif 10 <= v <= 19:
                if last_kind not in (None, "hundred", "scale"):
                    return None
                last_kind = "teen"
            else:  # 20, 30, ..., 90
                if last_kind not in (None, "hundred", "scale"):
                    return None
                last_kind = "tens"
            cur += v
            seen = True
        elif t == "hundred":
            if last_kind not in (None, "unit", "teen", "scale"):
                return None
            cur = max(1, cur) * 100
            last_kind = "hundred"
            seen = True
        elif t in ("thousand", "million", "billion"):
            if cur == 0 and last_kind != "zero":
                cur = 1
            total += cur * _SCALE_WORDS[t]
            cur = 0
            last_kind = "scale"
            seen = True
        else:
            return None
    return (total + cur) if seen else None


def _format_canonical_num(val, is_cur, brief_nums):
    """Format parsed numeric value using closest canonical brief_text formatting if within tight tolerance."""
    if brief_nums:
        same_cur = [x for x in brief_nums if is_cur == x[1].lstrip().startswith("$")]
        if same_cur:
            best = min(same_cur, key=lambda x: (abs(x[0] - val), -len(x[1])))
            if abs(best[0] - val) <= max(1e-3, 1e-4 * max(abs(val), 1)):
                return best[1]
    if isinstance(val, float) and not val.is_integer():
        return f"${val:,.2f}" if is_cur else f"{val}"
    ival = int(round(val))
    if is_cur:
        if ival >= 1_000_000 and ival % 1_000_000 == 0:
            return f"${ival // 1_000_000}M"
        return f"${ival:,}"
    if 1900 <= ival <= 2099:
        return f"{ival}"
    return f"{ival:,}"


def _extract_brief_facts(brief_text):
    """Extract canonical numbers [(val, str)] and proper nouns {lower: canonical} from topic_brief.md."""
    brief_nums, nouns = [], {}
    if not brief_text:
        return brief_nums, nouns
    num_pat = re.compile(r"\$?\d+(?:,\d{3})*(?:\.\d+)?(?:(?i:\s*(?:thousand|million|billion)\b)|\s*[MBK]\b|k\b)?")
    for m in num_pat.finditer(brief_text):
        raw = m.group(0).strip().rstrip(",.")
        clean = raw.replace("$", "").replace(",", "").strip()
        mult = 1.0
        if clean.lower().endswith("thousand"):
            mult, clean = 1e3, clean[:-8].strip()
        elif clean.lower().endswith("million"):
            mult, clean = 1e6, clean[:-7].strip()
        elif clean.lower().endswith("billion"):
            mult, clean = 1e9, clean[:-7].strip()
        elif clean.endswith("M"):
            mult, clean = 1e6, clean[:-1].strip()
        elif clean.endswith("B"):
            mult, clean = 1e9, clean[:-1].strip()
        elif clean.endswith(("K", "k")):
            mult, clean = 1e3, clean[:-1].strip()
        try:
            brief_nums.append((float(clean) * mult, raw))
        except ValueError:
            pass
    for m in re.finditer(r"\b([A-Z][a-zA-Z'’-]{2,})\b", brief_text):
        w = m.group(1)
        nouns[w.lower()] = w
    return brief_nums, nouns


def align_words_to_script(words, script_text, brief_text=None):
    """Align Whisper words[] timestamps to authoritative script.txt (and topic_brief.md canonical numbers/names).

    Prevents Whisper digit hallucinations (e.g. '$19,100,000' when script says 'nineteen million one hundred dollars')
    and misspelled proper nouns from appearing in subtitles.
    """
    if not words or not script_text:
        return list(words or [])

    brief_nums, brief_nouns = _extract_brief_facts(brief_text)
    raw_script_toks = script_text.split()

    # Build script items: collapse spoken number phrases into single canonical items when followed/surrounded cleanly
    script_items = []
    i = 0
    while i < len(raw_script_toks):
        tok_clean = _clean_tok(raw_script_toks[i])
        if tok_clean in _NUM_WORDS or tok_clean in _SCALE_WORDS:
            j = i + 1
            while j < len(raw_script_toks) and not re.search(r"[.,!?;:]$", raw_script_toks[j - 1]):
                prev_c = _clean_tok(raw_script_toks[j - 1])
                nxt = _clean_tok(raw_script_toks[j])
                if nxt in _NUM_WORDS or nxt in _SCALE_WORDS or nxt in ("dollar", "dollars", "cent", "cents", "percent", "point"):
                    j += 1
                elif nxt == "and" and prev_c in ("hundred", "thousand", "million", "billion", "dollar", "dollars"):
                    j += 1
                else:
                    break
            # Strip trailing "and" / "point"
            while j > i + 1 and _clean_tok(raw_script_toks[j - 1]) in ("and", "point"):
                j -= 1
            span_clean = [_clean_tok(t) for t in raw_script_toks[i:j]]
            is_pct = "percent" in span_clean
            val, is_cur = _parse_spoken_number(span_clean, brief_nums=brief_nums)
            if val is not None and (j - i >= 2 or is_cur or is_pct):
                trail_punct = ""
                m_p = re.search(r"([.,!?;:]+)$", raw_script_toks[j - 1])
                if m_p:
                    trail_punct = m_p.group(1)
                num_str = _format_canonical_num(val, is_cur, brief_nums)
                if is_pct and not num_str.endswith("%"):
                    num_str += "%"
                display = num_str + trail_punct
                cur_alt = None
                if not is_cur and isinstance(val, int) and 1110 <= val <= 1999 and brief_nums:
                    cur_cand = round((val // 100) + (val % 100) / 100.0, 2)
                    if any(raw.lstrip().startswith("$") and abs(bv - cur_cand) <= 1e-3 for bv, raw in brief_nums):
                        cur_alt = _format_canonical_num(cur_cand, True, brief_nums) + trail_punct
                script_items.append({"display": display, "cur_alt": cur_alt, "key": _clean_tok(display), "is_num": True, "val": val})
                i = j
                continue
        disp = raw_script_toks[i]
        cln = _clean_tok(disp)
        if cln in brief_nouns and disp[0].isupper():
            disp = re.sub(r"^[A-Za-z'’-]+", brief_nouns[cln], disp)
        script_items.append({"display": disp, "key": cln, "is_num": False, "val": None})
        i += 1

    # Collapse consecutive Whisper digit fragments (e.g. ["$19", ",100", ",000,"]) or spoken number spans
    w_raw = [{"word": str(w["word"]).strip(), "start": float(w["start"]), "end": float(w["end"])} for w in words]
    w_merged = []
    wi_idx = 0
    while wi_idx < len(w_raw):
        wt = w_raw[wi_idx]["word"]
        tc = _clean_tok(wt)
        is_num_frag = bool(re.match(r"^[$€£¥]?\d[\d,.]*[MBKmbk%]?[.,!?;:]*$", wt) or re.match(r"^[.,]\d+[.,!?;:]*$", wt))
        if is_num_frag:
            st0, en0 = w_raw[wi_idx]["start"], w_raw[wi_idx]["end"]
            acc = wt
            wi_idx += 1
            while wi_idx < len(w_raw):
                nw = w_raw[wi_idx]["word"]
                if re.match(r"^[.,]\d+[.,!?;:]*$", nw) or nw.lower().rstrip(",.") in ("million", "billion", "thousand", "hundred", "dollars", "dollar", "percent"):
                    acc = acc.rstrip(",.") + " " + nw if nw[0].isalpha() else acc.rstrip(",.") + nw
                    en0 = w_raw[wi_idx]["end"]
                    wi_idx += 1
                else:
                    break
            w_merged.append({"word": acc, "start": st0, "end": en0, "_is_num": True})
        elif tc in _NUM_WORDS or tc in _SCALE_WORDS:
            j = wi_idx + 1
            while j < len(w_raw) and not re.search(r"[.,!?;:]$", w_raw[j - 1]["word"]):
                prev_c = _clean_tok(w_raw[j - 1]["word"])
                nxt = _clean_tok(w_raw[j]["word"])
                if nxt in _NUM_WORDS or nxt in _SCALE_WORDS or nxt in ("dollar", "dollars", "cent", "cents", "percent", "point"):
                    j += 1
                elif nxt == "and" and prev_c in ("hundred", "thousand", "million", "billion", "dollar", "dollars"):
                    j += 1
                else:
                    break
            while j > wi_idx + 1 and _clean_tok(w_raw[j - 1]["word"]) in ("and", "point"):
                j -= 1
            span_clean = [_clean_tok(w_raw[k]["word"]) for k in range(wi_idx, j)]
            val, is_cur = _parse_spoken_number(span_clean, brief_nums=brief_nums)
            if val is not None and (j - wi_idx >= 2 or is_cur):
                w_merged.append({
                    "word": " ".join(w_raw[k]["word"] for k in range(wi_idx, j)),
                    "start": w_raw[wi_idx]["start"],
                    "end": w_raw[j - 1]["end"],
                    "_is_num": True,
                })
                wi_idx = j
                continue
            w_merged.append({"word": wt, "start": w_raw[wi_idx]["start"], "end": w_raw[wi_idx]["end"], "_is_num": False})
            wi_idx += 1
        else:
            w_merged.append({"word": wt, "start": w_raw[wi_idx]["start"], "end": w_raw[wi_idx]["end"], "_is_num": False})
            wi_idx += 1

    # Map numeric keys so SequenceMatcher pairs script numbers with Whisper number spans (many-to-one / one-to-many)
    w_match = ["__NUM__" if w["_is_num"] else _clean_tok(w["word"]) for w in w_merged]
    s_match = ["__NUM__" if s["is_num"] else s["key"] for s in script_items]

    def _pick_display(sj, wi=None):
        item = script_items[sj]
        alt = item.get("cur_alt")
        if alt:
            if wi is not None:
                ww = w_merged[wi]["word"]
                if ww.lstrip().startswith("$") or re.search(r"\d+\.\d+", ww):
                    return alt
            if sj > 0 and script_items[sj - 1]["key"] in ("cost", "costs", "paid", "pay", "price", "worth", "spent", "spend", "charged"):
                return alt
        return item["display"]

    sm = difflib.SequenceMatcher(None, w_match, s_match, autojunk=False)
    aligned = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for wi, sj in zip(range(i1, i2), range(j1, j2)):
                aligned.append({
                    "word": _pick_display(sj, wi),
                    "start": round(w_merged[wi]["start"], 3),
                    "end": round(w_merged[wi]["end"], 3),
                })
        elif tag == "replace":
            n_w, n_s = i2 - i1, j2 - j1
            if n_w == n_s:
                for wi, sj in zip(range(i1, i2), range(j1, j2)):
                    aligned.append({
                        "word": _pick_display(sj, wi),
                        "start": round(w_merged[wi]["start"], 3),
                        "end": round(w_merged[wi]["end"], 3),
                    })
            else:
                t0 = w_merged[i1]["start"]
                t1 = w_merged[i2 - 1]["end"]
                weights = [max(1, len(_clean_tok(script_items[sj]["display"]))) for sj in range(j1, j2)]
                tot_w = float(sum(weights))
                acc_w = 0.0
                for sj, wt_len in zip(range(j1, j2), weights):
                    ws = lerp(t0, t1, acc_w / tot_w)
                    acc_w += wt_len
                    we = lerp(t0, t1, acc_w / tot_w)
                    aligned.append({"word": _pick_display(sj, i1 if n_w == 1 else None), "start": round(ws, 3), "end": round(we, 3)})
        elif tag == "insert":
            prev_end = aligned[-1]["end"] if aligned else w_merged[0]["start"]
            next_start = w_merged[i1]["start"] if i1 < len(w_merged) else prev_end + 0.25 * (j2 - j1)
            t0, t1 = prev_end, max(prev_end + 0.05 * (j2 - j1), next_start)
            n_s = j2 - j1
            for k, sj in enumerate(range(j1, j2)):
                aligned.append({
                    "word": _pick_display(sj),
                    "start": round(lerp(t0, t1, k / n_s), 3),
                    "end": round(lerp(t0, t1, (k + 1) / n_s), 3),
                })
        # "delete" drops spurious Whisper fragments not present in script
    return aligned


def build_subtitles_from_words(words, max_words=3, big_tokens=None):
    """Group aligned words[] into 2-to-4-word normal subtitle cues with inline highlight_words[] starting from 0:00."""
    if not words:
        return []
    big_set = {t.lower() for t in (big_tokens or [])}
    subs, buf = [], []

    def flush():
        if not buf:
            return
        text = " ".join(w["word"] for w in buf)
        hl_words = [
            w["word"].strip(".,!?;:\"'")
            for w in buf
            if re.search(r"[\d$%]", w["word"]) or _clean_tok(w["word"]) in big_set
        ]
        entry = {
            "text": text,
            "start": buf[0]["start"],
            "end": buf[-1]["end"],
            "style": "normal",
            "words": list(buf),
        }
        if hl_words:
            entry["highlight_words"] = hl_words
        subs.append(entry)
        buf.clear()

    for w in words:
        buf.append(w)
        ends_sent = bool(re.search(r"[.!?,;:]$", w["word"]))
        if len(buf) >= max_words or (ends_sent and len(buf) >= 2):
            flush()
    flush()
    return subs


# ------------------------------------------------------------------ lip sync
def load_mouth_cues(path):
    import json
    cues = json.load(open(path))["mouthCues"]
    return [c["start"] for c in cues], [c["value"] for c in cues]


def mouth_at(cues, t):
    if not cues:
        return "X"
    starts, vals = cues
    i = max(0, bisect.bisect_right(starts, t) - 1)
    return vals[i]


def blink_times(seed, dur):
    rng = np.random.default_rng(seed)
    t, out = rng.uniform(0.8, 2.0), []
    while t < dur:
        out.append(t)
        t += rng.uniform(2.5, 4.5)
    return out


# ------------------------------------------------------------------ scene timeline + events
def scene_windows(bp):
    """Visual windows. Scene i+1 becomes visible at trans_start; both render during [trans_start, trans_start+dur]."""
    fps = bp["meta"]["fps"]
    sc = bp["scenes"]
    out, vstart = [], snap(sc[0]["start"], fps)
    for i, s in enumerate(sc):
        tr = s.get("transition_out") or {"type": "cut", "dur": 0}
        if i == len(sc) - 1:
            T, d, typ = snap(bp["meta"]["runtime_s"], fps), 0.0, "end"
        else:
            typ = tr.get("type", "cut")
            T = snap(s["end"] + tr.get("offset", 0.0), fps)
            d = 0.0 if typ == "cut" else max(1 / fps, snap(tr.get("dur", 0.14), fps))
        out.append(dict(i=i, id=s["id"], vstart=vstart, trans_start=T, trans_dur=d, type=typ, vend=T + d))
        vstart = T
    return out


def actor_intensity(world_h, scale):
    size = world_h * scale
    return 3 if size >= 0.35 else 2 if size >= 0.15 else 1


def iter_subtitles(bp, wins=None):
    """Yield normalized global subtitle entries from top-level bp['subtitles'] and per-scene scene['subtitles']."""
    wins = wins if wins is not None else scene_windows(bp)
    for sub in bp.get("subtitles", []):
        st_t = float(sub.get("start", 0.0))
        en_t = float(sub.get("end", st_t + float(sub.get("hold", 1.2))))
        yield dict(sub, start=st_t, end=en_t, style=sub.get("style", "normal"))
    for s, w in zip(bp.get("scenes", []), wins):
        v0 = w["vstart"]
        for sub in s.get("subtitles", []):
            st_local = float(sub.get("start", sub.get("at", 0.0)))
            en_local = float(sub.get("end", st_local + float(sub.get("hold", 1.2))))
            yield dict(sub, start=v0 + st_local, end=v0 + en_local, style=sub.get("style", "normal"), scene_id=s["id"])


def derive_events(bp):
    """Frame-snapped events[] for the audio engine, computed from the same blueprint the renderer plays."""
    fps = bp["meta"]["fps"]
    sprites = bp["assets"]["sprites"]
    W = scene_windows(bp)
    ev = []

    def add(t, typ, ref, **kw):
        ev.append(dict(t=round(snap(t, fps), 4), type=typ, ref=ref, **kw))

    prev_present, prev_mood = False, None
    formed = {}
    for s, w in zip(bp["scenes"], W):
        v0 = w["vstart"]
        narr = s.get("narrator") or {}
        present = bool(narr.get("present"))
        if present and not prev_present:
            add(v0, "narrator_enter", narr.get("pose", "narrator"), intensity=1)
        if prev_present and not present:
            add(v0, "narrator_exit", "narrator", intensity=1)
        mood = narr.get("mood")
        if present and prev_mood and mood and mood != prev_mood:
            add(v0, "mood_switch", narr.get("pose", "narrator"), intensity=2, note=mood)
        for pc in narr.get("pose_changes", []):
            if pc.get("mood") and pc["mood"] != mood:
                add(v0 + pc["at"], "mood_switch", pc.get("pose", "narrator"), intensity=2, note=pc["mood"])
                mood = pc["mood"]
        prev_present, prev_mood = present, (mood if present else prev_mood)
        if s.get("chapter_break"):
            add(v0, "chapter_break", s["id"], intensity=2)

        keys = normalize_camera(s.get("camera"), w["vend"] - v0)
        for a0, b0, dz in camera_resets(keys):
            if dz > 0:
                add(v0 + a0, "punch_in", s["id"], intensity=2, duration=round(b0 - a0, 3))

        drops, dis = [], []
        for a in s.get("actors", []):
            cls = a["class"]
            sname = a.get("sprite") or (
                ((a.get("poses") or [{}])[0].get("sprite")) if cls == "POSE_SEQUENCE"
                else (formed.get(a["id"]) if cls == "DISINTEGRATE" else None)
            )
            wh = sprites.get(sname, {}).get("world_h", 0.2)
            if cls in ("FORMATION_ENTER", "FORMATION_DROP"):
                if a.get("sprite"):
                    formed[a["id"]] = a["sprite"]
                dur_e = a.get("drop_dur", a.get("enter_dur", 0.35))
                land = v0 + a.get("enter_at", 0.0) + dur_e
                drops.append((v0 + a.get("enter_at", 0.0), land))
                add(land, "formation_drop", a["id"], wx=a.get("wx", 0.5), wy=a.get("wy", 0.5),
                    scale=round(a.get("scale", 1) * wh, 3),
                    intensity=actor_intensity(wh, a.get("scale", 1)), duration=0.5,
                    note=a.get("enter_style", "drop_in" if cls == "FORMATION_DROP" else "rise_up"))
            elif cls in ("STATIC_WORLD", "POSE_SEQUENCE", "PROP_REACT"):
                psname = a.get("sprite") or (((a.get("poses") or [{}])[0].get("sprite")) if cls == "POSE_SEQUENCE" else None)
                if psname:
                    formed.setdefault(a["id"], psname)
                if cls == "PROP_REACT" and a.get("react_style") in ("beat_pop", "shake", "slide_in"):
                    trig = v0 + float(a.get("trigger_at", a.get("enter_at", 0.0)))
                    add(trig, "prop_react", a["id"], wx=a.get("wx", 0.5), wy=a.get("wy", 0.5),
                        intensity=2, note=a.get("react_style"))
            elif cls in ("PATH_MOVE", "STEP_WALK", "SPRITE_SHEET_4") and a.get("p0") and a.get("p1"):
                add(v0 + a["t0"], "prop_move", a["id"], wx=a["p0"][0], wy=a["p0"][1],
                    scale=round(a.get("s0", a.get("scale", 1)) * wh, 3), wx1=a["p1"][0], wy1=a["p1"][1],
                    scale1=round(a.get("s1", a.get("scale", 1)) * wh, 3),
                    intensity=1 if cls in ("SPRITE_SHEET_4", "STEP_WALK") else 2,
                    duration=round(a["t1"] - a["t0"], 3), note=cls)
            elif cls == "DISINTEGRATE":
                dis.append((v0 + a["start_at"], v0 + disint_end(a)))
                add(v0 + a["start_at"], "disintegration_chunk", a["id"], wx=a.get("wx"), wy=a.get("wy"),
                    scale=round(a.get("scale", 1) * wh, 3), intensity=actor_intensity(wh, a.get("scale", 1)))
        if drops:
            add(min(d[0] for d in drops), "formation_start", s["id"], intensity=2)
            add(max(d[1] for d in drops), "formation_end", s["id"], intensity=1)
        if dis:
            add(min(d[0] for d in dis), "disintegration_start", s["id"], intensity=3 if len(dis) >= 3 else 2,
                duration=round(max(d[1] for d in dis) - min(d[0] for d in dis), 3))
            add(max(d[1] for d in dis), "disintegration_end", s["id"], intensity=2)

        for st in s.get("stamps", []):
            add(v0 + st["at"], "stamp", st["text"], intensity=2, duration=st.get("hold", 1.4))
            if st.get("key_number") or re.search(r"[\d$%]", st["text"]):
                add(v0 + st["at"], "key_number", st["text"], intensity=3)
        for ch in s.get("charts", []):
            add(v0 + ch["at"], "chart_tick", s["id"], intensity=1, note="start")
            add(v0 + ch["at"] + ch.get("dur", 1.0), "chart_tick", s["id"], intensity=1, note="end")
        for wi, wg in enumerate(s.get("widgets", [])):
            wat = float(wg.get("at", 0.0))
            wdur = float(wg.get("dur", 1.2))
            wref = wg.get("id") or wg.get("label") or f"{s['id']}_widget_{wi}"
            add(v0 + wat, "prop_react", wref, intensity=2, note=wg.get("kind", "gauge"))
            add(v0 + wat + wdur, "chart_tick", wref, intensity=1, note=f"{wg.get('kind', 'gauge')}_end")

        if w["type"] != "end":
            tc = w["trans_start"] + w["trans_dur"] / 2
            kind = {"wipe": "wipe", "crossfade": "crossfade", "whip_pan": "wipe"}.get(w["type"], "cut")
            add(tc, kind, s["id"], intensity=2 if w["type"] != "cut" else 1, duration=round(w["trans_dur"], 3),
                note=w["type"] if w["type"] in ("pan", "whip_pan") else None)

    # Inline highlight_words[] (and legacy style='big') emit stamp & key_number events directly
    for sub in iter_subtitles(bp, W):
        hl_words = sub.get("highlight_words") or ([] if not sub.get("accent_word") else [sub["accent_word"]])
        if hl_words or sub.get("style") == "big":
            dur_sub = max(0.2, sub["end"] - sub["start"])
            hl_norm = set()
            for hw in hl_words:
                if not hw:
                    continue
                for tok in str(hw).split():
                    wn = re.sub(r"[^a-z0-9]", "", tok.lower())
                    if wn:
                        hl_norm.add(wn)
            cue_t = sub["start"]
            if hl_norm and sub.get("words"):
                for wobj in sub["words"]:
                    wn = re.sub(r"[^a-z0-9]", "", str(wobj.get("word", "")).lower())
                    if wn in hl_norm:
                        cue_t = float(wobj.get("start", sub["start"]))
                        break
            label = " ".join(str(hw) for hw in hl_words) if hl_words else sub["text"]
            add(cue_t, "stamp", label, intensity=2, duration=round(dur_sub, 3))
            has_num = bool(sub.get("key_number")) or any(re.search(r"[\d$%]", str(hw)) for hw in hl_words) or (
                sub.get("style") == "big" and bool(re.search(r"[\d$%]", sub["text"]))
            )
            if has_num:
                add(cue_t, "key_number", label, intensity=3)

    ev.sort(key=lambda e: (e["t"], e["type"]))
    for e in ev:
        for k in [k for k, v in e.items() if v is None]:
            del e[k]
    return ev


def _load_raw_words(raw_data):
    if isinstance(raw_data, list):
        return raw_data
    if isinstance(raw_data, dict):
        if isinstance(raw_data.get("words"), list):
            return raw_data["words"]
        if isinstance(raw_data.get("segments"), list):
            out = []
            for seg in raw_data["segments"]:
                out.extend(seg.get("words") or [])
            return out
    raise ValueError("Unsupported raw words JSON format; expected list, {words: [...]}, or {segments: [{words: [...]}]}")


def main():
    import argparse
    import json
    import os

    ap = argparse.ArgumentParser(description="animlib CLI utilities")
    sub = ap.add_subparsers(dest="cmd", required=True)
    aw = sub.add_parser("align-words", help="Align Whisper word timestamps to script.txt and topic_brief.md")
    aw.add_argument("words_raw", help="Path to raw Whisper words JSON")
    aw.add_argument("script", help="Path to authoritative script.txt")
    aw.add_argument("--brief", help="Optional path to topic_brief.md for canonical numbers/proper nouns")
    aw.add_argument("--out", help="Output path for aligned words.json (defaults to stdout)")
    args = ap.parse_args()

    if args.cmd == "align-words":
        with open(args.words_raw, "r", encoding="utf-8") as f:
            raw_words = _load_raw_words(json.load(f))
        with open(args.script, "r", encoding="utf-8") as f:
            script_text = f.read()
        brief_text = None
        if args.brief:
            with open(args.brief, "r", encoding="utf-8") as f:
                brief_text = f.read()
        aligned = align_words_to_script(raw_words, script_text, brief_text=brief_text)
        payload = json.dumps(aligned, indent=2, ensure_ascii=False)
        if args.out:
            out_dir = os.path.dirname(args.out)
            if out_dir:
                os.makedirs(out_dir, exist_ok=True)
            with open(args.out, "w", encoding="utf-8") as f:
                f.write(payload + "\n")
            print(f"Aligned {len(aligned)} words -> {args.out}")
        else:
            print(payload)


if __name__ == "__main__":
    main()
