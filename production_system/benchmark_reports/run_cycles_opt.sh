#!/bin/bash
BL=~/workspace/tools/blender-dl/blender-5.2.5-linux-x64/blender
cd ~/workspace/3d_animation/production_system_v6/rendering
for cfg in base16 spp8 spp8_paths spp4_paths_fastgi spp16_thr05 spp8_nodof_paths; do
  echo "=== $cfg load=$(cut -d' ' -f1 /proc/loadavg) $(date +%T)"
  OPT_W=${OPT_W:-1080} OPT_CONFIG=$cfg OPT_OUT=$PWD/results/opt_${OPT_W:-1080}_$cfg.png $BL -b --python cycles_opt_bench.py 2>&1 | grep -E "OPT_RENDER|FAST_GI|tile:|Error|error" 
done
echo ALL_DONE
