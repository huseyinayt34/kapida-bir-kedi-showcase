# Technical Architecture Overview

This document outlines the three core engineering pillars built for **Kapıda Bir Kedi** (*Godot 4.7.2 · Forward Mobile · Android target*).

---

## 1. Stylized 3D Mobile Rendering Architecture

Mid-range Android devices (target: **Samsung Galaxy A54 / 60 FPS**) are primarily sensitive to **Draw Call overhead**, **shader/pipeline recompilation stalls**, and **transparent overdraw**.

```mermaid
flowchart LR
    A["Single Persistent WorldEnvironment<br/>AgX · Custom Sky Shader · Depth Fog<br/>No Runtime Mode Switching"] --> B["Deferred 64x64 SubViewport<br/>Startup Shader Pre-Warm"]
    B --> C["Shared MultiMesh Asset Kit<br/>3-Tone Foliage · CC0 Rocks · Props"]
    C --> D["Zone Distance Coordinator<br/>Single Active Region Policy<br/>Zero Cross-Zone Conflicts"]
    D --> E["Mobile Frame Budget<br/>123–199 Draw Calls (7/7 Zones)"]
```

### Key Decisions
1. **Zero Runtime Environment/Shadow Switching:** Toggling `tonemap_mode`, `fog_enabled`, `glow_enabled`, or `directional_shadow_mode` during gameplay caused a `43.49 ms` pipeline stall on gate exit. Keeping one persistent `WorldEnvironment` and fixed `SHADOW_PARALLEL_2_SPLITS` eliminated the root cause (`43.49 ms → 17.13 ms` worst spike, `p95 4.52 ms`).
2. **GPU Instancing (`MultiMeshInstance3D`) + `INSTANCE_CUSTOM`:** Foliage canopies, wooden bridge planks, grass tufts, flower clusters, and fences are merged into minimal `MultiMeshInstance3D` batches. Per-instance color variation (3 warm storybook greens) is passed via `INSTANCE_CUSTOM.y` in linear space — **0 additional Draw Calls**.
3. **Custom Sky Shader (`shader_type sky`):** Replaced flat procedural sky with a painted sunny-cloud texture shader (`fog_sky_affect = 0.0`), maintaining open sky contrast with zero extra geometry.
4. **Centralized Zone Distance Culling:** One zone coordinator ensures only the active biome disables occluded distant interiors (preventing overlapping visibility conflicts between adjacent zones).

---

## 2. Python + OpenCV Multi-Pose Layer Extraction Pipeline

Hand-painted or generated multi-pose outfit sheets frequently exhibit sub-pixel shifts, minor scale drift, color shifts relative to the base character sprite, and white anti-aliasing halos along outer edges.

```mermaid
flowchart TD
    I["Input: Base Character RGBA + Dressed Pose RGB"] --> M["Build Invariant Alignment Mask<br/>(Character Silhouette minus Target Garment ROI)"]
    M --> P["Coarse Phase Correlation<br/>+ Half-Res Euclidean ECC"]
    P --> F["Full-Res Masked Affine ECC<br/>(0.997+ Correlation, Scale Guard)"]
    F --> L["CIE-LAB Mean/Std Calibration<br/>on Stable Non-ROI Character Pixels"]
    L --> D["Local-Minimum LAB Delta-E<br/>(Suppresses 1-3 px Outline Jitter)"]
    D --> B["White Background + Closed-Pocket Removal<br/>+ Soft ROI Connected Components"]
    B --> U["Edge Color Decontamination (Unpremultiply)<br/>+ Dark-Background Alpha Halo QA Check"]
```

A clean, runnable, asset-free implementation of this algorithm is included in [`tools/python_cv_ecc_pipeline/`](../tools/python_cv_ecc_pipeline/).

---

## 3. Multi-Layer 2D Wardrobe & QA Verification Flow

- **14 Character Appearances:** 2 hero cats + 12 shelter kitten coat variants sharing unified pose anchors across 10 states (`wardrobe`, `idle`, `blink`, `happy`, `walk0–3`, `back0–1`).
- **Deterministic QA Proofing:** Automated Godot test runners render every item across target cat coats and poses into contact sheets alongside dark-background isolated alpha checks, catching halo artifacts, alignment drift, or design mismatches before merge.
