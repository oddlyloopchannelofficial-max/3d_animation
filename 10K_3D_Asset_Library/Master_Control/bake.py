"""Bake evaluated portrait poses including normal and UV seams for the vertical review."""
from pathlib import Path
import sys,bpy,numpy as np
root,out=map(Path,sys.argv[sys.argv.index('--')+1:]);out.mkdir(exist_ok=True)
for p in root.glob('*.blend'):
 if 'DHOTI' in p.name:continue
 bpy.ops.wm.open_mainfile(filepath=str(p))
 scene=bpy.context.scene;o=next(o for o in scene.objects if o.type=='MESH')
 def attr(group,name,n,dtype='f'):
  arr=np.empty(n*len(group),dtype=dtype);group.foreach_get(name,arr);return arr.reshape(-1,n)
 m=o.data;m.calc_loop_triangles()
 loop=attr(m.loops,'vertex_index',1,'i').flatten()
 uv=attr(m.uv_layers.active.data,'uv',2)
 unique,ix,inv=np.unique(np.column_stack([loop,uv]),axis=0,return_index=True,return_inverse=True)
 indices=inv.flatten()[attr(m.loop_triangles,'loops',3,'i')]
 np.savez(out/(p.stem+'.npz'),indices=indices.astype('u4'),uv=uv[ix])
 frames=np.lib.format.open_memmap(out/(p.stem+'.npy'),mode='w+',shape=(240,len(ix),6),dtype='f')
 for f in range(240):
  scene.frame_set(f+1)
  obj=o.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=obj.data
  assert np.allclose(obj.matrix_world,np.eye(4))
  for offset,attrname in [(0,'co'),(3,'normal')]:
   xyz=attr(mesh.vertices,attrname,3)[loop[ix]][:,[0,2,1]];xyz[:,2]*=-1;frames[f,:,offset:offset+3]=xyz
 frames.flush()
