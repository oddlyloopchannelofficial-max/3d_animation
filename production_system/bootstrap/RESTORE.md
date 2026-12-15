# Persistence and Restoration

## What persists where (verified 2026-12-15)

- **Custom skills** (`~/workspace/custom-skills/`): persist across chats on
  this VM and are loaded into context. Master skill folder keeps the name
  `stylized_3d_explainer_video` (content is the V6.0 universal system) so
  existing references keep working; specialized skills:
  realistic_human_and_anatomy, animal_animation, rendering_optimization,
  voiceover_matched_visuals, video_postproduction_qa,
  video_delivery_quality_gate.
- **Workspace files** (`~/workspace/3d_animation/`, `~/workspace/tools/`):
  persist across chats on this VM, including Blender, MPFB2 assets,
  validation renders and local-only anatomy data.
- **Memory** (`~/MEMORY.md` + topic files): persists; holds V6.0 objective,
  benchmarks, rendering constraints and open decisions.
- **GitHub repo** (oddlyloopchannelofficial-max/3d_animation,
  `production_system/`): the reproducible backup if the VM is reset.
  Contains skills, shared code, manifests, benchmarks, validation scripts,
  dependency list and this bootstrap. It deliberately does NOT contain
  restricted assets (Z-Anatomy CC BY-SA meshes, Mixamo files), rendered
  MP4s/PNG finals, frame sequences, caches or credentials.

## New chat, same VM

Nothing to restore. Read the master skill, check
`documentation/CAPABILITY_MATRIX.md`, and start from the script.

## New VM / reset environment

1. Clone the repo; copy `production_system/master_skill/` to
   `~/workspace/custom-skills/stylized_3d_explainer_video/` and
   `production_system/skills/*` into `~/workspace/custom-skills/`.
2. Run `production_system/bootstrap/restore.sh` (idempotent; `--check`
   verifies without changing anything). It reinstalls Blender 5.2.5 from
   the official mirror with SHA-256 verification, MPFB2 from GitHub,
   MakeHuman CC0 assets, Manim/Librosa venvs and Rapier; it reports
   license-clean model/HDRI downloads still needed (URLs in
   `asset_manifests/assets.json`).
3. Re-download local-only assets per manifest (sedan CC BY, dog CC BY,
   Poly Haven CC0 HDRI/asphalt; Z-Anatomy only if the ShareAlike decision
   is made — otherwise BodyParts3D CC BY).
4. Smoke-test: render one validation preview
   (`validation_tests/mechanics/`, PREVIEW=1) and compare against the
   benchmark numbers before production.
