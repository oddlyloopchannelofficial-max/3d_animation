import bpy as b,numpy as np,json
from pathlib import Path
s=b.context.scene
r={}
for actor in ['dog171','human169']:
 o=next(o for o in s.objects if o.type=='MESH' and o.parent and o.parent.parent and o.parent.parent.name.startswith(actor))
 print(actor,[g.name for g in o.vertex_groups],flush=True)
 groups={}
 for v in o.data.vertices:
  if v.co.z>.006 or v.co.z<-.001 or not v.groups:continue
  key=o.vertex_groups[max(v.groups,key=lambda g:g.weight).group].name
  if actor=='dog171' and not key.startswith('Foot'):continue
  if actor=='human169' and 'foot' not in key and 'ankle' not in key:continue
  groups.setdefault(key,[]).append(v.index)
 print({k:len(ix) for k,ix in groups.items()},flush=True)
 raw=np.empty(3*len(o.data.vertices),np.float32);seq={k:[] for k in groups}
 for frame in range(1,301):
  s.frame_set(frame);obj=o.evaluated_get(b.context.evaluated_depsgraph_get());obj.data.vertices.foreach_get('co',raw)
  m=np.array(obj.matrix_world)
  for k,ids in groups.items():
   p=raw.reshape(-1,3)[ids]@m[:3,:3].T+m[:3,3]
   seq[k].append([p[:,0].mean(),p[:,1].mean(),p[:,2].min()])
 r[actor]={}
 for k,v in seq.items():
  a=np.array(v);active=np.where(a[:,2]<.0005)[0];spans=[]
  for ix in np.split(active,np.where(np.diff(active)>1)[0]+1):
   if len(ix)<4:continue
   spans.append([int(ix[0]+1),int(ix[-1]+1),*np.round(np.ptp(a[ix,:2],axis=0)*1000,4).tolist()])
  r[actor][k]=dict(points=len(groups[k]),min_mm=float(1000*a[:,2].min()),spans=spans)
 print(r[actor],flush=True)
Path('travel172.json').write_text(json.dumps(r,indent=2))
