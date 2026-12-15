# Animal Modelling and Animation (V6.0, validated 2026-12-15)

Specialized skill under the universal master skill
(stylized_3d_explainer_video). Evidence:
`~/workspace/3d_animation/production_system_v6/animals/`
(README.md, RESEARCH.md, manifest.json, scripts/, renders/).

## Validated assets

- Labrador dog: rigged (49 bones), 28 animation clips (Idle/Walk/Trot/Run/
  Sit/Lie_Down/Howl/Bark/Jump/Pounce/Sneak/Tail_Wag…), 12,326 verts.
  Model CC BY 4.0 (kenchoo) via afk.ai, animations CC0 per afk.ai —
  commercial use with attribution.
  https://afk.ai/auto-rig/quadruped (direct: https://afk.ai/auto-rig-models/dog.glb)
  Limitations: no fur, 1K textures, oversized scale (normalize in script),
  smooth coat. Test D still + Test E walk (diagonal gait, plausible foot
  contact) VERIFIED WORKING. Fix camera framing (head cropped in test).
- Horse (afk.ai, CC0): blue stylized low-poly — REJECTED for hero use,
  animation reference only.
- Fish: procedural lathe body + fins + 4-bone travelling-wave undulation.
  Swimming motion VERIFIED; model is stylized, NOT production quality —
  hero aquatic creatures need a licensed model or detailed modelling.

## Hard limits (measured)

- Hair-particle fur: >20 min/frame contended and invisible at preview
  density — impractical on this VM. Use texture/sheen coat, hair cards
  (from manual-download models), or shell texturing.
- No free, account-free, headless-downloadable photorealistic furred
  quadruped exists. Beyond the dog, hero animals are manual downloads.
- XSXB-Mocap INCOMPATIBLE (CUDA GPU + DINOv2 + AI video). Animal Animator
  GitHub repo is empty. asu37/Rigger AVAILABLE BUT UNTESTED (GUI workflow).
- Rigify is bundled with Blender (quadruped/cat/wolf/horse/shark metarigs)
  for rigging manual-download meshes — AVAILABLE BUT UNTESTED here.

## Manual download list (exact; verify license on download)

1. Male Gray Wolf rigged animated (.blend/GLB, hair cards, 116 joints,
   10 clips) — https://animalanimator.com/free-3d-male-gray-wolf/
   Free under attribution (credit AnimalAnimator.com); membership/JS gate.
2. Dire Wolf Lite — https://literock-studios.itch.io/direwolf-lite
   Free commercial use, credit appreciated; 10k tris, 2K PBR, rigged+
   animated; AI-generated base mesh disclosed by creator.
3. Blendkit — https://www.blenderkit.com/ search "rigged wolf / rigged dog /
   rigged horse / rigged lion", filter free, per-asset license + trademark
   check; addon+account GUI only.
4. Sketchfab — https://sketchfab.com/ search "rigged wolf cc-by /
   realistic dog rigged downloadable"; account required.
5. Mixamo animals/humans — Adobe ID; royalty-free commercial, no raw
   redistribution.

## Animation rules

- Species-specific gait, never one generic rig/motion for all: quadruped
  walk/trot/gallop leg coordination, body bob, head/tail secondary motion,
  breathing; bird wing fold/flap/takeoff/landing (NOT yet validated —
  validate before promising); aquatic undulation + fin motion; reptile
  slither/crawl; insect leg coordination. Research real locomotion first.
- Prefer retargeting licensed clips (dog clips validated via NLA) over
  inventing motion; procedural keyframes when no clip exists, with
  foot-contact and weight-transfer checks on contact sheets.
- Never primitive sphere/cylinder animals as final assets. Species
  proportions, face, eyes, teeth, limb structure must read correctly at
  macro distance; if the obtainable model cannot, say so and request the
  manual download instead of shipping a substitute.
- Extinct animals: scientific references, state reconstruction uncertainty.
- Render economics apply (see rendering_optimization): preview 540×960
  low-spp, inspect frames, finals via optimized Cycles or approved cloud.

## Round 2 validation (2026-12-15)
- Bird flight: afk.ai CC0 bird (55 bones, 18 clips) flap VERIFIED pipeline; low-poly stylized, below benchmark hero quality.
- Snake: procedural travelling-wave undulation + scale bump VERIFIED technique; smooth tube body, no head sculpt.
- Insect: Gobkit CC0 LeafcutterAnt crawl VERIFIED pipeline, low-poly. Gobkit (gobkit.com) = CC0 source for ant/eagle/trex.
- Dinosaur: Gobkit CC0 Trex walk VERIFIED pipeline, low-poly stylized.
- Fur shell texturing REJECTED as implemented: flat clay, covers texture/eyes, 1.6-2.4x cost, worse than smooth coat. Production: texture/sheen coat; hair cards from manual downloads for benchmark fur.
- Hero bird/reptile/insect/dinosaur/wild animals: REQUIRES MANUAL UPLOAD (Blendkit/Sketchfab free CC-BY) or detailed procedural modelling.
