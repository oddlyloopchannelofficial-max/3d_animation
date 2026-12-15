"""Validation 04: ABS hydraulic control unit, exterior studio shot."""
import bpy, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from hcu import build_hcu

clean_scene()
setup_render(samples=40)
hdri_world(strength=0.8, rot_z=0.9, visible=False)

# dark studio floor with soft radial falloff
floor_mat = principled("StudioFloor", (0.030, 0.033, 0.040), rough=0.55,
                       specular=0.7)
bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, -0.001))
floor = bpy.context.active_object
floor.name = "Floor"
floor.data.materials.append(floor_mat)

root, hero, mats = build_hcu(cutaway=False)

area_light("KeySoftbox", (0.42, 0.48, 0.62), (0, 0, 0.05), 14, 0.55)
area_light("Rim", (-0.55, -0.30, 0.42), (-0.05, 0, 0.05), 10, 0.45,
           color=(0.85, 0.92, 1.0))
area_light("Fill", (-0.42, 0.42, 0.22), (0, 0, 0.05), 4.5, 0.5)
sun("SunAccent", 1.1, (48, 12, -38), angle_deg=3.0)

camera("Cam", (0.43, 0.51, 0.37), (-0.020, 0.0, 0.050), lens=58,
       fstop=6.3, focus_dist=0.72)

here = os.path.dirname(os.path.abspath(__file__))
render_to(os.path.join(here, "validation_04_hcu_exterior.png"))
