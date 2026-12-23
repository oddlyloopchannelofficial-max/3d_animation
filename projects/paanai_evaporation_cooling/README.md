# Paanai Evaporation Cooling — 60s silent 3D explainer
Topic delegated by user 2026-12-23: "AC illama paanai thanni epdi kulirudhu?
Man paathiram fridge trick" (Farmer Tricks Video 2 theme).
12x5s, hook first 2s, tick/cross finale, loop opening. 1080x1920, native
genuine 60fps, 3600 frames, 60.000s, silent, no text/captions/watermark.
Science: evaporation cooling via porous clay; NOT a fridge, no ice claim;
humidity/airflow limits shown. Original procedural code, studio_v12 ModernGL
renderer. Rendering steps: noise displacement ground, procedural modeling,
instanced-style foliage, PBR materials, shadow mapping, water ripple material,
emissive sun/tick, particle droplets/vapour/dust/leaves, light bloom+grade;
volumetric selective fake sun rays only (CPU).
Quality ceiling: stylized below Zack D. Films / AI-cinematic benchmark, zero
hero assets, no score claimed.
Reproduce: xvfb-run -a ~/workspace/tools/renderer-venv/bin/python paanai.py --mode render --start 0 --end 3600
Preview: same with --mode preview. Encode: ffmpeg frames -> H.264 yuv420p.
GitHub: source staged only, push handled by parent with user present.
Doorlessai explainer-video: MIT licence verified (local clone HEAD 54a75ec,
Copyright Crazy Mei), user approved running 2026-12-22, paid recommendations
excluded. Not used for final render: existing ModernGL genuine-3D pipeline was
already better for this topic; only general hook/structure principles applied.
No doorlessai code/assets in this video, so no MIT attribution required.
