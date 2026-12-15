# Production System V5 — Semi-Realistic 3D Explainer Style Bible

Benchmark: Zack D. Films quality level (techniques only; original content, scripts,
branding and assets — never copy their videos). Research date: 2026-12-15.
Evidence: catalogues, measured Shorts studies (51-119 videos), transcripts,
job listings, one contract animator portfolio. No official breakdown exists;
software claims separated into confirmed / one-animator / inference.

## What the benchmark actually is

Stylized realism, not photorealism and not low-poly: correct real-world
proportions, smooth subdivided surfaces, bevelled edges, secondary detail
(seams, fasteners, wrinkles), PBR material separation, bright clean lighting
with soft/contact shadows, one continuous moving camera through one 3D world,
macro contact shots, layered internal construction revealed by push-through /
cross-section / transparent shell / exploded separation, physical demonstration
instead of diagrams, one idea per sentence, new visual state every 2-3 s,
minimal annotation, payoff ending with no outro.

Format norms: vertical 9:16, 21-59 s (median ~31-34 s), 66-100 narration
words at 2.6-3.0 words/s, subject named in first sentence, "If/When" mid-action
opening, "But" complication around 10 s, essentially no CTA.

## Pipeline evidence

- Company-confirmed: contract 3D generalists, Blender proficiency a major plus,
  character animation, camera, look-dev, shaders, simulations; 9:16, 20-45 s clips.
- One animator's pipeline: Blender main, Cascadeur character physics, BlenderKit
  assets, After Effects finishing, EmberGen FX, Flamenco render management,
  scene/compositing templates, royalty-free + custom modelling, Python automation.
- Renderer (Eevee vs Cycles) is NOT publicly confirmed. Do not claim Cycles.

## Non-negotiable quality rules (V5)

1. No primitive hero objects. Detailed meshes: correct silhouette, bevels,
   panel gaps, fasteners, secondary forms. If a wheel/brake/hand/vehicle reads
   as assembled primitives, it fails regardless of resolution or fps.
2. Real proportions first; exaggerate scale for readability only after.
3. Layered internal construction: anything opened on camera has real internal
   components in correct mechanical relationships (e.g. brake: tire/hub outside;
   rotor, pads, caliper, pistons, fluid passages, sensor, wiring inside).
4. Environment grounding every scene: ground, sky/HDRI, props, contact shadows.
   No floating objects in black void. Two modes: clean studio gradient, or
   contextual scene with subordinate background.
5. PBR material separation: paint clearcoat, rubber matte/deformable, steel
   reflective with edge wear, cast iron rough, plastic specular, skin/tissue
   subsurface-looking. Texture detail where camera gets close (rotor machining
   marks, pad texture, tire tread).
6. Bright lighting: HDRI or three-point studio, soft shadows, AO in recesses,
   rim separation, consistent exposure inside and outside cutaways.
7. One continuous world; camera travel instead of hard cuts (benchmark: often
   zero hard cuts, new view every ~3 s via push-in/orbit/scale change).
8. Opening frame already in motion, mid-action, title promise visible.
9. Macro contact shots at the exact force/fluid/friction point.
10. Orientation-preserving cutaways: enter through surface, keep landmarks,
    animate process, return outside to show consequence.
11. Physically plausible contact; material-specific motion; slow motion only
    at decisive impact/reveal; secondary motion so frame never feels frozen.
12. Captions 2-3 words at a time, large, low-center, narration-synced.
13. User annotation layer (not benchmark-native, keep selective): yellow glowing
    outline on active component only, material preserved; 3D-tracked arrows to
    exact contact/flow; max 2-3 component names, held long enough to read.
14. Numbers demonstrated physically (load/speed/pressure change the scene).
15. Sound: consistent narrator, continuous music bed well under voice
    (~19 LU below in samples, ~105 BPM plucked), sparse physically matched SFX.
16. End on payoff. No outro/logo/CTA sequence.

## Asset strategy

Detail budget on hero subject, contact point, internal mechanism. Library/CC0
assets for environment, HDRI, PBR textures, props. Custom modelling for hero
mechanisms. Record per-asset license; avoid branded vehicle designs
(trademark risk in monetized video regardless of asset license).

Verified sources (2026-12-15):
- Poly Haven: CC0 everything, keyless API, 1003 HDRIs / 876 textures / 522
  models. Props only — no hero vehicle, no brake parts.
- ambientCG: CC0, keyless API, 2062 materials / 440 HDRIs / 34 models.
- Blendkit (ex-BlenderKit): 24k free models incl. likely vehicles, Royalty
  Free or CC0 per asset, but addon+account, GUI-oriented, no public API.
  Human-in-the-loop pre-download only; check license per asset.

## QA gates

Contact-sheet review (geometry, materials, lighting, composition, annotation
tracking, continuity), macro-frame inspection at every cutaway/contact,
benchmark-trait comparison (silhouette, material response, lighting,
environment density, camera distance, internal detail), explicit limitation
reporting instead of primitive substitution.
