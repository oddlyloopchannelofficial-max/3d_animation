# 004 — ABS Braking Realistic Cinematic 50s (V4.0)

Autonomous regeneration with sleeker automotive proportions (lower
roofline, raked windshield, tapered cabin, deeper graphite-blue paint),
larger technical labels, V4 storyboard timing (5/7/7/5/11/8/7 s scenes,
hydraulic phases 24-27 hold, 27-31 reduction, 31-35 restoration) and
synchronized procedural sound design (`src/sfx.py`, original synthesis,
no samples; AAC 48 kHz).

Renderer: custom genuine-3D OpenGL pipeline (ModernGL + Mesa llvmpipe);
Blender/Blender MCP unavailable in this VM — disclosed, not faked.
Manim/Librosa/Rapier installed and verified, not forced in.
No generative text-to-video; fully reproducible from source.

## Reproduce
```bash
xvfb-run -a -s "-screen 0 1280x1024x24" ~/workspace/tools/manim-venv/bin/python \
  src/render.py --full abs-braking-realistic-cinematic-50s.mp4
~/workspace/tools/manim-venv/bin/python src/sfx.py sfx.wav
ffmpeg -i abs-braking-realistic-cinematic-50s.mp4 -i sfx.wav \
  -c:v copy -c:a aac -b:a 160k -ar 48000 -shortest -movflags +faststart final.mp4
```
Specs: 1080x1920, native 60 fps, 3000 frames, 50.000 s, H.264 yuv420p.
Master 20-30 Mbps; chat encode ~48 MB for in-chat playback.
