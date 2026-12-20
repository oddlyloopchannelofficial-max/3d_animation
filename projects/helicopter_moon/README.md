# Helicopter on the Moon — 60s silent 3D explainer (private validation)

Can a helicopter fly on the Moon? Earth: rotor pushes air down -> lift,
tail rotor counters torque. Moon: near-vacuum, almost no air to push ->
no lift, stays grounded despite 1/6 gravity.

- Output: 1080x1920, native 60fps, 60.000s, 3600 frames, silent, no text.
- Library assets (codex-v8-studio-01 pin 15ea0f23, SHA-256 verified):
  PLT_001/003_Palm, TER_002_Alpine, HUM_IND_001, BRD_001_Gull.
  No helicopter/astronaut exists in library -> detailed procedural builds
  (disclosed), everything else library-first.
- Renderer: studio_v12 renderer_v3 (ModernGL), same pipeline as gears video.
- Resume render: xvfb-run -a ~/workspace/tools/renderer-venv/bin/python heli.py --mode render
  (existing frames are skipped; checkpoint-safe)
- Encode: ffmpeg -framerate 60 -i frames/frame_%06d.jpg -c:v libx264 -pix_fmt yuv420p -crf 19 -an out.mp4
- Private validation sample; do not publish (commercial permission pending).

## V2 (2026-12-20) — user structure remake
heli_v2.py: 0-5 Earth liftoff; 5-10 Moon explosion hook (imagined; Tamil
script clarifies real outcome is no-lift, not explosion); 10-25 Earth
mechanism 360-degree orbit; 25-40 Moon reality grounded; 40-50 split
Earth/Moon contrast; 50-60 Earth green tick / Moon red cross finale.
Resume: xvfb-run -a ~/workspace/tools/renderer-venv/bin/python heli_v2.py --mode render
(skips existing frames_v2). Preview: --mode preview --times 2.5,7.4,17,36,45,58.5
