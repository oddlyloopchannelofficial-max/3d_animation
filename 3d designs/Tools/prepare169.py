from fit159 import *
j,d=load(Path('uv164.glb'));parts=list(mesh(j,d));p,n,u,b,w,f,t=parts[2]
v=np.zeros((len(p),20));np.add.at(v,(np.arange(len(p))[:,None],b),w)
np.savez('rest169.npz',p=p,f=f.reshape(-1,3),v=v,ms=pose(j,d,'SitStand')[1],mw=pose(j,d,'Walk')[1])
