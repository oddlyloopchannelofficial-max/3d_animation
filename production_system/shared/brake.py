"""Disc brake assembly builder (rotor axis = Z, outboard = +Z).
Real-world scale: 340 mm vented rotor. Used by validation 02 (macro) and
03 (cutaway). Caliper built in local frame: X tangential, Y radial-out, Z axial.
"""
import bpy, bmesh, math
from mathutils import Vector
from common import (principled, add_noise_bump, lathe, rounded_box, cyl, tube,
                    torus, empty, boolean_cut, apply_modifiers, mesh_from_bmesh,
                    finish_obj, recalc)

ROTOR_R = 0.170
CAL_R = 0.148          # caliper centre radius
PAD_Z = (0.017, 0.028)  # friction block z span (outboard)
BACK_Z = (0.028, 0.033)  # backing plate z span
BODY_Z = (0.033, 0.065)  # caliper body z span
PISTON_R = 0.021
PISTON_X = (-0.05, 0.05)


def rotor_material():
    m = principled("CastIronRotor", (0.25, 0.26, 0.28), metallic=0.92, rough=0.4)
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    length = nt.nodes.new("ShaderNodeVectorMath")
    length.operation = "LENGTH"
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = 1400.0
    sine = nt.nodes.new("ShaderNodeMath"); sine.operation = "SINE"
    rng = nt.nodes.new("ShaderNodeMapRange")
    rng.inputs["From Min"].default_value = -1.0
    rng.inputs["From Max"].default_value = 1.0
    rng.inputs["To Min"].default_value = 0.34
    rng.inputs["To Max"].default_value = 0.45
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["X"], comb.inputs["X"])
    nt.links.new(sep.outputs["Y"], comb.inputs["Y"])
    nt.links.new(comb.outputs["Vector"], length.inputs[0])
    nt.links.new(length.outputs["Value"], mul.inputs[0])
    nt.links.new(mul.outputs[0], sine.inputs[0])
    nt.links.new(sine.outputs[0], rng.inputs["Value"])
    nt.links.new(rng.outputs["Result"], bsdf.inputs["Roughness"])
    # fine cast grain
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 260.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.35
    bump.inputs["Distance"].default_value = 0.0006
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def build_rotor(parent, mats, drilled=True):
    # vented ring: C-channel cross-section (two cheeks + inner web)
    profile = [(0.105, -0.016), (0.166, -0.016), (0.170, -0.011), (0.170, -0.008),
               (0.113, -0.008), (0.113, 0.008), (0.170, 0.008), (0.170, 0.011),
               (0.166, 0.016), (0.105, 0.016)]
    rotor = lathe("Rotor", profile, mats["rotor"], segments=128, parent=parent)
    if drilled:
        # 20 cross-drilled holes through both cheeks, one joined cutter
        cutters = []
        for i in range(20):
            a = 2 * math.pi * i / 20 + 0.1
            r = 0.144 if i % 2 == 0 else 0.128
            c = cyl("hole", 0.0034, 0.05, (r * math.cos(a), r * math.sin(a), 0),
                    None, parent=parent, vertices=20)
            cutters.append(c)
        bpy.context.view_layer.objects.active = cutters[0]
        for c in cutters:
            c.select_set(True)
        bpy.ops.object.join()
        cutter = bpy.context.active_object
        cutter.parent = None
        boolean_cut(rotor, cutter, material_mode="INDEX")
        rotor.parent = parent
    # vent vanes between cheeks
    for i in range(36):
        a = 2 * math.pi * i / 36
        v = rounded_box("Vane", (0.052, 0.004, 0.015),
                        (0.141 * math.cos(a), 0.141 * math.sin(a), 0),
                        mats["rotor_dark"], radius=0.0015,
                        rot=(0, 0, a + 0.35), parent=parent)
    # wear groove rings on outboard face
    for r in (0.120, 0.158):
        torus("Groove", r, 0.0009, (0, 0, 0.0158), mats["dark"], parent=parent)
    # aluminium bell / hat
    hat_profile = [(0.033, 0.031), (0.072, 0.031), (0.080, 0.023), (0.104, 0.013),
                   (0.112, 0.005), (0.112, -0.005), (0.100, -0.005),
                   (0.080, 0.013), (0.072, 0.021), (0.033, 0.021)]
    lathe("Hat", hat_profile, mats["bell"], segments=96, parent=parent)
    # floating bobbins joining hat to ring
    for i in range(10):
        a = 2 * math.pi * i / 10 + 0.31
        cyl("Bobbin", 0.0055, 0.010, (0.108 * math.cos(a), 0.108 * math.sin(a), 0.004),
            mats["steel"], parent=parent, vertices=24)
    # hub face, studs, lug nuts, centre cap
    cyl("HubFace", 0.066, 0.012, (0, 0, 0.026), mats["steel_dark"], parent=parent,
        bevel=0.002)
    for i in range(5):
        a = 2 * math.pi * i / 5 + math.pi / 2
        x, y = 0.057 * math.cos(a), 0.057 * math.sin(a)
        cyl("Stud", 0.006, 0.030, (x, y, 0.040), mats["steel"], parent=parent,
            vertices=20)
        cyl("LugNut", 0.0105, 0.013, (x, y, 0.040), mats["zinc"], parent=parent,
            vertices=6, bevel=0.0012)
        cyl("Washer", 0.0125, 0.0025, (x, y, 0.033), mats["zinc"], parent=parent,
            vertices=28)
    for r in (0.085, 0.098):
        torus("BellGroove", r, 0.0012, (0, 0, 0.0205), mats["dark"], parent=parent)
    cyl("CentreCap", 0.031, 0.006, (0, 0, 0.033), mats["plastic"], parent=parent,
        bevel=0.002)
    torus("CapRing", 0.024, 0.0016, (0, 0, 0.036), mats["zinc"], parent=parent)
    return rotor


def build_backing(parent, mats):
    # dust shield + hub carrier + tone ring + wheel-speed sensor
    profile = [(0.045, -0.030), (0.150, -0.034), (0.180, -0.038), (0.186, -0.030),
               (0.182, -0.026), (0.150, -0.028), (0.045, -0.024)]
    lathe("DustShield", profile, mats["shield"], segments=96, parent=parent)
    cyl("Carrier", 0.052, 0.055, (0, 0, -0.045), mats["cast_dark"], parent=parent,
        bevel=0.004)
    cyl("Bearing", 0.040, 0.030, (0, 0, -0.020), mats["steel_dark"], parent=parent)
    for i in range(44):  # ABS tone ring teeth
        a = 2 * math.pi * i / 44
        rounded_box("ToneTooth", (0.007, 0.0045, 0.009),
                    (0.074 * math.cos(a), 0.074 * math.sin(a), -0.026),
                    mats["steel_dark"], radius=0.001, rot=(0, 0, a), parent=parent)
    # sensor at lower-left, tip near tone ring, cable leaving frame
    a = math.radians(215)
    tip = Vector((0.082 * math.cos(a), 0.082 * math.sin(a), -0.026))
    out = Vector((0.115 * math.cos(a), 0.115 * math.sin(a), -0.030))
    from common import cyl_between
    cyl_between("SensorBody", tip, out, 0.0075, mats["plastic"], parent=parent)
    cyl_between("SensorTip", tip - (out - tip).normalized() * 0.008, tip, 0.0045,
                mats["zinc"], parent=parent)
    tube("SensorCable",
         [tuple(out), (-0.13, -0.10, -0.05), (-0.20, -0.16, -0.07),
          (-0.30, -0.24, -0.09)],
         0.0032, mats["rubber"], parent=parent)


def caliper_paint_material():
    """Cast-iron caliper with baked enamel: deep red, orange-peel bump,
    roughness variation, pointiness-driven edge wear (lighter worn edges,
    darker grime in recesses). Less toy-red than a flat glossy red."""
    m = principled("CaliperRed", (0.30, 0.009, 0.006), metallic=0.05, rough=0.44,
                   coat=0.35, coat_rough=0.38)
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    # orange-peel cast texture
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 420.0
    noise.inputs["Detail"].default_value = 5.0
    noise.inputs["Roughness"].default_value = 0.75
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.55
    bump.inputs["Distance"].default_value = 0.0009
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    # roughness variation from a coarser noise (heat/brake-dust mottling)
    noise2 = nt.nodes.new("ShaderNodeTexNoise")
    noise2.inputs["Scale"].default_value = 55.0
    noise2.inputs["Detail"].default_value = 4.0
    rng = nt.nodes.new("ShaderNodeMapRange")
    rng.inputs["From Min"].default_value = 0.25
    rng.inputs["From Max"].default_value = 0.85
    rng.inputs["To Min"].default_value = 0.34
    rng.inputs["To Max"].default_value = 0.62
    nt.links.new(tc.outputs["Object"], noise2.inputs["Vector"])
    nt.links.new(noise2.outputs["Fac"], rng.inputs["Value"])
    nt.links.new(rng.outputs["Result"], bsdf.inputs["Roughness"])
    # edge wear: pointiness -> lighter, desaturated red on exposed edges;
    # low pointiness (recesses) -> darker grime tint
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    wear_ramp = nt.nodes.new("ShaderNodeValToRGB")
    wear_ramp.color_ramp.elements[0].position = 0.42
    wear_ramp.color_ramp.elements[0].color = (0.10, 0.004, 0.003, 1)   # grime
    wear_ramp.color_ramp.elements[1].position = 0.62
    wear_ramp.color_ramp.elements[1].color = (0.22, 0.009, 0.006, 1)   # base red
    el = wear_ramp.color_ramp.elements.new(0.85)
    el.color = (0.42, 0.07, 0.05, 1)                                    # worn edge
    nt.links.new(geo.outputs["Pointiness"], wear_ramp.inputs["Fac"])
    nt.links.new(wear_ramp.outputs["Color"], bsdf.inputs["Base Color"])
    return m


def caliper_mats():
    mats = {
        "rotor": rotor_material(),
        "rotor_dark": principled("RotorDark", (0.16, 0.16, 0.17), metallic=0.85, rough=0.55),
        "bell": principled("BellAlu", (0.17, 0.175, 0.185), metallic=0.9, rough=0.38),
        "steel": principled("Steel", (0.55, 0.57, 0.60), metallic=1.0, rough=0.28),
        "steel_dark": principled("SteelDark", (0.22, 0.23, 0.25), metallic=0.95, rough=0.42),
        "zinc": principled("Zinc", (0.62, 0.65, 0.68), metallic=1.0, rough=0.22),
        "cast_dark": add_noise_bump(principled("CastDark", (0.09, 0.09, 0.095),
                                               metallic=0.6, rough=0.7), 90, 0.4, 0.0015),
        "shield": principled("Shield", (0.07, 0.075, 0.08), metallic=0.7, rough=0.6),
        "plastic": principled("Plastic", (0.02, 0.02, 0.022), rough=0.45, specular=0.6),
        "rubber": add_noise_bump(principled("Rubber", (0.012, 0.012, 0.013), rough=0.92),
                                 120, 0.3, 0.001),
        "dark": principled("Dark", (0.01, 0.01, 0.01), rough=0.9),
        "caliper": caliper_paint_material(),
        "pad": add_noise_bump(principled("PadFriction", (0.045, 0.04, 0.038), rough=0.95),
                              300, 0.6, 0.0012),
        "backing": principled("PadBacking", (0.30, 0.31, 0.33), metallic=0.9, rough=0.45),
        "piston": principled("PistonSteel", (0.60, 0.62, 0.65), metallic=1.0, rough=0.18),
        "seal": principled("SealRubber", (0.015, 0.015, 0.016), rough=0.85),
        "fluid": principled("BrakeFluid", (0.85, 0.42, 0.02), rough=0.08,
                            transmission=0.55, ior=1.4,
                            emission=(0.45, 0.18, 0.0), emission_strength=0.25),
    }
    return mats


def build_caliper(parent, mats, angle_deg=55, cutaway=False, section_mats=None):
    """Returns dict of key objects (pistons list etc.) in caliper local frame."""
    th = math.radians(angle_deg)
    cal = empty("Caliper", loc=(CAL_R * math.cos(th), CAL_R * math.sin(th), 0),
                rot=(0, 0, th - math.pi / 2), parent=parent)
    out = {"empty": cal, "pistons": []}
    body_h = BODY_Z[1] - BODY_Z[0]
    body_c = sum(BODY_Z) / 2
    bodies = []
    for side in (1, -1):
        b = rounded_box("CaliperBody", (0.205, 0.095, body_h),
                        (0, 0, side * body_c), mats["caliper"], radius=0.016,
                        parent=cal, segments=5)
        apply_modifiers(b)
        for v in b.data.vertices:  # taper cast body toward its ends
            t = max(0.0, (abs(v.co.x) - 0.055) / 0.05)
            v.co.y *= max(0.62, 1.0 - 0.38 * t)
            if abs(v.co.x) > 0.09:
                v.co.z *= 0.92
        bodies.append(b)
        # piston housing bumps on outer faces
        for px in PISTON_X:
            cyl("PistonHousing", 0.024, 0.014, (px, 0, side * (BODY_Z[1] + 0.003)),
                mats["caliper"], parent=cal, vertices=40, bevel=0.005)
            torus("HousingRing", 0.016, 0.0018, (px, 0, side * (BODY_Z[1] + 0.010)),
                  mats["caliper"], parent=cal)
        # face bolts joining caliper halves + machined step on housings
        for bx in (-0.078, 0.078):
            for by in (-0.028, 0.028):
                cyl("FaceBolt", 0.005, 0.008, (bx, by, side * (BODY_Z[1] + 0.001)),
                    mats["zinc"], parent=cal, vertices=6)
        for px in PISTON_X:
            cyl("HousingStep", 0.013, 0.006, (px, 0, side * (BODY_Z[1] + 0.011)),
                mats["caliper"], parent=cal, vertices=36, bevel=0.002)
        # cast ribs
        for rx in (-0.085, 0.0, 0.085):
            rounded_box("Rib", (0.009, 0.058, 0.005), (rx, 0, side * (BODY_Z[1] + 0.001)),
                        mats["caliper"], radius=0.003, parent=cal)
    # bridge over rotor outer edge (two windows either side of centre rib)
    bridge = rounded_box("Bridge", (0.19, 0.028, 2 * BODY_Z[1] - 0.01), (0, 0.038, 0),
                         mats["caliper"], radius=0.010, parent=cal, segments=5)
    rounded_box("BridgeRib", (0.030, 0.012, 2 * BODY_Z[1]), (0, 0.052, 0),
                mats["caliper"], radius=0.005, parent=cal)
    # pads + backing plates + retaining clip
    pads = []
    for side in (1, -1):
        p = rounded_box("Pad", (0.150, 0.060, PAD_Z[1] - PAD_Z[0]),
                        (0, -0.009, side * sum(PAD_Z) / 2), mats["pad"],
                        radius=0.004, parent=cal)
        bk = rounded_box("Backing", (0.156, 0.064, BACK_Z[1] - BACK_Z[0]),
                         (0, -0.009, side * sum(BACK_Z) / 2), mats["backing"],
                         radius=0.002, parent=cal)
        pads += [p, bk]
        # pad wear groove
        rounded_box("PadGroove", (0.006, 0.058, 0.002), (0, -0.009, side * (PAD_Z[0] - 0.0005)),
                    mats["dark"], radius=0.001, parent=cal)
    # guide / retaining pins through bridge
    for px in (-0.062, 0.062):
        cyl("PadPin", 0.0035, 2 * BODY_Z[1] + 0.012, (px, 0.030, 0), mats["zinc"],
            parent=cal, vertices=20)
    # pistons, seals, dust boots, fluid (both sides; hero detail outboard)
    pistons, fluids, seals = [], [], []
    for side in (1, -1):
        for px in PISTON_X:
            # cup piston: lathe profile, face toward pad
            prof = [(0.0, 0.034), (0.019, 0.034), (PISTON_R, 0.037),
                    (PISTON_R, 0.056), (0.018, 0.058), (0.017, 0.045),
                    (0.0, 0.044)]
            if side < 0:
                prof = [(r, -z) for (r, z) in reversed(prof)]
            pist = lathe("Piston", prof, mats["piston"], segments=56,
                         loc=(px, 0, 0), parent=cal)
            pistons.append(pist)
            seal = torus("Seal", PISTON_R + 0.0015, 0.0028,
                         (px, 0, side * 0.050), mats["seal"], parent=cal)
            boot_prof = [(PISTON_R + 0.004, 0.036), (PISTON_R + 0.007, 0.040),
                         (PISTON_R + 0.003, 0.044), (PISTON_R + 0.006, 0.048)]
            if side < 0:
                boot_prof = [(r, -z) for (r, z) in reversed(boot_prof)]
            lathe("DustBoot", boot_prof, mats["seal"], segments=48,
                  loc=(px, 0, 0), parent=cal)
            seals.append(seal)
            fl = cyl("FluidChamber", 0.0195, 0.007, (px, 0, side * 0.061),
                     mats["fluid"], parent=cal, vertices=40)
            fluids.append(fl)
    out["pistons"] = pistons
    out["fluids"] = fluids
    # fluid crossover passage (in section plane y=0) + inlet drilling
    tube("FluidPassage", [(-0.05, 0, 0.0585), (0, 0, 0.0595), (0.05, 0, 0.0585)],
         0.0038, mats["fluid"], parent=cal)
    tube("FluidInlet", [(-0.05, 0, 0.0585), (-0.066, 0.014, 0.055),
                        (-0.070, 0.030, 0.050)],
         0.0038, mats["fluid"], parent=cal)
    # banjo bolt + hose (inlet on top face) and bleed screw
    cyl("Banjo", 0.009, 0.016, (-0.072, 0.052, 0.045), mats["zinc"],
        rot=(math.pi / 2, 0, 0), parent=cal, vertices=6)
    cyl("HoseFerrule", 0.0085, 0.030, (-0.072, 0.072, 0.045), mats["steel_dark"],
        rot=(math.pi / 2, 0, 0), parent=cal, vertices=28)
    tube("BrakeHose", [(-0.072, 0.085, 0.045), (-0.095, 0.155, 0.0),
                       (-0.155, 0.24, -0.06), (-0.25, 0.34, -0.13)],
         0.0072, mats["rubber"], parent=cal)
    cyl("BleedScrew", 0.0045, 0.018, (0.078, 0.052, 0.045), mats["zinc"],
        rot=(math.pi / 2, 0, 0), parent=cal, vertices=6)
    cyl("BleedCap", 0.0058, 0.010, (0.078, 0.062, 0.045), mats["seal"],
        rot=(math.pi / 2, 0, 0), parent=cal, vertices=24)

    if cutaway:
        # Section plane = caliper local y=0 (through both piston axes).
        # Remove y>0 half of bodies, bridge, pads, pistons, seals, fluid.
        targets = bodies + [bridge] + pads + pistons + fluids + seals
        # housings/ribs/boots also need cutting: collect by name
        extra = [o for o in cal.children
                 if o.name.startswith(("PistonHousing", "HousingRing", "HousingStep", "FaceBolt", "Rib", "DustBoot",
                                       "BridgeRib", "PadGroove"))]
        for o in targets + extra:
            sm = section_mats.get(o.name.split(".")[0], section_mats["default"])
            cutter = rounded_box("cutter", (0.6, 0.3, 0.6), (0, 0.15, 0), sm,
                                 radius=0.001, parent=cal)
            # boolean in world space: unparent keeping transform
            mw = o.matrix_world.copy()
            o.parent = None
            o.matrix_world = mw
            cmw = cutter.matrix_world.copy()
            cutter.parent = None
            cutter.matrix_world = cmw
            boolean_cut(o, cutter)
            o.parent = cal
            o.matrix_parent_inverse = cal.matrix_world.inverted()
    return out
