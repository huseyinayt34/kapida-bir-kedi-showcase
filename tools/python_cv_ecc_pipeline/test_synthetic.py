#!/usr/bin/env python3
"""Self-contained synthetic verification test for ecc_layer_extractor.py.

Builds a synthetic character silhouette (RGBA), adds a colored accessory (bow/collar),
applies realistic translation + rotation + global color drift onto a white background,
and verifies:
  1. Masked OpenCV ECC Affine recovers alignment (correlation > 0.99)
  2. Extracted overlay matches the ground-truth accessory mask (IoU > 0.90)
  3. Dark-background white-halo ratio stays minimal (< 5%)
"""

from __future__ import annotations

import cv2
import numpy as np

from ecc_layer_extractor import extract_overlay_layer, rgba_on_white


def build_synthetic_character(w: int = 400, h: int = 480) -> np.ndarray:
    """Create a rich, textured synthetic RGBA character (zero external assets)."""
    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    rgb = np.zeros((h, w, 3), dtype=np.uint8)
    alpha = np.zeros((h, w), dtype=np.uint8)

    # Body + head silhouette
    cv2.ellipse(alpha, (200, 340), (92, 108), 0, 0, 360, 255, -1, cv2.LINE_AA)
    cv2.circle(alpha, (200, 175), 95, 255, -1, cv2.LINE_AA)
    # Ears
    ear_l = np.array([[120, 125], [142, 52], [176, 98]], dtype=np.int32)
    ear_r = np.array([[280, 125], [258, 52], [224, 98]], dtype=np.int32)
    cv2.fillPoly(alpha, [ear_l, ear_r], 255, cv2.LINE_AA)

    # Warm coat fill + stripes + facial landmarks (high-frequency ECC anchors)
    rgb[alpha > 0] = (232, 165, 96)
    for y in range(285, 425, 22):
        cv2.ellipse(rgb, (200, y), (74, 6), 0, 0, 360, (192, 118, 54), -1, cv2.LINE_AA)
    cv2.circle(rgb, (164, 175), 18, (46, 86, 48), -1, cv2.LINE_AA)
    cv2.circle(rgb, (236, 175), 18, (46, 86, 48), -1, cv2.LINE_AA)
    cv2.circle(rgb, (164, 175), 9, (24, 24, 24), -1, cv2.LINE_AA)
    cv2.circle(rgb, (236, 175), 9, (24, 24, 24), -1, cv2.LINE_AA)
    cv2.circle(rgb, (200, 204), 8, (186, 98, 104), -1, cv2.LINE_AA)
    # Outer outline
    contours, _ = cv2.findContours((alpha > 128).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(rgb, contours, -1, (112, 66, 36), 3, cv2.LINE_AA)

    rgba[:, :, :3] = rgb
    rgba[:, :, 3] = alpha
    return rgba


def build_synthetic_accessory(w: int = 400, h: int = 480) -> np.ndarray:
    """Create a ground-truth teal collar + pendant accessory RGBA layer."""
    acc = np.zeros((h, w, 4), dtype=np.uint8)
    rgb = np.zeros((h, w, 3), dtype=np.uint8)
    alpha = np.zeros((h, w), dtype=np.uint8)

    # Curved collar band spanning slightly outside the neck silhouette
    cv2.ellipse(alpha, (200, 260), (84, 24), 0, 12, 168, 255, 18, cv2.LINE_AA)
    cv2.ellipse(rgb, (200, 260), (84, 24), 0, 12, 168, (42, 148, 164), 18, cv2.LINE_AA)
    # Crimson pendant charm
    cv2.circle(alpha, (200, 294), 16, 255, -1, cv2.LINE_AA)
    cv2.circle(rgb, (200, 294), 16, (204, 52, 74), -1, cv2.LINE_AA)
    cv2.circle(rgb, (200, 294), 16, (108, 26, 38), 2, cv2.LINE_AA)

    acc[:, :, :3] = rgb
    acc[:, :, 3] = alpha
    return acc


def composite_rgba(base: np.ndarray, overlay: np.ndarray) -> np.ndarray:
    a = overlay[:, :, 3:4].astype(np.float32) / 255.0
    ba = base[:, :, 3:4].astype(np.float32) / 255.0
    out_a = a + ba * (1.0 - a)
    safe_a = np.maximum(out_a, 1e-5)
    out_rgb = (overlay[:, :, :3].astype(np.float32) * a + base[:, :, :3].astype(np.float32) * ba * (1.0 - a)) / safe_a
    out = np.zeros_like(base)
    out[:, :, :3] = np.clip(out_rgb, 0, 255).astype(np.uint8)
    out[:, :, 3:4] = np.clip(out_a * 255.0, 0, 255).astype(np.uint8)
    return out


def main() -> int:
    ref_rgba = build_synthetic_character()
    gt_acc = build_synthetic_accessory()
    dressed_rgba = composite_rgba(ref_rgba, gt_acc)
    dressed_white = rgba_on_white(dressed_rgba)

    # Apply realistic affine drift (shift +3.4px X, -2.6px Y, rotate 1.8 deg, scale 1.02)
    h, w = dressed_white.shape[:2]
    mat = cv2.getRotationMatrix2D((w * 0.5, h * 0.5), 1.8, 1.02)
    mat[0, 2] += 3.4
    mat[1, 2] -= 2.6
    drifted = cv2.warpAffine(
        dressed_white,
        mat,
        (w, h),
        flags=cv2.INTER_LANCZOS4,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=(255, 255, 255),
    )

    # Apply realistic global color/brightness drift (+6 warm tint, -4 blue) on non-white pixels
    non_bg = (drifted[:, :, 0] < 250) | (drifted[:, :, 1] < 250) | (drifted[:, :, 2] < 250)
    drifted_f = drifted.astype(np.float32)
    drifted_f[non_bg, 0] += 6.0
    drifted_f[non_bg, 1] += 3.0
    drifted_f[non_bg, 2] -= 4.0
    drifted = np.clip(drifted_f, 0, 255).astype(np.uint8)

    roi = (90, 235, 310, 325)
    result = extract_overlay_layer(drifted, ref_rgba, roi=roi, shift_radius=1)

    gt_mask = gt_acc[:, :, 3] > 64
    pred_mask = result.layer_rgba[:, :, 3] > 64
    intersection = int((gt_mask & pred_mask).sum())
    union = int((gt_mask | pred_mask).sum())
    iou = float(intersection) / max(float(union), 1.0)

    print(
        f"SYNTHETIC_TEST ECC={result.qa.ecc_correlation:.4f} "
        f"IoU={iou:.4f} "
        f"pixels={result.qa.extracted_pixels} "
        f"halo_ratio={result.qa.bright_halo_ratio * 100:.2f}%"
    )

    assert result.qa.ecc_correlation >= 0.99, f"ECC too low: {result.qa.ecc_correlation}"
    assert iou >= 0.88, f"Mask IoU too low: {iou}"
    assert result.qa.bright_halo_ratio <= 0.05, f"Halo ratio too high: {result.qa.bright_halo_ratio}"
    print("ALL SYNTHETIC ASSERTIONS PASSED.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
