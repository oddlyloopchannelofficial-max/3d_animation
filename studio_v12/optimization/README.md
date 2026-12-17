# studio_v12/optimization

## Purpose
Measured speed work: profiling, caching, LOD, renderer efficiency within zero-cost/no-personal-hardware limits.

## Current baseline source
Measured: Renderer V2 1.70-1.96 s/frame; 45s extrapolation 81-86 min render alone; 120 min total unproven without optimization. Cycles/Eevee numbers in prior system (see memory), not V12 baseline.

Reference only — do not copy/overwrite validated code yet.

## Status
PLANNED

## Next action
Profile renderer_v2.py on representative frames; benchmark any change; report limits honestly, zero-cost only.
