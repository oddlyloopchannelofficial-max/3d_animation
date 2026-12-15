# Animal modelling/animation research (2026-12-15)

## Tools
- **Rigify (bundled with Blender 5.2.5, GPL)** — metarigs: Basic Quadruped, Cat, Wolf, Horse, Shark
  (no bird in current manual list). Manual bone fitting + Generate Rig + automatic weights.
  Headless-capable via bpy operators. VERIFIED available (bundled); quadruped generation not yet
  exercised in this test because downloaded dog arrived pre-rigged.
- **Animal Animator (daalft/rigify-animal-animator)** — GitHub repo contains only LICENSE (GPL-3.0)
  + README stub, 2 commits, no code. Extension listing exists on extensions.blender.org but source
  not in repo. NOT AVAILABLE as inspectable/installable code from GitHub; do not depend on it.
- **asu37/Rigger** — GPL-3.0, Blender 4.2+ (claims tested 5.2), templates incl. Quadruped/Horse/Bird,
  retargeting, video mocap. New (Oct 2026, 2 commits, 7 stars). GUI/sidebar + click-marker workflow;
  headless use unproven. AVAILABLE BUT UNTESTED — candidate if Rigify insufficient; read code before exec.
- **sparklecatta-lang/XSXB-Mocap (QuadMocap)** — MIT. Requires NVIDIA CUDA GPU (tested RTX 5060 Ti
  16GB), CUDA PyTorch, DINOv2, plus AI image-to-video model for source footage; ~40min training on
  that GPU. INCOMPATIBLE with this VM (no GPU, 1.5 CPU, 6GB RAM).
- **Mesh2Motion** (mesh2motion.org, MIT code, CC0 rigs/animations) — browser auto-rigger with
  fox/horse/bird/fish/snake skeletons + 170 CC0 clips. Models low-poly (2-3k tris). Useful as
  animation-clip source / retarget reference, not hero mesh. AVAILABLE BUT UNTESTED (browser tool).

## Asset sources
- **afk.ai sample downloads (obtained headlessly, no account)** — https://afk.ai/auto-rig/quadruped
  - dog.glb (3.1MB): Labrador sculpt, 12.3k verts, 49-bone rig, 28 animations (Walk/Trot/Run/Idle...),
    1K PBR textures. License: CC BY 4.0, model "Labrador Dog by kenchoo" (credit required);
    animations CC0 per afk.ai. Semi-realistic, no fur. **Used for Tests D/E.**
  - horse.glb (1.7MB): 2.1k verts, palette texture, blue stylized low-poly, 56 bones, 22 animations.
    CC0. REJECTED for hero quality (cartoon); animation reference only.
- **AnimalAnimator.com gray wolf** — rigged/animated GLB + .blend, hair cards, 116 joints, 10 clips,
  "free under Attribution" (credit AnimalAnimator.com). No direct file link in page HTML
  (membership/JS-gated). REQUIRES MANUAL UPLOAD. Site is new/AI-content-heavy; verify license text
  and quality on download before production use.
- **Dire Wolf Lite (itch.io, Literock Studios)** — free commercial use, 10k tris, 2K PBR, 35-bone rig,
  idle/walk/run/bite, FBX+GLB. itch.io download flow needs browser. REQUIRES MANUAL UPLOAD.
  Note: base mesh AI-generated (Meshy) per page disclosure.
- **Quaternius** — CC0, rigged+animated animals, but stylized low-poly. REJECTED for hero quality;
  usable for background/blocking/animation reference.
- **Poly Haven** — CC0; animals essentially absent (horse statue, horse head props only, unrigged).
- **Blendkit** — realistic rigged animals exist but addon+account GUI, per-asset license; headless
  acquisition not possible. REQUIRES MANUAL UPLOAD.
- **Sketchfab** — CC-licensed realistic animals exist; download requires account. REQUIRES MANUAL UPLOAD.

## Conclusion
No free, account-free, headless-downloadable *photorealistic furred* quadruped was found. Best
obtained: semi-realistic sculpted Labrador (CC BY) + procedural fur. Zack-level hero animals need
manual downloads (Blendkit/Sketchfab/wolf above) or paid assets with approval.
