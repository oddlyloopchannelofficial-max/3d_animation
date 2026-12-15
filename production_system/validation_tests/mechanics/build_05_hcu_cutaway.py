"""Validation 05: ABS HCU cutaway with #FFD400 outline, arrow, label.
Block sectioned at y=0; hero solenoid valve outlined, original materials
preserved. Glow = emissive geometry + post_bloom.py (compositor unavailable
headless, see README)."""
import bpy, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector
from common import *
from hcu import build_hcu

clean_scene()
setup_render(samples=32)
hdri_world(strength=0.8, rot_z=0.9, visible=False)

floor_mat = principled("StudioFloor", (0.030, 0.033, 0.040), rough=0.55,
                       specular=0.7)
bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, -0.001))
floor = bpy.context.active_object
floor.name = "Floor"
floor.data.materials.append(floor_mat)

root, hero, mats = build_hcu(cutaway=True)
bpy.context.view_layer.update()

YELLOW = (1.0, 0.83, 0.0)
yellow_glow = principled("YellowGlow", YELLOW, rough=0.4,
                         emission=YELLOW, emission_strength=3.2)
yellow_solid = principled("YellowArrow", (1.0, 0.72, 0.0), rough=0.35,
                          emission=YELLOW, emission_strength=0.55)

HX, HY = 0.02, -0.004   # hero solenoid position
# glowing outline rings around hero coil + valve body
for r, z in ((0.0155, 0.068), (0.0115, 0.040)):
    ring = torus("SolenoidOutline", r, 0.0016, (HX, HY, z), yellow_glow,
                 parent=root)
    ring.visible_shadow = False
# vertical outline traces on section plane
for dx in (-0.0145, 0.0145):
    seg = cyl_between("SolenoidOutlineV", (HX + dx, 0.0015, 0.026),
                      (HX + dx, 0.0015, 0.082), 0.0015, yellow_glow,
                      parent=root)
    seg.visible_shadow = False
seg = cyl_between("SolenoidOutlineT", (HX - 0.0145, 0.0015, 0.082),
                  (HX + 0.0145, 0.0015, 0.082), 0.0015, yellow_glow,
                  parent=root)
seg.visible_shadow = False

area_light("KeySoftbox", (0.42, 0.48, 0.62), (0, 0, 0.05), 14, 0.55)
area_light("Rim", (-0.55, -0.30, 0.42), (-0.05, 0, 0.05), 10, 0.45,
           color=(0.85, 0.92, 1.0))
area_light("Fill", (-0.42, 0.42, 0.22), (0, 0, 0.05), 4.5, 0.5)
pl = bpy.data.lights.new("CutawayGlow", "POINT")
pl.energy = 0.55
pl.color = (1.0, 0.92, 0.78)
plo = bpy.data.objects.new("CutawayGlow", pl)
bpy.context.scene.collection.objects.link(plo)
plo.location = (0.05, 0.22, 0.20)

cam_loc = Vector((0.38, 0.50, 0.34))
target = Vector((-0.012, -0.008, 0.048))
cam = camera("Cam", tuple(cam_loc), tuple(target), lens=62, fstop=6.3,
             focus_dist=(cam_loc - Vector((HX, HY, 0.055))).length)
bpy.context.view_layer.update()
cam_m = cam.matrix_world
right = cam_m.col[0].xyz.normalized()
up = cam_m.col[1].xyz.normalized()
fwd = -cam_m.col[2].xyz.normalized()

# 3D arrow pointing at hero solenoid coil
tip = Vector((HX + 0.013, HY + 0.010, 0.068))
tail = tip + right * 0.085 + up * 0.070 - fwd * 0.01
direction = (tip - tail).normalized()
shaft_end = tail + direction * ((tip - tail).length - 0.024)
cyl_between("ArrowShaft", tail, shaft_end, 0.0036, yellow_solid)
bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=0.0105, radius2=0.0,
                                depth=0.026, location=shaft_end + direction * 0.013)
cone = bpy.context.active_object
cone.name = "ArrowHead"
cone.rotation_mode = "QUATERNION"
cone.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(direction)
cone.data.materials.append(yellow_solid)
bpy.ops.object.shade_smooth_by_angle(angle=0.6)

# label plate + text, lower safe area
# label card standing on the studio floor in front of the unit (lower frame)
label_centre = Vector((0.085, 0.095, 0.028))
plate_w = 0.150
plate = rounded_box("LabelPlate", (plate_w, plate_w * 0.20, 0.004),
                    tuple(label_centre),
                    principled("Plate", (0.02, 0.02, 0.024), rough=0.4),
                    radius=0.008)
plate.rotation_mode = "QUATERNION"
plate.rotation_quaternion = cam_m.to_quaternion()
bar = rounded_box("LabelBar", (plate_w * 0.035, plate_w * 0.20, 0.005),
                  tuple(label_centre - right * plate_w * 0.4825 - fwd * 0.0005),
                  yellow_solid, radius=0.002)
bar.rotation_mode = "QUATERNION"
bar.rotation_quaternion = cam_m.to_quaternion()

td = bpy.data.curves.new("LabelText", "FONT")
td.body = "SOLENOID VALVE"
td.font = bpy.data.fonts.load("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
td.size = plate_w * 0.105
td.align_x = "CENTER"
td.align_y = "CENTER"
td.extrude = 0.0012
td.bevel_depth = 0.0004
text_o = bpy.data.objects.new("LabelText", td)
bpy.context.scene.collection.objects.link(text_o)
text_o.location = label_centre - fwd * 0.0045 + right * plate_w * 0.02
text_o.rotation_mode = "QUATERNION"
text_o.rotation_quaternion = cam_m.to_quaternion()
td.materials.append(principled("LabelWhite", (0.95, 0.95, 0.95), rough=0.4,
                               emission=(1, 1, 1), emission_strength=0.85))

tube("LeaderLine",
     [tuple(label_centre + up * plate_w * 0.10 + right * plate_w * 0.32),
      tuple((label_centre + tail) / 2 + up * 0.03),
      tuple(tail)],
     0.0015, yellow_glow)

here = os.path.dirname(os.path.abspath(__file__))
render_to(os.path.join(here, "validation_05_hcu_cutaway.png"))
