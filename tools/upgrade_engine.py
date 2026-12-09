#!/usr/bin/env python3
"""
Idempotent engine upgrade script for bananasingh301-hub/change-.
Applies permanent CuriousMotions Anti-Slop upgrades to:
  - animlib.py: live neck_uv head-on-neck pinning (zero drift/double-flip)
  - render.py: grounded directional cutout drop-shadows for characters/props
  - motion_cards.py: universal _fit_font() auto-shrink (zero clipped card text)
  - mix_audio.py: -21 dB ducked BGM bed, -12 dB open, -4.5 dB vocal pocket at 2.2 kHz
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def patch_file(rel_path, marker, replacements):
    p = os.path.join(ROOT, rel_path)
    with open(p, "r", encoding="utf-8") as f:
        src = f.read()
    if marker in src:
        print(f"[SKIP] {rel_path} already upgraded")
        return
    for old, new in replacements:
        if old not in src:
            print(f"[WARN] Anchor not found in {rel_path}: {old[:60]!r}")
            return
        src = src.replace(old, new, 1)
    with open(p, "w", encoding="utf-8") as f:
        f.write(src)
    print(f"[OK]   Upgraded {rel_path}")


def main():
    patch_file(
        ".agents/skills/animator/scripts/animlib.py",
        "use_neck_uv",
        [(
            '            off = att.get("offset", [0.0, 0.0])\n'
            '            ox = (-float(off[0]) if ps["flip"] else float(off[0])) * ps["scale"] * ps["sx"]\n'
            '            oy = float(off[1]) * ps["scale"] * ps["sy"]',
            '            p_sname = ps.get("sprite_override") or parent_actor.get("sprite")\n'
            '            p_meta = sprites.get(p_sname, {}) if p_sname else {}\n'
            '            if (att.get("use_neck_uv") or ("offset" not in att and "neck_uv" in p_meta)) and "neck_uv" in p_meta:\n'
            '                nx, ny = p_meta["neck_uv"]\n'
            '                p_wh = float(p_meta.get("world_h", 0.44))\n'
            '                p_asp = float(p_meta.get("aspect", 0.75))\n'
            '                canvas_asp = (H / float(W)) if (W and H) else (1920.0 / 1080.0)\n'
            '                bw_wx = p_wh * p_asp * canvas_asp\n'
            '                base_ox = (float(nx) - 0.5) * bw_wx\n'
            '                base_oy = -(1.0 - float(ny)) * p_wh + float(att.get("neck_pad", 0.012))\n'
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
