"""Test C: anatomy cutaway from Z-Anatomy Startup.blend (CC BY-SA 4.0, local only).
Run: blender -b --python render_test_c.py -- [preview|final]
Appends only needed objects from the atlas (avoids loading 7184-object scene).
"""
import bpy, sys, math, os, time
from mathutils import Vector
t0=time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)

MODE = sys.argv[sys.argv.index("--")+1] if "--" in sys.argv else "preview"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "test_c_anatomy_cutaway.png" if MODE=="final" else "test_c_preview.png")

KEEP_EXACT = {
 'Left atrium','Right atrium','Left ventricle','Right ventricle','Pulmonary trunk',
 'Superior lobe of left lung','Inferior lobe of left lung',
 'Superior lobe of right lung','Middle lobe of right lung','Inferior lobe of right lung',
 'Trachea','Diaphragm','Body of sternum','Manubrium of sternum','Xiphoid process',
 'Clavicle.l','Clavicle.r'}
RIBS = ['First','Second','Third','Fourth','Fifth','Sixth','Seventh','Eighth','Ninth','Tenth','Eleventh','Twelfth']
for r in RIBS:
    for s in ('l','r'):
        KEEP_EXACT.add(f"{r} rib.{s}")
        KEEP_EXACT.add(f"Costal cartilage of {r.lower()} rib.{s}")

heart_names = {'Left atrium','Right atrium','Left ventricle','Right ventricle','Pulmonary trunk'}
lung_names = {n for n in KEEP_EXACT if 'lobe of' in n}

# append only needed objects
BLEND = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets_local/Z-Anatomy/Startup.blend")
with bpy.data.libraries.load(BLEND, link=False) as (src, dst):
    dst.objects = [n for n in src.objects if n in KEEP_EXACT]
for o in dst.objects:
    if o is not None:
        bpy.context.scene.collection.objects.link(o)
bpy.context.view_layer.update()
for o in list(bpy.data.objects):
    if o.type != 'MESH' or o.name not in KEEP_EXACT:
        bpy.data.objects.remove(o, do_unlink=True)
dg = bpy.context.evaluated_depsgraph_get()
for o in bpy.data.objects:
    eo = o.evaluated_get(dg)
    mesh = bpy.data.meshes.new_from_object(eo)
    mesh.transform(o.matrix_world)
    o.parent = None
    o.data = mesh
    o.matrix_world.identity()
    o.modifiers.clear()
bpy.context.view_layer.update()
for o in bpy.data.objects:
    cs=[Vector(c) for c in o.bound_box]
    ctr=sum(cs,Vector())/8
print("APPENDED in %.1fs" % (time.time()-t0), flush=True)
kept = [o.name for o in bpy.data.objects]
print("KEPT", len(kept), sorted(kept), flush=True)

def mat(name, color, rough=0.45, alpha=1.0, sss=0.0, emission=None, estr=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Alpha"].default_value = alpha
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = sss
        if sss: bsdf.inputs["Subsurface Radius"].default_value = (0.03,0.01,0.01)
    if emission:
        bsdf.inputs["Emission Color"].default_value = (*emission,1)
        bsdf.inputs["Emission Strength"].default_value = estr
    if alpha < 1: m.surface_render_method = 'DITHERED'
    return m

M_HEART = mat("HeartMuscle", (0.62,0.05,0.05), 0.30, sss=0.35, emission=(0.45,0.02,0.02), estr=0.55)
M_LUNG  = mat("LungTissue", (0.82,0.38,0.36), 0.5, alpha=0.15, sss=0.2)
M_BONE  = mat("Bone", (0.78,0.72,0.60), 0.55, alpha=0.14)
M_CART  = mat("Cartilage", (0.65,0.75,0.85), 0.4, alpha=0.20)
M_TRACH = mat("Trachea", (0.80,0.65,0.58), 0.5)
M_DIAPH = mat("Diaphragm", (0.55,0.18,0.16), 0.5, alpha=0.9, sss=0.2)

for o in bpy.data.objects:
    o.hide_render=False; o.hide_viewport=False; o.hide_set(False)
    if o.type != 'MESH': continue
    o.data.materials.clear()
    if o.name in heart_names: o.data.materials.append(M_HEART)
    elif o.name in lung_names: o.data.materials.append(M_LUNG)
    elif 'cartilage' in o.name.lower(): o.data.materials.append(M_CART)
    elif o.name == 'Trachea': o.data.materials.append(M_TRACH)
    elif o.name == 'Diaphragm': o.data.materials.append(M_DIAPH)
    else: o.data.materials.append(M_BONE)
    for p in o.data.polygons: p.use_smooth = True

# heart centroid for outline scaling + arrow target
pts=[]
for o in bpy.data.objects:
    if o.name in heart_names:
        pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
hc = sum(pts, Vector())/len(pts)
print("HEART CENTER", tuple(hc))

# #FFD400 rim-glow outline shells (original heart material preserved underneath)
M_OUT = bpy.data.materials.new("YellowOutline"); M_OUT.use_nodes=True
nt = M_OUT.node_tree; nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputMaterial")
mix = nt.nodes.new("ShaderNodeMixShader")
fres = nt.nodes.new("ShaderNodeFresnel"); fres.inputs["IOR"].default_value = 1.25
ramp = nt.nodes.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].position = 0.55; ramp.color_ramp.elements[0].color=(0,0,0,1)
ramp.color_ramp.elements[1].position = 0.85; ramp.color_ramp.elements[1].color=(1,1,1,1)
transp = nt.nodes.new("ShaderNodeBsdfTransparent")
emit = nt.nodes.new("ShaderNodeEmission")
emit.inputs["Color"].default_value = (1.0,0.83,0.0,1); emit.inputs["Strength"].default_value = 5.0
nt.links.new(fres.outputs[0], ramp.inputs[0]); nt.links.new(ramp.outputs[0], mix.inputs[0])
nt.links.new(transp.outputs[0], mix.inputs[1]); nt.links.new(emit.outputs[0], mix.inputs[2])
nt.links.new(mix.outputs[0], out.inputs[0])
for o in list(bpy.data.objects):
    if o.name in heart_names:
        d = o.copy(); d.data = o.data.copy()
        bpy.context.scene.collection.objects.link(d)
        d.data.materials.clear(); d.data.materials.append(M_OUT)
        # scale about heart centroid
        mw = o.matrix_world.copy()
        d.matrix_world = mw
        for v in d.data.vertices:
            w = mw @ v.co
            w = hc + (w-hc)*1.045
            v.co = mw.inverted() @ w

# scene bounds for framing
allpts=[]
for o in bpy.data.objects:
    if o.type=='MESH' and 'Outline' not in o.name:
        allpts += [o.matrix_world @ Vector(c) for c in o.bound_box]
mins = Vector((min(p[i] for p in allpts) for i in range(3)))
maxs = Vector((max(p[i] for p in allpts) for i in range(3)))
center = (mins+maxs)/2; size = maxs-mins
print("BOUNDS center", tuple(center), "size", tuple(size))

# world / lights / backdrop
world = bpy.data.worlds.new("W"); bpy.context.scene.world = world; world.use_nodes=True
world.node_tree.nodes["Background"].inputs[0].default_value=(0.10,0.13,0.18,1)
world.node_tree.nodes["Background"].inputs[1].default_value=0.55
def area(name, loc, energy, size_=1.2, color=(1,1,1)):
    ld = bpy.data.lights.new(name,'AREA'); ld.energy=energy; ld.shape='DISK'; ld.size=size_; ld.color=color
    lo = bpy.data.objects.new(name, ld); bpy.context.scene.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector(center)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    return lo
# anterior is -Y in Z-Anatomy (per atlas frame); camera on -Y side, slightly left
cam_loc = center + Vector((0.18, -1.08, 0.08))
area("Key", center+Vector((0.7,-1.2,0.8)), 110, 1.4)
area("Fill", center+Vector((-0.9,-0.9,0.1)), 38, 1.6, (0.85,0.9,1.0))
area("Rim", center+Vector((0.2,0.9,0.9)), 90, 1.2, (1.0,0.95,0.85))

# arrow: from lower-right-front pointing at heart
M_ARROW = mat("ArrowYellow",(1.0,0.83,0.0),0.3,emission=(1.0,0.83,0.0),estr=1.6)
tip = hc + Vector((0.045,-0.075,0.01))
tail = hc + Vector((0.17,-0.22,-0.11))
direction = (tip-tail).normalized()
def tube(name, a, b, radius, material):
    mid=(a+b)/2; length=(b-a).length
    bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=length, location=mid)
    o=bpy.context.active_object; o.name=name
    o.rotation_mode='QUATERNION'
    o.rotation_quaternion = Vector((0,0,1)).rotation_difference((b-a).normalized())
    o.data.materials.append(material); return o
tube("ArrowShaft", tail, tip-direction*0.055, 0.0085, M_ARROW)
bpy.ops.mesh.primitive_cone_add(radius1=0.020, radius2=0.0, depth=0.07, location=tip-direction*0.035)
cone=bpy.context.active_object; cone.name="ArrowHead"
cone.rotation_mode='QUATERNION'
cone.rotation_quaternion = Vector((0,0,1)).rotation_difference(direction)
cone.data.materials.append(M_ARROW)

# label plate + text, lower area facing camera
label_pos = center + Vector((0.0,-0.28,-size.z*0.47))
bpy.ops.mesh.primitive_cube_add(location=label_pos)
plate=bpy.context.active_object; plate.name="LabelPlate"; plate.dimensions=(0.27,0.012,0.075)
bpy.ops.object.transform_apply(scale=True)
bev=plate.modifiers.new("bev",'BEVEL'); bev.width=0.008; bev.segments=3
plate.data.materials.append(mat("Plate",(0.05,0.06,0.08),0.4))
bpy.ops.object.text_add(location=label_pos+Vector((0,-0.010,0)))
txt=bpy.context.active_object; txt.name="LabelText"; txt.data.body="HEART"
txt.data.align_x='CENTER'; txt.data.align_y='CENTER'; txt.data.size=0.052
txt.data.extrude=0.002
txt.rotation_euler=(math.radians(90),0,0)
txt.data.materials.append(mat("LabelWhite",(1,1,1),0.35,emission=(1,1,1),estr=0.35))
# leader line plate -> arrow tail
tube("Leader", label_pos+Vector((0.10,0,0.045)), tail, 0.0022, M_ARROW)

# camera
cam_data=bpy.data.cameras.new("Cam"); cam_data.lens=55
cam=bpy.data.objects.new("Cam",cam_data); bpy.context.scene.collection.objects.link(cam)
cam.location=cam_loc
look = center+Vector((0,0,-0.06))
cam.rotation_euler=(look-cam_loc).to_track_quat('-Z','Y').to_euler()
bpy.context.scene.camera=cam

sc=bpy.context.scene
sc.render.engine='CYCLES'
sc.cycles.samples = 32 if MODE=="final" else 16
sc.cycles.use_denoising=True
sc.cycles.device='CPU'
sc.render.resolution_x, sc.render.resolution_y = (1080,1920) if MODE=="final" else (540,960)
sc.view_settings.view_transform='AgX'
sc.render.filepath=OUT
bpy.ops.render.render(write_still=True)
print("RENDERED", OUT)
