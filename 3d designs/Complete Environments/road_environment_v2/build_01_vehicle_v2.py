"""Validation 01 v2: licensed sedan, improved environment (graded verge,
instanced vegetation, guardrail, atmosphere), nose-crop fixed.
Model: executive-sedan.glb, CC BY 4.0, vinish.dev (credit in README)."""
import bpy, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from environment import build_environment_v2

clean_scene()
setup_render(samples=32)
bpy.context.scene.cycles.transparent_max_bounces = 4
bpy.context.scene.cycles.max_bounces = 6
bpy.context.scene.cycles.diffuse_bounces = 3
bpy.context.scene.cycles.glossy_bounces = 3
hdri_world(strength=0.75, rot_z=2.2, visible=True)
sun("Sun", 3.2, (52, 18, -115), angle_deg=2.5)

MODEL = os.path.expanduser("~/workspace/tools/assets-test/models/executive-sedan.glb")
bpy.ops.import_scene.gltf(filepath=MODEL)
root = empty("Sedan", rot=(0, 0, math.pi / 2))
for o in list(bpy.context.scene.objects):
    if o.parent is None and o is not root and o.type == "MESH":
        o.parent = root
bpy.context.view_layer.update()

build_environment_v2()

camera("Cam", (8.8, 4.7, 1.75), (-0.20, 0, 0.55), lens=55, fstop=5.6,
       focus_dist=10.0)

here = os.path.dirname(os.path.abspath(__file__))
render_to(os.path.join(here, "validation_01_vehicle_environment_v2.png"))
