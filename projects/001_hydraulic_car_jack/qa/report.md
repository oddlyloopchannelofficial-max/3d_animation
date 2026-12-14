# QA Report — 001 Hydraulic Car Jack (25 s)

## Output verification (ffprobe, `-count_frames`)

| Property | Target | Measured |
|----------|--------|----------|
| Duration | exactly 25.0 s | 25.000000 s |
| Frames | 750 | 750 (`nb_read_frames`) |
| Resolution | 1920×1080 (16:9) | 1920×1080 |
| Frame rate | 30 fps | 30/1 |
| Codec / pixel format | H.264 yuv420p | h264 / yuv420p |
| Audio | none | no audio stream (video stream only) |
| File size | — | 21,321,363 bytes |

## Visual inspection performed

- Preview stills rendered and inspected before the full render at frames
  30, 60, 150, 200, 232, 270, 315, 335, 420, 455, 490, 575, 620, 660,
  685, 720, 745. Defects found and fixed across three iterations:
  wheel-arch disc occluding wheels, black window (frame drawn over pane),
  force arrow too small, floor/wall tones, exploded-view framing,
  check-valve balls hidden inside the fluid channel, lever/input-arrow
  overlap, garage walls ending inside the frame, ceiling fixtures
  cropped at frame edge, lift amount too subtle.
- Final MP4 contact sheet (every 30th frame, 25 tiles) inspected:
  problem → jack roll-in → exploded view → cross-section pumping with
  falling reservoir / rising main fluid → practical lift with wheel
  droop → hero reveal. Car and jack geometry, colours and environment
  are consistent across scenes (same model code reused).
- Transition frames inspected around every boundary
  (116/119/120/123, 236/239/240/243, 386/389/390/393, 536/539/540/543,
  686/689/690/693) plus final frame 749: 8-frame cross-dissolves are
  clean, no repeated or corrupted frames, no geometry morphing,
  duplication or flicker observed in sampled frames.
- Mechanical checks: saddle stays in exact contact with the sill point
  during the lift (arm angle solved from sill height each frame); lift
  increments only on handle down-strokes; check-valve balls open on the
  correct stroke (suction vs delivery); fluid particles flow
  reservoir→pump on suction and pump→main cylinder on delivery;
  large piston rises in small steps per pump (Pascal's principle,
  no energy creation implied); nobody under the vehicle.

## Honest limitations

- **Blender was not used.** Blender is not installed in the production
  VM (verified: no binary). Per the brief's fallback clause, rendering
  uses the shared custom code-based 3D engine (`shared/engine3d`):
  genuine procedural 3D geometry, perspective camera projection,
  per-face Lambert + Blinn specular lighting, planar soft shadows and
  1.5× supersampled anti-aliasing. It is not Cycles/Eevee quality:
  shading is flat per face (smoothness comes from geometry density),
  shadows are planar projections onto the floor only, and there is no
  global illumination, refraction or motion blur.
- The cross-section is a cutaway visualization of the same mechanism
  (front half of the cylinders removed), not a boolean cut of the
  floor-jack model; proportions are enlarged for readability and the
  force arrows are symbolic, not to scale.
- Motion smoothness was verified from sampled frames and deterministic
  easing curves, not by watching the video at full speed.
- QA images (contact sheet, transition frames, previews) are kept
  locally and git-ignored; only this report is committed.
