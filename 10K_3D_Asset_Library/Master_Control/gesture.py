"""New 4-second weight shift and acknowledgement on the preserved HUM_IND_001. Blender 4.3."""
import bpy,sys,math,hashlib,json,numpy as np
from mathutils import Vector,Quaternion
from pathlib import Path
source,out=map(Path,sys.argv[sys.argv.index('--')+1:]);out.mkdir(exist_ok=True,parents=True)
assert hashlib.sha256(source.read_bytes()).hexdigest()=='8e28487c39fe0ca55c768bd3c03010f5db29974b34bfc7088d1a30ab6e57ac69'
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(source))
s=bpy.context.scene;rig=next(o for o in s.objects if o.type=='ARMATURE');mesh=next(o for o in s.objects if o.type=='MESH' and o.vertex_groups)
for o in s.objects:
 if o!=rig and o!=mesh:o.hide_render=True;o.hide_viewport=True
for mod in mesh.modifiers:
 if mod.type=='ARMATURE':mod.use_deform_preserve_volume=True
rig.animation_data_clear();s.render.fps=60;s.frame_start=1;s.frame_end=240
bones=rig.pose.bones
def rest(k):return rig.data.bones[k].head_local.copy()
def rotate(k,q):
 p=bones[k];local=p.bone.matrix_local.to_quaternion()
 p.rotation_mode='QUATERNION';p.rotation_quaternion=local.inverted()@q@local
 p.keyframe_insert('rotation_quaternion',frame=frame)
def euler(k,x=0,y=0,z=0):
 from mathutils import Euler
 rotate(k,Euler(tuple(math.radians(v) for v in (x,y,z)),'XYZ').to_quaternion())
def curve(t,l,r):
 u=max(0,min(1,(t-l)/(r-l)));return u*u*u*(10+u*(-15+6*u))
def pulse(t,l,p,r):return curve(t,l,p)-curve(t,p,r)
for frame in range(1,242,2):
 t=(frame-1)/240;turn=pulse(t,0,.31,.89);bow=pulse(t,.24,.51,.81);hand=pulse(t,.11,.42,.87)
 delta=Vector((.012*turn,-.003*bow,-.002*turn-.006*bow))
 hip=bones['pelvis'];hip.location=hip.bone.matrix_local.to_quaternion().inverted()@delta;hip.keyframe_insert('location',frame=frame)
 euler('spine-3',4*bow,1.5*turn,3*turn)
 euler('spine-1',6*bow+.55*math.sin(t*2*math.pi),-1.2*turn,4*turn)
 euler('neck',3*bow,0,4*turn);euler('head',6*pulse(t,.31,.49,.68)-1.8*turn,1.1*turn,7*pulse(t,.01,.24,.74))
 for side,sign in [('l-',1),('r-',-1)]:
  u,k,a=[side+x for x in ('upper-leg','knee','ankle')]
  H,K,A=map(rest,(u,k,a));T=H+delta;axis=(A-T).normalized()
  L=(K-H).length;M=(A-K).length;dist=(A-T).length
  along=(L*L-M*M+dist*dist)/(2*dist)
  plane=K-H-axis*(K-H).dot(axis)
  goal=T+axis*along+plane.normalized()*math.sqrt(max(0,L*L-along*along))
  thigh=(K-H).rotation_difference(goal-T);shin=(A-K).rotation_difference(A-goal)
  rotate(u,thigh);rotate(k,thigh.inverted()@shin);rotate(a,shin.inverted())
  active=hand if sign<0 else .19*hand
  euler(side+'shoulder',-6*active-3*bow,sign*(23+3*active),-sign*(2+7*active))
  euler(side+'elbow',-23*active,sign*(9+2*active),-sign*10*active)
  euler(side+'hand',-4*active,-sign*(9+2*active),sign*(9+2*active))
rig.animation_data.action.name='Acknowledge'
def coords():
 v=mesh.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices
 a=np.empty(3*len(v),'f');v.foreach_get('co',a);return a.reshape(-1,3)
rig.data.pose_position='REST';s.frame_set(1);base=prev=coords();feet=base[:,2]<.07
assert feet.any()
edges=np.empty(2*len(mesh.data.edges),'i');mesh.data.edges.foreach_get('vertices',edges);edges=edges.reshape(-1,2)
groups={}
for mat in ('Cotton','Veshti','Woven border'):
 idx=mesh.data.materials.find(mat);assert idx>=0
 ids=np.unique([i for p in mesh.data.polygons if p.material_index==idx for i in p.vertices])
 e=edges[np.isin(edges,ids).all(axis=1)];i,j=e.T;ref=np.linalg.norm(base[i]-base[j],axis=1);mask=ref>.0005
 groups[mat]=(i[mask],j[mask],ref[mask])
vg=mesh.vertex_groups.new(name='Fabric')
for i,j,ref in groups.values():vg.add(np.unique(np.r_[i,j]).tolist(),1.0,'REPLACE')
mod=mesh.modifiers.new('Preserve garment volume','CORRECTIVE_SMOOTH');mod.vertex_group=vg.name;mod.smooth_type='LENGTH_WEIGHTED';mod.factor=.65;mod.iterations=13
rig.data.pose_position='POSE';s.frame_set(1);base=prev=coords()
worst={k:0 for k in groups};peak={k:0 for k in groups};slip=jump=ankle=0;frames=[]
for frame in range(1,242):
 s.frame_set(frame);v=coords();assert np.isfinite(v).all()
 slip=max(slip,float(np.linalg.norm((v-base)[feet],axis=1).max()))
 jump=max(jump,float(np.linalg.norm(v-prev,axis=1).max()))
 for side in ('l-','r-'):
  name=side+'ankle';ankle=max(ankle,(bones[name].head-rest(name)).length)
 for key,(i,j,ref) in groups.items():
  strain=np.abs(np.linalg.norm(v[i]-v[j],axis=1)/ref-1)
  worst[key]=max(worst[key],float(np.quantile(strain,.99)));peak[key]=max(peak[key],float(strain.max()))
 prev=v
 if frame%30==1:frames.append([frame,float(np.linalg.norm(v-base,axis=1).max())])
result=dict(source=source.name,bones=len(bones),frames=241,fps=60,ankle_drift_m=ankle,low_vertex_drift_m=slip,max_step_m=jump,loop_error_m=float(np.abs(v-base).max()),peak_p99_relative_edge_change=worst,max_relative_edge_change=peak,samples=frames,approval=False)
print(result);(out/'motion.json').write_text(json.dumps(result,indent=2))
s.frame_set(1);bpy.ops.wm.save_as_mainfile(filepath=str(out/'Acknowledge.blend'),compress=True)
