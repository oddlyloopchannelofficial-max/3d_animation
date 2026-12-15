"""Validation 03: caliper cutaway with yellow outline, 3D arrow, label.
Section plane through both piston axes (caliper local y=0, y>0 half removed).
Glow: emissive outline geometry + post_bloom.py (Blender 5.2 compositor
requires libEGL/GPU and exits headless on this machine — verified).
"""
import bpy, bmesh, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector, Quaternion, Matrix
from common import *
from brake import (caliper_mats, build_rotor, build_backing, build_caliper,
                   CAL_R, PISTON_R)

clean_scene()
setup_render(samples=80)
hdri_world(strength=0.85, rot_z=0.6, visible=False)
backdrop(dist=0.65, size=4.2)

mats = caliper_mats()
section_mats = {
    "default": principled("Section", (0.72, 0.68, 0.63), rough=0.55),
    "CaliperBody": principled("SectionCaliper", (0.52, 0.28, 0.25), rough=0.5),
    "Bridge": principled("SectionBridge", (0.52, 0.28, 0.25), rough=0.5),
    "PistonHousing": principled("SectionHousing", (0.52, 0.28, 0.25), rough=0.5),
    "Rib": principled("SectionRib", (0.52, 0.28, 0.25), rough=0.5),
    "BridgeRib": principled("SectionBridgeRib", (0.52, 0.28, 0.25), rough=0.5),
    "Pad": principled("SectionPad", (0.28, 0.24, 0.21), rough=0.9),
    "Backing": principled("SectionBacking", (0.55, 0.57, 0.60), metallic=0.8, rough=0.4),
    "Piston": principled("SectionPiston", (0.78, 0.80, 0.83), metallic=0.85, rough=0.32),
    "FluidChamber": principled("SectionFluid", (0.95, 0.48, 0.02), rough=0.15,
                               emission=(0.9, 0.38, 0.0), emission_strength=0.9),
    "Seal": principled("SectionSeal", (0.05, 0.05, 0.055), rough=0.8),
    "DustBoot": principled("SectionBoot", (0.05, 0.05, 0.055), rough=0.8),
}

ANGLE = 18
asm = empty("BrakeAssembly")
build_rotor(asm, mats)
build_backing(asm, mats)
res = build_caliper(asm, mats, angle_deg=ANGLE, cutaway=True,
                    section_mats=section_mats)
cal = res["empty"]
# push hose behind the assembly in this view so it does not cross the cutaway
_hose = bpy.data.objects.get("BrakeHose")
if _hose:
    _hose.location.z -= 0.055
    _hose.data.bevel_depth = 0.006
bpy.context.view_layer.update()

YELLOW = (1.0, 0.83, 0.0)  # #FFD400 in linear-ish terms for emission
yellow_glow = principled("YellowGlow", YELLOW, rough=0.4,
                         emission=YELLOW, emission_strength=3.2)
yellow_solid = principled("YellowArrow", (1.0, 0.72, 0.0), rough=0.35,
                          emission=YELLOW, emission_strength=0.55)

# hero piston = outboard, x=+0.05 (index 1)
hero = res["pistons"][1]
# inverted-hull outline: scaled copy, backfaces emissive, frontfaces transparent
hull = hero.copy()
hull.data = hero.data.copy()
bpy.context.scene.collection.objects.link(hull)
hull.parent = cal
hull.matrix_parent_inverse = cal.matrix_world.inverted()
centre = Vector((0.05, 0, 0.046))
for v in hull.data.vertices:
    # hero mesh verts are in caliper-local coords (lathe loc offset applied? no:
    # lathe builds around origin, object loc=(px,0,0) local) -> verts local to piston
    v.co.x *= 1.16
    v.co.y *= 1.16
    v.co.z = 0.046 + (v.co.z - 0.046) * 1.10
hull.data.materials.clear()
hull_mat = bpy.data.materials.new("OutlineHull")
hull_mat.use_nodes = True
nt = hull_mat.node_tree
nt.nodes.clear()
out_n = nt.nodes.new("ShaderNodeOutputMaterial")
mix = nt.nodes.new("ShaderNodeMixShader")
geo = nt.nodes.new("ShaderNodeNewGeometry")
transp = nt.nodes.new("ShaderNodeBsdfTransparent")
emit = nt.nodes.new("ShaderNodeEmission")
emit.inputs["Color"].default_value = (*YELLOW, 1)
emit.inputs["Strength"].default_value = 4.0
nt.links.new(geo.outputs["Backfacing"], mix.inputs["Fac"])
nt.links.new(transp.outputs[0], mix.inputs[1])
nt.links.new(emit.outputs[0], mix.inputs[2])
nt.links.new(mix.outputs[0], out_n.inputs["Surface"])
hull.data.materials.append(hull_mat)
hull.visible_shadow = False

# emissive half-ring on piston face rim (guaranteed readable outline)
ring = torus("PistonOutlineRing", PISTON_R + 0.0022, 0.0017, (0.05, 0, 0.0345),
             yellow_glow, parent=cal)
cutter = rounded_box("cutter", (0.3, 0.15, 0.3), (0.05, 0.075, 0.0345),
                     yellow_glow, radius=0.001, parent=cal)
mw = ring.matrix_world.copy(); ring.parent = None; ring.matrix_world = mw
cmw = cutter.matrix_world.copy(); cutter.parent = None; cutter.matrix_world = cmw
boolean_cut(ring, cutter)
ring.parent = cal
ring.matrix_parent_inverse = cal.matrix_world.inverted()
ring.visible_shadow = False

# world position of hero piston centre (section face)
bpy.context.view_layer.update()
piston_world = cal.matrix_world @ Vector((0.05, 0.0, 0.046))
radial = Vector((math.cos(math.radians(ANGLE)), math.sin(math.radians(ANGLE)), 0))

area_light("KeySoftbox", (0.55, 0.55, 0.75), (0.05, 0, 0), 10, 0.7)
area_light("Rim", (-0.65, 0.35, -0.15), (0, 0, 0), 7, 0.5, color=(0.85, 0.92, 1.0))
area_light("Fill", (-0.55, -0.45, 0.65), (0, 0, 0), 3, 0.6)
# small warm point inside cutaway so internals read
pl = bpy.data.lights.new("CutawayGlow", "POINT")
pl.energy = 0.35
pl.color = (1.0, 0.9, 0.75)
plo = bpy.data.objects.new("CutawayGlow", pl)
bpy.context.scene.collection.objects.link(plo)
plo.location = piston_world + radial * 0.10 + Vector((0, 0.05, 0.10))

cal_centre = Vector((CAL_R * math.cos(math.radians(ANGLE)),
                     CAL_R * math.sin(math.radians(ANGLE)), 0))
cam_loc = cal_centre + radial * 0.52 + Vector((-0.04, 0.20, 0.42))
target = cal_centre + Vector((-0.045, -0.035, 0))
cam = camera("Cam", tuple(cam_loc), tuple(target), lens=68, fstop=5.6,
             focus_dist=(cam_loc - piston_world).length, up_hint=(0, 1, 0))
bpy.context.view_layer.update()
cam_m = cam.matrix_world
right = cam_m.col[0].xyz.normalized()
up = cam_m.col[1].xyz.normalized()
fwd = -cam_m.col[2].xyz.normalized()

# emissive outline tracing the piston section profile (caliper local y=0 plane)
for p1, p2 in [((0.029, 0.0015, 0.034), (0.071, 0.0015, 0.034)),
               ((0.071, 0.0015, 0.034), (0.071, 0.0015, 0.058)),
               ((0.071, 0.0015, 0.058), (0.029, 0.0015, 0.058)),
               ((0.029, 0.0015, 0.058), (0.029, 0.0015, 0.034))]:
    seg = cyl_between("PistonSectionOutline", p1, p2, 0.0017, yellow_glow,
                      parent=cal)
    seg.visible_shadow = False

# 3D arrow pointing at the piston, tail placed in camera space (in-frame)
tip = piston_world + radial * 0.018 + up * 0.010
tail = tip + right * 0.115 + up * 0.095 - fwd * 0.01
direction = (tip - tail).normalized()
shaft_end = tail + direction * ((tip - tail).length - 0.026)
cyl_between("ArrowShaft", tail, shaft_end, 0.004, yellow_solid)
bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=0.0115, radius2=0.0,
                                depth=0.028, location=shaft_end + direction * 0.014)
cone = bpy.context.active_object
cone.name = "ArrowHead"
cone.rotation_mode = "QUATERNION"
cone.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(direction)
cone.data.materials.append(yellow_solid)
bpy.ops.object.shade_smooth_by_angle(angle=0.6)

# label plate + text in lower safe area, facing camera
dist = 0.66
frame_h = 2 * dist * math.tan(cam.data.angle_y / 2)
label_centre = cam_loc + fwd * dist + up * (-frame_h * 0.40) + right * (-frame_h * 0.10)
plate_w = frame_h * 0.62
plate = rounded_box("LabelPlate", (plate_w, plate_w * 0.21, 0.004),
                    tuple(label_centre), principled("Plate", (0.02, 0.02, 0.024),
                                                    rough=0.4),
                    radius=0.008)
plate.rotation_mode = "QUATERNION"
plate.rotation_quaternion = cam_m.to_quaternion()
# yellow accent bar on plate left edge
bar = rounded_box("LabelBar", (plate_w * 0.035, plate_w * 0.21, 0.005),
                  tuple(label_centre - right * plate_w * 0.4825 - fwd * 0.0005),
                  yellow_solid, radius=0.002)
bar.rotation_mode = "QUATERNION"
bar.rotation_quaternion = cam_m.to_quaternion()

td = bpy.data.curves.new("LabelText", "FONT")
td.body = "BRAKE PISTON"
td.font = bpy.data.fonts.load("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
td.size = plate_w * 0.125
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

# leader line label -> arrow tail
tube("LeaderLine",
     [tuple(label_centre + up * plate_w * 0.10 + right * plate_w * 0.30),
      tuple((label_centre + tail) / 2 + up * 0.05),
      tuple(tail)],
     0.0016, yellow_glow)

here = os.path.dirname(os.path.abspath(__file__))
render_to(os.path.join(here, "validation_03_cutaway_annotated.png"))
