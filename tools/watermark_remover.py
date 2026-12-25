#!/usr/bin/env python3
"""
watermark_remover.py - Remove Gemini star watermarks and Flow/Veo 'AI' corner badges from
static plates, #FF00FF sprites, AND .mp4/.mov/.webm hero_clip video files.

Fixes:
  - Restricts detection to the bottom-right corner zone and adapts to medium-tone textured
    backgrounds (wood grain, colored pencil washes) so faint 4-pointed stars are reliably caught.
  - Uses clean dilated star-mask Telea inpainting on plates (eliminates reverse-alpha ghosting
    on bright warm-paper/colored-pencil plates).
  - Orientation-aware bottom-right 'AI' badge detector (merges 'A'+'I' glyphs via morphological close
    and scales size bounds to image resolution so grey/white corner badges are reliably inpainted).
  - Reliably overwrites corner watermarks on #FF00FF sprites with solid flat (255, 0, 255)
    without brittle score cutoffs.
  - Cleans .mp4/.mov/.webm/.mkv hero_clip video files frame-by-frame using a temporally stable
    bottom-right corner inpaint mask (zero flicker) and remuxes to H.264 yuv420p via ffmpeg.
"""

import argparse
import shutil
import subprocess
import tempfile
from pathlib import Path
import cv2
import numpy as np
from PIL import Image

SUPERELLIPSE_P = 0.615
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}
VIDEO_EXTS = {".mp4", ".mov", ".webm", ".mkv"}


def make_superstar_mask(
    shape: tuple[int, int],
    cx: float,
    cy: float,
    radius: float,
    p: float = SUPERELLIPSE_P,
    ss: int = 8,
) -> np.ndarray:
    h, w = shape
    ys = (np.arange(h * ss) + 0.5) / ss - 0.5
    xs = (np.arange(w * ss) + 0.5) / ss - 0.5
    dx = np.abs(xs[None, :] - cx) / radius
    dy = np.abs(ys[:, None] - cy) / radius
    inside = (dx ** p + dy ** p) <= 1.0
    return inside.reshape(h, ss, w, ss).mean(axis=(1, 3)).astype(np.float32)


def is_magenta_background(roi_rgb: np.ndarray) -> bool:
    border = np.concatenate(
        [roi_rgb[-16:, :].reshape(-1, 3), roi_rgb[:, -16:].reshape(-1, 3)], axis=0
    ).astype(np.int16)
    score = np.minimum(border[:, 0], border[:, 2]) - border[:, 1]
    return float(np.median(score)) > 140.0


def detect_watermark(
    roi_rgb: np.ndarray,
    radii: np.ndarray | None = None,
    prior_center: tuple[float, float] | None = None,
) -> tuple[float, float, float, float]:
    """Locate (cx, cy, radius, score) of the bright star in the bottom-right corner ROI."""
    gray = roi_rgb.mean(axis=2).astype(np.float32)
    rh, rw = roi_rgb.shape[:2]

    # Local median background suppresses dark ink lines AND adapts to textured wood, cream paper, and dark washes
    k_bg = min(65, max(15, (min(rh, rw) // 2) | 1))
    pad = k_bg // 2
    g_u8 = np.clip(gray, 0, 255).astype(np.uint8)
    g_pad = cv2.copyMakeBorder(g_u8, pad, pad, pad, pad, cv2.BORDER_REPLICATE)
    med = cv2.medianBlur(g_pad, k_bg)[pad:-pad, pad:-pad].astype(np.float32)
    bright_hp = np.maximum(0.0, gray - med)

    gx = cv2.Sobel(bright_hp, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(bright_hp, cv2.CV_32F, 0, 1, ksize=3)

    if radii is None:
        max_r = min(56, int(min(rh, rw) * 0.28))
        min_r = max(12, int(min(rh, rw) * 0.08))
        radii = np.linspace(min_r, max(min_r + 4, max_r), 16)

    px0, py0 = prior_center if prior_center is not None else (rw * 0.74, rh * 0.68)
    sigma = max(24.0, 0.28 * min(rh, rw))
    bright_bg = float(np.median(gray)) >= 180.0
    raw_thresh = 6.5 if bright_bg else 14.0
    ncc_thresh = 0.10 if bright_bg else 0.13

    best: tuple[float, float, float, float, float] | None = None
    best_raw: tuple[float, float, float, float] | None = None
    for r in radii:
        tmpl_size = int(np.ceil(r * 2.5))
        if tmpl_size % 2 == 1:
            tmpl_size += 1
        if tmpl_size >= min(rh, rw):
            continue
        half = tmpl_size / 2.0
        tmpl = make_superstar_mask((tmpl_size, tmpl_size), half, half, float(r), ss=4)
        tgx = cv2.Sobel(tmpl, cv2.CV_32F, 1, 0, ksize=3)
        tgy = cv2.Sobel(tmpl, cv2.CV_32F, 0, 1, ksize=3)
        norm = float(np.sqrt((tgx ** 2 + tgy ** 2).sum()))
        if norm == 0:
            continue
        raw_map = (
            cv2.matchTemplate(gx, tgx, cv2.TM_CCORR)
            + cv2.matchTemplate(gy, tgy, cv2.TM_CCORR)
        ) / norm
        ncc_map = 0.5 * (
            cv2.matchTemplate(gx, tgx, cv2.TM_CCOEFF_NORMED)
            + cv2.matchTemplate(gy, tgy, cv2.TM_CCOEFF_NORMED)
        )
        mh, mw = ncc_map.shape
        yy, xx = np.mgrid[0:mh, 0:mw]
        prior = np.exp(-(((xx + half - px0) ** 2 + (yy + half - py0) ** 2) / (2.0 * sigma * sigma))).astype(np.float32)
        weighted_ncc = ncc_map * (0.25 + 0.75 * prior)
        _, max_wncc, _, ncc_loc = cv2.minMaxLoc(weighted_ncc)
        raw_at_ncc = float(raw_map[ncc_loc[1], ncc_loc[0]])
        ncc_at_loc = float(ncc_map[ncc_loc[1], ncc_loc[0]])
        if raw_at_ncc > raw_thresh and ncc_at_loc >= ncc_thresh:
            if best is None or max_wncc > best[0]:
                best = (float(max_wncc), raw_at_ncc, ncc_loc[0] + half, ncc_loc[1] + half, float(r))
        _, max_raw, _, raw_loc = cv2.minMaxLoc(raw_map)
        if best_raw is None or max_raw > best_raw[0]:
            best_raw = (float(max_raw), raw_loc[0] + half, raw_loc[1] + half, float(r))

    if best is not None:
        return best[2], best[3], best[4], best[1]
    if best_raw is not None:
        return best_raw[1], best_raw[2], best_raw[3], min(best_raw[0], raw_thresh)
    return rw * 0.72, rh * 0.72, min(rh, rw) * 0.16, 0.0


def clean_magenta_corner(roi_rgb: np.ndarray, force: bool = False) -> tuple[np.ndarray, str]:
    """Detect any isolated non-magenta watermark blob in the bottom-right corner and fill #FF00FF."""
    roi_u8 = roi_rgb.astype(np.uint8).copy()
    rh, rw = roi_u8.shape[:2]
    r, g, b = roi_u8[..., 0].astype(np.int16), roi_u8[..., 1].astype(np.int16), roi_u8[..., 2].astype(np.int16)
    mag_score = np.minimum(r, b) - g
    bg_mag = float(np.median(mag_score))
    # Adaptive cutoff catches translucent white stars and grey 'AI' badges on compressed Flow magenta
    non_mag = (mag_score < min(230.0, bg_mag - 12.0)).astype(np.uint8)

    # Only clear components that do NOT touch the top or left edges of the corner ROI (so main sprite is safe)
    n_lbl, labels, stats, _ = cv2.connectedComponentsWithStats(non_mag, connectivity=8)
    cleared = 0
    for i in range(1, n_lbl):
        x, y, bw, bh, area = stats[i]
        touches_subject_edge = (x == 0) or (y == 0)
        if touches_subject_edge:
            continue
        # Ignore 1-2px edge JPEG compression slivers hugging the outer frame edge
        if (x + bw >= rw - 1 and bw <= 2) or (y + bh >= rh - 1 and bh <= 2):
            continue
        if area >= 12:
            x0, y0 = max(0, x - 4), max(0, y - 4)
            x1, y1 = min(rw, x + bw + 4), min(rh, y + bh + 4)
            roi_u8[y0:y1, x0:x1] = (255, 0, 255)
            cleared += 1

    if cleared > 0:
        return roi_u8, f"chroma-magenta cleared {cleared} corner blob(s)"

    # Even if a dense 3x3/4x4 sheet cell touches the ROI border (so connected-component clearing skipped it),
    # always run targeted star detection in the bottom-right corner so Gemini watermarks never leak onto sheet frames.
    cx, cy, radius, score = detect_watermark(roi_rgb)
    star_thresh = 14.0 if not force else 12.0
    if score > star_thresh:
        star_m = make_superstar_mask((rh, rw), cx, cy, radius * 1.15, ss=4)
        mask = cv2.dilate((star_m > 0.05).astype(np.uint8) * 255, np.ones((5, 5), np.uint8), iterations=1)
        mag_bg = (mask > 0) & (mag_score >= 120)
        fg_hit = (mask > 0) & (mag_score < 120)
        if fg_hit.any():
            roi_u8 = cv2.inpaint(roi_u8, (fg_hit.astype(np.uint8) * 255), 4, cv2.INPAINT_TELEA)
        if mag_bg.any():
            roi_u8[mag_bg] = (255, 0, 255)
        return roi_u8, f"chroma-magenta targeted cleanup (score={score:.1f})"

    return roi_u8, "chroma-magenta already clean"


def detect_ai_badge(corner_rgb: np.ndarray, full_min_dim: int = 1080) -> np.ndarray:
    """Detect isolated low-saturation grey/white 'AI' corner badge across portrait/landscape resolutions."""
    ch, cw = corner_rgb.shape[:2]
    rgb_f = corner_rgb.astype(np.float32)
    gray = rgb_f.mean(axis=2)
    chroma = rgb_f.max(axis=2) - rgb_f.min(axis=2)

    # Estimate background at 0.5x scale with a large median kernel so 'AI' badges never dominate the window
    small_h, small_w = max(8, ch // 2), max(8, cw // 2)
    g_small = cv2.resize(np.clip(gray, 0, 255).astype(np.uint8), (small_w, small_h), interpolation=cv2.INTER_AREA)
    k_bg = 65 if min(small_h, small_w) >= 48 else max(15, (min(small_h, small_w) | 1))
    pad = k_bg // 2
    g_pad = cv2.copyMakeBorder(g_small, pad, pad, pad, pad, cv2.BORDER_REPLICATE)
    med_small = cv2.medianBlur(g_pad, k_bg)[pad:-pad, pad:-pad]
    med = cv2.resize(med_small, (cw, ch), interpolation=cv2.INTER_LINEAR).astype(np.float32)

    # Translucent grey/white 'AI' pill or letter glyphs differ from local background while remaining low-saturation
    cand = ((np.abs(gray - med) >= 8.0) & (chroma <= 48.0)).astype(np.uint8) * 255
    cand = cv2.morphologyEx(cand, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))

    scale = max(0.35, full_min_dim / 1080.0)
    min_bw, max_bw = max(8, int(round(14 * scale))), int(round(145 * scale))
    min_bh, max_bh = max(6, int(round(10 * scale))), int(round(88 * scale))

    n_lbl, labels, stats, _ = cv2.connectedComponentsWithStats(cand, connectivity=8)
    badge_mask = np.zeros((ch, cw), dtype=np.uint8)
    for i in range(1, n_lbl):
        x, y, bw, bh, area = stats[i]
        # Skip large background art touching the inner (top/left) border of the corner ROI
        if x <= 0 or y <= 0:
            continue
        aspect = bw / max(bh, 1)
        if min_bw <= bw <= max_bw and min_bh <= bh <= max_bh and 0.8 <= aspect <= 3.8:
            if area >= 0.20 * bw * bh:
                badge_mask[labels == i] = 255
    return badge_mask


def clean_image(
    image_path: Path,
    out_path: Path,
    chroma_magenta: bool | None = None,
    radius_override: float | None = None,
    aggressive_corner: bool = False,
) -> None:
    im = Image.open(image_path)
    if im.mode not in ("RGB", "RGBA"):
        im = im.convert("RGBA" if "A" in im.getbands() else "RGB")
    arr = np.array(im)
    rgb = arr[:, :, :3].astype(np.float32)
    h, w, _ = rgb.shape

    # Orientation-aware bottom-right corner ROI
    is_portrait = h > w
    if is_portrait:
        roi_w = min(max(160, int(w * 0.28)), 340, w)
        roi_h = min(max(160, int(h * 0.18)), 340, h)
    else:
        roi_w = min(max(180, int(w * 0.20)), 360, w)
        roi_h = min(max(180, int(h * 0.24)), 360, h)
    x0, y0 = w - roi_w, h - roi_h
    roi = rgb[y0:h, x0:w]

    use_magenta = (
        chroma_magenta
        if chroma_magenta is not None
        else is_magenta_background(roi)
    )

    out_arr = arr.copy()
    if use_magenta:
        roi_clean, mode_tag = clean_magenta_corner(roi, force=bool(chroma_magenta))
        out_arr[y0:h, x0:w, :3] = roi_clean
        cx, cy, radius = roi_w * 0.75, roi_h * 0.75, 24.0
    else:
        min_dim = min(w, h)
        if radius_override is not None:
            radii = np.array([radius_override])
        else:
            min_r = 12.0
            max_r = max(min_r + 8.0, 0.055 * min_dim)
            radii = np.linspace(min_r, max_r, 20)
        prior_center = (0.76 * roi_w, 0.72 * roi_h) if is_portrait else (0.74 * roi_w, 0.68 * roi_h)
        cx, cy, radius, score = detect_watermark(roi, radii=radii, prior_center=prior_center)
        roi_luma = float(np.median(roi.mean(axis=2)))
        score_thresh = 7.5 if roi_luma >= 180.0 else 16.0
        tags = []
        star_inpainted = False
        if score > score_thresh or radius_override is not None:
            star_m = make_superstar_mask((roi_h, roi_w), cx, cy, radius * 1.45, ss=4)
            mask = (star_m > 0.05).astype(np.uint8) * 255
            mask = cv2.dilate(mask, np.ones((9, 9), np.uint8), iterations=1)
            roi_u8 = roi.astype(np.uint8)
            final_roi = cv2.inpaint(roi_u8, mask, 6, cv2.INPAINT_TELEA)
            # Post-clean verification loop: if residual star still scores >= 18.0, run a 2nd aggressive Telea pass
            cx2, cy2, r2, score2 = detect_watermark(final_roi.astype(np.float32), radii=radii, prior_center=prior_center)
            if score2 >= 18.0:
                star_m2 = make_superstar_mask((roi_h, roi_w), cx2, cy2, r2 * 1.55, ss=4)
                mask2 = cv2.dilate((star_m2 > 0.04).astype(np.uint8) * 255, np.ones((11, 11), np.uint8), iterations=1)
                final_roi = cv2.inpaint(final_roi, mask2, 7, cv2.INPAINT_TELEA)
                tags.append(f"star inpaint 2-pass score={score:.1f}->{score2:.1f}")
            else:
                tags.append(f"star inpaint score={score:.1f}")
            out_arr[y0:h, x0:w, :3] = final_roi
            star_inpainted = True
        else:
            tags.append(f"no star (score={score:.1f})")

        # Second pass: outermost bottom-right corner 'AI' badge detector
        bw_box = max(48, int(round(w * (0.16 if is_portrait else 0.12))))
        bh_box = max(48, int(round(h * (0.12 if is_portrait else 0.16))))
        bx0, by0 = max(0, w - bw_box), max(0, h - bh_box)
        corner_u8 = out_arr[by0:h, bx0:w, :3].astype(np.uint8)
        badge_mask = detect_ai_badge(corner_u8, full_min_dim=min_dim)
        if badge_mask.any():
            badge_mask = cv2.dilate(badge_mask, np.ones((7, 7), np.uint8), iterations=1)
            out_arr[by0:h, bx0:w, :3] = cv2.inpaint(corner_u8, badge_mask, 5, cv2.INPAINT_TELEA)
            tags.append("AI badge inpainted")

        if aggressive_corner:
            if not star_inpainted:
                fb_r = max(radius, 0.032 * min_dim)
                star_m = make_superstar_mask((roi_h, roi_w), cx, cy, fb_r * 1.20, ss=4)
                fb_mask = cv2.dilate((star_m > 0.05).astype(np.uint8) * 255, np.ones((9, 9), np.uint8), iterations=1)
                out_arr[y0:h, x0:w, :3] = cv2.inpaint(out_arr[y0:h, x0:w, :3].astype(np.uint8), fb_mask, 5, cv2.INPAINT_TELEA)
            c_u8 = out_arr[by0:h, bx0:w, :3].astype(np.uint8)
            c_gray = c_u8.mean(axis=2).astype(np.float32)
            c_med = cv2.medianBlur(np.clip(c_gray, 0, 255).astype(np.uint8), 15).astype(np.float32)
            agg_mask = (np.abs(c_gray - c_med) > 12.0).astype(np.uint8) * 255
            if not agg_mask.any():
                pad_px = max(24, int(round(0.035 * min_dim)))
                agg_mask[max(0, agg_mask.shape[0] - pad_px):, max(0, agg_mask.shape[1] - pad_px):] = 255
            agg_mask = cv2.dilate(agg_mask, np.ones((9, 9), np.uint8), iterations=1)
            out_arr[by0:h, bx0:w, :3] = cv2.inpaint(c_u8, agg_mask, 5, cv2.INPAINT_TELEA)
            tags.append("aggressive-corner telea")
        mode_tag = "plate " + ", ".join(tags)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_im = Image.fromarray(out_arr)
    if out_path.suffix.lower() in {".jpg", ".jpeg"} and out_im.mode == "RGBA":
        out_im = out_im.convert("RGB")
    out_im.save(out_path)
    print(f"Cleaned {image_path.name} -> {out_path} [{mode_tag}, cx={x0+cx:.1f}, cy={y0+cy:.1f}, R={radius:.1f}]")


def clean_video(
    video_path: Path,
    out_path: Path,
    aggressive_corner: bool = False,
) -> None:
    """Remove bottom-right Flow/Veo/Gemini corner badges from .mp4/.mov/.webm hero_clip videos."""
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise RuntimeError(f"Could not open video: {video_path}")

    fps = cap.get(cv2.CAP_PROP_FPS) or 24.0
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if w <= 0 or h <= 0:
        cap.release()
        raise RuntimeError(f"Invalid video dimensions ({w}x{h}) for: {video_path}")

    is_portrait = h > w
    min_dim = min(w, h)
    # Bottom-right corner ROI sized to cover Veo / Flow 'AI' pill and Gemini sparkle on 360p-1080p clips
    roi_w = min(max(96, int(round(w * (0.28 if is_portrait else 0.18)))), w)
    roi_h = min(max(64, int(round(h * (0.14 if is_portrait else 0.18)))), h)
    x0, y0 = w - roi_w, h - roi_h

    # Sample up to 5 evenly spaced frames to build a single temporally stable union mask (zero flicker)
    sample_indices = sorted({
        0,
        max(0, int(total_frames * 0.25)),
        max(0, int(total_frames * 0.50)),
        max(0, int(total_frames * 0.75)),
        max(0, total_frames - 1),
    }) if total_frames > 0 else [0]

    union_mask = np.zeros((roi_h, roi_w), dtype=np.uint8)
    tags: list[str] = []
    star_hits = 0
    badge_hits = 0

    for idx in sample_indices:
        if total_frames > 0:
            cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
        ok, frame_bgr = cap.read()
        if not ok or frame_bgr is None:
            continue
        roi_rgb = cv2.cvtColor(frame_bgr[y0:h, x0:w], cv2.COLOR_BGR2RGB)
        # 1. Detect bright 4-point Gemini star if present
        min_r = max(6.0, 0.014 * min_dim)
        max_r = max(min_r + 6.0, 0.055 * min_dim)
        radii = np.linspace(min_r, max_r, 12)
        cx, cy, radius, score = detect_watermark(roi_rgb.astype(np.float32), radii=radii)
        if score > 14.0:
            star_m = make_superstar_mask((roi_h, roi_w), cx, cy, radius * 1.45, ss=4)
            s_mask = cv2.dilate((star_m > 0.05).astype(np.uint8) * 255, np.ones((7, 7), np.uint8), iterations=1)
            union_mask = cv2.bitwise_or(union_mask, s_mask)
            star_hits += 1
        # 2. Detect low-saturation 'Veo' / Flow 'AI' corner badge
        b_mask = detect_ai_badge(roi_rgb, full_min_dim=min_dim)
        if b_mask.any():
            b_mask = cv2.dilate(b_mask, np.ones((7, 7), np.uint8), iterations=1)
            union_mask = cv2.bitwise_or(union_mask, b_mask)
            badge_hits += 1

    # Always cover the standard Veo/Flow bottom-right watermark footprint on AI hero_clips
    # when requested via --aggressive-corner OR when detection found nothing (prevents faint Veo text leaks)
    if aggressive_corner or not union_mask.any():
        pad_w = max(44, int(round(w * (0.20 if is_portrait else 0.13))))
        pad_h = max(24, int(round(h * (0.075 if is_portrait else 0.095))))
        pad_w = min(pad_w, roi_w)
        pad_h = min(pad_h, roi_h)
        union_mask[roi_h - pad_h:roi_h, roi_w - pad_w:roi_w] = 255
        tags.append(f"corner-box({pad_w}x{pad_h})")
    else:
        union_mask = cv2.dilate(union_mask, np.ones((5, 5), np.uint8), iterations=1)
        if star_hits:
            tags.append(f"star({star_hits})")
        if badge_hits:
            tags.append(f"badge({badge_hits})")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    in_place = out_path.resolve() == video_path.resolve()

    with tempfile.TemporaryDirectory() as tmpdir:
        raw_tmp = Path(tmpdir) / "cleaned_raw.mp4"
        final_tmp = Path(tmpdir) / f"final{out_path.suffix or '.mp4'}"

        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        writer = cv2.VideoWriter(str(raw_tmp), fourcc, fps, (w, h))
        if not writer.isOpened():
            cap.release()
            raise RuntimeError(f"Could not open VideoWriter for: {raw_tmp}")

        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
        written = 0
        while True:
            ok, frame_bgr = cap.read()
            if not ok or frame_bgr is None:
                break
            roi_bgr = frame_bgr[y0:h, x0:w]
            frame_bgr[y0:h, x0:w] = cv2.inpaint(roi_bgr, union_mask, 5, cv2.INPAINT_TELEA)
            writer.write(frame_bgr)
            written += 1

        writer.release()
        cap.release()

        if written == 0:
            raise RuntimeError(f"Zero frames decoded from video: {video_path}")

        ffmpeg_bin = shutil.which("ffmpeg")
        if ffmpeg_bin:
            cmd = [
                ffmpeg_bin, "-y", "-v", "error",
                "-i", str(raw_tmp),
                "-i", str(video_path),
                "-map", "0:v:0",
                "-map", "1:a?",
                "-c:v", "libx264",
                "-pix_fmt", "yuv420p",
                "-crf", "18",
                "-preset", "fast",
                "-c:a", "copy",
                "-movflags", "+faststart",
                str(final_tmp),
            ]
            res = subprocess.run(cmd, capture_output=True, text=True)
            if res.returncode == 0 and final_tmp.exists():
                shutil.move(str(final_tmp), str(out_path))
                tags.append("h264-remux")
            else:
                shutil.move(str(raw_tmp), str(out_path))
                tags.append("mp4v-fallback")
        else:
            shutil.move(str(raw_tmp), str(out_path))
            tags.append("mp4v-no-ffmpeg")

    mode_str = ", ".join(tags)
    suffix_note = " (in-place)" if in_place else ""
    print(f"Cleaned video {video_path.name} -> {out_path}{suffix_note} [{written} frames, {w}x{h}, {mode_str}]")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Remove Gemini watermark and Flow/Veo AI badge from plates, #FF00FF chroma-key sprites, and .mp4 hero_clip videos."
    )
    parser.add_argument("target", type=Path, help="Input image/video file or directory")
    parser.add_argument("--out", type=Path, default=None, help="Output file or directory")
    parser.add_argument("--in-place", action="store_true", help="Overwrite input files")
    parser.add_argument("--chroma-magenta", action="store_true", help="Force solid flat #FF00FF corner fill (images only)")
    parser.add_argument("--radius", type=float, default=None, help="Override star radius (images only)")
    parser.add_argument("--aggressive-corner", action="store_true", help="Fallback bottom-right corner Telea inpaint pass for flagged plates and videos")
    args = parser.parse_args()

    target: Path = args.target
    chroma_flag: bool | None = True if args.chroma_magenta else None

    if target.is_file():
        if args.in_place:
            out_path = target
        elif args.out is not None:
            out_path = args.out / target.name if args.out.is_dir() else args.out
        else:
            out_path = target.with_name(f"{target.stem}_clean{target.suffix}")
        ext = target.suffix.lower()
        if ext in VIDEO_EXTS:
            clean_video(target, out_path, aggressive_corner=args.aggressive_corner)
        elif ext in IMAGE_EXTS:
            clean_image(
                target,
                out_path,
                chroma_magenta=chroma_flag,
                radius_override=args.radius,
                aggressive_corner=args.aggressive_corner,
            )
        else:
            raise ValueError(f"Unsupported file extension: {target.suffix}")
    elif target.is_dir():
        supported_exts = IMAGE_EXTS | VIDEO_EXTS
        files = sorted(
            f for f in target.rglob("*")
            if f.is_file() and f.suffix.lower() in supported_exts and not f.stem.endswith("_clean")
        )
        for f in files:
            rel = f.relative_to(target)
            if args.in_place:
                out_path = f
            elif args.out is not None:
                out_path = args.out / rel
            else:
                out_path = f.with_name(f"{f.stem}_clean{f.suffix}")
            if f.suffix.lower() in VIDEO_EXTS:
                clean_video(f, out_path, aggressive_corner=args.aggressive_corner)
            else:
                clean_image(
                    f,
                    out_path,
                    chroma_magenta=chroma_flag,
                    radius_override=args.radius,
                    aggressive_corner=args.aggressive_corner,
                )
    else:
        raise FileNotFoundError(f"Target not found: {target}")


if __name__ == "__main__":
    main()
