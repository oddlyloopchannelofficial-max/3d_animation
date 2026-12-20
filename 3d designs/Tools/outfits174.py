from fit159 import *
result={};sheet=Image.new('RGB',(1080,1920))
for row,num in enumerate([29,30,31,32]):
 file=next(Path().glob('CLO_%03d_*.glb'%num))
 host=Path('HUM_IND_005.glb' if num==29 else 'HUM_IND_013.glb')
 j,d=load(host);a,e=load(file)
 assert j['nodes'][1:]==a['nodes'][1:]
 assert np.allclose(array(j,d,j['skins'][0]['inverseBindMatrices']),array(a,e,a['skins'][0]['inverseBindMatrices']))
 body=list(mesh(j,d));garment=list(mesh(a,e));leg=int(num==29)
 r=result[file.stem]=dict(host=host.stem,original=hashlib.sha256(file.read_bytes()).hexdigest())
 for variant in range(2):
  if variant:
   p,n,u,b,w,f,_=garment[leg];tri=f.reshape(-1,3)
   cut={29:1.075,30:.812,31:.635,32:.925}[num]
   keep=p[tri,1].min(1)<cut
   prim=a['meshes'][0]['primitives'][leg];idx=prim['indices']
   prim['indices']=store(a,e,idx,tri[keep].astype(array(a,e,idx).dtype).reshape(-1,1))
   r.update(hidden_triangles=int(sum(~keep)),cut_m=cut)
   if num!=29:
    for k in [2,3]:
     p,n,u,b,w,f,_=garment[k];attrs=a['meshes'][0]['primitives'][k]['attributes']
     s=np.clip((1.005-p[:,1])/(1.005-cut+.015),0,1);s=s*s*(3-2*s)
     p[:,0]*=1+.07*s;p[:,2]=.018+(p[:,2]-.018)*(1+.135*s)
     n[:,0]/=1+.07*s;n[:,2]/=1+.135*s;n/=np.linalg.norm(n,axis=1,keepdims=True)
     for key,val in [('POSITION',p),('NORMAL',n)]:attrs[key]=store(a,e,attrs[key],val)
   k=int(num!=29);p,n,u,b,w,f,t=garment[k];at=a['meshes'][0]['primitives'][k]['attributes']
   extent=p[:,1].max();blend=np.clip((.86*extent-p[:,1])/(.08*extent),0,1)*np.clip((.157*extent-abs(p[:,0]))/(.052*extent),0,1)
   strength=(1-blend[:,None]*np.isin(b,[6,7,8,13,14,15]))
   dense=np.zeros((len(p),20));np.add.at(dense,(np.arange(len(p))[:,None],b),w*strength)
   dense[:,2]+=np.maximum(0,1-dense.sum(1));ids=np.argsort(-dense,axis=1)[:,:4]
   weights=np.take_along_axis(dense,ids,1);weights/=weights.sum(1,keepdims=True)
   at['JOINTS_0']=store(a,e,at['JOINTS_0'],ids.astype(b.dtype))
   at['WEIGHTS_0']=store(a,e,at['WEIGHTS_0'],weights.astype(w.dtype))
   target=Path('outfit%d.glb'%num);write(target,a,e)
   a,e=load(target);garment=list(mesh(a,e));r['trial']=hashlib.sha256(target.read_bytes()).hexdigest()
  visible=body[:1]+body[3:]+garment
  for col,(name,fraction,yaw) in enumerate([('Observe',.45,0),('Walk',.2,.45),('Walk',.7,-1.3),('Greet',.45,-.4),('Bend',.45,1.25),('Inspect',.48,3.1)]):
   t,m=pose(j,d,name)
   sheet.paste(frame(visible,m[int(fraction*(len(t)-1))],1.93 if num==29 else 1.78,yaw),(180*col,240*(row*2+variant)))
sheet.save('outfits174.jpg',quality=94);Path('outfits174.json').write_text(json.dumps(result,indent=2))
