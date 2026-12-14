# How Do Underground Bunkers Work? — code-built 3D explainer

Stylized 3D technical explainer made entirely with code:
3D models -> cel-shaded colours + black outlines -> cinematic camera -> video.

## Run
```bash
pip install Pillow
python3 render_video.py
# writes underground-bunker-explainer.mp4 (1080x1920, 30 fps, 60 s, silent)
```
Requires `ffmpeg` on PATH.

## Edit
- Camera shots: `CAM` keyframes at the top of `render_video.py`
- Scene timing (reveal, exploded view, glows, dim/loop): `state()`
- Model parts and colours: `build()`
- Script and scene timings for voice/labels in CapCut: `PLAN_AND_SCRIPT.md`

No voice, music, SFX, text or watermark is baked into the video.
