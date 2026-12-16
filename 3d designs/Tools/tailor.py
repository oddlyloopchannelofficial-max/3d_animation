"""Fitted wardrobe study. Use only on the indicated host and mask covered regions."""
from studio import *
def tailor(key):
 i=int(key[-3:]);m=make(key)
 short=i in [2,4,5,6,11,12,13,15,17,23,34,35,37,47]
 host='HUM_IND_'+('003' if short else '013')
 b=Path('Humans/Indian/'+host+'.glb').read_bytes();n=struct.unpack_from('<I',b,12)[0];g=json.loads(b[20:20+n]);data=b[28+n:]
 def read(j):
  a=g['accessors'][j];v=g['bufferViews'][a['bufferView']]
  return np.frombuffer(data,'<f4' if a['componentType']==5126 else '<u2',offset=v['byteOffset'],count=v['byteLength']//(4 if a['componentType']==5126 else 2)).reshape(a['count'],-1)
 m.j['asset']['extras'].update(host=host,license='CC0 inputs, original tailoring',limitations='Host specific. Hide covered body and default clothes. Cloth simulation and intersections require review.')
 bones=[]
 for j in g['skins'][0]['joints']:
  parent=next((k-1 for k,x in enumerate(g['nodes']) if j in x.get('children',[])),-1)
  bones.append((g['nodes'][j]['name'],parent,np.array(g['nodes'][j]['translation'])+(bones[parent][2] if parent>=0 else 0)))
 m.rig(bones)
 parts={p['material']:p for p in g['meshes'][0]['primitives']}
 def info(mid):
  p=parts[mid];return [read(p['attributes'][k]) for k in ('POSITION','JOINTS_0','WEIGHTS_0','TEXCOORD_0')]+[read(p['indices']).reshape(-1,3)]
 pts,jj,ww=[np.vstack(x) for x in zip(*[info(k)[:3] for k in [7,1,8]])];tree=cKDTree(pts)
 def bind(v):
  q=tree.query(v)[1];return jj[q],ww[q]
 palette='304659 a85037 247675 8d364b 72948b 663540 c68b50 344f76 55768c'.split()
 col={2:'f8ebcf',3:'eee2cb',4:'387b87',6:'eee9dc',11:'a12850',12:'94254b',13:'197666',20:'355379',23:'364d6b',27:'435769',28:'eeeef0',30:'f8f7ef',31:'dee7eb',32:'242d43',33:'bccdd7',34:'f1e3be',35:'e9d5ab',37:'685347',38:'4b423d',39:'45365f',43:'4e3740',46:'e4a32a'}.get(i,palette[i%len(palette)])
 cloth=fabric(m,'Tailored weave',col,i,'check' if i in [4,5,18,36] else 'stripe' if i in [9,15,32,38,40] else 'weave')
 gold=m.mat('Woven edging','d7ad64' if i<16 or 34<=i<=42 else 'bdb8a7',.51)
 dark=m.mat('Piping','302931');lining=fabric(m,'Lining','34445a' if i>=20 else 'e5cca1',151+i)
 def fitted(mid,mat,scale=1,cut=0):
  v,j,w,uv,f=info(mid);v=v.copy();v[:,2]*=scale;v[:,0]*=1+.33*(scale-1)
  if cut:f=f[(v[f,1].min(1)>cut)]
  if mid==7 and i in (6,37,23):f=f[np.max(abs(v[f,0]),1)<(.174 if i==23 else .207)]
  if mid==8:v[:,1]*=.26 if i==47 else .72
  if mid==1:v[:,0]+=np.sign(v[:,0])*.002*sin(v[:,1]*38+i)
  edges=np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]);_,idx,c=np.unique(np.sort(edges,1),axis=0,return_index=True,return_counts=True)
  a,b=edges[idx[c==1]].T;N=len(v);inner=v.copy();inner[:,[0,2]]*=.987
  ff=np.vstack([f,f[:,::-1]+N,np.c_[b,a,a+N],np.c_[a+N,b+N,b]])
  both=np.vstack([v,inner]);tr=cKDTree(both)
  m.part(both,ff,mat,np.vstack([uv,uv]),lambda q:(np.vstack([j,j])[tr.query(q)[1]],np.vstack([w,w])[tr.query(q)[1]]))
 def wrap(bottom,top,wide,mat,fold=.035):
  def row(y):
   t=(y-bottom)/(top-bottom);return [0,y,.017,.155+(1-t)*.028,.181+(wide-.181)*(1-t)**.72]
  sweep(m,[row(y) for y in np.linspace(bottom,top,9)],mat,bind,1,36,81,fold)
  for y in [bottom+.012,top-.025]:
   r=row(y);r[3]+=.003;r[4]+=.003
   sweep(m,[r,[0,y+.012,.017,*r[3:]]],gold,bind,1,3,81,fold)
 if i in [47,49]:
  fitted(8,dark,1.035)
  for side in [-1,1]:
   for z in ([.07,.137] if i==47 else [.07,.09,.11,.13]):
    cord(m,[[side*.133,.035,z],[side*.18,.075 if i==47 else .099,z],[side*.228,.037,z]],.012 if i==47 else .003,cloth,bind)
 elif i in [5,15,11,13]:
  if i in (11,13):wrap(.075 if i==11 else .115,1.02,.265 if i==11 else .248,cloth);fitted(7,lining,1.04,1.092)
  u,t=np.meshgrid(np.linspace(-1,1,41),np.linspace(0,1,61))
  x=.135+u*(.062 if i==5 else .147);y=1.43-.63*abs(2*t-1)**1.6;z=.029+.162*np.tanh(9*(.5-t))+.008*cos(u*24)
  if i in (11,13):x-=.31*np.maximum(0,1-2*t)**1.5;y+=.15*np.maximum(0,1-2*t)
  p=np.stack([x,y,z],2);surface(m,p,cloth,bind)
  for k in [1,-2]:cord(m,p[::5,k],.005,gold,bind)
 elif i in [2,3,4,34]:
  wrap({2:.504,3:.114,4:.19,34:.426}[i],1.031,.242+i*.0008,cloth,.052 if i==3 else .024)
  if i in [3,34]:wrap(.45 if i==3 else .57,1.04,.254,lining,.061)
 else:
  if i in [10,14,20,23,27,30,31,32,33,38,41,42]:fitted(1,cloth if i in [20,23,27,32,38] else lining,1+.002*i)
  if i not in (20,38):
   fitted(7,cloth,1.018+i*.0025,1.093 if i==12 else 0)
   hem={9:.72,10:.68,14:.602,28:.55,30:.63,31:.69,32:.796,35:.48,39:.113,40:.615,41:.57,42:.36,43:.44,44:.831,46:.407}.get(i)
   if hem:wrap(hem,1.04,.211+(1-hem)*.074,cloth,.015 if i<34 else .033)
   if i not in (6,12,23,35):
    for s in [-1,1]:
     cord(m,[[s*.103,1.39,.061],[s*.077,1.332,.12],[s*.016,1.249,.157]],.014 if i in [32,37,43] else .008,lining,bind)
    for y in np.linspace(1.234,.99,5):oval(m,[0,y,.163-(1.23-y)*.08],[.006,.006,.004],gold,bind)
   if i in [23,27,28,30,31,44,46]:
    for s in [-1,1]:
     cord(m,[[s*.05,1.24,.157],[s*.091,1.236,.151],[s*.131,1.23,.123]],.005,gold,bind)
   if i in [39,40,41,42,35]:wrap(.946,1.021,.195,dark,.009)
 for a in g['animations']:
  import copy
  clip=copy.deepcopy(a)
  for t in clip['samplers']:
   for k in ('input','output'):t[k]=m.acc(read(t[k]))
  m.j.setdefault('animations',[]).append(clip)
 m.save(target(key))
