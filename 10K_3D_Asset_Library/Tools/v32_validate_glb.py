"""Bounded GLB integrity/geometry/texture validation, compatible fingerprints
with V21+ quality tracker. Run:
blender -b --python v32_validate_glb.py -- --input model.glb --index asset_index.json --quality QUALITY_TRACKER.json --report result.json --preview preview.jpg
License/provenance, remote readback, full production and Muse runtime checks
must be done independently; this script never increments the asset count.
"""
import argparse,hashlib,json,math,pathlib,struct,sys
import bpy
import numpy as np
from mathutils import Vector
P=pathlib.Path
def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()
def parse():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--input',required=True,type=P);a.add_argument('--index',required=True,type=P);a.add_argument('--quality',required=True,type=P);a.add_argument('--report',required=True,type=P);a.add_argument('--preview',type=P);a.add_argument('--view',nargs=3,type=float,default=[1.8,-2.8,1.35])
    return a.parse_args(sys.argv[sys.argv.index('--')+1:])
def main():
    args=parse();p=args.input.resolve()
    with p.open('rb') as f:
        magic,version,length=struct.unpack('<4sII',f.read(12))
        if magic!=b'glTF' or version!=2 or length!=p.stat().st_size:raise ValueError('Invalid GLB header')
        # Validate chunk bounds without reading large binary chunks into memory.
        offset=12
        while offset<length:
            f.seek(offset);chunk_len,chunk_type=struct.unpack('<II',f.read(8))
            if chunk_len%4 or offset+8+chunk_len>length:raise ValueError('Invalid GLB chunk bounds')
            if offset==12 and chunk_type!=0x4e4f534a:raise ValueError('Missing JSON chunk')
            offset+=8+chunk_len
        if offset!=length:raise ValueError('Invalid GLB length')
    h=digest(p);index=json.loads(args.index.read_text());quality=json.loads(args.quality.read_text())
    exact=[r['asset_id'] for r in index if r.get('sha256')==h]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if bpy.ops.import_scene.gltf(filepath=str(p))!={'FINISHED'}:raise ValueError('Import failed')
    mesh=[o for o in bpy.context.scene.objects if o.type=='MESH']
    if not mesh:raise ValueError('No mesh')
    points=np.asarray([tuple(o.matrix_world@v.co) for o in mesh for v in o.data.vertices],dtype=np.float64)
    if not len(points) or not np.isfinite(points).all():raise ValueError('Empty or nonfinite vertices')
    low,high=points.min(0),points.max(0);size=float(max(high-low))
    if size<=1e-8:raise ValueError('Degenerate bounds')
    norm=np.round((points-low)/size,5);order=np.lexsort((norm[:,2],norm[:,1],norm[:,0]));fingerprint=hashlib.sha256(norm[order].astype('<f4').tobytes()).hexdigest()
    normalized=[k for k,v in quality.items() if v.get('geometry')==fingerprint]
    for o in mesh:o.data.calc_loop_triangles()
    images=[{'name':i.name,'size':list(i.size),'loaded':bool(i.has_data),'packed':bool(i.packed_file)} for i in bpy.data.images if i.type=='IMAGE']
    uv_checks=[]
    for o in mesh:
        textured=any(m and m.use_nodes and any(n.type=='TEX_IMAGE' and n.image for n in m.node_tree.nodes) for m in o.data.materials)
        uv_checks.append({'mesh':o.name,'textured_material':textured,'uv':bool(o.data.uv_layers)})
    faces=sum(len(o.data.loop_triangles) for o in mesh)
    small=sum(t.area<=1e-12 for o in mesh for t in o.data.loop_triangles)
    report={'sha256':h,'bytes':p.stat().st_size,'vertices':len(points),'faces':faces,'edges':sum(len(o.data.edges) for o in mesh),'small_faces':small,'uv':all(x['uv'] or not x['textured_material'] for x in uv_checks),'uv_checks':uv_checks,'materials':len(bpy.data.materials),'images':images,'bounds':(high-low).tolist(),'geometry':fingerprint,'finite_vertices':True,'armatures':sum(o.type=='ARMATURE' for o in bpy.context.scene.objects),'actions':len(bpy.data.actions),'blender':bpy.app.version_string,'exact_duplicate_matches':exact,'normalized_geometry_matches':normalized,'reference_fingerprints':sum(bool(v.get('geometry')) for v in quality.values()),'non_geometry_reference_count':sum(not v.get('geometry') for v in quality.values()),'scale_status':'Requires documented real-world reference','full_validation':'PENDING','production_approval':'PENDING','muse_runtime_compatibility':'PENDING','visual_review':'PENDING'}
    report['basic_status']='REVIEW_REQUIRED' if not faces or small or exact or normalized or not report['uv'] or any(not i['loaded'] or min(i['size'])<=0 for i in images) else 'PASS_GEOMETRY_TEXTURE_INTEGRITY'
    args.report.parent.mkdir(parents=True,exist_ok=True);args.report.write_text(json.dumps(report,indent=2)+'\n')
    if args.preview:
        scene=bpy.context.scene;center=Vector((low+high)/2);cd=bpy.data.cameras.new('V32Camera');camera=bpy.data.objects.new('V32Camera',cd);scene.collection.objects.link(camera);scene.camera=camera
        camera.location=center+Vector(args.view)*size;camera.rotation_euler=(center-camera.location).to_track_quat('-Z','Y').to_euler();cd.type='ORTHO';cd.ortho_scale=size*1.4;cd.clip_start=max(size*1e-5,0.001);cd.clip_end=max(size*10,1.0)
        scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.color_type='TEXTURE';scene.render.resolution_x=512;scene.render.resolution_y=512;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='JPEG';args.preview.parent.mkdir(parents=True,exist_ok=True);scene.render.filepath=str(args.preview.resolve())
        bpy.ops.render.render(write_still=True)
        report['preview_rendered']=True;report['visual_review']='RENDERED_REQUIRES_HUMAN_OR_AGENT_INSPECTION';args.report.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'basic_status':report['basic_status'],'sha256':h,'geometry':fingerprint,'exact_duplicate_matches':exact,'normalized_geometry_matches':normalized}))
if __name__=='__main__':main()
