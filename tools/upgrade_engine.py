#!/usr/bin/env python3
"""
Idempotent engine upgrade script for bananasingh301-hub/change-.
Applies permanent CuriousMotions Anti-Slop upgrades to:
  - animlib.py: live neck_uv head-on-neck pinning with body-scaled collar tuck (zero hollow neck gaps)
  - render.py: grounded directional cutout drop-shadows for characters/props
  - motion_cards.py: universal _fit_font() auto-shrink, smart head-top & temple-hugging comic_fx anchoring,
                     target_text substring alignment in doc_card.annotations[], and outlined comic angry_steam
  - mix_audio.py: -21 dB ducked BGM bed, -12 dB open, -4.5 dB vocal pocket at 2.2 kHz
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def patch_file(rel_path, marker, replacements):
    p = os.path.join(ROOT, rel_path)
    with open(p, "r", encoding="utf-8") as f:
        src = f.read()
    if marker in src:
        print(f"[SKIP] {rel_path} already upgraded ({marker})")
        return
    for old, new in replacements:
        if old not in src:
            print(f"[WARN] Anchor not found in {rel_path}: {old[:60]!r}")
            return
        src = src.replace(old, new, 1)
    with open(p, "w", encoding="utf-8") as f:
        f.write(src)
    print(f"[OK]   Upgraded {rel_path} ({marker})")


def main():
    patch_file(
        ".agents/skills/animator/scripts/animlib.py",
        "max(0.036, 0.095 * p_wh)",
        [(
            '            off = att.get("offset", [0.0, 0.0])\n'
            '            ox = (-float(off[0]) if ps["flip"] else float(off[0])) * ps["scale"] * ps["sx"]\n'
            '            oy = float(off[1]) * ps["scale"] * ps["sy"]',
            '            p_sname = ps.get("sprite_override") or parent_actor.get("sprite")\n'
            '            p_meta = sprites.get(p_sname, {}) if p_sname else {}\n'
            '            if (att.get("use_neck_uv") or ("offset" not in att and "neck_uv" in p_meta)) and "neck_uv" in p_meta:\n'
            '                nx, ny = p_meta["neck_uv"]\n'
            '                p_wh = float(p_meta.get("world_h", 0.40))\n'
            '                p_asp = float(p_meta.get("aspect", 0.75))\n'
            '                canvas_asp = (H / float(W)) if (W and H) else (1920.0 / 1080.0)\n'
            '                bw_wx = p_wh * p_asp * canvas_asp\n'
            '                base_ox = (float(nx) - 0.5) * bw_wx\n'
            '                default_pad = max(0.036, 0.095 * p_wh)\n'
            '                base_oy = -(1.0 - float(ny)) * p_wh + float(att.get("neck_pad", default_pad))\n'
            '                ox = (-base_ox if ps["flip"] else base_ox) * ps["scale"] * ps["sx"]\n'
            '                oy = base_oy * ps["scale"] * ps["sy"]\n'
            '            else:\n'
            '                off = att.get("offset", [0.0, 0.0])\n'
            '                ox = (-float(off[0]) if ps["flip"] else float(off[0])) * ps["scale"] * ps["sx"]\n'
            '                oy = float(off[1]) * ps["scale"] * ps["sy"]'
        )],
    )
    patch_file(
        ".agents/skills/animator/scripts/motion_cards.py",
        "def _fit_font(",
        [
            (
                "def _draw_doc_card(",
                "def _fit_font(font_path, text, max_w, max_px, min_px=12):\n"
                "    px = max(min_px, int(max_px))\n"
                "    f = get_font(font_path, px)\n"
                "    while text and f.getlength(text) > max_w and px > min_px:\n"
                "        px = max(min_px, int(px * 0.88))\n"
                "        f = get_font(font_path, px)\n"
                "    return f, px\n\n\ndef _draw_doc_card("
            ),
            (
                '    title_px = max(16, int(round(card_w * 0.082)))\n'
                '    line_px = max(14, int(round(card_w * 0.068)))\n'
                '    f_title = get_font(card.get("font") or font_path, title_px)\n'
                '    f_line = get_font(card.get("font") or font_path, line_px)',
                '    max_text_w = max(60, card_w - pad_x * 2)\n'
                '    f_title, title_px = _fit_font(card.get("font") or font_path, title, max_text_w, max(16, int(round(card_w * 0.082))), min_px=12)\n'
                '    longest_ln = max(lines, key=len) if lines else ""\n'
                '    f_line, line_px = _fit_font(card.get("font") or font_path, longest_ln, max_text_w, max(14, int(round(card_w * 0.068))), min_px=11)'
            ),
            (
                '        f_l = get_font(card.get("font") or font_path, max(12, int(hdr_h * 0.62)))\n'
                '        lw = f_l.getlength(lbl_s)\n'
                '        d.text((m + (tile_w - lw) / 2.0, m + int(hdr_h * 0.16)), lbl_s, font=f_l, fill=WHITE_RGBA)',
                '        f_l, l_px = _fit_font(card.get("font") or font_path, lbl_s, tile_w * 0.86, max(12, int(hdr_h * 0.62)), min_px=10)\n'
                '        lw = f_l.getlength(lbl_s)\n'
                '        d.text((m + (tile_w - lw) / 2.0, m + max(2, int((hdr_h - l_px) * 0.42))), lbl_s, font=f_l, fill=WHITE_RGBA)'
            ),
        ],
    )
    patch_file(
        ".agents/skills/animator/scripts/motion_cards.py",
        "_fx_head_top_safe",
        [(
            '        off = att.get("offset") or [0.0, -0.06]\n'
            '        cx, cy = world_to_screen(st_t["wx"] + float(off[0]), st_t["wy"] + float(off[1]), cam_layer, W, H)',
            '        # _fx_head_top_safe: anchor comic_fx above head crown (not chin-0.06 onto eyes/mouths)\n'
            '        t_sname = st_t.get("sprite_override") or t_act.get("sprite") or ((t_act.get("poses") or [{}])[0].get("sprite"))\n'
            '        t_meta = sprites_meta.get(t_sname, {}) if (sprites_meta and t_sname) else {}\n'
            '        t_wh = float(t_act.get("world_h") or t_meta.get("world_h") or 0.16) * float(st_t.get("scale", 1.0))\n'
            '        is_head = (t_act.get("role") == "character_head") or (float((t_act.get("anchor") or t_meta.get("anchor") or [0.5, 0.5])[1]) >= 0.78)\n'
            '        if "offset" in att and att["offset"]:\n'
            '            off = [float(att["offset"][0]), float(att["offset"][1])]\n'
            '            if is_head and abs(off[0]) < 0.06 and (-t_wh * 0.85) < off[1] < 0.0:\n'
            '                off[1] = -(t_wh * 1.12)\n'
            '        else:\n'
            '            off = [0.0, -(t_wh * 1.12)] if is_head else [0.0, -0.08]\n'
            '        cx, cy = world_to_screen(st_t["wx"] + off[0], st_t["wy"] + off[1], cam_layer, W, H)'
        )],
    )
    patch_file(
        ".agents/skills/animator/scripts/motion_cards.py",
        "def _resolve_target_span(",
        [(
            '        lidx = int(ann.get("line_idx", 0))\n'
            '        sw_pen = max(4, int(round(line_px * 0.14)))\n\n'
            '        if atype == "underline" and 0 <= lidx < len(line_boxes):\n'
            '            lx0, ly0, lx1, ly1, _ = line_boxes[lidx]\n'
            '            y_u = margin + ly1 + 2\n'
            '            x_end = margin + lx0 + (lx1 - lx0) * u\n'
            '            d.line([(margin + lx0, y_u), (x_end, y_u)], fill=acol, width=sw_pen)\n'
            '        elif atype == "circle" and 0 <= lidx < len(line_boxes):\n'
            '            lx0, ly0, lx1, ly1, _ = line_boxes[lidx]\n'
            '            pad_c = max(8, int(line_px * 0.28))\n'
            '            cx_c = margin + 0.5 * (lx0 + lx1)\n'
            '            cy_c = margin + 0.5 * (ly0 + ly1)\n'
            '            rx_c = max(20.0, 0.5 * (lx1 - lx0) + pad_c)\n'
            '            ry_c = max(14.0, 0.5 * (ly1 - ly0) + pad_c * 0.75)\n'
            '            n_pts = max(4, int(round(44 * u)))\n'
            '            pts = [\n'
            '                (cx_c + rx_c * math.cos(-math.pi * 0.85 + (2.05 * math.pi) * (k / 44.0)),\n'
            '                 cy_c + ry_c * math.sin(-math.pi * 0.85 + (2.05 * math.pi) * (k / 44.0)))\n'
            '                for k in range(n_pts + 1)\n'
            '            ]\n'
            '            if len(pts) >= 2:\n'
            '                d.line(pts, fill=acol, width=sw_pen, joint="curve")\n'
            '        elif atype == "strikethrough" and 0 <= lidx < len(line_boxes):\n'
            '            lx0, ly0, lx1, ly1, _ = line_boxes[lidx]',
            '        target_text = str(ann.get("target_text") or "").strip()\n'
            '        if "line_idx" in ann and ann.get("line_idx") is not None:\n'
            '            lidx = int(ann.get("line_idx", 0))\n'
            '        elif target_text:\n'
            '            lidx = next((i for i, lb in enumerate(line_boxes) if target_text.lower() in lb[4].lower()), 0)\n'
            '        else:\n'
            '            lidx = 0\n'
            '        sw_pen = max(4, int(round(line_px * 0.14)))\n\n'
            '        def _resolve_target_span(box_tuple):\n'
            '            bx0, by0, bx1, by1, bln = box_tuple\n'
            '            if target_text:\n'
            '                pos = bln.lower().find(target_text.lower())\n'
            '                if pos >= 0:\n'
            '                    sx0 = bx0 + int(round(f_line.getlength(bln[:pos])))\n'
            '                    sx1 = bx0 + int(round(f_line.getlength(bln[:pos + len(target_text)])))\n'
            '                    return sx0, by0, sx1, by1\n'
            '            return bx0, by0, bx1, by1\n\n'
            '        if atype == "underline" and 0 <= lidx < len(line_boxes):\n'
            '            lx0, ly0, lx1, ly1 = _resolve_target_span(line_boxes[lidx])\n'
            '            y_u = margin + ly1 + 2\n'
            '            x_end = margin + lx0 + (lx1 - lx0) * u\n'
            '            d.line([(margin + lx0, y_u), (x_end, y_u)], fill=acol, width=sw_pen)\n'
            '        elif atype == "circle" and 0 <= lidx < len(line_boxes):\n'
            '            lx0, ly0, lx1, ly1 = _resolve_target_span(line_boxes[lidx])\n'
            '            pad_c = max(8, int(line_px * 0.28))\n'
            '            cx_c = margin + 0.5 * (lx0 + lx1)\n'
            '            cy_c = margin + 0.5 * (ly0 + ly1)\n'
            '            rx_c = max(20.0, 0.5 * (lx1 - lx0) + pad_c)\n'
            '            ry_c = max(14.0, 0.5 * (ly1 - ly0) + pad_c * 0.75)\n'
            '            n_pts = max(4, int(round(44 * u)))\n'
            '            pts = [\n'
            '                (cx_c + rx_c * math.cos(-math.pi * 0.85 + (2.05 * math.pi) * (k / 44.0)),\n'
            '                 cy_c + ry_c * math.sin(-math.pi * 0.85 + (2.05 * math.pi) * (k / 44.0)))\n'
            '                for k in range(n_pts + 1)\n'
            '            ]\n'
            '            if len(pts) >= 2:\n'
            '                d.line(pts, fill=acol, width=sw_pen, joint="curve")\n'
            '        elif atype == "strikethrough" and 0 <= lidx < len(line_boxes):\n'
            '            lx0, ly0, lx1, ly1 = _resolve_target_span(line_boxes[lidx])'
        )],
    )
    patch_file(
        ".agents/skills/animator/scripts/motion_cards.py",
        "temple_fx = effect in",
        [(
            '    att = fx.get("attach_to")\n'
            '    if isinstance(att, dict) and att.get("id") in actors_map:\n'
            '        from animlib import eval_actor\n'
            '        t_act = actors_map[att["id"]]\n'
            '        st_t = eval_actor(t_act, local_t, actors_map, sprites_meta, H, W=W)\n'
            '        # _fx_head_top_safe: anchor comic_fx above head crown (not chin-0.06 onto eyes/mouths)\n'
            '        t_sname = st_t.get("sprite_override") or t_act.get("sprite") or ((t_act.get("poses") or [{}])[0].get("sprite"))\n'
            '        t_meta = sprites_meta.get(t_sname, {}) if (sprites_meta and t_sname) else {}\n'
            '        t_wh = float(t_act.get("world_h") or t_meta.get("world_h") or 0.16) * float(st_t.get("scale", 1.0))\n'
            '        is_head = (t_act.get("role") == "character_head") or (float((t_act.get("anchor") or t_meta.get("anchor") or [0.5, 0.5])[1]) >= 0.78)\n'
            '        if "offset" in att and att["offset"]:\n'
            '            off = [float(att["offset"][0]), float(att["offset"][1])]\n'
            '            if is_head and abs(off[0]) < 0.06 and (-t_wh * 0.85) < off[1] < 0.0:\n'
            '                off[1] = -(t_wh * 1.12)\n'
            '        else:\n'
            '            off = [0.0, -(t_wh * 1.12)] if is_head else [0.0, -0.08]\n'
            '        cx, cy = world_to_screen(st_t["wx"] + off[0], st_t["wy"] + off[1], cam_layer, W, H)\n'
            '    else:\n'
            '        cx, cy = world_to_screen(float(fx.get("wx", 0.5)), float(fx.get("wy", 0.4)), cam_layer, W, H)\n\n'
            '    size = max(48, int(round(H * float(fx.get("size_frac", 0.12)))))\n'
            '    im = Image.new("RGBA", (size * 2, size * 2), (0, 0, 0, 0))\n'
            '    d = ImageDraw.Draw(im, "RGBA")\n'
            '    mid = size\n\n'
            '    if effect == "sweat_drops":\n'
            '        for k, (dx, phase) in enumerate(((-0.42, 0.0), (0.44, 0.25), (0.28, 0.55))):\n'
            '            u = ((tau * 1.6 + phase) % 1.0)\n'
            '            px = mid + int(dx * size)\n'
            '            py = mid - int(0.35 * size) + int(u * 0.75 * size)\n'
            '            r = max(5, int(size * 0.11))\n'
            '            d.polygon([(px, py - r * 2), (px - r, py), (px + r, py)], fill=(90, 195, 255, 240), outline=INK_RGBA)\n'
            '            d.ellipse([px - r, py - r // 2, px + r, py + r + r // 2], fill=(90, 195, 255, 240), outline=INK_RGBA, width=2)\n'
            '    elif effect == "cry_streams":\n'
            '        wave = int(6 * math.sin(tau * 18.0))\n'
            '        for side in (-1, 1):\n'
            '            x0 = mid + side * int(size * 0.26)\n'
            '            pts = [(x0, mid - int(size * 0.1)), (x0 + side * int(size * 0.42), mid + int(size * 0.25) + wave),\n'
            '                   (x0 + side * int(size * 0.52), mid + int(size * 0.85))]\n'
            '            d.line(pts, fill=(80, 185, 255, 235), width=max(6, int(size * 0.11)), joint="curve")\n'
            '    elif effect == "angry_steam":\n'
            '        for side in (-1, 1):\n'
            '            u = (tau * 1.8) % 1.0\n'
            '            px = mid + side * int(size * (0.42 + 0.35 * u))\n'
            '            py = mid - int(size * (0.1 + 0.25 * u))\n'
            '            r = max(6, int(size * (0.12 + 0.08 * u)))\n'
            '            a = int(230 * (1.0 - u))\n'
            '            d.ellipse([px - r, py - r, px + r, py + r], fill=(245, 245, 245, a), outline=(30, 30, 30, a), width=2)',
            '    att = fx.get("attach_to")\n'
            '    head_hw_px = None\n'
            '    head_h_px = None\n'
            '    is_head = False\n'
            '    temple_fx = effect in ("sweat_drops", "angry_steam")\n'
            '    if isinstance(att, dict) and att.get("id") in actors_map:\n'
            '        from animlib import eval_actor\n'
            '        t_act = actors_map[att["id"]]\n'
            '        st_t = eval_actor(t_act, local_t, actors_map, sprites_meta, H, W=W)\n'
            '        t_sname = st_t.get("sprite_override") or t_act.get("sprite") or ((t_act.get("poses") or [{}])[0].get("sprite"))\n'
            '        t_meta = sprites_meta.get(t_sname, {}) if (sprites_meta and t_sname) else {}\n'
            '        t_wh = float(t_act.get("world_h") or t_meta.get("world_h") or 0.16) * float(st_t.get("scale", 1.0))\n'
            '        t_asp = float(t_meta.get("aspect") or 0.85)\n'
            '        cam_z = float((cam_layer or {}).get("zoom", 1.0))\n'
            '        is_head = (t_act.get("role") == "character_head") or (float((t_act.get("anchor") or t_meta.get("anchor") or [0.5, 0.5])[1]) >= 0.78)\n'
            '        if is_head:\n'
            '            head_h_px = max(36.0, t_wh * H * cam_z)\n'
            '            head_hw_px = max(20.0, head_h_px * t_asp * 0.5)\n'
            '        if "offset" in att and att["offset"]:\n'
            '            off = [float(att["offset"][0]), float(att["offset"][1])]\n'
            '            if is_head and temple_fx:\n'
            '                off = [max(-0.04, min(0.04, off[0])), -(t_wh * 0.68)]\n'
            '            elif is_head and abs(off[0]) < 0.06 and (-t_wh * 0.85) < off[1] < 0.0:\n'
            '                off[1] = -(t_wh * 1.12)\n'
            '        else:\n'
            '            off = [0.0, -(t_wh * 0.68)] if (is_head and temple_fx) else ([0.0, -(t_wh * 1.12)] if is_head else [0.0, -0.08])\n'
            '        cx, cy = world_to_screen(st_t["wx"] + off[0], st_t["wy"] + off[1], cam_layer, W, H)\n'
            '    else:\n'
            '        cx, cy = world_to_screen(float(fx.get("wx", 0.5)), float(fx.get("wy", 0.4)), cam_layer, W, H)\n\n'
            '    base_size = max(48, int(round(H * float(fx.get("size_frac", 0.12)))))\n'
            '    size = max(base_size, int(round(head_hw_px * 1.85))) if (head_hw_px is not None and temple_fx) else base_size\n'
            '    im = Image.new("RGBA", (size * 2, size * 2), (0, 0, 0, 0))\n'
            '    d = ImageDraw.Draw(im, "RGBA")\n'
            '    mid = size\n\n'
            '    if effect == "sweat_drops":\n'
            '        r = max(6, int((head_h_px or size) * 0.065))\n'
            '        temple_x = int(head_hw_px * 1.06 + r * 0.8) if head_hw_px is not None else int(size * 0.42)\n'
            '        drops = ((-temple_x, -int(r * 1.2), 0.0), (temple_x, -int(r * 0.4), 0.35), (temple_x + int(r * 1.6), int(r * 0.6), 0.68))\n'
            '        travel = max(18, int((head_h_px or size) * 0.28))\n'
            '        for dx_px, dy0_px, phase in drops:\n'
            '            u = ((tau * 1.5 + phase) % 1.0)\n'
            '            a_drop = int(245 * c01((1.0 - u) * 3.0))\n'
            '            px = mid + dx_px\n'
            '            py = mid + dy0_px + int(u * travel)\n'
            '            fill_d, out_d = (88, 196, 255, a_drop), (20, 20, 25, a_drop)\n'
            '            tip = (px, py - int(r * 2.1))\n'
            '            pts = [tip] + [(px + int(round(r * math.cos(math.radians(15.0 + 150.0 * (k_a / 12.0))))), py + int(round(r * math.sin(math.radians(15.0 + 150.0 * (k_a / 12.0)))))) for k_a in range(13)]\n'
            '            d.polygon(pts, fill=fill_d, outline=out_d)\n'
            '            d.line(pts + [tip], fill=out_d, width=2, joint="curve")\n'
            '            d.ellipse([px - int(r * 0.45), py - int(r * 0.15), px - int(r * 0.1), py + int(r * 0.35)], fill=(235, 250, 255, a_drop))\n'
            '    elif effect == "cry_streams":\n'
            '        wave = int(6 * math.sin(tau * 18.0))\n'
            '        for side in (-1, 1):\n'
            '            x0 = mid + side * int(size * 0.26)\n'
            '            pts = [(x0, mid - int(size * 0.1)), (x0 + side * int(size * 0.42), mid + int(size * 0.25) + wave),\n'
            '                   (x0 + side * int(size * 0.52), mid + int(size * 0.85))]\n'
            '            d.line(pts, fill=(80, 185, 255, 235), width=max(6, int(size * 0.11)), joint="curve")\n'
            '    elif effect == "angry_steam":\n'
            '        ear_x = int(head_hw_px * 1.02) if head_hw_px is not None else int(size * 0.38)\n'
            '        puff_travel = max(24, int((head_h_px or size) * 0.45))\n'
            '        for side in (-1, 1):\n'
            '            for ph in (0.0, 0.5):\n'
            '                u = (tau * 1.7 + ph) % 1.0\n'
            '                a = int(240 * c01(1.0 - max(0.0, (u - 0.55) / 0.45)))\n'
            '                if a < 12:\n'
            '                    continue\n'
            '                px = mid + side * (ear_x + int(puff_travel * u))\n'
            '                py = mid - int(puff_travel * 0.42 * u)\n'
            '                r = max(7, int((head_h_px or size) * (0.065 + 0.055 * u)))\n'
            '                out_c, fill_c = (24, 24, 28, a), (255, 246, 238, a)\n'
            '                lobes = [(-0.55, 0.12, 0.72), (0.0, -0.22, 0.92), (0.55, 0.10, 0.74), (0.0, 0.28, 0.78)]\n'
            '                if u < 0.7:\n'
            '                    d.line([(mid + side * ear_x, mid), (px - side * int(r * 0.8), py)], fill=out_c, width=3)\n'
            '                for lx, ly, lr in lobes:\n'
            '                    rr = max(4, int(r * lr))\n'
            '                    d.ellipse([px + int(lx * r) - rr - 2, py + int(ly * r) - rr - 2, px + int(lx * r) + rr + 2, py + int(ly * r) + rr + 2], fill=out_c)\n'
            '                for lx, ly, lr in lobes:\n'
            '                    rr = max(3, int(r * lr) - 1)\n'
            '                    d.ellipse([px + int(lx * r) - rr, py + int(ly * r) - rr, px + int(lx * r) + rr, py + int(ly * r) + rr], fill=fill_c)'
        )],
    )
    patch_file(
        ".agents/skills/animator/scripts/render.py",
        "def _blit_cutout_shadow(",
        [
            (
                "def render_scene_frame(",
                "def _blit_cutout_shadow(canvas, img_pm, x, y, alpha=0.26, ox=10, oy=14, blur_k=19, clip_rect=None):\n"
                "    if img_pm is None or img_pm.size == 0 or alpha <= 0.01:\n"
                "        return\n"
                "    a_ch = img_pm[:, :, 3]\n"
                "    if a_ch.max() < 4:\n"
                "        return\n"
                "    k = blur_k if blur_k % 2 == 1 else blur_k + 1\n"
                "    pad = k // 2 + 2\n"
                "    padded = cv2.copyMakeBorder(a_ch, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=0)\n"
                "    blurred = cv2.GaussianBlur(padded, (k, k), 0)\n"
                "    sh = np.zeros((blurred.shape[0], blurred.shape[1], 4), dtype=np.uint8)\n"
                "    sh[:, :, 3] = blurred\n"
                "    blit(canvas, sh, x + ox - pad, y + oy - pad, alpha=alpha, clip_rect=clip_rect)\n\n\ndef render_scene_frame("
            ),
            (
                '            if a.get("reflect") and st["disint"] is None and not st.get("clip_ground"):',
                '            role_cur = a.get("role", "")\n'
                '            if a.get("cutout_shadow", True) and role_cur in ("character", "character_head", "prop") and not bool(sp_meta.get("has_baked_shadow")) and st["disint"] is None:\n'
                '                _blit_cutout_shadow(canvas, img, bx - ax, by - ay, alpha=0.25 * st["alpha"], ox=int(a.get("shadow_ox", 10)), oy=int(a.get("shadow_oy", 14)), blur_k=19, clip_rect=clip_rect)\n\n'
                '            if a.get("reflect") and st["disint"] is None and not st.get("clip_ground"):'
            ),
        ],
    )
    patch_file(
        ".agents/skills/audio-designer/scripts/mix_audio.py",
        'm.get("bed_db", -21.0)',
        [
            ('x = peaking(x, 2000, m.get("eq_dip_db", -3.0), 0.7)', 'x = peaking(x, 2200, m.get("eq_dip_db", -4.5), 0.8)'),
            ('bed, opn = m.get("bed_db", -16.0), m.get("open_db", -8.0)', 'bed, opn = m.get("bed_db", -21.0), m.get("open_db", -12.0)'),
        ],
    )


if __name__ == "__main__":
    main()
