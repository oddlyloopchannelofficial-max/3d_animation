# Universal 3D Educational Production System (Master Skill V6.0)

Permanent script-to-video system for semi-realistic 3D educational explainers at
the Zack D. Films quality level (techniques only; original scripts, content and
assets — never copy a creator's videos, branding or proprietary assets).
Codebruh contributes story structure (naive build → visible failure → named
incremental fixes) and annotation grammar; the visual quality target is
semi-realistic, not toon. Validated 2026-12-15; evidence in
`~/workspace/3d_animation/production_system_v5/` (STYLE_BIBLE.md,
RESEARCH_NOTES.md, validation/) and `production_system_v6/` (human/, anatomy/,
animals/, rendering/). Repo mirror: `production_system/` in
github.com/oddlyloopchannelofficial-max/3d_animation.

## Non-negotiable rules

- Genuine code-based 3D only for the main animation: no flat 2D, slideshow,
  SVG/canvas substitutes, or text-to-video as the primary mechanism visual.
- Reject primitive hero assets. A vehicle, brake, hand, human or animal that
  reads as assembled cubes/spheres/cylinders fails the quality gate regardless
  of spec compliance. Correct proportions, subdivided bevelled meshes,
  secondary detail (seams, fasteners, wrinkles), PBR material separation.
- Never claim a tool, renderer or capability was used unless actually executed
  and inspected. Capability statuses: VERIFIED WORKING / AVAILABLE BUT
  UNTESTED / REQUIRES MANUAL UPLOAD / REQUIRES ADDITIONAL INSTALLATION /
  NOT AVAILABLE / INCOMPATIBLE. Documentation alone never verifies.
- Never present frame duplication/interpolation as native frame rate. Never
  silently downgrade resolution, duration, fps or quality; spec changes need
  user approval, with measured numbers.
- User's personal hardware is never used for rendering. Production is
  autonomous on this VM plus authorized cloud only.
- No paid assets/services without explicit user approval. No bypassing
  mandatory platform approvals. No credentials in code, commits or logs.
- Educational accuracy: no false technical claims, no invented specs or
  measurements; distinguish simplified educational representation from exact
  simulation, and say so when relevant.
- Deliver video in a chat-playable encode (~48 MB worked; 143 MB did not
  play) with any large master secondary. See video_delivery_quality_gate.

## Environment (verified 2026-12-15)

- Ubuntu 24.04, AMD EPYC, ~1.5 shared CPU cores effective, ~6 GB RAM cell
  limit, NO GPU. Python 3.12.3, Node v24.22.1, ffmpeg 8.1.2.
- Blender 5.2.5 LTS headless at
  `~/workspace/tools/blender-dl/blender-5.2.5-linux-x64/blender`
  (official mirror ftp.nluug.nl; download.blender.org 403s this VM;
  linux tar.xz SHA-256
  6a93f1316ea794dec3027129fbc05f48b368184be25a8f993dd0301a6020a204).
  Control route is direct `blender -b --python` bpy scripting.
  Blender MCP is NOT AVAILABLE as an MCP toolset here — never claim it.
- MPFB2 2.0.18 installed at
  `~/.config/blender/5.2/extensions/user_default/mpfb/`; CC0 system assets at
  `~/workspace/tools/mpfb_assets/`. Rigify bundled with Blender.
- Manim 0.22.1 (`~/workspace/tools/manim-venv`, Cairo, no LaTeX — Pango
  Text), Librosa 0.11.0 (`~/workspace/tools/librosa-venv`), Rapier
  `@dimforge/rapier3d-compat@0.19.2` (`~/workspace/tools/rapier`).
- If the VM was reset, run `production_system/bootstrap/restore.sh` from the
  GitHub repo before production (see RESTORE.md there).

## Script intake and category routing

On receiving a script: (1) understand subject + educational objective;
(2) fact-check claims; (3) list required assets; (4) route to category
playbooks below; (5) acquire/build assets; (6) storyboard beats matched to
voiceover timing (voiceover_matched_visuals); (7) look-key still; (8) preview
renders + defect correction; (9) animation; (10) annotation, captions, SFX;
(11) render; (12) QA gates; (13) GitHub source push; (14) playable MP4 in
chat. Asset/scene/shot counts come from the script, never a fixed template.

Categories and primary routes:
1. Human anatomy → realistic_human_and_anatomy skill (BodyParts3D/Z-Anatomy).
2. Human behavior/activities → MPFB2 character + procedural/Mixamo motion.
3. Medical/biological → anatomy route + Manim data inserts where exact.
4. Animals/wildlife → animal_animation skill.
5. Marine creatures → animal route; fish undulation validated (stylized model).
6. Birds/insects → animal route; bird NOT yet validated — validate first.
7. Dinosaurs/extinct → licensed model or reference modelling; state
   reconstruction uncertainty; validate before promising.
8. Engineering/machines → mechanics route (procedural internals).
9. Automotive → mechanics route; sedan/brake/HCU validation assets exist.
10. Aircraft/spacecraft → licensed model preferred; procedural internals.
11. Everyday objects → licensed model or detailed procedural; macro cutaway.
12. Physics/chemistry → mechanism demonstration + Manim inserts; Rapier when
    gravity/collision/joints must be physically true.
13. Natural disasters → environment system + simulation where feasible;
    disclose simulation limits.
14. Historical events → environment/architecture + period props; accuracy
    check against references.
15. Architecture/infrastructure → procedural architecture, real proportions.
16. Space/astronomy → HDRI/starfield, scale honesty (state compression).
17. Underwater → environment lighting preset + aquatic route.
18. Survival/environmental science → environment + human/animal routes.
19. Technology/inventions → mechanics/electronics route.
20. Cinematic mystery/documentary → continuous-camera storytelling, same
    quality bar; no presenter explaining — visuals matched to words.

## Asset acquisition rules

- Prefer, in order: existing validated library → CC0 keyless APIs (Poly
  Haven, ambientCG: HDRI/PBR/props; named User-Agent required) → CC BY
  downloadable models → reference-based procedural modelling for mechanisms
  and internals → manual-download request to user (Blendkit/Sketchfab/
  Mixamo are account/GUI-gated; give exact search terms and license checks).
- Every asset gets a manifest entry: name, source URL, creator, license,
  commercial-use terms, attribution text, format, limitations. Credits ship
  with the project; attribution text goes in the video description when the
  license requires it (e.g. CC BY sedan, dog).
- Trademark check: unbranded generic vehicles/objects only; no logos/badges.
- Never commit restricted third-party assets to the public GitHub repo:
  no CC BY-SA meshes (Z-Anatomy), no Mixamo raw files, no paid assets.
  Manifests and download scripts are committed instead.
- Imported model quality gate: inspect mesh separation and materials before
  use. A merged single-mesh model with one atlas (e.g. Grab3D brake) cannot
  be sectioned or articulated — reject for cutaway/animation, keep as prop.
- Build each recurring hero once as a named collection and instance it;
  derive wear/damage states from the base asset. Asset-library backbone is
  the consistency mechanism.

## Humans (summary; detail in realistic_human_and_anatomy)

- MPFB2 parametric humans VERIFIED: proportions, skin, eyes/brows/lashes/
  teeth, mesh hair, clothing, shoes, ~160-bone FK rig with fingers.
- CRITICAL ORDER: add rig BEFORE mhclo clothing/hair assets, or assets get
  no armature modifier and will not deform.
- Walk cycle procedural FK validated (preview); no IK foot planting yet.
  Mixamo retargeting = manual Adobe-account downloads (royalty-free
  commercial, raw files not redistributable).
- Gaps: mesh-cap hair, smooth youthful face, no facial rig tested,
  subdiv render level 1 max in 6 GB (L2 OOM), default height ~1.55 m —
  scale for adult scenes.

## Anatomy (summary; detail in realistic_human_and_anatomy)

- Production recommendation: BodyParts3D 4.0, CC BY 4.0 (attribution, no
  ShareAlike) — raw OBJ organs, needs organization work.
- Z-Anatomy atlas is better organized but CC BY-SA 4.0: monetized use needs
  attribution AND ShareAlike on adapted anatomy material; inner-ear model
  is CC BY-NC-SA — EXCLUDE from monetized videos; kidney has a component
  exception — verify before use. Never commit its meshes to GitHub.
- Verified cutaway: ghosted ribcage + translucent lungs + solid heart,
  #FFD400 outline, arrow, label. Append only needed objects via
  `bpy.data.libraries.load`; bake evaluated meshes (mirror modifiers).

## Animals (summary; detail in animal_animation)

- Validated: CC BY Labrador (rigged, 28 clips incl. Walk/Trot/Run) still +
  walk; procedural fish undulation (motion only, model stylized).
- Hair-particle fur is impractical here (>20 min/frame, invisible at
  preview density): use texture/sheen coat, hair cards, or shell texturing.
- No free account-free photorealistic furred quadruped exists; hero animals
  beyond dog need manual downloads (wolf/dire-wolf/Blendkit/Sketchfab list
  in animal skill). Rigify quadruped/cat/wolf/horse/shark metarigs bundled.
- XSXB-Mocap INCOMPATIBLE (CUDA/DINOv2). Animal Animator repo empty.
  asu37/Rigger AVAILABLE BUT UNTESTED (GUI workflow).

## Mechanics and internal visualization

- Model hero mechanisms custom with real internal components in correct
  relationships (validated: brake assembly, ABS hydraulic unit with
  solenoid pairs, galleries, accumulators, pump). Document simplifications
  in code headers and reports.
- Reveal grammar: exterior → push-through / transparent shell /
  cross-section on a named plane / exploded along fastener axes / component
  isolation → return outside to show consequence. Preserve orientation,
  scale and spatial continuity through transitions.
- Boolean cutters: FLOAT solver; EXACT fails on coplanar cutters. Section
  faces get their own material. Ghosted shells keep rim readability.
- Demonstrate numbers physically (load, pressure, speed change the scene),
  not only as text.

## Environment, materials, lighting

- HDRI (Poly Haven CC0) + sun soft shadows is the validated exterior base;
  asphalt PBR set validated. Environment v2: graded verges, ~280 instanced
  grass tufts, leaf-card trees (procedural alpha textures), hedge, guardrail,
  delineator posts. No spherical-blob trees, no flat empty stages.
- Volumetric atmosphere cubes are prohibitively slow on CPU here — use
  layering/depth cueing instead.
- PBR separation per material class (paint clearcoat, cast metal orange-peel
  bump + edge wear, glass, rubber, fabric, skin). Caliper lesson: reduce
  clearcoat, add roughness variation and pointiness wear to avoid toy look.
- Lock a look key (one approved still: HDRI, sun, AgX, exposure, ground)
  in the project manifest and reuse exact settings every scene.
- Lighting presets per subject (daylight, studio, medical, underwater,
  night, space); never one blind setup for everything.

## Camera and storytelling

- One continuous moving camera through one staged world where possible;
  open mid-action with the subject named in the first sentence; new visual
  state every 2–3 s; macro contact shots; slow/stabilize during key
  explanation; selective slow motion (0.3×–0.6×) for key mechanics.
- In-camera energy: focal-length crash zooms, noise-modifier impact shake;
  never fake zoom by upscaling. No random orbiting, no geometry clipping.
- Structure: hook → mechanism → complication ("but") → payoff; failure→fix
  build-up when the topic suits it. No presenter/CEO explaining.
- Captions 2–3 words at a time, large, narration-synced, vertical safe area;
  bold white with yellow keywords where the project spec says so.

## Annotation signature (#FFD400)

- Selective golden-yellow outline on the active component only, original
  material preserved — never solid yellow fill, never whole-vehicle glow.
  Validated implementation: emissive outline geometry (inverted hull /
  fresnel rim shells) + deterministic PIL bloom post step, because the
  Blender 5.2 compositor requires libEGL/GPU and exits headless here.
- Object-tracked 3D arrows to the exact contact surface/flow direction;
  readable component label plates in the lower safe area with leader lines;
  max 2–3 labels at once, held long enough to read at phone size.
- Labels/arrows/captions can also be composited in post (ffmpeg) where
  placement control matters; spelling exact, never rewritten.

## Sound

- Procedural SFX synthesis + ffmpeg mixing validated (ABS V4.0). Librosa for
  phrase/onset timing from voiceover; never beat-track speech; Librosa is
  not word-level alignment. Loudness-normalize and verify with a measurement
  pass. No narration/music unless requested. Sync SFX to measured voice
  timing and visual events.

## Rendering engine selection (measured; detail in rendering_optimization)

- Default: Blender Cycles CPU, AgX, OpenImageDenoise, PNG sequences with
  frame-range resume. Uncontended 1080×1920: 16 spp = 139.6 s/frame,
  32 spp = 256.2 s (sedan scene). Optimized config (4–8 spp + OIDN +
  reduced light paths + Fast GI + persistent data) is visually clean for
  bright exteriors, est. ~35–70 s/frame (~2–4× saving, estimate);
  interior/macro/glass scenes need more samples. Benchmark the real scene
  before promising; state s/frame and total estimate first.
- Local full-length math: 50 s/60 fps = 3000 frames ≈ 33–116 h local.
  Same-day local production at benchmark quality is NOT feasible; do not
  pretend otherwise.

- REJECTED with measurements: Eevee software rasterizer 595.6 s/frame;
  three.js SwiftShader ~38–42 s/frame at below-benchmark quality;
  Filament INCOMPATIBLE (no GPU/Vulkan ICD); LuxCore parity-class,
  AVAILABLE BUT UNTESTED. Rasterizers only become relevant on rented GPU.
- GitHub Actions production rendering is terms-prohibited in practice
  (excessive-usage / unrelated-activity clauses; gray leaning prohibited
  for chunked render farms). Small benchmark workflows only. Never build
  the pipeline on it; never risk the user's account.
- Preview discipline: 540×960 low-spp previews, contact sheets, inspect
  every preview PNG, fix worst defect first, iterate before finals.

## QA gates

- Asset gate: preview-inspect every hero asset/environment before animation;
  no final render on rejected assets.
- Look gate: validation stills (hero in environment, macro, annotated
  cutaway) compared against benchmark traits before full video.
- Frame gate: extract and inspect frames from the actual deliverable encode;
  ffprobe every number reported. See video_delivery_quality_gate and
  video_postproduction_qa.
- Honesty gate: report shortfalls by category; never oversell stylized as
  photorealistic; never arbitrary 95/100 without visual evidence.

## GitHub delivery

- Repo oddlyloopchannelofficial-max/3d_animation (public). Per-video project
  directory with source, reproduction instructions, dependency/license
  notes, QA report. Production system lives in `production_system/`.
- Push source/config/manifests only: never MP4s, frame sequences, caches,
  credentials, or restricted assets. Preserve all existing projects; never
  force-push or delete content. Verify remote commit after every push.
- Pushes are approval-gated; the approval card is the user's to act on.

## Attribution

Adapted principles (own words, no code/text copied) from: MIT community
skills reviewed 2026-12-13; video-shotcraft (Apache-2.0), lemomo-ai/
lemo-opuscar, Rapier, pixelfx, Blender MCP workflow principles (GPL-3.0,
principles only) reviewed 2026-12-14; tahseen-javed/zack-d-films-blender
(no license — principles only, personal directives and DAZ parts excluded)
and measured benchmark style research, 2026-12-15.

## Multi-character world + continuous Spidercam (permanent, 2026-12-15)
- Every script = complete 3D world: multiple humans/animals/birds/vehicles/buildings/environments as script requires. Never single-object restriction.
- Continuous world-traversing Spidercam: spline path, subject-to-subject travel, wide→macro→internal reveal→return, speed ramping (fast transitions, slow at educational moments with slow-motion + yellow outline/arrow/label), seamless location transitions. No orbit-one-object, no teleport, no clipping.
- Background characters/animals/vehicles/water/vegetation independently animated where story-relevant; no frozen backgrounds.
- Priority: storytelling > continuous camera > multiple subjects > natural animation > slow-motion moments > colour/materials > educational accuracy > efficient rendering. Clean semi-realistic, not extreme photorealism.
- Large-scene optimization: instancing, frustum culling, LOD, scene streaming, cached materials, baked lighting, selective visible rendering.
- Production target: 50s, 1080x1920, native 60fps, ≤120min total, ₹0, upgraded ModernGL rasterizer primary (≤1.1s/frame target), Blender asset prep/rigging, Cycles selective only.

## Zero-cost + two-hour routing (permanent, 2026-12-15)
- Budget ₹0 permanent: no paid cloud/render farms/subscriptions/models/plugins/APIs/deposits; no personal hardware; never recommend paid alternatives.
- Primary final renderer: upgraded ModernGL rasterizer (target ≤1.1s/frame, 3000f=55min render); Blender asset prep/rigging/animation; Cycles selective hero stills/thumbnails only.
- 120-min workflow: script/storyboard 5m, assets/prep 15-25m, materials/env 10m, animation/camera 15-20m, preview QA 10m (540x960 mandatory before final), render 55m, SFX/captions/QA/delivery 10m. Re-render round breaks budget.
- Human rasterizer production blocked on Blender material baking. Uncontended rasterizer benchmark still required to prove target.

## Production mode final (permanent, 2026-12-15)
- Default spec: 45s, 1080x1920, native 60fps (2700 frames), ≤120min total, ₹0, no personal hardware, continuous Spidercam, multiple humans/animals/objects/environments, intelligent slow motion, semi-realistic.
- Library-first: before every video search `3d designs/` library (INDEX.md/index.json), reuse/customize existing assets, preserve masters, save genuinely new reusable models with asset cards, update index.
- Environment assets: procedural leaf-card trees, modular houses, displaced mountains, textured road/grass in hybrid/env_assets.py (benchmark world v2 0.805s/frame avg, 1.038 worst, uncontended — within 1.1 budget; v1 primitive env 0.615). No cone trees/box houses.
- Yellow highlight = selective inverted-hull outline #FFD400 (outline.py, pixel mode), original material preserved, never tint. Sedan whole-vehicle: outline merged/large items only.
- Sequential queue only: never render multiple heavy projects simultaneously on this VM (contention inflates frame times 2-4x).
- Project metrics: record start/completion time, render duration, model reuse count, new models, quality corrections, token usage if accessible, in project QA report.
- GitHub binary GLB upload NOT AVAILABLE via authorized routes (connector text-only, no gh auth, egress blocked); preserve manifests/source/restoration; binaries local in library.
