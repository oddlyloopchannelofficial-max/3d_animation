# Universal 3D Educational Production System V6.0

Permanent script-to-video system for semi-realistic 3D educational
explainers (Blender 5.2.5 LTS headless, Cycles CPU, code-to-video).
Validated 2026-12-15. Start with `master_skill/SKILL.md`, then
`documentation/CAPABILITY_MATRIX.md` for what is actually verified.

- `master_skill/` — universal master skill (script routing, quality bar,
  asset rules, annotation grammar, engine selection, QA, delivery).
- `skills/` — specialized skills: realistic_human_and_anatomy,
  animal_animation, rendering_optimization, voiceover_matched_visuals,
  video_postproduction_qa, video_delivery_quality_gate.
- `shared/` — reusable Blender Python modules (scene/material/camera/
  annotation helpers, brake/HCU/environment builders, bloom post step).
- `asset_manifests/` — every asset's source, license, attribution and
  manual-download candidates. Restricted assets are never committed.
- `dependencies/` — verified tool versions and install routes.
- `validation_tests/` — scripts that produced the validation evidence
  (mechanics, human, anatomy, animals). Renders are not committed.
- `benchmark_reports/` — measured render benchmarks and the rendering
  performance investigation (Cycles optimization, rasterizer rejection,
  cloud cost estimates).
- `documentation/` — style bible, research notes, capability matrix.
- `bootstrap/` — restore.sh + RESTORE.md for VM-reset recovery.
- `reference_quality_audit_v5/` — earlier V5 audit tests, preserved.

Existing projects (storm truck, bunker, 001–004) are preserved untouched.
No credentials, restricted meshes, MP4s or frame sequences in this tree.
