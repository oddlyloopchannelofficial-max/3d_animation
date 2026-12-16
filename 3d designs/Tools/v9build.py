"""Build V9 revisions from hash-pinned V8 sources, without changing the input directory."""
from studio import *
from v9audit import glb,digest
import v9motion as motion
from scipy.ndimage import gaussian_filter
import sys,copy
from functools import lru_cache
baseline=json.load(open('Quality Reports/V9_baseline.json'))['assets']
def splits(attributes,f):
 # Split disconnected fans sharing one vertical seam edge along the closed garment wall.
 e=np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1)
 edges,n=np.unique(e,axis=0,return_counts=True)
 for a,b in edges[n>2]:
  incident=np.where(np.isin(f,[a,b]).any(1))[0];todo=set(incident.tolist());components=[]
  while todo:
   comp={todo.pop()};changed=True
   while changed:
    changed=False;neighbours=set(f[list(comp)].ravel())-{a,b}
    for t in list(todo):
     if neighbours.intersection(f[t]):
      todo.remove(t);comp.add(t);changed=True
   components.append(list(comp))
  for component in components[1:]:
   k=len(attributes['POSITION'])
   for name,x in attributes.items():attributes[name]=np.vstack([x,x[[a,b]]])
   for old,new in [(a,k),(b,k+1)]:f[component]=np.where(f[component]==old,new,f[component])
 return attributes,f
def attach(m,arr):
 b=io.BytesIO();Image.fromarray(np.uint8(np.clip(arr,0,255))).save(b,'PNG')
 images=m.j.setdefault('images',[]);tex=m.j.setdefault('textures',[])
 images.append(dict(bufferView=m.view(b.getvalue()),mimeType='image/png'));tex.append(dict(source=len(images)-1))
 return dict(index=len(tex)-1)
@lru_cache(None)
def pattern(kind):
 n=128;y,x=np.mgrid[:n,:n]/n;T=2*pi
 rng=np.random.default_rng(79)
 z=rng.normal(size=(n,n));grain=gaussian_filter(z,.71,mode='wrap')
 h={'pores':grain+.32*gaussian_filter(z,2,mode='wrap'),'cloth':.32*sin(T*x*34)*cos(T*y*41)+grain*.36,
 'wood':.36*sin(T*x*17+1.6*sin(T*y*2)+grain)+grain*.27,'stone':.6*grain+1.2*gaussian_filter(z,3,mode='wrap'),
 'enamel':.13*grain+.16*sin(2*pi*y*16),'fur':gaussian_filter(z,(2.9,.55),mode='wrap')*1.4,
 'hair':.31*sin(T*x*29+sin(T*y*3))+.42*grain,'metal':gaussian_filter(z,(.45,4),mode='wrap')*.55,
 'leaf':.39*cos(T*(x*7+abs(y-.5)*3))+.55*np.exp(-((y-.5)*55)**2)+.14*grain,
 'tread':.36*np.tanh(5*cos(T*(y*15+abs(x-.5)*1.8)))+.18*grain}[kind]
 dx,dy=[np.roll(h,-1,a)-np.roll(h,1,a) for a in (1,0)]
 return unit(np.stack([-.42*dx,.42*dy,np.ones_like(h)],2))*127.5+127.5,h
def revise(row,destination):
 key=row['id'];group=key[:3];code=key[:7];src=Path(row['path']);raw=src.read_bytes()
 assert digest(raw)==baseline[key]['sha256'],key
 g,buf,get=glb(raw);m=Model();m.j=g;m.buf=bytearray(buf);g['asset']['generator']='V9 surface and motion revision'
 i=int(key.split('_')[1]) if group not in ['HUM','HSE'] else 0
 parts=g['meshes'][0]['primitives'];changes=[];cache={}
 def pat(kind):
  if kind not in cache:cache[kind]=attach(m,pattern(kind)[0])
  return cache[kind]
 materials=g['materials']
 for mat in materials:
  name=mat.get('name','');p=mat['pbrMetallicRoughness']
  kind={'HUM':'cloth','CLO':'cloth','BRD':'hair','ANM':'fur','VEH':'enamel','MEC':'metal','OBJ':'enamel','FUR':'wood','HSE':'stone','BLD':'stone','PLT':'leaf','TER':'stone'}[group]
  if name in ['Cambium','Teak','Timber','Cedar','Walnut','Frame']:kind='wood'
  if name in ['Linen','Wool','Twill','Veshti']:kind='cloth'
  if name in ['Hardware','Steel','Metal','Brass','Iron','Copper','Rim']:kind='metal';p['metallicFactor']=.9;p['roughnessFactor']={'Brass':.29,'Iron':.49,'Steel':.34}.get(name,.35)
  if name in ['Glass','Headlight','Taillight','Cornea','Pupil','Iris','Sclera','Glint','Eye']:
   p.update(metallicFactor=0.,roughnessFactor=.19 if name!='Sclera' else .34)
   if name=='Glass':p['baseColorFactor']=[.039,.084,.114,1]
   continue
  if group=='BRD' and name.startswith('Accent'):continue
  if name=='Hair':kind='hair'
  if name=='Complexion':kind='pores';p['roughnessFactor']=.53
  if name=='Tyre':kind='tread'
  if name=='Paint':p.update(metallicFactor=.29,roughnessFactor=.236)
  if name in ['Boot','Hardhat','Hat band','Seal','Trim','Bill','Nose']:kind='pores'
  if group=='ANM' and (i<7 or i>=41):kind='pores'
  if group=='PLT' and kind=='leaf':p['roughnessFactor']=.59
  if group=='OBJ':p['roughnessFactor']=.234 if name=='Thrown glaze' else .41
  if name=='Brick':p['roughnessFactor']=.87
  if name=='Cover':p['roughnessFactor']=.71
  if name=='Enamel':p.update(roughnessFactor=.28,metallicFactor=0.)
  mat['normalTexture']=dict(**pat(kind),scale=.23 if kind in ['pores','enamel','hair'] else .55)
  if 'baseColorTexture' not in p and (group in ['HUM','CLO','VEH','ANM'] or name=='Slip'):
   h=pattern(kind)[1];v=np.clip(245+h*(12 if kind in ['enamel','pores'] else 22),202,255)
   p['baseColorTexture']=attach(m,np.stack([v,v,v],2))
 changes.append('tangent microrelief and PBR tuning')
 for part in parts:
  at=part['attributes'];name=materials[part['material']]['name'];x=get(at['POSITION']);f=get(part['indices']).reshape(-1,3).copy()
  if baseline[key]['degenerate']:
   a,b,c=x[f].transpose(1,0,2);keep=np.linalg.norm(np.cross(b-a,c-a),axis=1)>=1e-12
   if not keep.all():
    f=f[keep];assert len(f);part['indices']=m.acc(f.ravel(),True);changes.append('removed zero-area faces')
  if baseline[key]['nonmanifold_edges']:
   attrs,f=splits({k:get(v) for k,v in at.items()},f)
   if len(attrs['POSITION'])>len(x):
    for k,v in attrs.items():at[k]=m.acc(v,k=='JOINTS_0')
    part['indices']=m.acc(f.ravel(),True);changes.append('separated pinched edge fans')
  if group=='HUM' and name in ['Complexion','Hair','Iris','Sclera']:
   uv=np.c_[x[:,0]+.37*x[:,2],x[:,1]+.23*x[:,2]]*(13 if name=='Complexion' else 7)
   at['TEXCOORD_0']=m.acc(uv)
  if group=='VEH' and name=='Tyre' and g.get('skins'):
   c=np.array([g['nodes'][int(k)+1]['translation'] for k in get(at['JOINTS_0'])[:,0]])
   v=x-c
   at['TEXCOORD_0']=m.acc(np.c_[v[:,0]*2.7,np.arctan2(v[:,1],v[:,2])/pi])
  if group=='HUM' and name=='Iris':
   cen=(x.max(0)+x.min(0))/2;uv=(x[:,:2]-cen[:2])/.013+.5
   at['TEXCOORD_0']=m.acc(uv)
  if group=='CLO' and name in ['Tailored weave','Lining','Fitted textile','Twill','Veshti']:
   # Sub-millimetre seam rumple with applied weights preserved.
   v,norm=(attrs['POSITION'],attrs['NORMAL']) if baseline[key]['nonmanifold_edges'] else (x,get(at['NORMAL']));offset=.00067*sin(v[:,1]*91+v[:,0]*14)*sin(v[:,0]*49+v[:,2]*12)
   at['POSITION']=m.acc(v+norm*offset[:,None]);changes.append('fabric microfolds')
 if group=='HUM':
  y,x=np.mgrid[-1:1:128j,-1:1:128j];r=np.hypot(x,y);t=np.arctan2(y,x)
  fiber=.71+.12*sin(71*t+9*r)+.12*cos(146*t+11*r)+.11*sin(43*t-13*r)
  iris=(np.array([99,61,33])*fiber[:,:,None]*np.clip((1-r[:,:,None])*7,.29,1))
  p=materials[5]['pbrMetallicRoughness'];p.update(baseColorFactor=[1,1,1,1],baseColorTexture=attach(m,iris))
  motion.human(m);changes+=['iris fibres','Greet Inspect Bend']
  if code=='HUM_IND' and key.endswith('001'):changes.append('Walk')
 elif group=='CLO' and len(g['skins'][0]['joints'])==20:
  motion.human(m);changes.append('paired human motion')
 elif group=='VEH' and i<=30:motion.steering(m);changes.append('front steering study')
 elif group=='ANM':motion.animal(m,i)
 elif group=='BRD' and i>6:motion.bird(m,i)
 out=destination/row['path'];m.save(out)
 data=out.read_bytes();j,buf,read=glb(data);pos=[];tris=0
 for q in j['meshes'][0]['primitives']:
  at=q['attributes'];a=read(at['POSITION']);pos.append(a);idx=read(q['indices']);assert idx.max()<len(a);tris+=idx.size//3
  if 'WEIGHTS_0' in at:assert np.allclose(read(at['WEIGHTS_0']).sum(1),1,atol=1e-4)
 for clip in j.get('animations',[]):
  for sampler in clip['samplers']:
   tt=read(sampler['input']).ravel();values=read(sampler['output']);assert len(tt)==len(values) and np.all(np.diff(tt)>0)
   if values.shape[1]==4:assert np.allclose(np.linalg.norm(values,axis=1),1,atol=.0001)
 x=np.vstack(pos)
 r=copy.deepcopy(row);r.update(sha256=digest(data),size=len(data),vertices=len(x),triangles=tris,textures=len(j.get('images',[])),clips=[a['name'] for a in j.get('animations',[])],bounds=[x.min(0).tolist(),x.max(0).tolist()],version=9,geometry_sha256=digest(x[np.lexsort(x.T)].tobytes()),v9_changes=sorted(set(changes)),source_v9='Tools/v9build.py',checks='V9 indices, weights, animation times and quaternion norms. See V9 review before use.')
 return r
if __name__=='__main__':
 dst=Path('../V9');dst.mkdir(exist_ok=True)
 rows=json.load(open('asset_index.json'));models=[r for r in rows if r['format']=='GLB']
 priority='BRD_013 BRD_014 BRD_018 BRD_019 BRD_044 BRD_045 BRD_046 CLO_025 CLO_045 CLO_001'.split()
 order=['HUM','ANM','CLO','BRD','VEH','OBJ','MEC','HSE','BLD','FUR','PLT','TER']
 models.sort(key=lambda r:(-1 if r['id'][:7] in priority else order.index(r['id'][:3]),r['id']))
 for start in range(int(sys.argv[1]),int(sys.argv[2]),10):
  batch=[revise(r,dst) for r in models[start:start+10]]
  (dst/f'{start}.json').write_text(json.dumps(batch,indent=1));print(start,flush=True)
