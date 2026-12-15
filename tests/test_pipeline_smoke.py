#!/usr/bin/env python3
"""
test_pipeline_smoke.py - Comprehensive smoke & regression tests for the video pipeline.

Compatible with both `pytest -q tests/` and stdlib `python -m unittest discover -s tests -v`.
"""
import importlib
import json
import math
import os
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[1]
ANIM_DIR = REPO_ROOT / ".agents" / "skills" / "animator" / "scripts"
AUDIO_DIR = REPO_ROOT / ".agents" / "skills" / "audio-designer" / "scripts"
TOPIC_DIR = REPO_ROOT / ".agents" / "skills" / "topic-selector" / "scripts"
TOOLS_DIR = REPO_ROOT / "tools"

for _d in (ANIM_DIR, AUDIO_DIR, TOPIC_DIR, TOOLS_DIR):
    if str(_d) not in sys.path:
        sys.path.insert(0, str(_d))


def _write_png(path: Path, rgba: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(rgba, "RGBA").save(path)


def _write_rgb_png(path: Path, rgb: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(rgb, "RGB").save(path)


def _write_wav(path: Path, samples: np.ndarray, sr: int = 48000) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pcm = np.clip(samples * 32767.0, -32768, 32767).astype(np.int16)
    ch = 1 if pcm.ndim == 1 else pcm.shape[1]
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(ch)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


class TestPipelineSmoke(unittest.TestCase):
    def test_script_imports(self):
        for mod_name in (
            "animlib",
            "asset_qc",
            "build_subtitles",
            "card_3d",
            "chroma",
            "cinematic_fx",
            "motion_cards",
            "procedural_fx",
            "qa_sheets",
            "render",
            "spatial_engine",
            "validate_blueprint",
            "index_library",
            "mix_audio",
            "youtube_research",
            "merge_vo",
            "run_whisper",
        ):
            mod = importlib.import_module(mod_name)
            self.assertIsNotNone(mod)

    def test_iter_scene_panels_normal_and_split(self):
        import animlib

        normal = {"id": "s01", "plate": "p1", "actors": [{"id": "a1"}]}
        self.assertEqual(animlib.iter_scene_panels(normal, "s01"), [("s01", normal)])

        h_split = {
            "id": "s02",
            "split_screen": {
                "orientation": "horizontal",
                "top": {"plate": "pt", "actors": [{"id": "ta"}]},
                "bottom": {"plate": "pb", "actors": [{"id": "ba"}]},
            },
        }
        hp = animlib.iter_scene_panels(h_split, "s02")
        self.assertEqual([p[0] for p in hp], ["s02:top", "s02:bottom"])
        self.assertEqual(hp[0][1]["plate"], "pt")
        self.assertEqual(hp[1][1]["plate"], "pb")

        v_split = {
            "id": "s03",
            "split_screen": {
                "orientation": "vertical",
                "left": {"plate": "pl", "actors": []},
                "right": {"plate": "pr", "actors": []},
            },
        }
        vp = animlib.iter_scene_panels(v_split, "s03")
        self.assertEqual([p[0] for p in vp], ["s03:left", "s03:right"])

        panels_fallback = {
            "id": "s04",
            "split_screen": {"panels": [{"plate": "p0"}, {"plate": "p1"}]},
        }
        pf = animlib.iter_scene_panels(panels_fallback, "s04")
        self.assertEqual([p[0] for p in pf], ["s04:panel_0", "s04:panel_1"])

    def test_sprite_sheet_speaking_and_zero_body_sway(self):
        import animlib
        import render
        import validate_blueprint

        # 1. eval_sprite_sheet_actor freezes on idle_frame outside speaking_windows (incl. empty [])
        actor = {"id": "talker", "class": "SPRITE_SHEET", "speaking_windows": [[0.4, 1.0]], "idle_frame": 2, "sprite_fps": 12.0}
        res_before = animlib.eval_sprite_sheet_actor(actor, 0.1, 6)
        res_during = animlib.eval_sprite_sheet_actor(actor, 0.65, 6)
        res_after = animlib.eval_sprite_sheet_actor(actor, 1.5, 6)
        self.assertEqual(res_before["frame"], 2)
        self.assertEqual(res_after["frame"], 2)
        self.assertEqual(res_during["frame"], int(0.65 * 12.0) % 6)
        res_empty_sw = animlib.eval_sprite_sheet_actor({"id": "talker", "speaking_windows": [], "idle_frame": 3, "sprite_fps": 12.0}, 0.5, 6)
        self.assertEqual(res_empty_sw["frame"], 3)

        # 2. validate_blueprint accepts speaking, is_speaking, and speaking_windows on SPRITE_SHEET
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            _write_rgb_png(td_p / "plates" / "p1.png", np.full((320, 180, 3), 210, dtype=np.uint8))
            sheet_dir = td_p / "sheets" / "hero_talk"
            for fi in range(4):
                rgba = np.zeros((160, 80, 4), dtype=np.uint8)
                rgba[20:155, 15:65] = [40 + fi * 20, 100, 180, 255]
                _write_png(sheet_dir / f"frame_{fi:02d}.png", rgba)

            for speak_cfg in ({"speaking": True}, {"is_speaking": True}, {"speaking_windows": [[0.1, 1.2]]}):
                bp = {
                    "meta": {"format": "A", "fps": 30, "size": [1080, 1920], "runtime_s": 36.0, "tail_s": 0.0, "topic_research_verified": True},
                    "assets": {
                        "plates": {"p1": {"path": "plates/p1.png", "camera_angle": "eye_level", "ground_y": 0.78}},
                        "sprites": {"hero_talk": {"type": "sprite_sheet", "dir": "sheets/hero_talk", "world_h": 0.55}},
                    },
                    "scenes": [
                        {
                            "id": "s01", "start": 0.0, "end": 1.8, "mode": "simple", "plate": "p1",
                            "camera": {"keys": [{"t": 0.0, "zoom": 1.0, "pan": [0.5, 0.5]}, {"t": 1.8, "zoom": 1.2, "pan": [0.5, 0.45]}]},
                            "actors": [{
                                "id": "hero", "role": "character", "class": "SPRITE_SHEET",
                                "sprite": "hero_talk", "wx": 0.5, "wy": 0.78, "world_h": 0.55,
                                **speak_cfg,
                            }],
                            "subtitles": [{"start": 0.0, "end": 1.75, "text": "Test line", "style": "normal", "words": [{"word": "Test", "start": 0.0, "end": 0.8}, {"word": "line", "start": 0.8, "end": 1.75}]}],
                        }
                    ],
                }
                # Test speaking_cnt directly by keeping runtime=10s (passes >=8s speaking_cnt check without Format A <34.5s fail)
                bp["meta"]["runtime_s"] = 10.0
                bp["scenes"][0]["end"] = 2.0
                errs, _, _ = validate_blueprint.lint(bp, assets_dir=str(td_p))
                speak_errs = [e for e in errs if "speaking" in e.lower()]
                self.assertEqual(speak_errs, [], f"Unexpected speaking errors for {speak_cfg}: {errs}")

            # 3. Verify render.py applies zero pendulum tilt sway on speaking SPRITE_SHEET
            captured_angles = []
            orig_xform = render.xform

            def spy_xform(spr, w, h, anchor, angle=0.0, flip=False, sx=1.0, sy=1.0):
                captured_angles.append(angle)
                return orig_xform(spr, w, h, anchor, angle=angle, flip=flip, sx=sx, sy=sy)

            bp_render = {
                "meta": {"format": "A", "fps": 30, "size": [180, 320], "runtime_s": 2.0, "seed": 1},
                "assets": {
                    "plates": {"p1": {"path": "plates/p1.png", "ground_y": 0.78}},
                    "sprites": {"hero_talk": {"type": "sprite_sheet", "dir": "sheets/hero_talk", "world_h": 0.55}},
                },
                "scenes": [{
                    "id": "s01", "start": 0.0, "end": 2.0, "mode": "simple", "plate": "p1",
                    "actors": [{
                        "id": "hero", "role": "character", "class": "SPRITE_SHEET",
                        "sprite": "hero_talk", "wx": 0.5, "wy": 0.78, "world_h": 0.55,
                        "speaking_windows": [[0.1, 1.5]],
                    }],
                }],
            }
            plates, sprites = render.load_assets(bp_render, str(td_p))
            win = {"id": "s01", "vstart": 0.0, "vend": 2.0, "trans_start": 2.0, "trans_dur": 0.0, "type": "end"}
            render.xform = spy_xform
            try:
                render.render_scene_frame(bp_render["scenes"][0], win, 0.55, bp_render, plates, sprites, {}, {}, 180, 320)
            finally:
                render.xform = orig_xform
            self.assertEqual(len(captured_angles), 1)
            self.assertAlmostEqual(captured_angles[0], 0.0, places=5)

    def test_red_string_validation_and_aliases(self):
        import motion_cards
        import validate_blueprint

        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            _write_rgb_png(td_p / "plates" / "p1.png", np.full((320, 180, 3), 200, dtype=np.uint8))
            _write_png(td_p / "keyed" / "prop.png", np.full((64, 64, 4), 255, dtype=np.uint8))

            bp = {
                "meta": {"format": "A", "fps": 30, "size": [1080, 1920], "runtime_s": 2.0, "tail_s": 0.0, "topic_research_verified": True},
                "assets": {
                    "plates": {"p1": {"path": "plates/p1.png", "camera_angle": "eye_level"}},
                    "sprites": {"prop": {"path": "keyed/prop.png", "world_h": 0.2, "camera_angle": "eye_level"}},
                },
                "scenes": [{
                    "id": "s01", "start": 0.0, "end": 2.0, "mode": "simple", "plate": "p1",
                    "actors": [{"id": "p_a", "role": "prop", "class": "STATIC_WORLD", "sprite": "prop", "wx": 0.3, "wy": 0.6}],
                    "fx": [
                        {"kind": "red_string", "from": {"id": "ghost_from"}, "to": "ghost_to", "start": 0.0, "end": 1.5},
                        {"kind": "red_string", "from_actor": "missing_old_from", "to_actor": "p_a", "start": 0.0, "end": 1.5},
                    ],
                }],
            }
            errs, _, _ = validate_blueprint.lint(bp, assets_dir=str(td_p))
            rs_errs = [e for e in errs if "red_string" in e]
            self.assertTrue(any("ghost_from" in e for e in rs_errs))
            self.assertTrue(any("ghost_to" in e for e in rs_errs))
            self.assertTrue(any("missing_old_from" in e for e in rs_errs))

            canvas = np.zeros((320, 180, 3), dtype=np.uint8)
            actors_map = {"p_a": {"id": "p_a", "class": "STATIC_WORLD", "wx": 0.25, "wy": 0.4, "layer": 1}}
            motion_cards.draw_red_string(
                canvas,
                {"kind": "red_string", "from_actor": "p_a", "to_actor": [0.8, 0.6], "start": 0.0, "end": 1.5},
                0.8, actors_map, {}, (1.0, 0.5, 0.5), 180, 320,
            )
            self.assertGreater(int(canvas.sum()), 0)

    def test_subtitle_y_per_scene_override(self):
        import build_subtitles
        import render

        words = [
            {"word": "Hello", "start": 0.05, "end": 0.45},
            {"word": "world", "start": 0.46, "end": 0.90},
        ]
        cues = build_subtitles.build_cues(words, portrait=True)
        self.assertEqual(len(cues), 1)
        self.assertNotIn("y", cues[0])

        canvas = np.zeros((320, 180, 3), dtype=np.uint8)
        scene = {"id": "s01", "subtitle_y": 0.22}
        render.render_subtitles_on_frame(canvas, 0.30, [(scene, {})], {}, cues, {}, "Inter-ExtraBold.ttf", 180, 320)
        ys_lit = np.where(canvas.sum(axis=2) > 0)[0]
        self.assertGreater(len(ys_lit), 0)
        mean_y_frac = float(ys_lit.mean()) / 320.0
        self.assertLess(mean_y_frac, 0.35, f"Expected subtitle near y=0.22, got {mean_y_frac:.2f}")

    def test_despill_magenta_rgba_preserves_interior_pink(self):
        import asset_qc

        img_rgb = np.full((64, 64, 3), [255, 0, 255], dtype=np.uint8)
        # Black ink outline around interior pink skin RGB(230, 160, 185)
        img_rgb[12:52, 12:52] = [20, 20, 20]
        img_rgb[18:46, 18:46] = [230, 160, 185]
        bgr = cv2.cvtColor(img_rgb, cv2.COLOR_RGB2BGR)
        bgra = asset_qc.despill_magenta_rgba(bgr)

        # Outer magenta border cleared to 0
        self.assertEqual(int(bgra[2, 2, 3]), 0)
        # Interior pink pixel preserved at alpha=255 with exact color
        self.assertEqual(int(bgra[32, 32, 3]), 255)
        self.assertEqual((int(bgra[32, 32, 2]), int(bgra[32, 32, 1]), int(bgra[32, 32, 0])), (230, 160, 185))

    def test_cut_boundary_frame_exclusivity(self):
        import render

        scenes = [
            {"id": "s01", "start": 0.0, "end": 2.0, "subtitle_y": 0.74, "transition_out": {"type": "cut", "dur": 0.0}},
            {"id": "s02", "start": 2.0, "end": 4.0, "subtitle_y": 0.25, "transition_out": {"type": "cut", "dur": 0.0}},
        ]
        bp = {"meta": {"fps": 30, "runtime_s": 4.0, "format": "A", "tail_s": 0.0}, "scenes": scenes}
        wins, total_rt = render.compute_effective_windows(bp)
        self.assertAlmostEqual(total_rt, 4.0, places=5)

        act_before = render.select_active_scenes(scenes, wins, 2.0 - 1.0 / 30.0)
        act_at_cut = render.select_active_scenes(scenes, wins, 2.0)
        self.assertEqual(len(act_before), 1)
        self.assertEqual(act_before[0][0]["id"], "s01")
        self.assertEqual(len(act_at_cut), 1)
        self.assertEqual(act_at_cut[0][0]["id"], "s02")
        self.assertEqual(act_at_cut[0][0]["subtitle_y"], 0.25)

    def test_tail_s_no_double_addition(self):
        import render

        # Case 1: scenes[-1]["end"] already equals runtime_s (tail included) -> eff_tail = 0.0
        bp_included = {
            "meta": {"fps": 30, "format": "A", "runtime_s": 4.2, "tail_s": 0.2},
            "scenes": [{"id": "s01", "start": 0.0, "end": 4.2}],
        }
        wins_i, rt_i = render.compute_effective_windows(bp_included)
        self.assertAlmostEqual(rt_i, 4.2, places=4)
        self.assertAlmostEqual(wins_i[-1]["vend"], 4.2, places=4)

        # Case 2: scenes[-1]["end"] is content end (4.0) while runtime_s includes tail (4.2) -> eff_tail = 0.2
        bp_split = {
            "meta": {"fps": 30, "format": "A", "runtime_s": 4.2, "tail_s": 0.2},
            "scenes": [{"id": "s01", "start": 0.0, "end": 4.0}],
        }
        wins_s, rt_s = render.compute_effective_windows(bp_split)
        self.assertAlmostEqual(rt_s, 4.2, places=4)
        self.assertAlmostEqual(wins_s[-1]["vend"], 4.2, places=4)

    def test_index_library_all_subfolders_and_mix_audio_stereo_rms(self):
        import index_library
        import mix_audio

        with tempfile.TemporaryDirectory() as td:
            lib = Path(td) / "audio_library"
            sr = 48000
            t_short = np.linspace(0, 0.5, int(sr * 0.5), dtype=np.float32)
            t_long = np.linspace(0, 22.0, int(sr * 22.0), dtype=np.float32)
            _write_wav(lib / "impacts" / "thud.wav", 0.2 * np.sin(2 * math.pi * 100 * t_short), sr)
            _write_wav(lib / "whooshes" / "swoosh.wav", 0.2 * np.sin(2 * math.pi * 300 * t_short), sr)
            _write_wav(lib / "ambience_and_story" / "gavel.wav", 0.2 * np.sin(2 * math.pi * 220 * t_short), sr)
            _write_wav(lib / "foley" / "cicadas_night.wav", 0.1 * np.sin(2 * math.pi * 400 * t_long), sr)
            _write_wav(lib / "music" / "bed.wav", 0.1 * np.sin(2 * math.pi * 180 * t_long), sr)

            _, entries = index_library.index_library(str(lib), extra_dirs=[])
            by_id = {e["id"]: e for e in entries}
            self.assertEqual(by_id["thud"]["type"], "sfx")
            self.assertEqual(by_id["swoosh"]["type"], "sfx")
            self.assertEqual(by_id["gavel"]["type"], "sfx")
            self.assertEqual(by_id["cicadas_night"]["type"], "ambience")
            self.assertEqual(by_id["bed"]["type"], "music")

        # Wide uncorrelated stereo signal: active_rms_db must match (x**2).mean() within 0.05 dB
        rng = np.random.default_rng(42)
        stereo = rng.normal(0.0, 0.1, size=(48000, 2)).astype(np.float32)
        expected_db = 10.0 * math.log10(float((stereo.astype(np.float64) ** 2).mean()) + 1e-12)
        actual_db = mix_audio.active_rms_db(stereo)
        self.assertAlmostEqual(actual_db, expected_db, delta=0.1)

    def test_youtube_research_strict_hints_and_split_spatial(self):
        import spatial_engine
        import youtube_research

        self.assertFalse(youtube_research.is_animated_explainer("True History Facts Explained in 2D and 3D", "", "HistoryChannel"))
        self.assertTrue(youtube_research.is_animated_explainer("Weird Law Animated Explainer", "", "StickmanStudio"))

        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            _write_png(td_p / "custom" / "body.png", np.full((200, 100, 4), 255, dtype=np.uint8))
            _write_png(td_p / "custom" / "prop.png", np.full((80, 80, 4), 255, dtype=np.uint8))
            sprites_meta = {
                "hero_body": {"path": "custom/body.png", "world_h": 0.45},
                "air_prop": {"path": "custom/prop.png", "world_h": 0.25},
            }
            split_sc = {
                "id": "s07",
                "split_screen": {
                    "orientation": "horizontal",
                    "ratio": 0.5,
                    "top": {"plate": "p1", "actors": [{"id": "c1", "role": "character", "sprite": "hero_body"}]},
                    "bottom": {"plate": "p2", "actors": [{"id": "p_air", "role": "prop", "sprite": "air_prop", "airborne": True}]},
                },
            }
            solved = spatial_engine.solve_scene(
                split_sc, str(td_p), portrait=True, canvas_w=1080, canvas_h=1920,
                sprites_meta=sprites_meta, root_portrait=True,
            )
            self.assertEqual(solved["split_screen"]["top"]["actors"][0]["layer"], 1)
            # Bottom panel airborne prop must clamp above full-frame y=0.74 -> local <= 0.48 - 0.5*0.25 = 0.355
            bot_wy = solved["split_screen"]["bottom"]["actors"][0]["wy"]
            self.assertLessEqual(bot_wy, 0.36)

    def test_merge_vo_manifest_and_cli_help(self):
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            sr = 48000
            t1 = np.linspace(0, 0.8, int(sr * 0.8), dtype=np.float32)
            t2 = np.linspace(0, 0.4, int(sr * 0.4), dtype=np.float32)
            _write_wav(td_p / "chunks" / "01_puck.wav", 0.2 * np.sin(2 * math.pi * 220 * t1), sr)
            _write_wav(td_p / "chunks" / "02_fenrir.wav", 0.2 * np.sin(2 * math.pi * 180 * t2), sr)
            out_wav = td_p / "voiceover.wav"
            res = subprocess.run(
                [sys.executable, str(TOOLS_DIR / "merge_vo.py"), str(td_p / "chunks"), "--out", str(out_wav)],
                capture_output=True, text=True,
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertTrue(out_wav.is_file())
            man_p = td_p / "vo_manifest.json"
            self.assertTrue(man_p.is_file())
            man = json.loads(man_p.read_text(encoding="utf-8"))
            self.assertEqual(len(man), 2)
            self.assertEqual(man[0]["speaker"], "Puck")
            self.assertEqual(man[1]["speaker"], "Fenrir")
            self.assertEqual(set(man[0].keys()), {"index", "file", "speaker", "start_s", "end_s", "dur_s"})

    def test_target_reticle_layer_cam_and_focus_target_parallax(self):
        import animlib
        import render

        sprites_meta = {"head_sp": {"world_h": 0.2, "chin_anchor": [0.5, 0.9]}}
        actors_map = {
            "h_l2": {
                "id": "h_l2", "role": "character_head", "class": "STATIC_WORLD",
                "sprite": "head_sp", "wx": 0.78, "wy": 0.60, "world_h": 0.20, "layer": 2,
            }
        }
        keys = animlib.resolve_camera_keys(
            [{"t": 0.0, "zoom": 2.0, "focus_target": "h_l2:head"}],
            actors_map, sprites_meta, 1920, W=1080,
        )
        # tx = 0.78, ty = (0.60 - 0.9*0.20) + 0.5*0.20 = 0.52; pan_x = 0.5 + (0.78 - 0.5)/1.4 = 0.70
        self.assertAlmostEqual(keys[0]["pan"][0], 0.70, places=3)
        self.assertAlmostEqual(keys[0]["pan"][1], 0.5 + (0.52 - 0.5) / 1.4, places=3)

        seen_cams = []
        orig_ret = render.draw_target_reticle

        def spy_ret(canvas, spec, local_t, amap, smeta, cam_layer, W, H):
            seen_cams.append(cam_layer)

        cam1 = (1.5, 0.55, 0.55)
        cam2 = (1.7, 0.57, 0.57)
        amap_ret = {
            "body1": {"id": "body1", "layer": 1},
            "prop2": {"id": "prop2", "layer": 2},
        }
        render.draw_target_reticle = spy_ret
        try:
            canvas = np.zeros((100, 100, 3), dtype=np.uint8)
            render._dispatch_post_fx(
                canvas,
                [
                    {"kind": "target_reticle", "actor_id": "body1", "start": 0.0, "end": 1.0},
                    {"kind": "target_reticle", "target": "prop2", "start": 0.0, "end": 1.0},
                ],
                0.5, 0.5, 1.0, "Inter-ExtraBold.ttf", {}, amap_ret, {}, cam1, cam2, 100, 100, 1,
            )
        finally:
            render.draw_target_reticle = orig_ret
        self.assertEqual(seen_cams, [cam1, cam2])

    def test_split_screen_events_disint_dup_ids_and_metadata(self):
        import motion_cards
        import render
        import validate_blueprint

        bp_ev = {
            "meta": {"fps": 30, "runtime_s": 2.5},
            "assets": {"sprites": {"sp": {"world_h": 0.3}}, "plates": {}},
            "scenes": [
                {
                    "id": "s01", "start": 0.0, "end": 1.0, "mode": "formation",
                    "actors": [{"id": "crate", "class": "FORMATION_ENTER", "sprite": "sp", "wx": 0.5, "wy": 0.7}],
                },
                {
                    "id": "s02", "start": 1.0, "end": 2.5, "mode": "disintegration",
                    "split_screen": {
                        "orientation": "horizontal",
                        "top": {
                            "plate": "p1",
                            "actors": [{"id": "crate", "class": "DISINTEGRATE", "start_at": 0.2, "wx": 0.5, "wy": 0.5}],
                            "cards": [{"kind": "doc_card", "at": 0.1, "dur": 1.0, "text": "HI"}],
                        },
                        "bottom": {
                            "plate": "p2",
                            "actors": [],
                            "fx": [{"kind": "paparazzi_flash", "start": 0.3, "end": 0.9}],
                        },
                    },
                },
            ],
        }
        cevs = motion_cards.derive_card_events(bp_ev)
        self.assertTrue(any("s02:top" in e["ref"] for e in cevs))
        self.assertTrue(any("s02:bottom" in e["ref"] for e in cevs))

        dis = render.resolve_disint_sprites(bp_ev)
        self.assertEqual(dis["s02:top"].get("crate"), "sp")
        self.assertEqual(dis["s02_panel_a"].get("crate"), "sp")

        # Duplicate actor ID across split panels must fail validate_blueprint, and render_split_screen_frame must not clobber
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            _write_rgb_png(td_p / "plates" / "p1.png", np.full((160, 180, 3), 200, dtype=np.uint8))
            head_rgba = np.zeros((60, 60, 4), dtype=np.uint8)
            head_rgba[10:50, 10:50] = [50, 120, 210, 255]
            _write_png(td_p / "keyed" / "h_n.png", head_rgba)
            _write_png(td_p / "keyed" / "h_m.png", head_rgba)
            bp_dup = {
                "meta": {"format": "A", "fps": 30, "size": [1080, 1920], "runtime_s": 2.5, "tail_s": 0.0, "topic_research_verified": True},
                "assets": {
                    "plates": {"p1": {"path": "plates/p1.png", "camera_angle": "eye_level"}},
                    "sprites": {
                        "h_n": {"path": "keyed/h_n.png", "world_h": 0.2, "camera_angle": "eye_level", "chin_anchor": [0.5, 0.95]},
                        "h_m": {"path": "keyed/h_m.png", "world_h": 0.2, "camera_angle": "eye_level"},
                    },
                },
                "scenes": [{
                    "id": "s01", "start": 0.0, "end": 2.5, "mode": "simple",
                    "split_screen": {
                        "orientation": "horizontal",
                        "top": {
                            "plate": "p1",
                            "camera": {"keys": [{"t": 0.0, "zoom": 1.0, "pan": [0.5, 0.5]}, {"t": 2.0, "zoom": 1.3, "pan": [0.5, 0.45]}]},
                            "actors": [{"id": "shared_head", "role": "character_head", "class": "STATIC_WORLD", "sprite": "h_n", "wx": 0.5, "wy": 0.6, "layer": 2, "speaking_windows": [[0.1, 1.0]], "mouth_sprites": ["h_n", "h_m"]}],
                        },
                        "bottom": {
                            "plate": "p1",
                            "camera": {"keys": [{"t": 0.0, "zoom": 1.0, "pan": [0.5, 0.5]}, {"t": 2.0, "zoom": 1.3, "pan": [0.5, 0.45]}]},
                            "actors": [{"id": "shared_head", "role": "character_head", "class": "STATIC_WORLD", "sprite": "h_m", "wx": 0.5, "wy": 0.6, "layer": 2}],
                        },
                    },
                }],
            }
            errs, _, _ = validate_blueprint.lint(bp_dup, assets_dir=str(td_p))
            self.assertTrue(any("duplicate actor ID(s) across split_screen panels" in e for e in errs))

            plates, sprites = render.load_assets(bp_dup, str(td_p))
            captured_maps = []
            orig_dispatch = render._dispatch_post_fx

            def spy_dispatch(canvas, fx_list, local_t, global_t, dur, eff_font, sprs, amap, smeta, c1, c2, W, H, seed):
                captured_maps.append(amap)

            render._dispatch_post_fx = spy_dispatch
            try:
                win = {"id": "s01", "vstart": 0.0, "vend": 2.5, "trans_start": 2.5, "trans_dur": 0.0, "type": "end"}
                render.render_split_screen_frame(bp_dup["scenes"][0], win, 0.5, bp_dup, plates, sprites, {}, {}, 180, 320)
            finally:
                render._dispatch_post_fx = orig_dispatch

            self.assertEqual(len(captured_maps), 3)
            amap = captured_maps[-1]
            self.assertIn("top:shared_head", amap)
            self.assertIn("bottom:shared_head", amap)
            self.assertEqual(amap["top:shared_head"]["role"], "character_head")
            self.assertEqual(amap["top:shared_head"]["sprite"], "h_n")
            self.assertEqual(amap["top:shared_head"]["layer"], 2)
            self.assertEqual(amap["bottom:shared_head"]["sprite"], "h_m")

    def test_pose_sequence_validation_and_angry_yell_lipsync(self):
        import render
        import validate_blueprint

        # 1. angry_yell with explicit mouth_sprites animates during speaking_windows
        sprs = {
            "hero_angry_yell": {"meta": {}, "frames": []},
            "hero_talk_open_wide": {"meta": {}, "frames": []},
            "hero_neutral_listen": {"meta": {}, "frames": []},
        }
        actor = {"id": "h", "mouth_sprites": ["hero_angry_yell", "hero_talk_open_wide"]}
        chosen = {
            render._resolve_lipsync_sprite("hero_angry_yell", actor, True, 0.2, t_g, 0.0, sprs, [(0.0, 2.0)])
            for t_g in (0.01, 0.15, 0.30, 0.45)
        }
        self.assertEqual(chosen, {"hero_angry_yell", "hero_talk_open_wide"})

        # 2. POSE_SEQUENCE cropped body wy < 1.00 and ping-pong reuse caught by validate_blueprint
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            _write_rgb_png(td_p / "plates" / "p1.png", np.full((320, 180, 3), 200, dtype=np.uint8))
            # Create cropped bottom sprite (opaque all the way across bottom)
            crop_rgba = np.zeros((160, 100, 4), dtype=np.uint8)
            crop_rgba[10:160, 10:90] = [60, 90, 140, 255]
            _write_png(td_p / "keyed" / "b1.png", crop_rgba)
            _write_png(td_p / "keyed" / "b2.png", crop_rgba)

            bp = {
                "meta": {"format": "A", "fps": 30, "size": [1080, 1920], "runtime_s": 3.0, "tail_s": 0.0, "topic_research_verified": True},
                "assets": {
                    "plates": {"p1": {"path": "plates/p1.png", "camera_angle": "eye_level"}},
                    "sprites": {
                        "b1": {"path": "keyed/b1.png", "world_h": 0.55, "camera_angle": "eye_level"},
                        "b2": {"path": "keyed/b2.png", "world_h": 0.55, "camera_angle": "eye_level"},
                    },
                },
                "scenes": [
                    {
                        "id": "s01", "start": 0.0, "end": 1.5, "mode": "simple", "plate": "p1",
                        "camera": {"keys": [{"t": 0.0, "zoom": 1.0, "pan": [0.5, 0.5]}, {"t": 1.5, "zoom": 1.4, "pan": [0.5, 0.4]}]},
                        "actors": [{"id": "c1", "role": "character", "class": "POSE_SEQUENCE", "wx": 0.5, "wy": 0.80, "poses": [{"at": 0.0, "sprite": "b1"}, {"at": 0.5, "sprite": "b2"}]}],
                    },
                    {
                        "id": "s02", "start": 1.5, "end": 3.0, "mode": "simple", "plate": "p1",
                        "camera": {"keys": [{"t": 0.0, "zoom": 1.0, "pan": [0.5, 0.5]}, {"t": 1.5, "zoom": 1.4, "pan": [0.5, 0.4]}]},
                        "actors": [{"id": "c2", "role": "character", "class": "POSE_SEQUENCE", "wx": 0.5, "wy": 1.01, "poses": [{"at": 0.0, "sprite": "b1"}, {"at": 0.5, "sprite": "b2"}]}],
                    },
                ],
            }
            errs, _, _ = validate_blueprint.lint(bp, assets_dir=str(td_p))
            self.assertTrue(any("half-cut/cropped body" in e for e in errs))
            self.assertTrue(any("ping-pong reuse" in e for e in errs))

    def test_fx_end_guards_articulated_rig_and_card3d_premult(self):
        import card_3d
        import motion_cards
        import render

        # 1. FX end guards (stack_pile, grid_multiply, shelf_deplete)
        sprs = {"item": {"meta": {}, "frames": [render.premult(np.full((32, 32, 4), 255, dtype=np.uint8))]}}
        for fn in (motion_cards.draw_stack_pile, motion_cards.draw_grid_multiply, motion_cards.draw_shelf_deplete):
            c_expired = np.zeros((160, 160, 3), dtype=np.uint8)
            fn(c_expired, {"sprite": "item", "start": 0.0, "end": 1.0, "keep_min": 2}, 1.5, sprs, (1.0, 0.5, 0.5), 160, 160)
            self.assertEqual(int(c_expired.sum()), 0)

            c_persist = np.zeros((160, 160, 3), dtype=np.uint8)
            fn(c_persist, {"sprite": "item", "start": 0.0, "end": 1.0, "keep_min": 2, "persist": True}, 1.5, sprs, (1.0, 0.5, 0.5), 160, 160)
            self.assertGreater(int(c_persist.sum()), 0)

        # 2. card_3d premultiplying before warpPerspective keeps white bright without dark fringe
        white_card = np.full((60, 80, 4), 255, dtype=np.uint8)
        warped_3d, _ = card_3d.apply_3d_card_effect_rgba(white_card, tau=1.0, depth_px=4, tilt_y_deg=6.0, tilt_x_deg=-4.0)
        self.assertGreater(int(warped_3d[..., :3].max()), 230)

        # 3. articulated_rig respects clip_rect & alpha
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            _write_rgb_png(td_p / "plates" / "p1.png", np.zeros((200, 200, 3), dtype=np.uint8))
            body = np.full((120, 60, 4), [200, 100, 50, 255], dtype=np.uint8)
            _write_png(td_p / "keyed" / "b.png", body)
            bp = {
                "meta": {"format": "A", "fps": 30, "size": [200, 200], "runtime_s": 2.0, "seed": 1},
                "assets": {
                    "plates": {"p1": {"path": "plates/p1.png", "ground_y": 0.8}},
                    "sprites": {"b": {"path": "keyed/b.png", "world_h": 0.5}},
                },
                "scenes": [{
                    "id": "s01", "start": 0.0, "end": 2.0, "mode": "simple", "plate": "p1",
                    "actors": [{
                        "id": "rig_a", "role": "character", "class": "KEYFRAME_TRACK",
                        "sprite": "b", "articulated_rig": {"mode": "standing_alive"},
                        "shadow": False, "clip_rect": [0.0, 0.0, 0.4, 1.0],
                        "keys": [{"t": 0.0, "wx": 0.5, "wy": 0.8, "alpha": 0.5}, {"t": 1.0, "wx": 0.5, "wy": 0.8, "alpha": 0.5}],
                    }],
                }],
            }
            plates, sprites = render.load_assets(bp, str(td_p))
            win = {"id": "s01", "vstart": 0.0, "vend": 2.0, "trans_start": 2.0, "trans_dur": 0.0, "type": "end"}
            frame = render.render_scene_frame(bp["scenes"][0], win, 0.5, bp, plates, sprites, {}, {}, 200, 200)
            # Right side (> 40% W) must remain black due to clip_rect
            self.assertEqual(int(frame[:, 90:, :].sum()), 0)
            # Left side (inside clip_rect) rendered with alpha=0.5 (not full 200)
            self.assertGreater(int(frame[:, :80, :].sum()), 0)
            self.assertLessEqual(int(frame[:, :80, 0].max()), 130)

    def test_format_bc_pacing_and_mix_audio_preflight(self):
        import mix_audio
        import validate_blueprint

        # Format C 6.0s rich scene must pass Format C ceiling (<= 6.5s)
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            _write_rgb_png(td_p / "plates" / "p1.png", np.full((180, 320, 3), 180, dtype=np.uint8))
            _write_png(td_p / "keyed" / "prop.png", np.full((64, 64, 4), 255, dtype=np.uint8))
            bp_c = {
                "meta": {"format": "C", "fps": 30, "size": [1920, 1080], "runtime_s": 6.0, "tail_s": 0.0, "topic_research_verified": True},
                "assets": {
                    "plates": {"p1": {"path": "plates/p1.png", "camera_angle": "eye_level"}},
                    "sprites": {"prop": {"path": "keyed/prop.png", "world_h": 0.25, "camera_angle": "eye_level"}},
                },
                "scenes": [{
                    "id": "s01", "start": 0.0, "end": 6.0, "mode": "simple", "plate": "p1",
                    "actors": [{"id": "p", "role": "prop", "class": "PATH_MOVE", "sprite": "prop", "p0": [0.2, 0.5], "p1": [0.8, 0.5], "t0": 0.0, "t1": 5.5}],
                }],
            }
            errs, _, _ = validate_blueprint.lint(bp_c, assets_dir=str(td_p))
            pace_errs = [e for e in errs if "ceiling" in e.lower() or "duration" in e.lower()]
            self.assertEqual(pace_errs, [], f"Unexpected Format C pacing errors: {errs}")

            # mix_audio --check-assets flags missing manifest entries
            man_p = td_p / "manifest.json"
            man_p.write_text(json.dumps([{"id": "missing_sfx", "path": "audio_library/sfx/does_not_exist.mp3"}]), encoding="utf-8")
            missing = mix_audio.check_manifest_assets(str(man_p))
            self.assertEqual(len(missing), 1)
            res = subprocess.run(
                [sys.executable, str(AUDIO_DIR / "mix_audio.py"), "--check-assets", "--manifest", str(man_p)],
                capture_output=True, text=True,
            )
            self.assertEqual(res.returncode, 1)

    def test_merge_vo_short_clips_no_overboost(self):
        import merge_vo
        import re as _re

        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            for tag, sr, dur in (("tiny_24k", 24000, 0.25), ("short_48k", 48000, 0.35)):
                t = np.linspace(0, dur, int(sr * dur), dtype=np.float32)
                sig = 0.05 * np.sin(math.pi * t / dur) * np.sin(2.0 * math.pi * 220.0 * t)
                src = td_p / f"01_{tag}_puck.wav"
                dst = td_p / f"out_{tag}.wav"
                _write_wav(src, sig, sr)
                merge_vo.normalize_chunk(src, dst, 0, True, 48000, 1, 0.2, 0.1, 0.06, -45.0, -15.0)
                with wave.open(str(dst), "rb") as wf:
                    out_dur = wf.getnframes() / float(wf.getframerate())
                self.assertAlmostEqual(out_dur, dur, delta=0.02)
                r = subprocess.run(
                    ["ffmpeg", "-hide_banner", "-i", str(dst), "-af", "aloop=loop=-1:size=48000*10,atrim=0:3.5,loudnorm=I=-15:TP=-1:LRA=7:print_format=json", "-f", "null", "-"],
                    capture_output=True, text=True,
                )
                m = _re.search(r"\{[\s\S]*?\"input_i\"[\s\S]*?\}", r.stderr or "")
                self.assertIsNotNone(m)
                out_lufs = float(json.loads(m.group(0))["input_i"])
                self.assertTrue(-16.2 <= out_lufs <= -13.8, f"{tag} LUFS drifted to {out_lufs}")

    def test_split_screen_scene_level_red_string_and_odometer_premult(self):
        import motion_cards
        import render

        # 1. Scene-level red_string across split_screen panels renders on canvas
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            _write_rgb_png(td_p / "plates" / "p1.png", np.full((160, 180, 3), 240, dtype=np.uint8))
            _write_png(td_p / "keyed" / "prop.png", np.full((32, 32, 4), [40, 40, 200, 255], dtype=np.uint8))
            bp_split = {
                "meta": {"format": "A", "fps": 30, "size": [180, 320], "runtime_s": 2.0, "seed": 1},
                "assets": {
                    "plates": {"p1": {"path": "plates/p1.png", "ground_y": 0.8}},
                    "sprites": {"prop": {"path": "keyed/prop.png", "world_h": 0.15}},
                },
                "scenes": [{
                    "id": "s01", "start": 0.0, "end": 2.0, "mode": "simple",
                    "split_screen": {
                        "orientation": "horizontal", "ratio": 0.5, "divider_px": 4, "divider_color": "#FFFFFF",
                        "top": {"plate": "p1", "actors": [{"id": "a_top", "role": "prop", "class": "STATIC_WORLD", "sprite": "prop", "wx": 0.3, "wy": 0.5}]},
                        "bottom": {"plate": "p1", "actors": [{"id": "a_bot", "role": "prop", "class": "STATIC_WORLD", "sprite": "prop", "wx": 0.7, "wy": 0.5}]},
                    },
                    "fx": [{"kind": "red_string", "from": "a_top", "to": "a_bot", "start": 0.0, "end": 2.0}],
                }],
            }
            plates, sprites = render.load_assets(bp_split, str(td_p))
            win = {"id": "s01", "vstart": 0.0, "vend": 2.0, "trans_start": 2.0, "trans_dur": 0.0, "type": "end"}
            frame = render.render_split_screen_frame(bp_split["scenes"][0], win, 1.0, bp_split, plates, sprites, {}, {}, 180, 320)
            # Red string pixels (high R, low G/B) must appear across the middle divider band (y=150..170)
            mid_band = frame[145:175, :, :]
            red_mask = (mid_band[:, :, 0] > 180) & (mid_band[:, :, 1] < 60) & (mid_band[:, :, 2] < 60)
            self.assertTrue(red_mask.any(), "Scene-level red_string was dropped on split_screen frame")

        # 2. odometer_blur on phone_ui and flip_counter runs cleanly without dark-halo corruption
        c_phone = np.full((320, 220, 3), 245, dtype=np.uint8)
        motion_cards.draw_motion_card(
            c_phone,
            {
                "kind": "phone_ui", "at": 0.0, "dur": 2.0, "pos": [0.5, 0.5],
                "balance": {"from_val": 0, "to_val": 50000, "dur": 1.0, "odometer_blur": True},
            },
            0.35, "Inter-ExtraBold.ttf", {}, {}, {}, (1.0, 0.5, 0.5), 220, 320,
        )
        self.assertGreater(int((c_phone < 100).sum()), 20)

        c_flip = np.full((240, 320, 3), 240, dtype=np.uint8)
        motion_cards.draw_motion_card(
            c_flip,
            {
                "kind": "flip_counter", "style": "borderless", "at": 0.0, "dur": 1.0,
                "from_val": 0, "to_val": 1000, "color": "#FFFFFF", "odometer_blur": True, "pos": [0.5, 0.5],
            },
            0.35, "Inter-ExtraBold.ttf", {}, {}, {}, (1.0, 0.5, 0.5), 320, 240,
        )
        self.assertGreater(int(c_flip.max()), 245)

    def test_youtube_research_published_after_mocked(self):
        import datetime
        import youtube_research

        calls = []
        orig_yt_get = youtube_research.yt_get

        def fake_yt_get(endpoint, params):
            calls.append((endpoint, dict(params)))
            if endpoint == "search":
                if "publishedAfter" in params:
                    return {"items": [{"id": {"videoId": f"short_{i}"}} for i in range(3)]}
                return {"items": [{"id": {"videoId": "long_1"}}]}
            if endpoint == "videos":
                now_iso = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                items = [
                    {
                        "id": f"short_{i}",
                        "snippet": {"title": f"Weird Animated Explainer #{i}", "description": "", "channelTitle": "StickmanLab", "publishedAt": now_iso},
                        "statistics": {"viewCount": "50000"},
                        "contentDetails": {"duration": "PT42S"},
                    }
                    for i in range(3)
                ]
                items.append({
                    "id": "long_1",
                    "snippet": {"title": "Documentary History", "description": "", "channelTitle": "DocChan", "publishedAt": "2020-01-01T00:00:00Z"},
                    "statistics": {"viewCount": "100000"},
                    "contentDetails": {"duration": "PT12M0S"},
                })
                return {"items": items}
            return {}

        youtube_research.yt_get = fake_yt_get
        try:
            res = youtube_research.search_topic_multi(["weird rule"], "FAKE_KEY", max_results=5, max_age_days=183)
        finally:
            youtube_research.yt_get = orig_yt_get

        recent_calls = [p for ep, p in calls if ep == "search" and "publishedAfter" in p]
        self.assertEqual(len(recent_calls), 1)
        self.assertEqual(recent_calls[0]["videoDuration"], "short")
        self.assertRegex(recent_calls[0]["publishedAfter"], r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
        self.assertEqual(res["recent_animated_shorts_count"], 3)
        self.assertEqual(res["decision"], "DROP")


if __name__ == "__main__":
    unittest.main()
