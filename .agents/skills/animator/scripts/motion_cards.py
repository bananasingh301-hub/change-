#!/usr/bin/env python3
"""
motion_cards.py - Procedural 2D motion-graphics & comic_fx primitives for the Mixed-Media pipeline.

Provides clean, story-native procedural UI (eliminating AI-hallucinated text on tickets/phones/IDs)
and comic reaction micro-FX pinned to character heads (ZERO ugly graphic rubber stamps):

  1. cards[] (scene-level list):
     - doc_card      : Clean document/ID/receipt/ticket card with animated red underline,
                       red circle, and red strikethrough + replacement text (NO stamps).
     - phone_ui      : Crisp smartphone screen with app header, notifications, or message bubbles.
     - calendar_grid : Monthly calendar grid with animated highlight icons and red X strikes.
     - vs_split      : Bold split-screen comparison card (A vs B) with solid studio panels.
     - flip_counter  : Split-flap / odometer / year / dollar counter.
     - comic_bubble  : Speech or thought bubble pinned above an actor (attach_to) or at pos.

  2. fx[] extensions:
     - comic_fx      : Vector-crisp micro-gags pinned to any head/actor (sweat_drops, cry_streams,
                       angry_steam, floating_hearts, stars_above, question_mark).
     - particle_rain : Generic sprite rain or radial burst.
     - stack_pile    : Staggered vertical stacking drop of any sprite with squash-on-land.

Zero extra dependencies (OpenCV, NumPy, PIL, animlib).
"""
import math
import zlib
import cv2
import numpy as np
from PIL import Image, ImageDraw

from animlib import (
    blit,
    c01,
    ease_out_back,
    ease_out_cubic,
    get_font,
    hex2rgb,
    lerp,
    premult,
    scene_windows,
    world_to_screen,
    xform,
)

CARD_KINDS = {"doc_card", "phone_ui", "calendar_grid", "vs_split", "flip_counter", "comic_bubble"}
PAPER_RGBA = (252, 252, 250, 252)
WHITE_RGBA = (255, 255, 255, 254)
INK_RGBA = (17, 17, 17, 255)
MUTED_RGBA = (90, 90, 95, 255)
RED_HEX = "#D32F2F"


def pop_overshoot(tau: float, dur: float = 0.16) -> float:
    """Elastic pop-in scale (0.0 -> ~1.10 -> 1.0) using ease_out_back."""
    if tau <= 0.0:
        return 0.0
    if tau >= dur:
        return 1.0
    return max(0.0, float(ease_out_back(tau / max(dur, 1e-4))))


def squash_inflate_scale(tau: float, dur: float = 0.6, from_s: float = 1.0, to_s: float = 1.35) -> tuple[float, float]:
    """Elastic bulge/inflate (sx, sy) with subtle volume overshoot."""
    u = c01(tau / max(dur, 1e-4))
    p = ease_out_back(u)
    sx = lerp(from_s, to_s, p)
    sy = lerp(from_s, 1.0 + (to_s - 1.0) * 0.45, p)
    return sx, sy


def _exit_alpha_scale(local_t: float, t_start: float, t_end: float, fade_out: float = 0.10) -> tuple[float, float]:
    if local_t < t_start or local_t > t_end:
        return 0.0, 1.0
    rem = t_end - local_t
    if rem < fade_out:
        u = c01(rem / max(fade_out, 1e-4))
        return u, 0.90 + 0.10 * u
    return 1.0, 1.0


def _draw_shadow_box(im: Image.Image, box: list[int], radius: int, offset: int = 6):
    d = ImageDraw.Draw(im, "RGBA")
    x0, y0, x1, y1 = box
    d.rounded_rectangle(
        [x0 + offset, y0 + offset, x1 + offset, y1 + offset],
        radius=radius,
        fill=(15, 15, 18, 80),
    )


def _format_counter(val: float, prefix: str = "", suffix: str = "", decimals: int = 0) -> str:
    if decimals > 0:
        num_s = f"{val:,.{decimals}f}"
    else:
        num_s = f"{int(round(val)):,}"
    return f"{prefix}{num_s}{suffix}"


def _draw_doc_card(canvas, card, local_t, font_path, W, H):
    t0 = float(card.get("at", 0.0))
    dur = float(card.get("dur", 1.8))
    t_end = t0 + max(0.2, dur)
    tau = local_t - t0
    if tau < 0.0 or local_t > t_end:
        return

    ex_a, ex_s = _exit_alpha_scale(local_t, t0, t_end)
    enter = card.get("enter", "pop")
    y_slide = 0.0
    if enter == "slide_up":
        u = ease_out_cubic(c01(tau / 0.22))
        sc, en_a = 1.0, c01(tau / 0.08)
        y_slide = (1.0 - u) * (H * 0.14)
    else:
        sc = pop_overshoot(tau, 0.16)
        en_a = c01(tau / 0.05)

    alpha = en_a * ex_a
    sc *= ex_s
    if alpha <= 0.01 or sc <= 0.02:
        return

    portrait = H > W
    w_frac = float(card.get("width_frac", 0.72 if portrait else 0.38))
    card_w = max(180, int(round(W * w_frac)))
    pad_x = max(18, int(round(card_w * 0.07)))
    pad_y = max(16, int(round(card_w * 0.055)))

    title = str(card.get("title") or "").strip()
    lines = [str(ln) for ln in (card.get("lines") or [])]
    if not title and not lines:
        lines = [str(card.get("text") or "")]

    title_px = max(16, int(round(card_w * 0.082)))
    line_px = max(14, int(round(card_w * 0.068)))
    f_title = get_font(card.get("font") or font_path, title_px)
    f_line = get_font(card.get("font") or font_path, line_px)

    cur_y = pad_y
    title_y = cur_y
    if title:
        cur_y += int(title_px * 1.45)
    line_boxes = []
    for ln in lines:
        tw = f_line.getlength(ln)
        lx0 = max(pad_x, int(round((card_w - tw) / 2.0)))
        line_boxes.append((lx0, cur_y, lx0 + int(round(tw)), cur_y + int(round(line_px * 1.15)), ln))
        cur_y += int(round(line_px * 1.55))

    annots = card.get("annotations") or []
    has_replace = any(isinstance(a, dict) and a.get("type") == "strikethrough" and a.get("replace_with") for a in annots)
    if has_replace:
        cur_y += int(round(line_px * 1.4))

    card_h = max(110, cur_y + pad_y)
    margin = 16
    im = Image.new("RGBA", (card_w + margin * 2, card_h + margin * 2), (0, 0, 0, 0))
    box = [margin, margin, margin + card_w, margin + card_h]
    rad = max(10, int(round(min(card_w, card_h) * 0.08)))
    _draw_shadow_box(im, box, radius=rad, offset=7)

    bg_col = hex2rgb(card["bg_color"]) + (252,) if card.get("bg_color") else PAPER_RGBA
    border_w = max(3, int(round(card_w * 0.01)))
    d = ImageDraw.Draw(im, "RGBA")
    d.rounded_rectangle(box, radius=rad, fill=bg_col, outline=INK_RGBA, width=border_w)

    if title:
        tw_t = f_title.getlength(title)
        d.text((margin + (card_w - tw_t) / 2.0, margin + title_y), title, font=f_title, fill=INK_RGBA)
        rule_y = margin + title_y + int(title_px * 1.22)
        d.line([(margin + pad_x, rule_y), (margin + card_w - pad_x, rule_y)], fill=(195, 195, 200, 220), width=max(2, border_w - 1))

    for lx0, ly0, lx1, ly1, ln in line_boxes:
        d.text((margin + lx0, margin + ly0), ln, font=f_line, fill=INK_RGBA)

    for ann in annots:
        if not isinstance(ann, dict):
            continue
        atype = str(ann.get("type") or "underline").strip().lower()
        if atype == "stamp":
            continue
        a_at = float(ann.get("at", 0.35))
        a_dur = max(0.08, float(ann.get("dur", 0.25)))
        a_tau = tau - a_at
        if a_tau < 0.0:
            continue
        u = ease_out_cubic(c01(a_tau / a_dur))
        acol = hex2rgb(ann.get("color") or RED_HEX) + (255,)
        lidx = int(ann.get("line_idx", 0))
        sw_pen = max(4, int(round(line_px * 0.14)))

        if atype == "underline" and 0 <= lidx < len(line_boxes):
            lx0, ly0, lx1, ly1, _ = line_boxes[lidx]
            y_u = margin + ly1 + 2
            x_end = margin + lx0 + (lx1 - lx0) * u
            d.line([(margin + lx0, y_u), (x_end, y_u)], fill=acol, width=sw_pen)
        elif atype == "circle" and 0 <= lidx < len(line_boxes):
            lx0, ly0, lx1, ly1, _ = line_boxes[lidx]
            pad_c = max(8, int(line_px * 0.28))
            cx_c = margin + 0.5 * (lx0 + lx1)
            cy_c = margin + 0.5 * (ly0 + ly1)
            rx_c = max(20.0, 0.5 * (lx1 - lx0) + pad_c)
            ry_c = max(14.0, 0.5 * (ly1 - ly0) + pad_c * 0.75)
            n_pts = max(4, int(round(44 * u)))
            pts = [
                (cx_c + rx_c * math.cos(-math.pi * 0.85 + (2.05 * math.pi) * (k / 44.0)),
                 cy_c + ry_c * math.sin(-math.pi * 0.85 + (2.05 * math.pi) * (k / 44.0)))
                for k in range(n_pts + 1)
            ]
            if len(pts) >= 2:
                d.line(pts, fill=acol, width=sw_pen, joint="curve")
        elif atype == "strikethrough" and 0 <= lidx < len(line_boxes):
            lx0, ly0, lx1, ly1, _ = line_boxes[lidx]
            y_mid = margin + 0.52 * (ly0 + ly1)
            x_end = margin + lx0 - 6 + ((lx1 - lx0) + 12) * u
            d.line([(margin + lx0 - 6, y_mid + 2), (x_end, y_mid - 2)], fill=acol, width=sw_pen + 1)
            rep = str(ann.get("replace_with") or "").strip()
            if rep and a_tau >= a_dur * 0.75:
                rep_u = pop_overshoot(a_tau - a_dur * 0.75, 0.16)
                if rep_u > 0.05:
                    f_rep = get_font(card.get("font") or font_path, max(14, int(round(line_px * 1.05))))
                    rw = f_rep.getlength(rep)
                    ry = margin + line_boxes[-1][3] + int(line_px * 0.35)
                    d.text((margin + (card_w - rw) / 2.0, ry), rep, font=f_rep, fill=acol)

    pm = premult(np.array(im))
    ang = float(card.get("angle_deg", 0.0))
    out_img, ax, ay = xform(pm, pm.shape[1] * sc, pm.shape[0] * sc, [0.5, 0.5], angle=ang)
    cx, cy = card.get("pos") or [0.5, 0.36 if portrait else 0.42]
    blit(canvas, out_img, cx * W - ax, cy * H + y_slide - ay, alpha=alpha)


def _draw_phone_ui(canvas, card, local_t, font_path, W, H):
    """Crisp procedural smartphone screen (notifications, tracker, messages) — zero AI text gibberish."""
    t0 = float(card.get("at", 0.0))
    dur = max(0.3, float(card.get("dur", 2.0)))
    t_end = t0 + dur
    tau = local_t - t0
    if tau < 0.0 or local_t > t_end:
        return

    ex_a, ex_s = _exit_alpha_scale(local_t, t0, t_end)
    sc = pop_overshoot(tau, 0.16) * ex_s
    alpha = c01(tau / 0.05) * ex_a
    if alpha <= 0.01 or sc <= 0.02:
        return

    portrait = H > W
    pw = max(210, int(round(W * float(card.get("width_frac", 0.56 if portrait else 0.26)))))
    ph = int(round(pw * 1.65))
    margin = 16
    im = Image.new("RGBA", (pw + margin * 2, ph + margin * 2), (0, 0, 0, 0))
    box = [margin, margin, margin + pw, margin + ph]
    rad = max(22, int(round(pw * 0.11)))
    _draw_shadow_box(im, box, radius=rad, offset=8)
    d = ImageDraw.Draw(im, "RGBA")

    # Phone bezel & inner screen
    d.rounded_rectangle(box, radius=rad, fill=(24, 26, 30, 255), outline=INK_RGBA, width=4)
    pad = max(10, int(pw * 0.045))
    sbox = [margin + pad, margin + pad, margin + pw - pad, margin + ph - pad]
    d.rounded_rectangle(sbox, radius=max(14, rad - 6), fill=(246, 247, 250, 255))

    # Top notch
    nw = int(pw * 0.28)
    d.rounded_rectangle([margin + (pw - nw) // 2, margin + pad + 4, margin + (pw + nw) // 2, margin + pad + 18], radius=7, fill=(24, 26, 30, 255))

    accent = hex2rgb(card.get("accent") or "#1565C0") + (255,)
    app_title = str(card.get("app_title") or card.get("title") or "NOTIFICATION").strip()
    hdr_px = max(15, int(pw * 0.075))
    f_hdr = get_font(card.get("font") or font_path, hdr_px)
    hdr_y = margin + pad + 26
    d.rounded_rectangle([sbox[0] + 8, hdr_y, sbox[2] - 8, hdr_y + int(hdr_px * 1.9)], radius=10, fill=accent)
    tw_h = f_hdr.getlength(app_title)
    d.text((margin + (pw - tw_h) / 2.0, hdr_y + int(hdr_px * 0.42)), app_title, font=f_hdr, fill=WHITE_RGBA)

    # Sequential pop-in message/notification rows
    msgs = card.get("messages") or card.get("lines") or []
    msg_px = max(13, int(pw * 0.062))
    f_msg = get_font(card.get("font") or font_path, msg_px)
    cur_y = hdr_y + int(hdr_px * 2.25)
    for idx, m in enumerate(msgs):
        if isinstance(m, dict):
            m_txt = str(m.get("text") or "")
            m_at = float(m.get("at", idx * 0.28))
            m_col = hex2rgb(m["color"]) + (255,) if m.get("color") else WHITE_RGBA
            t_col = WHITE_RGBA if m.get("color") else INK_RGBA
        else:
            m_txt = str(m)
            m_at = idx * 0.28
            m_col = WHITE_RGBA
            t_col = INK_RGBA
        if tau < m_at or cur_y + int(msg_px * 2.4) > sbox[3] - 10:
            continue
        bh = int(msg_px * 2.15)
        d.rounded_rectangle([sbox[0] + 12, cur_y, sbox[2] - 12, cur_y + bh], radius=12, fill=m_col, outline=(210, 214, 220, 255), width=2)
        d.text((sbox[0] + 22, cur_y + int(msg_px * 0.48)), m_txt[:28], font=f_msg, fill=t_col)
        cur_y += bh + 10

    pm = premult(np.array(im))
    ang = float(card.get("angle_deg", 0.0))
    out_img, ax, ay = xform(pm, pm.shape[1] * sc, pm.shape[0] * sc, [0.5, 0.5], angle=ang)
    cx, cy = card.get("pos") or [0.5, 0.38 if portrait else 0.44]
    blit(canvas, out_img, cx * W - ax, cy * H - ay, alpha=alpha)


def _draw_calendar_grid(canvas, card, local_t, font_path, W, H):
    """Animated calendar grid filling days with highlights or red X marks."""
    t0 = float(card.get("at", 0.0))
    dur = max(0.3, float(card.get("dur", 2.0)))
    t_end = t0 + dur
    tau = local_t - t0
    if tau < 0.0 or local_t > t_end:
        return

    ex_a, ex_s = _exit_alpha_scale(local_t, t0, t_end)
    sc = pop_overshoot(tau, 0.16) * ex_s
    alpha = c01(tau / 0.05) * ex_a
    if alpha <= 0.01 or sc <= 0.02:
        return

    portrait = H > W
    cw = max(240, int(round(W * float(card.get("width_frac", 0.68 if portrait else 0.34)))))
    hdr_h = int(cw * 0.18)
    grid_h = int(cw * 0.68)
    ch = hdr_h + grid_h
    margin = 14
    im = Image.new("RGBA", (cw + margin * 2, ch + margin * 2), (0, 0, 0, 0))
    box = [margin, margin, margin + cw, margin + ch]
    rad = 14
    _draw_shadow_box(im, box, radius=rad, offset=6)
    d = ImageDraw.Draw(im, "RGBA")
    d.rounded_rectangle(box, radius=rad, fill=PAPER_RGBA, outline=INK_RGBA, width=4)

    accent = hex2rgb(card.get("accent") or RED_HEX) + (255,)
    d.rounded_rectangle([margin, margin, margin + cw, margin + hdr_h], radius=rad, fill=accent, outline=INK_RGBA, width=4)
    month = str(card.get("month") or card.get("title") or "CALENDAR").upper()
    f_m = get_font(card.get("font") or font_path, max(16, int(hdr_h * 0.52)))
    mw = f_m.getlength(month)
    d.text((margin + (cw - mw) / 2.0, margin + int(hdr_h * 0.22)), month, font=f_m, fill=WHITE_RGBA)

    days = min(31, max(7, int(card.get("days", 28))))
    cols = 7
    rows = (days + cols - 1) // cols
    cell_w = (cw - 24) / float(cols)
    cell_h = (grid_h - 20) / float(rows)
    f_d = get_font(card.get("font") or font_path, max(12, int(min(cell_w, cell_h) * 0.42)))

    hi_days = set(int(x) for x in (card.get("highlight_days") or []))
    x_days = set(int(x) for x in (card.get("cross_out_days") or []))
    fill_dur = max(0.2, float(card.get("fill_dur", dur * 0.65)))
    max_shown = int(round(c01(tau / fill_dur) * days))

    for day in range(1, days + 1):
        r, c = divmod(day - 1, cols)
        x0 = margin + 12 + c * cell_w
        y0 = margin + hdr_h + 10 + r * cell_h
        x1, y1 = x0 + cell_w - 4, y0 + cell_h - 4
        fill_c = (255, 241, 180, 255) if (day in hi_days and day <= max_shown) else WHITE_RGBA
        d.rounded_rectangle([x0, y0, x1, y1], radius=5, fill=fill_c, outline=(200, 200, 205, 255), width=2)
        ds = str(day)
        dw = f_d.getlength(ds)
        d.text((x0 + (cell_w - 4 - dw) / 2.0, y0 + (cell_h - 4) * 0.24), ds, font=f_d, fill=INK_RGBA)
        if day in x_days and day <= max_shown:
            d.line([(x0 + 5, y0 + 5), (x1 - 5, y1 - 5)], fill=accent, width=4)
            d.line([(x1 - 5, y0 + 5), (x0 + 5, y1 - 5)], fill=accent, width=4)

    pm = premult(np.array(im))
    out_img, ax, ay = xform(pm, pm.shape[1] * sc, pm.shape[0] * sc, [0.5, 0.5])
    cx, cy = card.get("pos") or [0.5, 0.36 if portrait else 0.40]
    blit(canvas, out_img, cx * W - ax, cy * H - ay, alpha=alpha)


def _draw_vs_split(canvas, card, local_t, font_path, sprites, W, H):
    """Bold split comparison card (A vs B) with optional registered sprites."""
    t0 = float(card.get("at", 0.0))
    dur = max(0.3, float(card.get("dur", 1.8)))
    t_end = t0 + dur
    tau = local_t - t0
    if tau < 0.0 or local_t > t_end:
        return

    ex_a, ex_s = _exit_alpha_scale(local_t, t0, t_end)
    sc = pop_overshoot(tau, 0.16) * ex_s
    alpha = c01(tau / 0.05) * ex_a
    if alpha <= 0.01 or sc <= 0.02:
        return

    portrait = H > W
    cw = max(280, int(round(W * float(card.get("width_frac", 0.84 if portrait else 0.56)))))
    ch = int(round(cw * 0.46))
    margin = 14
    im = Image.new("RGBA", (cw + margin * 2, ch + margin * 2), (0, 0, 0, 0))
    box = [margin, margin, margin + cw, margin + ch]
    _draw_shadow_box(im, box, radius=14, offset=7)
    d = ImageDraw.Draw(im, "RGBA")

    l_col = hex2rgb(card.get("left_color") or "#1565C0") + (255,)
    r_col = hex2rgb(card.get("right_color") or "#C62828") + (255,)
    mid_x = margin + cw // 2
    d.rounded_rectangle([margin, margin, mid_x, margin + ch], radius=12, fill=l_col, outline=INK_RGBA, width=4)
    d.rounded_rectangle([mid_x, margin, margin + cw, margin + ch], radius=12, fill=r_col, outline=INK_RGBA, width=4)

    f_t = get_font(card.get("font") or font_path, max(16, int(ch * 0.18)))
    lt = str(card.get("left_title") or "").upper()
    rt = str(card.get("right_title") or "").upper()
    if lt:
        d.text((margin + (cw // 2 - f_t.getlength(lt)) / 2.0, margin + ch - int(ch * 0.28)), lt, font=f_t, fill=WHITE_RGBA)
    if rt:
        d.text((mid_x + (cw // 2 - f_t.getlength(rt)) / 2.0, margin + ch - int(ch * 0.28)), rt, font=f_t, fill=WHITE_RGBA)

    # Center VS badge
    vr = max(22, int(ch * 0.19))
    d.ellipse([mid_x - vr, margin + ch // 2 - vr, mid_x + vr, margin + ch // 2 + vr], fill=WHITE_RGBA, outline=INK_RGBA, width=4)
    f_vs = get_font(card.get("font") or font_path, max(15, int(vr * 0.85)))
    vsw = f_vs.getlength("VS")
    d.text((mid_x - vsw / 2.0, margin + ch // 2 - int(vr * 0.48)), "VS", font=f_vs, fill=INK_RGBA)

    pm = premult(np.array(im))
    for side_key, center_x in (("left_sprite", margin + cw * 0.25), ("right_sprite", margin + cw * 0.75)):
        sp_id = card.get(side_key)
        if sp_id and sp_id in sprites:
            src = sprites[sp_id]["frames"][0]
            sh, sw = src.shape[:2]
            fit = min((cw * 0.36) / max(sw, 1), (ch * 0.56) / max(sh, 1))
            s_out, sax, say = xform(src, sw * fit, sh * fit, [0.5, 0.5])
            blit(pm, s_out, center_x - sax, margin + ch * 0.38 - say, alpha=1.0)

    out_img, ax, ay = xform(pm, pm.shape[1] * sc, pm.shape[0] * sc, [0.5, 0.5])
    cx, cy = card.get("pos") or [0.5, 0.36 if portrait else 0.42]
    blit(canvas, out_img, cx * W - ax, cy * H - ay, alpha=alpha)


def _draw_flip_counter(canvas, card, local_t, font_path, W, H):
    t0 = float(card.get("at", 0.0))
    count_dur = max(0.15, float(card.get("dur", 1.0)))
    hold = float(card.get("hold", 0.6))
    t_end = t0 + count_dur + max(0.15, hold)
    tau = local_t - t0
    if tau < 0.0 or local_t > t_end:
        return

    ex_a, ex_s = _exit_alpha_scale(local_t, t0, t_end)
    pop_s = pop_overshoot(tau, 0.16)
    alpha = c01(tau / 0.06) * ex_a
    if alpha <= 0.01 or pop_s <= 0.02:
        return

    from_v = float(card.get("from_val", 0))
    to_v = float(card.get("to_val", 100))
    u = ease_out_cubic(c01(tau / count_dur))
    val = lerp(from_v, to_v, u)
    decimals = int(card.get("decimals", 0))
    prefix = str(card.get("prefix") or "")
    suffix = str(card.get("suffix") or "")
    label = str(card.get("label") or "").upper()
    val_str = _format_counter(val, prefix=prefix, suffix=suffix, decimals=decimals)

    tick_bump = 1.0
    if tau < count_dur and abs(to_v - from_v) >= 2:
        frac_part = abs(val - round(val))
        tick_bump = 1.0 + 0.035 * math.exp(-((frac_part * 5.0) ** 2))

    portrait = H > W
    card_w = max(180, int(round(W * float(card.get("width_frac", 0.48 if portrait else 0.26)))))
    label_px = max(13, int(round(card_w * 0.095)))
    val_px = max(24, int(round(card_w * 0.22)))
    f_lbl = get_font(card.get("font") or font_path, label_px)
    f_val = get_font(card.get("font") or font_path, val_px)

    while f_val.getlength(val_str) > card_w * 0.84 and val_px > 16:
        val_px = int(val_px * 0.88)
        f_val = get_font(card.get("font") or font_path, val_px)

    header_h = int(label_px * 1.9) if label else 0
    body_h = int(val_px * 1.75)
    card_h = header_h + body_h
    margin = 14
    im = Image.new("RGBA", (card_w + margin * 2, card_h + margin * 2), (0, 0, 0, 0))
    box = [margin, margin, margin + card_w, margin + card_h]
    rad = max(10, int(round(card_w * 0.06)))
    _draw_shadow_box(im, box, radius=rad, offset=6)

    d = ImageDraw.Draw(im, "RGBA")
    bw = max(3, int(round(card_w * 0.012)))
    d.rounded_rectangle(box, radius=rad, fill=PAPER_RGBA, outline=INK_RGBA, width=bw)

    accent_rgb = hex2rgb(card.get("accent") or RED_HEX)
    if label:
        d.rounded_rectangle(
            [margin, margin, margin + card_w, margin + header_h + rad // 2],
            radius=rad,
            fill=accent_rgb + (255,),
            outline=INK_RGBA,
            width=bw,
        )
        d.rectangle([margin + bw, margin + header_h, margin + card_w - bw, margin + header_h + rad // 2], fill=PAPER_RGBA)
        d.line([(margin, margin + header_h), (margin + card_w, margin + header_h)], fill=INK_RGBA, width=bw)
        lw = f_lbl.getlength(label)
        d.text((margin + (card_w - lw) / 2.0, margin + (header_h - label_px) / 2.0 - 1), label, font=f_lbl, fill=WHITE_RGBA)

    mid_y = margin + header_h + body_h // 2
    d.line([(margin + 6, mid_y), (margin + card_w - 6, mid_y)], fill=(195, 195, 200, 175), width=2)

    vw = f_val.getlength(val_str)
    vy = margin + header_h + (body_h - val_px) / 2.0 - 3
    d.text((margin + (card_w - vw) / 2.0, vy), val_str, font=f_val, fill=INK_RGBA)

    pm = premult(np.array(im))
    sc = pop_s * ex_s * tick_bump
    out_img, ax, ay = xform(pm, pm.shape[1] * sc, pm.shape[0] * sc, [0.5, 0.5])
    cx, cy = card.get("pos") or [0.5, 0.24 if portrait else 0.26]
    blit(canvas, out_img, cx * W - ax, cy * H - ay, alpha=alpha)


def _draw_comic_bubble(canvas, card, local_t, font_path, sprites, actors_map, sprites_meta, cam_layer, W, H):
    t0 = float(card.get("at", 0.0))
    dur = max(0.25, float(card.get("dur", 1.5)))
    t_end = t0 + dur
    tau = local_t - t0
    if tau < 0.0 or local_t > t_end:
        return

    ex_a, ex_s = _exit_alpha_scale(local_t, t0, t_end)
    pop_s = pop_overshoot(tau, 0.15)
    alpha = c01(tau / 0.05) * ex_a
    if alpha <= 0.01 or pop_s <= 0.02:
        return

    portrait = H > W
    bstyle = card.get("style", "thought")
    text = str(card.get("text") or "").strip()
    icons = card.get("icons") or []

    w_frac = float(card.get("width_frac", 0.54 if portrait else 0.28))
    bw_px = max(140, int(round(W * w_frac)))
    bh_px = max(86, int(round(bw_px * float(card.get("aspect_h", 0.44 if (text and not icons) else 0.56)))))
    tail_h = max(20, int(round(bh_px * 0.24)))
    margin = 12
    total_w = bw_px + margin * 2
    total_h = bh_px + tail_h + margin * 2

    im = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im, "RGBA")
    box = [margin, margin, margin + bw_px, margin + bh_px]
    rad = max(20, int(round(min(bw_px, bh_px) * 0.35)))
    stroke_w = max(3, int(round(bw_px * 0.014)))

    _draw_shadow_box(im, box, radius=rad, offset=5)
    d.rounded_rectangle(box, radius=rad, fill=WHITE_RGBA, outline=INK_RGBA, width=stroke_w)

    tail_side = card.get("tail", "left")
    tx = margin + int(bw_px * (0.28 if tail_side == "left" else 0.72 if tail_side == "right" else 0.50))
    if bstyle == "thought":
        r1 = max(6, int(tail_h * 0.28))
        r2 = max(4, int(tail_h * 0.16))
        d.ellipse([tx - r1, margin + bh_px + 2, tx + r1, margin + bh_px + 2 + 2 * r1], fill=WHITE_RGBA, outline=INK_RGBA, width=stroke_w)
        tx2 = tx - r1 if tail_side == "left" else (tx + r1 if tail_side == "right" else tx)
        d.ellipse([tx2 - r2, margin + bh_px + 2 * r1 + 4, tx2 + r2, margin + bh_px + 2 * r1 + 4 + 2 * r2], fill=WHITE_RGBA, outline=INK_RGBA, width=stroke_w)
    else:
        tip_x = tx - int(tail_h * 0.45) if tail_side == "left" else (tx + int(tail_h * 0.45) if tail_side == "right" else tx)
        poly = [(tx - 10, margin + bh_px - 2), (tx + 10, margin + bh_px - 2), (tip_x, margin + bh_px + tail_h - 2)]
        d.polygon(poly, fill=WHITE_RGBA, outline=INK_RGBA)
        d.line([(tx - 8, margin + bh_px - 1), (tx + 8, margin + bh_px - 1)], fill=WHITE_RGBA, width=stroke_w + 2)

    if text:
        t_px = max(16, int(round(bh_px * (0.34 if not icons else 0.22))))
        f_txt = get_font(card.get("font") or font_path, t_px)
        while f_txt.getlength(text) > bw_px * 0.84 and t_px > 13:
            t_px = int(t_px * 0.88)
            f_txt = get_font(card.get("font") or font_path, t_px)
        tw = f_txt.getlength(text)
        ty = margin + (bh_px - t_px) / 2.0 - 2 if not icons else margin + int(bh_px * 0.12)
        t_col = hex2rgb(card["text_color"]) + (255,) if card.get("text_color") else INK_RGBA
        d.text((margin + (bw_px - tw) / 2.0, ty), text, font=f_txt, fill=t_col)

    pm = premult(np.array(im))

    if icons:
        n_ic = len(icons)
        ic_y_frac = 0.62 if text else 0.50
        max_ic_h = bh_px * (0.50 if text else 0.66)
        max_ic_w = (bw_px * 0.82) / max(n_ic, 1)
        for idx_i, ic in enumerate(icons):
            ic_at = float(ic.get("at", idx_i * 0.22))
            ic_tau = tau - ic_at
            if ic_tau < 0.0:
                continue
            sp_id = ic.get("sprite")
            if not sp_id or sp_id not in sprites:
                continue
            ic_sc = pop_overshoot(ic_tau, 0.15)
            if ic_sc <= 0.02:
                continue
            src = sprites[sp_id]["frames"][0]
            sh, sw = src.shape[:2]
            scale_fit = min(max_ic_w / max(sw, 1), max_ic_h / max(sh, 1)) * 0.88 * ic_sc
            tw_i, th_i = sw * scale_fit, sh * scale_fit
            i_out, iax, iay = xform(src, tw_i, th_i, [0.5, 0.5])
            slot_x = margin + bw_px * ((idx_i + 0.5) / n_ic)
            slot_y = margin + bh_px * ic_y_frac
            blit(pm, i_out, slot_x - iax, slot_y - iay, alpha=1.0)

    sc = pop_s * ex_s
    out_img, ax, ay = xform(pm, pm.shape[1] * sc, pm.shape[0] * sc, [0.5, 1.0])

    att = card.get("attach_to")
    if isinstance(att, dict) and att.get("id") in actors_map:
        from animlib import eval_actor
        t_act = actors_map[att["id"]]
        st_t = eval_actor(t_act, local_t, actors_map, sprites_meta, H, W=W)
        off = att.get("offset") or [0.0, -0.34]
        bx, by = world_to_screen(st_t["wx"] + float(off[0]), st_t["wy"] + float(off[1]), cam_layer, W, H)
        blit(canvas, out_img, bx - ax, by - ay, alpha=alpha)
    else:
        cx, cy = card.get("pos") or [0.5, 0.34 if portrait else 0.36]
        blit(canvas, out_img, cx * W - ax, cy * H - ay, alpha=alpha)


def draw_motion_card(canvas, card, local_t, font_path, sprites, actors_map, sprites_meta, cam_layer, W, H):
    """Dispatch a single scene.cards[] entry."""
    kind = card.get("kind")
    if kind == "doc_card":
        _draw_doc_card(canvas, card, local_t, font_path, W, H)
    elif kind == "phone_ui":
        _draw_phone_ui(canvas, card, local_t, font_path, W, H)
    elif kind == "calendar_grid":
        _draw_calendar_grid(canvas, card, local_t, font_path, W, H)
    elif kind == "vs_split":
        _draw_vs_split(canvas, card, local_t, font_path, sprites, W, H)
    elif kind == "flip_counter":
        _draw_flip_counter(canvas, card, local_t, font_path, W, H)
    elif kind == "comic_bubble":
        _draw_comic_bubble(canvas, card, local_t, font_path, sprites, actors_map, sprites_meta, cam_layer, W, H)


def draw_comic_fx(canvas, fx, local_t, actors_map, sprites_meta, cam_layer, W, H, font_path="Inter-ExtraBold.ttf"):
    """Vector-crisp animated comic micro-gags pinned to any actor head or (wx, wy)."""
    t0 = float(fx.get("start", 0.0))
    t1 = float(fx.get("end", t0 + 1.5))
    if not (t0 <= local_t <= t1):
        return
    tau = local_t - t0
    effect = str(fx.get("effect") or "sweat_drops").lower()

    att = fx.get("attach_to")
    if isinstance(att, dict) and att.get("id") in actors_map:
        from animlib import eval_actor
        t_act = actors_map[att["id"]]
        st_t = eval_actor(t_act, local_t, actors_map, sprites_meta, H, W=W)
        off = att.get("offset") or [0.0, -0.06]
        cx, cy = world_to_screen(st_t["wx"] + float(off[0]), st_t["wy"] + float(off[1]), cam_layer, W, H)
    else:
        cx, cy = world_to_screen(float(fx.get("wx", 0.5)), float(fx.get("wy", 0.4)), cam_layer, W, H)

    size = max(48, int(round(H * float(fx.get("size_frac", 0.12)))))
    im = Image.new("RGBA", (size * 2, size * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im, "RGBA")
    mid = size

    if effect == "sweat_drops":
        for k, (dx, phase) in enumerate(((-0.42, 0.0), (0.44, 0.25), (0.28, 0.55))):
            u = ((tau * 1.6 + phase) % 1.0)
            px = mid + int(dx * size)
            py = mid - int(0.35 * size) + int(u * 0.75 * size)
            r = max(5, int(size * 0.11))
            d.polygon([(px, py - r * 2), (px - r, py), (px + r, py)], fill=(90, 195, 255, 240), outline=INK_RGBA)
            d.ellipse([px - r, py - r // 2, px + r, py + r + r // 2], fill=(90, 195, 255, 240), outline=INK_RGBA, width=2)
    elif effect == "cry_streams":
        wave = int(6 * math.sin(tau * 18.0))
        for side in (-1, 1):
            x0 = mid + side * int(size * 0.26)
            pts = [(x0, mid - int(size * 0.1)), (x0 + side * int(size * 0.42), mid + int(size * 0.25) + wave),
                   (x0 + side * int(size * 0.52), mid + int(size * 0.85))]
            d.line(pts, fill=(80, 185, 255, 235), width=max(6, int(size * 0.11)), joint="curve")
    elif effect == "angry_steam":
        for side in (-1, 1):
            u = (tau * 1.8) % 1.0
            px = mid + side * int(size * (0.42 + 0.35 * u))
            py = mid - int(size * (0.1 + 0.25 * u))
            r = max(6, int(size * (0.12 + 0.08 * u)))
            a = int(230 * (1.0 - u))
            d.ellipse([px - r, py - r, px + r, py + r], fill=(245, 245, 245, a), outline=(30, 30, 30, a), width=2)
    elif effect == "floating_hearts":
        for dx, ph in ((-0.35, 0.0), (0.05, 0.33), (0.38, 0.66)):
            u = (tau * 1.1 + ph) % 1.0
            px = mid + int(dx * size)
            py = mid + int(0.2 * size) - int(u * 0.85 * size)
            r = max(6, int(size * 0.11))
            a = int(245 * (1.0 - 0.5 * u))
            col = (235, 64, 96, a)
            d.ellipse([px - r, py - r, px, py], fill=col)
            d.ellipse([px, py - r, px + r, py], fill=col)
            d.polygon([(px - r, py - r // 3), (px + r, py - r // 3), (px, py + r)], fill=col)
    elif effect == "question_mark":
        sc_q = pop_overshoot(tau, 0.16)
        f_q = get_font(font_path, max(20, int(size * 0.72 * max(0.2, sc_q))))
        qw = f_q.getlength("?")
        d.text((mid - qw / 2.0, mid - int(size * 0.45)), "?", font=f_q, fill=(255, 210, 60, 255), stroke_width=4, stroke_fill=INK_RGBA)
    elif effect == "stars_above":
        for k in range(3):
            ang = tau * 3.8 + k * (2.0 * math.pi / 3.0)
            px = mid + int(math.cos(ang) * size * 0.48)
            py = mid - int(size * 0.25) + int(math.sin(ang) * size * 0.14)
            r = max(5, int(size * 0.10))
            d.regular_polygon((px, py, r), n_sides=5, fill=(255, 220, 60, 255), outline=INK_RGBA)

    pm = premult(np.array(im))
    blit(canvas, pm, cx - mid, cy - mid, alpha=1.0)


def draw_particle_rain(canvas, fx, local_t, sprites, W, H, seed=1):
    """Generic sprite emitter: 'rain' (top-down falling with flutter) or 'burst' (radial explosion)."""
    sp_id = fx.get("sprite")
    if not sp_id or sp_id not in sprites:
        return
    t0 = float(fx.get("start", 0.0))
    t1 = float(fx.get("end", t0 + 3.0))
    if not (t0 <= local_t <= t1):
        return
    tau = local_t - t0
    src = sprites[sp_id]["frames"][0]
    sh, sw = src.shape[:2]

    mode = fx.get("mode", "rain")
    count = max(1, min(60, int(fx.get("count", 16))))
    size_frac = float(fx.get("size_frac", 0.085))
    base_th = size_frac * H
    rng = np.random.default_rng(int(seed) + zlib.crc32(sp_id.encode()))

    if mode == "burst":
        ox, oy = fx.get("origin") or [0.5, 0.45]
        cx0, cy0 = ox * W, oy * H
        gravity = float(fx.get("gravity", 0.55)) * H
        for i in range(count):
            ang = rng.uniform(0, 2 * math.pi)
            spd = rng.uniform(0.28, 0.78) * min(W, H)
            rot_spd = rng.uniform(-240.0, 240.0)
            sc_i = rng.uniform(0.75, 1.25)
            delay = rng.uniform(0.0, 0.14)
            dt = tau - delay
            if dt <= 0.0:
                continue
            px = cx0 + math.cos(ang) * spd * dt
            py = cy0 + math.sin(ang) * spd * dt + 0.5 * gravity * dt * dt
            fade = c01(1.0 - max(0.0, (dt - 0.65) / 0.55))
            if fade <= 0.02 or py > H + base_th:
                continue
            th = base_th * sc_i
            tw = th * (sw / max(sh, 1))
            out_i, ax, ay = xform(src, tw, th, [0.5, 0.5], angle=rot_spd * dt)
            blit(canvas, out_i, px - ax, py - ay, alpha=fade)
    else:
        fall_dur = max(0.5, float(fx.get("fall_dur", 1.8)))
        for i in range(count):
            x_base = rng.uniform(0.06, 0.94) * W
            phase = rng.uniform(0.0, fall_dur)
            sway_amp = rng.uniform(8.0, 28.0)
            sway_f = rng.uniform(0.8, 1.8)
            rot0 = rng.uniform(-35.0, 35.0)
            rot_spd = rng.uniform(-90.0, 90.0)
            sc_i = rng.uniform(0.72, 1.20)
            u = ((tau + phase) % fall_dur) / fall_dur
            py = lerp(-base_th * 0.8, H + base_th * 0.8, u)
            px = x_base + sway_amp * math.sin(2 * math.pi * sway_f * tau + i)
            th = base_th * sc_i
            tw = th * (sw / max(sh, 1))
            out_i, ax, ay = xform(src, tw, th, [0.5, 0.5], angle=rot0 + rot_spd * tau)
            blit(canvas, out_i, px - ax, py - ay, alpha=float(fx.get("alpha", 0.95)))


def draw_stack_pile(canvas, fx, local_t, sprites, cam_layer, W, H, seed=1):
    """Staggered vertical stacking drop of any sprite onto (wx, wy) with squash-on-land."""
    sp_id = fx.get("sprite")
    if not sp_id or sp_id not in sprites:
        return
    t0 = float(fx.get("start", 0.0))
    t1 = float(fx.get("end", t0 + 2.5))
    if local_t < t0:
        return
    src = sprites[sp_id]["frames"][0]
    sh, sw = src.shape[:2]

    count = max(1, min(24, int(fx.get("count", 6))))
    wx = float(fx.get("wx", 0.5))
    wy = float(fx.get("wy", 0.78))
    size_frac = float(fx.get("size_frac", 0.12))
    step_frac = float(fx.get("step_frac", size_frac * 0.42))
    drop_dur = max(0.08, float(fx.get("drop_dur", 0.22)))
    stagger = max(0.04, (t1 - t0 - drop_dur) / max(count, 1))

    bx, by_base = world_to_screen(wx, wy, cam_layer, W, H)
    th = size_frac * cam_layer[0] * H
    tw = th * (sw / max(sh, 1))
    step_px = step_frac * cam_layer[0] * H
    rng = np.random.default_rng(int(seed) + zlib.crc32((sp_id + "_stack").encode()))

    for i in range(count):
        ti = t0 + i * stagger
        dt = local_t - ti
        if dt < 0.0:
            continue
        jx = float(rng.uniform(-0.08, 0.08)) * tw
        jang = float(rng.uniform(-4.5, 4.5))
        target_y = by_base - i * step_px
        if dt < drop_dur:
            u = ease_out_cubic(dt / drop_dur)
            py = lerp(target_y - H * 0.22, target_y, u)
            sx, sy = 1.0, 1.0
            a = c01(dt / 0.04)
        else:
            land_dt = dt - drop_dur
            py = target_y
            a = 1.0
            if land_dt < 0.14:
                k = math.sin(math.pi * (land_dt / 0.14))
                sx, sy = 1.0 + 0.12 * k, 1.0 - 0.10 * k
            else:
                sx, sy = 1.0, 1.0
        out_i, ax, ay = xform(src, tw, th, [0.5, 1.0], angle=jang, sx=sx, sy=sy)
        blit(canvas, out_i, bx + jx - ax, py - ay, alpha=a)


def derive_card_events(bp: dict) -> list[dict]:
    """Emit frame-snapped audio cues for cards[], comic_fx, particle_rain, and stack_pile (zero stamps)."""
    wins = scene_windows(bp)
    events = []
    for s, w in zip(bp.get("scenes", []), wins):
        v0 = w["vstart"]
        sid = s["id"]
        for ci, c in enumerate(s.get("cards") or []):
            if not isinstance(c, dict):
                continue
            cat = float(c.get("at", 0.0))
            ckind = c.get("kind", "doc_card")
            ref = c.get("id") or f"{sid}_{ckind}_{ci}"
            events.append({"t": round(v0 + cat, 3), "type": "prop_react", "ref": ref, "intensity": 2, "note": ckind})
            for ann in (c.get("annotations") or []):
                if not isinstance(ann, dict):
                    continue
                atype = str(ann.get("type") or "underline").strip().lower()
                if atype == "stamp":
                    continue
                aat = float(ann.get("at", 0.35))
                events.append({
                    "t": round(v0 + cat + aat, 3),
                    "type": "chart_tick",
                    "ref": f"{ref}_{atype}",
                    "intensity": 1,
                    "note": atype,
                })
            if ckind == "flip_counter":
                cdur = float(c.get("dur", 1.0))
                events.append({"t": round(v0 + cat + cdur, 3), "type": "key_number", "ref": ref, "intensity": 2, "note": "counter_end"})
        for fi, f in enumerate(s.get("fx") or []):
            if isinstance(f, dict) and f.get("kind") in ("particle_rain", "stack_pile", "comic_fx"):
                events.append({
                    "t": round(v0 + float(f.get("start", 0.0)), 3),
                    "type": "prop_react",
                    "ref": f"{sid}_{f['kind']}_{fi}",
                    "intensity": 2,
                    "note": f.get("effect") or f["kind"],
                })
    return events
