#!/usr/bin/env python3
"""Runtime FX patches & proportion/pose lint guards for the Mixed-Media Kinetic Collage engine.

Installed cleanly alongside card_3d.py in render.py:
  1. Compact outer-temple teardrop `sweat_drops` (0.40x head height, strictly positive dx so drops
     never cover eyes or clip outside frame, smooth unified teardrop contour + specular highlight).
  2. Head-to-shoulder proportion check (`head_w / shoulder_w > 0.62` ERROR, `> 0.52` WARN) and
     character body-cutout rapid-reuse check (back-to-back ERROR, 1-scene-apart across >=3 uses WARN).

Can also be invoked standalone:
  python3 fx_and_lint_patches.py <animation_blueprint.json> [--assets-dir <dir>]
"""

import collections
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw


def _draw_compact_sweat_drops(mc_mod, canvas, fx, local_t, actors_map, sprites_meta, cam_layer, W, H, cam_layers=None):
    t0 = float(fx.get("start", 0.0))
    t1 = float(fx.get("end", t0 + 1.5))
    if not (t0 <= local_t <= t1):
        return
    tau = local_t - t0

    att = fx.get("attach_to") or ({"id": fx["target"]} if fx.get("target") else None)
    if isinstance(att, dict) and att.get("id") in actors_map:
        from animlib import eval_actor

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
        cx, cy = mc_mod.world_to_screen(st_t["wx"] + off[0], st_t["wy"] + off[1], eff_cam, W, H)
        cy += float(st_t.get("yoff", 0.0))
        zoom_k = float(eff_cam[0])
        if "size_frac" in fx:
            size = max(36, int(round(H * float(fx["size_frac"]) * zoom_k)))
        elif is_head:
            size = max(36, int(round(t_wh * zoom_k * H * 0.40)))
        else:
            size = max(36, int(round(H * 0.08 * zoom_k)))
    else:
        cx, cy = mc_mod.world_to_screen(float(fx.get("wx", 0.5)), float(fx.get("wy", 0.4)), cam_layer, W, H)
        size = max(36, int(round(H * float(fx.get("size_frac", 0.08)))))

    im = Image.new("RGBA", (size * 2, size * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im, "RGBA")
    mid = size

    # Compact outer-temple teardrop cluster (strictly positive dx so drops NEVER cover eyes or clip)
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
        d.ellipse(
            [px - r // 2, py - hr // 2, px - r // 2 + hr, py + hr // 2 + 1],
            fill=(255, 255, 255, min(255, int(a * 0.85))),
        )

    pm = mc_mod.premult(np.array(im))
    mc_mod.blit(canvas, pm, cx - mid, cy - mid, alpha=1.0)


def install_fx_patches(mc_mod):
    """Monkey-patch motion_cards.draw_comic_fx with compact outer-temple sweat_drops."""
    if getattr(mc_mod, "_fx_patches_installed", False):
        return
    orig_draw_comic_fx = mc_mod.draw_comic_fx

    def _patched_draw_comic_fx(
        canvas, fx, local_t, actors_map, sprites_meta, cam_layer, W, H, font_path="Inter-ExtraBold.ttf", cam_layers=None
    ):
        effect = str(fx.get("effect") or "sweat_drops").lower()
        if effect == "sweat_drops":
            _draw_compact_sweat_drops(
                mc_mod, canvas, fx, local_t, actors_map, sprites_meta, cam_layer, W, H, cam_layers=cam_layers
            )
            return
        orig_draw_comic_fx(
            canvas, fx, local_t, actors_map, sprites_meta, cam_layer, W, H, font_path=font_path, cam_layers=cam_layers
        )

    mc_mod.draw_comic_fx = _patched_draw_comic_fx
    mc_mod._fx_patches_installed = True


def _resolve_aspects(bp, loaded_sprites=None, assets_dir=None):
    aspects = {}
    if loaded_sprites:
        for sid, sp in loaded_sprites.items():
            frames = sp.get("frames") or []
            if frames:
                sh, sw = frames[0].shape[:2]
                if sh > 0:
                    aspects[sid] = float(sw) / float(sh)
        return aspects

    sprites = (bp.get("assets") or {}).get("sprites") or {}
    for sid, sp in sprites.items():
        fpath = sp.get("file") or ""
        cand = os.path.join(assets_dir, fpath) if (assets_dir and fpath and not os.path.isabs(fpath)) else fpath
        if cand and os.path.exists(cand):
            try:
                with Image.open(cand) as im:
                    w, h = im.size
                    if h > 0:
                        aspects[sid] = float(w) / float(h)
            except Exception:
                pass
    return aspects


def check_proportions_and_poses(bp, loaded_sprites=None, assets_dir=None):
    """Return (errors, warnings) for head-to-shoulder ratio & rapid body-cutout reuse."""
    errors, warnings = [], []
    meta = bp.get("meta") or {}
    fmt = str(meta.get("format") or "A").upper()
    sprites = (bp.get("assets") or {}).get("sprites") or {}
    scenes = bp.get("scenes") or []
    aspects = _resolve_aspects(bp, loaded_sprites=loaded_sprites, assets_dir=assets_dir)

    char_body_uses = collections.defaultdict(list)
    for s_idx, s in enumerate(scenes):
        sid = s.get("id", f"s{s_idx + 1}")
        act_by_id = {a.get("id"): a for a in (s.get("actors") or []) if a.get("id")}
        for a in s.get("actors") or []:
            sp_id = a.get("sprite")
            sp_m = sprites.get(sp_id, {}) if sp_id else {}
            if a.get("role") == "character" and sp_id and a.get("class") != "POSE_SEQUENCE":
                char_body_uses[sp_id].append((s_idx, sid))
            att = a.get("attach_to")
            if a.get("role") == "character_head" and isinstance(att, dict) and att.get("id") in act_by_id:
                body_a = act_by_id[att["id"]]
                b_sp_id = body_a.get("sprite", "")
                b_sp = sprites.get(b_sp_id, {})
                if sp_m.get("world_h") and b_sp.get("world_h"):
                    h_asp = aspects.get(sp_id, 1.0)
                    b_asp = aspects.get(b_sp_id, 0.55)
                    sh_frac = float(b_sp.get("shoulder_w_frac", 0.72))
                    head_w_n = float(sp_m["world_h"]) * float(a.get("scale", 1.0)) * h_asp
                    sh_w_n = float(b_sp["world_h"]) * float(body_a.get("scale", 1.0)) * b_asp * sh_frac
                    if sh_w_n > 1e-6:
                        ratio = head_w_n / sh_w_n
                        if ratio > 0.62:
                            errors.append(
                                f"[{sid}] head '{a.get('id')}' oversized vs body shoulders "
                                f"(head_w/shoulder_w={ratio:.2f} > 0.62; target ~0.36-0.48)"
                            )
                        elif ratio > 0.52:
                            warnings.append(
                                f"[{sid}] head '{a.get('id')}' slightly large vs shoulders (ratio={ratio:.2f}; ideal 0.36-0.48)"
                            )

    for sp_id, uses in char_body_uses.items():
        if sprites.get(sp_id, {}).get("hero_pose"):
            continue
        for (i1, s1), (i2, s2) in zip(uses[:-1], uses[1:]):
            if (i2 - i1) <= 1:
                errors.append(
                    f"[{s2}] character body cutout '{sp_id}' reused back-to-back ({s1} -> {s2}); "
                    f"prompt distinct expressive poses per beat or use POSE_SEQUENCE"
                )
            elif fmt == "A" and (i2 - i1) == 2 and len(uses) >= 3:
                warnings.append(
                    f"[{s2}] character body cutout '{sp_id}' reused 1 scene apart ({s1} -> {s2}) "
                    f"across {len(uses)} scenes; generate distinct action poses per beat"
                )
    return errors, warnings


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("Usage: python3 fx_and_lint_patches.py <animation_blueprint.json> [--assets-dir <dir>]")
    bp_path = sys.argv[1]
    assets_d = os.path.dirname(os.path.abspath(bp_path))
    if "--assets-dir" in sys.argv:
        idx_a = sys.argv.index("--assets-dir")
        if idx_a + 1 < len(sys.argv):
            assets_d = sys.argv[idx_a + 1]
    with open(bp_path, "r", encoding="utf-8") as f:
        bp_data = json.load(f)
    errs, warns = check_proportions_and_poses(bp_data, assets_dir=assets_d)
    for w in warns:
        print("WARN:", w)
    for e in errs:
        print("ERROR:", e)
    sys.exit(1 if errs else 0)
