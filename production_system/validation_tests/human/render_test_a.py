"""Test A: studio full-body render of MPFB character.
Usage: blender -b character.blend --python render_test_a.py -- [preview|final]
"""
import bpy, sys, math, os
from mathutils import Vector

mode = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "preview"
HERE = os.path.dirname(os.path.abspath(__file__))

rig = bpy.data.objects["Human.rig"]
# relaxed standing pose: arms down from A-pose, slight elbow bend, head straight
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode='POSE')
def rot(bone, axis, deg):
    pb = rig.pose.bones.get(bone)
    if pb:
        pb.rotation_mode = 'XYZ'
        e = list(pb.rotation_euler)
        e[axis] += math.radians(deg)
        pb.rotation_euler = e
# MPFB default rig: upperarm bones point outward-down in A-pose.
# Rotate around local Z to bring arms toward body (signs tuned by preview).
rot("upperarm01.L", 2, -36)
rot("upperarm01.R", 2, 36)
rot("lowerarm01.L", 2, -6)
rot("lowerarm01.R", 2, 6)
bpy.ops.object.mode_set(mode='OBJECT')


# deepen skin + hair tones (texture multiply, render-session only)
def tint(obj_name, rgb):
    o = bpy.data.objects.get(obj_name)
    if not o: return
    seen=set()
    for slot in o.material_slots:
        m = slot.material
        if not m or not m.use_nodes: continue
        for n in m.node_tree.nodes:
            if n.type == 'TEX_IMAGE' and n.image and 'diffuse' in n.image.name.lower() and n.image.name not in seen:
                seen.add(n.image.name)
                img = n.image
                px = list(img.pixels)
                for i in range(0, len(px), 4):
                    px[i] *= rgb[0]; px[i+1] *= rgb[1]; px[i+2] *= rgb[2]
                img.pixels = px
                print("TINTED", obj_name, img.name)
tint("Human", (0.86, 0.75, 0.68))
tint("Human.short01", (0.16, 0.13, 0.12))
tint("Human.eyebrow001", (0.25, 0.20, 0.18))

# --- studio backdrop: floor + curved cyclorama wall
def mat(name, color, rough=0.9):
    m = bpy.data.materials.new(name); m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = rough
    return m

bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0))
floor = bpy.context.object; floor.name = "Floor"
floor.data.materials.append(mat("FloorMat", (0.16, 0.20, 0.28), 0.85))

bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 3.2, 5))
wall = bpy.context.object; wall.name = "Wall"
wall.rotation_euler = (math.radians(90), 0, 0)
wall.data.materials.append(mat("WallMat", (0.10, 0.16, 0.28), 0.95))

# world: soft blue-grey
world = bpy.data.worlds["World"]; world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.12, 0.18, 0.30, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.22

def area(name, loc, energy, size, color=(1, 1, 1)):
    ld = bpy.data.lights.new(name, 'AREA'); ld.energy = energy; ld.shape = 'RECTANGLE'
    ld.size = size; ld.size_y = size * 1.6; ld.color = color
    o = bpy.data.objects.new(name, ld); bpy.context.collection.objects.link(o)
    o.location = loc
    # point at character chest
    d = Vector((0, 0, 1.0)) - Vector(loc)
    o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return o

area("Key", (2.6, -3.2, 3.0), 650, 2.0, (1.0, 0.96, 0.90))
area("Fill", (-2.8, -2.6, 1.8), 130, 2.4, (0.85, 0.90, 1.0))
area("Rim", (0.6, 2.6, 3.4), 800, 1.6, (0.9, 0.95, 1.0))

# camera: full body 3/4, vertical
cam_data = bpy.data.cameras.new("Cam"); cam_data.lens = 55
cam = bpy.data.objects.new("Cam", cam_data); bpy.context.collection.objects.link(cam)
cam.location = (1.0, -3.1, 1.18)
d = Vector((0, 0, 0.88)) - cam.location
cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
bpy.context.scene.camera = cam

scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.use_denoising = True
scene.view_settings.view_transform = 'AgX'
if mode == "preview":
    scene.render.resolution_x, scene.render.resolution_y = 540, 960
    scene.cycles.samples = 16
    out = os.path.join(HERE, "test_a_preview.png")
else:
    scene.render.resolution_x, scene.render.resolution_y = 1080, 1920
    scene.cycles.samples = 32
    # OOM guard (6GB cell): subdiv render level 1, small tiles
    for o in bpy.data.objects:
        if o.type == 'MESH':
            for m in o.modifiers:
                if m.type == 'SUBSURF':
                    m.render_levels = 1
    scene.cycles.tile_size = 256
    out = os.path.join(HERE, "test_a_human_studio.png")
scene.render.filepath = out
bpy.ops.render.render(write_still=True)
print("RENDERED", out)
