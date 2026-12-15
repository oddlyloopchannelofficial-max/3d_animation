"""Test B: procedural FK walk cycle on MPFB default rig, treadmill style.
48 frames @24fps (2 cycles of 24f), 540x960 preview, Cycles 8spp+denoise.
Measures stance-foot backward velocity variance (foot-slide proxy).
Usage: blender -b character.blend --python animate_walk.py
"""
import bpy, math, os, json
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
FPS, CYCLE, FRAMES = 24, 24, 24
rig = bpy.data.objects["Human.rig"]
scene = bpy.context.scene
scene.frame_start, scene.frame_end = 1, FRAMES
scene.render.fps = FPS

# hide interior bits, lower subdiv for preview speed
for name in ["Human.teeth_base", "Human.tongue01", "Human.eyelashes01"]:
    if name in bpy.data.objects:
        bpy.data.objects[name].hide_render = True
for o in bpy.data.objects:
    if o.type == 'MESH':
        for m in o.modifiers:
            if m.type == 'SUBSURF':
                m.render_levels = 1

bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode='POSE')
for pb in rig.pose.bones:
    pb.rotation_mode = 'XYZ'

def set_rot(bone, x=0.0, y=0.0, z=0.0):
    pb = rig.pose.bones.get(bone)
    if pb:
        pb.rotation_euler = (math.radians(x), math.radians(y), math.radians(z))
        pb.keyframe_insert("rotation_euler")

root = rig.pose.bones["root"]
for f in range(1, FRAMES + 1):
    scene.frame_set(f)
    p = 2 * math.pi * (f - 1) / CYCLE
    s, c = math.sin(p), math.cos(p)
    # legs: hip swing about local X (character faces -Y)
    set_rot("upperleg01.L", x=-27 * s)
    set_rot("upperleg01.R", x=27 * s)
    # knees bend during swing-through (leg moving forward), slight stance bend
    knee_l = (8 + 42 * max(0.0, math.sin(p - 2.2)) ** 1.5)
    knee_r = (8 + 42 * max(0.0, math.sin(p + math.pi - 2.2)) ** 1.5)
    set_rot("lowerleg01.L", x=knee_l)
    set_rot("lowerleg01.R", x=knee_r)
    # ankles: keep foot roughly flat, toe-off push
    set_rot("foot.L", x=-(-27 * s + knee_l) * 0.7 + 12 * max(0.0, math.sin(p + 2.6)))
    set_rot("foot.R", x=-(27 * s + knee_r) * 0.7 + 12 * max(0.0, math.sin(p + math.pi + 2.6)))
    # arms: base arms-down (Z) + counter-swing (X), elbow bend
    set_rot("upperarm01.L", x=-17 * s, z=-36)
    set_rot("upperarm01.R", x=17 * s, z=36)
    set_rot("lowerarm01.L", x=14 + 6 * s, z=-6)
    set_rot("lowerarm01.R", x=14 - 6 * s, z=6)
    # pelvis bob + roll, spine counter-yaw, head stabilise
    root.location = (0.012 * s, 0, -0.018 + 0.016 * abs(c))
    root.keyframe_insert("location")
    set_rot("spine05", z=4.5 * s, y=5 * s)
    set_rot("spine03", y=-7 * s)
    set_rot("spine01", y=-5 * s)
    set_rot("neck01", y=4 * s)
    set_rot("head", y=3 * s)

bpy.ops.object.mode_set(mode='OBJECT')

# --- foot-slide measurement: stance foot should move backward (-Y->+Y? facing -Y,
# treadmill stance foot travels +Y) at near-constant speed while on ground
dg = bpy.context.evaluated_depsgraph_get()
samples = {"L": [], "R": []}
for f in range(1, FRAMES + 1):
    scene.frame_set(f)
    dg.update()
    for side in "LR":
        pb = rig.pose.bones[f"foot.{side}"]
        w = rig.matrix_world @ pb.matrix.translation
        samples[side].append((f, round(w.y, 4), round(w.z, 4)))
json.dump(samples, open(os.path.join(HERE, "walk_foot_samples.json"), "w"), indent=1)
for side in "LR":
    pts = samples[side]
    stance = [(pts[i+1][1]-pts[i][1]) for i in range(len(pts)-1)
              if pts[i][2] < 0.09 and pts[i+1][2] < 0.09]
    if stance:
        mean = sum(stance)/len(stance)
        var = sum((v-mean)**2 for v in stance)/len(stance)
        print(f"FOOT {side} stance frames={len(stance)} mean dy/frame={mean:.4f} "
              f"speed={abs(mean)*FPS:.2f} m/s std={math.sqrt(var):.4f}")

# --- studio (same as Test A) + camera side 3/4
def mat(name, color, rough=0.9):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    return m
bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0))
bpy.context.object.data.materials.append(mat("FloorMat", (0.16, 0.20, 0.28), 0.85))
bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 3.2, 5))
wall = bpy.context.object; wall.rotation_euler = (math.radians(90), 0, 0)
wall.data.materials.append(mat("WallMat", (0.10, 0.16, 0.28), 0.95))
world = bpy.data.worlds["World"]; world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.12, 0.18, 0.30, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.35

def area(name, loc, energy, size, color=(1, 1, 1)):
    ld = bpy.data.lights.new(name, 'AREA'); ld.energy = energy
    ld.shape = 'RECTANGLE'; ld.size = size; ld.size_y = size * 1.6; ld.color = color
    o = bpy.data.objects.new(name, ld); bpy.context.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector((0, 0, 1.0)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
area("Key", (2.6, -3.2, 3.0), 650, 2.0, (1.0, 0.96, 0.90))
area("Fill", (-2.8, -2.6, 1.8), 200, 2.4, (0.85, 0.90, 1.0))
area("Rim", (0.6, 2.6, 3.4), 800, 1.6, (0.9, 0.95, 1.0))

cam_data = bpy.data.cameras.new("Cam"); cam_data.lens = 50
cam = bpy.data.objects.new("Cam", cam_data); bpy.context.collection.objects.link(cam)
cam.location = (2.5, -3.1, 1.2)
cam.rotation_euler = (Vector((0, 0, 0.85)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
scene.camera = cam

scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 8
scene.cycles.use_denoising = True
scene.view_settings.view_transform = 'AgX'
scene.render.resolution_x, scene.render.resolution_y = 540, 960
scene.render.image_settings.file_format = 'PNG'
scene.render.filepath = os.path.join(HERE, "walk_frames/frame_")
os.makedirs(os.path.join(HERE, "walk_frames"), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "character_walk.blend"))
bpy.ops.render.render(animation=True)
print("WALK RENDERED")
