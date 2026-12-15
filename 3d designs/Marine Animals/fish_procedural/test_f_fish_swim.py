# Procedural fish (labelled procedural): lathe body, fins, armature undulation.
import bpy, sys, os, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import render_settings, add_camera
from mathutils import Vector
t0=time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
# body profile (y along body, radius, z-offset): nose +Y
profile=[(0.30,0.001,0),(0.26,0.035,0),(0.18,0.062,0.005),(0.05,0.078,0.01),
         (-0.08,0.070,0.008),(-0.20,0.048,0.0),(-0.30,0.028,0),(-0.38,0.014,0),(-0.42,0.008,0)]
SEG=20; verts=[]; faces=[]
for (y,r,zo) in profile:
    for i in range(SEG):
        a=2*math.pi*i/SEG
        verts.append((r*0.62*math.cos(a), y, zo+r*math.sin(a)))  # laterally compressed
for j in range(len(profile)-1):
    for i in range(SEG):
        a=j*SEG+i; b=j*SEG+(i+1)%SEG; c=(j+1)*SEG+(i+1)%SEG; d=(j+1)*SEG+i
        faces.append((a,b,c,d))
me=bpy.data.meshes.new("FishBody"); me.from_pydata(verts,[],faces); me.update()
body=bpy.data.objects.new("Fish",me); sc.collection.objects.link(body)
for p in me.polygons: p.use_smooth=True
sub=body.modifiers.new("Sub",'SUBSURF'); sub.levels=2; sub.render_levels=2
# material: countershaded blue-silver with scale-ish noise bump
m=bpy.data.materials.new("FishSkin"); m.use_nodes=True; nt=m.node_tree
bsdf=nt.nodes["Principled BSDF"]
coord=nt.nodes.new("ShaderNodeTexCoord"); sep=nt.nodes.new("ShaderNodeSeparateXYZ")
ramp=nt.nodes.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].color=(0.75,0.82,0.85,1)
ramp.color_ramp.elements[1].color=(0.05,0.25,0.45,1)
noise=nt.nodes.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value=60
bump=nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value=0.15
nt.links.new(coord.outputs["Object"],sep.inputs["Vector"])
mr=nt.nodes.new("ShaderNodeMapRange")
mr.inputs["From Min"].default_value=-0.07; mr.inputs["From Max"].default_value=0.07
nt.links.new(sep.outputs["Z"],mr.inputs["Value"])
nt.links.new(mr.outputs["Result"],ramp.inputs["Fac"])
nt.links.new(ramp.outputs["Color"],bsdf.inputs["Base Color"])
nt.links.new(noise.outputs["Fac"],bump.inputs["Height"])
nt.links.new(bump.outputs["Normal"],bsdf.inputs["Normal"])
bsdf.inputs["Metallic"].default_value=0.35; bsdf.inputs["Roughness"].default_value=0.35
body.data.materials.append(m)
# fins: flat shapes
def fin(name, pts, mat):
    me2=bpy.data.meshes.new(name); me2.from_pydata(pts,[],[tuple(range(len(pts)))]); me2.update()
    o=bpy.data.objects.new(name,me2); sc.collection.objects.link(o)
    sol=o.modifiers.new("Sol",'SOLIDIFY'); sol.thickness=0.002
    o.data.materials.append(mat); return o
fm=bpy.data.materials.new("Fin"); fm.use_nodes=True
fb=fm.node_tree.nodes["Principled BSDF"]
fb.inputs["Base Color"].default_value=(0.10,0.35,0.55,1)
fb.inputs["Alpha"].default_value=0.75; fb.inputs["Roughness"].default_value=0.4
tail=fin("TailFin",[(0,-0.40,0.0),(0,-0.56,0.11),(0,-0.52,0.0),(0,-0.56,-0.11)],fm)
dorsal=fin("DorsalFin",[(0,0.05,0.085),(0,-0.16,0.10),(0,-0.20,0.055)],fm)
pect_l=fin("PectL",[(0.03,0.16,-0.03),(0.13,0.05,-0.07),(0.05,0.02,-0.045)],fm)
pect_r=fin("PectR",[(-0.03,0.16,-0.03),(-0.13,0.05,-0.07),(-0.05,0.02,-0.045)],fm)
# eyes
for sx in (1,-1):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.012, location=(sx*0.030,0.225,0.018))
    eye=bpy.context.object; eye.name="Eye"
    em=bpy.data.materials.new("EyeM"); em.use_nodes=True
    eb=em.node_tree.nodes["Principled BSDF"]
    eb.inputs["Base Color"].default_value=(0.02,0.02,0.02,1); eb.inputs["Roughness"].default_value=0.1
    eye.data.materials.append(em)
# armature: spine chain along Y
arm_data=bpy.data.armatures.new("FishRig"); arm=bpy.data.objects.new("FishRig",arm_data)
sc.collection.objects.link(arm); bpy.context.view_layer.objects.active=arm
bpy.ops.object.mode_set(mode='EDIT')
bones=[("spine1",0.28,0.10),("spine2",0.10,-0.08),("spine3",-0.08,-0.24),("tail",-0.24,-0.42)]
prev=None
for name,y0,y1 in bones:
    b=arm_data.edit_bones.new(name); b.head=(0,y0,0); b.tail=(0,y1,0)
    if prev: b.parent=arm_data.edit_bones[prev]; b.use_connect=True
    prev=name
bpy.ops.object.mode_set(mode='OBJECT')
for o in [body,tail,dorsal,pect_l,pect_r]:
    o.parent=arm
    mod=o.modifiers.new("Arm",'ARMATURE'); mod.object=arm
    # weights by Y position
    for name,y0,y1 in bones:
        vg=o.vertex_groups.new(name=name)
    for v in o.data.vertices:
        y=v.co.y
        # smooth falloff weights
        centers=[0.19,0.01,-0.16,-0.33]
        ws=[max(0.0,1.0-abs(y-c)/0.22) for c in centers]
        tot=sum(ws) or 1.0
        for (name,_,_),w in zip(bones,ws):
            if w>0: o.vertex_groups[name].add([v.index], w/tot, 'REPLACE')
# undulation animation: travelling wave, 36 frames @24fps, 2 cycles
sc.frame_start=1; sc.frame_end=18; sc.render.fps=24
amps={"spine1":0.06,"spine2":0.14,"spine3":0.26,"tail":0.45}
phases={"spine1":0.0,"spine2":0.7,"spine3":1.4,"tail":2.1}
for f in range(1,19):
    sc.frame_set(f)
    t=(f-1)/18.0*2*math.pi
    for name in amps:
        pb=arm.pose.bones[name]; pb.rotation_mode='XYZ'
        pb.rotation_euler=(0,0,amps[name]*math.sin(t-phases[name]))
        pb.keyframe_insert("rotation_euler", frame=f)
    arm.location=(0.05*math.sin(t*0.5),0,0.02*math.sin(t*0.5+1))
    arm.keyframe_insert("location", frame=f)
# underwater world
w=bpy.data.worlds.new("W"); sc.world=w; w.use_nodes=True
bg=w.node_tree.nodes["Background"]
bg.inputs[0].default_value=(0.02,0.18,0.30,1); bg.inputs[1].default_value=1.2
sun=bpy.data.objects.new("Sun",bpy.data.lights.new("Sun",'SUN')); sc.collection.objects.link(sun)
sun.data.energy=2.0; sun.rotation_euler=(math.radians(30),0,math.radians(20))
# sandy floor + rocks
bpy.ops.mesh.primitive_plane_add(size=20, location=(0,0,-0.55))
floor=bpy.context.object
fm2=bpy.data.materials.new("Sand"); fm2.use_nodes=True
fm2.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(0.45,0.42,0.32,1)
floor.data.materials.append(fm2)
cam=add_camera((1.35,1.15,0.30),(0,-0.05,0),lens=50)
outdir="/home/hatch/workspace/3d_animation/production_system_v6/animals/renders/fish_frames/"
os.makedirs(outdir,exist_ok=True)
render_settings(540,960,8,outdir+"frame_")
sc.render.use_persistent_data=True
bpy.ops.render.render(animation=True)
print("RENDER_SECONDS",round(time.time()-t0,1))
