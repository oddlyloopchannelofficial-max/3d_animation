import bpy as b,glob,sys,mathutils as m,os
V=m.Vector
for f in sorted(glob.glob(sys.argv[-1]+'/*.glb')):
 b.ops.wm.read_factory_settings(use_empty=True)
 b.ops.import_scene.gltf(filepath=os.path.abspath(f))
 S=b.context.scene;S.render.engine='CYCLES';S.cycles.samples=4;S.cycles.use_denoising=False
 S.render.resolution_percentage=100
 o=next(o for o in S.objects if o.type=='MESH'); print('CHECK',f,len(o.data.vertices),len(o.data.polygons),len(b.data.actions),o.dimensions[:],flush=True)
 h=o.dimensions.z;l=o.dimensions.y
 idx=int(os.path.basename(f)[4:7]);ground=idx in [int(k[-3:]) for k,v in __import__('json').load(open('Tools/catalogue.json')).items() if k.startswith('BRD_') and v in ['Chicken','Ostrich','Penguin','Peacock','Turkey','Quail','Pheasant']]
 span=o.dimensions.x
 if not ground:S.cursor.location.z=-span*.62
 S.world=b.data.worlds.new('Sky');S.world.color=(.26,.34,.46)
 b.ops.object.light_add(type='SUN',rotation=(.52,.45,.25));b.context.object.data.energy=3;b.context.object.data.angle=.18
 b.ops.object.camera_add();c=S.camera=b.context.object;c.data.type="ORTHO";c.data.clip_end=3000
 b.ops.mesh.primitive_plane_add(size=2000);floor=b.context.object;floor.location.z=S.cursor.location.z
 for n,v in enumerate([(1,-.62,.2),(.22,-1,.08),(1,.08,.26),(.95,-.42,.13)]):
  if sys.argv[-1].startswith('src') and n:continue
  S.render.resolution_x,S.render.resolution_y=(400,300) if n!=1 else (300,300)
  center=V([sum(p[j] for p in o.bound_box)/8 for j in range(3)])
  scale=max(l*1.32,h*1.72,span*1.16)
  if not ground:
   v=[(.42,-1,.79),(.74,-1,.23),(.04,-.15,1),(.27,-1,.12)][n]
   if n==3:scale=max(scale,1.37*span)
  if n==1:
   center.y=min(p[1] for p in o.bound_box)+l*.185
   center.z=.77*h if ground else .046*l
   scale=.58*l
   arm=next(rg for rg in S.objects if rg.type=="ARMATURE")
   if "Skull" in arm.pose.bones:
    center=arm.matrix_world@arm.pose.bones["Skull"].head;center.y-=.062*l;scale=max(.57*l,.205*span)
  if n==3:
   for slot,mat in zip(o.material_slots,original):slot.material=mat
   rig=next(r for r in S.objects if r.type=='ARMATURE')
   rig.animation_data_create();rig.animation_data.use_nla=False
   rig.animation_data.action=next((a for a in b.data.actions if 'Flight' in a.name),b.data.actions[0])
   S.frame_set(int(max(1,rig.animation_data.action.frame_range[1]*.32)))
   b.context.view_layer.update()
   mesh=o.evaluated_get(b.context.evaluated_depsgraph_get())
   print('WALK',f,min((mesh.matrix_world@v.co).z for v in mesh.data.vertices),flush=True)
   world=S.world;world.use_nodes=True
   vol=world.node_tree.nodes.new('ShaderNodeVolumeScatter');vol.inputs['Density'].default_value=.016
   b.ops.mesh.primitive_cube_add(size=14)
   fog=b.data.materials.new('Air');fog.use_nodes=True;tree=fog.node_tree
   tree.nodes.remove(tree.nodes.get('Principled BSDF'))
   scatter=tree.nodes.new('ShaderNodeVolumeScatter');scatter.inputs['Density'].default_value=.014
   tree.links.new(scatter.outputs[0],tree.nodes.get('Material Output').inputs['Volume'])
   b.context.object.data.materials.append(fog)
  if n==2:
   original=[slot.material for slot in o.material_slots]
   clay=b.data.materials.new('Clay');clay.diffuse_color=(.24,.19,.15,1)
   for slot in o.material_slots:slot.material=clay
  c.location=center+V(v)*max(5,1.6*l);c.rotation_euler=(-V(v)).to_track_quat('-Z','Y').to_euler();c.data.ortho_scale=scale
  S.render.filepath=os.path.abspath(f+str(n)+'.png');b.ops.render.render(write_still=True)
