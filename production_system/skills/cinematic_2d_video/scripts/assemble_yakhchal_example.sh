#!/bin/bash
# Assembly: 6 AI clips (720x1280/24fps) -> 60.000s 1080x1920 60fps
# Scene7 = reversed+slowed aerial opening of clip1 (cut point measured 3.791667s)
# fps: minterpolate blend (mci bench: 2s segment >110s wall under load = infeasible)
set -euo pipefail
cd "$(dirname "$0")"
C1=$(ls clips/*scene1*.mp4); C2=$(ls clips/*scene2*.mp4); C3=$(ls clips/*scene3*.mp4)
C4=$(ls clips/*scene4*.mp4); C5=$(ls clips/*scene5*.mp4); C6=$(ls clips/*scene6*.mp4)
pre(){ echo "scale=1080:1920:flags=lanczos,eq=contrast=1.04:saturation=1.06:brightness=0.005,minterpolate=fps=60:mi_mode=blend,tpad=stop_mode=clone:stop_duration=2,trim=end_frame=$1,setpts=N/(60*TB),format=yuv420p,setsar=1"; }
nice -n 10 ffmpeg -y \
 -i "$C1" -i "$C2" -i "$C3" -i "$C4" -i "$C5" -i "$C6" -i "$C1" -i sfx.wav \
 -filter_complex "\
[0:v]trim=0.2:7.7,setpts=PTS-STARTPTS,$(pre 450)[v0];\
[1:v]trim=0.5:9.0,setpts=PTS-STARTPTS,$(pre 510)[v1];\
[2:v]trim=0:10,setpts=1.15*(PTS-STARTPTS),$(pre 690)[v2];\
[3:v]trim=0.25:9.75,setpts=PTS-STARTPTS,$(pre 570)[v3];\
[4:v]trim=0:10,setpts=1.25*(PTS-STARTPTS),$(pre 750)[v4];\
[5:v]trim=0.75:9.25,setpts=PTS-STARTPTS,$(pre 510)[v5];\
[6:v]trim=0.2:3.7,setpts=PTS-STARTPTS,reverse,setpts=1.428571*PTS,$(pre 300)[v6];\
[v0][v1]xfade=transition=fade:duration=0.5:offset=7[x1];\
[x1][v2]xfade=transition=fade:duration=0.5:offset=15[x2];\
[x2][v3]xfade=transition=fade:duration=0.5:offset=26[x3];\
[x3][v4]xfade=transition=fade:duration=0.5:offset=35[x4];\
[x4][v5]xfade=transition=fade:duration=0.5:offset=47[x5];\
[x5][v6]xfade=transition=fade:duration=0.5:offset=55,trim=end_frame=3600,setpts=N/(60*TB),format=yuv420p[vout];\
[7:a]loudnorm=I=-15:TP=-1.5:LRA=11,aresample=48000,apad,atrim=0:60[aout]" \
 -map "[vout]" -map "[aout]" -frames:v 3600 -r 60 \
 -c:v libx264 -preset veryfast -crf 21 -maxrate 7M -bufsize 16M -threads 2 \
 -c:a aac -b:a 192k -ar 48000 -ac 2 -t 60 -movflags +faststart \
 ../your_files/Ancient_Desert_Ice_2D_Cinematic_Test.mp4
echo ASSEMBLY_DONE
ls -lh ../your_files/Ancient_Desert_Ice_2D_Cinematic_Test.mp4
