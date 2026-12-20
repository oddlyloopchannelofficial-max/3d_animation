# Two-actor locomotion study

Use a scratch directory. Keep the production selection flags off. The actor in this shot is a specific unapproved trial.

| Input within 3d designs | Scratch filename |
|---|---|
| Quality Reports/V17/uv164.glb | uv164.glb |
| Animals/Land and Water/ANM_007_Dog.glb | ANM_007_Dog.glb |
| Quality Reports/V17/dog167.json | dog167.json |

Run Blender 4.3.2 with the absolute script path. Use a fresh output directory to prevent overwriting prior builds.

```sh
blender -b -t 4 --python-exit-code 1 -P "$LIB/Tools/walk167.py" -- tall full
blender -b -t 4 --python-exit-code 1 -P "$LIB/Tools/walk167.py" -- wide full
```

These commands build packed scenes without rendering the film. Omit full for diagnostic PNGs at frames 1, 48, 96 and 144. Replace full with motion to produce 144 quarter-resolution frames. Encode the vertical study using the following command.

```sh
ffmpeg -framerate 60 -i motion/tall%03d.png -c:v libx264 -pix_fmt yuv420p -crf 18 -movflags faststart walk167.mp4
```

The camera follows a short arc under three area lights. The human travels at 0.810 m/s. The dog advances 0.219877 m per Walk cycle. In Blender this maps to negative Y. Keep the rig animation in place and apply travel once to the parent. The actors move independently and do not share a skeleton. Recheck contact after any time scaling.

Run Tools/dog167.py with PROOF_SO per V14 to reproduce the travel estimate. Stance uses a minimum height below 0.25 mm among vertices within 6 mm of the rest sole with dominant foot influence. The 61 authored keys include a duplicated endpoint. Join wrapped stance intervals and fit a common speed after subtracting interval means. Drift values reflect the forward coordinate of each selected sole centroid at sampled times. They do not bound individual toe slip or guarantee continuous floor contact.

Both packed scene builds were reopened with two armatures at 60 fps. Review the forward motion, changing apparent spacing and planted paws. Body proportions, coat, sleeve shape and face still need close-up work. This short diagnostic omits hero lighting, labels, mechanics, anatomy and the final sequence. For Muse import, follow V13.md and record version, hashes, sample frames, drift and import logs before any approval.
