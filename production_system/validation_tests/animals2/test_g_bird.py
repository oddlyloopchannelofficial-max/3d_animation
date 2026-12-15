import bpy, math, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

t0 = time.time()
reset(); setup_render((540, 960), spp=4)
world_hdri(0.85); sun(3.2)
objs = import_glb(os.path.join(BASE, 'assets/afk_bird.glb'))
# procedural plumage: sample mesh is untextured white; tint via noise + vertex colour
for o in objs:
    if o.type != 'MESH': continue
    m = bpy.data.materials.new('Plumage'); m.use_nodes = True
    nt = m.node_tree; bsdf = nt.nodes['Principled BSDF']
    bsdf.inputs['Roughness'].default_value = 0.85
    coord = nt.nodes.new('ShaderNodeTexCoord')
    noise = nt.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 2.5; noise.inputs['Detail'].default_value = 4.0
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (0.30, 0.38, 0.52, 1)
    ramp.color_ramp.elements[1].color = (0.85, 0.87, 0.90, 1)
    nt.links.new(coord.outputs['Object'], noise.inputs['Vector'])
    nt.links.new(noise.outputs['Fac'], ramp.inputs['Fac'])
    if o.data.vertex_colors:
        vc = nt.nodes.new('ShaderNodeVertexColor')
        mix = nt.nodes.new('ShaderNodeMixRGB'); mix.blend_type = 'MULTIPLY'
        mix.inputs['Fac'].default_value = 0.45
        nt.links.new(ramp.outputs['Color'], mix.inputs['Color1'])
        nt.links.new(vc.outputs['Color'], mix.inputs['Color2'])
        nt.links.new(mix.outputs['Color'], bsdf.inputs['Base Color'])
    else:
        nt.links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
    o.data.materials.clear(); o.data.materials.append(m)
arm = [o for o in objs if o.type == 'ARMATURE'][0]
mn, mx = bbox(objs); print('BBOX', mn, mx)
# normalize: wingspan ~1.1 m
s = 1.1 / max(mx.x - mn.x, 0.001)
for o in objs:
    if o.parent is None:
        o.scale = (s, s, s)
bpy.context.view_layer.update()
mn, mx = bbox(objs); print('BBOX2', mn, mx)
center = (mn + mx) / 2
# lift so bird flies above ground plane z=-3, centered near origin height 0
for o in objs:
    if o.parent is None:
        o.location.z -= center.z
        o.location.x -= center.x
        o.location.y -= center.y
bpy.context.view_layer.update()

act = set_action(arm, 'Flap')
print('FLAP range', act.frame_range if act else None)
# NLA repeat for 48 frames (2s @24fps); flap cycle frames 1-15
ad = arm.animation_data
track = ad.nla_tracks.new(); track.name = 'FlapLoop'
strip = track.strips.new('Flap', 1, act)
strip.repeat = 4
strip.action_frame_start = 1; strip.action_frame_end = 15
ad.action = None
# body bob + slight forward pitch oscillation on armature
for f in range(1, 49):
    ph = (f - 1) / 14.0 * 2 * math.pi
    arm.location.z = 0.05 * math.sin(ph - 0.6)
    arm.rotation_euler.x = 0.05 * math.sin(ph)
    arm.keyframe_insert('location', frame=f)
    arm.keyframe_insert('rotation_euler', frame=f)

camera((1.15, -1.85, 0.30), (0, 0, 0), lens=55)
render_seq(os.path.join(BASE, 'renders/bird_frames'), 1, 28)
print('SEQ_TIME', time.time() - t0)

# still 1080x1920
setup_render((1080, 1920), spp=24)
render_still(os.path.join(BASE, 'renders/test_g_bird_still.png'), frame=8)
print('TOTAL_TIME', time.time() - t0)
