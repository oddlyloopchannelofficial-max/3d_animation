# Animal modelling/animation validation (V6.0, 2026-12-15)

Blender 5.2.5 LTS headless, Cycles CPU, AgX, denoise. See RESEARCH.md + manifest.json.

## Reproduce
B=~/workspace/tools/blender-dl/blender-5.2.5-linux-x64/blender
$B -b --python scripts/test_d_dog_still.py            # 1080x1920 32spp still (-- --preview for 540x960)
$B -b --python scripts/test_e_dog_walk.py             # 24 frames 540x960 8spp, Walk action via NLA
$B -b --python scripts/test_f_fish_swim.py            # 18 frames procedural fish undulation
ffmpeg -stream_loop 1 -framerate 24 -i renders/walk_frames/frame_%04d.png -c:v libx264 -pix_fmt yuv420p renders/test_e_dog_walk.mp4
ffmpeg -stream_loop 2 -framerate 24 -i renders/fish_frames/frame_%04d.png -c:v libx264 -pix_fmt yuv420p renders/test_f_fish_swim.mp4

## Results (all renders CPU-contended by parallel agents; uncontended V5 benchmark 256s/frame @1080x1920 32spp)
- Test D still: renders/test_d_dog_still.png — 1126.8s contended. Semi-realistic Labrador
  (CC BY 4.0 kenchoo via afk.ai), HDRI environment. No fur; flat grass ground; nose near frame edge.
- Test E walk: renders/test_e_dog_walk.mp4 (2.0s, 540x960, 24fps, 24 unique frames looped x2) —
  1869s contended (~78s/frame @8spp). Real Walk clip, diagonal gait, foot contact plausible;
  camera too tight (head out of frame) — fix in script before production.
- Test F fish: renders/test_f_fish_swim.mp4 (2.25s, 18 unique frames looped x3) — 874.6s contended.
  PROCEDURAL fish (lathe body + fins + 4-bone travelling-wave undulation). Motion validated;
  model is stylized, NOT production quality.

## Key findings
- Hair-particle fur: >20min/frame contended and invisible at preview density — impractical here.
  Use texture/sheen coat, hair cards (manual-download models), or shell texturing.
- No free account-free headless photorealistic furred quadruped exists. Best obtained: CC BY dog.
- Rigify bundled (quadruped/cat/wolf/horse/shark metarigs) for rigging future manual-download meshes.
- XSXB-Mocap INCOMPATIBLE (CUDA GPU + DINOv2 + AI video). Animal Animator repo empty.
  asu37/Rigger AVAILABLE BUT UNTESTED (GUI workflow).
