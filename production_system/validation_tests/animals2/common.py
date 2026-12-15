"""Shared helpers for animals2 validation renders."""
import bpy, math, os
from mathutils import Vector

BASE = os.path.expanduser('~/workspace/3d_animation/production_system_v6/animals2')
HDRI = os.path.expanduser('~/workspace/tools/assets-test/sunny_country_road_2k.exr')

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def setup_render(res=(540, 960), spp=8, fps=24):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = spp
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    sc.cycles.max_bounces = 4
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 2
    sc.cycles.transparent_max_bounces = 2
    sc.cycles.use_fast_gi = True
    sc.render.use_persistent_data = True
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.fps = fps
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    return sc

def world_hdri(strength=0.7, sky=(0.45, 0.62, 0.85)):
    w = bpy.data.worlds.new('W'); bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld')
    bg = nt.nodes.new('ShaderNodeBackground')
    bg.inputs['Strength'].default_value = strength
    if os.path.exists(HDRI):
        env = nt.nodes.new('ShaderNodeTexEnvironment')
        env.image = bpy.data.images.load(HDRI)
        nt.links.new(env.outputs['Color'], bg.inputs['Color'])
    else:
        bg.inputs['Color'].default_value = (*sky, 1)
    nt.links.new(bg.outputs[0], out.inputs[0])

def sun(energy=3.0, rot=(math.radians(50), math.radians(10), math.radians(-35))):
    ld = bpy.data.lights.new('Sun', 'SUN'); ld.energy = energy; ld.angle = 0.08
    o = bpy.data.objects.new('Sun', ld); bpy.context.collection.objects.link(o)
    o.rotation_euler = rot
    return o

def ground(mat_color=(0.16, 0.26, 0.10), z=0.0, size=60):
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, z))
    g = bpy.context.object; g.name = 'Ground'
    m = bpy.data.materials.new('GroundMat'); m.use_nodes = True
    bsdf = m.node_tree.nodes['Principled BSDF']
    bsdf.inputs['Base Color'].default_value = (*mat_color, 1)
    bsdf.inputs['Roughness'].default_value = 0.95
    # noise variation
    nt = m.node_tree
    tex = nt.nodes.new('ShaderNodeTexNoise'); tex.inputs['Scale'].default_value = 6
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (*[c*0.7 for c in mat_color], 1)
    ramp.color_ramp.elements[1].color = (*[min(1, c*1.35) for c in mat_color], 1)
    nt.links.new(tex.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
    g.data.materials.append(m)
    return g

def camera(loc, target, lens=50):
    cd = bpy.data.cameras.new('Cam'); cd.lens = lens
    o = bpy.data.objects.new('Cam', cd); bpy.context.collection.objects.link(o)
    o.location = loc
    d = Vector(target) - Vector(loc)
    o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.camera = o
    return o

def import_glb(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    # remove stray icosphere helpers some exporters add
    for o in list(new):
        if o.name.startswith('Icosphere'):
            bpy.data.objects.remove(o, do_unlink=True); new.remove(o)
    return new

def bbox(objs):
    mn = Vector((1e9,)*3); mx = Vector((-1e9,)*3)
    dg = bpy.context.evaluated_depsgraph_get()
    for o in objs:
        if o.type != 'MESH': continue
        ev = o.evaluated_get(dg)
        for c in ev.bound_box:
            w = ev.matrix_world @ Vector(c)
            mn = Vector(map(min, mn, w)); mx = Vector(map(max, mx, w))
    return mn, mx

def set_action(arm, name):
    act = bpy.data.actions.get(name)
    if not act:
        print('ACTION NOT FOUND', name, [a.name for a in bpy.data.actions]); return None
    if not arm.animation_data: arm.animation_data_create()
    arm.animation_data.action = act
    # Blender 4.4+ slotted actions: ensure slot assigned
    try:
        if act.slots and arm.animation_data.action_slot is None:
            arm.animation_data.action_slot = act.slots[0]
    except Exception as e:
        print('slot', e)
    return act

def render_still(path, frame=1):
    sc = bpy.context.scene
    sc.frame_set(frame)
    sc.render.filepath = path
    sc.render.image_settings.file_format = 'PNG'
    bpy.ops.render.render(write_still=True)
    print('RENDERED', path)

def render_seq(dirpath, start, end):
    os.makedirs(dirpath, exist_ok=True)
    sc = bpy.context.scene
    sc.render.image_settings.file_format = 'PNG'
    for f in range(start, end+1):
        sc.frame_set(f)
        sc.render.filepath = os.path.join(dirpath, f'frame_{f:04d}.png')
        bpy.ops.render.render(write_still=True)
        print('FRAME', f, flush=True)
