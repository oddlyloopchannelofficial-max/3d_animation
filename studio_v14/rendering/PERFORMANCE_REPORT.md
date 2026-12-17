# V14 Performance Report — rendering/production (workstream C, 2026-12-17)

All numbers are **measured** unless labelled ESTIMATE. No new bench was run for
this report: another workstream was rendering concurrently, and CPU is shared
(~1.5 vCPU, 6 GB RAM, no GPU). Sources: `studio_v12/PERFORMANCE_REPORT.json`,
`studio_v12/RENDER_MANIFEST.json`, V11 project `RENDER_MANIFEST.json` /
`PROJECT_PROGRESS.md`.

## Measured data

| Measurement | s/frame | Context |
|---|---|---|
| First queue (Shaduf etc.) | 0.47–0.49 | simpler scenes, pre-V2 renderer |
| Environment v2 bench | 0.805 avg / 1.038 worst | environment only |
| V11 recent (uncontended segments) | 0.80–0.94 (0.908 snapshot) | 1080×1920, SS1.0, shadow 1280 |
| V11 full 3600f average | **1.341** (worst frame 7.018) | includes contention period |
| V11 segment 11 alone (resume) | 1.682 avg / 5.622 worst | hero-heavy final segment |
| V11 at SS1.25 (rejected) | 3.1–3.9 (vs ~2.6 SS1.0, both contended) | supersampling is the biggest cost lever |
| Renderer V2 bench A/B/C | 1.80 / 1.70 / 1.96 | human / environment / macro tests |
| V12 test09 profile (24f, sync) | **1.388 mean** / 1.385 median / 1.666 p95 | Spidercam + DOF scene |
| V12 capability clip means (10 clips) | 0.638–2.038; mean 1.081, median 1.060 | per-clip means below |

V12 clip means (s/frame): 01:1.243 02:1.106 03:0.821 04:0.638 05:1.002
06:0.764 07:1.082 08:1.050 09:2.038 10:1.070.
Clip 09 (Spidercam/DOF, hero close work) is the outlier at ~2× the median.

## 60s / 3600-frame render estimates (ESTIMATES — linear extrapolation)

| Rate basis | s/frame | 3600f render |
|---|---|---|
| V12 clip-mean average | 1.081 | ~65 min |
| V11 full-video average (actual) | 1.341 | ~80 min (actual render wall time was longer with interruption/contention) |
| V12 test09 bench | 1.388 | ~83 min |
| V11 hero segment rate | 1.682 | ~101 min |
| Renderer V2 worst bench | 1.96 | ~118 min |
| V12 clip 09 rate sustained | 2.038 | ~122 min — **breaks 2h on render alone** |

**Planning range for a 60s V14 video: ~65–105 min render** for a typical
mixed scene; budget 120 min total production only if non-render work
(scene build, QA, assembly, captions) stays ≤ ~30 min, which requires
library reuse and no hero-correction loop. This is an estimate, not a promise.

## The 2-hour target — what breaks it

Render-only ceiling for 120 min = **2.00 s/frame**; with 30 min of non-render
work the render budget is 90 min = **1.50 s/frame** average. Breakers, in
measured order of impact:

1. **Supersampling** — SS1.25 measured 3.1–3.9 s/frame. Never enable for production.
2. **Concurrent heavy renders** — V11 slowed to ~2.6 s/frame under contention
   vs 0.8–0.94 uncontended (~3×). Sequential queue is mandatory.
3. **Sustained hero close-ups / DOF** — clip 09 rate (2.038) sustained = 122 min render alone.
4. **Full-res AO pass** — was 0.66 s/frame before fusion (see below).
5. **Shadow map growth** — locked at 1536 (V12); raising it taxes every frame.
6. **More simultaneous characters / un-instanced repeats** (palms, bricks, crowd).
7. **Cycles** — 139.6 s/frame at 16spp (measured 2026-12-15): ~140 hours/60s. Selective stills only, never production.
8. **Re-rendering valid frames** after interruption — solved by manifest resume (TEST20).

## Optimization inventory (status)

| Optimization | Status | Evidence |
|---|---|---|
| Quarter-res AO fused into composite | DONE (V12) | AO pass 0.66 → 0.008 s/frame |
| Shadow 1536 + blob contact shadows locked | DONE (V12) | lighting lock in PERFORMANCE_REPORT.json |
| Instancing for repeated assets | IN RENDERER (V12) | verify per-scene instance counts before production |
| Frustum/distance culling | PARTIAL — verify per scene | no isolated measurement yet |
| Segment + frame-manifest resume | DONE (V11 proven, V14 TEST20) | no valid frame ever re-rendered |
| Sequential render queue | POLICY | contention measured ~3× slowdown |
| SS1.0 production, no supersample | POLICY | SS1.25 measured 3.1–3.9 s/frame |
| Preview at reduced res/fps for QA gates | POLICY | full-res only after gate pass |

## Honest limits

- No V14 full-scene bench exists yet; V12 numbers are the basis. Re-bench
  24 frames of the actual production scene (profile sync) before committing
  to a delivery time.
- Per-frame cost is scene-dependent (0.64–2.04 measured spread); a single
  "studio speed" number would be dishonest.
- ₹0 / no personal hardware: no cloud GPU escape hatch exists in this plan.
