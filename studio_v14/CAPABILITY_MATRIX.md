# V14 Capability Matrix — 60 Questions (2026-12-17)

Classifications: VERIFIED_WORKING / WORKING_WITH_LIMITATIONS / NOT_SUPPORTED /
NOT_YET_TESTED / BLOCKED. Evidence: studio_v14/tests_visual/RESULTS.md,
asset_manager/test_results.json, tests_production/test_results.json,
V12 QUALITY_GATES.json. No invented scores; zero HERO-approved assets.

## Asset access
1. Entire GitHub library access — WORKING_WITH_LIMITATIONS. Index 750 entries read at pin ba902f3d; download-on-demand only, not bulk-mirrored. 383/700 revised, zero HERO.
2. Download binary GLB directly — VERIFIED_WORKING. Pinned-SHA raw route; MEC_021_Spring 85,056B downloaded+verified V14; 16+17 assets prior.
3. Auto-discover subfolders — VERIFIED_WORKING. asset_manager search over index categories.
4. Read index/manifest — VERIFIED_WORKING.
5. Newest validated version — WORKING_WITH_LIMITATIONS. Version/status fields used; "validated" = index status, no hero tier exists.
6. SHA-256 verify — VERIFIED_WORKING. All downloads + cache registry; 1 mismatch found (BLD_021_Workshop) flagged.
7. Import GLB textures/rigs/animations — VERIFIED_WORKING. glb_loader_v3 + Blender; humans 20 joints/5 clips, camel 16 joints.
8. Import manually uploaded assets — VERIFIED_WORKING (simulated intake GLB+ZIP; real user upload NOT_YET_TESTED).
9. Formats genuinely supported — GLB/GLTF/.blend VERIFIED_WORKING; FBX/OBJ/USD/USDZ WORKING_WITH_LIMITATIONS (OBJ no rig; USD action lost; FBX bone count changes); ZIP/PNG/JPG/PBR/HDR/EXR inspection VERIFIED_WORKING. DAE NOT_SUPPORTED (Blender 5.2.5).
10. Extract/import ZIP — VERIFIED_WORKING (zip-slip guard).

## Asset modification
11. Modify geometry — WORKING_WITH_LIMITATIONS. Scale/orientation/combine verified; procedural rebuilds (mountains/palms/ice); fine mesh sculpting NOT_YET_TESTED.
12. Improve textures/materials — WORKING_WITH_LIMITATIONS. PBR swap verified (sand on matka); camel fur material; atlas textures break in loader for dog/bird.
13. Repair human anatomy — WORKING_WITH_LIMITATIONS. Cap replaces chef turban, beard lighter but still mask-like; MPFB2 route exists. Not hero close-up.
14. Modify animal anatomy — WORKING_WITH_LIMITATIONS. Camel muzzle overlay/fur; feet still shoe-like, pale.
15. Add/repair rigs — WORKING_WITH_LIMITATIONS. Rigify metarigs available headless (V6); repair of broken library rig NOT_YET_TESTED.
16. Create/retarget skeletal animation — WORKING_WITH_LIMITATIONS. Human→human same-skeleton retarget verified (18/20 bones moved, GLB re-imports); cross-species NOT_SUPPORTED; procedural presets walk/run/turn/sit/bend.
17. Fit clothing to characters — WORKING_WITH_LIMITATIONS. Host-authored garments only; other-host fit not claimed; robe weave strong.
18. Repair missing textures — VERIFIED_WORKING (detect+placeholder repair, flagged for artist).
19. Correct scale/orientation — VERIFIED_WORKING (node scale verified; accessor bounds caveat documented).
20. Combine assets into scene — VERIFIED_WORKING (matka+amphora 42,816 tris exact; multi-asset scenes in all tests).

## Animation
21. Walk naturally — WORKING_WITH_LIMITATIONS. Foot contact measured (stance toe y=0.0101m const, swing 0.0538m); still stylized.
22. Run/sit/stand/bend/turn — WORKING_WITH_LIMITATIONS. Presets in TEST02/04.
23. Pick up/carry/place — WORKING_WITH_LIMITATIONS. Carry-IK grip TEST03.
24. Hand-object accuracy — WORKING_WITH_LIMITATIONS. Palms under block; fine finger grip not hero.
25. Character interaction — WORKING_WITH_LIMITATIONS. TEST18 3 humans+dog+camel.
26. Clothing deformation — WORKING_WITH_LIMITATIONS. Skinned garments, no cloth sim; clipping possible.
27. Animal anatomy movement — WORKING_WITH_LIMITATIONS. Camel pacing 0.59m/s matched, dog Walk/Trot; fish FAIL.
28. Birds fly — WORKING_WITH_LIMITATIONS. Real bird GLB Flap clip; plain material.
29. Fish swim — NOT_SUPPORTED at quality (procedural ellipsoid cartoon, TEST08 FAIL; no fish GLB in library; manual asset needed).
30. Mechanical components — VERIFIED_WORKING (ratio-correct gears, crank/piston pump TEST16; ABS/HCU prior).
31. Prevent foot sliding/floating — WORKING_WITH_LIMITATIONS. Root-speed matching + measured contact; no full IK foot-lock proof.
32. Character-environment contact — WORKING_WITH_LIMITATIONS. Blob+cast shadows, AO; ground contact measured for walk.

## Cinematography
33. Continuous physical camera — VERIFIED_WORKING (spidercam spline TEST14).
34. Spidercam shots — WORKING_WITH_LIMITATIONS (2.13s/frame heaviest).
35. Wide↔macro — VERIFIED_WORKING.
36. Depth of field — VERIFIED_WORKING (DOF pull TEST14; V12 T09).
37. Slow motion — VERIFIED_WORKING (segment in TEST14; native frames).
38. Smooth transitions — WORKING_WITH_LIMITATIONS (cutaway sweep; scene cuts supported).
39. Spatial continuity — WORKING_WITH_LIMITATIONS (single world; identity varies by asset).
40. Track moving subjects — VERIFIED_WORKING.

## Educational visualization
41. Animated cutaways — WORKING_WITH_LIMITATIONS (TEST15 sweep, interior dark).
42. Internal mechanical reveal — VERIFIED_WORKING (HCU/ABS prior + TEST16).
43. Human anatomy — WORKING_WITH_LIMITATIONS (Z-Anatomy CC BY-SA / BodyParts3D CC BY license choice open; ghost cutaway verified V6).
44. Yellow outlines #FFD400 — VERIFIED_WORKING (inverted-hull, material preserved).
45. Arrows/labels — WORKING_WITH_LIMITATIONS (legible, small in TEST17).
46. Animate scientific processes — WORKING_WITH_LIMITATIONS (ice growth sheet, heat arrows; accuracy-checked).
47. Transparent/exploded views — VERIFIED_WORKING (V6 exploded, ghost anatomy).
48. Sync graphics with narration — VERIFIED_WORKING (cue times in shot timeline; TEST19).

## Rendering and production
49. Native 1080×1920/60fps — VERIFIED_WORKING (all V14 tests 180f/3.000s counted; V11 3600f).
50. 16:9 — VERIFIED_WORKING (prior 1920×1080 projects; renderer resolution-parametric).
51. Complete 60s video — VERIFIED_WORKING (V11 60.000s; quality stylized).
52. Longer via scenes — WORKING_WITH_LIMITATIONS (segment rendering; NVIDIA route separate).
53. Sync recorded voiceover — VERIFIED_WORKING (TEST19: 5/5 boundaries 0.000s error synthetic; real voice segmented; Tamil 11 shots/60s; no ASR — transcript alignment, word cues proportional).
54. Captions from transcript — VERIFIED_WORKING (SRT round-trip exact Tamil+English; burn-in shaping correct, ≤22 chars/line).
55. SFX/music integration — WORKING_WITH_LIMITATIONS (procedural SFX prior; ducking; legally reusable only; optional per V14 §23).
56. Resume interrupted render — VERIFIED_WORKING (TEST20 exact 13/120 frames re-rendered, corrupt detected, config-hash guard; V11 f3300 precedent).
57. Playable MP4 export — VERIFIED_WORKING (H.264 yuv420p faststart, ffprobe).
58. Reproducible source — VERIFIED_WORKING (studio source + manifests; binaries local, index-pinned).
59. Preserve improvements between conversations — WORKING_WITH_LIMITATIONS (workspace+skills+GitHub; push approval-gated).
60. No personal laptop / ₹0 — VERIFIED_WORKING.

Summary: VERIFIED_WORKING 27 · WORKING_WITH_LIMITATIONS 32 · NOT_SUPPORTED 1 (fish quality; DAE) · BLOCKED 0.
