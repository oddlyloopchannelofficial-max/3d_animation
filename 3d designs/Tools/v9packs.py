"""Recompute periodic microstructure at 512px. No upsampling of existing maps."""
from materials import *
import sys
from scipy.ndimage import gaussian_filter
def shade(maps,N=174):
 # Orthographic UV sphere with tangent normal mapping, dielectric/conductor GGX and two soft sources.
 y,x=np.mgrid[0:N,0:N]/(N-1)*2.13-1.065;y=-y
 z=np.sqrt(np.maximum(0,1-x*x-y*y));n=np.stack([x,y,z],2)
 u=(np.arctan2(x,z)/np.pi+0.5)%1;v=(np.arccos(np.clip(y,-1,1))/np.pi)%1
 def lookup(k):return maps[k][(v*512).astype(int),(u*512).astype(int)]/255.
 al=lookup('BaseColor')**2.2;o,r,m=np.moveaxis(lookup('ORM'),2,0)[:,:,:,None]
 a=lookup('Normal')*2-1;t=unit(np.stack([z,0*x,-x],2));b=np.cross(n,t)
 n=unit(n*a[:,:,2:]+t*a[:,:,:1]+b*a[:,:,1:2])
 nv=np.maximum(n[:,:,2:],.01);f0=.04*(1-m)+m*al
 c=.16*al*o+.06*f0;alpha=np.maximum(.085,r)**2
 for l,w in [([-.65,.64,.44],2.6),([.84,.33,-.31],1.2)]:
  l=unit(np.array(l));h=unit(l+[0,0,1]);nl=np.maximum(n@l,0)[:,:,None];nh=np.maximum(n@h,0)[:,:,None]
  D=alpha**2/(pi*(nh**2*(alpha**2-1)+1)**2);k=(r+1)**2/8
  F=f0+(1-f0)*(1-h[2])**5
  c+=w*nl*((1-m)*al*(1-F)/pi+D*F/(4*(nv*(1-k)+k)*(nl*(1-k)+k)))
 c=(c/(.74+c))**(1/2.2);c[z<=0]=[.098,.125,.161]
 return Image.fromarray(np.uint8(np.clip(c*255,0,255)))
def make(start):
 index=json.load(open('asset_index.json'));rows=json.load(open('materials.json'))
 sheet=Image.new('RGB',(1000,442),'#192029');d=ImageDraw.Draw(sheet);paths=[]
 for j in range(10):
  i=start+j;row=rows[i];name,color,rough,style=catalog.splitlines()[i].split()
  assert row['name']==name
  p=Path(row['path']);maps=tile(i,name,color,rough,style,512)
  # Opposite UV edges get continuous values even for irregular masonry, weaves and directional noise.
  for k,v in maps.items():
   a=v.astype(float)
   for ax in [0,1]:
    w=a.swapaxes(ax,0);diff=(w[-1]-w[0])*.5
    for k0 in range(8):
     f=.5+.5*cos(k0*pi/8);w[k0]+=diff*f;w[-1-k0]-=diff*f
   if k=='Normal':a=(unit(a/127.5-1)+1)*127.5
   maps[k]=np.uint8(np.clip(np.rint(a),0,255))
  orm=maps['ORM'];wrinkle=np.linalg.norm(maps['Normal'][:,:,:2]/127.5-1,axis=2)
  ao=np.clip(255-40*gaussian_filter(wrinkle,2,mode='wrap'),200,255)
  orm[:,:,0]=np.rint(ao);orm[-1]=orm[0];orm[:,-1]=orm[:,0]
  period={'Skin':.085,'Hair':.12,'Fur':.19,'Cotton':.075,'Linen':.09,'Denim':.11,'Leather':.26,'Brick':1.04,'Parquet':1.2,'Mosaic':.6,'Water':2.5,'Cobble':1.8}.get(name,.23 if style in ('plain','basket','rib','twill','strand','plume') else 1.)
  info=dict(tile_metres=period,base_color='sRGB',normal='linear OpenGL +Y',orm='linear R cavity proxy, G roughness, B metallic',muse_fallback=dict(roughness=round(float(orm[:,:,1].mean()/255),4),metallic=int(orm[0,0,2]/255)))
  tmp=p.with_suffix('.pending')
  with zipfile.ZipFile(tmp,'w') as z:
   for k,v in maps.items():
    b=io.BytesIO();Image.fromarray(v).save(b,'PNG');z.writestr(zipfile.ZipInfo(k+'.png'),b.getvalue())
   z.writestr(zipfile.ZipInfo('surface.json'),json.dumps(info))
  with zipfile.ZipFile(tmp) as z:
   assert z.testzip()==None
   for k,v in maps.items():
    assert np.array_equal(v,np.array(Image.open(io.BytesIO(z.read(k+'.png'))))) and np.array_equal(v[0],v[-1]) and np.array_equal(v[:,0],v[:,-1])
  preview=f'Previews/V9_surfaces_{start+1:02}.jpg'
  x=j%5*200;y=j//5*220;sheet.paste(shade(maps),(x+13,y+4));d.text((x+17,y+184),row['id']+'  '+name,fill='#efe4cd')
  tmp.replace(p);paths.append(str(p))
  row.update(resolution=512,source='Tools/v9packs.py',size=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),preview=preview,version=9,material_approval='PENDING_RUNTIME_REVIEW',surface=info,limitations='Tiling surface. Scalar fallback in Muse. No transmission or fibre shading. Scale is an authoring suggestion.')
  next(r for r in index if r['id']==row['id']).update(row)
 sheet.save(preview,quality=95)
 for f,data in [('materials.json',rows),('asset_index.json',index)]:Path(f).write_text(json.dumps(data,indent=1))
 print(json.dumps(paths+[preview,'materials.json','asset_index.json']))
if __name__=='__main__':make(int(sys.argv[1]))
