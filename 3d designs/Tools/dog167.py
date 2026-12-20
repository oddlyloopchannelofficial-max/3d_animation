from fit159 import *
j,d=load(Path('ANM_007_Dog.glb'));parts=list(mesh(j,d))
t,m=pose(j,d,'Walk')
print(t.shape,m.shape,j['skins'][0]['joints'])
samples={}
for k in [7,10,13,16]:
 ii=j['skins'][0]['joints'].index(k);pts=[]
 for part in parts:
  mask=(part[3][:,0]==ii)&(part[0][:,1]<.006)
  if mask.any():
   q=tuple(x[mask] for x in part[:5])+(None,None)
   pts.append(np.array([skin(q,M) for M in m]))
 v=np.concatenate(pts,axis=1)
 y=v[:,:,1].min(1);z=v[:,:,2].mean(1);x=v[:,:,0].mean(1)
 samples[k]=(y,z,x)
 active=np.where(y<.001)[0]
 print(k,y.min(),y.max(),[(a[0],a[-1],-np.polyfit(t[a],z[a],1)[0]) for a in np.split(active,np.where(np.diff(active)>1)[0]+1) if len(a)>1])
rows=[];xx=[];zz=[]
for k,(y,z,x) in samples.items():
 # Join support intervals crossing the loop. Last key duplicates the first.
 active=np.where(y[:-1]<.00025)[0]
 groups=np.split(active,np.where(np.diff(active)>1)[0]+1)
 if groups[0][0]==0 and groups[-1][-1]==len(t)-2:groups=[np.r_[groups[-1],groups[0]+len(t)-1]]+groups[1:-1]
 for g in groups:
  if len(g)<4:continue
  a=g%(len(t)-1);time=t[a]+(g//(len(t)-1))*float(t[-1])
  rows.append((k,time,x[a],z[a],y[a]));xx.extend(time-time.mean());zz.extend(z[a]-z[a].mean())
speed=float(-np.dot(xx,zz)/np.dot(xx,xx));print(speed)
report=dict(speed_m_s=speed,cycle_s=float(t[-1]),forward='+Z glTF',distance_m=speed*float(t[-1]),stance=[])
for k,time,x,z,y in rows:
 report['stance'].append(dict(joint=j['nodes'][k]['name'],samples=len(x),stationary_drift_mm=float(1000*np.ptp(z)),travel_drift_mm=float(1000*np.ptp(z+speed*time)),lateral_mm=float(1000*np.ptp(x)),min_y_mm=float(y.min()*1000),max_y_mm=float(y.max()*1000)))
assert len(report['stance'])==4
Path('dog167.json').write_text(json.dumps(report,indent=2))
