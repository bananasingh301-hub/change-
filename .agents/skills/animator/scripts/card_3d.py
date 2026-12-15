"""Opt-in 3D physical finish for procedural motion cards & diegetic UI.

By default, story-native diegetic UI (phone_ui, comic_bubble, calendar_flip,
calendar_grid, doc_card, price_tag, vs_split, flip_counter) renders crisp and
flat. Set `"effect_3d": true` on any card entry to enable extruded physical
depth, top-left specular bevel lighting, 3D perspective yaw/pitch tilt with
pop-in spring settle, and soft elevated Gaussian drop shadow.
"""
import math
import cv2
import numpy as np

from animlib import premult

CARD_3D_DEFAULTS = {
    "doc_card": (12, 8.0, -5.0),
    "phone_ui": (14, -8.0, -5.0),
    "calendar_grid": (12, 7.5, -5.0),
    "vs_split": (14, 6.0, -5.0),
    "flip_counter": (12, -7.5, -5.0),
    "comic_bubble": (10, 7.0, -4.5),
    "calendar_flip": (12, 7.5, -5.0),
    "price_tag": (10, -8.0, -4.5),
}


def apply_3d_card_effect_rgba(
    rgba: np.ndarray,
    tau: float = 1.0,
    depth_px: int = 12,
    tilt_y_deg: float = 8.0,
    tilt_x_deg: float = -5.0,
    shadow_offset: tuple[int, int] = (12, 18),
    shadow_alpha: float = 0.48,
    card: dict | None = None,
) -> tuple[np.ndarray, int]:
    """Return (rgba_3d_uint8, pad_px) with extruded thickness, bevel, 3D tilt, and soft shadow."""
    if isinstance(card, dict):
        ctype = card.get("kind") or card.get("type", "")
        if ctype in CARD_3D_DEFAULTS:
            depth_px, tilt_y_deg, tilt_x_deg = CARD_3D_DEFAULTS[ctype]
        depth_px = int(card.get("depth_3d_px", depth_px))
        tilt_y_deg = float(card.get("tilt_y_deg", tilt_y_deg))
        tilt_x_deg = float(card.get("tilt_x_deg", tilt_x_deg))

    h0, w0 = rgba.shape[:2]
    pad = max(36, depth_px + max(abs(shadow_offset[0]), abs(shadow_offset[1])) + 20)
    H, W = h0 + pad * 2, w0 + pad * 2

    front = np.zeros((H, W, 4), dtype=np.float32)
    f_arr = rgba.astype(np.float32)
    gx = np.linspace(1.03, 0.95, w0, dtype=np.float32)[None, :]
    gy = np.linspace(1.03, 0.94, h0, dtype=np.float32)[:, None]
    f_arr[:, :, :3] = np.clip(f_arr[:, :, :3] * (gx * gy)[:, :, None], 0, 255)

    a_mask = (rgba[:, :, 3] > 180).astype(np.uint8)
    eroded = cv2.erode(a_mask, np.ones((3, 3), np.uint8), iterations=1)
    edge = (a_mask > 0) & (eroded == 0)
    top_left = np.zeros_like(edge)
    top_left[: int(h0 * 0.65), :] = True
    top_left[:, : int(w0 * 0.65)] = True
    rim = edge & top_left
    f_arr[rim, :3] = np.clip(f_arr[rim, :3] * 0.65 + 255.0 * 0.35, 0, 255)
    front[pad:pad + h0, pad:pad + w0] = f_arr

    extruded = np.zeros((H, W, 4), dtype=np.float32)
    step_x = 0.65 if tilt_y_deg >= 0 else -0.65
    step_y = 0.90
    for k in range(depth_px, 0, -1):
        ox = int(round(k * step_x))
        oy = int(round(k * step_y))
        shade = 0.30 + 0.28 * (1.0 - k / max(float(depth_px), 1.0))
        sl = np.zeros_like(front)
        y0_d, y1_d = max(0, oy), min(H, H + oy)
        x0_d, x1_d = max(0, ox), min(W, W + ox)
        y0_s, y1_s = max(0, -oy), min(H, H - oy)
        x0_s, x1_s = max(0, -ox), min(W, W - ox)
        if y1_d > y0_d and x1_d > x0_d:
            crop = front[y0_s:y1_s, x0_s:x1_s]
            sl[y0_d:y1_d, x0_d:x1_d, :3] = crop[:, :, :3] * shade
            sl[y0_d:y1_d, x0_d:x1_d, 3] = crop[:, :, 3]
            sa = sl[:, :, 3:4] / 255.0
            da = extruded[:, :, 3:4] / 255.0
            oa = sa + da * (1.0 - sa)
            soa = np.maximum(oa, 1e-6)
            extruded[:, :, :3] = (sl[:, :, :3] * sa + extruded[:, :, :3] * da * (1.0 - sa)) / soa
            extruded[:, :, 3:4] = oa * 255.0

    sa = front[:, :, 3:4] / 255.0
    da = extruded[:, :, 3:4] / 255.0
    oa = sa + da * (1.0 - sa)
    soa = np.maximum(oa, 1e-6)
    block = np.zeros_like(front)
    block[:, :, :3] = (front[:, :, :3] * sa + extruded[:, :, :3] * da * (1.0 - sa)) / soa
    block[:, :, 3:4] = oa * 255.0
    block_u8 = np.clip(block, 0, 255).astype(np.uint8)

    settle = 1.0 + 0.55 * math.exp(-7.0 * max(0.0, tau)) * math.cos(11.0 * max(0.0, tau))
    ry = math.radians(tilt_y_deg * settle)
    rx = math.radians(tilt_x_deg * settle)
    cx, cy = W * 0.5, H * 0.5
    focal = max(W, H) * 2.35
    Rx = np.array([[1, 0, 0], [0, math.cos(rx), -math.sin(rx)], [0, math.sin(rx), math.cos(rx)]], dtype=np.float64)
    Ry = np.array([[math.cos(ry), 0, math.sin(ry)], [0, 1, 0], [-math.sin(ry), 0, math.cos(ry)]], dtype=np.float64)
    R = Ry @ Rx
    corners = np.array([[-cx, -cy, 0], [cx, -cy, 0], [cx, cy, 0], [-cx, cy, 0]], dtype=np.float64)
    dst_pts = []
    for p in corners:
        rp = R @ p
        z = focal / (focal + rp[2])
        dst_pts.append([cx + rp[0] * z, cy + rp[1] * z])
    M = cv2.getPerspectiveTransform(
        np.array([[0, 0], [W, 0], [W, H], [0, H]], dtype=np.float32),
        np.array(dst_pts, dtype=np.float32),
    )
    block_pm = block_u8.astype(np.float32)
    block_pm[:, :, :3] *= block_pm[:, :, 3:4] / 255.0
    warped_pm = cv2.warpPerspective(
        np.clip(block_pm, 0, 255).astype(np.uint8), M, (W, H),
        flags=cv2.INTER_LINEAR,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=(0, 0, 0, 0),
    )
    warped_f = warped_pm.astype(np.float32)
    wa_u = warped_f[:, :, 3:4] / 255.0
    warped_f[:, :, :3] = np.where(wa_u > 1e-6, np.clip(warped_f[:, :, :3] / np.maximum(wa_u, 1e-6), 0, 255), 0.0)
    warped = np.clip(warped_f, 0, 255).astype(np.uint8)

    sh_alpha = (warped[:, :, 3].astype(np.float32) * shadow_alpha).astype(np.uint8)
    sx, sy = shadow_offset
    sh_shifted = np.zeros((H, W), dtype=np.uint8)
    y0_d, y1_d = max(0, sy), min(H, H + sy)
    x0_d, x1_d = max(0, sx), min(W, W + sx)
    y0_s, y1_s = max(0, -sy), min(H, H - sy)
    x0_s, x1_s = max(0, -sx), min(W, W - sx)
    if y1_d > y0_d and x1_d > x0_d:
        sh_shifted[y0_d:y1_d, x0_d:x1_d] = sh_alpha[y0_s:y1_s, x0_s:x1_s]
    sh_blur = cv2.GaussianBlur(sh_shifted, (25, 25), 0)

    final = np.zeros((H, W, 4), dtype=np.float32)
    final[:, :, :3] = 10.0
    final[:, :, 3] = sh_blur.astype(np.float32)
    wa = warped[:, :, 3:4].astype(np.float32) / 255.0
    fa = final[:, :, 3:4] / 255.0
    oa2 = wa + fa * (1.0 - wa)
    soa2 = np.maximum(oa2, 1e-6)
    final[:, :, :3] = (warped[:, :, :3].astype(np.float32) * wa + final[:, :, :3] * fa * (1.0 - wa)) / soa2
    final[:, :, 3:4] = oa2 * 255.0
    return np.clip(final, 0, 255).astype(np.uint8), pad


def apply_3d_to_premult(pm: np.ndarray, tau: float = 1.0, card: dict | None = None) -> tuple[np.ndarray, int]:
    a = pm[..., 3:4].astype(np.float32) / 255.0
    rgb = np.where(a > 1e-4, np.clip(pm[..., :3].astype(np.float32) / np.maximum(a, 1e-4), 0, 255), 0.0)
    rgba = np.concatenate([rgb, pm[..., 3:4].astype(np.float32)], axis=-1).astype(np.uint8)
    rgba_3d, pad = apply_3d_card_effect_rgba(rgba, tau=tau, card=card)
    return premult(rgba_3d), pad


def install_3d_cards(mc_mod) -> None:
    """Wrap `motion_cards` so cards default to crisp flat diegetic UI, applying 3D only when `effect_3d: true`."""
    if getattr(mc_mod, "_card_3d_installed", False):
        return

    orig_blit = mc_mod.blit
    orig_draw_card = mc_mod.draw_motion_card
    orig_draw_shadow_box = getattr(mc_mod, "_draw_shadow_box", None)
    active_ctx: dict = {"canvas": None, "card": None, "tau": 1.0}

    def wrapped_shadow_box(*args, **kwargs):
        if active_ctx["card"] is not None:
            return None
        if orig_draw_shadow_box is not None:
            return orig_draw_shadow_box(*args, **kwargs)
        return None

    mc_mod._draw_shadow_box = wrapped_shadow_box

    def wrapped_blit(canvas, spr, x, y, alpha=1.0, clip_bottom_y=None, clip_rect=None):
        if active_ctx["canvas"] is canvas and active_ctx["card"] is not None:
            spr_3d, pad = apply_3d_to_premult(spr, tau=active_ctx["tau"], card=active_ctx["card"])
            return orig_blit(
                canvas, spr_3d, x - pad, y - pad,
                alpha=alpha, clip_bottom_y=clip_bottom_y, clip_rect=clip_rect,
            )
        return orig_blit(
            canvas, spr, x, y,
            alpha=alpha, clip_bottom_y=clip_bottom_y, clip_rect=clip_rect,
        )

    def wrapped_draw_motion_card(canvas, card, local_t, font_path, sprites, actors_map, sprites_meta, cam_layer, W, H, cam_layers=None):
        ctype = (card or {}).get("kind") or (card or {}).get("type", "")
        if bool((card or {}).get("effect_3d", False)) and ctype in CARD_3D_DEFAULTS:
            t0 = float(card.get("at", card.get("start", card.get("t", 0.0))))
            active_ctx["canvas"] = canvas
            active_ctx["card"] = card
            active_ctx["tau"] = max(0.0, float(local_t) - t0)
            try:
                return orig_draw_card(canvas, card, local_t, font_path, sprites, actors_map, sprites_meta, cam_layer, W, H, cam_layers=cam_layers)
            finally:
                active_ctx["canvas"] = None
                active_ctx["card"] = None
        return orig_draw_card(canvas, card, local_t, font_path, sprites, actors_map, sprites_meta, cam_layer, W, H, cam_layers=cam_layers)

    mc_mod.blit = wrapped_blit
    mc_mod.draw_motion_card = wrapped_draw_motion_card
    mc_mod._card_3d_installed = True
