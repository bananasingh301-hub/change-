#!/usr/bin/env python3
"""Automated repository self-audit for bananasingh301-hub/change-."""
from pathlib import Path
import py_compile
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
FAILS: list[str] = []

FORBIDDEN_PATTERNS_ALL = [
    r"NEVER photorealistic",
    r"paper-textured editorial collage",
    r"Mixed-Media Kinetic Collage",
    r"install_fx_patches",
    r"Prop-For-Everything",
    r"sway_deg\s*=\s*1\.25",
    r"neck_pad_frac.*=\s*0\.095",
    r"_apply_visible_eyelid_blink",
    r"def\s+blink_times\s*\(",
    r'stype\s*==\s*["\']sheet4["\']',
    r"tourist_head:mouth",
]

# sound_design/ is banned in all Markdown docs/skills; mix_audio.py & index_library.py keep the legacy shim until audio_library/manifest.json is migrated.
FORBIDDEN_PATTERNS_MD = [
    r"sound_design/",
]

scan_files = (
    list(ROOT.rglob("*.md"))
    + list(ROOT.rglob("*.py"))
    + list((ROOT / ".agents").rglob("*.json"))
)
for f in scan_files:
    if f.name == "audit_repo.py" or ".git" in f.parts:
        continue
    txt = f.read_text(encoding="utf-8", errors="ignore")
    for pat in FORBIDDEN_PATTERNS_ALL:
        if re.search(pat, txt, re.IGNORECASE):
            FAILS.append(f"[CONTRADICTION/BLOAT] {f.relative_to(ROOT)}: matched '{pat}'")
    if f.suffix == ".md":
        for pat in FORBIDDEN_PATTERNS_MD:
            if re.search(pat, txt, re.IGNORECASE):
                FAILS.append(f"[LEGACY PATH IN DOC] {f.relative_to(ROOT)}: matched '{pat}'")

# Hardcoded topic examples belong strictly in GEMINI.md (illustrative patterns only), never in stage skills or QA agents.
FORBIDDEN_TOPIC_EXAMPLE_FILES = [
    ".agents/skills/topic-selector/SKILL.md",
    ".agents/skills/script-writer/SKILL.md",
    ".agents/plugins/honey-badger-qa/agents/topic-script-director.md",
]
FORBIDDEN_TOPIC_EXAMPLE_PATTERNS = [
    r"\blaptops\b",
    r"studying/homework",
    r"\bhuman evolution\b",
    r"girls/boys",
    r"\bsnakes\b",
    r"Kim Jong Un",
    r"trees grow tall",
]
for rel in FORBIDDEN_TOPIC_EXAMPLE_FILES:
    p = ROOT / rel
    if p.exists():
        txt = p.read_text(encoding="utf-8", errors="ignore")
        for pat in FORBIDDEN_TOPIC_EXAMPLE_PATTERNS:
            if re.search(pat, txt, re.IGNORECASE):
                FAILS.append(f"[HARDCODED TOPIC EXAMPLE OUTSIDE GEMINI.MD] {rel}: matched '{pat}'")

# Syntax-check EVERY Python file in the repository (eliminates blind spots)
for pyf in sorted(ROOT.rglob("*.py")):
    if ".git" in pyf.parts:
        continue
    try:
        py_compile.compile(str(pyf), doraise=True)
    except py_compile.PyCompileError as exc:
        FAILS.append(f"[SYNTAX ERROR] {pyf.relative_to(ROOT)}: {exc}")

SMOKE_CLIS = [
    ".agents/skills/animator/scripts/asset_qc.py",
    ".agents/skills/animator/scripts/validate_blueprint.py",
    ".agents/skills/animator/scripts/render.py",
    ".agents/skills/animator/scripts/spatial_engine.py",
    ".agents/skills/animator/scripts/build_subtitles.py",
    ".agents/skills/animator/scripts/qa_sheets.py",
    ".agents/skills/animator/scripts/animlib.py",
    ".agents/skills/animator/scripts/chroma.py",
    ".agents/skills/audio-designer/scripts/index_library.py",
    ".agents/skills/audio-designer/scripts/mix_audio.py",
    ".agents/skills/topic-selector/scripts/youtube_research.py",
    "tools/merge_vo.py",
    "tools/run_whisper.py",
    "tools/watermark_remover.py",
]
for rel in SMOKE_CLIS:
    p = ROOT / rel
    if p.exists():
        res = subprocess.run([sys.executable, str(p), "--help"], capture_output=True, text=True)
        if res.returncode != 0:
            lines = (res.stderr or res.stdout).strip().splitlines()
            FAILS.append(f"[IMPORT/CLI FAIL] {rel}: {lines[-1] if lines else f'exit {res.returncode}'}")

MUST_NOT_EXIST = [
    "ANTIGRAVITY_RUNNER.md",
    ".agents/skills/animator/scripts/fx_and_lint_patches.py",
    "honey_badger_brand/style_lock.md",
    "honey_badger_brand/animation_pipeline.md",
    "honey_badger_brand/SCENE_DIRECTOR_CHECKLIST.md",
]
for rel in MUST_NOT_EXIST:
    if (ROOT / rel).exists():
        FAILS.append(f"[DUPLICATE/OBSOLETE REMAINS] {rel} should be deleted")

REQUIRED_DOCS_SYMBOLS = {
    "GEMINI.md": ["Mixed-Media Photorealistic DSLR", "head_w / shoulder_w", "compute_welded_collar_px", "speaking_windows", "split_screen", "smoke_wipe", "Science Rule", "PROVEN DEMAND: 1M+ OUTLIER", "Unbroken Clause-Welded Domino Chain"],
    "PIPELINE_WORKFLOW.md": ["focus_target", "split_screen", "speaking_windows", "eyes_closed_blink", "qc_00_collar_grid.png", "clause-welded"],
    ".agents/skills/script-writer/SKILL.md": ["Mixed-Media Photorealistic DSLR", "Contradiction / Emotion Hook", "Unbroken Clause-Welded Domino Chain", "topic-script-director", "5-Micro-Detail"],
    ".agents/plugins/honey-badger-qa/agents/topic-script-director.md": ["UNIVERSAL_RECOGNITION_0_5S", "PRE_EXISTING_EMOTIONAL_HOOK", "UNBROKEN_CHAIN_AND_SUSPENSE", "BATCH_DIVERSITY_AND_PROVEN_DEMAND", "VERDICT: APPROVED"],
    ".agents/skills/audio-designer/SKILL.md": ["Mixed-Media Photorealistic DSLR", "audio_library/", "smoke_wipe", "0.25–0.50s internal kinetic sub-beats"],
    ".agents/skills/topic-selector/SKILL.md": ["Mixed-Media Photorealistic DSLR", "Science Rule", ">= 5", "PROVEN DEMAND: 1M+ OUTLIER"],
    ".agents/plugins/honey-badger-qa/agents/asset-qc-director.md": ["eyes_closed_blink", "CROPPED: PIN wy>=1.0", "detect_phone_screen_box"],
    ".agents/plugins/honey-badger-qa/agents/visual-qa-director.md": ["speaking_windows", "split_screen", "wy >= 1.00", "camera_choreo_signature"],
}
for rel, syms in REQUIRED_DOCS_SYMBOLS.items():
    p = ROOT / rel
    if not p.exists():
        FAILS.append(f"[MISSING DOC] {rel}")
        continue
    txt = p.read_text(encoding="utf-8", errors="ignore")
    norm_txt = re.sub(r"[`*_]", "", txt)
    for s in syms:
        if s not in txt and s not in norm_txt:
            FAILS.append(f"[DOC DRIFT] {rel} missing '{s}'")

REQUIRED_SYMBOLS = {
    ".agents/skills/topic-selector/scripts/youtube_research.py": [
        "all_time_animated_explainers_count",
        ">= 5 all-time animated explainers",
        "proven_demand_outlier",
        "evaluate_videos",
    ],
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
        "_GRID_CACHE",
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
        "discover_head_siblings",
        "iter_scene_panels",
        "smoke_wipe",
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
        "_dispatch_post_fx",
        "_collect_sprite_roles",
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
        "_validate_speaking_windows",
        "iter_scene_panels",
        "split_screen",
        "smoke_wipe",
        "SPRITE_SHEET",
    ],
    ".agents/skills/animator/scripts/qa_sheets.py": [
        "iter_scene_panels",
        '"SPRITE_SHEET"',
    ],
}

for rel, syms in REQUIRED_SYMBOLS.items():
    p = ROOT / rel
    if not p.exists():
        FAILS.append(f"[MISSING FILE] {rel}")
        continue
    txt = p.read_text(encoding="utf-8", errors="ignore")
    for s in syms:
        if s not in txt:
            FAILS.append(f"[MISSING SYMBOL] {rel} missing '{s}'")

if FAILS:
    print("AUDIT FAILED:")
    for item in FAILS:
        print(" -", item)
    sys.exit(1)

print("AUDIT PASSED: 0 contradictions, 0 duplicates, 0 syntax errors across all *.py files, all v2.6 engine, hybrid-script & doc invariants verified.")
