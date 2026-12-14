#!/usr/bin/env python3
"""Automated repository self-audit for bananasingh301-hub/change-."""
from pathlib import Path
import py_compile
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
FAILS: list[str] = []

FORBIDDEN_PATTERNS = [
    r"NEVER photorealistic",
    r"paper-textured editorial collage",
    r"install_fx_patches",
    r"Prop-For-Everything",
    r"sway_deg\s*=\s*1\.25",
    r"neck_pad_frac.*=\s*0\.095",
    r"_apply_visible_eyelid_blink",
]

for f in list(ROOT.rglob("*.md")) + list(ROOT.rglob("*.py")):
    if f.name == "audit_repo.py" or ".git" in f.parts:
        continue
    txt = f.read_text(encoding="utf-8", errors="ignore")
    for pat in FORBIDDEN_PATTERNS:
        if re.search(pat, txt, re.IGNORECASE):
            FAILS.append(f"[CONTRADICTION/BLOAT] {f.relative_to(ROOT)}: matched '{pat}'")

MUST_NOT_EXIST = [
    ".agents/skills/animator/scripts/fx_and_lint_patches.py",
    "honey_badger_brand/style_lock.md",
    "honey_badger_brand/animation_pipeline.md",
    "honey_badger_brand/SCENE_DIRECTOR_CHECKLIST.md",
]
for rel in MUST_NOT_EXIST:
    if (ROOT / rel).exists():
        FAILS.append(f"[DUPLICATE REMAINS] {rel} should be deleted")

REQUIRED_SYMBOLS = {
    ".agents/skills/animator/scripts/asset_qc.py": [
        "EXPRESSION_STATES_16",
        "eyes_closed_blink",
        "despill_magenta_rgba",
        "slice_action_sheet",
        "detect_neck_anchor",
        "detect_head_chin_anchor",
        "detect_cropped_bottom",
        "detect_phone_screen_box",
        "build_collar_grid_sheet",
    ],
    ".agents/skills/animator/scripts/cinematic_fx.py": [
        "draw_pointer_label",
        "draw_spinning_clock",
        "draw_target_reticle",
        "draw_fire_aura",
        "tr_smoke_wipe",
    ],
    ".agents/skills/animator/scripts/procedural_fx.py": [
        "apply_subject_dof_blur",
        "composite_directional_shadow",
        "eval_grounded_breathing",
        "draw_compact_sweat_drops",
    ],
    ".agents/skills/animator/scripts/animlib.py": [
        "eval_z_perspective_path",
        "eval_sprite_sheet_actor",
        "resolve_camera_keys",
        '"SPRITE_SHEET"',
    ],
    ".agents/skills/animator/scripts/render.py": [
        "apply_subject_dof_blur",
        "compute_welded_collar_px",
        "composite_directional_shadow",
        "detect_head_chin_anchor",
        "_resolve_lipsync_sprite",
        "_draw_bezel_fitted_phone_ui",
        "render_split_screen_frame",
        "resolve_camera_keys",
        "blink_times",
        "smoke_wipe",
        "SPRITE_SHEET",
    ],
    ".agents/skills/animator/scripts/validate_blueprint.py": [
        "MAX_FOCAL_PROPS_PER_SCENE",
        "MAX_DIEGETIC_CARDS_FORMAT_A",
        "plate_motion_axis",
        "check_proportions_and_poses",
        "detect_cropped_bottom",
        "_has_lipsync_variants",
        "split_screen",
        "smoke_wipe",
        "SPRITE_SHEET",
    ],
    ".agents/skills/animator/scripts/qa_sheets.py": [
        '"SPRITE_SHEET"',
    ],
}

for rel, syms in REQUIRED_SYMBOLS.items():
    p = ROOT / rel
    if not p.exists():
        FAILS.append(f"[MISSING FILE] {rel}")
        continue
    try:
        py_compile.compile(str(p), doraise=True)
    except py_compile.PyCompileError as exc:
        FAILS.append(f"[SYNTAX ERROR] {rel}: {exc}")
    txt = p.read_text(encoding="utf-8", errors="ignore")
    for s in syms:
        if s not in txt:
            FAILS.append(f"[MISSING SYMBOL] {rel} missing '{s}'")

if FAILS:
    print("AUDIT FAILED:")
    for item in FAILS:
        print(" -", item)
    sys.exit(1)

print("AUDIT PASSED: 0 contradictions, 0 duplicates, 0 syntax errors, all v2.4 cinematic & engine upgrades verified.")
