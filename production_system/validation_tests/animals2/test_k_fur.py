"""Fur improvement test on Labrador: shell texturing vs smooth coat.
Two dogs side by side (left smooth, right 16 shells), one 1080x1920 still,
plus timed 540x960 renders of each alone to measure shell cost."""
import bpy, math, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

DOG = os.path.expanduser('~/workspace/3d_animation/production_system_v6/animals/assets/afk_dog.glb')
NSHELL = 16
SHELL_LEN = 0.018  # metres of fur

def load_dog(x_off):
    objs = import_glb(DOG)
    arm = [o for o in objs if o.type == 'ARMATURE'][0]
    for o in objs:
        if o.parent is None:
            o.scale = (0.26, 0.26, 0.26)
    bpy.context.view_layer.update()
    mn, mx = bbox(objs)
    for o in objs:
        if o.parent is None:
            o.location.x += x_off - (mn.x + mx.x) / 2
            o.location.y -= (mn.y + mx.y) / 2
            o.location.z -= mn.z
    set_action(arm, 'Idle')
    bpy.context.scene.frame_set(10)
    bpy.context.view_layer.update()
    return objs, arm

def shell_material(t):
    """t 0..1 shell height fraction. Alpha strands from high-freq noise threshold."""
    m = bpy.data.materials.new(f'Shell{t:.2f}'); m.use_nodes = True
    nt = m.node_tree; bsdf = nt.nodes['Principled BSDF']
    bsdf.inputs['Roughness'].default_value = 0.9
    # golden labrador coat, darker at roots, lighter tips
    root = (0.45, 0.32, 0.16); tip = (0.72, 0.55, 0.33)
    col = tuple(root[i] + (tip[i] - root[i]) * t for i in range(3))
    bsdf.inputs['Base Color'].default_value = (*col, 1)
    coord = nt.nodes.new('ShaderNodeTexCoord')
    noise = nt.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 900.0
    noise.inputs['Detail'].default_value = 0.0
    noise.inputs['Roughness'].default_value = 1.0
    gt = nt.nodes.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'
    gt.inputs[1].default_value = t * 0.92
    nt.links.new(coord.outputs['Object'], noise.inputs['Vector'])
    nt.links.new(noise.outputs['Fac'], gt.inputs[0])
    # Cycles: mix Principled with Transparent by strand mask (alpha alone goes
    # black when shells stack beyond transparent bounce limit)
    transp = nt.nodes.new('ShaderNodeBsdfTransparent')
    mixsh = nt.nodes.new('ShaderNodeMixShader')
    out = nt.nodes['Material Output']
    nt.links.new(gt.outputs[0], mixsh.inputs['Fac'])
    nt.links.new(transp.outputs[0], mixsh.inputs[1])
    nt.links.new(bsdf.outputs[0], mixsh.inputs[2])
    nt.links.new(mixsh.outputs[0], out.inputs['Surface'])
    return m

def add_shells(objs):
    meshes = [o for o in objs if o.type == 'MESH']
    made = []
    for src in meshes:
        for i in range(1, NSHELL + 1):
            t = i / NSHELL
            sh = src.copy(); sh.data = src.data  # share mesh+weights
            bpy.context.collection.objects.link(sh)
            sh.name = f'{src.name}_shell{i}'
            # displace along normals (object space; dog scaled 0.26 so compensate)
            mod = sh.modifiers.new('ShellOff', 'DISPLACE')
            mod.direction = 'NORMAL'
            mod.strength = SHELL_LEN * t / 0.26
            mod.mid_level = 0.0
            # ensure displace runs after armature
            bpy.context.view_layer.objects.active = sh
            bpy.ops.object.modifier_move_to_index(modifier=mod.name, index=len(sh.modifiers) - 1)
            sh.data = src.data.copy()
            sh.data.materials.clear()
            sh.data.materials.append(shell_material(t))
            made.append(sh)
    return made

# --- timed cost test: smooth alone ---
t0 = time.time()
reset(); setup_render((540, 960), spp=16); bpy.context.scene.cycles.transparent_max_bounces = 32
world_hdri(0.85); sun(2.8); ground()
objs, arm = load_dog(0)
camera((-1.15, -1.9, 0.62), (0, 0, 0.36), lens=55)
render_still(os.path.join(BASE, 'renders/fur_smooth_540.png'), frame=10)
t_smooth = time.time() - t0
print('TIME_SMOOTH_540', t_smooth, flush=True)

# --- timed cost test: shell alone ---
t0 = time.time()
shells = add_shells(objs)
print('SHELLS', len(shells), flush=True)
render_still(os.path.join(BASE, 'renders/fur_shell_540.png'), frame=10)
t_shell = time.time() - t0
print('TIME_SHELL_540', t_shell, flush=True)

# --- comparison still 1080x1920: smooth left, shell right ---
t0 = time.time()
reset(); setup_render((1080, 1920), spp=24); bpy.context.scene.cycles.transparent_max_bounces = 32
world_hdri(0.85); sun(2.8); ground()
objs_l, _ = load_dog(-0.62)
objs_r, _ = load_dog(0.62)
add_shells(objs_r)
camera((0, -4.8, 1.15), (0, 0, 0.35), lens=50)
render_still(os.path.join(BASE, 'renders/test_k_fur_compare.png'), frame=10)
print('TIME_COMPARE_1080', time.time() - t0, flush=True)
print('COST_RATIO', t_shell / max(t_smooth, 0.01))
