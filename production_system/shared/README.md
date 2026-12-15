# Shared Blender Python modules

Copies of the validated modules from production_system_v5/validation
(originals untouched; validation scripts import them by relative path).

- `common.py` — scene setup, Cycles/AgX/OIDN render config, Principled/PBR
  material helpers, lathe/loft/rounded-box/cylinder/tube primitives for
  mechanism modelling, boolean cut (FLOAT solver), camera + look_at,
  HDRI world, sun/area lights, asphalt ground. Annotation helpers
  (#FFD400 outline shells, arrows, label plates) live in the cutaway
  build scripts under validation_tests/mechanics/.
- `brake.py` — procedural disc-brake assembly (vented cross-drilled rotor,
  bell, hub/lugs, caliper with cast-paint material, pads, hose, sensor).
- `hcu.py` — ABS hydraulic control unit, exterior + sectioned internals
  (solenoid pairs, galleries, accumulators, pump); simplifications
  documented in the file header.
- `environment.py` — graded verges, instanced grass tufts, leaf-card trees,
  hedge, guardrail, delineator posts (procedural alpha textures).
- `post_bloom.py` — deterministic PIL bloom for annotation glow (Blender
  compositor exits headless without libEGL/GPU on this VM).
