import bpy, sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
t0=time.time()
preview = '--preview' in sys.argv
arm = load_dog(action='Idle', frame=10)
mn, mx = dog_bbox()
print("BBOX", mn[:], mx[:])
# lift so paws on z=0
for o in bpy.data.objects:
    if o.parent is None: o.location.z -= mn.z
bpy.context.view_layer.update()
mn, mx = dog_bbox(); ctr=(mn+mx)/2
print("BBOX2", mn[:], mx[:], "ctr", ctr[:])
setup_world(0.85, 1.8)
add_ground(0)
body = max([o for o in bpy.data.objects if o.type=='MESH'], key=lambda o: len(o.data.vertices))
# fur particles: measured prohibitively slow on this VM (>20min/frame contended, invisible at preview scale)
# coat enhancement instead: sheen on existing PBR material
for slot in body.material_slots:
    if slot.material and slot.material.use_nodes:
        for n in slot.material.node_tree.nodes:
            if n.type=='BSDF_PRINCIPLED':
                n.inputs['Sheen Weight'].default_value=0.6
                n.inputs['Sheen Roughness'].default_value=0.5
# camera: front-side 3/4; dog faces +Y (head at +Y per bbox length axis)
cam = add_camera((ctr.x-1.30, ctr.y-1.95, 0.66), (ctr.x, ctr.y-0.08, 0.34), lens=55)
cam.data.dof.use_dof=True; cam.data.dof.focus_distance=1.9; cam.data.dof.aperture_fstop=4.0
out = "/tmp/test_d_preview.png" if preview else "/home/hatch/workspace/3d_animation/production_system_v6/animals/renders/test_d_dog_still.png"
render_settings(540,960,16,out) if preview else render_settings(1080,1920,32,out)
bpy.ops.render.render(write_still=True)
print("RENDER_SECONDS", round(time.time()-t0,1))
