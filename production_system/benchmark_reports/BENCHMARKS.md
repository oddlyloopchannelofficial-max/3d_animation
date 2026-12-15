# Render Benchmarks — Validation-01 Automotive Scene

Date: 2026-12-15. Same scene for every config (`benchmark_scene.py` builds
`build_01_vehicle.py`: licensed executive sedan model, asphalt PBR road,
Poly Haven HDRI, sun, AgX). Machine: 4 shared CPU cores, 8 GB RAM, no GPU.

- Blender executable: `~/workspace/tools/blender-dl/blender-5.2.5-linux-x64/blender`
- `blender --version`: **Blender 5.2.5 LTS** (build date 2026-11-24,
  hash 5f2fd03c4701, branch blender-v5.2-release, Linux Release)
- Measurement: wall time + peak child RSS via Python
  `resource.getrusage(RUSAGE_CHILDREN)` (`/usr/bin/time` is not installed on
  this VM; ru_maxrss is the equivalent peak-memory measure). Peak RSS is the
  maximum over all benchmark children up to that config, so later configs
  report an upper bound. Renders ran sequentially with nothing else competing.

## Results

| Config | PNG | Render s | Wall s | Peak RSS |
|---|---|---:|---:|---:|
| Cycles 540x960, 16 spp + OIDN denoise | `bench_cycles_540x960_16spp.png` | 37.8 | 39.5 | 1082 MB |
| Cycles 1080x1920, 16 spp + OIDN denoise | `bench_cycles_1080x1920_16spp.png` | 139.6 | 141.2 | 2366 MB |
| Cycles 1080x1920, 32 spp + OIDN denoise | `bench_cycles_1080x1920_32spp.png` | 256.2 | 257.9 | ≤2366 MB |
| Cycles 1080x1920, 32 spp, adaptive OFF | `bench_cycles_1080x1920_32spp_noadaptive.png` | 248.3 | 249.9 | ≤2366 MB |
| Eevee 1080x1920, TAA 64, shadows + raytracing on | `bench_eevee_1080x1920.png` | 595.6 | 599.0 | 3101 MB |

Cycles settings: CPU device, adaptive sampling on (threshold 0.01) except the
no-adaptive row, OpenImageDenoise, max bounces 8. Startup/scene-build overhead
is ~1.6 s (wall minus render).

## Findings

- **Adaptive sampling gave no benefit here**: 32 spp adaptive 256.2 s vs
  no-adaptive 248.3 s (within noise, slightly slower). At threshold 0.01 most
  pixels reach the sample cap in this scene. It may help at higher caps or
  simpler backgrounds; do not budget savings from it.
- **16 spp + denoising is already clean** for this bright exterior scene;
  32 spp mainly improves glass/interior and shadow detail. For video, 16 spp
  is the practical Cycles setting on this machine.
- **Eevee works headless but is software-rendered and slower than Cycles**:
  595.6 s/frame at 1080x1920 (2.3x slower than Cycles 32 spp, 4.3x slower
  than Cycles 16 spp), peak RSS 3101 MB. The engine enum in Blender 5.2 is
  `BLENDER_EEVEE` (`BLENDER_EEVEE_NEXT` does not exist). It emitted repeated
  `EGL Error (0x3009): EGL_BAD_MATCH` warnings. There is no GPU and no
  `libEGL.so.1` on this VM; `gpu.init()` fails with
  "Couldn't open libEGL.so.1", so the exact GL renderer string cannot be
  read — but with no GPU device present, Eevee is necessarily running on a
  software rasterizer (Mesa llvmpipe/lavapipe class). Image quality was
  surprisingly close to Cycles (slightly flatter paint, harder shadows,
  less transparent glass), but at this speed it is not a production option
  here. Eevee would only become interesting on a machine with a real GPU.
- Memory is not the constraint: ~2.4 GB peak for Cycles 1080x1920.

## 50-second video estimates (single machine, this scene complexity)

From measured 1080x1920 render seconds/frame (excludes per-frame scene
rebuild; a real animation would amortize startup but add motion blur /
simulation cost):

| Setting | s/frame | 60 fps (3000 f) | 30 fps (1500 f) | 24 fps (1200 f) |
|---|---:|---:|---:|---:|
| Cycles 16 spp + denoise | 139.6 | 116 h (4.8 days) | 58 h (2.4 days) | 47 h (1.9 days) |
| Cycles 32 spp + denoise | 256.2 | 214 h (8.9 days) | 107 h (4.4 days) | 85 h (3.6 days) |
| Cycles 540x960 16 spp (for scale) | 37.8 | 31.5 h | 15.8 h | 12.6 h |
| Eevee (software) | 595.6 | 496 h (20.7 days) | 248 h | 199 h |

Conclusion: native 60 fps at 1080x1920 in Cycles is multi-day single-machine
even at 16 spp. A 50 s video needs chunked parallel rendering across
machines/workers, a shorter duration, lower resolution, or a GPU — not a
settings tweak. Frame duplication/interpolation must never be passed off as
native 60 fps.
