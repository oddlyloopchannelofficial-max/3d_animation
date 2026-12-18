# blender -b -t 2 -P bearing.py -- draft|final /path/to/MEC_006_Bearing.glb
from pathlib import Path
exec(Path('studio.py').read_text())
import hashlib
large='007' in Path(sys.argv[-1]).stem
name='MEC_007_Bearing' if large else 'MEC_006_Bearing'
out=Path(name).resolve();out.mkdir(exist_ok=True)
source=Path(sys.argv[-1]).resolve()
Path('bearing7.json' if large else 'studio_inputs.json').write_text(json.dumps([dict(id=name,source='3d designs/Mechanical Components/'+name+'.glb',commit='ac963801d637fbc084eb7298ed4af9fb3b4c68ce',sha256=hashlib.sha256(source.read_bytes()).hexdigest())],indent=2))
op.wm.read_factory_settings(use_empty=True);s=b.context.scene;s.render.engine='CYCLES';s.cycles.use_denoising=False;s.render.resolution_percentage=100
s.world=b.data.worlds.new('Studio');s.world.color=(.36,.39,.43)
op.import_scene.gltf(filepath=str(source));old=list(s.objects)
D=max(old[0].dimensions);Dz=old[0].dimensions.z
assert abs(D-(.194 if large else .17))<.00001 and abs(Dz-.027)<.00001
op.mesh.primitive_plane_add(size=50);b.context.object.data.materials.append(mat('Slate',(.075,.08,.11)))
op.object.camera_add();cam=s.camera=b.context.object;cam.data.clip_start=.001
for x,y,z,power in [(-1,-1,1.6,60),(1,.6,1.2,90),(.8,-1,.4,22)]:
 op.object.light_add(type='AREA',location=(D*x,D*y,D*z));o=b.context.object;o.data.energy=power*D**2;o.data.shape='RECTANGLE';o.data.size=D*.4;o.data.size_y=D*2;o.rotation_euler=(-o.location).to_track_quat('-Z','Y').to_euler()
s['distance']=1.42;s['samples']=14 if final else 4;s['pixels']=420 if final else 280
if not final:render('before')
for o in old:b.data.objects.remove(o,do_unlink=True)
parts=[]
steel=mat('Ground steel',(.49,.52,.55),.24);chrome=mat('Polished steel',(.66,.69,.71),.12);bronze=mat('Bronze',(.67,.34,.09),.31)
for m in [steel,chrome,bronze]:m.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value=1
def ring(label,P,m):
 N=160;V=[];F=[]
 for r,z in P:
  for j in range(N):
   a=2*pi*j/N;V.append((r*cos(a)*.001,r*sin(a)*.001,z*.001))
 for i in range(len(P)):
  A=i*N;B=((i+1)%len(P))*N
  for j in range(N):
   k=(j+1)%N;F.append((A+j,A+k,B+k,B+j))
 me=b.data.meshes.new(label);me.from_pydata(V,[],F);me.update()
 ob=b.data.objects.new(label,me);b.context.collection.objects.link(ob);me.materials.append(m);parts.append(ob)
 for f in me.polygons:f.use_smooth=True
 for e in me.edges:
  if e.vertices[0]//N==e.vertices[1]//N:e.use_edge_sharp=True
R=75 if large else 63
count=21 if large else 18
for sign in [1,-1]:
 # 8.5 mm balls in relieved raceways
 a=R+(22 if sign==1 else -27)
 r=R+sign*7
 P=[(r+sign,0),(a-sign,0),(a,.95),(a,26.05),(a-sign,27),(r+sign,27),(r,26)]
 if final:
  P[5:5]=[(a-sign*t,z) for t,z in [(2.5,27),(2.7,26.82),(3.1,26.82),(3.3,27)]]
 for z in np.linspace(18.8,8.2,25):P.append((R+sign*math.sqrt(8.8**2-(z-13.5)**2),z))
 P.append((r,1))
 ring('Outer race' if sign==1 else 'Inner race',P[::sign],steel)
for j in range(count):
 a=2*pi*j/count
 op.mesh.primitive_uv_sphere_add(segments=48,ring_count=24,radius=.0085,location=(R*.001*cos(a),R*.001*sin(a),.0135))
 ob=b.context.object;parts.append(ob);ob.data.materials.append(chrome)
 for f in ob.data.polygons:f.use_smooth=True
 ob.data.uv_layers.remove(ob.data.uv_layers.active)
 if final:
  a+=pi/count
  op.mesh.primitive_cylinder_add(vertices=48,radius=.00225,depth=.020,location=(R*.001*cos(a),R*.001*sin(a),.0135))
  ob=b.context.object;parts.append(ob);ob.data.materials.append(bronze);ob.data.uv_layers.remove(ob.data.uv_layers.active)
  mod=ob.modifiers.new('Rivet','BEVEL');mod.width=.00045;mod.segments=3;op.object.modifier_apply(modifier=mod.name)
if final:
 for z in [3.6,22.2]:ring('Retainer',[(R-1.4,z),(R+1.4,z),(R+1.4,z+1.2),(R-1.4,z+1.2)],bronze)
 op.object.select_all(action='DESELECT')
 for o in parts:
  bm=bmesh.new();bm.from_mesh(o.data);assert all(e.is_manifold and e.is_contiguous for e in bm.edges) and bm.calc_volume(signed=True)>0;bm.free();o.select_set(True)
 op.export_scene.gltf(filepath=str(out/(name+'.glb')),use_selection=True)
 (out/'mesh.json').write_text(json.dumps(dict(parts=len(parts),nonmanifold_edges=0)))
render('after' if final else 'draft');render('close' if final else 'draft_close')
clay=mat('Clay',(.5,.49,.47))
for o in parts:o.data.materials[0]=clay
render('clay' if final else 'draft_clay')
