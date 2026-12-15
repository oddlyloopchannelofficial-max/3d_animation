"""Shared studio setup for human2 validation renders (from render_test_a.py)."""
import bpy, math
from mathutils import Vector

def tint(obj_name, rgb):
    o = bpy.data.objects.get(obj_name)
    if not o: return
    seen = set()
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

def mat(name, color, rough=0.9):
    m = bpy.data.materials.new(name); m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = rough
    return m

def studio(back_y=3.2):
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0))
    floor = bpy.context.object; floor.name = "Floor"
    floor.data.materials.append(mat("FloorMat", (0.16, 0.20, 0.28), 0.85))
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, back_y, 5))
    wall = bpy.context.object; wall.name = "Wall"
    wall.rotation_euler = (math.radians(90), 0, 0)
    wall.data.materials.append(mat("WallMat", (0.10, 0.16, 0.28), 0.95))
    world = bpy.data.worlds["World"]; world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.12, 0.18, 0.30, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.22
    def area(name, loc, energy, size, color=(1, 1, 1), target=(0, 0, 1.0)):
        ld = bpy.data.lights.new(name, 'AREA'); ld.energy = energy; ld.shape = 'RECTANGLE'
        ld.size = size; ld.size_y = size * 1.6; ld.color = color
        o = bpy.data.objects.new(name, ld); bpy.context.collection.objects.link(o)
        o.location = loc
        d = Vector(target) - Vector(loc)
        o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
        return o
    area("Key", (2.6, -3.2, 3.0), 650, 2.0, (1.0, 0.96, 0.90))
    area("Fill", (-2.8, -2.6, 1.8), 130, 2.4, (0.85, 0.90, 1.0))
    area("Rim", (0.6, 2.6, 3.4), 800, 1.6, (0.9, 0.95, 1.0))

def camera(loc, target, lens=55):
    cam_data = bpy.data.cameras.new("Cam"); cam_data.lens = lens
    cam = bpy.data.objects.new("Cam", cam_data); bpy.context.collection.objects.link(cam)
    cam.location = loc
    d = Vector(target) - Vector(loc)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.camera = cam
    return cam

def render_setup(res_x, res_y, samples):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.use_denoising = True
    scene.cycles.samples = samples
    scene.cycles.tile_size = 256
    scene.view_settings.view_transform = 'AgX'
    scene.render.resolution_x, scene.render.resolution_y = res_x, res_y
    for o in bpy.data.objects:
        if o.type == 'MESH':
            for m in o.modifiers:
                if m.type == 'SUBSURF':
                    m.render_levels = 1
    return scene

def arms_down(rig):
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='POSE')
    def rot(bone, axis, deg):
        pb = rig.pose.bones.get(bone)
        if pb:
            pb.rotation_mode = 'XYZ'
            e = list(pb.rotation_euler); e[axis] += math.radians(deg)
            pb.rotation_euler = e
    rot("upperarm01.L", 2, -36); rot("upperarm01.R", 2, 36)
    rot("lowerarm01.L", 2, -6); rot("lowerarm01.R", 2, 6)
    bpy.ops.object.mode_set(mode='OBJECT')
