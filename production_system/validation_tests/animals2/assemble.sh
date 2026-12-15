#!/bin/bash
# Assemble preview MP4s (540x960, 24fps) + contact sheets from rendered frames.
set -e
cd "$(dirname "$0")/renders"
mk() { # name dir
  ffmpeg -y -v error -framerate 24 -i "$2/frame_%04d.png" -c:v libx264 -pix_fmt yuv420p -crf 20 "$1"
  echo "$1 $(ffprobe -v error -show_entries format=duration -of csv=p=0 "$1")s"
}
mk test_g_bird_flight.mp4 bird_frames
mk test_h_snake_slither.mp4 snake_frames
mk test_i_ant_crawl.mp4 ant_frames
mk test_j_trex_walk.mp4 trex_frames
for d in bird snake ant trex; do
  ffmpeg -y -v error -i ${d}_frames/frame_%04d.png -vf "select='not(mod(n\,7))',scale=270:480,tile=4x1" -frames:v 1 test_${d}_contact.png 2>/dev/null || true
done
ls -la *.mp4