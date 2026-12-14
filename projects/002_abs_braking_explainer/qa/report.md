# QA Report — 002 ABS Braking Explainer (30 s vertical)

## Output verification (ffprobe, `-count_frames`)

| Property | Target | Measured |
|----------|--------|----------|
| Duration | exactly 30.0 s | 30.000000 s |
| Frames | 1800 | 1800 (`nb_read_frames`) |
| Resolution | 1080×1920 (9:16) | 1080×1920 |
| Frame rate | native 60 FPS | 60/1 (every frame rendered individually; no duplicated 30 fps frames) |
| Codec / pixel format | H.264 yuv420p | h264 (High) / yuv420p |
| Bitrate | 15–25 Mbps | 15.10 Mbps |
| Audio | none (captions only) | no audio stream |
| File size | — | 56,641,200 bytes |
| Duplicate frames | none | 0 duplicate framemd5 hashes across all 1800 frames |
| Black segments | none | `blackdetect` found none |

## Production method (honest disclosure)

- **Blender was not used.** Blender is not installed in the production VM
  and Blender MCP therefore has no functioning Blender to connect to.
  Per the brief's fallback options, rendering uses a custom genuine-3D
  OpenGL pipeline (ModernGL + Mesa llvmpipe, OpenGL 4.5, headless Xvfb):
  procedural geometry, PBR-style GGX materials with environment
  reflections, PCF shadow mapping, HDR bloom, ACES tonemapping,
  clip-plane cross-section and 1.25× supersampling. No native
  text-to-video generation was used; every frame is a deterministic
  function of frame index from the committed source.
- Skills activated: `stylized_3d_explainer_video`,
  `voiceover_matched_visuals`, `video_postproduction_qa`.
  Manim 0.22.1 and Librosa 0.11.0 are installed and verified but were not
  forced into this project (no equations/charts; no audio track).
  Rapier physics is installed; a deterministic slip-ratio braking model
  was used instead because it gives mechanically clearer control of
  lock-up and ABS cycling. Pixel FX accents were skipped to keep the
  clean premium style lock.
- The delivered MP4 was rendered at CRF 16 and re-encoded at CRF 13
  (preset medium) to land inside the 15–25 Mbps target; `src/render.py`
  now encodes CRF 13 directly from raw frames, which reproduces the
  delivered settings without the intermediate step.

## Visual inspection performed

- Stage-2 asset gate: all six asset groups rendered and inspected
  (car three-quarter/side/front, wheel, exploded brake, sensor macro,
  HCU + cross-section, environment). Defects found and fixed: torus
  axis errors on rim/sidewall rings, tractor-like tread blocks, washed
  glass, spidery HCU pipes, neon grass, camera inside a tree canopy.
- Scene previews at 16 representative frames across all six scenes,
  iterated through nine contact sheets. Defects found and fixed:
  HCU poking through the hood in normal scenes, over-strong yellow
  highlight hiding geometry, exploded tyre occluding the brake,
  sensor hidden behind the dust shield and arch skirt (arch liner cap
  fan and body-loft section skirt both removed), lamp post crossing
  the comparison frame, final pull-back cropping the ABS car.
- Final MP4 contact sheet (every 90th frame, 20 tiles) inspected:
  problem → exploded brake → sensor + signal → HCU cross-section →
  ABS steering demonstration → two-car comparison, with consistent
  car/environment design and correct captions throughout.
- Consecutive frame strips inspected around wheel lock (f186–198),
  pad clamp (f528–540), HCU valve cycling (f1044–1056) and the
  comparison steering (f1644–1656): smooth 60 fps motion, highlight
  fades are gradual, no discontinuities, clipping or flicker observed.

## Mechanical / educational checks

- Wheel angular speed follows v/r·(1−slip); slip ramps to 1.0 at lock-up
  while the car continues sliding (scene 1), and oscillates around
  0.15 during ABS cycling (scenes 5–6) so wheels keep rotating.
- ABS pressure cycling at 6.5 Hz modulates deceleration, slip and the
  caliper highlight together; HCU valves cycle in sequence with flow
  pulses through the highlighted channel.
- The comparison uses matched initial speed and braking point; the
  non-ABS car stops before its cone (no crash), and nothing claims ABS
  always shortens stopping distance or guarantees collision avoidance.
- Captions checked for spelling and factual accuracy; all ten caption
  segments appear inside the vertical safe zone.

## Internal quality rubric (self-assessment with observations)

| Category | Score | Basis |
|----------|-------|-------|
| 3D modelling quality | 16/20 | Lofted car body/cabin, detailed wheel/brake/sensor/HCU; stylized trees and simple interior keep it below photoreal |
| Materials and textures | 8/10 | Clearcoat paint, drilled-rotor texture, procedural asphalt/grass; some flat foliage |
| Environment and lighting | 8/10 | Road markings, guardrail, lamps, hills, PCF shadows, ACES grade; sky is simple gradient + stylized clouds |
| Mechanical / scientific accuracy | 13/15 | Slip model, tone ring + sensor, valve cycling, matched comparison; HCU enlarged ~1.55× for readability |
| Animation and physics | 8/10 | Nose dive, skid marks, smoke, steering; lane change is keyframed yaw, not full tyre dynamics |
| Cinematic camera | 8/10 | Tracking, orbit push-ins, macro, X-ray orbit, elevated comparison pull-back; one fast swing into scene 4 |
| Educational storytelling | 9/10 | Six-beat structure readable without audio; captions reinforce each beat |
| Yellow highlight effects | 4/5 | Selective #FFD400 emissive + rim + bloom; locked-tyre highlight is strong by design |
| Caption quality | 5/5 | Bold, keyword-highlighted, animated, safe-zone placed, spelling verified |
| Technical output and continuity | 5/5 | Exact specs verified above; same asset code reused across scenes |
| **Total** | **84/100** | Below the 90 target mainly on modelling/environment realism within the available renderer; no known defects left unaddressed |

## Known limitations

- Stylized rather than photorealistic: foliage, sky and interior are
  simplified; glass is tinted transparency without refraction.
- Motion smoothness verified from frame strips and deterministic curves,
  not by watching at full speed.
- QA images are kept locally (git-ignored); only this report is committed.
