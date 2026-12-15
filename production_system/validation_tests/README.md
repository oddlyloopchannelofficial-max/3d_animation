# Validation tests (scripts only; renders not committed)

Each folder's README records results, render times and honest quality
assessment. Reproduce with Blender 5.2.5 headless; asset paths per
`../asset_manifests/assets.json`; restore environment via
`../bootstrap/restore.sh`.

- `mechanics/` — sedan in environment (v1/v2), brake macro (model vs
  procedural, v2 caliper), annotated caliper cutaway, ABS HCU exterior +
  cutaway, benchmark scene/runner. PREVIEW=1 renders 540×960 previews.
- `human/` — MPFB2 character build (rig before clothes), studio still
  (Test A), procedural walk cycle with foot-slide measurement (Test B).
- `anatomy/` — Z-Anatomy inspection + heart/lungs/ribcage cutaway with
  #FFD400 outline/arrow/label (Test C). Atlas meshes stay local
  (CC BY-SA); see README for the BodyParts3D CC BY alternative.
- `animals/` — Labrador still (Test D), walk cycle (Test E), procedural
  fish swim (Test F).
