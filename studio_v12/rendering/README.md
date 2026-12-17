# studio_v12/rendering

## Purpose
Frame rendering, segmenting, encoding playable MP4, sequential heavy-render scheduling.

## Current baseline source
V11: projects/005_yakhchal_v11, 12x300 segments, ~1500/3600 frames at 16:52 UTC 2026-12-16, ~0.8-0.94 s/frame recent. Renderer V2 bench A 1.80 / B 1.70 / C 1.96 s/frame.

Reference only — do not copy/overwrite validated code yet.

## Status
PLANNED

## Next action
Heavy rendering sequential only; wait for V11; never cut resolution/fps/geometry/lighting silently for time.
