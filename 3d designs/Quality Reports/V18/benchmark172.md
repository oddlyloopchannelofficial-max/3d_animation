# Stage A • courtyard tracking study

**Decision — REWORK_REQUIRED.** Stage A delivered at the requested diagnostic format. Stage B is a packed scene only. The final 45-second demonstration remains gated.

## Reproduction

Use Blender 4.3.2 with copies of human169.glb, dog171.glb and dog171.json from Quality Reports/V18. Set LIB to the absolute 3d designs directory. Use a fresh scratch directory for each build. Existing PNG files are skipped. Run the following from scratch.

```sh
blender -b -t 8 --python-exit-code 1 -P "$LIB/Tools/stage172.py" -- save render
blender -b stageA.blend -t 3 --python-exit-code 1 -P "$LIB/Tools/travel172.py"
ffmpeg -framerate 60 -i stageA/%04d.png -vf 'format=yuv444p,median=radius=1,bilateral=sigmaS=1.7:sigmaR=0.115,unsharp=5:5:0.35:5:5:0' -c:v libx264 -threads 4 -preset fast -crf 17 -pix_fmt yuv420p -movflags +faststart StageA172.mp4
cp "$LIB/Preview Renders/V17/walk167.mp4" .
python "$LIB/Tools/compare172.py"
blender -b -t 4 --python-exit-code 1 -P "$LIB/Tools/stage172.py" -- stageB save
```

The scene builds use native 60 fps action curves and parent motion. Frame 1, 150 and 300 tests took 4.47 seconds combined and the other 297 frames took 390.88 seconds in the cloud. About 395.35 seconds total before encoding at four Cycles samples. No paid credits. Stage B was reopened at 1080 x 1920, 600 frames, 60 fps. Recheck framing and pace before enabling the longer render.

## Evidence

The supplied walk167(1).mp4 and reference walk167.mp4 share SHA-256 61830c0926b3c3212464e85bb8b1f1ad23ef731f0d3f92e4b1230ed0d2098ea9. Reviewed all 144 baseline and 300 trial frames as ordered contact sheets. Per-frame statistics in compare172.json cover both files. No repeated adjacent decoded luma frames. Baseline facial and fur detail are limited, shadows grainy, the horizon prominent and the dog's body stiff. The early courtyard test hid paws behind vegetation. The revised path keeps both figures visible. Compare172.jpg shows the first, middle and last frames of each sequence. Actor timing, shot distance, backgrounds and resolution differ. Mixed spatial differences fell from 8.02 to 2.44 luma units. This is a texture-sensitive statistic, not a direct noise measurement. OpenImageDenoise was unavailable. Spatial filtering reduces visible grain while softening face and coat detail. Vegetation looks geometric, shadows remain noisy and the dog still needs shoulder and back articulation. No claim of natural heel roll or production acceptance.

Travel172 evaluates the packed Blender scene on each frame. Select vertices within 6 mm of the rest sole by dominant joint. Group consecutive frames with minimum height under 0.5 mm for at least four frames. Each span records first and last frames, lateral and forward centroid excursion in mm. Peak forward excursion is 3.047 mm for the human and 0.7773 mm for the dog. Minimum heights are -0.1211 and -0.0067 mm respectively. Difference from V17 reflects changed speed, interpolation, thresholds and stance sampling. Feet and paws still require toe-level review. No connected Muse runtime, no training claim and no automatic selection.
