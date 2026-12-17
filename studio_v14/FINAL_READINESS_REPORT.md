# V14 Final Studio Readiness Report — 2026-12-17

## Decision: READY_WITH_DOCUMENTED_LIMITATIONS
System capabilities essential for first Yakhchal production all work
(27 VERIFIED_WORKING, 32 WORKING_WITH_LIMITATIONS, 1 NOT_SUPPORTED fish).
Visual quality remains stylized semi-realistic, NOT Zack-benchmark, zero
HERO assets. Full production render must still pass preview gate + user
verdict on V14 clips, and starts only after user voiceover + authorization.
If user requires hero close-up quality, decision becomes
NOT_READY_FOR_PRODUCTION until manual hero assets supplied (list below).

## §38 items
1. 60 questions: CAPABILITY_MATRIX.md.
2. Verified: binary GLB pinned-SHA+SHA256, index search, import pipeline,
   formats, retarget same-skeleton, spidercam/DOF/slow-mo, cutaway,
   outline/arrows, native 1080×1920/60, voiceover sync, captions SRT,
   render recovery, MP4 export, ₹0/no personal hardware.
3. Limited/unsupported: hero human face/beard, camel feet/pale, dog/bird
   atlas texture, fish FAIL (no asset), mountains pale, ice boxy,
   clothing host-only, no cloth sim, no ASR, USD action loss, DAE unsupported.
4. Library: codex-v8-studio-01 pin ba902f3d, 750 entries, 383/700 revised,
   zero HERO, branch still advancing (do not chase tip mid-production).
5. Auto import: MEC_021_Spring downloaded+SHA verified; 34 cached, 1 mismatch
   BLD_021_Workshop flagged do-not-use until investigated.
6. Manual import: simulated GLB+ZIP intake PASS; real user upload untested.
7. Visual tests: 18 clips ~/workspace/your_files/V14_TEST_01..18, all
   3.000s/1080×1920/60fps/180f silent; 17 PASS_WITH_LIMITS, TEST08 fish FAIL.
   Overview: tests_visual/previews/overview_01-18.png.
8. Before/after: tests_visual/previews/before_after_01/05/09/10/12.png.
   Environment V12 FAIL → V14 PASS_WITH_LIMITS (ridged mountains, dunes,
   curved palms). Adobe small-course bricks. Ice no plank. Camel fur/muzzle.
9. Animation: walk/run/turn/sit/bend, lift/carry IK, foot contact measured
   (stance 0.0101m, swing 0.0538m), camel pacing 0.59m/s, dog/bird clips.
10. Performance: V14 tests 0.75–2.13 s/frame; V12 bench 1.388; planning
    60s render ~65–105 min estimate; 2h total needs ≤1.50 s/f avg.
11. Recovery TEST20 PASS: exact missing/corrupt detection, 13/120 re-rendered.
12. Voiceover TEST19 PASS: boundary error 0.000s synthetic, real voice
    segmented, Tamil timeline+SRT exact, burn-in shaping correct.
13. Manual assets (consolidated): ice tools set, turban/headscarf, true ice
    PBR, desert-night HDRI, historical Persian hero human; hero palm/camel/
    fish only if close-ups scripted. Specs: asset_manager/MANUAL_ASSET_REQUEST_TEMPLATE.md.
14/15. GitHub: studio branch push — see STUDIO_PROGRESS.md for SHA/state.
16. Recovery: documentation/README.md + RECOVERY_GUIDE.md; skills in
    ~/workspace/custom-skills/ (studio_v12_3d_production etc.).
17. Blockers: none technical; quality blockers = hero assets + user verdict.
18. Decision above. Audio reconciliation: V14 §22–24 (user voiceover,
    optional SFX/music, captions) supersedes visual-only override on 3D
    route when voice supplied; tests silent/no-text otherwise.

Next: user verdict on V14 clips → supply script+voiceover → preview gate →
production. Do not start full Yakhchal render before that.
