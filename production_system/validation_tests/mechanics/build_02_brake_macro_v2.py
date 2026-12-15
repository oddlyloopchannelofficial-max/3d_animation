"""Validation 02 v2: brake macro with cast-paint caliper material."""
import bpy, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from brake import caliper_mats, build_rotor, build_backing, build_caliper, CAL_R

clean_scene()
setup_render(samples=48)
hdri_world(strength=0.85, rot_z=0.6, visible=False)
backdrop(dist=0.65, size=4.2)

mats = caliper_mats()
asm = empty("BrakeAssembly")
build_rotor(asm, mats)
build_backing(asm, mats)
build_caliper(asm, mats, angle_deg=42)

area_light("KeySoftbox", (0.45, 0.55, 0.75), (0, 0, 0), 10, 0.7)
area_light("Rim", (-0.65, 0.35, -0.15), (0, 0, 0), 7, 0.5, color=(0.85, 0.92, 1.0))
area_light("Fill", (-0.55, -0.45, 0.65), (0, 0, 0), 3, 0.6)

cal_pt = (CAL_R * math.cos(math.radians(42)), CAL_R * math.sin(math.radians(42)), 0.03)
cam_loc = (0.35, 0.25, 1.09)
focus = math.dist(cam_loc, cal_pt)
camera("Cam", cam_loc, (0.025, 0.035, 0), lens=78, fstop=3.2, focus_dist=focus, up_hint=(0, 1, 0))

here = os.path.dirname(os.path.abspath(__file__))
render_to(os.path.join(here, "validation_02_brake_macro_v2.png"))
