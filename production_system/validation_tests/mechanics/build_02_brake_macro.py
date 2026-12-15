"""Validation 02: macro disc brake — licensed Grab3D model (CC0) as base,
procedural wheel-speed sensor/cable and studio lighting added.
Model is a single merged mesh (disc + caliper + pads, one PBR atlas);
caliper/pads are not separable objects in either .glb or .blend.
"""
import bpy, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector, Quaternion
from common import *
from brake import caliper_mats

clean_scene()
setup_render(samples=80)
hdri_world(strength=0.85, rot_z=0.6, visible=False)
backdrop(dist=0.65, size=4.2)

MODEL = os.path.expanduser("~/workspace/tools/assets-test/models/brake-disc-grab3d.glb")
bpy.ops.import_scene.gltf(filepath=MODEL)
# model: disc plane XZ, axis Y, centre ~(0,0,0.16), caliper toward +Z.
# Rotate to disc plane XY, axis Z (outboard +Z), caliper at top (+Y).
q = Quaternion((1, 0, 0), -math.pi / 2)  # model -Y face toward camera
root = empty("BrakeModel")
root.rotation_mode = "QUATERNION"
root.rotation_quaternion = q
root.location = -(q @ Vector((0, 0, 0.16)))
for o in list(bpy.context.scene.objects):
    if o.parent is None and o is not root and o.name.startswith("brake-disc"):
        o.parent = root
bpy.context.view_layer.update()
for o in bpy.data.objects:
    if o.type == "MESH":
        print("brake mesh", o.name, "world dims",
              tuple(round(v, 3) for v in o.dimensions),
              "loc", tuple(round(v, 3) for v in o.matrix_world.translation))

# procedural additions the model lacks: wheel-speed sensor + cable only
# (model already carries hub/tone-ring detail; a full procedural backing
#  would double up and confuse the mechanism)
mats = caliper_mats()
asm = empty("ProceduralAdditions")
from mathutils import Vector as _V
from common import cyl_between as _cb
_a = math.radians(215)
_tip = _V((0.082 * math.cos(_a), 0.082 * math.sin(_a), -0.026))
_out = _V((0.115 * math.cos(_a), 0.115 * math.sin(_a), -0.030))
_cb("SensorBody", _tip, _out, 0.0075, mats["plastic"], parent=asm)
_cb("SensorTip", _tip - (_out - _tip).normalized() * 0.008, _tip, 0.0045,
    mats["zinc"], parent=asm)
tube("SensorCable", [tuple(_out), (-0.13, -0.10, -0.05), (-0.20, -0.16, -0.07),
                     (-0.30, -0.24, -0.09)], 0.0032, mats["rubber"], parent=asm)
# brake hose to caliper inlet (model has bleed screw but no hose)
tube("BrakeHose", [(-0.055, 0.175, 0.02), (-0.09, 0.24, 0.0),
                   (-0.15, 0.32, -0.05), (-0.24, 0.42, -0.11)],
     0.0072, mats["rubber"], parent=asm)

area_light("KeySoftbox", (0.45, 0.55, 0.75), (0, 0, 0), 10, 0.7)
area_light("Rim", (-0.65, 0.35, -0.15), (0, 0, 0), 7, 0.5, color=(0.85, 0.92, 1.0))
area_light("Fill", (-0.55, -0.45, 0.65), (0, 0, 0), 3, 0.6)

cam_loc = (0.30, 0.22, 0.98)
camera("Cam", cam_loc, (0.01, 0.03, 0), lens=78, fstop=3.2,
       focus_dist=math.dist(cam_loc, (0.05, 0.13, 0.03)), up_hint=(0, 1, 0))

here = os.path.dirname(os.path.abspath(__file__))
render_to(os.path.join(here, "validation_02_brake_macro.png"))
