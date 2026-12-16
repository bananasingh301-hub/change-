#!/usr/bin/env python3
"""
animlib.py - motion, subject-targeted camera choreography, lip-sync sibling discovery,
FX, compositing, script-word alignment, and event-derivation primitives.
"""
import bisect
import difflib
import math
import os
import re
import zlib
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
    "SPRITE_SHEET",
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
    "SPRITE_SHEET",
    "ROTATE_CENTER",
    "SWAY_BOTTOM",
    "KEYFRAME_TRACK",
}
ENTER_STYLES = {"rise_up", "paper_unfold", "slide_in", "pop_scale", "drop_in"}
DISINT_STYLES = {"shatter_fall", "collapse_fold", "scatter_out"}
SURFACES_REFLECTIVE = {"water", "ice", "marble"}
DISINT_SPREAD, DISINT_FALL = 0.8, 1.4

EXPRESSION_SUFFIXES_16 = (
    "neutral_listen",
    "talk_open_mid",
    "talk_open_wide",
    "cute_sparkly",
    "bloodshot_unhinged",
    "tired_exhausted",
    "angry_yell",
    "side_eye_left",
    "side_eye_right",
    "shock_bug_eyed",
    "smug_scheme",
    "nervous_sweat",
    "crying_devastated",
    "confused_squint",
    "greedy_starry",
    "eyes_closed_blink",
)


def extract_char_prefix(sprite_id: str) -> str:
    """Single source of truth for stripping expression suffixes from a character head sprite ID."""
    if not sprite_id:
        return ""
    for st in sorted(EXPRESSION_SUFFIXES_16, key=len, reverse=True):
        suf = "_" + st
        if sprite_id.endswith(suf):
            return sprite_id[:-len(suf)]
    for suf in ("_open", "_wide", "_mid", "_closed", "_neutral", "_talk", "_blink", "_eyes_closed", "_shock", "_angry", "_smug", "_nervous", "_happy", "_sad"):
        if sprite_id.endswith(suf):
            return sprite_id[:-len(suf)]
    return sprite_id.rsplit("_", 1)[0] if "_" in sprite_id else sprite_id


def discover_head_siblings(sprite_id: str, all_sprites: dict) -> dict:
    """Single source of truth for discovering neutral, mid, wide, and drawn blink head siblings."""
    prefix = extract_char_prefix(sprite_id)
    if not prefix:
        return {}
    out = {}
    for cand in (f"{prefix}_neutral_listen", f"{prefix}_neutral", f"{prefix}_closed"):
        if cand in all_sprites:
            out["neutral"] = cand
            break
    for cand in (f"{prefix}_talk_open_mid", f"{prefix}_talk_mid", f"{prefix}_open", f"{prefix}_talk"):
        if cand in all_sprites:
            out["mid"] = cand
            break
    for cand in (f"{prefix}_talk_open_wide", f"{prefix}_talk_wide", f"{prefix}_wide"):
        if cand in all_sprites:
            out["wide"] = cand
            break
    for cand in (f"{prefix}_eyes_closed_blink", f"{prefix}_blink", f"{prefix}_eyes_closed"):
        if cand in all_sprites:
            out["blink"] = cand
            break
    return out


def snap(t, fps):
    return round(t * fps) / fps


def c01(x):
    return 0.0 if x < 0 else 1.0 if x > 1 else x


def lerp(a, b, u):
    return a + (b - a) * u


def ease_linear(u):
    return c01(u)


def ease_out_cubic(u):
    u = c01(u)
    return 1 - (1 - u) ** 3


def ease_in_cubic(u):
    u = c01(u)
    return u ** 3


def ease_in_out_cubic(u):
    u = c01(u)
    return 4 * u ** 3 if u < 0.5 else 1 - (-2 * u + 2) ** 3 / 2


def ease_out_back(u, s=1.70158):
    u = c01(u)
    return 1 + (s + 1) * (u - 1) ** 3 + s * (u - 1) ** 2


EASES = {
    "linear": ease_linear,
    "ease_out_cubic": ease_out_cubic,
    "ease_in_cubic": ease_in_cubic,
    "ease_in_out_cubic": ease_in_out_cubic,
    "ease_out_back": ease_out_back,
}


def hex2rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def cam_state(zoom, pan_x, pan_y, factor=1.0):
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
    if isinstance(cam, list):
        return (
            sorted(cam, key=lambda k: k["t"])
            if cam
            else [{"t": 0.0, "zoom": 1.0, "pan": [0.5, 0.5]}, {"t": max(dur, 1e-3), "zoom": 1.0, "pan": [0.5, 0.5], "ease": "linear"}]
        )
    cam = cam or {}
    if "keys" in cam:
        return sorted(cam["keys"], key=lambda k: k["t"])
    a = cam.get("from", [1.0, 0.5, 0.5])
    b = cam.get("to", a)
    return [
        {"t": 0.0, "zoom": a[0], "pan": [a[1], a[2]]},
        {"t": max(dur, 1e-3), "zoom": b[0], "pan": [b[1], b[2]], "ease": cam.get("ease", "linear")},
    ]


def resolve_camera_keys(keys, actors_map, sprites_meta, H, W=None):
    """
    Story-Driven Subject-Targeted Camera Choreography:
    Resolves optional `focus_target` on any camera keyframe (e.g. "<actor_id>:mouth",
    "<actor_id>:eyes", "<prop_id>:center", "<actor_id>:side") into exact normalized `pan: [x, y]`.
    """
    resolved = []
    for k in keys:
        kc = dict(k)
        ft = kc.get("focus_target")
        if ft and isinstance(ft, str) and actors_map:
            parts = ft.split(":", 1)
            aid = parts[0].strip()
            region = parts[1].strip().lower() if len(parts) > 1 else "center"
            if aid in actors_map:
                a = actors_map[aid]
                t_k = float(kc.get("t", 0.0))
                st = eval_actor(a, t_k, actors_map, sprites_meta, H, W=W)
                sname = st.get("sprite_override") or a.get("sprite") or ((a.get("poses") or [{}])[0].get("sprite"))
                sp_m = sprites_meta.get(sname, {}) if (sprites_meta and sname) else {}
                wh = float(a.get("world_h") or sp_m.get("world_h") or 0.25) * float(st.get("scale", 1.0))
                if a.get("role") == "character_head":
                    raw_anc = st.get("anchor_override") or a.get("anchor")
                    if raw_anc is not None and list(raw_anc) == [0.5, 0.92] and sp_m.get("chin_anchor"):
                        raw_anc = None
                    anc = raw_anc or sp_m.get("chin_anchor") or sp_m.get("anchor") or [0.5, 0.96]
                else:
                    anc = st.get("anchor_override") or a.get("anchor") or sp_m.get("anchor") or [0.5, 1.0]
                eff_wx, eff_wy = float(st["wx"]), float(st["wy"])
                if a.get("role") == "character_head" and isinstance(a.get("attach_to"), dict):
                    pid = a["attach_to"].get("id")
                    if pid in actors_map:
                        pa = actors_map[pid]
                        pst = eval_actor(pa, t_k, actors_map, sprites_meta, H, W=W)
                        psname = pst.get("sprite_override") or pa.get("sprite") or ((pa.get("poses") or [{}])[0].get("sprite"))
                        psp_m = sprites_meta.get(psname, {}) if (sprites_meta and psname) else {}
                        p_wh = float(pa.get("world_h") or psp_m.get("world_h") or 0.56) * float(pst.get("scale", 1.0))
                        p_anc = pst.get("anchor_override") or pa.get("anchor") or psp_m.get("anchor") or [0.5, 1.0]
                        nu, nv = psp_m.get("neck_uv") or [0.5, 0.08]
                        eff_wx = float(pst["wx"])
                        eff_wy = float(pst["wy"]) - float(p_anc[1]) * p_wh + float(nv) * p_wh
                top_y = eff_wy - float(anc[1]) * wh
                tx = eff_wx
                if region == "mouth":
                    ty = top_y + wh * 0.76
                elif region in ("eyes", "face"):
                    ty = top_y + wh * 0.44
                elif region == "head":
                    ty = top_y + wh * (0.50 if a.get("role") == "character_head" else 0.14)
                elif region == "left":
                    tx -= wh * 0.25
                    ty = top_y + wh * 0.48
                elif region == "right":
                    tx += wh * 0.25
                    ty = top_y + wh * 0.48
                elif region == "side":
                    tx += (-wh * 0.22 if tx > 0.5 else wh * 0.22)
                    ty = top_y + wh * 0.45
                else:
                    ty = top_y + wh * 0.50
                if a.get("role") == "character_head":
                    z_k = max(1.0, float(kc.get("zoom", 1.0)))
                    max_ty_no_chop = top_y + 0.44 / z_k
                    if ty > max_ty_no_chop:
                        ty = max_ty_no_chop
                eff_layer = st.get("cam_layer_override")
                if eff_layer is None:
                    eff_layer = int(a.get("layer", 1))
                else:
                    eff_layer = int(eff_layer)
                lf = float(LAYER_FACTOR.get(eff_layer, 1.4 if eff_layer >= 2 else 1.0))
                pan_x = 0.5 + (tx - 0.5) / max(lf, 1e-3)
                pan_y = 0.5 + (ty - 0.5) / max(lf, 1e-3)
                kc["pan"] = [float(np.clip(pan_x, 0.05, 0.95)), float(np.clip(pan_y, 0.05, 0.95))]
        if "pan" not in kc or not kc["pan"]:
            kc["pan"] = [0.5, 0.5]
        resolved.append(kc)
    return resolved


def cam_at(keys, t):
    if t <= keys[0]["t"]:
        k = keys[0]
        p = k.get("pan") or [0.5, 0.5]
        return k["zoom"], p[0], p[1]
    for a, b in zip(keys[:-1], keys[1:]):
        if t <= b["t"]:
            u = (t - a["t"]) / max(b["t"] - a["t"], 1e-6)
            e = EASES.get(b.get("ease", "ease_in_out_cubic"), ease_in_out_cubic)(u)
            pa, pb = a.get("pan") or [0.5, 0.5], b.get("pan") or [0.5, 0.5]
            return lerp(a["zoom"], b["zoom"], e), lerp(pa[0], pb[0], e), lerp(pa[1], pb[1], e)
    k = keys[-1]
    p = k.get("pan") or [0.5, 0.5]
    return k["zoom"], p[0], p[1]


def camera_resets(keys):
    out = []
    for a, b in zip(keys[:-1], keys[1:]):
        if abs(b["zoom"] - a["zoom"]) >= 0.15 and (b["t"] - a["t"]) <= 0.3:
            out.append((a["t"], b["t"], b["zoom"] - a["zoom"]))
    return out


def premult(rgba):
    out = rgba.astype(np.float32)
    out[..., :3] *= out[..., 3:4] / 255.0
    return out.astype(np.uint8)


def resize_pm(img, w, h):
    w, h = max(1, int(round(w))), max(1, int(round(h)))
    interp = cv2.INTER_AREA if (w < img.shape[1] or h < img.shape[0]) else cv2.INTER_LINEAR
    return cv2.resize(img, (w, h), interpolation=interp)


def rotate_pm(img, angle_deg, anchor):
    if abs(angle_deg) < 0.01:
        return img, anchor
    h, w = img.shape[:2]
    pad = int(math.hypot(w, h)) // 2 + 2
    canvas = np.zeros((h + 2 * pad, w + 2 * pad, 4), np.uint8)
    canvas[pad:pad + h, pad:pad + w] = img
    ax, ay = anchor[0] + pad, anchor[1] + pad
    M = cv2.getRotationMatrix2D((ax, ay), -angle_deg, 1.0)
    out = cv2.warpAffine(
        canvas, M, (canvas.shape[1], canvas.shape[0]),
        flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0),
    )
    return out, (ax, ay)


def xform(spr, w, h, anchor, angle=0.0, flip=False, sx=1.0, sy=1.0):
    img = resize_pm(spr, w * sx, h * sy)
    if flip:
        img = np.ascontiguousarray(img[:, ::-1])
    ah, aw = img.shape[:2]
    fx = (1 - anchor[0]) if flip else anchor[0]
    a = (fx * aw, anchor[1] * ah)
    img, a = rotate_pm(img, angle, a)
    return img, a[0], a[1]


def apply_tint_pm(spr, tint_spec):
    if not tint_spec:
        return spr
    if isinstance(tint_spec, str):
        col, strength = hex2rgb(tint_spec), 0.42
    elif isinstance(tint_spec, dict):
        col = hex2rgb(tint_spec.get("color", "#90CAF9"))
        strength = c01(float(tint_spec.get("strength", 0.42)))
    else:
        return spr
    if strength <= 0.005:
        return spr
    out = spr.astype(np.float32)
    a = out[..., 3:4] / 255.0
    tint_pm = np.array(col, dtype=np.float32)[None, None, :] * a
    out[..., :3] = out[..., :3] * (1.0 - strength) + tint_pm * strength
    return np.clip(out, 0, 255).astype(np.uint8)


def blit(canvas, spr, x, y, alpha=1.0, clip_bottom_y=None, clip_rect=None):
    x, y = int(round(x)), int(round(y))
    h, w = spr.shape[:2]
    x0, y0 = max(x, 0), max(y, 0)
    x1, y1 = min(x + w, canvas.shape[1]), min(y + h, canvas.shape[0])
    if clip_bottom_y is not None:
        y1 = min(y1, int(round(clip_bottom_y)))
    if clip_rect is not None:
        cx0, cy0, cx1, cy1 = clip_rect
        x0, y0 = max(x0, int(round(cx0))), max(y0, int(round(cy0)))
        x1, y1 = min(x1, int(round(cx1))), min(y1, int(round(cy1)))
    if x1 <= x0 or y1 <= y0 or alpha <= 0:
        return
    s = spr[y0 - y:y1 - y, x0 - x:x1 - x].astype(np.float32)
    a = s[..., 3:4] / 255.0
    dst = canvas[y0:y1, x0:x1].astype(np.float32)
    if dst.shape[2] == 4:
        out_rgb = s[..., :3] * alpha + dst[..., :3] * (1.0 - a * alpha)
        out_a = s[..., 3:4] * alpha + dst[..., 3:4] * (1.0 - a * alpha)
        canvas[y0:y1, x0:x1] = np.clip(np.concatenate([out_rgb, out_a], axis=-1), 0, 255).astype(np.uint8)
    else:
        canvas[y0:y1, x0:x1] = np.clip(s[..., :3] * alpha + dst * (1 - a * alpha), 0, 255).astype(np.uint8)


def draw_shadow(canvas, cx, cy, rx, ry, alpha):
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
    canvas[y0:y1, x0:x1] = (canvas[y0:y1, x0:x1].astype(np.float32) * (1 - k * 0.85)).astype(np.uint8)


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
    if not 0 <= u <= 1:
        return
    rng = np.random.default_rng(seed)
    e = ease_out_cubic(u)
    for _ in range(5):
        dx = rng.uniform(-1, 1) * size_px * (0.6 + 1.6 * e)
        dy = -size_px * (0.15 + 0.7 * e) * rng.uniform(0.4, 1.0)
        r = size_px * (0.35 + 0.55 * e) * rng.uniform(0.7, 1.2)
        _blob(canvas, x + dx, y + dy, r, color, 0.34 * (1 - u) ** 1.5)


def draw_glow(canvas, x, y, r, color, alpha):
    _blob(canvas, x, y, r, color, alpha)


def draw_trail(canvas, spec, local_t, cam, actors_map, sprites_meta, W, H):
    if local_t < spec.get("start", 0.0):
        return
    tail_s = max(0.02, float(spec.get("tail_s", 0.18)))
    n_pts = max(4, min(12, int(spec.get("steps", 8))))
    pts = []
    actor_id = spec.get("actor_id")
    if actor_id and actor_id in actors_map:
        actor = actors_map[actor_id]
        t0_s = max(max(0.0, float(spec.get("start", 0.0))), local_t - tail_s)
        for t_s in np.linspace(t0_s, local_t, n_pts):
            st = eval_actor(actor, float(t_s), actors_map, sprites_meta, H, W=W)
            if st["visible"]:
                sx, sy = world_to_screen(st["wx"], st["wy"], cam, W, H)
                pts.append((sx, sy + st["yoff"]))
    else:
        p0, p1 = spec.get("p0"), spec.get("p1")
        if not p0 or not p1:
            return
        t0, t1 = float(spec.get("start", 0.0)), float(spec.get("end", 1.0))
        if local_t > t1 + tail_s:
            return
        t0_s, t1_s = max(t0, local_t - tail_s), min(t1, local_t)
        if t1_s <= t0_s:
            return
        ease_fn = EASES.get(spec.get("ease", "ease_out_cubic"), ease_out_cubic)
        for t_s in np.linspace(t0_s, t1_s, n_pts):
            wx, wy = _bez(p0, spec.get("ctrl"), p1, ease_fn(c01((float(t_s) - t0) / max(t1 - t0, 1e-6))))
            pts.append(world_to_screen(wx, wy, cam, W, H))
    if len(pts) < 2 or max(math.hypot(p[0] - pts[0][0], p[1] - pts[0][1]) for p in pts[1:]) < 1.0:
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
        x0, x1 = max(0, int(min(p_a[0], p_b[0])) - pad), min(W, int(max(p_a[0], p_b[0])) + pad + 1)
        y0, y1 = max(0, int(min(p_a[1], p_b[1])) - pad), min(H, int(max(p_a[1], p_b[1])) + pad + 1)
        if x1 <= x0 or y1 <= y0:
            continue
        m = np.zeros((y1 - y0, x1 - x0), np.uint8)
        cv2.line(m, (int(round(p_a[0] - x0)), int(round(p_a[1] - y0))),
                 (int(round(p_b[0] - x0)), int(round(p_b[1] - y0))), 255, seg_w, cv2.LINE_AA)
        k = (m.astype(np.float32) / 255.0 * seg_a)[..., None]
        canvas[y0:y1, x0:x1] = (canvas[y0:y1, x0:x1].astype(np.float32) * (1 - k) + col * k).astype(np.uint8)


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
    H, W = canvas.shape[:2]
    u = ease_out_cubic((t - spec["at"]) / spec.get("dur", 1.0))
    if t < spec["at"] or t > spec["at"] + spec.get("dur", 1.0) + spec.get("hold", 2.0):
        return
    cx, cy = spec.get("pos", [0.5, 0.6])
    w, h = spec.get("size", [0.4, 0.3])
    vals = spec["values"]
    bw = w * W / (len(vals) * 1.5)
    base_y, x_left = int((cy + h / 2) * H), int((cx - w / 2) * W)
    for i, v in enumerate(vals):
        col = spec.get("accent") if i == spec.get("accent_index", -1) else spec.get("color", "#111111")
        bh = int(v * h * H * u)
        x0 = int(x_left + i * bw * 1.5)
        cv2.rectangle(canvas, (x0, base_y - bh), (int(x0 + bw), base_y), hex2rgb(col), -1)
        cv2.rectangle(canvas, (x0, base_y - bh), (int(x0 + bw), base_y), (17, 17, 17), max(1, H // 360), cv2.LINE_AA)
    cv2.line(canvas, (x_left - 6, base_y), (int(x_left + w * W + 6), base_y), (17, 17, 17), max(2, H // 240), cv2.LINE_AA)


_font_cache = {}


def get_font(path, px):
    key = (path, px)
    if key not in _font_cache:
        candidates = [
            path,
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
            r"C:\Windows\Fonts\arialbd.ttf",
            r"C:\Windows\Fonts\seguisb.ttf",
        ]
        loaded = None
        for cand in candidates:
            if cand and (os.path.exists(cand) or cand == path):
                try:
                    loaded = ImageFont.truetype(cand, px)
                    break
                except Exception:
                    pass
        if loaded is None:
            try:
                loaded = ImageFont.load_default(size=max(8, int(px)))
            except TypeError:
                loaded = ImageFont.load_default()
        _font_cache[key] = loaded
    return _font_cache[key]


def _to_rgba(col, default_alpha=255):
    if isinstance(col, (tuple, list)):
        if len(col) == 4:
            return tuple(int(c) for c in col)
        if len(col) == 3:
            return tuple(int(c) for c in col) + (default_alpha,)
    return hex2rgb(col) + (default_alpha,)


def render_text(
    text, font_path, px, color="#111111", accent_word=None, accent="#C62828",
    active_color="#C89B3C", active_stroke_fill="#111111", highlight_stroke_fill=None,
    chip=None, active_idx=None, highlight_words=None, stroke_fill=None,
    stroke_width=None, highlight_scale=1.10,
):
    font = get_font(font_path, px)
    hl_scale = min(1.10, max(1.0, float(highlight_scale or 1.0)))
    hl_px = max(px, int(round(px * hl_scale)))
    font_hl = get_font(font_path, hl_px) if hl_px != px else font
    words = text.split()
    if not words:
        return np.zeros((4, 4, 4), dtype=np.uint8)

    hl_set = set()
    for hw in (highlight_words or []):
        if hw:
            for tok in str(hw).split():
                norm = tok.strip(".,!?;:\"'").upper()
                if norm:
                    hl_set.add(norm)
    if accent_word:
        for tok in str(accent_word).split():
            norm = tok.strip(".,!?;:\"'").upper()
            if norm:
                hl_set.add(norm)

    word_fonts, widths = [], []
    for w in words:
        is_hl = w.strip(".,!?;:\"'").upper() in hl_set
        f_use = font_hl if is_hl else font
        word_fonts.append((f_use, is_hl))
        widths.append(f_use.getlength(w))

    space = font.getlength(" ")
    total = int(math.ceil(sum(widths) + space * (len(words) - 1)))
    asc, desc = font.getmetrics()
    asc_hl, desc_hl = font_hl.getmetrics()
    max_asc, max_desc = max(asc, asc_hl), max(desc, desc_hl)

    sw_base = max(2, int(px * 0.10)) if stroke_width is None else int(stroke_width)
    sw = sw_base if stroke_fill is not None else 0
    pad = max(int(px * 0.35), sw_base + 4)
    sh = max(2, int(px * 0.06)) if (chip is not None and stroke_fill is None) else 0
    img = Image.new("RGBA", (max(4, total + 2 * pad + sh), max(4, max_asc + max_desc + 2 * pad + sh)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    if chip is not None:
        d.rounded_rectangle([0, 0, img.width - 1, img.height - 1], radius=int(px * 0.25), fill=chip)

    color_rgba, accent_rgba = _to_rgba(color, 255), _to_rgba(accent, 255)
    active_rgba = _to_rgba(active_color, 255) if active_color is not None else accent_rgba
    sf_rgba = _to_rgba(stroke_fill, 255) if stroke_fill is not None else None
    act_sf_rgba = _to_rgba(active_stroke_fill, 255) if active_stroke_fill is not None else sf_rgba
    hl_sf_rgba = _to_rgba(highlight_stroke_fill, 255) if highlight_stroke_fill is not None else sf_rgba

    x = float(pad)
    for idx, (w, wd, (f_use, is_hl)) in enumerate(zip(words, widths, word_fonts)):
        is_active = (active_idx is not None and idx == active_idx)
        if is_hl:
            fill, w_sf, w_sw = accent_rgba, hl_sf_rgba, (sw_base if hl_sf_rgba is not None else 0)
        elif is_active:
            fill, w_sf, w_sw = active_rgba, act_sf_rgba, (sw_base if act_sf_rgba is not None else 0)
        else:
            fill, w_sf, w_sw = color_rgba, sf_rgba, sw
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


def subtitle_pose(t_since, dur, style="normal"):
    if t_since < 0 or t_since > dur:
        return None
    p = ease_out_back(t_since / 0.06)
    return 0.92 + 0.08 * p, 1.0


def tr_crossfade(a, b, u):
    return cv2.addWeighted(a, 1 - u, b, u, 0)


def tr_wipe(a, b, u, band=None):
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
    H, W = a.shape[:2]
    off = int(ease_in_out_cubic(u) * W)
    out = np.empty_like(a)
    out[:, :W - off] = a[:, off:]
    out[:, W - off:] = b[:, :off]
    return out


def tr_whip_pan(a, b, u, blur_k=21):
    H, W = a.shape[:2]
    off = int(ease_in_out_cubic(u) * W)
    out = np.empty_like(a)
    out[:, :W - off] = a[:, off:]
    out[:, W - off:] = b[:, :off]
    strength = math.sin(math.pi * c01(u))
    k = max(3, int(round(blur_k * strength)) | 1)
    if k >= 3 and strength > 0.15:
        kernel = np.zeros((1, k), dtype=np.float32)
        kernel[0, :] = 1.0 / k
        out = cv2.filter2D(out, -1, kernel)
    return out


def tr_blur_cut(a, b, u, max_blur=35):
    u = c01(u)
    strength = math.sin(math.pi * u)
    k = max(3, int(round(max_blur * strength)) | 1)
    blend = ease_in_out_cubic(c01((u - 0.30) / 0.40))
    out = a if blend <= 0.01 else (b if blend >= 0.99 else cv2.addWeighted(a, 1.0 - blend, b, blend, 0))
    if k >= 3 and strength > 0.10:
        out = cv2.GaussianBlur(out, (k, k), 0)
    return out


def tr_whip_blur(a, b, u, blur_k=27):
    H, W = a.shape[:2]
    off = int(ease_in_out_cubic(c01(u)) * H)
    out = np.empty_like(a)
    if off < H:
        out[:H - off, :] = a[off:, :]
    if off > 0:
        out[H - off:, :] = b[:off, :]
    strength = math.sin(math.pi * c01(u))
    k = max(3, int(round(blur_k * strength)) | 1)
    if k >= 3 and strength > 0.15:
        kernel = np.zeros((k, 1), dtype=np.float32)
        kernel[:, 0] = 1.0 / k
        out = cv2.filter2D(out, -1, kernel)
    return out


def _zoom_crop(img, sc):
    H, W = img.shape[:2]
    nw, nh = max(1, int(round(W * sc))), max(1, int(round(H * sc)))
    rz = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_LINEAR)
    if sc >= 1.0:
        x0, y0 = (nw - W) // 2, (nh - H) // 2
        return rz[y0:y0 + H, x0:x0 + W]
    out = np.zeros_like(img)
    x0, y0 = (W - nw) // 2, (H - nh) // 2
    out[y0:y0 + nh, x0:x0 + nw] = rz
    return out


def tr_zoom_in(a, b, u):
    e = ease_in_out_cubic(c01(u))
    return cv2.addWeighted(_zoom_crop(a, 1.0 + 0.45 * e), 1.0 - e, _zoom_crop(b, 0.88 + 0.12 * e), e, 0.0)


def tr_zoom_out(a, b, u):
    e = ease_in_out_cubic(c01(u))
    return cv2.addWeighted(_zoom_crop(a, 1.0 - 0.14 * e), 1.0 - e, _zoom_crop(b, 1.25 - 0.25 * e), e, 0.0)


def tr_flash_cut(a, b, u):
    u = c01(u)
    base = a if u < 0.5 else b
    flash = math.sin(math.pi * u) ** 1.4
    return cv2.addWeighted(base, 1.0 - 0.92 * flash, np.full_like(base, 255), 0.92 * flash, 0.0)


def tr_paper_rip(a, b, u):
    H, W = a.shape[:2]
    e = ease_in_out_cubic(c01(u))
    ys = np.arange(H, dtype=np.float32)
    seam = e * (W + 40.0) - 20.0 + (np.sin(ys * 0.09) * 14.0 + np.sin(ys * 0.23 + 1.1) * 7.0 + np.cos(ys * 0.41) * 4.0)
    xs = np.arange(W, dtype=np.float32)[None, :]
    out = a.copy()
    out[xs < seam[:, None]] = b[xs < seam[:, None]]
    edge = np.abs(xs - seam[:, None]) < 5.0
    out[edge] = np.clip(out[edge].astype(np.int32) + 65, 0, 255).astype(np.uint8)
    return out


TRANSITIONS = {
    "crossfade": tr_crossfade,
    "wipe": tr_wipe,
    "pan": tr_pan,
    "whip_pan": tr_whip_pan,
    "blur_cut": tr_blur_cut,
    "whip_blur": tr_whip_blur,
    "zoom_in": tr_zoom_in,
    "zoom_out": tr_zoom_out,
    "flash_cut": tr_flash_cut,
    "paper_rip": tr_paper_rip,
}


def apply_plate_fx(img, plate_fx):
    if not plate_fx:
        return img
    out = img.copy()
    blur = int(plate_fx.get("blur", 0))
    if blur >= 3:
        k = blur | 1
        out = cv2.GaussianBlur(out, (k, k), 0)
    tint = plate_fx.get("tint")
    if tint:
        presets = {"dusk": (1.06, 0.92, 0.84), "night": (0.68, 0.74, 0.90), "warm": (1.05, 1.01, 0.92), "cool": (0.92, 0.97, 1.06)}
        if isinstance(tint, str) and tint.lower() in presets:
            out = np.clip(out.astype(np.float32) * np.array(presets[tint.lower()], dtype=np.float32), 0, 255).astype(np.uint8)
        elif isinstance(tint, str) and tint.startswith("#"):
            amt = float(plate_fx.get("tint_alpha", 0.22))
            out = np.clip(out.astype(np.float32) * (1.0 - amt) + np.array(hex2rgb(tint), dtype=np.float32) * amt, 0, 255).astype(np.uint8)
    return out


def cam_shake_offset(shakes, local_t, H):
    if not shakes:
        return 0.0, 0.0
    dx, dy = 0.0, 0.0
    for idx, sh in enumerate(shakes):
        at, dur = float(sh.get("at", 0.0)), max(0.05, float(sh.get("dur", 0.22)))
        tau = local_t - at
        if 0.0 <= tau <= dur:
            decay = 1.0 - (tau / dur)
            amp = float(sh.get("amp_px", 7.0)) * (H / 720.0) / max(H, 1)
            dx += decay * amp * math.sin(2 * math.pi * 28.0 * tau + idx)
            dy += decay * amp * math.cos(2 * math.pi * 23.0 * tau + idx)
    return dx, dy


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


def eval_z_perspective_path(a: dict, t_local: float, dur: float | None = None) -> dict:
    """Exponential perspective foreshortening along Z-axis vanishing-point roads."""
    t0 = float(a.get("t0", 0.0))
    t1 = float(a.get("t1", dur if dur is not None else t0 + 1.0))
    u = c01((t_local - t0) / max(t1 - t0, 1e-6))
    ease_fn = EASES.get(a.get("ease", "linear"), ease_linear)
    e = ease_fn(u)
    p0 = a.get("p0") or a.get("start_xy") or [0.5, 0.5]
    p1 = a.get("p1") or a.get("end_xy") or p0
    s0 = max(1e-4, float(a.get("s0", a.get("start_scale", 0.35))))
    s1 = max(1e-4, float(a.get("s1", a.get("end_scale", 1.15))))
    scale = s0 * ((s1 / s0) ** e)
    p_u = (scale - s0) / max(s1 - s0, 1e-5) if abs(s1 - s0) > 1e-4 else e
    wx = float(p0[0]) + (float(p1[0]) - float(p0[0])) * p_u
    wy = float(p0[1]) + (float(p1[1]) - float(p0[1])) * p_u
    return {"wx": wx, "wy": wy, "scale": scale, "moving": 0.0 < u < 1.0, "u": u}


def eval_sprite_sheet_actor(a: dict, t_local: float, n_frames: int, is_speaking: bool | None = None) -> dict:
    """Unified N-frame SPRITE_SHEET evaluator for human walking, talking, and gesturing."""
    n = max(1, int(n_frames))
    fps = float(a.get("sprite_fps", a.get("fps", 9.0)))
    loop_mode = str(a.get("loop", "cycle")).lower()
    raw_idx = int(math.floor(max(0.0, t_local) * fps))

    if loop_mode == "pingpong" and n > 1:
        period = 2 * (n - 1)
        m = raw_idx % period
        frame_idx = m if m < n else period - m
    elif loop_mode == "once":
        frame_idx = min(raw_idx, n - 1)
    else:
        frame_idx = raw_idx % n

    sw = a.get("speaking_windows")
    if is_speaking is False:
        frame_idx = int(a.get("idle_frame", 0)) % n
    elif sw is not None:
        active_speak = any(float(w0) <= t_local <= float(w1) for w0, w1 in sw)
        if not active_speak:
            frame_idx = int(a.get("idle_frame", 0)) % n

    p0, p1 = a.get("p0"), a.get("p1")
    if p0 and p1:
        t0, t1 = float(a.get("t0", 0.0)), float(a.get("t1", 1.0))
        u = c01((t_local - t0) / max(t1 - t0, 1e-6))
        e = EASES.get(a.get("ease", "linear"), ease_linear)(u)
        wx, wy = _bez(p0, a.get("ctrl"), p1, e)
        scale = lerp(float(a.get("s0", a.get("scale", 1.0))), float(a.get("s1", a.get("scale", 1.0))), e)
        moving = 0.0 < u < 1.0
    else:
        vx, vy = float(a.get("vx", 0.0)), float(a.get("vy", 0.0))
        ramp_s = max(0.0, float(a.get("ramp_s", 0.25)))
        if ramp_s > 0.0 and t_local < ramp_s:
            u_r = c01(t_local / ramp_s)
            dist_t = ramp_s * (u_r ** 3 - 0.5 * (u_r ** 4))
        else:
            dist_t = max(0.0, t_local - 0.5 * ramp_s)
        wx = float(a.get("wx", 0.5)) + vx * dist_t
        wy = float(a.get("wy", 0.84)) + vy * dist_t
        scale = float(a.get("scale", 1.0))
        moving = (abs(vx) > 1e-5 or abs(vy) > 1e-5 or n > 1)

    return {
        "frame": frame_idx,
        "wx": wx,
        "wy": wy,
        "scale": scale,
        "flip": bool(a.get("flip_x", a.get("flip", False))),
        "moving": moving,
    }


def eval_actor(a, t, actors, sprites, H, W=None, _visited=None):
    cls = a["class"]
    px = H / 720.0
    st = dict(
        wx=a.get("wx", 0.5), wy=a.get("wy", 0.5), scale=a.get("scale", 1.0), sx=1.0, sy=1.0,
        angle=a.get("angle", 0.0), yoff=0.0, rise_frac=0.0, alpha=1.0,
        flip=bool(a.get("flip_x", a.get("flip", False))), frame=0, visible=True,
        shadow_k=1.0, moving=False, disint=None, land_t=None,
        sprite_override=None, anchor_override=None, clip_ground=False,
        cam_layer_override=None, tint=a.get("tint"),
    )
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
                    st.update(yoff=-180 * px * (1 - u * u), sx=1 - 0.03 * u, sy=1 + 0.06 * u, alpha=min(1.0, u * 6), shadow_k=u * u)
                else:
                    tau = t - t0 - D
                    s = math.exp(-8 * tau) * math.cos(18 * tau)
                    st.update(sx=1 + 0.10 * s, sy=1 - 0.12 * s)
            elif style == "rise_up":
                if u < 1:
                    st.update(rise_frac=1.0 - ease_out_back(u, s=1.15), clip_ground=True, shadow_k=ease_out_cubic(c01(u)), alpha=min(1.0, u * 8.0))
                else:
                    tau = t - t0 - D
                    s = math.exp(-9 * tau) * math.cos(16 * tau)
                    st.update(sx=1 + 0.04 * s, sy=1 - 0.05 * s)
            elif style == "paper_unfold":
                st["anchor_override"] = [0.5, 1.0]
                if u < 1:
                    st.update(sy=max(0.02, ease_out_back(u, s=1.45)), sx=1.0 + 0.04 * (1.0 - c01(u)), alpha=min(1.0, u * 5.0), shadow_k=c01(u))
                else:
                    tau = t - t0 - D
                    st["sy"] = 1.0 - 0.04 * math.exp(-9 * tau) * math.cos(16 * tau)
            elif style == "slide_in":
                side = a.get("from_side", "left")
                start_wx = -0.22 if side == "left" else 1.22
                if u < 1:
                    e = ease_out_cubic(u)
                    st["wx"] = lerp(start_wx, a.get("wx", 0.5), e)
                    st["angle"] += (1.0 if side == "left" else -1.0) * 5.0 * (1.0 - e) * math.sin(math.pi * c01(u))
                    st["shadow_k"] = e
            elif style == "pop_scale":
                if u < 1:
                    e = max(0.02, ease_out_back(u, s=1.8))
                    st.update(sx=e, sy=e, alpha=min(1.0, u * 6.0), shadow_k=c01(e))
    elif cls == "POSE_SEQUENCE":
        poses = sorted(a.get("poses") or [], key=lambda p: p.get("at", 0.0))
        active_pose = poses[0] if poses else None
        for p in poses:
            if t >= p.get("at", 0.0):
                active_pose = p
        if active_pose:
            if active_pose.get("sprite"):
                st["sprite_override"] = active_pose["sprite"]
            if "flip" in active_pose:
                st["flip"] = bool(active_pose["flip"])
            tau = t - active_pose.get("at", 0.0)
            if 0.0 <= tau <= 0.10:
                s_pop = math.sin(math.pi * (tau / 0.10))
                st["sx"] = 1.0 + 0.05 * s_pop
                st["sy"] = 1.0 - 0.04 * s_pop
    elif cls == "SPRITE_SHEET":
        n_fr = int(spr.get("frame_count") or len(spr.get("frames") or []) or a.get("frame_count", 8))
        ss = eval_sprite_sheet_actor(a, t, n_fr)
        st.update(frame=ss["frame"], wx=ss["wx"], wy=ss["wy"], scale=ss["scale"], flip=ss["flip"], moving=ss["moving"])
        if a.get("exit_after") and a.get("t1") is not None and t >= float(a["t1"]):
            st["visible"] = False
    elif cls == "STEP_WALK":
        p0, p1 = a.get("p0"), a.get("p1")
        walk_sprites = a.get("walk_sprites") or ([a["sprite"]] if a.get("sprite") else [])
        if p0 and p1:
            t0, t1 = float(a.get("t0", 0.0)), float(a.get("t1", 1.0))
            u = c01((t - t0) / max(t1 - t0, 1e-6))
            e = EASES.get(a.get("ease", "linear"), ease_linear)(u)
            st["wx"], st["wy"] = _bez(p0, a.get("ctrl"), p1, e)
            st["scale"] = lerp(a.get("s0", st["scale"]), a.get("s1", st["scale"]), e)
            st["moving"] = 0 < u < 1
            dist = max(1e-4, _bez_len(p0, a.get("ctrl"), p1)) * e
            stride = max(1e-4, float(a.get("stride", 0.08)))
            if walk_sprites:
                chosen = walk_sprites[int((dist / stride) * len(walk_sprites)) % len(walk_sprites)] if st["moving"] else (a.get("idle_sprite") or (walk_sprites[-1] if u >= 1 else walk_sprites[0]))
                st["sprite_override"] = chosen
                spr = sprites.get(chosen, spr)
            if st["moving"]:
                st["yoff"] = -abs(math.sin(math.pi * (dist / max(stride * 0.5, 1e-4)))) * float(a.get("hop_px", 5.5)) * px
            nx, _ = _bez(p0, a.get("ctrl"), p1, min(1.0, e + 0.01)) if e < 0.99 else (st["wx"], st["wy"])
            dx = (nx - st["wx"]) if e < 0.99 else (st["wx"] - _bez(p0, a.get("ctrl"), p1, max(0.0, e - 0.01))[0])
            if abs(dx) > 1e-5 and spr.get("facing") in ("left", "right"):
                st["flip"] = (dx < 0) == (spr["facing"] == "right")
            if a.get("exit_after") and u >= 1:
                st["visible"] = False
    elif cls == "PROP_REACT":
        rstyle = a.get("react_style", "bob")
        trig = float(a.get("trigger_at", a.get("enter_at", 0.0)))
        if rstyle == "bob":
            st["yoff"] += float(a.get("amp_px", 4.0)) * px * math.sin(2 * math.pi * float(a.get("freq", 0.8)) * t + a.get("phase", 0.0))
        elif rstyle == "beat_pop":
            tau = t - trig
            if 0.0 <= tau <= 0.36:
                s = math.exp(-10.0 * tau) * math.sin(24.0 * tau)
                st["sx"], st["sy"], st["yoff"] = 1.0 + 0.22 * s, 1.0 + 0.22 * s, st["yoff"] - 5.0 * px * max(0.0, s)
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
            if t < trig:
                st["visible"] = False
            else:
                u = c01((t - trig) / max(sdur, 1e-4))
                if u < 1.0:
                    e = ease_out_cubic(u)
                    st["wx"] = lerp(-0.20 if side == "left" else 1.20, a.get("wx", 0.5), e)
                    st["angle"] += (1.0 if side == "left" else -1.0) * 4.5 * (1.0 - e) * math.sin(math.pi * u)
                    st["shadow_k"] = e
    elif cls == "PATH_MOVE":
        p0, p1 = a.get("p0"), a.get("p1")
        if p0 and p1:
            if str(a.get("motion_axis") or "").upper() == "Z_PERSPECTIVE":
                zp = eval_z_perspective_path(a, t)
                st["wx"], st["wy"], st["scale"], st["moving"] = zp["wx"], zp["wy"], zp["scale"], zp["moving"]
                u = zp["u"]
                if a.get("exit_after") and u >= 1.0:
                    st["visible"] = False
            else:
                t0, t1 = float(a.get("t0", 0.0)), float(a.get("t1", 1.0))
                u = c01((t - t0) / max(t1 - t0, 1e-6))
                e = EASES.get(a.get("ease", "ease_out_cubic"), ease_out_cubic)(u)
                st["wx"], st["wy"] = _bez(p0, a.get("ctrl"), p1, e)
                st["scale"] = lerp(a.get("s0", st["scale"]), a.get("s1", st["scale"]), e)
                st["moving"] = 0 < u < 1
                if st["moving"]:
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
                    dx_px, dy_px = dx * (W if W is not None else H), dy * H
                    if abs(dx_px) > 1e-4 or abs(dy_px) > 1e-4:
                        if spr.get("facing") == "left":
                            st["flip"] = dx_px > 0
                            st["angle"] = math.degrees(math.atan2(dy_px, dx_px) if dx_px > 0 else math.atan2(-dy_px, -dx_px))
                        else:
                            st["flip"] = dx_px < 0
                            st["angle"] = math.degrees(math.atan2(-dy_px, -dx_px) if dx_px < 0 else math.atan2(dy_px, dx_px))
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
        s_at = float(a.get("start_at", 0.0))
        st["disint"] = dict(start=s_at, t_rel=t - s_at, style=a.get("disint_style", "shatter_fall"), fold_deg=float(a.get("fold_deg", 18.0)))
    elif cls == "KEYFRAME_TRACK":
        keys = sorted(a.get("keys") or [], key=lambda k: k["t"])
        if keys:
            if t < keys[0]["t"] and a.get("hide_before_start", False):
                st["visible"] = False
            elif t <= keys[0]["t"]:
                k0 = keys[0]
                st.update(wx=k0.get("wx", st["wx"]), wy=k0.get("wy", st["wy"]), scale=k0.get("scale", st["scale"]),
                          sx=k0.get("sx", 1.0), sy=k0.get("sy", 1.0), angle=k0.get("rot", k0.get("angle", st["angle"])), alpha=k0.get("alpha", 1.0))
            elif t >= keys[-1]["t"]:
                k1 = keys[-1]
                st.update(wx=k1.get("wx", st["wx"]), wy=k1.get("wy", st["wy"]), scale=k1.get("scale", st["scale"]),
                          sx=k1.get("sx", 1.0), sy=k1.get("sy", 1.0), angle=k1.get("rot", k1.get("angle", st["angle"])), alpha=k1.get("alpha", 1.0))
                if a.get("idle_bob"):
                    st["yoff"] += float(a["idle_bob"]) * px * math.sin(2 * math.pi * 0.75 * t)
                if a.get("idle_sway") and a.get("role") != "character":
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

    if cls != "POSE_SEQUENCE" and a.get("poses"):
        poses = sorted(a.get("poses") or [], key=lambda p: p.get("at", 0.0))
        if poses:
            cur_p = poses[0]
            for p_item in poses:
                if t >= float(p_item.get("at", 0.0)):
                    cur_p = p_item
            if cur_p.get("sprite"):
                st["sprite_override"] = cur_p["sprite"]
            if "flip" in cur_p:
                st["flip"] = bool(cur_p["flip"])
            if cur_p.get("tint") is not None:
                st["tint"] = cur_p["tint"]
            if cur_p.get("angle") is not None:
                st["angle"] += float(cur_p["angle"])

    if a.get("tint_at") is not None and t < float(a["tint_at"]):
        st["tint"] = None

    hedge = a.get("hinge_edge")
    if hedge:
        _HINGE_MAP = {"left": [0.0, 0.5], "right": [1.0, 0.5], "top": [0.5, 0.0], "bottom": [0.5, 1.0], "top_left": [0.0, 0.0], "top_right": [1.0, 0.0]}
        if hedge in _HINGE_MAP and st["anchor_override"] is None:
            st["anchor_override"] = _HINGE_MAP[hedge]
        if a.get("swing_amp_deg") and t >= float(a.get("swing_start", 0.0)):
            tau_s = t - float(a.get("swing_start", 0.0))
            st["angle"] += float(a["swing_amp_deg"]) * math.exp(-float(a.get("swing_damp", 0.0)) * tau_s) * math.sin(2.0 * math.pi * float(a.get("swing_freq", 0.7)) * tau_s)
        snap_t = a.get("chain_snap_at")
        if snap_t is not None and t >= float(snap_t):
            tau_sn = t - float(snap_t)
            st["anchor_override"] = [1.0, 0.0] if a.get("snap_side", "left") == "left" else [0.0, 0.0]
            target_ang = float(a.get("snap_angle_deg", -28.0 if a.get("snap_side", "left") == "left" else 28.0))
            st["angle"] += target_ang * (1.0 - math.exp(-4.5 * tau_sn) * math.cos(10.0 * tau_sn))

    att = a.get("attach_to")
    if att and isinstance(att, dict) and att.get("id") in actors and att["id"] != a.get("id"):
        vis = set(_visited) if _visited is not None else set()
        if a.get("id") is not None:
            vis.add(a["id"])
        if att["id"] not in vis:
            vis.add(att["id"])
            parent_actor = actors[att["id"]]
            ps = eval_actor(parent_actor, t, actors, sprites, H, W=W, _visited=vis)
            p_sname = ps.get("sprite_override") or parent_actor.get("sprite") or ((parent_actor.get("poses") or [{}])[0].get("sprite"))
            p_meta = sprites.get(p_sname, {}) if p_sname else {}
            use_neck = (att.get("use_neck_uv") or (a.get("role") == "character_head" and "offset" not in att)) and "neck_uv" in p_meta
            if use_neck:
                nx, ny = p_meta["neck_uv"]
                p_wh = float(parent_actor.get("world_h") or p_meta.get("world_h") or 0.40)
                p_sz = p_meta.get("size")
                p_asp = float(p_meta.get("aspect") or ((p_sz[0] / max(float(p_sz[1]), 1.0)) if (isinstance(p_sz, (list, tuple)) and len(p_sz) == 2) else 0.75))
                p_anc = parent_actor.get("anchor") or p_meta.get("anchor") or [0.5, 1.0]
                canvas_asp = (H / float(W)) if (W and H) else (1920.0 / 1080.0)
                base_ox = (float(nx) - float(p_anc[0])) * p_wh * p_asp * canvas_asp
                pad_oy = float(att.get("neck_pad_frac", 0.0)) * p_wh
                base_oy = (float(ny) - float(p_anc[1])) * p_wh + pad_oy
                ox = (-base_ox if ps["flip"] else base_ox) * ps["scale"] * ps["sx"]
                oy = base_oy * ps["scale"] * ps["sy"]
            else:
                off = att.get("offset", [0.0, 0.0])
                ox = (-float(off[0]) if ps["flip"] else float(off[0])) * ps["scale"] * ps["sx"]
                oy = float(off[1]) * ps["scale"] * ps["sy"]
            if att.get("inherit_angle", True) and abs(ps["angle"]) > 0.01:
                rad = math.radians(ps["angle"])
                ca, sa = math.cos(rad), math.sin(rad)
                asp = (W / float(H)) if (W and H) else 1.0
                ox_px = ox * asp
                ox, oy = (ox_px * ca - oy * sa) / max(asp, 1e-6), (ox_px * sa + oy * ca)
                st["angle"] += ps["angle"]
            st["wx"], st["wy"], st["yoff"] = ps["wx"] + ox, ps["wy"] + oy, st["yoff"] + ps["yoff"]
            if att.get("inherit_scale", True):
                st["scale"] *= ps["scale"]
            if att.get("inherit_alpha", True):
                st["alpha"] *= ps["alpha"]
            st["visible"] = st["visible"] and ps["visible"]
            if att.get("lock_camera", True):
                st["cam_layer_override"] = ps["cam_layer_override"] if ps.get("cam_layer_override") is not None else parent_actor.get("layer", 1)
    return st


def chunk_params(a, seed):
    cols, rows = a.get("grid", [3, 3])
    rng = np.random.default_rng(zlib.crc32(a["id"].encode()) + seed)
    dstyle = a.get("disint_style", "shatter_fall")
    out = []
    for j in range(rows):
        for i in range(cols):
            cx_f, cy_f = (i + 0.5) / cols - 0.5, (j + 0.5) / rows - 0.5
            d = (math.hypot(cx_f, cy_f) / 0.71) if (dstyle == "scatter_out" or a.get("order", "top_down") == "center_out") else ((j + rng.uniform(0, 0.6)) / max(rows, 1))
            mag = max(0.08, math.hypot(cx_f, cy_f))
            out.append(dict(i=i, j=j, delay=c01(d) * DISINT_SPREAD, omega=rng.choice([-1, 1]) * rng.uniform(45, 120),
                            vx=rng.uniform(-0.06, 0.06), rx=(cx_f / mag) * rng.uniform(0.22, 0.45), ry=(cy_f / mag) * rng.uniform(0.22, 0.45) - 0.12))
    return cols, rows, out


def draw_disint(canvas, spr, ax, ay, bx, by, t_rel, grid_params, H, W, style="shatter_fall", fold_deg=18.0, seed=1):
    cols, rows, params = grid_params
    h, w = spr.shape[:2]
    if style == "collapse_fold":
        u = c01(t_rel / max(DISINT_SPREAD * 0.5 + DISINT_FALL * 0.85, 1e-4))
        alpha = 1.0 - c01((u - 0.72) / 0.28)
        if alpha <= 0.0:
            return
        e = ease_in_cubic(u)
        img, ax2, ay2 = xform(spr, w, h, [ax / max(w, 1), ay / max(h, 1)], angle=fold_deg * e, sx=1.0, sy=max(0.03, 1.0 - e))
        blit(canvas, img, bx - ax2, by - ay2, alpha=alpha)
        if 0.15 <= u <= 0.98:
            draw_puff(canvas, bx, by, (u - 0.15) / 0.83, size_px=max(16, w * 0.32), seed=seed)
        return
    xtl, ytl = bx - ax, by - ay
    g = (1.1 if style == "scatter_out" else 2.4) * H
    for p in params:
        x0, x1, y0, y1 = int(p["i"] * w / cols), int((p["i"] + 1) * w / cols), int(p["j"] * h / rows), int((p["j"] + 1) * h / rows)
        piece = spr[y0:y1, x0:x1]
        if piece.shape[0] == 0 or piece.shape[1] == 0 or piece[..., 3].max() == 0:
            continue
        tau = t_rel - p["delay"] * (0.35 if style == "scatter_out" else 1.0)
        if tau <= 0:
            blit(canvas, piece, xtl + x0, ytl + y0)
            continue
        alpha = 1 - c01((tau - (DISINT_FALL - 0.4)) / 0.4)
        if alpha <= 0:
            continue
        cx, cy = (x1 - x0) / 2, (y1 - y0) / 2
        img, (ax2, ay2) = rotate_pm(piece, p["omega"] * tau, (cx, cy))
        dx_px = (p["rx"] if style == "scatter_out" else p["vx"]) * W * tau
        dy_px = (p["ry"] * H * tau if style == "scatter_out" else 0.0) + 0.5 * g * tau * tau
        blit(canvas, img, xtl + x0 + cx + dx_px - ax2, ytl + y0 + cy + dy_px - ay2, alpha)


def disint_end(a):
    return float(a.get("start_at", 0.0)) + DISINT_SPREAD + DISINT_FALL


_NUM_WORDS = {
    "zero": 0, "oh": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
    "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13,
    "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19,
    "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90,
}
_SCALE_WORDS = {"hundred": 100, "thousand": 1000, "million": 1000000, "billion": 1000000000}


def _clean_tok(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def _eval_int_words(tokens):
    if not tokens:
        return None
    total, cur, seen, last_kind = 0, 0, False, None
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
            else:
                if last_kind not in (None, "hundred", "scale"):
                    return None
                last_kind = "tens"
            cur += v
            seen = True
        elif t == "hundred":
            if last_kind not in (None, "unit", "teen", "scale"):
                return None
            cur = max(1, cur) * 100
            last_kind, seen = "hundred", True
        elif t in ("thousand", "million", "billion"):
            if cur == 0 and last_kind != "zero":
                cur = 1
            total += cur * _SCALE_WORDS[t]
            cur, last_kind, seen = 0, "scale", True
        else:
            return None
    return (total + cur) if seen else None


def _parse_spoken_number(tokens, brief_nums=None):
    if not tokens:
        return None, False
    is_cur = any(t in ("dollar", "dollars", "cent", "cents") for t in tokens)
    if any(t not in _NUM_WORDS and t not in _SCALE_WORDS and t not in ("dollar", "dollars", "cent", "cents", "percent", "and", "point") for t in tokens):
        return None, False
    core_tokens = [t for t in tokens if t != "percent"]
    if not core_tokens:
        return None, False
    if "point" in core_tokens:
        if core_tokens.count("point") != 1:
            return None, False
        core = [t for t in core_tokens if t not in ("dollar", "dollars", "cent", "cents")]
        p_idx = core.index("point")
        left_toks, right_toks = [t for t in core[:p_idx] if t != "and"], core[p_idx + 1:]
        int_part = _eval_int_words(left_toks)
        if int_part is None or not right_toks:
            return None, False
        mult = 1
        if right_toks[-1] in ("thousand", "million", "billion"):
            mult, right_toks = _SCALE_WORDS[right_toks[-1]], right_toks[:-1]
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
        return (int(val) if val.is_integer() else val), is_cur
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
        return (round(minor / 100.0, 2), True) if (minor is not None and 0 <= minor < 100 and idx == len(core_tokens) - 1) else (None, False)
    if len(core_tokens) >= 2 and core_tokens[0] in _NUM_WORDS and not any(t in _SCALE_WORDS or t == "and" for t in core_tokens[1:]):
        n0 = _NUM_WORDS[core_tokens[0]]
        if len(core_tokens) == 3 and core_tokens[1] in ("oh", "zero") and core_tokens[2] in _NUM_WORDS and 1 <= _NUM_WORDS[core_tokens[2]] <= 9 and 11 <= n0 <= 20:
            return n0 * 100 + _NUM_WORDS[core_tokens[2]], False
        rest_val = _eval_int_words(core_tokens[1:])
        if rest_val is not None:
            if n0 == 20 and 10 <= rest_val <= 29:
                return 2000 + rest_val, False
            if 11 <= n0 <= 19 and 10 <= rest_val <= 99:
                yr, cur = n0 * 100 + rest_val, round(n0 + rest_val / 100.0, 2)
                if brief_nums and any(r.lstrip().startswith("$") and abs(bv - cur) <= 1e-3 for bv, r in brief_nums) and not any(not r.lstrip().startswith("$") and abs(bv - yr) <= 1e-3 for bv, r in brief_nums):
                    return cur, True
                return yr, False
            if 1 <= n0 <= 9 and 10 <= rest_val <= 99 and "percent" not in tokens:
                return round(n0 + rest_val / 100.0, 2), True
    return _eval_int_words([t for t in core_tokens if t != "and"]), is_cur


def _format_canonical_num(val, is_cur, brief_nums):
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
        return f"${ival // 1_000_000}M" if (ival >= 1_000_000 and ival % 1_000_000 == 0) else f"${ival:,}"
    return f"{ival}" if 1900 <= ival <= 2099 else f"{ival:,}"


def _extract_brief_facts(brief_text):
    brief_nums, nouns = [], {}
    if not brief_text:
        return brief_nums, nouns
    for m in re.finditer(r"\$?\d+(?:,\d{3})*(?:\.\d+)?(?:(?i:\s*(?:thousand|million|billion)\b)|\s*[MBK]\b|k\b)?", brief_text):
        raw = m.group(0).strip().rstrip(",.")
        clean, mult = raw.replace("$", "").replace(",", "").strip(), 1.0
        for suf, fac in (("thousand", 1e3), ("million", 1e6), ("billion", 1e9)):
            if clean.lower().endswith(suf):
                mult, clean = fac, clean[:-len(suf)].strip()
                break
        else:
            if clean.endswith("M"): mult, clean = 1e6, clean[:-1].strip()
            elif clean.endswith("B"): mult, clean = 1e9, clean[:-1].strip()
            elif clean.endswith(("K", "k")): mult, clean = 1e3, clean[:-1].strip()
        try:
            brief_nums.append((float(clean) * mult, raw))
        except ValueError:
            pass
    for m in re.finditer(r"\b([A-Z][a-zA-Z'’-]{2,})\b", brief_text):
        nouns[m.group(1).lower()] = m.group(1)
    return brief_nums, nouns


def align_words_to_script(words, script_text, brief_text=None):
    if not words or not script_text:
        return list(words or [])
    brief_nums, brief_nouns = _extract_brief_facts(brief_text)
    cleaned_script = re.sub(r"<[^>]+>", " ", re.sub(r"\[[^\]]+\]", " ", script_text))
    raw_script_toks = cleaned_script.split()

    script_items, i = [], 0
    while i < len(raw_script_toks):
        tok_clean = _clean_tok(raw_script_toks[i])
        if tok_clean in _NUM_WORDS or tok_clean in _SCALE_WORDS:
            j = i + 1
            while j < len(raw_script_toks) and not re.search(r"[.,!?;:]$", raw_script_toks[j - 1]):
                prev_c, nxt = _clean_tok(raw_script_toks[j - 1]), _clean_tok(raw_script_toks[j])
                if nxt in _NUM_WORDS or nxt in _SCALE_WORDS or nxt in ("dollar", "dollars", "cent", "cents", "percent", "point"):
                    j += 1
                elif nxt == "and" and prev_c in ("hundred", "thousand", "million", "billion", "dollar", "dollars"):
                    j += 1
                else:
                    break
            while j > i + 1 and _clean_tok(raw_script_toks[j - 1]) in ("and", "point"):
                j -= 1
            span_clean = [_clean_tok(t) for t in raw_script_toks[i:j]]
            is_pct = "percent" in span_clean
            val, is_cur = _parse_spoken_number(span_clean, brief_nums=brief_nums)
            if val is not None and (j - i >= 2 or is_cur or is_pct):
                m_p = re.search(r"([.,!?;:]+)$", raw_script_toks[j - 1])
                trail_punct = m_p.group(1) if m_p else ""
                num_str = _format_canonical_num(val, is_cur, brief_nums) + ("%" if is_pct else "")
                display = num_str + trail_punct
                cur_alt = None
                if not is_cur and isinstance(val, int) and 1110 <= val <= 1999 and brief_nums:
                    cand = round((val // 100) + (val % 100) / 100.0, 2)
                    if any(r.lstrip().startswith("$") and abs(bv - cand) <= 1e-3 for bv, r in brief_nums):
                        cur_alt = _format_canonical_num(cand, True, brief_nums) + trail_punct
                script_items.append({"display": display, "cur_alt": cur_alt, "key": _clean_tok(display), "is_num": True, "val": val})
                i = j
                continue
        disp = raw_script_toks[i]
        cln = _clean_tok(disp)
        if cln in brief_nouns and disp[0].isupper():
            disp = re.sub(r"^[A-Za-z'’-]+", brief_nouns[cln], disp)
        script_items.append({"display": disp, "key": cln, "is_num": False, "val": None})
        i += 1

    w_raw = [{"word": str(w["word"]).strip(), "start": float(w["start"]), "end": float(w["end"])} for w in words]
    w_merged, wi_idx = [], 0
    while wi_idx < len(w_raw):
        wt = w_raw[wi_idx]["word"]
        tc = _clean_tok(wt)
        if re.match(r"^[$€£¥]?\d[\d,.]*[MBKmbk%]?[.,!?;:]*$", wt) or re.match(r"^[.,]\d+[.,!?;:]*$", wt):
            st0, en0, acc = w_raw[wi_idx]["start"], w_raw[wi_idx]["end"], wt
            wi_idx += 1
            while wi_idx < len(w_raw):
                nw = w_raw[wi_idx]["word"]
                if re.match(r"^[.,]\d+[.,!?;:]*$", nw) or nw.lower().rstrip(",.") in ("million", "billion", "thousand", "hundred", "dollars", "dollar", "percent"):
                    acc = (acc.rstrip(",.") + " " + nw) if nw[0].isalpha() else (acc.rstrip(",.") + nw)
                    en0 = w_raw[wi_idx]["end"]
                    wi_idx += 1
                else:
                    break
            w_merged.append({"word": acc, "start": st0, "end": en0, "_is_num": True})
        elif tc in _NUM_WORDS or tc in _SCALE_WORDS:
            j = wi_idx + 1
            while j < len(w_raw) and not re.search(r"[.,!?;:]$", w_raw[j - 1]["word"]):
                prev_c, nxt = _clean_tok(w_raw[j - 1]["word"]), _clean_tok(w_raw[j]["word"])
                if nxt in _NUM_WORDS or nxt in _SCALE_WORDS or nxt in ("dollar", "dollars", "cent", "cents", "percent", "point"):
                    j += 1
                elif nxt == "and" and prev_c in ("hundred", "thousand", "million", "billion", "dollar", "dollars"):
                    j += 1
                else:
                    break
            while j > wi_idx + 1 and _clean_tok(w_raw[j - 1]["word"]) in ("and", "point"):
                j -= 1
            val, is_cur = _parse_spoken_number([_clean_tok(w_raw[k]["word"]) for k in range(wi_idx, j)], brief_nums=brief_nums)
            if val is not None and (j - wi_idx >= 2 or is_cur):
                w_merged.append({"word": " ".join(w_raw[k]["word"] for k in range(wi_idx, j)), "start": w_raw[wi_idx]["start"], "end": w_raw[j - 1]["end"], "_is_num": True})
                wi_idx = j
                continue
            w_merged.append({"word": wt, "start": w_raw[wi_idx]["start"], "end": w_raw[wi_idx]["end"], "_is_num": False})
            wi_idx += 1
        else:
            w_merged.append({"word": wt, "start": w_raw[wi_idx]["start"], "end": w_raw[wi_idx]["end"], "_is_num": False})
            wi_idx += 1

    w_match = ["__NUM__" if w["_is_num"] else _clean_tok(w["word"]) for w in w_merged]
    s_match = ["__NUM__" if s["is_num"] else s["key"] for s in script_items]

    def _pick_display(sj, wi=None):
        item = script_items[sj]
        alt = item.get("cur_alt")
        if alt:
            if wi is not None and (w_merged[wi]["word"].lstrip().startswith("$") or re.search(r"\d+\.\d+", w_merged[wi]["word"])):
                return alt
            if sj > 0 and script_items[sj - 1]["key"] in ("cost", "costs", "paid", "pay", "price", "worth", "spent", "spend", "charged"):
                return alt
        return item["display"]

    aligned = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, w_match, s_match, autojunk=False).get_opcodes():
        if tag == "equal" or (tag == "replace" and (i2 - i1) == (j2 - j1)):
            for wi, sj in zip(range(i1, i2), range(j1, j2)):
                aligned.append({"word": _pick_display(sj, wi), "start": round(w_merged[wi]["start"], 3), "end": round(w_merged[wi]["end"], 3)})
        elif tag == "replace":
            t0, t1 = w_merged[i1]["start"], w_merged[i2 - 1]["end"]
            weights = [max(1, len(_clean_tok(script_items[sj]["display"]))) for sj in range(j1, j2)]
            tot_w, acc_w = float(sum(weights)), 0.0
            for sj, wt_len in zip(range(j1, j2), weights):
                ws = lerp(t0, t1, acc_w / tot_w)
                acc_w += wt_len
                aligned.append({"word": _pick_display(sj, i1 if (i2 - i1) == 1 else None), "start": round(ws, 3), "end": round(lerp(t0, t1, acc_w / tot_w), 3)})
        elif tag == "insert":
            prev_end = aligned[-1]["end"] if aligned else w_merged[0]["start"]
            next_start = w_merged[i1]["start"] if i1 < len(w_merged) else prev_end + 0.25 * (j2 - j1)
            t0, t1, n_s = prev_end, max(prev_end + 0.05 * (j2 - j1), next_start), j2 - j1
            for k, sj in enumerate(range(j1, j2)):
                aligned.append({"word": _pick_display(sj), "start": round(lerp(t0, t1, k / n_s), 3), "end": round(lerp(t0, t1, (k + 1) / n_s), 3)})
    return aligned


def iter_scene_panels(scene: dict, sid: str | None = None) -> list[tuple[str, dict]]:
    """Return [(panel_id, panel_dict), ...] for a normal scene or its split_screen panels."""
    base_sid = sid if sid is not None else str(scene.get("id") or "scene")
    ss = scene.get("split_screen")
    if isinstance(ss, dict):
        out: list[tuple[str, dict]] = []
        for p_k in ("top", "bottom", "left", "right"):
            if isinstance(ss.get(p_k), dict):
                out.append((f"{base_sid}:{p_k}", ss[p_k]))
        if not out:
            for pi, p_item in enumerate(ss.get("panels") or []):
                if isinstance(p_item, dict):
                    out.append((f"{base_sid}:panel_{pi}", p_item))
        return out
    return [(base_sid, scene)]


def scene_windows(bp):
    fps = bp["meta"]["fps"]
    sc = bp["scenes"]
    out, vstart = [], snap(sc[0]["start"], fps)
    for i, s in enumerate(sc):
        tr = s.get("transition_out") or {"type": "cut", "dur": 0}
        if i == len(sc) - 1:
            end_val = s["end"] if "end" in s else bp["meta"]["runtime_s"]
            T, d, typ = snap(end_val, fps), 0.0, "end"
        else:
            typ = tr.get("type", "cut")
            T = snap(s["end"] + tr.get("offset", 0.0), fps)
            cur_dur = max(1 / fps, float(s["end"]) - float(s["start"]))
            nxt_dur = max(1 / fps, float(sc[i + 1]["end"]) - float(sc[i + 1]["start"]))
            max_tr = max(1 / fps, min(cur_dur, nxt_dur) * 0.40)
            d = 0.0 if typ == "cut" else min(max_tr, max(1 / fps, snap(tr.get("dur", 0.14), fps)))
        out.append(dict(i=i, id=s["id"], vstart=vstart, trans_start=T, trans_dur=d, type=typ, vend=T + d))
        vstart = T
    return out


def actor_intensity(world_h, scale):
    size = world_h * scale
    return 3 if size >= 0.35 else 2 if size >= 0.15 else 1


def iter_subtitles(bp, wins=None):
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
    fps = bp["meta"]["fps"]
    sprites = bp["assets"]["sprites"]
    W = scene_windows(bp)
    ev, formed = [], {}

    def add(t, typ, ref, **kw):
        ev.append(dict(t=round(snap(t, fps), 4), type=typ, ref=ref, **kw))

    def _emit_fx_events(fx_list, v0, sid, dur_s):
        for f in (fx_list or []):
            fk = f.get("kind")
            t_fx = v0 + float(f.get("start", 0.0))
            d_fx = round(max(0.1, float(f.get("end", dur_s)) - float(f.get("start", 0.0))), 3)
            if fk == "pointer_label":
                add(t_fx, "stamp", f.get("text") or sid, intensity=1, duration=d_fx, note="pointer_label")
            elif fk == "spinning_clock":
                add(t_fx, "clock_tick", sid, intensity=1, duration=d_fx, note="spinning_clock")
            elif fk == "target_reticle":
                rtgt = f.get("actor_id") or f.get("target") or (f.get("attach_to", {}).get("id") if isinstance(f.get("attach_to"), dict) else None)
                add(t_fx, "reticle_lock", rtgt or sid, intensity=2, duration=d_fx, note="target_reticle")
            elif fk == "fire_aura":
                st_f = str(f.get("style", "fire")).lower()
                add(t_fx, "radiation_hum" if st_f == "radiation" else "fire_loop", sid, intensity=2, duration=d_fx, note=st_f)

    for s, w in zip(bp["scenes"], W):
        v0 = w["vstart"]
        dur_s = w["vend"] - v0
        if s.get("chapter_break"):
            add(v0, "chapter_break", s["id"], intensity=2)
        for a0, b0, dz in camera_resets(normalize_camera(s.get("camera"), dur_s)):
            if dz > 0:
                add(v0 + a0, "punch_in", s["id"], intensity=2, duration=round(b0 - a0, 3))

        _emit_fx_events(s.get("fx"), v0, s["id"], dur_s)

        all_actors = list(s.get("actors") or [])
        all_charts = [(s["id"], ch) for ch in (s.get("charts") or [])]
        if isinstance(s.get("split_screen"), dict):
            for p_sid, p_cfg in iter_scene_panels(s, s["id"]):
                all_actors.extend(p_cfg.get("actors") or [])
                _emit_fx_events(p_cfg.get("fx"), v0, p_sid, dur_s)
                for a0, b0, dz in camera_resets(normalize_camera(p_cfg.get("camera"), dur_s)):
                    if dz > 0:
                        add(v0 + a0, "punch_in", p_sid, intensity=2, duration=round(b0 - a0, 3))
                for ch in (p_cfg.get("charts") or []):
                    all_charts.append((p_sid, ch))

        drops, dis = [], []
        for a in all_actors:
            cls = a["class"]
            sname = a.get("sprite") or (((a.get("poses") or [{}])[0].get("sprite")) if cls == "POSE_SEQUENCE" else (formed.get(a["id"]) if cls == "DISINTEGRATE" else None))
            wh = sprites.get(sname, {}).get("world_h", 0.2)
            if cls in ("FORMATION_ENTER", "FORMATION_DROP"):
                if a.get("sprite"):
                    formed[a["id"]] = a["sprite"]
                dur_e = a.get("drop_dur", a.get("enter_dur", 0.35))
                land = v0 + a.get("enter_at", 0.0) + dur_e
                drops.append((v0 + a.get("enter_at", 0.0), land))
                add(land, "formation_drop", a["id"], wx=a.get("wx", 0.5), wy=a.get("wy", 0.5),
                    scale=round(a.get("scale", 1) * wh, 3), intensity=actor_intensity(wh, a.get("scale", 1)), duration=0.5,
                    note=a.get("enter_style", "drop_in" if cls == "FORMATION_DROP" else "rise_up"))
            elif cls in ("STATIC_WORLD", "POSE_SEQUENCE", "PROP_REACT"):
                psname = a.get("sprite") or (((a.get("poses") or [{}])[0].get("sprite")) if cls == "POSE_SEQUENCE" else None)
                if psname:
                    formed.setdefault(a["id"], psname)
                if cls == "PROP_REACT" and a.get("react_style") in ("beat_pop", "shake", "slide_in"):
                    add(v0 + float(a.get("trigger_at", a.get("enter_at", 0.0))), "prop_react", a["id"],
                        wx=a.get("wx", 0.5), wy=a.get("wy", 0.5), intensity=2, note=a.get("react_style"))
            elif cls in ("PATH_MOVE", "STEP_WALK", "SPRITE_SHEET") and a.get("p0") and a.get("p1"):
                t0_m, t1_m = float(a.get("t0", 0.0)), float(a.get("t1", max(0.5, dur_s)))
                add(v0 + t0_m, "prop_move", a["id"], wx=a["p0"][0], wy=a["p0"][1],
                    scale=round(a.get("s0", a.get("scale", 1)) * wh, 3), wx1=a["p1"][0], wy1=a["p1"][1],
                    scale1=round(a.get("s1", a.get("scale", 1)) * wh, 3),
                    intensity=1 if cls in ("SPRITE_SHEET", "STEP_WALK") else 2,
                    duration=round(t1_m - t0_m, 3), note=cls)
            elif cls == "SPRITE_SHEET" and (abs(float(a.get("vx", 0.0))) > 1e-4 or abs(float(a.get("vy", 0.0))) > 1e-4):
                add(v0, "prop_move", a["id"], wx=a.get("wx", 0.5), wy=a.get("wy", 0.8),
                    scale=round(a.get("scale", 1) * wh, 3), intensity=1, duration=round(dur_s, 3), note="SPRITE_SHEET")
            elif cls == "DISINTEGRATE":
                s_at = float(a.get("start_at", 0.0))
                dis.append((v0 + s_at, v0 + disint_end(a)))
                add(v0 + s_at, "disintegration_chunk", a.get("id", "disint"), wx=a.get("wx"), wy=a.get("wy"),
                    scale=round(a.get("scale", 1) * wh, 3), intensity=actor_intensity(wh, a.get("scale", 1)))
        if drops:
            add(min(d[0] for d in drops), "formation_start", s["id"], intensity=2)
            add(max(d[1] for d in drops), "formation_end", s["id"], intensity=1)
        if dis:
            add(min(d[0] for d in dis), "disintegration_start", s["id"], intensity=3 if len(dis) >= 3 else 2,
                duration=round(max(d[1] for d in dis) - min(d[0] for d in dis), 3))
            add(max(d[1] for d in dis), "disintegration_end", s["id"], intensity=2)
        for ch_ref, ch in all_charts:
            add(v0 + ch["at"], "chart_tick", ch_ref, intensity=1, note="start")
            add(v0 + ch["at"] + ch.get("dur", 1.0), "chart_tick", ch_ref, intensity=1, note="end")
        if w["type"] != "end":
            tc = w["trans_start"] + w["trans_dur"] / 2
            kind = {
                "wipe": "wipe", "crossfade": "crossfade", "pan": "wipe", "whip_pan": "wipe",
                "blur_cut": "wipe", "whip_blur": "wipe", "zoom_in": "wipe", "zoom_out": "wipe",
                "smoke_wipe": "wipe", "flash_cut": "flash_cut", "paper_rip": "paper_rip",
            }.get(w["type"], "cut")
            add(tc, kind, s["id"], intensity=2 if w["type"] != "cut" else 1, duration=round(w["trans_dur"], 3),
                note=w["type"] if w["type"] != "cut" else None)

    for sub in iter_subtitles(bp, W):
        hl_words = sub.get("highlight_words") or ([] if not sub.get("accent_word") else [sub["accent_word"]])
        if hl_words:
            dur_sub = max(0.2, sub["end"] - sub["start"])
            hl_norm = {re.sub(r"[^a-z0-9]", "", tok.lower()) for hw in hl_words if hw for tok in str(hw).split()} - {""}
            cue_t = sub["start"]
            if hl_norm and sub.get("words"):
                for wobj in sub["words"]:
                    if re.sub(r"[^a-z0-9]", "", str(wobj.get("word", "")).lower()) in hl_norm:
                        cue_t = float(wobj.get("start", sub["start"]))
                        break
            label = " ".join(str(hw) for hw in hl_words)
            add(cue_t, "stamp", label, intensity=2, duration=round(dur_sub, 3))
            if bool(sub.get("key_number")) or any(re.search(r"[\d$%]", str(hw)) for hw in hl_words):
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
            return [w for seg in raw_data["segments"] for w in (seg.get("words") or [])]
    raise ValueError("Unsupported raw words JSON format")


def main():
    import argparse
    import json

    ap = argparse.ArgumentParser(description="animlib CLI utilities")
    sub = ap.add_subparsers(dest="cmd", required=True)
    aw = sub.add_parser("align-words", help="Align Whisper word timestamps to script.txt and topic_brief.md")
    aw.add_argument("words_raw")
    aw.add_argument("script")
    aw.add_argument("--brief")
    aw.add_argument("--out")
    args = ap.parse_args()

    if args.cmd == "align-words":
        with open(args.words_raw, "r", encoding="utf-8") as f:
            raw_words = _load_raw_words(json.load(f))
        with open(args.script, "r", encoding="utf-8") as f:
            script_text = f.read()
        brief_text = open(args.brief, "r", encoding="utf-8").read() if args.brief else None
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
