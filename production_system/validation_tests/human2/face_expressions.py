"""Test: MPFB2 facial expressions (ARKit faceunits01 + visemes02 packs, CC0).

Usage: blender -b ../human/character.blend --python face_expressions.py -- [preview|final]
Renders head close-ups: neutral / smile / surprise.
"""
import bpy, sys, os, importlib, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import studio

mode = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "preview"
HERE = os.path.dirname(os.path.abspath(__file__))
t0 = time.time()

bpy.ops.preferences.addon_enable(module="bl_ext.user_default.mpfb")
def dynamic_import(pkg, key):
    for amod in sys.modules:
        if amod.endswith(pkg):
            return getattr(importlib.import_module(amod), key)
    raise ValueError(pkg)
FaceService = dynamic_import("mpfb.services.faceservice", "FaceService")

body = bpy.data.objects["Human"]
rig = bpy.data.objects["Human.rig"]
studio.arms_down(rig)
studio.tint("Human", (0.86, 0.75, 0.68))
studio.tint("Human.short01", (0.16, 0.13, 0.12))
studio.tint("Human.eyebrow001", (0.25, 0.20, 0.18))

# load ARKit faceunits + Meta visemes as shape keys, propagate to child meshes
FaceService.load_targets(body, load_microsoft_visemes=False,
                         load_meta_visemes=True, load_arkit_faceunits=True)
FaceService.interpolate_targets(body)
keys = [k.name for k in body.data.shape_keys.key_blocks]
print("SHAPEKEYS", len(keys), [k for k in keys if not k.startswith("$")])
for o in bpy.data.objects:
    if o.type == 'MESH' and o.data.shape_keys:
        print("CHILDKEYS", o.name, len(o.data.shape_keys.key_blocks))

EXPRESSIONS = {
    "neutral": {},
    "smile": {"mouthSmileLeft": 0.85, "mouthSmileRight": 0.85,
              "cheekSquintLeft": 0.45, "cheekSquintRight": 0.45,
              "eyeSquintLeft": 0.25, "eyeSquintRight": 0.25,
              "browInnerUp": 0.15},
    "surprise": {"browInnerUp": 0.9, "browOuterUpLeft": 0.85, "browOuterUpRight": 0.85,
                 "eyeWideLeft": 0.8, "eyeWideRight": 0.8,
                 "jawOpen": 0.45, "mouthFunnel": 0.35},
}
FACE_KEYS = [k for k in keys if not k.startswith("$") and k != "Basis"]

def set_expression(values):
    for o in bpy.data.objects:
        if o.type != 'MESH' or not o.data.shape_keys:
            continue
        for kb in o.data.shape_keys.key_blocks:
            if kb.name in FACE_KEYS:
                kb.value = values.get(kb.name, 0.0)

studio.studio(back_y=1.6)
studio.camera((0.22, -0.92, 1.40), (0, -0.02, 1.35), lens=72)
if mode == "preview":
    scene = studio.render_setup(540, 960, 12)
    suffix = "_preview"
else:
    scene = studio.render_setup(1080, 1920, 24)
    suffix = ""

for name, values in EXPRESSIONS.items():
    set_expression(values)
    out = os.path.join(HERE, f"face_{name}{suffix}.png")
    scene.render.filepath = out
    tr = time.time()
    bpy.ops.render.render(write_still=True)
    print("RENDERED", out, "%.1fs" % (time.time() - tr))

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "character_face.blend"))
print("TOTAL %.1fs" % (time.time() - t0))
