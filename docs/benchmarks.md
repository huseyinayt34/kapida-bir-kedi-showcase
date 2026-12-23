# Verified Performance Benchmarks

All numbers below come directly from recorded windowed Godot 4.7.2 Forward Mobile benchmark runs conducted across Waves 1–5 of the 3D Zoo unification.

## Test Environment & Methodology

- **Engine:** Godot 4.7.2 (`--rendering-method mobile --rendering-thread-model single --audio-driver Dummy`)
- **Viewport:** `1152 × 648` window, `960 × 540` internal content scale, `VSYNC_DISABLED`
- **Dev GPU:** NVIDIA GeForce RTX 4060 Laptop GPU (Vulkan 1.4)
- **Target Device Budget:** Samsung Galaxy A54 (60 FPS target → strict `≤ 200` total Draw Calls ceiling across every 3D zone)
- **Environment Lock:** `BG_SKY` (`ortak_gok.gdshader`), `TONE_MAPPER_AGX` (`exposure=1.04`), depth fog, `glow=false`, `MSAA=2x`, `deband=true`

> **Transparency Note:** Desktop frame times (`ms`) reflect the RTX 4060 development environment, not on-device Galaxy A54 milliseconds. The primary cross-device optimization metric enforced across all 7 zones is **total and HUD-free Draw Call count (`≤ 200 DC`)**, combined with elimination of runtime Vulkan pipeline recompilation stalls.

---

## 1. Wave-by-Wave 3D Zoo Optimization Results

| Zone | Baseline Avg DC | Optimized Avg DC | Max DC | Excl. HUD DC | DC Change | Desktop Avg / p95 Frame (ms) | Verification Notes |
|---|---:|---:|---:|---:|---:|---:|---|
| **1. Central Plaza** (*Meydan*) | 758 → 607 | **199.00** | 199 | 139 | **−73.7%** | 3.67 / 4.55 ms | 146 grass/shadow sprites → 5 MultiMeshes; fountain interaction pass |
| **2. Petting Corner** (*Sevgi Köşesi*) | 173.76 | **170.03–173.55** | 172–178 | 103–111 | −2.1% (spike **−60.6%**) | 2.31 / 3.96 ms | Gate exit max spike `43.49 ms → 17.13 ms` (`p95 4.52 ms`); goat petting pass |
| **3. Duck Pond** (*Ördek Göleti*) | 418.27 | **178.00–189.00** | 178–189 | 118–129 | **−57.4%** | 3.71 / 4.54 ms | 24-plank bridge in 1 MultiMesh; bridge walk + duck hop pass |
| **4. Butterfly Garden** (*Kelebek Bahçesi*) | 177.31 | **145.00–149.89** | 145–151 | 80–89 | **−18.2%** | 1.57 / 2.21 ms | 3D flapping butterfly wings (2 MultiMeshes); swing + hive + dance pass |
| **5. Monkey Forest** (*Maymun Ormanı*) | 320.45 | **158.40–163.00** | 159–163 | 94–98 | **−50.6%** | 1.51 / 2.15 ms | Wooden towers merged into 2 MultiMeshes; 3/3 interactions + `.glb` hook |
| **6a. Penguin Tunnel — Entrance** | 191.00 | **148.00** | 148 | 83 | **−22.5%** | 5.00 / 15.70 ms* | Merged stone arches + CC0 underwater rocks + swaying seaweed MultiMeshes |
| **6b. Penguin Tunnel — Interior** | 185.00 | **146.00** | 146 | 81 | **−21.1%** | 4.60 / 14.95 ms* | 3/3 penguin interactions + map + 6 gates + `.glb` hook |
| **7. Connecting Paths & 6 Gates** | 112.00 (2D) | **123.26** (3D) | 125 | 57 | Within budget | 3.11 / 6.50 ms | Replaced 2D path trees/bushes with 4-quadrant 3-tone 3D MultiMeshes |

*\*In the final 8-scene sequential Wave 5 run, Windows background power throttling capped desktop refresh near 60 Hz (`~15.5 ms`) on several zones; Draw Call counts (`123–199 DC`) and zero-error clean exits (`CLEAN_EXIT ok=true`, `0 ERROR`) held across all 8 test points.*

---

## 2. Gate Transition Spike Root-Cause Fix (*Petting Corner*)

| Metric | Before Fix | After Fix | Improvement |
|---|---:|---:|---:|
| Gate Exit (`KEY_DOWN`) p95 | 5.46 ms | **4.52 ms** | −17.2% |
| Gate Exit (`KEY_DOWN`) worst single frame | 43.49 ms | **17.13 ms** | **−26.36 ms (−60.6%)** |
| Gate Return (`KEY_UP`) p95 | 5.06 ms | **4.49 ms** | −11.3% |
| Gate Return (`KEY_UP`) worst single frame | 22.78 ms | **11.51 ms** | **−11.27 ms (−49.5%)** |

---

## 3. Computer Vision Wardrobe Pipeline Metrics

- **Audit Scope:** 14 cat appearances × 10 poses × 158 wardrobe items (23 confirmed findings resolved & verified).
- **Registration Accuracy:** Masked OpenCV ECC Affine correlation **`0.9970–0.9976`** across 4-frame walk cycles after pre-alignment + coarse-to-fine solve.
- **Halo & Leak Rejection:** Mandatory dark-background (`#18202c`) alpha isolation QA catches white fringe halos (`semi-transparent bright pixels`) before asset packaging.
