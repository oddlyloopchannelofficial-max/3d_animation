import numpy as np
z=np.load('rest169.npz');p=z['p'];f=z['f'];v=z['v']
def weights(width,height,mix,goal):
 mask=np.clip((width-abs(p[:,0]))/.05,0,1)*np.clip((p[:,1]-.675)/.07,0,1)*np.clip((height-p[:,1])/.055,0,1)*np.clip((p[:,2]-.005)/.045,0,1)
 mat=np.zeros_like(v);mat[:,1]=1-goal;mat[:,9]=goal*np.clip((p[:,0]+.04)/.08,0,1);mat[:,16]=goal-mat[:,9]
 a=v+(mat-v)*(mix*mask[:,None]);ids=np.argsort(-a,1)[:,:4];w=np.take_along_axis(a,ids,1);w/=w.sum(1,keepdims=True)
 return ids,w
if __name__=='__main__':
 from mathutils.bvhtree import BVHTree
 tri=f[(p[f,1].min(1)>.63)&(p[f,2].max(1)>-.01)]
 e=np.unique(np.sort(np.vstack([tri[:,[i,i-1]] for i in range(3)]),axis=1),axis=0)
 lengths=np.linalg.norm(p[e[:,0]]-p[e[:,1]],axis=1);mask=(p[e,1].min(1)>.69)&(lengths>.002);e=e[mask];lengths=lengths[mask]
 m=np.concatenate([z['ms'][[19,23,27,32,38,44,53]],z['mw'][[5,18,27,43,55]]])
 A=np.einsum('tkij,nj->tnki',m[:,:,:3],np.c_[p,np.ones(len(p))])
 results=[]
 for width in [.095,.12,.145]:
  for height in [.90,.94,.99]:
   for mix in [.55,.75,.93,1]:
    for goal in [0,.15,.28,.40,.55,.72]:
     ids,w=weights(width,height,mix,goal);x=np.einsum('tnki,nk->tni',A[:,np.arange(len(p))[:,None],ids],w)
     hits=0
     for X in x[:7]:
      tree=BVHTree.FromPolygons(X,tri,all_triangles=True)
      hits+=sum(1 for i,k in tree.overlap(tree) if i<k and not set(tri[i]).intersection(tri[k]))
     r=np.linalg.norm(x[:,e[:,0]]-x[:,e[:,1]],axis=2)/lengths
     results.append((hits,round(float(r.max()-r.min()*2),4),width,height,mix,goal,round(float(r.min()),3),round(float(r.max()),3)))
 print(sorted(results)[:8])
