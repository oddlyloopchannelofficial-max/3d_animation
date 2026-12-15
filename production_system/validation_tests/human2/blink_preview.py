"""Test: blink + eye movement preview (540x960, 24fps, 36 frames = 1.5s).
Eye bones rotate for gaze shifts; eyeBlink shape keys for two blinks.
Usage: blender -b character_face.blend --python blink_preview.py
"""
import bpy, sys, os, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import studio
HERE = os.path.dirname(os.path.abspath(__file__))
t0 = time.time()

body = bpy.data.objects["Human"]
rig = bpy.data.objects["Human.rig"]

# character_face.blend was saved with surprise expression active: reset + retint
for o in bpy.data.objects:
    if o.type == 'MESH' and o.data.shape_keys:
        for kb in o.data.shape_keys.key_blocks:
            if not kb.name.startswith("$") and kb.name != "Basis":
                kb.value = 0.0
studio.tint("Human", (0.86, 0.75, 0.68))
studio.tint("Human.short01", (0.16, 0.13, 0.12))
studio.tint("Human.eyebrow001", (0.25, 0.20, 0.18))
studio.studio(back_y=2.6)
studio.camera((0.22, -0.92, 1.40), (0, -0.02, 1.35), lens=72)
scene = studio.render_setup(432, 768, 4)
scene.frame_start, scene.frame_end = 1, 24
scene.render.fps = 24

# keyframe helper: shape key value on all meshes that have it
def key_shape(name, frame, value):
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.data.shape_keys and name in o.data.shape_keys.key_blocks:
            kb = o.data.shape_keys.key_blocks[name]
            kb.value = value
            kb.keyframe_insert("value", frame=frame)

# blink envelope: closed at f10 and f28, ~4 frames each
for name in ("eyeBlinkLeft", "eyeBlinkRight"):
    for f, v in [(1, 0), (7, 0), (9, 1), (11, 0), (17, 0), (19, 1), (21, 0), (24, 0)]:
        key_shape(name, f, v)
# gentle smile throughout so face isn't dead
for name in ("mouthSmileLeft", "mouthSmileRight"):
    for f, v in [(1, 0.25), (24, 0.4)]:
        key_shape(name, f, v)

# gaze: eye bones look left (f1-12), center (18), right (24-36); slight head follow
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode='POSE')
def key_bone(bone, frame, euler_deg):
    pb = rig.pose.bones[bone]
    pb.rotation_mode = 'XYZ'
    pb.rotation_euler = [math.radians(d) for d in euler_deg]
    pb.keyframe_insert("rotation_euler", frame=frame)
for bone in ("eye.L", "eye.R"):
    key_bone(bone, 1, (0, 0, 18))
    key_bone(bone, 10, (0, 0, 18))
    key_bone(bone, 14, (0, 0, 0))
    key_bone(bone, 18, (0, 0, -16))
    key_bone(bone, 24, (0, 0, -16))
key_bone("head", 1, (0, 0, 4))
key_bone("head", 14, (0, 0, 0))
key_bone("head", 24, (0, 0, -4))
bpy.ops.object.mode_set(mode='OBJECT')

outdir = os.path.join(HERE, "blink_frames")
os.makedirs(outdir, exist_ok=True)
scene.render.filepath = os.path.join(outdir, "f_")
scene.render.image_settings.file_format = 'PNG'
bpy.ops.render.render(animation=True)
print("BLINK FRAMES DONE %.1fs" % (time.time() - t0))
