"""Offline import, texture decode, geometry fingerprint and textured thumbnail checks."""
import bpy, json, pathlib, hashlib, numpy as np, os, math, sys, traceback
from mathutils import Vector
root=pathlib.Path(os.environ['MASTER_ROOT']).resolve()
research=pathlib.Path(os.environ.get('RESEARCH_ROOT','.')).resolve()
out=root/'24_Quality_Reports'/'technical'; out.mkdir(parents=True,exist_ok=True)
prev=root/'21_Preview_Renders'/'pilot';prev.mkdir(parents=True,exist_ok=True)
old=json.load(open(research/'old_asset_index.json')); oldhash={x.get('sha256'):x.get('id') for x in old}
oldgeom={x.get('geometry_sha256'):x.get('id') for x in old if x.get('geometry_sha256')}
def render(objlist,bounds,filename):
 scene=bpy.context.scene
 center=(bounds[0]+bounds[1])/2; dim=max(bounds[1]-bounds[0])
 cam_data=bpy.data.cameras.new('PilotCamera');cam=bpy.data.objects.new('PilotCamera',cam_data);scene.collection.objects.link(cam); scene.camera=cam
 cam.location=center+Vector((1.8,-2.9,1.35))*dim;cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler();cam_data.type='ORTHO';cam_data.ortho_scale=dim*1.42
 scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=12;scene.cycles.use_denoising=False
 scene.render.resolution_x=224;scene.render.resolution_y=224;scene.render.resolution_percentage=100;scene.render.threads_mode='FIXED';scene.render.threads=3
 scene.world=bpy.data.worlds.new('PilotWorld');scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.43,.49,.57,1);scene.world.node_tree.nodes['Background'].inputs[1].default_value=.7
 for j,(off,power) in enumerate([((2,-3,4),300),((-3,-1,2),150),((1,3,3),200)]):
  ld=bpy.data.lights.new('PilotLight'+str(j),'AREA');lo=bpy.data.objects.new(ld.name,ld);scene.collection.objects.link(lo);lo.location=center+Vector(off)*dim;lo.rotation_euler=(center-lo.location).to_track_quat('-Z','Y').to_euler();ld.energy=power*dim**2;ld.shape='DISK';ld.size=dim*2
 scene.render.film_transparent=False;scene.render.image_settings.file_format='PNG';scene.render.filepath=str(filename);bpy.ops.render.render(write_still=True)
def validate(a):
 key=a['asset_id']; report={'asset_id':key,'file_integrity':False,'blender_import':False,'technical_status':'REWORK_REQUIRED','preview_status':'NOT_RENDERED','muse_status':'MUSE_TEST_PENDING'}
 if not a.get('downloaded'):return
 q=out/(key+'.json'); 
 if q.exists() and not os.environ.get('RECHECK'):return
 try:
  bpy.ops.wm.read_factory_settings(use_empty=True)
  path=root/a['storage_path']; file_format=a['file_format']
  if file_format in ('GLB','glTF+BIN+textures'):
   src=path if file_format=='GLB' else path/a['entry_file']; data=src.read_bytes()
   if file_format=='GLB':
    assert hashlib.sha256(data).hexdigest()==a['sha256'],'post-download sha mismatch'
   else:
    for f in a['files']:assert hashlib.sha256((root/f['path']).read_bytes()).hexdigest()==f['sha256'],'dependency hash mismatch'
   report['file_integrity']=True
   bpy.ops.import_scene.gltf(filepath=str(src))
   meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']; assert meshes,'no meshes'
   report['blender_import']=True
   arr=[]; tris=0;verts=0;uv_meshes=0
   for o in meshes:
    o.data.calc_loop_triangles();tris+=len(o.data.loop_triangles);verts+=len(o.data.vertices);uv_meshes+=int(bool(o.data.uv_layers))
    arr.extend([tuple(o.matrix_world@v.co) for v in o.data.vertices])
   p=np.asarray(arr,dtype=np.float64);assert len(p)>0 and np.isfinite(p).all(),'bad vertices'
   lo=p.min(0);hi=p.max(0); ext=hi-lo;assert max(ext)>1e-8,'degenerate'
   norm=np.round((p-lo)/max(ext),5);order=np.lexsort((norm[:,2],norm[:,1],norm[:,0])); signature=hashlib.sha256(norm[order].astype('<f4').tobytes()).hexdigest()
   materials={m.name for o in meshes for m in o.data.materials if m}
   images=[]
   for im in bpy.data.images:
    if im.name in ('Render Result','Viewer Node'):continue
    try:
     size=list(im.size); ok=size[0]>0 and size[1]>0 and len(im.pixels)>0; _=im.pixels[0] if ok else None
    except Exception:ok=False;size=[0,0]
    images.append({'name':im.name,'size':size,'decoded':ok})
   report.update(vertices=verts,triangles=tris,mesh_count=len(meshes),materials=len(materials),images=images,uv_meshes=uv_meshes,bounds_m=[lo.tolist(),hi.tolist()],geometry_fingerprint=signature,geometry_method='world-space vertices normalized by largest axis; lexicographic sort; rounded to 5 decimals; little-endian float32 SHA256',rigs=sum(o.type=='ARMATURE' for o in bpy.context.scene.objects),animation_clips=[x.name for x in bpy.data.actions],old_asset_exact_match=oldhash.get(a['sha256']),scale_status='REVIEW_REQUIRED',technical_status='TECHNICAL_PASS' if all(x['decoded'] for x in images) else 'REWORK_REQUIRED')
   if file_format=='glTF+BIN+textures':
    dst=path/(a['source_slug']+'.glb')
    bpy.ops.export_scene.gltf(filepath=str(dst),export_format='GLB')
    report['normalized_glb']=str(dst.relative_to(root)); report['normalized_sha256']=hashlib.sha256(dst.read_bytes()).hexdigest()
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(dst));meshes=[o for o in bpy.context.scene.objects if o.type=='MESH'];assert meshes,'GLB reimport missing meshes';report['roundtrip']='PASS'
   if os.environ.get('RENDER','1')=='1':
    try:
     thumbnail=prev/(key+'.png');render(meshes,(Vector(lo),Vector(hi)),thumbnail);report['preview_status']='RENDERED';report['preview_path']=str(thumbnail.relative_to(root))
    except Exception as e:report['preview_status']='FAILED'; report['preview_error']=str(e)
  else:
   imgs=[]
   for f in a['files']:
    src=root/f['path'];assert hashlib.sha256(src.read_bytes()).hexdigest()==f['sha256'],'hash mismatch'
    img=bpy.data.images.load(str(src),check_existing=False);size=list(img.size);assert size[0]>0 and size[1]>0 and len(img.pixels)>0,'bad image';_=img.pixels[0]
    imgs.append({'path':f['path'],'width':size[0],'height':size[1],'float':img.is_float})
   report.update(file_integrity=True,blender_image_decode=True,images=imgs,technical_status='TECHNICAL_PASS',preview_status='MATERIAL_OR_HDRI_RENDER_PENDING')
 except Exception as e:report['error']=str(e);report['technical_status']='REWORK_REQUIRED'
 q.write_text(json.dumps(report,indent=2));print('V20_RESULT',key,report['technical_status'],report['preview_status'],flush=True)
files=sorted(list((research/'mint_results').glob('*.json'))+list((research/'poly_results').glob('*.json')))
limit=int(os.environ.get('LIMIT','0'))
for f in files[:limit or None]:
 try:validate(json.load(open(f)))
 except Exception as e:print('V20_ERROR',f,str(e),flush=True)
