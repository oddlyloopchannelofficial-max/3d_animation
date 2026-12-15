"""Validation 01: generic unbranded sedan in natural cinematic environment.
Procedural lofted body (no CC0 hero car exists), asphalt PBR + Poly Haven HDRI.
Car forward = +X, length 4.65 m, width 1.82 m, height 1.45 m, wheelbase 2.75 m.
"""
import bpy, bmesh, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector, Quaternion, Matrix
from common import *

clean_scene()
setup_render(samples=64)
hdri_world(strength=0.75, rot_z=2.2, visible=True)
sun("Sun", 3.2, (52, 18, -115), angle_deg=2.5)

# ------------------------------------------------------------------ materials
paint = paint_mat()
black_gloss = principled("BlackGloss", (0.008, 0.008, 0.01), rough=0.18, coat=1.0)
plastic = principled("PlasticTrim", (0.015, 0.015, 0.017), rough=0.55, specular=0.6)
chrome = principled("Chrome", (0.75, 0.78, 0.82), metallic=1.0, rough=0.12)
glass = glass_mat()
rubber = add_noise_bump(principled("TireRubber", (0.014, 0.014, 0.015), rough=0.94),
                        160, 0.35, 0.0012)
rim_mat = principled("RimSilver", (0.55, 0.57, 0.60), metallic=1.0, rough=0.24)
rim_dark = principled("RimDark", (0.05, 0.05, 0.055), metallic=0.8, rough=0.4)
steel = principled("Steel", (0.45, 0.47, 0.50), metallic=1.0, rough=0.35)
red_lens = principled("TailLens", (0.45, 0.01, 0.01), rough=0.15, coat=1.0,
                      emission=(0.8, 0.02, 0.02), emission_strength=0.7)
lens_clear = principled("HeadLens", (0.8, 0.88, 0.92), rough=0.05, alpha=0.35)
drl = principled("DRL", (0.9, 0.95, 1.0), emission=(0.85, 0.92, 1.0),
                 emission_strength=3.0)
interior_mat = principled("Interior", (0.065, 0.065, 0.07), rough=0.9)
seat_mat = add_noise_bump(principled("SeatFabric", (0.14, 0.14, 0.155), rough=0.95),
                          200, 0.3, 0.001)

# ------------------------------------------------------------------ body loft
def section(hw, zb, top, shape):
    return [(yf * hw, zb + zf * (top - zb)) for (yf, zf) in shape]

BODY_SHAPE = [(0, 0.04), (0.45, 0.0), (0.80, 0.05), (0.97, 0.24), (1.0, 0.50),
              (0.995, 0.74), (0.95, 0.91), (0.80, 0.985), (0.45, 1.0), (0, 1.01)]
# (x, half-width, bottom z, top z)
BODY_STATIONS = [
    (-2.33, 0.78, 0.30, 0.99), (-2.28, 0.875, 0.24, 1.02),
    (-2.05, 0.90, 0.18, 1.04), (-1.70, 0.91, 0.15, 1.01),
    (-1.375, 0.915, 0.14, 0.985), (-0.90, 0.90, 0.14, 0.97),
    (-0.20, 0.895, 0.14, 0.96), (0.50, 0.895, 0.14, 0.96),
    (0.95, 0.90, 0.14, 0.965), (1.375, 0.915, 0.14, 0.94),
    (1.75, 0.905, 0.15, 0.895), (2.05, 0.885, 0.17, 0.835),
    (2.25, 0.85, 0.20, 0.775), (2.33, 0.76, 0.27, 0.71),
]
body = loft("Body", [(x, section(hw, zb, top, BODY_SHAPE))
                     for (x, hw, zb, top) in BODY_STATIONS], paint)
subdiv(body, 2)
apply_modifiers(body)
# wheel arch cutouts
for ax in (1.375, -1.375):
    cutter = cyl("arch", 0.378, 2.2, (ax, 0, 0.335), plastic,
                 rot=(math.pi / 2, 0, 0), vertices=64)
    boolean_cut(body, cutter, material_mode="TRANSFER")
# dark inner arch tubs so you cannot see through the car
for ax in (1.375, -1.375):
    for side in (1, -1):
        cyl("ArchTub", 0.368, 0.06, (ax, side * 0.62, 0.335), plastic,
            rot=(math.pi / 2, 0, 0), vertices=48)

CAB_SHAPE = [(0, 0.0), (0.50, 0.0), (0.85, 0.03), (0.98, 0.20), (1.0, 0.48),
             (0.96, 0.76), (0.82, 0.93), (0.50, 1.0), (0, 1.02)]
CAB_STATIONS = [
    (-1.58, 0.54, 0.96, 1.04), (-1.38, 0.74, 0.93, 1.19),
    (-1.05, 0.815, 0.92, 1.375), (-0.55, 0.835, 0.92, 1.425),
    (0.0, 0.84, 0.92, 1.43), (0.45, 0.835, 0.92, 1.41),
    (0.80, 0.79, 0.93, 1.28), (1.05, 0.70, 0.95, 1.08),
    (1.20, 0.54, 0.96, 0.99),
]
cabin = loft("Cabin", [(x, section(hw, zb, top, CAB_SHAPE))
                       for (x, hw, zb, top) in CAB_STATIONS], glass)
cabin.data.materials.append(paint)
cabin.data.materials.append(black_gloss)
# assign roof / pillars on coarse mesh; subdivision smooths the boundaries
for poly in cabin.data.polygons:
    c = poly.center
    if c.z > 1.335 and abs(poly.normal.z) > 0.35 and abs(c.y) < 0.58 and c.x < 0.55:
        poly.material_index = 1          # painted roof
    elif c.x > 0.68 and c.z > 1.02 and abs(c.y) > 0.58:
        poly.material_index = 2          # A-pillars / windshield frame
    elif c.x < -1.35 and c.z > 1.05 and abs(c.y) > 0.50:
        poly.material_index = 1          # C-pillars
    elif abs(c.x + 0.02) < 0.07 and abs(c.y) > 0.55 and c.z > 1.0:
        poly.material_index = 2          # B-pillars
    else:
        poly.material_index = 0          # glass
subdiv(cabin, 2)

# interior silhouettes visible through glass
rounded_box("InteriorTub", (2.3, 1.42, 0.55), (-0.15, 0, 0.72), interior_mat, radius=0.08)
rounded_box("Dash", (0.42, 1.38, 0.20), (0.78, 0, 0.98), interior_mat, radius=0.06)
for sx, sy in ((0.05, 0.38), (0.05, -0.38)):
    rounded_box("SeatBase", (0.52, 0.52, 0.16), (sx, sy, 0.72), seat_mat, radius=0.06)
    rounded_box("SeatBack", (0.16, 0.52, 0.62), (sx - 0.26, sy, 1.02), seat_mat,
                radius=0.06, rot=(0, math.radians(-12), 0))
    rounded_box("Headrest", (0.13, 0.26, 0.16), (sx - 0.34, sy, 1.36), seat_mat, radius=0.05)
rounded_box("RearBench", (0.55, 1.30, 0.55), (-0.95, 0, 0.85), seat_mat, radius=0.09)
torus("SteeringWheel", 0.185, 0.022, (0.52, 0.38, 1.02), interior_mat,
      rot=(0, math.radians(68), 0))
cyl_between("SteerColumn", (0.72, 0.38, 0.95), (0.54, 0.38, 1.01), 0.028, interior_mat)

# ------------------------------------------------------------------ details
for side in (1, -1):
    y = side * 0.905
    # door handles
    for hx in (0.02, -0.92):
        rounded_box("Handle", (0.17, 0.025, 0.032), (hx, y, 0.875), paint, radius=0.012)
    # door shut lines following side curvature
    shut = principled("ShutLine", (0.004, 0.004, 0.005), rough=0.7)
    for dx in (0.94, -0.04, -1.04):
        tube("DoorShut", [(dx, side * 0.895, 0.34), (dx, side * 0.908, 0.60),
                          (dx, side * 0.892, 0.82), (dx, side * 0.862, 0.94)],
             0.0035, shut)
    tube("DoorShutLow", [(0.94, side * 0.895, 0.34), (0.2, side * 0.90, 0.325),
                         (-0.6, side * 0.90, 0.325), (-1.04, side * 0.895, 0.34)],
         0.0035, shut)
    # side skirt + chrome window line strip
    rounded_box("Skirt", (1.85, 0.045, 0.09), (0, side * 0.83, 0.175), plastic, radius=0.025)
    tube("BeltTrim", [(-1.45, side * 0.845, 0.975), (-0.4, side * 0.862, 0.972),
                      (0.6, side * 0.862, 0.972), (1.08, side * 0.83, 0.975)],
         0.008, chrome)
    # mirrors
    cyl_between("MirrorStalk", (0.88, side * 0.82, 1.0), (0.90, side * 0.96, 1.04),
                0.018, paint)
    rounded_box("Mirror", (0.11, 0.20, 0.115), (0.90, side * 1.0, 1.06), paint,
                radius=0.035)
    rounded_box("MirrorGlass", (0.02, 0.17, 0.09), (0.845, side * 1.0, 1.06),
                chrome, radius=0.008)
    # headlights: housing, lens, twin projectors, DRL strip
    hl = rounded_box("Headlight", (0.26, 0.40, 0.12), (2.12, side * 0.56, 0.71),
                     black_gloss, radius=0.045, rot=(0, 0, side * math.radians(-14)))
    for dy in (-0.09, 0.09):
        cyl("Projector", 0.042, 0.05,
            (2.24, side * 0.56 + dy * math.cos(math.radians(14)),
             0.715), chrome, rot=(0, math.pi / 2, 0), vertices=32)
        cyl("ProjectorLens", 0.034, 0.012, (2.267, side * 0.56 + dy, 0.715),
            drl, rot=(0, math.pi / 2, 0), vertices=32)
    rounded_box("DRL", (0.03, 0.36, 0.022), (2.24, side * 0.56, 0.745), drl,
                radius=0.008, rot=(0, 0, side * math.radians(-14)))
    # taillight segments
    rounded_box("Taillight", (0.07, 0.52, 0.10), (-2.315, side * 0.47, 0.885),
                red_lens, radius=0.035, rot=(0, 0, side * math.radians(10)))
    # exhaust tips
    cyl("Exhaust", 0.038, 0.10, (-2.33, side * 0.58, 0.30), chrome,
        rot=(0, math.pi / 2, 0), vertices=32)
    cyl("ExhaustHole", 0.030, 0.012, (-2.382, side * 0.58, 0.30),
        principled("ExhaustDark", (0.01, 0.01, 0.01), rough=0.9),
        rot=(0, math.pi / 2, 0), vertices=32)

# grille + lower intake + rear light bar + shark fin
rounded_box("Grille", (0.07, 0.92, 0.20), (2.30, 0, 0.60), black_gloss, radius=0.05)
for gz in (0.545, 0.60, 0.655):
    rounded_box("GrilleSlat", (0.03, 0.84, 0.018), (2.335, 0, gz), chrome, radius=0.007)
rounded_box("Intake", (0.08, 1.25, 0.16), (2.28, 0, 0.345), plastic, radius=0.05)
rounded_box("RearBar", (0.05, 0.55, 0.045), (-2.34, 0, 0.885), red_lens, radius=0.018)
fin = rounded_box("SharkFin", (0.20, 0.035, 0.09), (-0.95, 0, 1.435), paint, radius=0.015)
for v in fin.data.vertices:
    if v.co.z > 0:
        v.co.x -= 0.05
        v.co.y *= 0.4

# ------------------------------------------------------------------ wheels
def build_wheel(parent):
    # tire lathe (axis Z, outboard +Z)
    prof = [(0.208, -0.098), (0.255, -0.116), (0.303, -0.114), (0.329, -0.092),
            (0.335, -0.055), (0.335, 0.055), (0.329, 0.092), (0.303, 0.114),
            (0.255, 0.116), (0.208, 0.098), (0.202, 0.055), (0.202, -0.055)]
    lathe("Tire", prof, rubber, segments=96, parent=parent)
    for gz in (-0.042, 0.0, 0.042):  # circumferential grooves
        torus("TreadGroove", 0.3345, 0.0035, (0, 0, gz),
              principled("GrooveDark", (0.006, 0.006, 0.006), rough=1.0),
              parent=parent)
    for rz in (0.115, -0.115):       # sidewall rings
        torus("SidewallRing", 0.283, 0.0022, (0, 0, rz),
              principled("Sidewall", (0.03, 0.03, 0.032), rough=0.9), parent=parent)
    # tread blocks
    block = rounded_box("TreadBlock", (0.024, 0.080, 0.19), (0.328, 0, 0), rubber,
                        radius=0.006, parent=parent)
    for i in range(1, 44):
        a = 2 * math.pi * i / 44
        b = block.copy()
        bpy.context.scene.collection.objects.link(b)
        b.parent = parent
        b.matrix_parent_inverse = Matrix.Identity(4)
        b.location = (0.328 * math.cos(a), 0.328 * math.sin(a), 0)
        b.rotation_euler = (0, 0, a + (0.16 if i % 2 else -0.16))
    # rim barrel + face
    lathe("RimBarrel", [(0.205, -0.085), (0.212, -0.06), (0.212, 0.075),
                        (0.205, 0.095), (0.196, 0.095), (0.196, -0.085)],
          rim_dark, segments=72, parent=parent)
    # brake disc + caliper behind spokes
    cyl("BrakeDisc", 0.165, 0.026, (0, 0, 0.01), steel, parent=parent, vertices=64)
    cyl("DiscHat", 0.075, 0.035, (0, 0, 0.02), rim_dark, parent=parent, vertices=48)
    rounded_box("WheelCaliper", (0.075, 0.16, 0.075), (-0.135, 0, 0.015),
                principled("CaliperRedCar", (0.5, 0.012, 0.008), rough=0.35, coat=1.0),
                radius=0.02, parent=parent)
    # 5 split spokes (tapered prisms)
    for i in range(5):
        for sgn in (1, -1):
            a = 2 * math.pi * i / 5 + sgn * 0.115
            bm = bmesh.new()
            # trapezoid: wide at hub, narrow at rim; z = outboard face
            pts = [(0.045, -0.023, 0.055), (0.045, 0.023, 0.055),
                   (0.200, 0.013, 0.075), (0.200, -0.013, 0.075),
                   (0.045, -0.023, 0.095), (0.045, 0.023, 0.095),
                   (0.200, 0.013, 0.098), (0.200, -0.013, 0.098)]
            vs = [bm.verts.new(p) for p in pts]
            for f in [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1),
                      (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]:
                bm.faces.new([vs[k] for k in f])
            recalc(bm)
            sp = finish_obj("Spoke", mesh_from_bmesh("Spoke", bm), rim_mat,
                            parent=parent)
            sp.rotation_euler = (0, 0, a)
            bev = sp.modifiers.new("bev", "BEVEL")
            bev.width = 0.006
            bev.segments = 3
    torus("RimLip", 0.204, 0.007, (0, 0, 0.092), rim_mat, parent=parent)
    cyl("Hub", 0.052, 0.05, (0, 0, 0.075), rim_mat, parent=parent, vertices=48,
        bevel=0.006)
    for i in range(5):
        a = 2 * math.pi * i / 5 + 0.31
        cyl("LugNut", 0.011, 0.016, (0.036 * math.cos(a), 0.036 * math.sin(a), 0.098),
            chrome, parent=parent, vertices=6)
    cyl("CentreCap", 0.026, 0.012, (0, 0, 0.10), black_gloss, parent=parent,
        vertices=40, bevel=0.003)


for ax, steer in ((1.375, math.radians(9)), (-1.375, 0.0)):
    for side in (1, -1):
        w = empty("Wheel", loc=(ax, side * 0.798, 0.335))
        q = Quaternion((0, 0, 1), steer) @ Quaternion((1, 0, 0),
                                                      -side * math.pi / 2)
        w.rotation_mode = "QUATERNION"
        w.rotation_quaternion = q
        bpy.context.view_layer.update()
        build_wheel(w)

# ------------------------------------------------------------------ ground
def asphalt_mat():
    m = bpy.data.materials.new("Asphalt")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (2.2, 2.2, 2.2)  # ~4.5 m tile on 10 m UV
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

    def tex(fname, colorspace="sRGB"):
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(os.path.join(ASSETS, fname))
        n.image.colorspace_settings.name = colorspace
        n.extension = "REPEAT"
        nt.links.new(mp.outputs["Vector"], n.inputs["Vector"])
        return n

    diff = tex("asphalt_03_Diffuse_2k.jpg")
    rough = tex("asphalt_03_Rough_2k.jpg", "Non-Color")
    ao = tex("asphalt_03_AO_2k.jpg", "Non-Color")
    nor = tex("asphalt_03_nor_gl_2k.jpg", "Non-Color")
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs[0].default_value = 0.85
    nt.links.new(diff.outputs["Color"], mix.inputs[6])
    nt.links.new(ao.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    nt.links.new(rough.outputs["Color"], bsdf.inputs["Roughness"])
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nm.inputs["Strength"].default_value = 0.85
    nt.links.new(nor.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return m


bpy.ops.mesh.primitive_plane_add(size=10, location=(0, 0, 0))
road = bpy.context.active_object
road.name = "Road"
road.scale = (9, 1.35, 1)
bpy.ops.object.transform_apply(scale=True)
road.data.materials.append(asphalt_mat())

# grass verges either side, noise-displaced, blending to HDRI fields
grass_mat = add_noise_bump(principled("Grass", (0.016, 0.042, 0.010), rough=1.0),
                           60, 0.7, 0.05)
for side in (1, -1):
    bpy.ops.mesh.primitive_plane_add(size=10, location=(0, side * 19.5, -0.04))
    g = bpy.context.active_object
    g.name = "Verge"
    g.scale = (12, 2.2, 1)
    bpy.ops.object.transform_apply(scale=True)
    g.data.materials.append(grass_mat)

# worn white edge line + centre dashes
line_mat = add_noise_bump(principled("RoadPaint", (0.62, 0.62, 0.60), rough=0.85),
                          90, 0.4, 0.01)
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -2.6, 0.004))
el = bpy.context.active_object
el.name = "EdgeLine"
el.scale = (45, 0.13, 1)
bpy.ops.object.transform_apply(scale=True)
el.data.materials.append(line_mat)
for i in range(-4, 5):
    if i == 0:
        continue
    bpy.ops.mesh.primitive_plane_add(size=1, location=(i * 4.5, 2.9, 0.004))
    d = bpy.context.active_object
    d.name = "Dash"
    d.scale = (1.6, 0.13, 1)
    bpy.ops.object.transform_apply(scale=True)
    d.data.materials.append(line_mat)

camera("Cam", (6.6, 3.2, 1.35), (-0.15, 0, 0.58), lens=55, fstop=5.6,
       focus_dist=7.3)

here = os.path.dirname(os.path.abspath(__file__))
render_to(os.path.join(here, "validation_01_vehicle_environment.png"))
