#!/usr/bin/env python3
"""
motion_cards.py - Procedural 2D motion-graphics primitives for the Honey Badger pipeline.

Implements high-frequency kinetic primitives (inspired by fast-paced 2D explainer Shorts)
in the Colored Pencil & Ink Wash palette (#F5EFE4 warm paper, #222222 charcoal ink,
#C62828 crimson annotation red):

  1. cards[] (scene-level list):
     - doc_card     : Paper/ID/sign/plaque card with animated red underline, red circle,
                      red strikethrough + replacement text, and slamming rubber stamp.
     - flip_counter : Split-flap / calendar / odometer counter (e.g., YEAR 1->24, $0->$180,000).
     - comic_bubble : Speech or thought bubble pinned above an actor (attach_to) or at pos,
                      with 1-4 bold words and/or sequential pop-in icon sprites.

  2. fx[] extensions:
     - particle_rain : Generic sprite rain or radial burst (bills, red Xs, coins, sparks).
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

CARD_KINDS = {"doc_card", "flip_counter", "comic_bubble"}
PAPER_RGBA = (245, 239, 228, 250)  # #F5EFE4
WHITE_RGBA = (255, 255, 255, 252)
INK_RGBA = (34, 34, 34, 255)       # #222222
MUTED_RGBA = (95, 90, 82, 255)
RED_HEX = "#C62828"


def pop_overshoot(tau: float, dur: float = 0.16) -> float:
    """Elastic pop-in scale (0.0 -> ~1.10 -> 1.0) using ease_out_back."""
    if tau <= 0.0:
        return 0.0
    if tau >= dur:
        return 1.0
    return max(0.0, float(ease_out_back(tau / max(dur, 1e-4))))


def stamp_slam_pose(tau: float, dur: float = 0.18) -> tuple[float, float]:
    """Slam scale + alpha (1.65x -> 0.94x -> 1.0x) for rubber stamps and hard cards."""
    if tau < 0.0:
        return 1.65, 0.0
    if tau >= dur:
        return 1.0, 1.0
    u = tau / max(dur, 1e-4)
    alpha = c01(u / 0.25)
    if u < 0.65:
        k = ease_out_cubic(u / 0.65)
        sc = lerp(1.65, 0.93, k)
    else:
        k = ease_out_cubic((u - 0.65) / 0.35)
        sc = lerp(0.93, 1.0, k)
    return sc, alpha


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
        fill=(25, 22, 18, 65),
    )


def _format_counter(val: float, prefix: str = "", suffix: str = "", decimals: int = 0) -> str:
    if decimals > 0:
        num_s = f"{val:,.{decimals}f}"
    else:
        num_s = f"{int(round(val)):,}"
    return f"{prefix}{num_s}{suffix}"


def _draw_doc_card(canvas, card, local_t, font_path, W, H):
    t0 = float(card.get("at", 0.0))
    dur = float(card.get("dur", 2.5))
    t_end = t0 + max(0.2, dur)
    tau = local_t - t0
    if tau < 0.0 or local_t > t_end:
        return

    ex_a, ex_s = _exit_alpha_scale(local_t, t0, t_end)
    enter = card.get("enter", "pop")
    y_slide = 0.0
    if enter == "slam":
        sc, en_a = stamp_slam_pose(tau, 0.18)
    elif enter == "slide_up":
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

    # Measure vertical layout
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

    # Reserve extra room if a strikethrough replacement text is configured
    annots = card.get("annotations") or []
    has_replace = any(a.get("type") == "strikethrough" and a.get("replace_with") for a in annots)
    if has_replace:
        cur_y += int(round(line_px * 1.4))

    card_h = max(110, cur_y + pad_y)
    margin = 16
    im = Image.new("RGBA", (card_w + margin * 2, card_h + margin * 2), (0, 0, 0, 0))
    box = [margin, margin, margin + card_w, margin + card_h]
    rad = max(10, int(round(min(card_w, card_h) * 0.08)))
    _draw_shadow_box(im, box, radius=rad, offset=7)

    bg_col = hex2rgb(card["bg_color"]) + (250,) if card.get("bg_color") else PAPER_RGBA
    border_w = max(3, int(round(card_w * 0.01)))
    d = ImageDraw.Draw(im, "RGBA")
    d.rounded_rectangle(box, radius=rad, fill=bg_col, outline=INK_RGBA, width=border_w)

    # Optional subtle header rule if title is present
    if title:
        tw_t = f_title.getlength(title)
        d.text((margin + (card_w - tw_t) / 2.0, margin + title_y), title, font=f_title, fill=INK_RGBA)
        rule_y = margin + title_y + int(title_px * 1.22)
        d.line([(margin + pad_x, rule_y), (margin + card_w - pad_x, rule_y)], fill=(180, 170, 155, 220), width=max(2, border_w - 1))

    for lx0, ly0, lx1, ly1, ln in line_boxes:
        d.text((margin + lx0, margin + ly0), ln, font=f_line, fill=INK_RGBA)

    # Animated red-pen annotations & rubber stamps
    for ann in annots:
        atype = ann.get("type", "underline")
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
            pts = []
            for k in range(n_pts + 1):
                ang = -math.pi * 0.85 + (2.05 * math.pi) * (k / 44.0)
                pts.append((cx_c + rx_c * math.cos(ang), cy_c + ry_c * math.sin(ang)))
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

        elif atype == "stamp":
            st_txt = str(ann.get("text") or "APPROVED").upper()
            st_sc, st_a = stamp_slam_pose(a_tau, 0.18)
            if st_a > 0.02:
                st_px = max(18, int(round(card_w * 0.11)))
                f_st = get_font(card.get("font") or font_path, st_px)
                stw = int(round(f_st.getlength(st_txt))) + 28
                sth = int(round(st_px * 1.55))
                st_im = Image.new("RGBA", (stw + 12, sth + 12), (0, 0, 0, 0))
                sd = ImageDraw.Draw(st_im, "RGBA")
                st_col = (acol[0], acol[1], acol[2], int(round(235 * st_a)))
                sd.rounded_rectangle([4, 4, stw + 8, sth + 8], radius=8, fill=(245, 239, 228, int(round(175 * st_a))), outline=st_col, width=max(4, sw_pen))
                sd.text((18, int(round(sth * 0.18))), st_txt, font=f_st, fill=st_col)
                st_ang = float(ann.get("angle", -14.0))
                st_rot = st_im.rotate(st_ang, resample=Image.BICUBIC, expand=True)
                nw = max(4, int(round(st_rot.width * st_sc)))
                nh = max(4, int(round(st_rot.height * st_sc)))
                st_rot = st_rot.resize((nw, nh), Image.LANCZOS)
                sx_c = int(round(im.width * float(ann.get("rx", 0.56)) - nw / 2.0))
                sy_c = int(round(im.height * float(ann.get("ry", 0.62)) - nh / 2.0))
                im.alpha_composite(st_rot, (sx_c, sy_c))

    pm = premult(np.array(im))
    ang = float(card.get("angle_deg", 0.0))
    out_img, ax, ay = xform(pm, pm.shape[1] * sc, pm.shape[0] * sc, [0.5, 0.5], angle=ang)
    cx, cy = card.get("pos") or [0.5, 0.36 if portrait else 0.42]
    blit(canvas, out_img, cx * W - ax, cy * H + y_slide - ay, alpha=alpha)


def _draw_flip_counter(canvas, card, local_t, font_path, W, H):
    t0 = float(card.get("at", 0.0))
    count_dur = max(0.15, float(card.get("dur", 1.2)))
    hold = float(card.get("hold", 1.0))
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

    # Subtle flip-tick pulse while counting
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

    # Auto-fit value font if number string is wide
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

    # Split-flap center crease line
    mid_y = margin + header_h + body_h // 2
    d.line([(margin + 6, mid_y), (margin + card_w - 6, mid_y)], fill=(190, 182, 168, 175), width=2)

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
    dur = max(0.25, float(card.get("dur", 2.0)))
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

    # Composite sequential pop-in icon sprites inside the bubble canvas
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
            # Alpha-composite premult icon onto premult bubble
            blit(pm, i_out, slot_x - iax, slot_y - iay, alpha=1.0)

    sc = pop_s * ex_s
    out_img, ax, ay = xform(pm, pm.shape[1] * sc, pm.shape[0] * sc, [0.5, 1.0])

    # Position: attach_to actor OR explicit pos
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
    elif kind == "flip_counter":
        _draw_flip_counter(canvas, card, local_t, font_path, W, H)
    elif kind == "comic_bubble":
        _draw_comic_bubble(canvas, card, local_t, font_path, sprites, actors_map, sprites_meta, cam_layer, W, H)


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
    """Emit frame-snapped audio cues for cards[], particle_rain, and stack_pile."""
    wins = scene_windows(bp)
    events = []
    for s, w in zip(bp.get("scenes", []), wins):
        v0 = w["vstart"]
        sid = s["id"]
        for ci, c in enumerate(s.get("cards", [])):
            cat = float(c.get("at", 0.0))
            ckind = c.get("kind", "doc_card")
            ref = c.get("id") or f"{sid}_{ckind}_{ci}"
            ev_type = "stamp" if (ckind == "doc_card" and c.get("enter") == "slam") else "prop_react"
            events.append({"t": round(v0 + cat, 3), "type": ev_type, "ref": ref, "intensity": 2, "note": ckind})
            for ann in c.get("annotations", []):
                aat = float(ann.get("at", 0.35))
                atype = ann.get("type", "underline")
                events.append({
                    "t": round(v0 + cat + aat, 3),
                    "type": "stamp" if atype == "stamp" else "chart_tick",
                    "ref": f"{ref}_{atype}",
                    "intensity": 3 if atype == "stamp" else 1,
                    "note": atype,
                })
            if ckind == "flip_counter":
                cdur = float(c.get("dur", 1.2))
                events.append({"t": round(v0 + cat + cdur, 3), "type": "key_number", "ref": ref, "intensity": 2, "note": "counter_end"})
        for fi, f in enumerate(s.get("fx", [])):
            if f.get("kind") in ("particle_rain", "stack_pile"):
                events.append({
                    "t": round(v0 + float(f.get("start", 0.0)), 3),
                    "type": "prop_react",
                    "ref": f"{sid}_{f['kind']}_{fi}",
                    "intensity": 2,
                    "note": f["kind"],
                })
    return events
