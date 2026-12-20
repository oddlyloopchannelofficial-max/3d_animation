# Batch 007 development review

## Historical clothing

[The Met 1996.100.7](https://www.metmuseum.org/art/collection/search/38044) depicts a Bikaner ruler around 1860–70. The orange garment, layered ochre brow wrap, asymmetric red crown, beaded trim and circular side ornament differ from the [generic king](Previews/V21-MINT-INDIAN-MAHARAJA-KING.jpg) with a long patterned coat, red sash and upright pale plume. [The Met 2021.81a, b](https://www.metmuseum.org/art/collection/search/850685) documents a different court in Thanjavur around 1800. The long pale lower garments, distinct head coverings and gold outer garment in that scene cannot establish a Bikaner ensemble. Keep the king unassigned to both periods and regions.

![Bikaner reference study](CourtWrap.jpg)

The new standalone study interprets the Bikaner layers and ornament in geometry. The gold band supports the pearl row after a visible gap in the first render. Shape behind the head, scale, fastening, fibers, gems and gold are inferred. Six shader materials, UVs and 68,520 triangles passed the Blender reimport and degeneracy checks. No texture maps, character fit, inner lining or period approval. Before fitting, check rear construction against a second period view, measure head circumference, and test clearance during nods. No portrait likeness or catalog credit claimed.

## Motion and garment deformation

![Pose inspection](Gesture.jpg)

Acknowledge uses the existing 20-bone HUM_IND_001 skeleton. The four-second action changes posture, transfers weight, gestures and returns to the starting pose. All 240 output frames and the closing sample were evaluated at 60 fps. Peak ankle displacement was 0.009 mm. Maximum low-vertex displacement reached 2.27 mm. Measured closure error was zero.

| Fabric | Initial peak p99 | Revised peak p99 |
|---|---:|---:|
| Cotton | 45.1% | 32.0% |
| Veshti | 27.8% | 10.2% |
| Woven border | 26.8% | 4.1% |

Values are the highest frame-level 99th percentile of absolute relative edge length change. The worst cotton edge changed 43.6%. Correct shoulder weighting and verify hand anatomy, self-contact and cloth intersections before approval. The diagnostic movie is 360 × 540 and silent. See [measurements](gesture_selected.json) and [baseline](gesture_baseline.json).

## Storage and reproduction

105 architecture and environment GLBs were reduced from 309,789,748 to 166,173,104 bytes using a 1024-pixel limit on embedded JPEGs. Geometry fingerprints were retained. The 46.36% saving applies to delivery copies only. The category originals and Git histories remain intact. The projected compact payload at category targets is 2.36 GB for architecture and 2.43 GB for environments, including unchanged environment maps. This excludes Git history, repair copies and future variation in size. Close-up texture quality remains unapproved.

Run from Master_Control with Blender 4.3.2, Python and Pillow. Use fresh output folders. Verify the delivery manifest against the pinned version before using it.

```sh
mkdir -p /tmp/court
blender -b -t 2 --python-exit-code 1 -P headwear.py -- /tmp/court
blender -b -t 2 --python-exit-code 1 -P audit.py -- /tmp/court /tmp/court/wrap.json /tmp/court/audit.jsonl
blender -b -t 2 --python-exit-code 1 -P gesture.py -- "../../3d designs/Humans/Indian/HUM_IND_001.glb" /tmp/gesture
blender -b -t 2 --python-exit-code 1 -P gesture_movie.py -- /tmp/gesture/Acknowledge.blend /tmp/frames
ffmpeg -framerate 60 -start_number 1 -i /tmp/frames/frame_%04d.jpg -c:v libx264 -crf 18 -pix_fmt yuv420p /tmp/Acknowledge.mp4
python compact.py /tmp/v24/categories /tmp/delivery
python muse.py --id V20-MINT-AGRA-FORT --delivery /tmp/delivery
```
