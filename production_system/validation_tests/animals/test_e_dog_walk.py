import bpy, sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
t0=time.time()
arm = load_dog()
# NLA strip repeating Walk action
act = bpy.data.actions['Walk']
print("Walk frame range", act.frame_range[:])
if not arm.animation_data: arm.animation_data_create()
track = arm.animation_data.nla_tracks.new()
strip = track.strips.new("Walk", 1, act)
strip.repeat = 4
sc = bpy.context.scene
sc.frame_start=1; sc.frame_end=24
sc.render.fps=24
bpy.context.scene.frame_set(6)
mn, mx = dog_bbox()
for o in bpy.data.objects:
    if o.parent is None: o.location.z -= mn.z
bpy.context.view_layer.update()
mn, mx = dog_bbox(); ctr=(mn+mx)/2
setup_world(0.9, 2.2)
add_ground(0)
body = max([o for o in bpy.data.objects if o.type=='MESH'], key=lambda o: len(o.data.vertices))
# no fur particles (cost); sheen coat only
# side tracking-style static camera (dog walks in place; treadmill)
cam = add_camera((2.0, ctr.y+0.15, 0.55), (0, ctr.y, 0.36), lens=50)
outdir="/home/hatch/workspace/3d_animation/production_system_v6/animals/renders/walk_frames/"
os.makedirs(outdir, exist_ok=True)
render_settings(540,960,8,outdir+"frame_")
sc.render.use_persistent_data=True
bpy.ops.render.render(animation=True)
print("RENDER_SECONDS", round(time.time()-t0,1))
