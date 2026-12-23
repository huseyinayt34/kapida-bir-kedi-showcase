# Godot 4 Forward Mobile Scene Benchmark Runner

A standalone, reusable `SceneTree` script for deterministic **Godot 4.x Forward Mobile** performance profiling and CI budget gating.

## Features

- Runs in windowed Forward Mobile mode with `VSYNC_DISABLED` for repeatable GPU/CPU frame sampling.
- Samples every rendered frame via `RenderingServer.frame_post_draw` and reports:
  - Average & Peak **Draw Calls** (`RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME`)
  - Optional **HUD-free Draw Calls** (temporarily hides `--hud-node` to isolate 3D world cost)
  - Average, **p95**, and **Max** frame time (`ms`) + Average FPS
  - Active renderer, `MSAA`, and `debanding` state
- Optional screenshot export (`.png`) and structured JSON report (`--json-out`).
- Optional CI budget enforcement (`--max-dc`, `--max-p95-ms`) with non-zero exit code on regression.
- Built-in timeout watchdog and guaranteed `queue_free()` clean exit check (`CLEAN_EXIT`).

## Usage

```bash
godot --path . \
  --rendering-method mobile \
  --rendering-thread-model single \
  --audio-driver Dummy \
  -s path/to/mobile_scene_benchmark.gd \
  -- \
  --scene=res://scenes/main_3d.tscn \
  --warmup-sec=1.0 \
  --sample-sec=3.0 \
  --hud-node=HUD \
  --max-dc=200 \
  --max-p95-ms=16.6 \
  --screenshot=user://bench_frame.png \
  --json-out=user://bench_report.json
```

## Example Console Output

```text
BENCH_ENV renderer=mobile msaa_3d=1 deband=true viewport=1152x648 scale=960x540
BENCH_METRICS scene=res://scenes/main_3d.tscn frames=742 avg_ms=3.50 p95_ms=4.55 max_ms=8.12 fps=285.7 avg_dc=198.97 max_dc=199 no_hud_dc=139
BENCH_BUDGET max_dc=200 max_p95_ms=16.60 pass=true
CLEAN_EXIT ok=true freed=true
```
