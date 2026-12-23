<div align="center">

# Kapıda Bir Kedi (A Cat at the Door) — Engineering Showcase

**Pre-Release Mobile Game Engineering Portfolio**  
*Godot 4.7.2 (Forward Mobile) · Stylized 3D Mobile Optimization · Python / OpenCV Asset Pipeline*

[🇬🇧 English](README.md) · [🇹🇷 Türkçe](README.tr.md) · [Architecture](docs/architecture.md) · [Benchmarks](docs/benchmarks.md) · [Standalone Tools](#standalone-engineering-tools)

![Status](https://img.shields.io/badge/Status-Pre--Release%20(Google%20Play)-2ea043?style=flat-square)
![Engine](https://img.shields.io/badge/Engine-Godot%204.7.2%20Forward%20Mobile-478cbf?style=flat-square)
![Target](https://img.shields.io/badge/Target-Android%20%7C%20Galaxy%20A54%2060%20FPS-0f766e?style=flat-square)
![Budget](https://img.shields.io/badge/3D%20Budget-%E2%89%A4%20200%20Draw%20Calls%20(7%2F7%20Zones)-d97706?style=flat-square)
![Pipeline](https://img.shields.io/badge/Tools-Python%20%7C%20OpenCV%20ECC%20%7C%20GDScript-3776ab?style=flat-square)

</div>

> **Repository Scope:** This public showcase documents the engineering architecture, measured performance optimizations, and standalone developer tools created for **Kapıda Bir Kedi**, a cozy narrative & pet-care mobile game currently preparing for **Google Play** launch. Full game source code, commercial art/sprite atlases, story scripts, and voiceover recordings are maintained in a separate private repository.

---

## Visual Showcase

### 1. Stylized 3D Zoo — 7/7 Zones Unified Under ≤ 200 Draw Calls
All seven 3D zones share a single persistent `WorldEnvironment` (AgX tonemapping, custom sky shader, depth fog, directional 2-split shadows) and a batched `MultiMeshInstance3D` asset architecture designed for mid-range Android GPUs (**Samsung Galaxy A54 / 60 FPS** target).

![Stylized 3D Zoo Showcase across 4 zones](media/zoo_3d_showcase.webp)

### 2. Mobile 3D Draw Call Optimization — Before vs. After
Replacing unbatched 2D foliage/prop sprites with `MultiMeshInstance3D` instancing, shared custom shaders, and zone-aware distance culling reduced the Central Plaza (*Meydan*) from **758 → 199 Draw Calls (−73.7%)** while preserving visual richness and sunny sky clarity.

![Before and After Draw Call optimization in Meydan](media/meydan_dc_before_after.webp)

### 3. Modular 2D UI, Multi-Layer Wardrobe & Dual-Cat Care
A vertical-first cozy UI built with shared 9-slice themes, supporting **14 cat appearances** (2 main cats + 12 shelter kitten coat variants) across **10 pose states** and **158 audited wardrobe items**.

![2D Wardrobe and Dual-Cat Feeding UI](media/cozy_2d_wardrobe_feeding.webp)

### 4. Automated 10-Pose CV/ECC Alignment & QA Verification
Every wardrobe accessory is extracted from painted reference sheets using masked **OpenCV ECC Affine registration**, **CIE-LAB color calibration**, and **alpha edge decontamination**, then verified across all 10 poses in automated windowed Godot QA runs.

![10-Pose automated wardrobe alignment QA sheet](media/cv_ecc_10pose_qa.webp)

---

## Engineering Highlights & Verified Metrics

### 1. Mobile 3D Optimization (Godot 4.7.2 · Forward Mobile)
- **Strict Draw Call Ceiling:** Brought **7/7 3D Zoo zones** under the `200 Draw Calls` mobile budget (`123–199 DC` total; `57–139 DC` excluding HUD).
- **Eliminated 43.5 ms Frame-Time Spikes:** Profiled gate transitions in *Petting Corner* (`43.49 ms` spike) down to runtime `WorldEnvironment` and shadow-mode mutations triggering Vulkan pipeline recompilations. Locking a single persistent environment + adding a deferred `64×64 SubViewport` shader pre-warm cut the worst transition spike to **`17.13 ms`** (`p95 4.52 ms` on dev GPU).
- **Shared Visual Standard:** Unified sky (`shader_type sky`), foliage color variation (`INSTANCE_CUSTOM.y` in linear space), painted surface shader, and stylized water across all zones with **0 extra Draw Calls** for multi-tone foliage clusters.

| 3D Zone | Baseline DC | Optimized Avg DC | Excl. HUD DC | Reduction | Desktop p95 Frame Time* |
|---|---:|---:|---:|---:|---:|
| **Central Plaza** (*Meydan*) | 758 → 607 | **199.00** | 139 | **−73.7%** | 4.55 ms |
| **Duck Pond** (*Ördek Göleti*) | 418.27 | **178.00** | 118 | **−57.4%** | 4.54 ms |
| **Monkey Forest** (*Maymun Ormanı*) | 320.45 | **158.40–163.00** | 94–98 | **−50.6%** | 2.15 ms |
| **Petting Corner** (*Sevgi Köşesi*) | 173.76 | **170.03–173.55** | 103–111 | Spike **−60.6%** | 3.96 ms |
| **Butterfly Garden** (*Kelebek Bahçesi*) | 177.31 | **145.00–149.89** | 80–89 | **−18.2%** | 2.21 ms |
| **Penguin Tunnel** (*Giriş / İç*) | 191 / 185 | **148.00 / 146.00** | 83 / 81 | **−22.5% / −21.1%** | — *(60 Hz cap)* |
| **Connecting Paths & 6 Gates** | 112 (2D) | **123.26** (3D) | 57 | Budget pass | 6.50 ms |

*\*Measured in windowed Godot 4.7.2 Forward Mobile (`1152×648`, internal `960×540`, VSync disabled) on an RTX 4060 Laptop GPU while enforcing mobile Draw Call budgets for Galaxy A54. See [docs/benchmarks.md](docs/benchmarks.md) for full methodology and wave-by-wave logs.*

### 2. Python + OpenCV Computer Vision Asset Pipeline
- **Masked Coarse-to-Fine ECC Affine Alignment:** Excludes the target garment ROI so `cv2.findTransformECC` locks strictly onto invariant character landmarks (ears, eyes, tail) with **`0.997+` correlation**.
- **CIE-LAB Color Calibration:** Matches channel mean and standard deviation on stable pixels to eliminate AI/paint color drift and prevent fur-color bleed into transparent garment masks.
- **Closed White-Pocket Removal & Edge Decontamination:** Removes enclosed background pockets (e.g., gaps between legs/tail) using reference alpha masks and unpremultiplies semi-transparent borders to achieve zero white halos on dark backgrounds.
- **Automated Quality Gate:** Audited **158 items × 14 cat appearances** via scripted Godot captures and dark-background alpha isolation boards.

### 3. Modular 2D Layering, Localization & Audio Pipeline
- **Multi-Layer Outfit System:** Supports `hat`, `ear`, `eyewear`, `neck`, `top`, and `paw` slots across 14 cat appearances and 10 animation poses (`idle`, `blink`, `happy`, 4-frame walk, 2 rear views).
- **Voiceover & Localization:** **27/27 mono OGG** Turkish story voiceover recordings integrated alongside `.po` translation architecture (`tr` / `en`).

---

## Standalone Engineering Tools

Included in this repository are **two clean, self-contained, asset-free tools** demonstrating the core technical patterns used in production:

| Tool | Stack | What It Demonstrates |
|---|---|---|
| [`tools/python_cv_ecc_pipeline/`](tools/python_cv_ecc_pipeline/) | Python 3, OpenCV, NumPy, SciPy, Pillow | Masked coarse-to-fine **ECC Affine registration**, **CIE-LAB calibration**, white-pocket removal, **edge color decontamination**, dark-bg halo QA check, and a runnable synthetic test suite (`test_synthetic.py`). |
| [`tools/godot_mobile_benchmark/`](tools/godot_mobile_benchmark/) | Godot 4.x GDScript (`SceneTree`) | Automated **Forward Mobile** benchmark runner measuring avg/max Draw Calls, HUD-free Draw Calls, avg/p95/max frame time (ms), FPS, optional PNG capture, JSON/Markdown export, and CI budget assertions. |

---

## Project Roadmap

- [x] Core pet-care loop (feeding, cooking, bathing, daily tasks, save/load persistence)
- [x] Multi-layer 2D wardrobe system across 14 cat appearances & 158 audited items
- [x] 27/27 Turkish story voiceover recordings (mono OGG)
- [x] 7/7 Stylized 3D Zoo zones unified under ≤ 200 Draw Calls
- [ ] Final multi-angle 3D walkthrough & live culling verification pass
- [ ] Optional 3D animal upgrades (`maymun.glb`, `penguen.glb` hooks ready)
- [ ] Google Play Closed Testing & Release Launch

---

## License & Rights

- **Standalone tools & documentation** under `tools/` and `docs/` are released under the [MIT License](LICENSE).
- **Game title, screenshots, visual art, and character designs** under `media/` are © Hüseyin Aytekin — All Rights Reserved.
