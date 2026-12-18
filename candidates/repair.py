# Reconstruct the exterior of the axis-aligned wall solids on their exact coordinate grid.
import struct,itertools
data=source.read_bytes()
n=struct.unpack_from('<I',data,12)[0];doc=json.loads(data[20:20+n])
prim=next(p for p in doc['meshes'][0]['primitives'] if doc['materials'][p['material']]['name']=='Plaster')
acc=doc['accessors'][prim['attributes']['POSITION']]
buf=doc['bufferViews'][acc['bufferView']]
xyz=np.frombuffer(data,'<f4',acc['count']*3,28+n+buf.get('byteOffset',0)).reshape(-1,24,3)
xyz=xyz[:,:,[0,2,1]].copy();xyz[:,:,1]*=-1
xyz=np.round(xyz,5)
axes=[np.unique(t) for t in xyz.reshape(-1,3).T]
solid=set()
for group in xyz:
 assert len(np.unique(group,axis=0))==8
 solid.update(itertools.product(*(range(int(np.searchsorted(a,t.min())),int(np.searchsorted(a,t.max()))) for a,t in zip(axes,group.T))))
bm=bmesh.new();bm.from_mesh(ob.data)
pl=ob.data.materials.find('Plaster');fa=ob.data.materials.find('Fascia')
bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.material_index==pl],context='FACES')
for idx in range(len(ob.data.materials)):
 vs={v for f in bm.faces if f.material_index==idx for v in f.verts}
 if vs:bmesh.ops.remove_doubles(bm,verts=list(vs),dist=1e-6)
sign=[f for f in bm.faces if f.material_index==fa]
bmesh.ops.solidify(bm,geom=sign,thickness=.018)
uv=bm.loops.layers.uv.active
points={}
for cell in sorted(solid):
 for k in range(3):
  for direction in [-1,1]:
   other=list(cell);other[k]+=direction
   if tuple(other) in solid:continue
   a,c=(k+1)%3,(k+2)%3
   vs=[]
   for i,j in [(0,0),(1,0),(1,1),(0,1)][::direction]:
    q=list(cell);q[k]+=int(direction>0);q[a]+=i;q[c]+=j;q=tuple(q)
    if q not in points:points[q]=bm.verts.new(tuple(float(t[h]) for t,h in zip(axes,q)))
    vs.append(points[q])
   f=bm.faces.new(vs);f.material_index=pl
   for l in f.loops:l[uv].uv=(l.vert.co[a]*.5,l.vert.co[c]*.5)
bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
for f in bm.faces:f.smooth=False
bad=[e for e in bm.edges if not e.is_manifold or not e.is_contiguous]
print('REPAIR',len(bad),[(e.link_faces[0].material_index,len(e.link_faces)) for e in bad[:8]])
assert not bad
bm.to_mesh(ob.data);ob.data.update();bm.free()
