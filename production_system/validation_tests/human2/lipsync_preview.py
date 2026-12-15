"""Test: lip-sync feasibility — viseme shape key sequence preview.
Cycles visemes for a sample phrase shape sequence (sil-aa-E-I-O-U-PP-aa-sil)
over 48 frames @24fps, 540x960/8spp. No audio: proves mouth-shape control.
Usage: blender -b character_face.blend --python lipsync_preview.py
"""
import bpy, sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import studio
HERE = os.path.dirname(os.path.abspath(__file__))
t0 = time.time()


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
studio.camera((0.16, -0.78, 1.36), (0, -0.02, 1.32), lens=72)
scene = studio.render_setup(432, 768, 4)
scene.frame_start, scene.frame_end = 1, 40
scene.render.fps = 24

VISEMES = ["viseme_sil", "viseme_aa", "viseme_E", "viseme_I", "viseme_O",
           "viseme_U", "viseme_PP", "viseme_FF", "viseme_aa", "viseme_sil"]
# each viseme peaks every 5 frames, crossfaded
def key_shape(name, frame, value):
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.data.shape_keys and name in o.data.shape_keys.key_blocks:
            kb = o.data.shape_keys.key_blocks[name]
            kb.value = value
            kb.keyframe_insert("value", frame=frame)

present = [v for v in VISEMES if v in bpy.data.objects["Human"].data.shape_keys.key_blocks]
print("VISEMES PRESENT", present)
for i, v in enumerate(VISEMES):
    peak = 3 + i * 4
    key_shape(v, max(1, peak - 2), 0.0)
    key_shape(v, peak, 0.9)
    key_shape(v, min(40, peak + 2), 0.0)
# slight brow movement for life
for f, v in [(1, 0.1), (20, 0.3), (40, 0.1)]:
    key_shape("browInnerUp", f, v)

outdir = os.path.join(HERE, "lipsync_frames")
os.makedirs(outdir, exist_ok=True)
scene.render.filepath = os.path.join(outdir, "f_")
scene.render.image_settings.file_format = 'PNG'
bpy.ops.render.render(animation=True)
print("LIPSYNC FRAMES DONE %.1fs" % (time.time() - t0))
