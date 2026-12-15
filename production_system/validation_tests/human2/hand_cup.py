"""Test: hand-object interaction — character grips and lifts a cup.
FK arm pose + finger curl (local X positive = curl, measured), cup bone-parented
to wrist after grip alignment. Numeric check: finger segment distance to cup axis.
Usage: blender -b ../human/character.blend --python hand_cup.py -- [preview|final|anim]
"""
import bpy, sys, os, math, time
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import studio
mode = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "preview"
HERE = os.path.dirname(os.path.abspath(__file__))
t0 = time.time()

rig = bpy.data.objects["Human.rig"]
studio.tint("Human", (0.86, 0.75, 0.68))
studio.tint("Human.short01", (0.16, 0.13, 0.12))
studio.tint("Human.eyebrow001", (0.25, 0.20, 0.18))
studio.arms_down(rig)

bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode='POSE')
def set_rot(bone, euler_deg):
    pb = rig.pose.bones[bone]
    pb.rotation_mode = 'XYZ'
    pb.rotation_euler = [math.radians(d) for d in euler_deg]
def add_rot(bone, axis, deg):
    pb = rig.pose.bones[bone]
    pb.rotation_mode = 'XYZ'
    e = list(pb.rotation_euler); e[axis] += math.radians(deg)
    pb.rotation_euler = e

# grip pose: right forearm raised forward, elbow bent, wrist neutral-ish
add_rot("upperarm01.R", 0, 38)    # swing arm forward
add_rot("lowerarm01.R", 0, 52)    # elbow bend brings hand up/in
add_rot("wrist.R", 0, -18)
bpy.context.view_layer.update()

def bone_pos(bone, tail=False):
    pb = rig.pose.bones[bone]
    bpy.context.view_layer.update()
    return rig.matrix_world @ (pb.tail if tail else pb.head)

# palm center from finger bases; finger direction from wrist to middle base
bases = [bone_pos(f"finger{i}-1.R") for i in range(2, 6)]
palm = sum(bases, Vector()) / 4
wrist = bone_pos("wrist.R")
finger_dir = (bone_pos("finger3-1.R") - wrist).normalized()
thumb_base = bone_pos("finger1-1.R")
# palm normal: perpendicular, pointing away from palm interior (toward thumb side sign check)
side = (thumb_base - palm).normalized()
normal = finger_dir.cross(side).normalized()
print("PALM", tuple(round(v,3) for v in palm), "FDIR", tuple(round(v,3) for v in finger_dir),
      "NORMAL", tuple(round(v,3) for v in normal))

CUP_R, CUP_H = 0.034, 0.095
# cup center: slightly beyond palm along finger dir, offset toward palm interior (-normal)
interior = -normal  # palm faces +X (measured curl direction)
cup_center = palm + finger_dir * 0.012 + interior * 0.032
cup_axis = Vector((0, 0, 1))  # keep cup upright

def finger_min_dist():
    """Min distance from finger segment endpoints (excl. thumb) to cup axis line."""
    dmin = 1e9
    for i in range(2, 6):
        for seg in range(1, 4):
            for tail in ((True,) if seg == 1 else (False, True)):
                p = bone_pos(f"finger{i}-{seg}.R", tail)
                rel = p - cup_center
                perp = rel - cup_axis * rel.dot(cup_axis)
                dmin = min(dmin, perp.length)
    return dmin

# curl fingers, iterate scale so fingers wrap cup surface (r + finger half-thickness)
BASE_CURL = [48, 88, 58]
best = None
for scale in [0.7, 0.8, 0.9, 1.0, 1.1, 1.2]:
    for i in range(2, 6):
        for seg in range(1, 4):
            set_rot(f"finger{i}-{seg}.R", (BASE_CURL[seg-1] * scale, 0, 0))
    d = finger_min_dist()
    print(f"CURL scale {scale} min_dist {d:.4f} target {CUP_R + 0.007:.4f}")
    if best is None or abs(d - (CUP_R + 0.007)) < abs(best[1] - (CUP_R + 0.007)):
        best = (scale, d)
scale = best[0]
for i in range(2, 6):
    for seg in range(1, 4):
        set_rot(f"finger{i}-{seg}.R", (BASE_CURL[seg-1] * scale, 0, 0))
# thumb wraps other side
set_rot("finger1-1.R", (30, 0, -18))
set_rot("finger1-2.R", (38, 0, 0))
set_rot("finger1-3.R", (25, 0, 0))
bpy.context.view_layer.update()
print("FINAL CURL scale", scale, "min_dist", round(finger_min_dist(), 4), "cup_r", CUP_R)
for i in range(1, 6):
    t = bone_pos(f"finger{i}-3.R", tail=True)
    rel = t - cup_center
    perp = rel - cup_axis * rel.dot(cup_axis)
    print(f"TIP finger{i} dist_to_axis {perp.length:.4f} z_rel {rel.z:.3f}")
bpy.ops.object.mode_set(mode='OBJECT')

# cup mesh: tapered cylinder + coffee disc + handle torus segment
bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=CUP_R*0.82, radius2=CUP_R,
                                depth=CUP_H, location=cup_center)
cup = bpy.context.object; cup.name = "Cup"
cup.data.materials.append(studio.mat("CupMat", (0.28, 0.03, 0.02), 0.35))
bpy.ops.mesh.primitive_circle_add(vertices=48, radius=CUP_R*0.92, fill_type='NGON',
                                  location=cup_center + Vector((0, 0, CUP_H/2 - 0.008)))
coffee = bpy.context.object; coffee.name = "Coffee"
coffee.data.materials.append(studio.mat("CoffeeMat", (0.10, 0.05, 0.02), 0.15))
coffee.parent = cup
# bone-parent cup to wrist so it follows the hand in animation
cup.parent = rig
cup.parent_type = 'BONE'
cup.parent_bone = "wrist.R"
cup.matrix_parent_inverse = (rig.matrix_world @ rig.pose.bones["wrist.R"].matrix).inverted()

studio.studio()
studio.camera((-0.85, -1.05, 1.22), (-0.08, -0.22, 1.06), lens=58)

if mode == "anim":
    scene = studio.render_setup(432, 768, 4)
    scene.frame_start, scene.frame_end = 1, 36
    scene.render.fps = 24
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='POSE')
    # keyframe grip pose at f36, lowered/open at f1
    grip = {b: list(rig.pose.bones[b].rotation_euler) for b in
            ["upperarm01.R", "lowerarm01.R", "wrist.R"] +
            [f"finger{i}-{s}.R" for i in range(1, 6) for s in range(1, 4)]}
    for b, e in grip.items():
        rig.pose.bones[b].rotation_euler = e
        rig.pose.bones[b].keyframe_insert("rotation_euler", frame=36)
        rig.pose.bones[b].keyframe_insert("rotation_euler", frame=24)
    # start: arm lower, fingers open (cup still in hand, held loosely at waist)
    add_rot("upperarm01.R", 0, -26)
    add_rot("lowerarm01.R", 0, -30)
    for i in range(1, 6):
        for s in range(1, 4):
            pb = rig.pose.bones[f"finger{i}-{s}.R"]
            pb.rotation_euler = [v * 0.35 for v in pb.rotation_euler]
    for b in grip:
        rig.pose.bones[b].keyframe_insert("rotation_euler", frame=1)
        rig.pose.bones[b].keyframe_insert("rotation_euler", frame=8)
    bpy.ops.object.mode_set(mode='OBJECT')
    outdir = os.path.join(HERE, "hand_frames"); os.makedirs(outdir, exist_ok=True)
    scene.render.filepath = os.path.join(outdir, "f_")
    scene.render.image_settings.file_format = 'PNG'
    bpy.ops.render.render(animation=True)
    print("HAND ANIM DONE %.1fs" % (time.time() - t0))
else:
    if mode == "preview":
        scene = studio.render_setup(540, 960, 12)
        out = os.path.join(HERE, "hand_cup_preview.png")
    else:
        scene = studio.render_setup(1080, 1920, 24)
        out = os.path.join(HERE, "hand_cup.png")
    scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print("RENDERED", out, "%.1fs" % (time.time() - t0))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "character_hand.blend"))
