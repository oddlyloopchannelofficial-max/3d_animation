"""Standalone fitted garment exports on matching skeletons, with cloth cut-edge walls."""
from show import *
from mesh import *
from hybrid_render import accessor_data
from gait import walk
def shell(p,f,thickness=.0016):
 mesh=tm.Trimesh(p,f,process=False)
 edges=mesh.edges[tm.grouping.group_rows(mesh.edges_sorted,require_count=1)]
 a,b=edges.T;n=len(p)
 return np.vstack([p,p-mesh.vertex_normals*thickness]),np.vstack([f,f[:,::-1]+n,np.c_[b,a,b+n],np.c_[a,a+n,b+n]])
def garment(src,material_ids,path):
 s=SkinnedGLB(str(next(Path('Humans').glob('*/'+src+'.glb'))))
 m=Model();bones=[]
 for i in s.g.skins[0].joints:
  parent=s.parents.get(i,0)-1
  bones.append((s.g.nodes[i].name,parent,np.array(s.g.nodes[i].translation)+(bones[parent][2] if parent>=0 else 0)))
 m.rig(bones)
 for p in s.prims:
  if p['material'] not in material_ids:continue
  gm=s.g.materials[p['material']];bc=gm.pbrMetallicRoughness.baseColorFactor
  c=bytes(np.rint(255*np.array(bc[:3])**(1/2.2)).astype('uint8')).hex()
  tex=materials_from_glb(str(next(Path('Humans').glob('*/'+src+'.glb'))))[p['material']].texture
  mat=m.mat(gm.name,c,.82,tex=tex[1][:,:,:3] if tex else None)
  v,f=shell(p['pos'],p['idx'].reshape(-1,3))
  def skin(q):return np.vstack([p['jidx']]*2),np.vstack([p['jw']]*2)
  m.part(v,f,mat,np.vstack([p['uv']]*2),skin)
 t=np.linspace(0,4,49);q=np.sin(t*np.pi/2);o=q*0
 if 0 in material_ids:m.clip('Observe',t,{3:np.c_[q*1.7,o,o],4:np.c_[o,6*q,o],5:np.c_[q*3,14*q,o],6:np.c_[o,o,-18+q],13:np.c_[o,o,18-q]})
 if src!='HUM_IND_001':walk(m,bones)
 m.save('Clothing/'+path+'.glb')
if __name__=='__main__':
 garment('HUM_AME_001',[0],'Modern/CLO_016_Tee')
 garment('HUM_AME_001',[1],'Modern/CLO_022_Trousers')
 garment('HUM_IND_001',[7,8],'Traditional Indian/CLO_001_Veshti')
