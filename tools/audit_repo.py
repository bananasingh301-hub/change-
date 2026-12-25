#!/usr/bin/env python3
"""Automated repository self-audit for bananasingh301-hub/change- (v3.0)."""
from pathlib import Path
import py_compile
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
FAILS: list[str] = []

FORBIDDEN_PATTERNS = [
    r"NEVER photorealistic",
    r"paper-textured editorial collage",
    r"Mixed-Media Kinetic Collage",
    r"install_fx_patches",
    r"Prop-For-Everything",
    r"sway_deg\s*=\s*1\.25",
    r"def\s+blink_times\s*\(",
    r'stype\s*==\s*["\']sheet4["\']',
    r"tourist_head:mouth",
    r"eval_sprite_sheet_actor",
    r"35-58s",
    r"runtime\s*>\s*58",
]

# Banned across Markdown docs/skills/agents to prevent v2.x drift and retired Format B regressions.
FORBIDDEN_PATTERNS_MD = [
    r"sound_design/",
    r"SPRITE_SHEET",
    r"slice-action-sheet",
    r"motion_tempo",
    r"qc_00_collar_grid",
    r"qc_01_heads_grid",
    r"qc_02_rig_mounts",
    r"Format B \(Mid-Form,\s*16:9",
    r"2–3\s+Format B",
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
    for pat in FORBIDDEN_PATTERNS:
        if re.search(pat, txt, re.IGNORECASE):
            FAILS.append(f"[CONTRADICTION/BLOAT] {f.relative_to(ROOT)}: matched '{pat}'")
    if f.suffix == ".md":
        for pat in FORBIDDEN_PATTERNS_MD:
            if re.search(pat, txt, re.IGNORECASE):
                FAILS.append(f"[DOC DRIFT/LEGACY] {f.relative_to(ROOT)}: matched '{pat}'")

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
    "tools/validate_format_c.py",
]
for rel in MUST_NOT_EXIST:
    if (ROOT / rel).exists():
        FAILS.append(f"[DUPLICATE/OBSOLETE REMAINS] {rel} should be deleted")

REQUIRED_DOCS_SYMBOLS = {
    "GEMINI.md": [
        "Mixed-Media Photorealistic DSLR",
        "Format B Mid-Form is retired",
        "qc_plates.png",
        "qc_cutouts.png",
        "speaking_windows",
        "split_screen",
        "smoke_wipe",
        "Science Rule",
        "PROVEN DEMAND: 1M+ OUTLIER",
        "Unbroken Clause-Welded Domino Chain",
        "Omni 1.2 Flash",
    ],
    "docs/FORMAT_C_SPEC.md": [
        "1920x1080",
        "hold_ceiling_s <= 4.5",
        "Max 3 uses per DSLR location",
        "Omni 1.2 Flash",
    ],
    "PIPELINE_WORKFLOW.md": [
        "focus_target",
        "split_screen",
        "speaking_windows",
        "qc_plates.png",
        "qc_cutouts.png",
        "validate_blueprint.py",
        "clause-welded",
    ],
    "README.md": [
        "qc_plates.png",
        "qc_cutouts.png",
        "validate_blueprint.py",
        "Format B (Mid-Form) is retired",
    ],
    ".agents/skills/designer/SKILL.md": [
        "GEMINI.md",
        "W2C",
        "W4",
        "Omni 1.2 Flash",
        "Format C",
    ],
    ".agents/skills/animator/SKILL.md": [
        "GEMINI.md",
        "hero_clip",
        "Omni 1.2 Flash",
        "--format C",
        "speaking_windows",
    ],
    ".agents/skills/script-writer/SKILL.md": [
        "Mixed-Media Photorealistic DSLR",
        "Contradiction / Emotion Hook",
        "Unbroken Clause-Welded Domino Chain",
        "topic-script-director",
        "5-Micro-Detail",
    ],
    ".agents/plugins/honey-badger-qa/agents/topic-script-director.md": [
        "UNIVERSAL_RECOGNITION_0_5S",
        "PRE_EXISTING_EMOTIONAL_HOOK",
        "UNBROKEN_CHAIN_AND_RETENTION_ARCHITECTURE",
        "FORMAT_SPECIFIC_BATCH_AND_OUTLIER_PROOF",
        "VERDICT: APPROVED",
    ],
    ".agents/skills/audio-designer/SKILL.md": [
        "Mixed-Media Photorealistic DSLR",
        "audio_library/",
        "smoke_wipe",
        "0.25–0.50s` internal kinetic sub-beats",
    ],
    ".agents/skills/topic-selector/SKILL.md": [
        "Mixed-Media Photorealistic DSLR",
        "Science Rule",
        ">= 5",
        "PROVEN DEMAND: 1M+ OUTLIER",
    ],
    ".agents/plugins/honey-badger-qa/agents/asset-qc-director.md": [
        "qc_plates.png",
        "qc_cutouts.png",
        "[CROP_BOT]",
        "detect_phone_screen_box",
    ],
    ".agents/plugins/honey-badger-qa/agents/visual-qa-director.md": [
        "speaking_windows",
        "split_screen",
        "wy >= 1.00",
        "camera_choreo_signature",
        "Omni 1.2 Flash",
    ],
}

for rel, syms in REQUIRED_DOCS_SYMBOLS.items():
    p = ROOT / rel
    if not p.exists():
        FAILS.append(f"[MISSING DOC] {rel}")
        continue
    txt = p.read_text(encoding="utf-8", errors="ignore")
    for s in syms:
        if s not in txt:
            FAILS.append(f"[DOC DRIFT] {rel} missing '{s}'")

REQUIRED_SYMBOLS = {
    ".agents/skills/topic-selector/scripts/youtube_research.py": [
        "all_time_animated_explainers_count",
        ">= 5 all-time animated explainers",
        "proven_demand_outlier",
        "evaluate_videos",
    ],
    ".agents/skills/animator/scripts/asset_qc.py": [
        "despill_magenta_rgba",
        "detect_cropped_bottom",
        "detect_phone_screen_box",
        "build_qc_sheets",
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
    ],
    ".agents/skills/animator/scripts/animlib.py": [
        "eval_z_perspective_path",
        "resolve_camera_keys",
        "iter_scene_panels",
        "smoke_wipe",
    ],
    ".agents/skills/animator/scripts/render.py": [
        "VideoClipReader",
        "_resolve_hero_clip_spec",
        "apply_subject_dof_blur",
        "composite_directional_shadow",
        "_resolve_lipsync_sprite",
        "_draw_bezel_fitted_phone_ui",
        "render_split_screen_frame",
        "_dispatch_post_fx",
        "_collect_sprite_roles",
        "resolve_camera_keys",
        "smoke_wipe",
    ],
    ".agents/skills/animator/scripts/validate_blueprint.py": [
        "MAX_FOCAL_PROPS_PER_SCENE",
        "FORMAT_C_MAX_PLATE_USES",
        "FORMAT_C_RICH_CEILING_S",
        "plate_motion_axis",
        "check_proportions_and_poses",
        "detect_cropped_bottom",
        "_has_lipsync_variants",
        "_validate_speaking_windows",
        "iter_scene_panels",
        "split_screen",
        "smoke_wipe",
    ],
    ".agents/skills/animator/scripts/qa_sheets.py": [
        "iter_scene_panels",
    ],
}

for rel, syms in REQUIRED_SYMBOLS.items():
    p = ROOT / rel
    if not p.exists():
        FAILS.append(f"[MISSING SCRIPT] {rel}")
        continue
    txt = p.read_text(encoding="utf-8", errors="ignore")
    for s in syms:
        if s not in txt:
            FAILS.append(f"[MISSING SYMBOL] {rel} missing '{s}'")

if FAILS:
    print(f"AUDIT FAILED ({len(FAILS)} issue(s)):")
    for item in FAILS:
        print(" -", item)
    sys.exit(1)

print("AUDIT PASSED: 0 contradictions, 0 duplicates, 0 syntax errors across all *.py files, all v3.0 Format A/C, baked-head, 2-sheet QC & doc invariants verified.")
