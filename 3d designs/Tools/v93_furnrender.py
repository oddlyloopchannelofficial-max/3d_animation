import bpy as b,glob,sys,mathutils as m,os
V=m.Vector
for f in sorted(glob.glob(sys.argv[-1]+'/*.glb')):
 b.ops.wm.read_factory_settings(use_empty=True)
 b.ops.import_scene.gltf(filepath=os.path.abspath(f))
 S=b.context.scene;S.render.engine='CYCLES';S.cycles.samples=6;S.cycles.use_denoising=False
 S.render.resolution_percentage=100
 o=next(o for o in S.objects if o.type=='MESH'); print('CHECK',f,len(o.data.vertices),len(o.data.polygons),len(b.data.actions),o.dimensions[:],flush=True)
 h=o.dimensions.z;l=o.dimensions.y
 S.world=b.data.worlds.new('Sky');S.world.color=(.26,.34,.46)
 b.ops.object.light_add(type='SUN',rotation=(.52,.45,.25));b.context.object.data.energy=3;b.context.object.data.angle=.18
 b.ops.object.camera_add();c=S.camera=b.context.object;c.data.type="ORTHO";c.data.clip_end=3000
 b.ops.mesh.primitive_plane_add(size=220);floor=b.context.object;floor.location.z=S.cursor.location.z
 for n,v in enumerate([(.69,-1,.55),(.44,-1,.39),(-.73,-1,.52),(.95,-.42,.13)]):
  if sys.argv[-1].startswith('src') and n:continue
  S.render.resolution_x,S.render.resolution_y=(400,300) if n!=1 else (300,300)
  center=V((0,0,h*.48));scale=max(l*1.56,h*1.84,o.dimensions.x*1.49);center.y=sum(p[1] for p in o.bound_box)/8
  if n==1:center=V((0,min(p[1] for p in o.bound_box)+.29*h,.78*h));scale=.77*h
  if n==1:
   center=V((o.dimensions.x*.26,-l*.332,h*.758));scale=.55*max(l,h,o.dimensions.x)
  if n==2:v=(-.73,-1,.52)
  if n==3:v=(-1,-.64,.32)
  if n==3:
   for slot,mat in zip(o.material_slots,original):slot.material=mat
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
