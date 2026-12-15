# QA Report — 004 ABS Realistic Cinematic 50s (V4.0)

## Verified output (ffprobe)
Master: 50.000 s, 1080x1920, native 60 fps, H.264 yuv420p,
22.52 Mbps (target 20-30), AAC 48 kHz SFX, 140.8 MB, faststart.
Chat encode: same duration/resolution/fps/audio, 3000 frames counted,
47.9 MB at 7.67 Mbps for in-chat playback; full decode check passed;
audio max -3.2 dB, mean -25.3 dB (no clipping).

## V4 changes vs 003
Sleeker car (lower roofline, raked windshield, tapered cabin, lower
hood, deeper graphite-blue paint), larger component labels, V4
storyboard timing (scenes 5/7/7/5/11/8/7 s; hydraulic phases
24-27 hold, 27-31 reduction, 31-35 restoration), synchronized
procedural SFX (engine/road bed, skid, whoosh, sensor pulses, valve
clicks, hydraulic noise — original synthesis, no samples).

## Honest limitations
Blender/Blender MCP unavailable in this VM; custom OpenGL pipeline
(ModernGL + Mesa) ceiling is premium stylized 3D, not photorealistic
Cycles. Foliage/sky/interior remain stylized. Rubric self-assessment
below the 95 target mainly on photorealism categories; mechanical
accuracy, pacing, annotations, sound and technical output are strong.
