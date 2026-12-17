# Known Limitations (V14 draft, from V12 evidence — 2026-12-17)

Draft for workstream C scope; visual-quality items summarise V12/V11 records
and must be re-confirmed against V14 hero-correction results before quoting
to the user as current.

## Visual quality (V12 gate: FAIL for production, 0 hero-approved)

- Environment was the failing layer (TEST_06 FAIL): cone mountains, cartoon
  palms, flat sand in V11; V14 correction in progress (other workstream).
- Humans: robe-cone bodies, minimal faces, imprecise hand grip on props
  (V11); face/turban/beard and clothing deformation under correction.
- Camel and architecture adobe scale below hero quality at V12.
- Ice/water read as boxy translucent slabs (V11); macro test still stylized.
- Overall look is stylized semi-realistic, **not** Zack D. Films level and
  not photoreal. Spec compliance (60 s/1080×1920/60 fps) ≠ quality bar.
- Yellow outline can read as a neon strip if overused (V11 review).

## Rendering / performance

- 0.64–2.04 s/frame measured spread; sustained hero/DOF work breaks the
  2 h target (see `rendering/PERFORMANCE_REPORT.md`).
- Cycles unusable for production on this VM (139.6 s/frame @16spp).
- Concurrent renders slow each other ~3×; sequential only.
- No GPU, ~1.5 vCPU, 6 GB RAM; ₹0 — no cloud escape hatch.

## Audio / captions

- Sync is pause-based segmentation, not ASR/forced alignment; word cues are
  proportional estimates. Music under voice degrades segmentation.
- No suitable free Tamil TTS: voice must be user-supplied (CapCut/Clipchamp).
- Burned Tamil captions depend on libass shaping (verified on a test frame;
  re-verify per font/size). Sidecar SRT is authoritative.

## Process

- GitHub pushes need fresh user approval each time; approvals time out
  while the user is offline after 22:00 IST — batch requests before then.
- Library is concurrently improved by ChatGPT Work: isolated files/branch,
  never overwrite; assume no asset hero-approved without inspection.
- Commercial-use permission for platform-generated video remains
  NOT VERIFIED internally (do not raise unless the user asks — standing
  instruction 2026-12-15).
