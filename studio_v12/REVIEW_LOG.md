# V12 Review Log

Seeded 2026-12-16 at V12 start. Heavy render (V11) running on VM; this scaffolding is non-render, CPU-light work.

## Entries
- 2026-12-16 V10 Yakhchal delivered (45s, V10 spec): user-judged ~62/100, low-poly game look despite spec compliance. Verdict: not professional standard.
- 2026-12-16 Quality V2 tests A (human carrying ice 4s) / B (yakhchal environment 5s) / C (ice/water macro 4s): self-assessed ~72-76/100, still stylized, not Zack D. Films benchmark. Bench A 1.80 / B 1.70 / C 1.96 s/frame.
- 2026-12-16 V11 60s remake in production/rendering at V12 start (~1500/3600 frames at 16:52 UTC, ~0.8-0.94 s/frame recent, 12x300 segments). Outcome pending; do not prejudge.
- 2026-12-16 V12 studio commissioned: scaffolding + checkpoints created (this directory). No validated code copied/overwritten; baselines referenced.
- No asset is HERO_APPROVED yet (see ASSET_MANIFEST.json). 95/100 aspirational only; no invented scores.

## 2026-12-16 evening — Phase 1-2
- Renderer V2 baseline preserved in renderer/baseline_v2/; audit: competent forward rasterizer, not PBR/post pipeline (no depth buffer, no IBL, no normal/rough maps, VAO id() cache bug, dual Material classes, outline hook unimplemented, female human material-index bug). See renderer/RENDERER_AUDIT.md, character/HUMAN_CLOTHING_AUDIT.md.
- BINARY ACCESS UNBLOCKED: raw.githubusercontent pinned-SHA + git sparse + connector base64 all work; repo publicly readable. 4 assets verified size+SHA256 vs index at commit 3e1715f2: HUM_IND_030, BLD_021_Workshop, ANM_043_Snake, MAT_025_Terracotta. Branch advancing live (V9.3 batch 25, 190/700 at last check). Zero hero approvals in library. See asset_import/BINARY_ACCESS_REPORT.md.
- V11 render ~2400/3600 frames, recent 0.908 s/frame. Heavy rendering remains sequential.

## 2026-12-16 17:28 UTC — V11 interruption + V12 code complete
- Service restart killed V11 render at segment 11 (3300/3600, segs 0-10 complete). V11 agent inactive ~2h. Coordinator resumed V11 segment 11 + assembly via resumable script (evidence-based, sequential slot).
- Renderer_v3 implemented + unit 45/45 + 64x64 GL smoke 12/12 (MRT depth AO/DOF, real #FFD400 hull outline, instancing, culling, shadow snapping, GLB loader v3 with name-based materials + track pre-extract). Costs ESTIMATE only.
- Character/clothing v3 implemented, unit 62/62: Persian robe/tunic shared-pose skinning (identical 20-joint skeleton), turban sized from head bounds 0.22m, palms-up carry IK, capped continuous sleeves/trousers. MPFB walk possibly time-reversed — verify visually.
- 12 Yakhchal candidates downloaded pinned e29eb98a (268/700), SHA verified, provisional classes, no HERO. Windcatcher house 2,976 tris = background only; dome stays procedural.
- Capability tests 01-10 scene builder dry-run OK (33k-258k tris/test), nothing rendered yet. Next: V11 finish -> previews test08/01/04... closed-loop.

## 2026-12-17 — Phase 9-10 capability tests executed (closed loop)
- Previews 08->01->04->03->05->06->07->02->09->10, 4 rounds, every sheet inspected. Rounds archived quality_control/previews/ (round1_fallback, round2_shadowbroken, round3_overexposed, final, clip_frames, comparison_V2_vs_V12.png).
- ROOT CAUSES FIXED: (1) character adapter never matched character_v3 API -> silent torn-GLB fallback; rewired real adapter + carry block_matrix. (2) Shadow map compare_func default "<=" sampled via sampler2D -> whole scene shadowed; set compare_func="" (also explains V2 shadow weakness). (3) Bloom black square = NaN from pow(negative) Fresnel; clamped + isnan guard. (4) grid_box winding vs axis orientation. (5) Legs hidden with default clothes (twill/veshti kept as trousers). (6) Garment tint cannot re-hue blue/teal weave -> fabric texture in robe_color. (7) Turban/beard covered face -> raised/shrunk/shortened. (8) AO full-res bilateral 0.66s/frame -> quarter-res fused into composite 0.008s.
- Verdicts: 08 PASS; 01,02,03,04,05,07,09,10 PASS_WITH_LIMITS; 06 FAIL (cone mountains, dune arches, cartoon palm). No HERO_APPROVED asset. Detail QUALITY_GATES.json / CAPABILITY_MATRIX.json.
- All 10 clips rendered 1080x1920 native 60fps, ffprobe verified, frames extracted+inspected (02/04 re-rendered twice for framing/blanket). ~/workspace/your_files/V12_TEST_XX_*.mp4 (1.5-6.7MB).
- Bench test09 profile_sync 24f: mean 1.388 median 1.385 p95 1.666 s/frame; 3600f ESTIMATE 83.3min. vs V2 1.70-1.96. Lighting locked: AO on, shadow 1536, blob keep.
- Unit tests after fixes: renderer 45/45, character 62/62.
- 60s production NOT started, GitHub NOT pushed (per instruction). Quality gate does NOT justify 60s: stylized, below Zack benchmark; user clip verdict required.

## V13 hero correction — 2026-12-17
- Studio push DONE: branch muse-studio-v12 created from muse-yakhchal-005 b0f6cb2c, commit 9e6e296565fb0bf890ba43e0e0f62f58ea9985b7 (52 text files, verified head). User approved.
- Library sync: codex-v8-studio-01 tip ba902f3dacc5 (2026-12-17 08:30 UTC), PROGRESS 383/700 initial upgrades (368 claim superseded), zero hero approvals. Index snapshot asset_import/asset_index_latest.json.
- Visual-only override applied to test harness: labels disabled (arrows/outlines only), encode -an (no audio track).
- Workstreams: human/clothing/animation, environment/architecture/ice-water/camel, asset sync/classify. Renders sequential after integration.

## V13 hero tests rendered 2026-12-17
- 10 clips silent/no-audio/no-text, 1080x1920/60fps ffprobe verified, your_files/V13HERO_TEST_01..10. Render mean 1.08-2.19 s/frame; 60s extrapolation ~95-130min render (labelled estimate).
- Verdicts: 08 PASS; 01-07,09,10 PASS_WITH_LIMITS (06 upgraded FAIL->PASS_WITH_LIMITS: cone mountains/cartoon palms eliminated, mountains still pale/pointy, sand pattern visible). Hero-approved 0. Gate: 60s NOT started.
- Fixes during rounds: snowline bare-desert, camel saddle/matka removed, cutaway inner-shell/soil/pit/beams clip, interior emissive lift, mountain height/color.
