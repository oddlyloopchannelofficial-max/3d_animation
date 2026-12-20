from fit159 import *
res=json.loads(Path('outfits174.json').read_text())
for uid,r in res.items():
 num=int(uid[4:7]);j,d=load(Path(r['host']+'.glb'))
 for phase,file in [('base',uid),('trial','outfit%d'%num)]:
  a,e=load(Path(file+'.glb'));parts=list(mesh(a,e));part=parts[int(num!=29)]
  p,n,u,b,w,f,t=part
  tri=f.reshape(-1,3);edge=np.unique(np.sort(np.vstack([tri[:,[i,i-1]] for i in range(3)]),axis=1),axis=0)
  mask=(abs(p[edge,0]).max(1)<.23)&(p[edge,1].min(1)<p[:,1].max()*.86)
  edge=edge[mask]
  def length(x):return np.linalg.norm(x[edge[:,0]]-x[edge[:,1]],axis=1)
  edge=edge[length(p)>.003];r[phase+'_edge_ratios']={}
  for name in ['Observe','Walk','Greet','Inspect','Bend']:
   m=pose(j,d,name)[1];ratios=np.array([length(skin(part,M))/length(p) for M in m])
   r[phase+'_edge_ratios'][name]=[len(m),round(float(ratios.min()),3),round(float(ratios.max()),3)]
 print(uid,r['base_edge_ratios']['Greet'],r['trial_edge_ratios']['Greet'])
Path('validation174.json').write_text(json.dumps(res,indent=2))
