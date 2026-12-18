# Run from candidates: blender -b -t 2 -P build.py -- draft or final
from pathlib import Path
exec(Path("studio.py").read_text())
for i,data in enumerate(json.load(open('../3d designs/ChatGPT_batch01/index.json'))['assets']):
 name=data['id'];out=Path(name).resolve();out.mkdir(exist_ok=True)
 op.wm.read_factory_settings(use_empty=True);s=b.context.scene;s.render.engine='CYCLES';s.cycles.use_denoising=False;s.render.resolution_percentage=100
 s.world=b.data.worlds.new('Studio');s.world.color=(.22,.24,.28)
 op.import_scene.gltf(filepath=str(Path('../3d designs/Everyday Objects',name+'.gltf').resolve()))
 old=list(s.objects);D=max(old[0].dimensions);Dz=old[0].dimensions.z
 op.mesh.primitive_plane_add(size=D*500);b.context.object.data.materials.append(mat('Slate',(.065,.074,.09)))
 op.object.camera_add();cam=s.camera=b.context.object;cam.data.clip_start=.001
 for x,y,z,power in [(-1,-1,1.6,70),(1,.6,1.2,95),(.8,-1,.4,12)]:
  op.object.light_add(type='AREA',location=(D*x,D*y,D*z));o=b.context.object;o.data.energy=power*D**2;o.data.shape='RECTANGLE';o.data.size=.65*D;o.data.size_y=D*1.4;o.rotation_euler=(Vector((0,0,.4*Dz))-o.location).to_track_quat('-Z','Y').to_euler()
 if not final:render('before')
 for o in old:b.data.objects.remove(o,do_unlink=True)
 stats=pot(i,data['profile']);ob=s.objects[name]
 if final:
  op.object.select_all(action='DESELECT');ob.select_set(True);b.context.view_layer.objects.active=ob
  op.export_scene.gltf(filepath=str(out/(name+'.glb')),use_selection=True)
  (out/'mesh.json').write_text(json.dumps(stats,indent=2))
 render('after' if final else 'draft');render('close' if final else 'draft_close')
 ob.data.materials[0]=mat('Clay',(.52,.49,.46))
 render('clay' if final else 'draft_clay')
