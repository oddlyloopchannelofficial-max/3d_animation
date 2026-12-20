import bpy,pathlib,json,os
from mathutils import Vector
root=pathlib.Path(os.environ['MASTER_ROOT']).resolve(); research=pathlib.Path(os.environ['RESEARCH_ROOT'])
prev=root/'21_Preview_Renders'/'pilot'; reports=root/'24_Quality_Reports'/'technical'
for f in sorted((research/'poly_results').glob('*.json')):
 a=json.load(open(f))
 if a['file_format'] not in ('PBR map set','HDRI') or not a['downloaded']:continue
 key=a['asset_id']; report_file=reports/(key+'.json');r=json.load(open(report_file))
 try:
  bpy.ops.wm.read_factory_settings(use_empty=True);scene=bpy.context.scene
  bpy.ops.mesh.primitive_uv_sphere_add(segments=48,ring_count=24,radius=1);sphere=bpy.context.object
  for p in sphere.data.polygons:p.use_smooth=True
  m=bpy.data.materials.new('PilotSurface');m.use_nodes=True;sphere.data.materials.append(m);nodes=m.node_tree.nodes;links=m.node_tree.links;bs=nodes.get('Principled BSDF')
  world=bpy.data.worlds.new('World');scene.world=world;world.use_nodes=True;wn=world.node_tree.nodes;wl=world.node_tree.links;bg=wn.get('Background');bg.inputs[0].default_value=(.38,.43,.48,1);bg.inputs[1].default_value=.6
  if a['file_format']=='PBR map set':
   seen=[]
   for x in a['files']:
    path=root/x['path'];name=path.name
    for channel,socket in [('_diff_','Base Color'),('_rough_','Roughness'),('_nor_gl_','Normal')]:
     if channel in name:
      img=bpy.data.images.load(str(path));tex=nodes.new('ShaderNodeTexImage');tex.image=img
      if socket=='Base Color':links.new(tex.outputs['Color'],bs.inputs[socket])
      elif socket=='Roughness':img.colorspace_settings.name='Non-Color';links.new(tex.outputs['Color'],bs.inputs[socket])
      else:
       img.colorspace_settings.name='Non-Color';nor=nodes.new('ShaderNodeNormalMap');links.new(tex.outputs['Color'],nor.inputs['Color']);links.new(nor.outputs['Normal'],bs.inputs[socket])
      seen.append(socket)
   r['preview_channels']=seen
   for off,power in [((2,-3,4),500),((-3,-1,2),230),((1,3,3),300)]:
    ld=bpy.data.lights.new('Area','AREA');lo=bpy.data.objects.new('Area',ld);scene.collection.objects.link(lo);lo.location=off;lo.rotation_euler=(-lo.location).to_track_quat('-Z','Y').to_euler();ld.energy=power;ld.shape='DISK';ld.size=3
  else:
   image=bpy.data.images.load(str(root/a['files'][0]['path']));env=wn.new('ShaderNodeTexEnvironment');env.image=image;wl.new(env.outputs['Color'],bg.inputs['Color']);bg.inputs[1].default_value=1
   bs.inputs['Base Color'].default_value=(.7,.7,.7,1);bs.inputs['Metallic'].default_value=1;bs.inputs['Roughness'].default_value=.15
  cd=bpy.data.cameras.new('Camera');cam=bpy.data.objects.new('Camera',cd);scene.collection.objects.link(cam);scene.camera=cam;cam.location=(2,-4,1.8);cam.rotation_euler=(-cam.location).to_track_quat('-Z','Y').to_euler();cd.type='ORTHO';cd.ortho_scale=2.8
  scene.render.engine='CYCLES';scene.cycles.samples=24;scene.cycles.use_denoising=False;scene.cycles.device='CPU';scene.render.resolution_x=224;scene.render.resolution_y=224;scene.render.resolution_percentage=100;scene.render.threads_mode='FIXED';scene.render.threads=3;scene.render.image_settings.file_format='PNG';dst=prev/(key+'.png');scene.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
  r.update(preview_status='RENDERED',preview_path=str(dst.relative_to(root)))
 except Exception as e:r['preview_status']='FAILED';r['preview_error']=str(e)
 report_file.write_text(json.dumps(r,indent=2));print('V20_MAP_RENDER',key,r['preview_status'],flush=True)
