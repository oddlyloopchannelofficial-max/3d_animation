"""Gobkit CC0 insect (LeafcutterAnt, crawl clip) + dinosaur (Trex, walk clip + still).
Low-poly capability proof, labelled below benchmark."""
import bpy, math, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

def prep(path, target_len, action):
    objs = import_glb(path)
    arm = [o for o in objs if o.type == 'ARMATURE'][0]
    mn, mx = bbox(objs); print('BBOX', mn, mx, flush=True)
    size = mx - mn
    s = target_len / max(size.x, size.y)
    for o in objs:
        if o.parent is None: o.scale = (s, s, s)
    bpy.context.view_layer.update()
    mn, mx = bbox(objs)
    for o in objs:
        if o.parent is None:
            o.location.x -= (mn.x + mx.x) / 2
            o.location.y -= (mn.y + mx.y) / 2
            o.location.z -= mn.z
    bpy.context.view_layer.update()
    mn, mx = bbox(objs); print('BBOX2', mn, mx, flush=True)
    act = set_action(arm, action)
    if act:
        ad = arm.animation_data
        track = ad.nla_tracks.new()
        strip = track.strips.new(action, 1, act)
        strip.repeat = 3
        ad.action = None
    return objs, arm, mx.z

# --- INSECT ---
t0 = time.time()
reset(); setup_render((540, 960), spp=4)
world_hdri(0.75); sun(3.0)
ground(mat_color=(0.22, 0.18, 0.10))
objs, arm, h = prep(os.path.join(BASE, 'assets/gobkit_ant.glb'), 1.4, 'crawl')
camera((1.5, -2.1, 0.85), (0, 0, h * 0.45), lens=55)
render_seq(os.path.join(BASE, 'renders/ant_frames'), 1, 30)
print('ANT_SEQ_TIME', time.time() - t0, flush=True)
setup_render((1080, 1920), spp=24)
render_still(os.path.join(BASE, 'renders/test_i_ant_still.png'), frame=14)
print('ANT_TOTAL', time.time() - t0, flush=True)

# --- DINOSAUR ---
t0 = time.time()
reset(); setup_render((540, 960), spp=4)
world_hdri(0.8); sun(3.2)
ground(mat_color=(0.26, 0.23, 0.14))
objs, arm, h = prep(os.path.join(BASE, 'assets/gobkit_trex.glb'), 6.5, 'walk')
print('TREX_H', h, flush=True)
camera((7.5, -10.5, 4.2), (0, 0, h * 0.45), lens=50)
render_seq(os.path.join(BASE, 'renders/trex_frames'), 1, 30)
print('TREX_SEQ_TIME', time.time() - t0, flush=True)
setup_render((1080, 1920), spp=24)
render_still(os.path.join(BASE, 'renders/test_j_trex_still.png'), frame=14)
print('TREX_TOTAL', time.time() - t0, flush=True)
