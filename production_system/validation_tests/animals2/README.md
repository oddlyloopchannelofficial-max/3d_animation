# Animals 2 — remaining capability validation (2026-12-15)

Zero-cost only. Blender 5.2.5 headless, Cycles CPU, AgX, OIDN.
Previews 540×960 @4spp (labelled previews, not production), stills 1080×1920 @24spp.
Render times heavily CPU-contended by parallel agents (load ~10); see logs in renders/.

## Tests
- G bird flight: afk.ai CC0 sample bird (55 bones, 18 clips), Flap clip looped
  + body bob. renders/test_g_bird_flight.mp4, test_g_bird_still.png
- H reptile slither: procedural snake, shape-key travelling-wave lateral
  undulation, procedural scale bump. renders/test_h_snake_slither.mp4, test_h_snake_still.png
- I insect: Gobkit CC0 LeafcutterAnt, crawl clip.
  renders/test_i_ant_crawl.mp4, test_i_ant_still.png
- J dinosaur: Gobkit CC0 Trex, walk clip.
  renders/test_j_trex_walk.mp4, test_j_trex_still.png
- K fur: shell texturing (16 shells) vs smooth coat on CC BY Labrador.
  renders/test_k_fur_compare.png, fur_smooth_540.png, fur_shell_540.png

## Licenses
See manifest.json. afk.ai bird CC0; Gobkit models CC0 1.0; dog CC BY 4.0
(kenchoo, attribution); snake/shells original code.
Quaternius Animated Dinosaurs CC0 (low-poly, itch.io manual download) researched,
same quality class as Gobkit — not downloaded.

## Quality verdict (honest)
All downloaded bird/insect/dinosaur models are low-poly stylized (373–1,797 verts),
well below the semi-realistic benchmark. They prove rig/animation pipeline only.
Hero bird/reptile/insect/dinosaur at benchmark quality = manual download
(Blendkit/Sketchfab free CC-BY search) or detailed procedural modelling.
Snake motion + scale material are production-usable technique; body is smooth
tube (no head sculpt detail, no belly scutes geometry).

## Reproduce
for s in test_g_bird test_h_snake test_ij_ant_trex test_k_fur; do
  blender -b --python scripts/$s.py; done
ffmpeg assemble: see assemble.sh

## Measured times (CPU-contended, load ~10)
- Bird seq 28f: 854s (30.5s/f @540x960/4spp); still +187s
- Snake seq 30f: 758s (25.3s/f); still +227s
- Ant seq 30f: 610s (20.3s/f); ant total 825s
- Trex seq 30f: 592s (19.7s/f); trex total 779s
- Fur 540x960/16spp: smooth 41-62s, shell(16) 99-101s => ~1.6-2.4x cost.
  Compare still 1080x1920/24spp two dogs: 259-313s.
## Fur verdict
Shell texturing as implemented (object-space noise strand mask) does NOT beat
smooth coat: flat clay look, texture/eyes covered, muzzle artifacts, 1.6-2.4x
render cost. Production route stays texture/sheen coat; shells only if rebuilt
with UV strand texture, face exclusion, shorter length. Hair cards from manual
downloads remain the benchmark fur route.
