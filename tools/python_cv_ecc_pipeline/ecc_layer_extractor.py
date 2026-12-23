#!/usr/bin/env python3
"""Standalone OpenCV ECC Affine + CIE-LAB 2D Overlay Extraction & Alpha QA Tool.

Extracts a clean, transparent overlay layer (e.g., eyewear, clothing, props) from a
painted/rendered image over a known RGBA base sprite using:
  1. Masked coarse-to-fine OpenCV ECC Affine registration (ignoring the target ROI)
  2. CIE-LAB mean/std color calibration on invariant reference pixels
  3. Local-minimum LAB Delta-E differencing (absorbs 1-3 px linework jitter)
  4. White outer background + closed background pocket removal
  5. Soft ROI connected-component filtering (no hard rectangular cuts)
  6. Semi-transparent edge color decontamination (unpremultiply)
  7. Automated dark-background halo QA inspection
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from typing import Optional, Tuple

import cv2
import numpy as np
from PIL import Image
from scipy import ndimage

ROI = Tuple[int, int, int, int]  # (x0, y0, x1, y1)


@dataclass
class QAMetrics:
    ecc_correlation: float
    extracted_pixels: int
    semi_transparent_pixels: int
    bright_halo_pixels: int
    bright_halo_ratio: float


@dataclass
class ExtractionResult:
    layer_rgba: np.ndarray
    aligned_rgb: np.ndarray
    warp_matrix: np.ndarray
    qa: QAMetrics


def rgba_on_white(rgba: np.ndarray) -> np.ndarray:
    """Composite an RGBA uint8 image onto solid white."""
    alpha = rgba[:, :, 3:4].astype(np.float32) / 255.0
    rgb = rgba[:, :, :3].astype(np.float32) * alpha + 255.0 * (1.0 - alpha)
    return np.clip(rgb, 0, 255).astype(np.uint8)


def remove_white_background(rgb: np.ndarray, ref_alpha: np.ndarray, tol: int = 10) -> np.ndarray:
    """Remove border-connected white background and enclosed pockets outside ref_alpha."""
    r = rgb[:, :, 0].astype(np.int16)
    g = rgb[:, :, 1].astype(np.int16)
    b = rgb[:, :, 2].astype(np.int16)
    chroma = np.maximum(np.maximum(r, g), b) - np.minimum(np.minimum(r, g), b)
    lum = (r + g + b) / 3.0

    is_bg = (r >= 255 - tol) & (g >= 255 - tol) & (b >= 255 - tol) & (chroma <= 10)
    labeled, _ = ndimage.label(is_bg)
    border_labels = set(
        np.unique(np.concatenate([labeled[0, :], labeled[-1, :], labeled[:, 0], labeled[:, -1]]))
    )
    border_labels.discard(0)
    bg_mask = np.isin(labeled, list(border_labels))

    # Enclosed white background pockets (e.g., gaps between limbs or tail)
    strict_white = (r >= 244) & (g >= 244) & (b >= 244) & (chroma <= 12)
    lbl2, n2 = ndimage.label(strict_white)
    for cid in range(1, n2 + 1):
        comp = lbl2 == cid
        if int(comp.sum()) < 25:
            continue
        outside_ratio = float((comp & (ref_alpha < 20)).sum()) / float(comp.sum())
        if outside_ratio > 0.72:
            bg_mask |= comp

    fg_alpha = np.where(bg_mask, 0, 255).astype(np.uint8)
    bg_dil = cv2.dilate(bg_mask.astype(np.uint8), np.ones((3, 3), np.uint8), iterations=1) > 0
    edge = (~bg_mask) & bg_dil & (lum > 255 - tol - 20) & (chroma <= 24)
    soft_a = np.clip((255.0 - lum) / float(tol + 20) * 255.0, 0, 255).astype(np.uint8)
    return np.where(edge, soft_a, fg_alpha)


def align_ecc_affine(
    raw_rgb: np.ndarray,
    ref_rgba: np.ndarray,
    exclude_roi: Optional[ROI] = None,
) -> Tuple[np.ndarray, float, np.ndarray]:
    """Coarse-to-fine masked OpenCV ECC Affine alignment onto ref_rgba."""
    ref_white = rgba_on_white(ref_rgba)
    gray_ref = cv2.cvtColor(ref_white, cv2.COLOR_RGB2GRAY)
    gray_raw = cv2.cvtColor(raw_rgb, cv2.COLOR_RGB2GRAY)
    h, w = gray_ref.shape

    silhouette_dil = cv2.dilate(
        (ref_rgba[:, :, 3] > 20).astype(np.uint8) * 255, np.ones((25, 25), np.uint8)
    )
    align_mask = silhouette_dil.copy()
    if exclude_roi is not None:
        rx0, ry0, rx1, ry1 = exclude_roi
        align_mask[ry0:ry1, rx0:rx1] = 0
        if int((align_mask > 0).sum()) < 4000:
            align_mask = silhouette_dil.copy()

    # Stage 0: Coarse translation estimate via phase correlation on inverted silhouette
    ref_inv = (255.0 - gray_ref.astype(np.float32)) * (align_mask > 0)
    raw_inv = (255.0 - gray_raw.astype(np.float32)) * (align_mask > 0)
    (sx, sy), resp = cv2.phaseCorrelate(raw_inv, ref_inv)
    if abs(sx) > 65 or abs(sy) > 65 or resp < 0.05:
        sx, sy = 0.0, 0.0

    # Stage 1: Half-resolution Euclidean ECC
    warp = np.array([[1.0, 0.0, -sx * 0.5], [0.0, 1.0, -sy * 0.5]], dtype=np.float32)
    g_ref_s = cv2.resize(gray_ref, (w // 2, h // 2), interpolation=cv2.INTER_AREA)
    g_raw_s = cv2.resize(gray_raw, (w // 2, h // 2), interpolation=cv2.INTER_AREA)
    m_s = cv2.resize(align_mask, (w // 2, h // 2), interpolation=cv2.INTER_NEAREST)
    crit1 = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 300, 1e-4)
    try:
        _, warp = cv2.findTransformECC(g_ref_s, g_raw_s, warp, cv2.MOTION_EUCLIDEAN, crit1, m_s, 5)
    except cv2.error:
        warp = np.array([[1.0, 0.0, -sx * 0.5], [0.0, 1.0, -sy * 0.5]], dtype=np.float32)

    warp[0, 2] *= 2.0
    warp[1, 2] *= 2.0

    # Stage 2: Full-resolution Affine ECC
    crit2 = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 500, 1e-5)
    cc = 0.0
    try:
        cc, warp = cv2.findTransformECC(gray_ref, gray_raw, warp, cv2.MOTION_AFFINE, crit2, align_mask, 5)
    except cv2.error:
        try:
            cc, warp = cv2.findTransformECC(
                gray_ref, gray_raw, warp, cv2.MOTION_EUCLIDEAN, crit2, align_mask, 5
            )
        except cv2.error:
            cc = 0.0

    # Guard against runaway scale divergence
    scale_x = float(np.hypot(warp[0, 0], warp[1, 0]))
    scale_y = float(np.hypot(warp[0, 1], warp[1, 1]))
    if not (0.78 <= scale_x <= 1.28 and 0.78 <= scale_y <= 1.28):
        warp = np.array([[1.0, 0.0, -sx], [0.0, 1.0, -sy]], dtype=np.float32)

    aligned = cv2.warpAffine(
        raw_rgb,
        warp,
        (w, h),
        flags=cv2.INTER_LANCZOS4 + cv2.WARP_INVERSE_MAP,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=(255, 255, 255),
    )
    return aligned, float(cc), warp


def calibrate_lab_to_reference(
    aligned_rgb: np.ndarray,
    ref_rgba: np.ndarray,
    stable_mask: np.ndarray,
) -> np.ndarray:
    """Match CIE-LAB mean/std on invariant pixels to neutralize global color drift."""
    lab_raw = cv2.cvtColor(aligned_rgb, cv2.COLOR_RGB2LAB).astype(np.float32)
    lab_ref = cv2.cvtColor(rgba_on_white(ref_rgba), cv2.COLOR_RGB2LAB).astype(np.float32)
    if int(stable_mask.sum()) < 250:
        return lab_raw

    calibrated = lab_raw.copy()
    for ch in range(3):
        mean_ref = float(lab_ref[:, :, ch][stable_mask].mean())
        std_ref = float(lab_ref[:, :, ch][stable_mask].std())
        mean_raw = float(lab_raw[:, :, ch][stable_mask].mean())
        std_raw = float(lab_raw[:, :, ch][stable_mask].std())
        if std_raw > 1.5:
            ratio = float(np.clip(std_ref / std_raw, 0.80, 1.25))
            calibrated[:, :, ch] = (lab_raw[:, :, ch] - mean_raw) * ratio + mean_ref
    return np.clip(calibrated, 0, 255)


def decontaminate_white_edge(rgb: np.ndarray, alpha: np.ndarray) -> np.ndarray:
    """Unpremultiply semi-transparent border pixels to eliminate white matte halos."""
    out = rgb.astype(np.float32).copy()
    a = alpha.astype(np.float32) / 255.0
    semi = (alpha > 8) & (alpha < 245)
    if not np.any(semi):
        return rgb
    a_safe = np.maximum(a[semi], 0.22)[:, None]
    unprem = (out[semi] - (1.0 - a[semi][:, None]) * 255.0) / a_safe
    out[semi] = np.clip(unprem, 0, 255)
    return out.astype(np.uint8)


def inspect_dark_bg_alpha(
    layer_rgba: np.ndarray,
    dark_bg: Tuple[int, int, int] = (24, 32, 44),
) -> Tuple[np.ndarray, int, int, float]:
    """Composite extracted layer over dark slate and quantify white-fringe halo pixels."""
    a = layer_rgba[:, :, 3]
    rgb = layer_rgba[:, :, :3].astype(np.float32)
    af = a[:, :, None].astype(np.float32) / 255.0
    bg = np.array(dark_bg, dtype=np.float32)[None, None, :]
    preview = np.clip(rgb * af + bg * (1.0 - af), 0, 255).astype(np.uint8)

    semi = (a > 12) & (a < 230)
    semi_count = int(semi.sum())
    if semi_count == 0:
        return preview, 0, 0, 0.0

    lum = rgb.mean(axis=2)
    chroma = rgb.max(axis=2) - rgb.min(axis=2)
    halo = semi & (lum > 228.0) & (chroma < 22.0)
    halo_count = int(halo.sum())
    return preview, semi_count, halo_count, float(halo_count) / float(semi_count)


def extract_overlay_layer(
    raw_rgb: np.ndarray,
    ref_rgba: np.ndarray,
    roi: ROI,
    delta_e_low: float = 18.0,
    delta_e_high: float = 32.0,
    shift_radius: int = 2,
    overhang_px: int = 32,
    min_area: int = 40,
    close_holes: bool = True,
) -> ExtractionResult:
    """Full end-to-end overlay layer extraction from a dressed RGB image and base RGBA."""
    h, w = ref_rgba.shape[:2]
    if raw_rgb.shape[:2] != (h, w):
        raw_rgb = cv2.resize(raw_rgb, (w, h), interpolation=cv2.INTER_LANCZOS4)

    aligned_rgb, cc, warp = align_ecc_affine(raw_rgb, ref_rgba, exclude_roi=roi)
    ref_a = ref_rgba[:, :, 3]
    fg_alpha = remove_white_background(aligned_rgb, ref_a, tol=10)

    rx0, ry0, rx1, ry1 = roi
    roi_mask = np.zeros((h, w), dtype=bool)
    roi_mask[ry0:ry1, rx0:rx1] = True

    stable_mask = (ref_a > 200) & (~roi_mask) & (fg_alpha > 200)
    lab_raw = calibrate_lab_to_reference(aligned_rgb, ref_rgba, stable_mask)
    lab_ref = cv2.cvtColor(rgba_on_white(ref_rgba), cv2.COLOR_RGB2LAB).astype(np.float32)

    # Local-minimum LAB Delta-E suppresses 1-3 px outline jitter
    min_de = np.linalg.norm(lab_raw - lab_ref, axis=2)
    if shift_radius > 0:
        for dy in (-shift_radius, 0, shift_radius):
            for dx in (-shift_radius, 0, shift_radius):
                if dx == 0 and dy == 0:
                    continue
                shifted_ref = np.roll(np.roll(lab_ref, dy, axis=0), dx, axis=1)
                shifted_a = np.roll(np.roll(ref_a, dy, axis=0), dx, axis=1)
                dist = np.linalg.norm(lab_raw - shifted_ref, axis=2)
                dist = np.where(shifted_a > 24, dist, 999.0)
                min_de = np.minimum(min_de, dist)

    ref_dil = cv2.dilate((ref_a > 20).astype(np.uint8), np.ones((overhang_px, overhang_px), np.uint8)) > 0
    outside_ref = (ref_a < 24) & (fg_alpha > 20) & ref_dil
    inside_ref = (ref_a >= 24) & (fg_alpha > 20)

    prob = np.zeros((h, w), dtype=np.float32)
    prob[outside_ref] = fg_alpha[outside_ref] / 255.0
    in_score = np.clip((min_de - delta_e_low) / max(delta_e_high - delta_e_low, 1.0), 0.0, 1.0)
    prob[inside_ref] = np.minimum(fg_alpha[inside_ref] / 255.0, in_score[inside_ref])

    # Soft ROI padding prevents razor-sharp rectangular clipping
    pad_roi = np.zeros((h, w), dtype=bool)
    pad_roi[max(0, ry0 - 24) : min(h, ry1 + 24), max(0, rx0 - 24) : min(w, rx1 + 24)] = True
    binary = (prob > 0.35) & pad_roi

    if close_holes:
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        binary = cv2.morphologyEx(binary.astype(np.uint8), cv2.MORPH_CLOSE, kernel) > 0
        filled = ndimage.binary_fill_holes(binary)
        binary = binary | (filled & (~binary) & (fg_alpha > 180))

    labeled, num = ndimage.label(binary)
    keep = np.zeros((h, w), dtype=bool)
    for cid in range(1, num + 1):
        comp = labeled == cid
        area = int(comp.sum())
        if area < min_area:
            continue
        in_core_ratio = float((comp & roi_mask).sum()) / float(area)
        if in_core_ratio < 0.45:
            continue
        keep |= comp

    keep_dil = cv2.dilate(keep.astype(np.uint8), np.ones((3, 3), np.uint8), iterations=1) > 0
    alpha_f = np.where(keep, np.maximum(prob, 0.85), np.where(keep_dil, prob * 0.75, 0.0))
    alpha_f = cv2.GaussianBlur(alpha_f, (3, 3), 0.45)
    alpha_u8 = np.clip(alpha_f * 255.0, 0, 255).astype(np.uint8)
    alpha_u8 = np.minimum(alpha_u8, fg_alpha)
    alpha_u8[alpha_u8 < 12] = 0

    clean_rgb = decontaminate_white_edge(aligned_rgb, alpha_u8)
    layer = np.zeros((h, w, 4), dtype=np.uint8)
    layer[:, :, :3] = clean_rgb
    layer[:, :, 3] = alpha_u8

    _, semi_cnt, halo_cnt, halo_ratio = inspect_dark_bg_alpha(layer)
    qa = QAMetrics(
        ecc_correlation=cc,
        extracted_pixels=int((alpha_u8 > 24).sum()),
        semi_transparent_pixels=semi_cnt,
        bright_halo_pixels=halo_cnt,
        bright_halo_ratio=halo_ratio,
    )
    return ExtractionResult(layer_rgba=layer, aligned_rgb=aligned_rgb, warp_matrix=warp, qa=qa)


def _parse_roi(value: str) -> ROI:
    parts = [int(v.strip()) for v in value.split(",")]
    if len(parts) != 4:
        raise argparse.ArgumentTypeError("ROI must be formatted as x0,y0,x1,y1")
    return parts[0], parts[1], parts[2], parts[3]


def main() -> int:
    parser = argparse.ArgumentParser(description="Extract transparent overlay layers with OpenCV ECC + CIE-LAB.")
    parser.add_argument("--base", required=True, help="Path to transparent base sprite (RGBA PNG/WebP).")
    parser.add_argument("--dressed", required=True, help="Path to dressed sprite on white background (RGB).")
    parser.add_argument("--roi", required=True, type=_parse_roi, help="Target accessory ROI: x0,y0,x1,y1")
    parser.add_argument("--out", required=True, help="Output RGBA layer path (.png or .webp).")
    parser.add_argument("--qa-out", default=None, help="Optional dark-background QA preview output path.")
    parser.add_argument("--shift-radius", type=int, default=2, help="Local-min LAB Delta-E radius (1-3).")
    args = parser.parse_args()

    ref_rgba = np.array(Image.open(args.base).convert("RGBA"))
    raw_rgb = np.array(Image.open(args.dressed).convert("RGB"))

    res = extract_overlay_layer(raw_rgb, ref_rgba, roi=args.roi, shift_radius=args.shift_radius)
    Image.fromarray(res.layer_rgba).save(args.out)

    if args.qa_out:
        preview, _, _, _ = inspect_dark_bg_alpha(res.layer_rgba)
        Image.fromarray(preview).save(args.qa_out)

    print(
        f"ECC={res.qa.ecc_correlation:.4f} "
        f"pixels={res.qa.extracted_pixels} "
        f"semi={res.qa.semi_transparent_pixels} "
        f"halo={res.qa.bright_halo_pixels} ({res.qa.bright_halo_ratio * 100:.2f}%)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
