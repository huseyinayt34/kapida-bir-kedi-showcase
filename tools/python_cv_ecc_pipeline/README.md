# Python + OpenCV ECC Affine Layer Extraction Pipeline

A standalone, asset-free implementation of the multi-pose 2D accessory/garment extraction and alpha-quality verification algorithm developed for **Kapıda Bir Kedi**.

## Problem Solved

When painting or generating wearable accessories directly on top of multi-pose 2D character sprites (e.g., idle, blink, walk cycles, rear views), naive image subtraction fails due to:
1. **Sub-pixel registration drift** (1–6 px shift, slight scale or rotation differences).
2. **Global tonal/color drift** across the character's fur/skin causing false-positive mask leaks.
3. **Enclosed white background pockets** (e.g., gaps between legs or tail) sticking to the extracted layer.
4. **White anti-aliasing halos** visible when composited over dark in-game scenes.

## Pipeline Stages

1. **Invariant Masking:** Excludes the target accessory ROI from the character silhouette so registration locks exclusively onto unchanged landmarks.
2. **Coarse-to-Fine Masked ECC Affine Registration:**
   - Phase correlation initial translation estimate.
   - Half-resolution `cv2.MOTION_EUCLIDEAN` ECC alignment.
   - Full-resolution `cv2.MOTION_AFFINE` ECC alignment with scale-divergence guard (`0.78–1.28`).
3. **CIE-LAB Color Calibration:** Aligns per-channel mean and standard deviation on invariant character pixels.
4. **Local-Minimum LAB $\Delta E$:** Evaluates a small spatial neighborhood (`r = 1..3 px`) to absorb minor linework jitter without erasing thin accessory strokes.
5. **Background & Closed-Pocket Removal + Soft ROI Connected Components:** Keeps natural overhangs without hard rectangular clipping.
6. **White-Edge Color Decontamination (Unpremultiply) & Dark-BG Halo QA:** Strips background color bleed from semi-transparent border pixels and validates edge quality on a `#18202c` slate background.

## Quick Start

```bash
pip install -r requirements.txt

# Run the built-in synthetic self-test (no external assets required)
python test_synthetic.py

# Run on your own base RGBA + dressed RGB pair
python ecc_layer_extractor.py \
  --base base_character.png \
  --dressed dressed_character.png \
  --roi 80,40,320,220 \
  --out extracted_layer.png \
  --qa-out qa_dark_bg.png
```
