# blender -b -t 2 -P market.py -- draft|final /path/to/BLD_001_Market.glb
from pathlib import Path
exec(Path('joinery.py').read_text().split('for row in json')[0])
import hashlib
name=Path(sys.argv[-1]).stem if 'BLD_' in sys.argv[-1] else 'BLD_001_Market'
out=Path(name).resolve();out.mkdir(exist_ok=True)
source=Path(sys.argv[-1]).resolve()
Path('market_input.json' if name=='BLD_001_Market' else name+'.json').write_text(json.dumps([dict(id=name,source='3d designs/Buildings/'+name+'.glb',commit='ac963801d637fbc084eb7298ed4af9fb3b4c68ce',sha256=hashlib.sha256(source.read_bytes()).hexdigest())],indent=2))
op.wm.read_factory_settings(use_empty=True);s=b.context.scene;s.render.engine='CYCLES';s.cycles.use_denoising=False;s.render.resolution_percentage=100
s.world=b.data.worlds.new('Studio');s.world.color=(.36,.39,.43)
op.import_scene.gltf(filepath=str(source));ob=b.context.object;parts=[ob]
D=max(ob.dimensions);Dz=ob.dimensions.z
op.mesh.primitive_plane_add(size=500);b.context.object.data.materials.append(mat('Slate',(.075,.08,.11)))
op.object.camera_add();cam=s.camera=b.context.object;cam.data.clip_start=.01
for x,y,z,power in [(-1,-1,1.6,60),(1,.6,1.2,90),(.8,-1,.4,22)]:
 op.object.light_add(type='AREA',location=(D*x,D*y,D*z));o=b.context.object;o.data.energy=power*D**2;o.data.size=D;o.rotation_euler=(-o.location).to_track_quat('-Z','Y').to_euler()
s['samples']=9 if final else 4;s['pixels']=448 if final else 320
if not final:render('before')
for m in ob.data.materials:
 p=m.node_tree.nodes.get('Principled BSDF')
 if p:
  if m.name=='Glass':p.inputs['Roughness'].default_value=.105;p.inputs['Metallic'].default_value=.52
  if m.name=='Metal':p.inputs['Roughness'].default_value=.29;p.inputs['Metallic'].default_value=.91
  if m.name=='Plaster':p.inputs['Roughness'].default_value=.88
stone=mat('Honed basalt',(.21,.225,.24),.66)
for i in range(0 if final or name!="BLD_001_Market" else 3):
 box('Tread',(0,-4.32-i*.32,.045*(3-i)),(2.45,.32,.09*(3-i)),stone,.012)
if final:exec(Path('repair.py').read_text())
if final:exec(Path('entry.py').read_text())
if final:
 op.object.select_all(action='DESELECT')
 for o in parts:o.select_set(True)
 op.export_scene.gltf(filepath=str(out/(name+'.glb')),use_selection=True)
 bm=bmesh.new();bm.from_mesh(ob.data)
 (out/'mesh.json').write_text(json.dumps(dict(parts=len(parts),nonmanifold_edges=sum(not e.is_manifold for e in bm.edges))))
render('after' if final else 'draft');render('close' if final else 'draft_close')
clay=mat('Clay',(.5,.49,.47))
for o in parts:
 for i in range(len(o.data.materials)):o.data.materials[i]=clay
render('clay' if final else 'draft_clay')
