# Tornado Truck — code-built 3D explainer

Original 60-second vertical explainer built entirely with code:
3D model geometry, flat colours, camera moves, animation timing and captions.

## Run
```bash
pip install Pillow
python3 render_video.py   # writes tornado-truck-explainer.mp4 (720x1280, 24 fps)
```
Requires `ffmpeg` on PATH. No voice is baked in; add voiceover/SFX in CapCut
using the timings in `PLAN_AND_SCRIPT.md`.

## Edit
- Script, labels, camera framings: top of `render_video.py` (`SCENES`, `CAM`)
- Model parts and colours: `build()` in `render_video.py`
- Scene timing/state: `state()` in `render_video.py`
