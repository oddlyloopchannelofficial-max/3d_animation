"""Validation 01: licensed executive sedan model in natural environment.
Model: executive-sedan.glb, CC BY 4.0, vinish.dev (credit in README).
Unbranded, wheels/steering as separate nodes, interior included.
Environment/lighting/camera procedural: asphalt PBR + Poly Haven HDRI (CC0).
"""
import bpy, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

clean_scene()
setup_render(samples=64)
hdri_world(strength=0.75, rot_z=2.2, visible=True)
sun("Sun", 3.2, (52, 18, -115), angle_deg=2.5)

MODEL = os.path.expanduser("~/workspace/tools/assets-test/models/executive-sedan.glb")
bpy.ops.import_scene.gltf(filepath=MODEL)
# model front is -Y, length along Y; rotate so front faces +X
root = empty("Sedan", rot=(0, 0, math.pi / 2))
for o in list(bpy.context.scene.objects):
    if o.parent is None and o is not root and o.type == "MESH":
        o.parent = root
bpy.context.view_layer.update()
print("sedan objects:", [o.name for o in bpy.data.objects if o.type == "MESH"])

asphalt_ground()

camera("Cam", (7.7, 4.05, 1.55), (-0.15, 0, 0.58), lens=55, fstop=5.6,
       focus_dist=8.7)

here = os.path.dirname(os.path.abspath(__file__))
render_to(os.path.join(here, "validation_01_vehicle_environment.png"))
