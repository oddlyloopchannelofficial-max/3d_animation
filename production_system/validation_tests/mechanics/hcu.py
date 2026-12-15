"""ABS hydraulic control unit (HCU) builder — reference-based procedural model.

Layout follows a typical Bosch-style ABS/ESP hydraulic unit (generic, no
brand): aluminium valve block, ECU housing on the front face with multi-pin
connector, pump motor cylinder on the left side, six brake-line ports on the
top face (2 master-cylinder inlets, 4 wheel outlets) with flare nuts, steel
gallery core plugs on the right face, mounting bracket with rubber isolators.

Internal variant (cutaway=True): block sectioned at y=0 (front half removed)
revealing 8 solenoid valves (4 inlet + 4 outlet, coil/armature/seat/spring),
drilled galleries shown as amber fluid passages, two low-pressure accumulator
chambers with pistons and springs, and the twin pump pistons with eccentric
cam driven by the motor shaft.

Documented simplifications: real units package the solenoids under the ECU
with the coils engaging pole pieces on the block face; here the valves are
shown in two readable rows inside the block. Gallery routing is schematic
(correct connections, simplified paths). Dimensions are representative
(~170 x 110 x 65 mm block), not a specific production part.
"""
import bpy, math
from mathutils import Vector, Matrix
from common import (principled, add_noise_bump, rounded_box, cyl, cyl_between,
                    tube, torus, empty, boolean_cut, apply_modifiers, lathe)


def hcu_mats():
    alu = add_noise_bump(principled("CastAluminium", (0.33, 0.345, 0.36),
                                    metallic=0.85, rough=0.62), 260, 0.35, 0.0012)
    alu_machined = principled("MachinedAlu", (0.44, 0.455, 0.47),
                              metallic=0.95, rough=0.42)
    section = principled("SectionAlu", (0.66, 0.67, 0.68), metallic=0.75, rough=0.42)
    plastic = add_noise_bump(principled("ECUPlastic", (0.008, 0.008, 0.009),
                                        rough=0.55, specular=0.55), 300, 0.25, 0.0006)
    steel = principled("Steel", (0.55, 0.57, 0.60), metallic=1.0, rough=0.28)
    zinc = principled("Zinc", (0.62, 0.65, 0.68), metallic=1.0, rough=0.22)
    dark_steel = principled("DarkSteel", (0.20, 0.21, 0.23), metallic=0.95, rough=0.42)
    copper = principled("CopperCoil", (0.55, 0.22, 0.07), metallic=1.0, rough=0.35)
    rubber = add_noise_bump(principled("Rubber", (0.012, 0.012, 0.013), rough=0.92),
                            120, 0.3, 0.001)
    fluid = principled("BrakeFluid", (0.85, 0.42, 0.02), rough=0.08,
                       transmission=0.5, ior=1.4,
                       emission=(0.45, 0.18, 0.0), emission_strength=0.35)
    label = principled("LabelPlate", (0.72, 0.73, 0.74), metallic=0.4, rough=0.45)
    return dict(alu=alu, machined=alu_machined, section=section, plastic=plastic,
                steel=steel, zinc=zinc, dark=dark_steel, copper=copper,
                rubber=rubber, fluid=fluid, label=label)


BLOCK = dict(x=0.17, y=0.11, z0=0.020, z1=0.085)   # valve block extents
OUTLET_X = (-0.06, -0.02, 0.02, 0.06)
INLET_X = (-0.04, 0.04)


def _spring(name, centre, radius, height, coils, wire_r, mat, parent):
    pts = []
    steps = int(coils * 14)
    for i in range(steps + 1):
        t = i / steps
        a = 2 * math.pi * coils * t
        pts.append((centre[0] + radius * math.cos(a),
                    centre[1] + radius * math.sin(a),
                    centre[2] - height / 2 + height * t))
    return tube(name, pts, wire_r, mat, parent=parent, resolution=1)


def _solenoid(parent, mats, x, y, hero=False):
    """Vertical solenoid valve: coil + pole piece on top, armature pin,
    return spring, valve seat at the bottom of the bore."""
    g = empty("SolenoidValve", loc=(x, y, 0), parent=parent)
    # valve body sleeve pressed into block
    cyl("ValveBody", 0.0095, 0.052, (0, 0, 0.052), mats["steel"], parent=g,
        vertices=36, bevel=0.0015)
    # coil bobbin + copper windings
    cyl("CoilBobbin", 0.0135, 0.026, (0, 0, 0.068), mats["plastic"], parent=g,
        vertices=36, bevel=0.002)
    for i in range(5):
        torus("CoilWinding", 0.0132, 0.0016, (0, 0, 0.058 + i * 0.005),
              mats["copper"], parent=g)
    cyl("PolePiece", 0.0075, 0.010, (0, 0, 0.084), mats["dark"], parent=g,
        vertices=28)
    # armature + pin down to the seat
    cyl("Armature", 0.0068, 0.014, (0, 0, 0.052), mats["dark"], parent=g,
        vertices=28)
    cyl("ValvePin", 0.0028, 0.020, (0, 0, 0.038), mats["steel"], parent=g,
        vertices=16)
    bpy.ops.mesh.primitive_cone_add(vertices=28, radius1=0.0062, radius2=0.0022,
                                    depth=0.007, location=(0, 0, 0.0285))
    seat = bpy.context.active_object
    seat.name = "ValveSeat"
    seat.data.materials.append(mats["zinc"])
    seat.parent = g
    seat.matrix_parent_inverse = Matrix.Identity(4)
    _spring("ReturnSpring", (0, 0, 0.041), 0.0052, 0.013, 4, 0.0009,
            mats["steel"], g)
    # fluid pocket under seat
    cyl("ValveFluid", 0.0075, 0.006, (0, 0, 0.024), mats["fluid"], parent=g,
        vertices=28)
    return g


def build_hcu(cutaway=False):
    mats = hcu_mats()
    root = empty("HCU")
    zc = (BLOCK["z0"] + BLOCK["z1"]) / 2
    zh = BLOCK["z1"] - BLOCK["z0"]

    # --- valve block -------------------------------------------------------
    block = rounded_box("ValveBlock", (BLOCK["x"], BLOCK["y"], zh),
                        (0, 0, zc), mats["alu"], radius=0.007, parent=root,
                        segments=4)
    # machined top face inset (omitted in cutaway so internals read)
    if not cutaway:
        rounded_box("MachinedTop", (0.158, 0.098, 0.004), (0, 0, BLOCK["z1"] + 0.001),
                    mats["machined"], radius=0.003, parent=root)
    # cast ribs on block sides
    for sx in (() if cutaway else (-1, 1)):
        for rz in (0.035, 0.052, 0.069):
            rounded_box("CastRib", (0.004, 0.092, 0.007),
                        (sx * (BLOCK["x"] / 2 + 0.001), 0, rz), mats["alu"],
                        radius=0.002, parent=root)
    # gallery core plugs on right face
    for py in (-0.032, 0.0, 0.032):
        cyl("CorePlug", 0.0085, 0.005, (BLOCK["x"] / 2 + 0.001, py, 0.045),
            mats["machined"], rot=(0, math.pi / 2, 0), parent=root, vertices=32)
        torus("PlugRing", 0.0062, 0.0012, (BLOCK["x"] / 2 + 0.0035, py, 0.045),
              mats["dark"], rot=(0, math.pi / 2, 0), parent=root)

    # --- ports + flare nuts + steel lines ----------------------------------
    def port(x, y, big=False):
        r = 0.0095 if big else 0.008
        cyl("PortBoss", r + 0.0035, 0.008, (x, y, BLOCK["z1"] + 0.005),
            mats["machined"], parent=root, vertices=32)
        cyl("FlareNut", r, 0.013, (x, y, BLOCK["z1"] + 0.014), mats["zinc"],
            parent=root, vertices=6, bevel=0.001)
        tube("BrakeLine",
             [(x, y, BLOCK["z1"] + 0.018), (x, y, BLOCK["z1"] + 0.055),
              (x * 1.25, y - 0.045, BLOCK["z1"] + 0.085),
              (x * 1.45, y - 0.11, BLOCK["z1"] + 0.10)],
             0.0030, mats["dark"], parent=root)

    for x in INLET_X:
        port(x, -0.035, big=True)
    for x in OUTLET_X:
        port(x, 0.0)

    # --- ECU housing (front face) + connector ------------------------------
    if not cutaway:
        ecu = rounded_box("ECUHousing", (0.152, 0.030, 0.060), (0, 0.070, zc),
                          mats["plastic"], radius=0.008, parent=root, segments=4)
        for i in range(7):  # cooling ribs
            rounded_box("ECURib", (0.006, 0.004, 0.050),
                        (-0.060 + i * 0.020, 0.086, zc), mats["plastic"],
                        radius=0.002, parent=root)
        for bx in (-0.068, 0.068):  # ECU fixing screws
            for bz in (0.030, 0.075):
                cyl("ECUScrew", 0.0038, 0.004, (bx, 0.086, bz), mats["zinc"],
                    rot=(math.pi / 2, 0, 0), parent=root, vertices=6)
        # multi-pin connector on right end of ECU
        rounded_box("Connector", (0.030, 0.034, 0.042), (0.092, 0.070, zc),
                    mats["plastic"], radius=0.005, parent=root)
        rounded_box("ConnectorSeal", (0.006, 0.028, 0.036), (0.109, 0.070, zc),
                    mats["rubber"], radius=0.003, parent=root)
        for i in range(6):
            cyl("ConnectorPin", 0.0016, 0.010,
                (0.107, 0.058 + (i % 3) * 0.012, 0.040 + (i // 3) * 0.024),
                mats["zinc"], rot=(0, math.pi / 2, 0), parent=root, vertices=10)
        # engraved-style label plate on ECU front (generic, no brand)
        rounded_box("LabelPlate", (0.082, 0.0025, 0.024), (-0.018, 0.0895, zc),
                    mats["label"], radius=0.002, parent=root)
        td = bpy.data.curves.new("LabelText", "FONT")
        td.body = "HYDRAULIC UNIT"
        td.font = bpy.data.fonts.load(
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
        td.size = 0.0095
        td.align_x = "CENTER"
        td.align_y = "CENTER"
        td.extrude = 0.0004
        to = bpy.data.objects.new("LabelText", td)
        bpy.context.scene.collection.objects.link(to)
        to.location = (-0.018, 0.0912, zc)
        _m = Matrix.Identity(4)
        _m.col[0].xyz = (-1, 0, 0)
        _m.col[1].xyz = (0, 0, 1)
        _m.col[2].xyz = (0, 1, 0)
        to.rotation_mode = "QUATERNION"
        to.rotation_quaternion = _m.to_quaternion()
        td.materials.append(principled("LabelInk", (0.05, 0.05, 0.055), rough=0.5))
        to.parent = root
        to.matrix_parent_inverse = Matrix.Identity(4)

    # --- pump motor (left side, axis X) ------------------------------------
    motor = empty("PumpMotor", loc=(-BLOCK["x"] / 2, -0.012, zc), parent=root)
    cyl("MotorCan", 0.033, 0.068, (-0.038, 0, 0), mats["dark"],
        rot=(0, math.pi / 2, 0), parent=motor, vertices=48, bevel=0.004)
    cyl("MotorEndCap", 0.028, 0.012, (-0.076, 0, 0), mats["plastic"],
        rot=(0, math.pi / 2, 0), parent=motor, vertices=40, bevel=0.003)
    torus("MotorSeam", 0.033, 0.0022, (-0.068, 0, 0), mats["steel"],
          rot=(0, math.pi / 2, 0), parent=motor)
    for i in range(4):  # through bolts
        a = math.pi / 4 + i * math.pi / 2
        cyl("MotorBolt", 0.0032, 0.075,
            (-0.040, 0.026 * math.cos(a), 0.026 * math.sin(a)), mats["zinc"],
            rot=(0, math.pi / 2, 0), parent=motor, vertices=6)
    tube("MotorCable", [(-0.082, 0, 0.012), (-0.105, 0.01, 0.045),
                        (-0.10, 0.05, 0.085), (-0.07, 0.09, 0.10)],
         0.0042, mats["rubber"], parent=motor)

    # --- mounting bracket + rubber isolators -------------------------------
    rounded_box("BracketPlate", (0.19, 0.125, 0.007), (0, 0, 0.0145),
                principled("BracketSteel", (0.09, 0.09, 0.095), metallic=0.65,
                           rough=0.62), radius=0.004, parent=root)
    for bx, by in ((-0.082, -0.052), (0.082, -0.052), (0.0, 0.058)):
        cyl("Isolator", 0.015, 0.016, (bx, by, 0.007), mats["rubber"],
            parent=root, vertices=32, bevel=0.003)
        cyl("IsolatorWasher", 0.011, 0.003, (bx, by, 0.0165), mats["zinc"],
            parent=root, vertices=28)
        cyl("MountBolt", 0.0042, 0.020, (bx, by, 0.008), mats["steel"],
            parent=root, vertices=6)

    hero = None
    if cutaway:
        # internals first (they sit at y <= 0), then section the block
        for x in OUTLET_X:      # outlet (pressure-hold) valves, sectioned row
            s = _solenoid(root, mats, x, -0.004)
            if x == 0.02:
                hero = s
        for x in OUTLET_X:      # inlet valves, rear row
            _solenoid(root, mats, x, -0.036)
        # galleries: inlet rail, outlet rail, return rail (amber fluid)
        tube("InletGallery", [(-0.04, -0.035, 0.080), (-0.04, -0.035, 0.030),
                              (0.04, -0.035, 0.030), (0.04, -0.035, 0.080)],
             0.0042, mats["fluid"], parent=root)
        tube("OutletGallery", [(-0.06, -0.004, 0.024), (0.06, -0.004, 0.024)],
             0.0042, mats["fluid"], parent=root)
        tube("ReturnGallery", [(-0.06, -0.020, 0.028), (0.06, -0.020, 0.028)],
             0.0036, mats["fluid"], parent=root)
        for x in OUTLET_X:      # valve-to-gallery drillings
            tube("Drilling", [(x, -0.036, 0.026), (x, -0.020, 0.028),
                              (x, -0.004, 0.024)],
                 0.0030, mats["fluid"], parent=root)
        # low-pressure accumulators (both ends): chamber, piston, spring
        for ax in (-0.073, 0.073):
            cyl("AccumulatorBore", 0.0135, 0.048, (ax, -0.020, 0.052),
                mats["machined"], parent=root, vertices=36)
            cyl("AccumulatorFluid", 0.0115, 0.020, (ax, -0.020, 0.066),
                mats["fluid"], parent=root, vertices=32)
            cyl("AccumulatorPiston", 0.0115, 0.007, (ax, -0.020, 0.0525),
                mats["dark"], parent=root, vertices=32)
            _spring("AccumulatorSpring", (ax, -0.020, 0.038), 0.0085, 0.020,
                    5, 0.0013, mats["steel"], root)
            tube("AccumulatorFeed", [(ax, -0.020, 0.028),
                                     (math.copysign(0.06, ax), -0.020, 0.028)],
                 0.0032, mats["fluid"], parent=root)
        # twin pump pistons + eccentric cam on motor shaft line
        cyl("PumpBore", 0.011, 0.105, (0, -0.020, 0.036), mats["machined"],
            rot=(0, math.pi / 2, 0), parent=root, vertices=32)
        for px in (-0.038, 0.038):
            cyl("PumpPiston", 0.0095, 0.020, (px, -0.020, 0.036), mats["steel"],
                rot=(0, math.pi / 2, 0), parent=root, vertices=28)
            # pump return spring as helix along X
            pts = []
            cx = px + math.copysign(0.017, px)
            for i in range(57):
                t = i / 56
                a = 2 * math.pi * 4 * t
                pts.append((cx - 0.006 + 0.012 * t,
                            -0.020 + 0.007 * math.cos(a),
                            0.036 + 0.007 * math.sin(a)))
            tube("PumpSpring", pts, 0.0011, mats["steel"], parent=root,
                 resolution=1)
        cyl("EccentricCam", 0.0145, 0.016, (-0.004, -0.020, 0.040), mats["dark"],
            rot=(math.pi / 2, 0, 0), parent=root, vertices=36)
        cyl("MotorShaft", 0.0045, 0.075, (-0.045, -0.020, 0.036), mats["steel"],
            rot=(0, math.pi / 2, 0), parent=root, vertices=20)
        # section: remove block front half (y > 0)
        cutter = rounded_box("cutter", (0.5, 0.25, 0.5), (0, 0.125, zc),
                             mats["section"], radius=0.001, parent=root)
        mw = block.matrix_world.copy()
        block.parent = None
        block.matrix_world = mw
        cmw = cutter.matrix_world.copy()
        cutter.parent = None
        cutter.matrix_world = cmw
        boolean_cut(block, cutter)
        block.parent = root
        block.matrix_parent_inverse = Matrix.Identity(4)
    return root, hero, mats
