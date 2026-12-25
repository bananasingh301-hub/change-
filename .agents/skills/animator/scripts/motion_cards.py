#!/usr/bin/env python3
"""
motion_cards.py - Procedural 2D motion-graphics & comic_fx primitives for the Mixed-Media pipeline.

Provides clean, story-native procedural UI (eliminating AI-hallucinated text on tickets/phones/IDs)
and comic reaction micro-FX pinned to character heads (ZERO legacy top-level `stamps[]`/`overlays[]`/`widgets[]`):

  1. cards[] (scene-level list):
     - doc_card      : Clean document/ID/receipt/ticket card with animated red underline,
                       red circle, and red strikethrough + replacement text.
     - phone_ui      : Crisp smartphone screen with app header, balance odometer, notifications, or message bubbles.
     - calendar_grid : Monthly calendar grid with animated highlight icons and red X strikes.
     - calendar_flip : Red-top single-tile flip/tear or side-by-side DAY 1/2/3 row.
     - price_tag     : Swinging hanging sign / price tag with red strikeout, starburst new price, stamp & chain snap.
     - ink_markup    : Standalone animated red ink circle, underline, strikethrough, x_mark, prohibition, or starburst.
     - vs_split      : Bold split-screen comparison card (A vs B) with solid studio panels.
     - flip_counter  : Split-flap / odometer / year / dollar counter (including borderless mode).
     - comic_bubble  : Speech or thought bubble pinned above an actor (attach_to) or at pos.

  2. fx[] extensions:
     - comic_fx      : Vector-crisp micro-gags pinned to any head/actor (cry_streams,
                       angry_steam, floating_hearts, stars_above, question_mark).
     - particle_rain : Generic sprite rain or radial burst.
     - stack_pile    : Staggered vertical stacking drop of any sprite with squash-on-land.

Zero extra dependencies (OpenCV, NumPy, PIL, animlib).
"""
import math
import random
import zlib
import cv2
import numpy as np
from PIL import Image, ImageDraw

from animlib import (
    blit,
    c01,
    ease_in_cubic,
    ease_in_out_cubic,
    ease_out_back,
    ease_out_cubic,
    get_font,
    hex2rgb,
    iter_scene_panels,
    lerp,
    premult,
    scene_windows,
    world_to_screen,
    xform,
)

CARD_KINDS = {
    "doc_card",
    "phone_ui",
    "calendar_grid",
    "calendar_flip",
    "price_tag",
    "ink_markup",
    "vs_split",
    "flip_counter",
    "comic_bubble",
}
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


def _fit_font(font_path, text, max_w, max_px, min_px=12):
    px = max(min_px, int(max_px))
    f = get_font(font_path, px)
    while text and f.getlength(text) > max_w and px > min_px:
        px = max(min_px, int(px * 0.88))
        f = get_font(font_path, px)
    return f, px


def _wrap_text(font, text, max_w):
    """Word-wrap text into lines that fit within max_w pixels."""
    words = str(text or "").split()
    if not words:
        return []
    lines, cur = [], words[0]
    for w in words[1:]:
        cand = f"{cur} {w}"
        if font.getlength(cand) <= max_w:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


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

    max_text_w = max(60, card_w - pad_x * 2)
    f_title, title_px = _fit_font(card.get("font") or font_path, title, max_text_w, max(16, int(round(card_w * 0.082))), min_px=12)
    longest_ln = max(lines, key=len) if lines else ""
    f_line, line_px = _fit_font(card.get("font") or font_path, longest_ln, max_text_w, max(14, int(round(card_w * 0.068))), min_px=11)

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
                    f_rep, _ = _fit_font(card.get("font") or font_path, rep, max_text_w, max(14, int(round(line_px * 1.05))), min_px=11)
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
    inner_w = max(60, sbox[2] - sbox[0])
    f_hdr, hdr_fit_px = _fit_font(card.get("font") or font_path, app_title, inner_w - 24, hdr_px, min_px=11)
    hdr_y = margin + pad + 26
    hdr_h = int(hdr_px * 1.9)
    d.rounded_rectangle([sbox[0] + 8, hdr_y, sbox[2] - 8, hdr_y + hdr_h], radius=10, fill=accent)
    tw_h = f_hdr.getlength(app_title)
    d.text((margin + (pw - tw_h) / 2.0, hdr_y + max(2, int((hdr_h - hdr_fit_px) * 0.44))), app_title, font=f_hdr, fill=WHITE_RGBA)

    cur_y = hdr_y + int(hdr_px * 2.25)

    # Optional rolling balance odometer with vertical motion blur + popping green pill (curiousmotionz banking UI)
    bal = card.get("balance")
    if isinstance(bal, dict):
        b_lbl = str(bal.get("label") or "BALANCE").upper()
        f_blbl, _ = _fit_font(card.get("font") or font_path, b_lbl, inner_w * 0.90, max(11, int(pw * 0.052)), min_px=9)
        blw = f_blbl.getlength(b_lbl)
        d.text((margin + (pw - blw) / 2.0, cur_y), b_lbl, font=f_blbl, fill=(110, 115, 125, 255))
        cur_y += int(pw * 0.085)

        b_from = float(bal.get("from_val", 0))
        b_to = float(bal.get("to_val", 180000))
        b_dur = max(0.15, float(bal.get("dur", 0.9)))
        b_u = ease_out_cubic(c01(tau / b_dur))
        b_val = lerp(b_from, b_to, b_u)
        b_str = _format_counter(b_val, prefix=str(bal.get("prefix") or "$"), suffix=str(bal.get("suffix") or ""), decimals=int(bal.get("decimals", 0)))
        b_px = max(18, int(pw * 0.145))
        f_bval = get_font(card.get("font") or font_path, b_px)
        while f_bval.getlength(b_str) > (sbox[2] - sbox[0]) * 0.86 and b_px > 14:
            b_px = int(b_px * 0.88)
            f_bval = get_font(card.get("font") or font_path, b_px)
        bw_t = f_bval.getlength(b_str)
        # Render into temp strip to apply vertical odometer motion blur while rolling
        strip_h = int(b_px * 1.6)
        strip = Image.new("RGBA", (pw, strip_h), (0, 0, 0, 0))
        ds = ImageDraw.Draw(strip, "RGBA")
        ds.text(((pw - bw_t) / 2.0, int(b_px * 0.18)), b_str, font=f_bval, fill=INK_RGBA)
        if bal.get("odometer_blur", True) and 0.02 < (tau / b_dur) < 0.92:
            vel = max(0.0, 1.0 - (tau / b_dur))
            bk = max(3, int(round(13 * vel)) | 1)
            arr_s = np.array(strip).astype(np.float32)
            a_s = arr_s[..., 3:4] / 255.0
            arr_s[..., :3] *= a_s
            kern = np.zeros((bk, 1), dtype=np.float32)
            kern[:, 0] = 1.0 / bk
            arr_s = cv2.filter2D(arr_s, -1, kern)
            a_out = arr_s[..., 3:4] / 255.0
            arr_s[..., :3] = np.where(a_out > 1e-6, np.clip(arr_s[..., :3] / np.maximum(a_out, 1e-6), 0, 255), 0.0)
            strip = Image.fromarray(np.clip(arr_s, 0, 255).astype(np.uint8), "RGBA")
        im.alpha_composite(strip, (margin, cur_y))
        cur_y += strip_h + 6

        badge_txt = bal.get("badge_text")
        badge_at = float(bal.get("badge_at", b_dur + 0.05))
        if badge_txt and tau >= badge_at:
            b_sc = pop_overshoot(tau - badge_at, 0.14)
            badge_col = hex2rgb(bal.get("badge_color") or "#16A34A") + (255,)
            badge_s = str(badge_txt)
            b_target_px = max(13, int(pw * 0.072 * max(0.3, min(1.1, b_sc))))
            f_bg, bg_px = _fit_font(card.get("font") or font_path, badge_s, max(40, inner_w - 40), b_target_px, min_px=10)
            bgw = int(f_bg.getlength(badge_s)) + 24
            bgh = int(pw * 0.125)
            bx0 = margin + (pw - bgw) // 2
            d.rounded_rectangle([bx0, cur_y, bx0 + bgw, cur_y + bgh], radius=bgh // 2, fill=badge_col)
            d.text((bx0 + 12, cur_y + max(2, int((bgh - bg_px) * 0.42))), badge_s, font=f_bg, fill=WHITE_RGBA)
            cur_y += bgh + 12

    # Sequential pop-in message/notification rows
    msgs = card.get("messages") or card.get("lines") or []
    msg_px = max(13, int(pw * 0.062))
    max_msg_w = max(40, inner_w - 44)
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
        if tau < m_at:
            continue
        f_msg = get_font(card.get("font") or font_path, msg_px)
        m_lines = _wrap_text(f_msg, m_txt, max_msg_w)
        if not m_lines:
            continue
        longest_ml = max(m_lines, key=f_msg.getlength)
        use_px = msg_px
        if f_msg.getlength(longest_ml) > max_msg_w or len(m_lines) > 2:
            f_msg, use_px = _fit_font(card.get("font") or font_path, longest_ml, max_msg_w, max(10, int(msg_px * 0.88)), min_px=10)
            m_lines = _wrap_text(f_msg, m_txt, max_msg_w)
        line_step = int(use_px * 1.28)
        pad_v = max(8, int(use_px * 0.45))
        bh = pad_v * 2 + line_step * len(m_lines)
        if cur_y + bh > sbox[3] - 10:
            continue
        r_tau = tau - m_at
        r_slide = int(14 * (1.0 - ease_out_cubic(c01(r_tau / 0.12))))
        d.rounded_rectangle([sbox[0] + 12, cur_y + r_slide, sbox[2] - 12, cur_y + bh + r_slide], radius=12, fill=m_col, outline=(210, 214, 220, 255), width=2)
        for li, ln in enumerate(m_lines):
            d.text((sbox[0] + 22, cur_y + r_slide + pad_v + li * line_step), ln, font=f_msg, fill=t_col)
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
    f_m, m_px = _fit_font(card.get("font") or font_path, month, cw * 0.88, max(16, int(hdr_h * 0.52)), min_px=11)
    mw = f_m.getlength(month)
    d.text((margin + (cw - mw) / 2.0, margin + max(2, int((hdr_h - m_px) * 0.44))), month, font=f_m, fill=WHITE_RGBA)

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

    max_side_w = (cw // 2) * 0.84
    base_t_px = max(16, int(ch * 0.18))
    lt = str(card.get("left_title") or "").upper()
    rt = str(card.get("right_title") or "").upper()
    if lt:
        f_lt, _ = _fit_font(card.get("font") or font_path, lt, max_side_w, base_t_px, min_px=11)
        d.text((margin + (cw // 2 - f_lt.getlength(lt)) / 2.0, margin + ch - int(ch * 0.28)), lt, font=f_lt, fill=WHITE_RGBA)
    if rt:
        f_rt, _ = _fit_font(card.get("font") or font_path, rt, max_side_w, base_t_px, min_px=11)
        d.text((mid_x + (cw // 2 - f_rt.getlength(rt)) / 2.0, margin + ch - int(ch * 0.28)), rt, font=f_rt, fill=WHITE_RGBA)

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
    if str(card.get("style", "card")).lower() == "borderless":
        val_px = max(32, int(round(H * float(card.get("size_frac", 0.078 if portrait else 0.088)))))
        lbl_px = max(16, int(round(val_px * 0.44)))
        f_lbl = get_font(card.get("font") or font_path, lbl_px)
        f_val = get_font(card.get("font") or font_path, val_px)
        vw = int(math.ceil(f_val.getlength(val_str)))
        lw = int(math.ceil(f_lbl.getlength(label))) if label else 0
        sw_st = max(4, int(val_px * 0.12))
        cw = max(vw, lw) + sw_st * 4 + 24
        ch = (int(lbl_px * 1.45) if label else 0) + int(val_px * 1.45) + sw_st * 4 + 16
        im = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        d = ImageDraw.Draw(im, "RGBA")
        y_off = sw_st + 6
        if label:
            lcol = hex2rgb(card.get("label_color") or "#FFFFFF") + (255,)
            d.text(((cw - lw) / 2.0, y_off), label, font=f_lbl, fill=lcol, stroke_width=max(3, sw_st // 2), stroke_fill=INK_RGBA)
            y_off += int(lbl_px * 1.35)
        vcol = hex2rgb(card.get("color") or card.get("accent") or "#FFFFFF") + (255,)
        d.text(((cw - vw) / 2.0, y_off), val_str, font=f_val, fill=vcol, stroke_width=sw_st, stroke_fill=INK_RGBA)
        arr = np.array(im)
        if card.get("odometer_blur") and 0.02 < (tau / count_dur) < 0.90:
            vel = max(0.0, 1.0 - (tau / count_dur))
            bk = max(3, int(round(15 * vel)) | 1)
            arr_f = arr.astype(np.float32)
            a_f = arr_f[..., 3:4] / 255.0
            arr_f[..., :3] *= a_f
            kern = np.zeros((bk, 1), dtype=np.float32)
            kern[:, 0] = 1.0 / bk
            arr_f = cv2.filter2D(arr_f, -1, kern)
            a_out = arr_f[..., 3:4] / 255.0
            arr_f[..., :3] = np.where(a_out > 1e-6, np.clip(arr_f[..., :3] / np.maximum(a_out, 1e-6), 0, 255), 0.0)
            arr = np.clip(arr_f, 0, 255).astype(np.uint8)
        pm = premult(arr)
        sc = pop_s * ex_s * tick_bump
        out_img, ax, ay = xform(pm, pm.shape[1] * sc, pm.shape[0] * sc, [0.5, 0.5])
        cx, cy = card.get("pos") or [0.5, 0.16 if portrait else 0.20]
        blit(canvas, out_img, cx * W - ax, cy * H - ay, alpha=alpha)
        return

    card_w = max(180, int(round(W * float(card.get("width_frac", 0.48 if portrait else 0.26)))))
    label_px = max(13, int(round(card_w * 0.095)))
    val_px = max(24, int(round(card_w * 0.22)))
    f_lbl, label_px = _fit_font(card.get("font") or font_path, label, card_w * 0.88, label_px, min_px=10)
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


def _draw_comic_bubble(canvas, card, local_t, font_path, sprites, actors_map, sprites_meta, cam_layer, W, H, cam_layers=None):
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
        max_tw = bw_px * 0.82
        max_th = bh_px * (0.76 if not icons else 0.36)
        f_txt = get_font(card.get("font") or font_path, t_px)
        t_lines = _wrap_text(f_txt, text, max_tw)
        while t_px > 11:
            line_h = int(t_px * 1.22)
            too_wide = any(f_txt.getlength(ln) > max_tw for ln in t_lines)
            too_tall = len(t_lines) * line_h > max_th
            if not too_wide and not too_tall:
                break
            t_px = max(11, int(t_px * 0.88))
            f_txt = get_font(card.get("font") or font_path, t_px)
            t_lines = _wrap_text(f_txt, text, max_tw)
        line_h = int(t_px * 1.22)
        block_h = len(t_lines) * line_h
        ty0 = margin + (bh_px - block_h) / 2.0 - 1 if not icons else margin + int(bh_px * 0.10)
        t_col = hex2rgb(card["text_color"]) + (255,) if card.get("text_color") else INK_RGBA
        for li, ln in enumerate(t_lines):
            tw = f_txt.getlength(ln)
            d.text((margin + (bw_px - tw) / 2.0, ty0 + li * line_h), ln, font=f_txt, fill=t_col)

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
            ic_sc = pop_overshoot(ic_tau, 0.15)
            if ic_sc <= 0.02:
                continue
            slot_x = margin + bw_px * ((idx_i + 0.5) / n_ic)
            slot_y = margin + bh_px * ic_y_frac
            sym = ic.get("symbol")
            if sym:
                sym = str(sym).lower()
                s_sz = int(min(max_ic_w, max_ic_h) * 0.72 * ic_sc)
                if s_sz >= 8:
                    sim = Image.new("RGBA", (s_sz * 2, s_sz * 2), (0, 0, 0, 0))
                    sd = ImageDraw.Draw(sim, "RGBA")
                    scol = hex2rgb(ic.get("color") or "#D32F2F") + (255,)
                    c0 = s_sz
                    r0 = int(s_sz * 0.45)
                    sw0 = max(4, int(s_sz * 0.16))
                    if sym == "arrow":
                        sd.line([(c0 - r0, c0), (c0 + int(r0 * 0.65), c0)], fill=scol, width=sw0)
                        sd.polygon([(c0 + r0, c0), (c0 + int(r0 * 0.2), c0 - int(r0 * 0.6)), (c0 + int(r0 * 0.2), c0 + int(r0 * 0.6))], fill=scol)
                    elif sym == "x":
                        sd.line([(c0 - r0, c0 - r0), (c0 + r0, c0 + r0)], fill=scol, width=sw0)
                        sd.line([(c0 + r0, c0 - r0), (c0 - r0, c0 + r0)], fill=scol, width=sw0)
                    elif sym == "plus":
                        sd.line([(c0 - r0, c0), (c0 + r0, c0)], fill=scol, width=sw0)
                        sd.line([(c0, c0 - r0), (c0, c0 + r0)], fill=scol, width=sw0)
                    elif sym == "equals":
                        sd.line([(c0 - r0, c0 - int(r0 * 0.35)), (c0 + r0, c0 - int(r0 * 0.35))], fill=scol, width=sw0)
                        sd.line([(c0 - r0, c0 + int(r0 * 0.35)), (c0 + r0, c0 + int(r0 * 0.35))], fill=scol, width=sw0)
                    elif sym == "check":
                        sd.line([(c0 - r0, c0), (c0 - int(r0 * 0.2), c0 + int(r0 * 0.7)), (c0 + r0, c0 - int(r0 * 0.7))], fill=scol, width=sw0, joint="curve")
                    spm = premult(np.array(sim))
                    blit(pm, spm, slot_x - c0, slot_y - c0, alpha=1.0)
                continue
            sp_id = ic.get("sprite")
            if not sp_id or sp_id not in sprites:
                continue
            src = sprites[sp_id]["frames"][0]
            sh, sw = src.shape[:2]
            scale_fit = min(max_ic_w / max(sw, 1), max_ic_h / max(sh, 1)) * 0.88 * ic_sc
            tw_i, th_i = sw * scale_fit, sh * scale_fit
            i_out, iax, iay = xform(src, tw_i, th_i, [0.5, 0.5])
            blit(pm, i_out, slot_x - iax, slot_y - iay, alpha=1.0)

    sc = pop_s * ex_s
    out_img, ax, ay = xform(pm, pm.shape[1] * sc, pm.shape[0] * sc, [0.5, 1.0])

    att = card.get("attach_to")
    if isinstance(att, dict) and att.get("id") in actors_map:
        from animlib import eval_actor
        t_act = actors_map[att["id"]]
        st_t = eval_actor(t_act, local_t, actors_map, sprites_meta, H, W=W)
        off = att.get("offset") or [0.0, -0.34]
        eff_cam = cam_layer
        if cam_layers is not None:
            t_layer = st_t.get("cam_layer_override") or t_act.get("layer", 2)
            eff_cam = cam_layers[0] if t_layer == 1 else cam_layers[1]
        bx, by = world_to_screen(st_t["wx"] + float(off[0]), st_t["wy"] + float(off[1]), eff_cam, W, H)
        blit(canvas, out_img, bx - ax, by - ay, alpha=alpha)
    else:
        cx, cy = card.get("pos") or [0.5, 0.34 if portrait else 0.36]
        blit(canvas, out_img, cx * W - ax, cy * H - ay, alpha=alpha)


def _draw_calendar_flip(canvas, card, local_t, font_path, W, H):
    """Red-top single-tile calendar flip/tear or side-by-side DAY 1/2/3 row."""
    t0 = float(card.get("at", 0.0))
    dur = max(0.3, float(card.get("dur", 1.8)))
    t_end = t0 + dur
    tau = local_t - t0
    if tau < 0.0 or local_t > t_end:
        return
    ex_a, ex_s = _exit_alpha_scale(local_t, t0, t_end)
    alpha = c01(tau / 0.06) * ex_a
    if alpha <= 0.01:
        return

    portrait = H > W
    mode = str(card.get("mode") or "flip").lower()
    accent = hex2rgb(card.get("accent") or "#C62828") + (255,)
    label = str(card.get("label") or "YEAR").upper()
    cx, cy = card.get("pos") or [0.75 if portrait else 0.72, 0.24]

    def _tile(lbl_s, val_s, tile_w, tear_u=0.0):
        hdr_h = int(tile_w * 0.28)
        body_h = int(tile_w * 0.80)
        th = hdr_h + body_h
        m = 10
        im = Image.new("RGBA", (tile_w + m * 2, th + m * 2), (0, 0, 0, 0))
        box = [m, m, m + tile_w, m + th]
        _draw_shadow_box(im, box, radius=8, offset=5)
        d = ImageDraw.Draw(im, "RGBA")
        d.rounded_rectangle(box, radius=8, fill=WHITE_RGBA, outline=INK_RGBA, width=3)
        d.rounded_rectangle([m, m, m + tile_w, m + hdr_h], radius=8, fill=accent, outline=INK_RGBA, width=3)
        f_l, l_px = _fit_font(card.get("font") or font_path, lbl_s, tile_w * 0.86, max(12, int(hdr_h * 0.62)), min_px=10)
        lw = f_l.getlength(lbl_s)
        d.text((m + (tile_w - lw) / 2.0, m + max(2, int((hdr_h - l_px) * 0.42))), lbl_s, font=f_l, fill=WHITE_RGBA)
        v_px = max(20, int(body_h * 0.64))
        f_v = get_font(card.get("font") or font_path, v_px)
        while f_v.getlength(val_s) > tile_w * 0.84 and v_px > 14:
            v_px = int(v_px * 0.88)
            f_v = get_font(card.get("font") or font_path, v_px)
        vw = f_v.getlength(val_s)
        d.text((m + (tile_w - vw) / 2.0, m + hdr_h + (body_h - v_px) / 2.0 - 2), val_s, font=f_v, fill=INK_RGBA)
        pm = premult(np.array(im))
        if tear_u > 0.01:
            # Draw tearing blank page peeling off to the right
            peel_im = Image.new("RGBA", (tile_w + m * 2, th + m * 2), (0, 0, 0, 0))
            pd = ImageDraw.Draw(peel_im, "RGBA")
            pd.rectangle([m + 2, m + hdr_h, m + tile_w - 2, m + th - 2], fill=(248, 248, 245, 245), outline=INK_RGBA, width=2)
            peel_pm = premult(np.array(peel_im))
            p_out, pax, pay = xform(peel_pm, peel_pm.shape[1], peel_pm.shape[0], [0.5, 0.5], angle=tear_u * 32.0)
            blit(pm, p_out, pm.shape[1] * 0.5 + tear_u * tile_w * 1.15 - pax, pm.shape[0] * 0.5 + tear_u * tile_w * 0.25 - pay, alpha=1.0 - tear_u)
        return pm

    if mode == "row":
        items = card.get("values") or [1, 2, 3]
        tile_w = max(68, int(round(W * float(card.get("tile_width_frac", 0.14 if portrait else 0.08)))))
        gap = int(tile_w * 0.14)
        step_dt = float(card.get("step_dt", 0.35))
        total_w = len(items) * tile_w + max(0, len(items) - 1) * gap
        x_start = cx * W - total_w / 2.0
        for idx_i, val_i in enumerate(items):
            dt_i = tau - idx_i * step_dt
            if dt_i < 0.0:
                continue
            sc_i = pop_overshoot(dt_i, 0.14) * ex_s
            pm_i = _tile(label, str(val_i), tile_w)
            out_i, ax, ay = xform(pm_i, pm_i.shape[1] * sc_i, pm_i.shape[0] * sc_i, [0.5, 0.5])
            blit(canvas, out_i, x_start + idx_i * (tile_w + gap) + tile_w * 0.5 - ax, cy * H - ay, alpha=alpha)
    else:
        tile_w = max(110, int(round(W * float(card.get("width_frac", 0.22 if portrait else 0.13)))))
        vals = card.get("values")
        if vals and isinstance(vals, list):
            flip_dur = max(0.15, float(card.get("flip_dur", dur * 0.65)))
            idx = min(len(vals) - 1, int(c01(tau / flip_dur) * len(vals)))
            val_s = str(vals[idx])
        else:
            from_v = float(card.get("from_val", 1))
            to_v = float(card.get("to_val", 30))
            flip_dur = max(0.15, float(card.get("flip_dur", dur * 0.6)))
            val_s = str(int(round(lerp(from_v, to_v, ease_out_cubic(c01(tau / flip_dur))))))
        tear_u = 0.0
        if mode == "tear":
            tear_at = float(card.get("tear_at", 0.35))
            tear_dur = max(0.15, float(card.get("tear_dur", 0.35)))
            if tau >= tear_at:
                tear_u = c01((tau - tear_at) / tear_dur)
                if card.get("tear_to") is not None:
                    val_s = str(card["tear_to"])
        sc = pop_overshoot(tau, 0.15) * ex_s
        pm = _tile(label, val_s, tile_w, tear_u=tear_u)
        out_img, ax, ay = xform(pm, pm.shape[1] * sc, pm.shape[0] * sc, [0.5, 0.5])
        blit(canvas, out_img, cx * W - ax, cy * H - ay, alpha=alpha)


def _draw_price_tag(canvas, card, local_t, font_path, W, H):
    """Hanging sign / price tag with pendulum swing, red strikeout + starburst new price, stamp & chain snap."""
    t0 = float(card.get("at", 0.0))
    dur = max(0.3, float(card.get("dur", 2.0)))
    t_end = t0 + dur
    tau = local_t - t0
    if tau < 0.0 or local_t > t_end:
        return
    ex_a, ex_s = _exit_alpha_scale(local_t, t0, t_end)
    pop_s = pop_overshoot(tau, 0.16) * ex_s
    alpha = c01(tau / 0.06) * ex_a
    if alpha <= 0.01 or pop_s <= 0.02:
        return

    portrait = H > W
    style = str(card.get("style") or "hanging_sign").lower()
    tw_px = max(180, int(round(W * float(card.get("width_frac", 0.44 if portrait else 0.25)))))
    th_px = int(round(tw_px * float(card.get("aspect", 0.52))))
    chain_h = int(th_px * 0.45) if style == "hanging_sign" else int(th_px * 0.25)
    m = 20
    im = Image.new("RGBA", (tw_px + m * 2, th_px + chain_h + m * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im, "RGBA")

    # Hanging chains or tag strings
    snap_at = card.get("chain_snap_at")
    snapped = snap_at is not None and tau >= float(snap_at)
    if style == "hanging_sign":
        lx, rx = m + int(tw_px * 0.16), m + int(tw_px * 0.84)
        if not snapped:
            for y_c in range(m, m + chain_h, 10):
                d.ellipse([lx - 4, y_c, lx + 4, y_c + 8], outline=(195, 200, 208, 255), width=2)
        for y_c in range(m, m + chain_h, 10):
            d.ellipse([rx - 4, y_c, rx + 4, y_c + 8], outline=(195, 200, 208, 255), width=2)
    else:
        cx_s = m + tw_px // 2
        d.line([(cx_s, m), (m + int(tw_px * 0.22), m + chain_h)], fill=(235, 235, 235, 255), width=3)
        d.line([(cx_s, m), (m + int(tw_px * 0.78), m + chain_h)], fill=(235, 235, 235, 255), width=3)

    box = [m, m + chain_h, m + tw_px, m + chain_h + th_px]
    _draw_shadow_box(im, box, radius=10, offset=6)
    bg_col = hex2rgb(card.get("bg_color") or ("#C62828" if style == "hanging_sign" else "#FFFFFF")) + (255,)
    txt_col = hex2rgb(card.get("text_color") or ("#FFFFFF" if style == "hanging_sign" else "#C62828")) + (255,)
    d.rounded_rectangle(box, radius=10, fill=bg_col, outline=INK_RGBA, width=4)

    text = str(card.get("text") or "-70%")
    t_px = max(22, int(th_px * 0.56))
    f_t = get_font(card.get("font") or font_path, t_px)
    while f_t.getlength(text) > tw_px * 0.84 and t_px > 14:
        t_px = int(t_px * 0.88)
        f_t = get_font(card.get("font") or font_path, t_px)
    t_w = f_t.getlength(text)
    d.text((m + (tw_px - t_w) / 2.0, m + chain_h + (th_px - t_px) / 2.0 - 2), text, font=f_t, fill=txt_col)

    # Optional animated red strikeout
    strike_at = card.get("strike_at")
    if strike_at is not None and tau >= float(strike_at):
        su = ease_out_cubic(c01((tau - float(strike_at)) / 0.18))
        sx0 = m + int(tw_px * 0.10)
        sx1 = int(lerp(sx0, m + int(tw_px * 0.90), su))
        sy = m + chain_h + th_px // 2
        d.line([(sx0, sy), (sx1, sy)], fill=(215, 28, 28, 255), width=max(5, int(th_px * 0.08)))

    # Optional red jagged starburst new price (e.g., €1.40)
    new_text = card.get("new_text")
    rep_at = card.get("replace_at")
    if new_text and rep_at is not None and tau >= float(rep_at):
        ru = pop_overshoot(tau - float(rep_at), 0.15)
        r_outer = int(min(tw_px, th_px) * 0.56 * ru)
        r_inner = int(r_outer * 0.72)
        bcx, bcy = m + tw_px // 2, m + chain_h + th_px // 2
        pts = []
        n_pts = 16
        for k in range(n_pts * 2):
            ang = k * math.pi / n_pts
            rr = r_outer if k % 2 == 0 else r_inner
            pts.append((bcx + rr * math.cos(ang), bcy + rr * math.sin(ang)))
        if len(pts) >= 6:
            d.polygon(pts, fill=(215, 28, 28, 255), outline=WHITE_RGBA)
            new_s = str(new_text)
            n_target_px = max(16, int(th_px * 0.36 * max(0.3, min(1.05, ru))))
            f_n, n_px = _fit_font(card.get("font") or font_path, new_s, max(24, int(r_inner * 1.65)), n_target_px, min_px=10)
            nw = f_n.getlength(new_s)
            d.text((bcx - nw / 2.0, bcy - n_px * 0.55), new_s, font=f_n, fill=WHITE_RGBA)

    # Rubber stamp overlays (stamp_text) are banned for visual consistency with doc_card

    pm = premult(np.array(im))
    amp = float(card.get("swing_amp_deg", 6.0))
    freq = float(card.get("swing_freq", 0.85))
    ang = amp * math.exp(-0.55 * tau) * math.sin(2.0 * math.pi * freq * tau)
    anchor = [0.5, 0.05]
    if snapped:
        tau_sn = tau - float(snap_at)
        anchor = [0.84, 0.08]
        ang += -26.0 * (1.0 - math.exp(-4.0 * tau_sn) * math.cos(9.0 * tau_sn))
    out_img, ax, ay = xform(pm, pm.shape[1] * pop_s, pm.shape[0] * pop_s, anchor, angle=ang)
    cx, cy = card.get("pos") or [0.5, 0.20 if portrait else 0.18]
    blit(canvas, out_img, cx * W - ax, cy * H - ay, alpha=alpha)


def _draw_ink_markup(canvas, card, local_t, font_path, W, H):
    """Standalone animated red hand-drawn ink markup: circle, underline, strikethrough, x_mark, prohibition, starburst."""
    t0 = float(card.get("at", 0.0))
    draw_dur = max(0.12, float(card.get("dur", 0.35)))
    hold = float(card.get("hold", 1.2))
    t_end = t0 + draw_dur + hold
    tau = local_t - t0
    if tau < 0.0 or local_t > t_end:
        return
    ex_a, _ = _exit_alpha_scale(local_t, t0, t_end)
    alpha = c01(tau / 0.04) * ex_a
    if alpha <= 0.01:
        return

    u = ease_out_cubic(c01(tau / draw_dur))
    shape = str(card.get("shape") or "circle").lower()
    col = hex2rgb(card.get("color") or "#D32F2F") + (255,)
    cx, cy = card.get("pos") or [0.5, 0.45]
    sz = card.get("size") or [0.28, 0.14]
    bw_px = max(48, int(round(W * float(sz[0]))))
    bh_px = max(36, int(round(H * float(sz[1]))))
    pad = 24
    im = Image.new("RGBA", (bw_px + pad * 2, bh_px + pad * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im, "RGBA")
    sw = max(5, int(round(min(bw_px, bh_px) * 0.085)))

    if shape == "circle":
        n_seg = max(4, int(round(44 * u)))
        pts = []
        for k in range(n_seg + 1):
            ang = -math.pi * 0.65 + (k / 44.0) * (2.0 * math.pi * 1.05)
            rx, ry = bw_px * 0.48, bh_px * 0.46
            pts.append((pad + bw_px * 0.5 + rx * math.cos(ang), pad + bh_px * 0.5 + ry * math.sin(ang)))
        if len(pts) >= 2:
            d.line(pts, fill=col, width=sw, joint="curve")
    elif shape in ("underline", "strikethrough"):
        y_line = pad + (int(bh_px * 0.82) if shape == "underline" else bh_px // 2)
        x_end = pad + int(bw_px * u)
        d.line([(pad, y_line), (x_end, y_line)], fill=col, width=sw)
    elif shape == "x_mark":
        u1 = c01(u * 2.0)
        u2 = c01((u - 0.45) * 2.0)
        sw_x = max(8, int(min(bw_px, bh_px) * 0.16))
        if u1 > 0:
            d.line([(pad, pad), (pad + bw_px * u1, pad + bh_px * u1)], fill=WHITE_RGBA, width=sw_x + 6)
            d.line([(pad, pad), (pad + bw_px * u1, pad + bh_px * u1)], fill=col, width=sw_x)
        if u2 > 0:
            d.line([(pad + bw_px, pad), (pad + bw_px * (1.0 - u2), pad + bh_px * u2)], fill=WHITE_RGBA, width=sw_x + 6)
            d.line([(pad + bw_px, pad), (pad + bw_px * (1.0 - u2), pad + bh_px * u2)], fill=col, width=sw_x)
    elif shape == "prohibition":
        sc = pop_overshoot(tau, 0.15)
        r = int(min(bw_px, bh_px) * 0.46 * sc)
        mx, my = pad + bw_px // 2, pad + bh_px // 2
        if r > 6:
            d.ellipse([mx - r, my - r, mx + r, my + r], outline=col, width=max(8, int(r * 0.22)))
            off = int(r * 0.70)
            d.line([(mx - off, my - off), (mx + off, my + off)], fill=col, width=max(8, int(r * 0.20)))
    elif shape == "starburst":
        sc = pop_overshoot(tau, 0.12)
        r_out = int(min(bw_px, bh_px) * 0.48 * sc)
        r_in = int(r_out * 0.46)
        mx, my = pad + bw_px // 2, pad + bh_px // 2
        pts = []
        for k in range(20):
            ang = k * math.pi / 10.0
            rr = r_out if k % 2 == 0 else r_in
            pts.append((mx + rr * math.cos(ang), my + rr * math.sin(ang)))
        if len(pts) >= 6:
            d.polygon(pts, fill=WHITE_RGBA, outline=INK_RGBA)

    pm = premult(np.array(im))
    ang = float(card.get("angle_deg", 0.0))
    out_img, ax, ay = xform(pm, pm.shape[1], pm.shape[0], [0.5, 0.5], angle=ang)
    blit(canvas, out_img, cx * W - ax, cy * H - ay, alpha=alpha)


def draw_motion_card(canvas, card, local_t, font_path, sprites, actors_map, sprites_meta, cam_layer, W, H, cam_layers=None):
    """Dispatch a single scene.cards[] entry."""
    kind = card.get("kind")
    if kind == "doc_card":
        _draw_doc_card(canvas, card, local_t, font_path, W, H)
    elif kind == "phone_ui":
        _draw_phone_ui(canvas, card, local_t, font_path, W, H)
    elif kind == "calendar_grid":
        _draw_calendar_grid(canvas, card, local_t, font_path, W, H)
    elif kind == "calendar_flip":
        _draw_calendar_flip(canvas, card, local_t, font_path, W, H)
    elif kind == "price_tag":
        _draw_price_tag(canvas, card, local_t, font_path, W, H)
    elif kind == "ink_markup":
        _draw_ink_markup(canvas, card, local_t, font_path, W, H)
    elif kind == "vs_split":
        _draw_vs_split(canvas, card, local_t, font_path, sprites, W, H)
    elif kind == "flip_counter":
        _draw_flip_counter(canvas, card, local_t, font_path, W, H)
    elif kind == "comic_bubble":
        _draw_comic_bubble(canvas, card, local_t, font_path, sprites, actors_map, sprites_meta, cam_layer, W, H, cam_layers=cam_layers)


def draw_comic_fx(canvas, fx, local_t, actors_map, sprites_meta, cam_layer, W, H, font_path="Inter-ExtraBold.ttf", cam_layers=None):
    """Vector-crisp animated comic micro-gags pinned to any actor head or (wx, wy)."""
    t0 = float(fx.get("start", 0.0))
    t1 = float(fx.get("end", t0 + 1.5))
    if not (t0 <= local_t <= t1):
        return
    tau = local_t - t0
    effect = str(fx.get("effect") or "question_mark").lower()

    att = fx.get("attach_to") or ({"id": fx["target"]} if fx.get("target") else None)
    if isinstance(att, dict) and att.get("id") in actors_map:
        from animlib import eval_actor
        t_act = actors_map[att["id"]]
        st_t = eval_actor(t_act, local_t, actors_map, sprites_meta, H, W=W)
        eff_cam = cam_layer
        if cam_layers is not None:
            t_layer = st_t.get("cam_layer_override") or t_act.get("layer", 2)
            eff_cam = cam_layers[0] if t_layer == 1 else cam_layers[1]
        contact_fx = effect == "cry_streams"
        if "offset" in att and att["offset"]:
            off = [float(att["offset"][0]), float(att["offset"][1])]
        else:
            off = [0.0, -0.08]
        cx, cy = world_to_screen(st_t["wx"] + off[0], st_t["wy"] + off[1], eff_cam, W, H)
        cy += float(st_t.get("yoff", 0.0))
        zoom_k = float(eff_cam[0])
        if "size_frac" in fx:
            size = max(48, int(round(H * float(fx["size_frac"]) * (zoom_k if contact_fx else 1.0))))
        else:
            size = max(48, int(round(H * 0.12 * zoom_k)))
    else:
        cx, cy = world_to_screen(float(fx.get("wx", 0.5)), float(fx.get("wy", 0.4)), cam_layer, W, H)
        size = max(48, int(round(H * float(fx.get("size_frac", 0.12)))))
    im = Image.new("RGBA", (size * 2, size * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im, "RGBA")
    mid = size

    if effect == "cry_streams":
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
    elif effect == "cartoon_dust":
        u_d = c01(tau / max(t1 - t0, 0.25))
        sc_d = ease_out_back(c01(u_d * 2.5), s=1.1)
        fade_d = int(255 * c01(1.0 - max(0.0, (u_d - 0.65) / 0.35)))
        fill_c = hex2rgb(fx.get("color") or "#D2B48C") + (fade_d,)
        out_c = (20, 20, 20, fade_d)
        lobes = [(-0.42, 0.08, 0.36), (-0.18, -0.22, 0.38), (0.20, -0.20, 0.36), (0.44, 0.08, 0.34), (0.0, 0.16, 0.42)]
        for dx, dy, rf in lobes:
            rr = max(6, int(size * rf * sc_d))
            px = mid + int(dx * size * sc_d)
            py = mid + int(dy * size * sc_d)
            d.ellipse([px - rr, py - rr, px + rr, py + rr], fill=out_c)
        for dx, dy, rf in lobes:
            rr = max(4, int(size * rf * sc_d) - 4)
            px = mid + int(dx * size * sc_d)
            py = mid + int(dy * size * sc_d)
            d.ellipse([px - rr, py - rr, px + rr, py + rr], fill=fill_c)
    elif effect == "impact_starburst":
        sc_b = pop_overshoot(tau, 0.10)
        r_out = int(size * 0.72 * sc_b)
        r_in = int(r_out * 0.42)
        pts = []
        for k in range(20):
            ang = k * math.pi / 10.0 + tau * 1.2
            rr = r_out if k % 2 == 0 else r_in
            pts.append((mid + rr * math.cos(ang), mid + rr * math.sin(ang)))
        if len(pts) >= 6:
            d.polygon(pts, fill=WHITE_RGBA, outline=INK_RGBA)
    elif effect == "spinning_clock":
        r_c = int(size * 0.52)
        d.ellipse([mid - r_c, mid - r_c, mid + r_c, mid + r_c], fill=WHITE_RGBA, outline=(45, 55, 72, 255), width=max(4, int(size * 0.06)))
        for k in range(12):
            a_t = k * math.pi / 6.0
            d.line([(mid + int(r_c * 0.78 * math.cos(a_t)), mid + int(r_c * 0.78 * math.sin(a_t))),
                    (mid + int(r_c * 0.90 * math.cos(a_t)), mid + int(r_c * 0.90 * math.sin(a_t)))], fill=INK_RGBA, width=2)
        spd = float(fx.get("speed", 6.0))
        a_min = tau * spd * 2.0 * math.pi - math.pi / 2.0
        a_hr = tau * (spd / 6.0) * 2.0 * math.pi - math.pi / 2.0
        d.line([(mid, mid), (mid + int(r_c * 0.72 * math.cos(a_min)), mid + int(r_c * 0.72 * math.sin(a_min)))], fill=INK_RGBA, width=max(3, int(size * 0.04)))
        d.line([(mid, mid), (mid + int(r_c * 0.48 * math.cos(a_hr)), mid + int(r_c * 0.48 * math.sin(a_hr)))], fill=INK_RGBA, width=max(4, int(size * 0.055)))
    elif effect == "dial_gauge":
        r_c = int(size * 0.56)
        d.ellipse([mid - r_c, mid - r_c, mid + r_c, mid + r_c], fill=WHITE_RGBA, outline=(200, 32, 32, 255), width=max(5, int(size * 0.07)))
        for k in range(12):
            a_t = k * math.pi / 6.0
            d.line([(mid + int(r_c * 0.78 * math.cos(a_t)), mid + int(r_c * 0.78 * math.sin(a_t))),
                    (mid + int(r_c * 0.92 * math.cos(a_t)), mid + int(r_c * 0.92 * math.sin(a_t)))], fill=INK_RGBA, width=2)
        ang0 = float(fx.get("from_deg", 10.0))
        ang1 = float(fx.get("to_deg", -45.0))
        u_g = ease_out_cubic(c01(tau / max(0.25, float(fx.get("dur", 0.7)))))
        rad_n = math.radians(lerp(ang0, ang1, u_g) - 90.0)
        d.line([(mid, mid), (mid + int(r_c * 0.74 * math.cos(rad_n)), mid + int(r_c * 0.74 * math.sin(rad_n)))], fill=(200, 32, 32, 255), width=max(4, int(size * 0.05)))
        d.ellipse([mid - 5, mid - 5, mid + 5, mid + 5], fill=INK_RGBA)
        lbl_g = fx.get("label")
        if lbl_g and u_g >= 0.75:
            f_g = get_font(font_path, max(16, int(size * 0.28)))
            gw = f_g.getlength(str(lbl_g))
            d.text((mid - gw / 2.0, mid + int(r_c * 0.20)), str(lbl_g), font=f_g, fill=(215, 28, 28, 255), stroke_width=3, stroke_fill=WHITE_RGBA)
    elif effect == "scent_lines":
        for side in (-1, 0, 1):
            bx = mid + side * int(size * 0.24)
            pts = []
            for k in range(10):
                frac = k / 9.0
                wx_s = bx + int(math.sin(frac * 5.0 - tau * 7.0 + side) * size * 0.07)
                wy_s = mid + int(size * 0.35) - int(frac * size * 0.85)
                pts.append((wx_s, wy_s))
            d.line(pts, fill=(245, 250, 245, 210), width=max(3, int(size * 0.04)), joint="curve")
    elif effect == "sound_arcs":
        for ring in range(3):
            u_r = (tau * 2.2 + ring * 0.33) % 1.0
            rr = int(size * (0.20 + 0.55 * u_r))
            a_r = int(235 * (1.0 - u_r))
            col_r = hex2rgb(fx.get("color") or "#FFFFFF") + (a_r,)
            d.arc([mid - rr, mid - rr, mid + rr, mid + rr], start=-45, end=45, fill=col_r, width=max(3, int(size * 0.045)))
            d.arc([mid - rr, mid - rr, mid + rr, mid + rr], start=135, end=225, fill=col_r, width=max(3, int(size * 0.045)))
    elif effect == "sleep_zzz":
        for k in range(3):
            u_z = (tau * 0.9 + k * 0.33) % 1.0
            z_px = max(14, int(size * (0.22 + 0.22 * u_z)))
            f_z = get_font(font_path, z_px)
            zx = mid + int(size * 0.35 * u_z) + int(math.sin(u_z * 6.0) * 6)
            zy = mid + int(size * 0.25) - int(size * 0.85 * u_z)
            a_z = int(245 * (1.0 - max(0.0, (u_z - 0.7) / 0.3)))
            d.text((zx, zy), "Z", font=f_z, fill=(255, 255, 255, a_z), stroke_width=3, stroke_fill=(16, 16, 16, a_z))
    elif effect == "lightbulb":
        sc_l = pop_overshoot(tau, 0.16)
        r_b = int(size * 0.30 * sc_l)
        if r_b > 5:
            d.ellipse([mid - r_b, mid - r_b - 6, mid + r_b, mid + r_b - 6], fill=(255, 240, 120, 255), outline=INK_RGBA, width=3)
            d.rectangle([mid - r_b // 2, mid + r_b - 8, mid + r_b // 2, mid + r_b + 8], fill=(160, 165, 175, 255), outline=INK_RGBA, width=2)
            for k in range(7):
                ang = -math.pi * 0.95 + k * (math.pi * 0.90 / 6.0)
                r0, r1 = int(r_b * 1.32), int(r_b * 1.72)
                d.line([(mid + int(r0 * math.cos(ang)), mid - 6 + int(r0 * math.sin(ang))),
                        (mid + int(r1 * math.cos(ang)), mid - 6 + int(r1 * math.sin(ang)))], fill=WHITE_RGBA, width=3)
    elif effect == "tumbleweed":
        u_t = c01(tau / max(t1 - t0, 0.5))
        r_tw = int(size * 0.42)
        d.ellipse([mid - r_tw, mid - r_tw, mid + r_tw, mid + r_tw], fill=(120, 82, 48, 220), outline=(72, 46, 24, 255), width=3)
        for k in range(10):
            a0 = k * math.pi / 5.0 + tau * 5.0
            d.line([(mid + int(r_tw * 0.9 * math.cos(a0)), mid + int(r_tw * 0.9 * math.sin(a0))),
                    (mid - int(r_tw * 0.7 * math.cos(a0 + 0.8)), mid - int(r_tw * 0.7 * math.sin(a0 + 0.8)))], fill=(64, 40, 20, 240), width=2)
        pos = fx.get("pos")
        if isinstance(pos, (list, tuple)) and len(pos) >= 2:
            base_x = float(pos[0]) * W
            base_y = float(pos[1]) * H
            half_span = (W + 2 * r_tw) * 0.5
            cx = lerp(base_x - half_span, base_x + half_span, u_t)
        else:
            cx = lerp(-r_tw, W + r_tw, u_t)
            base_y = float(fx.get("wy", 0.76)) * H
        cy = base_y - abs(math.sin(u_t * math.pi * 5.0)) * size * 0.35
    elif effect == "declined_calls":
        n_b = max(1, min(5, int(fx.get("count", 3))))
        for k in range(n_b):
            dt_b = tau - k * 0.30
            if dt_b < 0.0:
                continue
            sc_b = pop_overshoot(dt_b, 0.14)
            r_b = int(size * 0.22 * sc_b)
            bx = mid + (k - (n_b - 1) / 2.0) * int(size * 0.52)
            by = mid - int(size * 0.12 * (k % 2))
            if r_b > 4:
                d.ellipse([bx - r_b, by - r_b, bx + r_b, by + r_b], fill=(220, 38, 38, 255), outline=WHITE_RGBA, width=2)
                d.arc([bx - int(r_b * 0.55), by - int(r_b * 0.25), bx + int(r_b * 0.55), by + int(r_b * 0.55)], start=200, end=340, fill=WHITE_RGBA, width=max(3, r_b // 4))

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
    elif mode == "fountain":
        ox, oy = fx.get("origin") or [0.5, 0.78]
        cx0, cy0 = ox * W, oy * H
        gravity = float(fx.get("gravity", 0.72)) * H
        cycle = max(0.6, float(fx.get("cycle_dur", 1.4)))
        for i in range(count):
            ang = rng.uniform(-math.pi * 0.85, -math.pi * 0.15)
            spd = rng.uniform(0.45, 0.92) * H
            rot_spd = rng.uniform(-220.0, 220.0)
            sc_i = rng.uniform(0.72, 1.18)
            phase = rng.uniform(0.0, cycle)
            dt = (tau + phase) % cycle
            px = cx0 + math.cos(ang) * spd * 0.55 * dt
            py = cy0 + math.sin(ang) * spd * dt + 0.5 * gravity * dt * dt
            fade = c01(1.0 - max(0.0, (dt / cycle - 0.72) / 0.28))
            if fade <= 0.02 or py > H + base_th:
                continue
            th = base_th * sc_i
            tw = th * (sw / max(sh, 1))
            out_i, ax, ay = xform(src, tw, th, [0.5, 0.5], angle=rot_spd * dt)
            blit(canvas, out_i, px - ax, py - ay, alpha=fade)
    elif mode == "pile_up":
        gy = float(fx.get("ground_y", 0.78)) * H
        pile_cx = float(fx.get("wx", 0.5)) * W
        pile_spread = float(fx.get("spread_frac", 0.24)) * W
        drop_dur = max(0.25, float(fx.get("drop_dur", 0.55)))
        stagger = max(0.02, (t1 - t0 - drop_dur) / max(count, 1))
        for i in range(count):
            ti = t0 + i * stagger
            dt = local_t - ti
            if dt < 0.0:
                continue
            u_i = c01(dt / drop_dur)
            # Mound profile: taller in center as count grows
            dx = rng.uniform(-pile_spread, pile_spread)
            mound_h = (i / max(count, 1)) * base_th * 2.2 * max(0.15, 1.0 - (abs(dx) / max(pile_spread, 1.0)) ** 1.4)
            ty = gy - mound_h
            py = lerp(-base_th, ty, ease_in_cubic(u_i)) if u_i < 1.0 else ty
            px = pile_cx + dx
            ang = rng.uniform(-35.0, 35.0)
            th = base_th * rng.uniform(0.8, 1.15)
            tw = th * (sw / max(sh, 1))
            out_i, ax, ay = xform(src, tw, th, [0.5, 0.5], angle=ang)
            blit(canvas, out_i, px - ax, py - ay, alpha=1.0)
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
    t0 = float(fx.get("start", 0.0))
    t1_raw = fx.get("end")
    t1 = float(t1_raw) if t1_raw is not None else None
    if local_t < t0 or (t1 is not None and local_t > t1 and not fx.get("persist", False)):
        return
    sp_id = fx.get("sprite")
    if not sp_id or sp_id not in sprites:
        return
    t1_anim = t1 if t1 is not None else (t0 + 2.5)
    src = sprites[sp_id]["frames"][0]
    sh, sw = src.shape[:2]

    count = max(1, min(24, int(fx.get("count", 6))))
    wx = float(fx.get("wx", 0.5))
    wy = float(fx.get("wy", 0.78))
    size_frac = float(fx.get("size_frac", 0.12))
    step_frac = float(fx.get("step_frac", size_frac * 0.42))
    drop_dur = max(0.08, float(fx.get("drop_dur", 0.22)))
    stagger = max(0.04, (t1_anim - t0 - drop_dur) / max(count, 1))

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


def draw_grid_multiply(canvas, fx, local_t, sprites, cam_layer, W, H, seed=1):
    """Progressive sprite grid multiplication (1->110 cabins, bomb tallies) OR aerial grid subdivision + red dots."""
    t0 = float(fx.get("start", 0.0))
    t1_raw = fx.get("end")
    t1 = float(t1_raw) if t1_raw is not None else None
    if local_t < t0 or (t1 is not None and local_t > t1 and not fx.get("persist", False)):
        return
    tau = local_t - t0
    t1_anim = t1 if t1 is not None else (t0 + 2.5)
    dur = max(0.2, float(fx.get("fill_dur", t1_anim - t0)))
    u = c01(tau / dur)

    mode = str(fx.get("mode") or "sprites").lower()
    if mode == "grid_lines":
        # Progressive subdivision of a region into N x M grid lines + optional highlight cell & scattered red dots
        x0, y0, x1, y1 = [float(v) for v in (fx.get("rect") or [0.18, 0.08, 0.82, 0.88])]
        px0, py0, px1, py1 = int(x0 * W), int(y0 * H), int(x1 * W), int(y1 * H)
        max_cols = max(2, int(fx.get("cols", 14)))
        max_rows = max(2, int(fx.get("rows", 20)))
        lvl = max(1, int(round(1 + (max_cols - 1) * ease_in_cubic(u))))
        cols = min(max_cols, lvl)
        rows = min(max_rows, max(1, int(round(cols * (max_rows / float(max_cols))))))
        col_line = hex2rgb(fx.get("color") or "#FFFFFF")
        lw = max(1, int(fx.get("line_px", 2)))
        for c in range(cols + 1):
            xx = int(lerp(px0, px1, c / float(cols)))
            cv2.line(canvas, (xx, py0), (xx, py1), col_line, lw, cv2.LINE_AA)
        for r in range(rows + 1):
            yy = int(lerp(py0, py1, r / float(rows)))
            cv2.line(canvas, (px0, yy), (px1, yy), col_line, lw, cv2.LINE_AA)
        if fx.get("scatter_dots"):
            n_dots = int(fx.get("scatter_dots", 120))
            shown = int(round(n_dots * u))
            rng = np.random.default_rng(int(seed) + 77)
            dcol = hex2rgb(fx.get("dot_color") or "#E53935")
            rad = max(3, int(min(W, H) * 0.008))
            for _ in range(shown):
                dx = int(rng.uniform(px0 + rad, px1 - rad))
                dy = int(rng.uniform(py0 + rad, py1 - rad))
                cv2.circle(canvas, (dx, dy), rad, dcol, -1, cv2.LINE_AA)
        return

    sp_id = fx.get("sprite")
    if not sp_id or sp_id not in sprites:
        return
    src = sprites[sp_id]["frames"][0]
    sh, sw = src.shape[:2]
    cols = max(1, int(fx.get("cols", 5)))
    rows = max(1, int(fx.get("rows", 4)))
    total = min(cols * rows, int(fx.get("count", cols * rows)))
    shown = max(1, int(round(1 + (total - 1) * ease_out_cubic(u))))
    x0, y0, x1, y1 = [float(v) for v in (fx.get("rect") or [0.12, 0.25, 0.88, 0.72])]
    cell_w = ((x1 - x0) * W) / max(cols, 1)
    cell_h = ((y1 - y0) * H) / max(rows, 1)
    fit = min((cell_w * 0.88) / max(sw, 1), (cell_h * 0.88) / max(sh, 1))
    tw, th = sw * fit, sh * fit
    for idx_i in range(shown):
        r, c = divmod(idx_i, cols)
        cx = x0 * W + (c + 0.5) * cell_w
        cy = y0 * H + (r + 0.5) * cell_h
        item_t = (idx_i / max(total, 1)) * dur
        sc = pop_overshoot(max(0.0, tau - item_t), 0.14)
        out_i, ax, ay = xform(src, tw * sc, th * sc, [0.5, 0.5])
        blit(canvas, out_i, cx - ax, cy - ay, alpha=1.0)


def draw_shelf_deplete(canvas, fx, local_t, sprites, cam_layer, W, H, seed=1):
    """Rows of product sprites on shelves that vanish sequentially one-by-one (Nutella / Quaker sell-out)."""
    t0 = float(fx.get("start", 0.0))
    t1_raw = fx.get("end")
    t1 = float(t1_raw) if t1_raw is not None else None
    if local_t < t0 or (t1 is not None and local_t > t1 and not fx.get("persist", False)):
        return
    sp_id = fx.get("sprite")
    if not sp_id or sp_id not in sprites:
        return
    t1_anim = t1 if t1 is not None else (t0 + 2.0)
    src = sprites[sp_id]["frames"][0]
    sh, sw = src.shape[:2]
    cols = max(1, int(fx.get("cols", 6)))
    rows = max(1, int(fx.get("rows", 2)))
    total = cols * rows
    deplete_start = float(fx.get("deplete_at", t0 + 0.25))
    deplete_dur = max(0.2, float(fx.get("deplete_dur", max(0.3, t1_anim - deplete_start))))
    u = c01((local_t - deplete_start) / deplete_dur)
    keep_min = int(fx.get("keep_min", 0))
    removed = int(round((total - keep_min) * u))
    order = list(range(total))
    if fx.get("order", "random") == "random":
        rng = np.random.default_rng(int(seed) + 91)
        rng.shuffle(order)
    removed_set = set(order[:removed])

    x0, y0, x1, y1 = [float(v) for v in (fx.get("rect") or [0.06, 0.34, 0.94, 0.68])]
    cell_w = ((x1 - x0) * W) / max(cols, 1)
    cell_h = ((y1 - y0) * H) / max(rows, 1)
    fit = min((cell_w * 0.90) / max(sw, 1), (cell_h * 0.85) / max(sh, 1))
    tw, th = sw * fit, sh * fit
    out_i, ax, ay = xform(src, tw, th, [0.5, 1.0])
    for idx_i in range(total):
        if idx_i in removed_set:
            continue
        r, c = divmod(idx_i, cols)
        cx = x0 * W + (c + 0.5) * cell_w
        cy = y0 * H + (r + 0.95) * cell_h
        blit(canvas, out_i, cx - ax, cy - ay, alpha=1.0)


def draw_map_route(canvas, fx, local_t, sprites, cam_layer, W, H, seed=1):
    """Progressive dashed curved map route with origin/dest pins and optional moving vehicle sprite."""
    t0 = float(fx.get("start", 0.0))
    t1 = float(fx.get("end", t0 + 2.0))
    if not (t0 <= local_t <= t1):
        return
    u = ease_in_out_cubic(c01((local_t - t0) / max(t1 - t0, 0.1)))
    p0 = fx.get("p0") or [0.22, 0.68]
    p1 = fx.get("p1") or [0.78, 0.32]
    ctrl = fx.get("ctrl") or [(p0[0] + p1[0]) * 0.5, min(p0[1], p1[1]) - 0.14]
    col = hex2rgb(fx.get("color") or "#E53935")
    lw = max(4, int(round(H * 0.005)))

    def _pt(s):
        wx = (1 - s) ** 2 * p0[0] + 2 * (1 - s) * s * ctrl[0] + s ** 2 * p1[0]
        wy = (1 - s) ** 2 * p0[1] + 2 * (1 - s) * s * ctrl[1] + s ** 2 * p1[1]
        return world_to_screen(wx, wy, cam_layer, W, H)

    # Origin pin
    ox, oy = _pt(0.0)
    cv2.circle(canvas, (int(ox), int(oy)), max(8, lw * 2), (255, 255, 255), -1, cv2.LINE_AA)
    cv2.circle(canvas, (int(ox), int(oy)), max(6, int(lw * 1.5)), col, -1, cv2.LINE_AA)

    # Dashed segments up to u
    steps = 36
    max_k = int(round(steps * u))
    for k in range(0, max_k, 2):
        s_a = k / float(steps)
        s_b = min(u, (k + 1) / float(steps))
        if s_b <= s_a:
            continue
        pa, pb = _pt(s_a), _pt(s_b)
        cv2.line(canvas, (int(pa[0]), int(pa[1])), (int(pb[0]), int(pb[1])), col, lw, cv2.LINE_AA)

    # Optional moving plane/vehicle sprite at head of route
    sp_id = fx.get("sprite")
    if sp_id and sp_id in sprites:
        src = sprites[sp_id]["frames"][0]
        sh, sw = src.shape[:2]
        th = float(fx.get("size_frac", 0.07)) * H * cam_layer[0]
        tw = th * (sw / max(sh, 1))
        px_h, py_h = _pt(u)
        px_p, py_p = _pt(max(0.0, u - 0.02))
        ang = math.degrees(math.atan2(py_h - py_p, px_h - px_p)) if u > 0.02 else 0.0
        out_i, ax, ay = xform(src, tw, th, [0.5, 0.5], angle=ang)
        blit(canvas, out_i, px_h - ax, py_h - ay, alpha=1.0)

    if u >= 0.96:
        dx, dy = _pt(1.0)
        cv2.circle(canvas, (int(dx), int(dy)), max(8, lw * 2), (255, 255, 255), -1, cv2.LINE_AA)
        cv2.circle(canvas, (int(dx), int(dy)), max(6, int(lw * 1.5)), col, -1, cv2.LINE_AA)




def draw_paparazzi_flash(canvas, fx, local_t, W, H, seed=0):
    """Multi-camera paparazzi strobe flashes + radial 4-point starburst camera glares."""
    t0 = float(fx.get("start", 0.0))
    t1 = float(fx.get("end", t0 + 1.2))
    if not (t0 <= local_t <= t1):
        return
    tau = local_t - t0
    rate = float(fx.get("rate_hz", 5.5))
    intensity = float(fx.get("intensity", 0.55))
    step = int(tau * rate)
    frac = (tau * rate) - step
    pulse = math.exp(-frac * 7.5)
    if pulse > 0.08:
        add_v = int(255 * intensity * pulse)
        canvas[:] = np.clip(canvas.astype(np.int32) + add_v, 0, 255).astype(np.uint8)

    rng = random.Random(seed * 997 + step * 31)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im, "RGBA")
    n_flashes = int(fx.get("flashes_per_beat", 2))
    for _ in range(n_flashes):
        edge = rng.choice(["left", "right", "top", "bottom"])
        if edge == "left":
            fx_x, fx_y = rng.randint(int(W * 0.04), int(W * 0.22)), rng.randint(int(H * 0.12), int(H * 0.82))
        elif edge == "right":
            fx_x, fx_y = rng.randint(int(W * 0.78), int(W * 0.96)), rng.randint(int(H * 0.12), int(H * 0.82))
        elif edge == "top":
            fx_x, fx_y = rng.randint(int(W * 0.12), int(W * 0.88)), rng.randint(int(H * 0.05), int(H * 0.20))
        else:
            fx_x, fx_y = rng.randint(int(W * 0.12), int(W * 0.88)), rng.randint(int(H * 0.72), int(H * 0.92))
        r_core = int(min(W, H) * rng.uniform(0.035, 0.075) * (0.4 + 0.8 * pulse))
        r_ray = int(r_core * 3.4)
        a_main = int(min(255, 250 * pulse))
        a_glow = int(min(200, 140 * pulse))
        d.ellipse([fx_x - r_core * 2, fx_y - r_core * 2, fx_x + r_core * 2, fx_y + r_core * 2], fill=(255, 255, 240, a_glow))
        d.polygon([(fx_x, fx_y - r_ray), (fx_x + r_core // 2, fx_y - r_core // 2), (fx_x + r_ray, fx_y),
                   (fx_x + r_core // 2, fx_y + r_core // 2), (fx_x, fx_y + r_ray), (fx_x - r_core // 2, fx_y + r_core // 2),
                   (fx_x - r_ray, fx_y), (fx_x - r_core // 2, fx_y - r_core // 2)], fill=(255, 255, 255, a_main))
    blit(canvas, premult(np.array(im)), 0, 0, alpha=1.0)


def draw_earthquake(canvas, fx, local_t, W, H, seed=0):
    """High-energy earthquake tremor: frame jitter + falling debris dust."""
    t0 = float(fx.get("start", 0.0))
    t1 = float(fx.get("end", t0 + 1.0))
    if not (t0 <= local_t <= t1):
        return
    tau = local_t - t0
    dur = max(0.05, t1 - t0)
    env = math.sin(math.pi * c01(tau / dur)) if fx.get("taper", True) else 1.0
    amp = float(fx.get("amp_px", 18.0)) * (H / 1920.0) * env
    dx = int(round(amp * math.sin(tau * 68.0 + seed) * math.cos(tau * 29.0)))
    dy = int(round(amp * math.cos(tau * 74.0 + seed * 1.7)))
    if dx != 0 or dy != 0:
        M = np.float32([[1, 0, dx], [0, 1, dy]])
        canvas[:] = cv2.warpAffine(canvas, M, (W, H), borderMode=cv2.BORDER_REPLICATE)
    rng = random.Random(seed + 1337)
    n_dust = int(fx.get("dust_count", 28))
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im, "RGBA")
    for i in range(n_dust):
        px = int(rng.uniform(0.02, 0.98) * W)
        py = int(((rng.uniform(0.0, 1.0) + tau * rng.uniform(0.55, 1.25)) % 1.0) * H)
        rad = rng.randint(2, max(3, int(6 * H / 1920.0)))
        a = int(175 * env)
        d.ellipse([px - rad, py - rad, px + rad, py + rad], fill=(215, 200, 180, a))
    blit(canvas, premult(np.array(im)), 0, 0, alpha=1.0)


def draw_red_string(canvas, fx, local_t, actors_map, sprites_meta, cam_layer, W, H, cam_layers=None):
    """Animated red conspiracy yarn connecting two actors or world points with thumbtack pins."""
    t0 = float(fx.get("start", 0.0))
    t1 = float(fx.get("end", t0 + 1.8))
    if not (t0 <= local_t <= t1):
        return
    tau = local_t - t0
    draw_dur = max(0.08, float(fx.get("draw_dur", 0.35)))
    prog = ease_out_cubic(c01(tau / draw_dur))

    def _resolve_pt(spec, default_pt):
        if isinstance(spec, str) and spec in actors_map:
            spec = {"id": spec}
        if isinstance(spec, dict) and spec.get("id") in actors_map:
            from animlib import eval_actor
            t_act = actors_map[spec["id"]]
            st_t = eval_actor(t_act, local_t, actors_map, sprites_meta, H, W=W)
            eff_cam = cam_layer
            if cam_layers is not None:
                t_layer = st_t.get("cam_layer_override") or t_act.get("layer", 2)
                eff_cam = cam_layers[0] if t_layer == 1 else cam_layers[1]
            off = spec.get("offset") or [0.0, -0.10]
            return world_to_screen(st_t["wx"] + float(off[0]), st_t["wy"] + float(off[1]), eff_cam, W, H)
        if isinstance(spec, (list, tuple)) and len(spec) >= 2:
            return world_to_screen(float(spec[0]), float(spec[1]), cam_layer, W, H)
        return world_to_screen(default_pt[0], default_pt[1], cam_layer, W, H)

    src_ref = fx.get("from") or fx.get("from_actor")
    dst_ref = fx.get("to") or fx.get("to_actor")
    x0, y0 = _resolve_pt(src_ref, (0.25, 0.35))
    x1, y1 = _resolve_pt(dst_ref, (0.75, 0.55))
    sag = float(fx.get("sag_px", 28.0)) * (H / 1920.0)
    steps = 24
    pts = []
    for k in range(steps + 1):
        u = (k / float(steps)) * prog
        px = x0 + (x1 - x0) * u
        py = y0 + (y1 - y0) * u + math.sin(math.pi * u) * sag
        pts.append((px, py))

    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im, "RGBA")
    lw = max(4, int(round(7 * H / 1920.0)))
    if len(pts) >= 2:
        sh_pts = [(px + 3, py + 5) for (px, py) in pts]
        d.line(sh_pts, fill=(0, 0, 0, 110), width=lw + 2, joint="curve")
        d.line(pts, fill=(212, 24, 34, 245), width=lw, joint="curve")
    r_pin = max(8, int(round(13 * H / 1920.0)))
    for px, py, show in ((x0, y0, True), (x1, y1, prog >= 0.92)):
        if show:
            d.ellipse([px - r_pin, py - r_pin, px + r_pin, py + r_pin], fill=(220, 30, 38, 255), outline=(45, 10, 10, 255), width=3)
            d.ellipse([px - r_pin // 2, py - r_pin // 2, px, py], fill=(255, 190, 190, 220))
    blit(canvas, premult(np.array(im)), 0, 0, alpha=1.0)


def draw_speed_lines(canvas, fx, local_t, W, H, seed=0):
    """Radial comic/anime impact speed lines + optional chromatic shock punch for wow/shock gags."""
    t0 = float(fx.get("start", 0.0))
    t1 = float(fx.get("end", t0 + 0.8))
    if not (t0 <= local_t <= t1):
        return
    tau = local_t - t0
    cx = int(W * float(fx.get("cx", 0.5)))
    cy = int(H * float(fx.get("cy", 0.45)))
    n_rays = int(fx.get("rays", 44))
    inner_r = float(fx.get("inner_r_frac", 0.30)) * min(W, H)
    outer_r = math.hypot(W, H) * 0.85
    step = int(tau * 18.0)
    rng = random.Random(seed * 733 + step * 19)

    if fx.get("chromatic", True):
        shift = max(2, int(round(7 * H / 1920.0)))
        r_ch = np.roll(canvas[:, :, 0], -shift, axis=1)
        b_ch = np.roll(canvas[:, :, 2], shift, axis=1)
        canvas[:, :, 0] = cv2.addWeighted(canvas[:, :, 0], 0.55, r_ch, 0.45, 0)
        canvas[:, :, 2] = cv2.addWeighted(canvas[:, :, 2], 0.55, b_ch, 0.45, 0)

    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im, "RGBA")
    col = (255, 255, 255, 215) if str(fx.get("color", "white")).lower() == "white" else (20, 20, 24, 215)
    for k in range(n_rays):
        ang = (2.0 * math.pi * k / n_rays) + rng.uniform(-0.04, 0.04)
        r0 = inner_r * rng.uniform(0.85, 1.25)
        w_ang = rng.uniform(0.012, 0.032)
        p0 = (cx + math.cos(ang) * r0, cy + math.sin(ang) * r0)
        p1 = (cx + math.cos(ang - w_ang) * outer_r, cy + math.sin(ang - w_ang) * outer_r)
        p2 = (cx + math.cos(ang + w_ang) * outer_r, cy + math.sin(ang + w_ang) * outer_r)
        d.polygon([p0, p1, p2], fill=col)
    blit(canvas, premult(np.array(im)), 0, 0, alpha=float(fx.get("alpha", 0.78)))


def draw_vignette_pulse(canvas, fx, local_t, W, H):
    """Suspense/thriller pulsing dark vignette around frame edges."""
    t0 = float(fx.get("start", 0.0))
    t1 = float(fx.get("end", t0 + 1.5))
    if not (t0 <= local_t <= t1):
        return
    tau = local_t - t0
    rate = float(fx.get("rate_hz", 1.8))
    strength = float(fx.get("strength", 0.45)) * (0.65 + 0.35 * math.sin(2.0 * math.pi * rate * tau))
    ys = np.linspace(-1.0, 1.0, H, dtype=np.float32)[:, None]
    xs = np.linspace(-1.0, 1.0, W, dtype=np.float32)[None, :]
    r2 = np.clip((xs * xs + ys * ys - 0.35) / 1.15, 0.0, 1.0)
    mul = (1.0 - strength * r2)[:, :, None]
    canvas[:] = np.clip(canvas.astype(np.float32) * mul, 0, 255).astype(np.uint8)


def derive_card_events(bp: dict) -> list[dict]:
    """Emit frame-snapped audio cues for cards[], comic_fx, particle_rain, and stack_pile (incl. split_screen panels)."""
    wins = scene_windows(bp)
    events = []
    for s, w in zip(bp.get("scenes", []), wins):
        v0 = w["vstart"]
        sid = s["id"]
        containers = ([(sid, s)] + iter_scene_panels(s, sid)) if isinstance(s.get("split_screen"), dict) else iter_scene_panels(s, sid)
        for p_sid, panel in containers:
            for ci, c in enumerate(panel.get("cards") or []):
                if not isinstance(c, dict):
                    continue
                cat = float(c.get("at", 0.0))
                ckind = c.get("kind", "doc_card")
                ref = c.get("id") or f"{p_sid}_{ckind}_{ci}"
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
            for fi, f in enumerate(panel.get("fx") or []):
                if isinstance(f, dict) and f.get("kind") in ("particle_rain", "stack_pile", "comic_fx", "grid_multiply", "shelf_deplete", "map_route", "paparazzi_flash", "earthquake", "red_string", "speed_lines", "vignette_pulse"):
                    events.append({
                        "t": round(v0 + float(f.get("start", 0.0)), 3),
                        "type": "prop_react",
                        "ref": f"{p_sid}_{f['kind']}_{fi}",
                        "intensity": 2,
                        "note": f.get("effect") or f["kind"],
                    })
    return events
