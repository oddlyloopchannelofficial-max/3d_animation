"""Procedural snake: tapered tube along animated S-curve spine (lateral undulation).
Body built as skinned tube mesh; spine vertices displaced per frame via shape keys
computed from travelling sine wave, keyframed. Scales via procedural bump."""
import bpy, math, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from mathutils import Vector

t0 = time.time()
reset(); setup_render((540, 960), spp=4)
world_hdri(0.8); sun(3.0)
ground(mat_color=(0.11, 0.09, 0.05), z=0.0)  # sandy

NSEG, NRING = 90, 14
LENGTH = 2.4

def spine(t, phase):
    """t 0..1 head->tail. Returns center point; amplitude grows toward tail."""
    x = (t - 0.5) * LENGTH
    amp = 0.10 + 0.22 * t
    y = amp * math.sin(2 * math.pi * (1.6 * t) - phase)
    # head raised slightly, body on ground
    z = 0.09 + 0.16 * max(0.0, 1 - t * 4) ** 2
    return Vector((x, y, z))

def radius(t):
    # head slightly wide, thick mid-body, tapering tail
    r = 0.085 * (0.75 + 0.45 * math.sin(math.pi * min(t * 1.15, 1.0)))
    if t < 0.04: r *= 0.7 + 7.5 * t  # snout taper
    if t > 0.8: r *= max(0.15, 1 - (t - 0.8) * 4.2)
    return r

def ring_verts(t, phase):
    c = spine(t, phase)
    c2 = spine(min(t + 0.01, 1), phase)
    tang = (c2 - c).normalized()
    side = tang.cross(Vector((0, 0, 1))).normalized()
    up = side.cross(tang).normalized()
    r = radius(t)
    pts = []
    for i in range(NRING):
        a = 2 * math.pi * i / NRING
        # flatten belly slightly
        off = side * (math.cos(a) * r) + up * (math.sin(a) * r * 0.88)
        p = c + off
        if p.z < 0.012: p.z = 0.012
        pts.append(p)
    return pts

def build_mesh(phase):
    verts, faces = [], []
    for s in range(NSEG + 1):
        verts.extend([tuple(p) for p in ring_verts(s / NSEG, phase)])
    for s in range(NSEG):
        for i in range(NRING):
            a = s * NRING + i; b = s * NRING + (i + 1) % NRING
            faces.append((a, b, b + NRING, a + NRING))
    me = bpy.data.meshes.new('Snake')
    me.from_pydata(verts, [], faces); me.update()
    # UVs: u around, v along body (for scale pattern)
    uv = me.uv_layers.new(name='UV')
    for loop in me.loops:
        vi = loop.vertex_index
        uv.data[loop.index].uv = ((vi % NRING) / NRING * 6, (vi // NRING) / NSEG * 40)
    for p in me.polygons: p.use_smooth = True
    return me

snake = bpy.data.objects.new('Snake', build_mesh(0.0))
bpy.context.collection.objects.link(snake)

# shape keys: 8 phases of the travelling wave, keyframed cyclically
snake.shape_key_add(name='Basis')
keys = []
NKEY = 8
for k in range(NKEY):
    sk = snake.shape_key_add(name=f'phase{k}')
    me = build_mesh(2 * math.pi * k / NKEY)
    for i, v in enumerate(me.vertices):
        sk.data[i].co = v.co
    bpy.data.meshes.remove(me)
    keys.append(sk)
# animate: crossfade keys sequentially, 6 frames per key, 48 frames total
for f in range(1, 49):
    pos = (f - 1) / 6.0  # key index float
    for k, sk in enumerate(keys):
        d = abs((pos - k + NKEY / 2) % NKEY - NKEY / 2)
        sk.value = max(0.0, 1.0 - d)
        sk.keyframe_insert('value', frame=f)
# forward creep: whole snake moves +x slowly, camera tracks via parent empty offset keyframes on snake
for f in range(1, 49):
    snake.location.x = (f - 1) / 47 * 0.55
    snake.keyframe_insert('location', frame=f)

# material: green-brown banded scales, procedural
m = bpy.data.materials.new('SnakeSkin'); m.use_nodes = True
nt = m.node_tree; bsdf = nt.nodes['Principled BSDF']
bsdf.inputs['Roughness'].default_value = 0.42
coord = nt.nodes.new('ShaderNodeTexCoord')
brick = nt.nodes.new('ShaderNodeTexBrick')
brick.inputs['Scale'].default_value = 1.0
brick.inputs['Mortar Size'].default_value = 0.06
brick.inputs['Brick Width'].default_value = 0.5
brick.inputs['Row Height'].default_value = 0.25
brick.offset = 0.5; brick.offset_frequency = 2
ramp = nt.nodes.new('ShaderNodeValToRGB')
ramp.color_ramp.elements[0].color = (0.16, 0.28, 0.10, 1)
ramp.color_ramp.elements[1].color = (0.42, 0.48, 0.20, 1)
# banding along body from UV v
sep = nt.nodes.new('ShaderNodeSeparateXYZ')
wave = nt.nodes.new('ShaderNodeTexWave'); wave.wave_type = 'BANDS'; wave.bands_direction = 'Y'
wave.inputs['Scale'].default_value = 3.0; wave.inputs['Distortion'].default_value = 2.0
mix = nt.nodes.new('ShaderNodeMixRGB'); mix.blend_type = 'MULTIPLY'; mix.inputs['Fac'].default_value = 0.55
bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.55; bump.inputs['Distance'].default_value = 0.01
nt.links.new(coord.outputs['UV'], brick.inputs['Vector'])
nt.links.new(coord.outputs['UV'], wave.inputs['Vector'])
nt.links.new(brick.outputs['Fac'], ramp.inputs['Fac'])
nt.links.new(ramp.outputs['Color'], mix.inputs['Color1'])
nt.links.new(wave.outputs['Color'], mix.inputs['Color2'])
nt.links.new(mix.outputs['Color'], bsdf.inputs['Base Color'])
nt.links.new(brick.outputs['Fac'], bump.inputs['Height'])
nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
snake.data.materials.append(m)

# eyes: two glossy spheres parented near head, follow via keyframed positions sampled from spine
eye_mat = bpy.data.materials.new('Eye'); eye_mat.use_nodes = True
eb = eye_mat.node_tree.nodes['Principled BSDF']
eb.inputs['Base Color'].default_value = (0.05, 0.03, 0.01, 1)
eb.inputs['Roughness'].default_value = 0.08
eyes = []
for sgn in (-1, 1):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.022, segments=16, ring_count=12)
    e = bpy.context.object; e.data.materials.append(eye_mat); eyes.append((e, sgn))
for f in range(1, 49):
    pos = (f - 1) / 6.0
    # interpolate phase continuously (shape-key crossfade approximates this)
    phase = 2 * math.pi * pos / NKEY
    head = spine(0.035, phase)
    creep = (f - 1) / 47 * 0.55
    for e, sgn in eyes:
        e.location = (head.x + creep + 0.01, head.y + sgn * 0.048, head.z + 0.035)
        e.keyframe_insert('location', frame=f)

camera((0.3, -2.15, 0.9), (0.05, 0, 0.02), lens=55)
render_seq(os.path.join(BASE, 'renders/snake_frames'), 1, 30)
print('SEQ_TIME', time.time() - t0)
setup_render((1080, 1920), spp=24)
camera((0.55, -1.25, 0.5), (-0.75, 0.05, 0.12), lens=60)
render_still(os.path.join(BASE, 'renders/test_h_snake_still.png'), frame=25)
print('TOTAL_TIME', time.time() - t0)
