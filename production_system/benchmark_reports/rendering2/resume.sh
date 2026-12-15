#!/bin/bash
# Checkpointed render: skips frames already on disk, renders missing ranges.
B=~/workspace/tools/blender-dl/blender-5.2.5-linux-x64/blender
cd "$(dirname "$0")"
for f in 1 2 3 4 5; do
  if [ -f "results/seq/frame_$(printf %04d $f).png" ]; then echo "skip frame $f (exists)";
  else echo "render frame $f"; FRAMES=$f-$f $B -b --python resume_test.py 2>&1 | grep -E "SEQ|Saved"; fi
done
ffmpeg -y -v error -framerate 24 -i results/seq/frame_%04d.png -c:v libx264 -pix_fmt yuv420p results/seq_test.mp4
ffprobe -v error -show_entries format=duration -show_entries stream=nb_frames,width,height -of csv results/seq_test.mp4
