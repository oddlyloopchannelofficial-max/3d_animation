"""Periodic PBR study tiles. Rebuild with a larger N for higher resolution."""
from mesh import *
from PIL import ImageDraw
from scipy.ndimage import map_coordinates,gaussian_filter
from scipy.spatial import cKDTree
import hashlib,zipfile
from numpy import sin,cos,pi,abs,exp
catalog="""Skin b17a59 58 pores
Hair 36261f 48 strand
Cotton e4dcc9 85 plain
Linen c6ad85 81 plain
Denim 365578 78 twill
Canvas b6a47e 89 basket
Leather 76442a 46 hide
Wool 938a7f 92 twill
Fur 906549 87 strand
Scales 517d76 34 scale
Feather 2d575f 53 plume
Oak b88752 57 grain
Bark 614533 92 bark
Leaf 54803b 53 plume
Grass 61733d 89 strand
Granite 86807c 68 fleck
Brick 9e503b 87 masonry
Adobe b78d68 92 masonry
Concrete 98978b 86 pores
Plaster e9dfcd 89 pores
Soil 755338 94 fleck
Sand dcc191 84 ripple
Gravel 898379 85 cells
Asphalt 42434a 84 fleck
Terracotta c46643 69 roof
Water 37758b 12 ripple
FrostedGlass b4cfce 39 pores
Steel a5a9ac 32 brushed
Aluminium c6c8cb 26 brushed
Copper c47a50 36 hammered
Iron 666060 59 hammered
Rubber 353434 72 tread
Polymer 2a6672 42 pores
Stoneware aac5bc 28 fleck
CarPaint 983929 22 fleck
Hemp a38c64 88 basket
OldTeak 70462e 75 grain
Travertine cab195 61 grain
Marble dbdbd1 24 vein
Slate 52606d 63 vein
Parquet 9c6a45 51 boards
Cobble 786753 88 cells
Sandstone c18660 79 vein
Rattan b58c55 71 basket
Corduroy 925830 82 rib
Velvet 6e293c 93 strand
Brass c9a35e 35 brushed
Bronze 99703b 45 hammered
Porcelain f5efe5 18 pores
Mosaic 477f84 38 masonry"""
def tile(i,name,color,rough,style,N=256):
 rng=np.random.default_rng(1500+i);y,x=np.mgrid[:N,:N]/N;T=2*pi
 def noise(n,m=None):
  m=m or n
  return map_coordinates(rng.normal(size=(n,m)),[y*n,x*m],order=3,mode='grid-wrap')
 a,b,c,d=noise(4),noise(13),noise(47),noise(130);grain=rng.normal(size=x.shape)
 h=.16*a+.09*b+.055*c+.035*d+.02*grain
 al=h*.46;strength=.65;metal=int(name in ['Steel','Copper','Aluminium','Iron','Brass','Bronze'])
 if style in ['hide','cells','hammered']:
  count={'hide':760,'cells':110 if name=='Cobble' else 980,'hammered':360}[style]
  dist,idx=cKDTree(rng.random((count,2)),boxsize=1).query(np.stack([x,y],2),k=2)
  edge=np.tanh((dist[:,:,1]-dist[:,:,0])*np.sqrt(count)*6)
  h=h*.35+(.4*edge if style!='hammered' else dist[:,:,0]*16)
  al=.15*h+rng.normal(0,.075,count)[idx[:,:,0]]-.16*(1-edge)
 elif style in ['plain','twill','basket','rib']:
  n={'Cotton':42,'Denim':48,'Linen':32,'Canvas':22,'Wool':24,'Hemp':17,'Rattan':10,'Corduroy':21}[name]
  X,Y=x*n+.035*a,y*n+.035*b;u,v=sin(T*X),sin(T*Y)
  switch=np.tanh(5*(sin(pi*X)*sin(pi*Y) if style=='plain' else cos(T*(X+Y)/3) if style=='twill' else cos(T*X)*sin(T*Y)))
  h=.23*(u*(1+switch)+v*(1-switch))+.07*d+.025*grain
  if style=='rib':h=.4*u+.06*d
  al=.32*h+.06*noise(4,n)+.035*grain
 elif style in ['plume','scale','tread','roof']:
  u=abs((x*4)%1-.5);q=y*12+u*(1.7 if style=='plume' else -.69)
  h={'plume':.25*cos(T*q)+.35*exp(-90*u*u),'scale':.34*cos(T*(y*10+.34*cos(x*T*9)))+.25*sin(x*T*9),'tread':.38*np.tanh(sin(T*q)*6),'roof':.42*cos(x*T*9)+.32*((y*6)%1)}[style]+.025*c
  al=.28*h+.035*b
 elif style=='masonry':
  nx,ny={'Adobe':(3,7),'Mosaic':(12,12),'Brick':(4,8)}[name]
  Y=y*ny+.014*b;X=x*nx+(.5*(np.floor(Y)%2) if name!='Mosaic' else 0)+.009*c
  seam=np.minimum(np.minimum(X%1,1-X%1)*ny/nx,np.minimum(Y%1,1-Y%1))
  m=np.tanh(seam*23);h=m*.46+h*.6;al=.22*h-.09+.4*(1-m)+rng.normal(0,.1,(ny,nx))[np.floor(Y).astype(int)%ny,np.floor(X).astype(int)%nx]
 elif style in ['grain','bark','boards','strand','brushed']:
  X=x+.024*a+.004*b
  f=sin(T*X*(14+i%6)+1.4*b)
  h=.22*f+.19*noise(5,78)+.07*c
  if style=='strand':h=noise(8,170)*.13+.03*grain+.14*f
  if style=='brushed':h=noise(3,200)*.056+.014*grain
  if style=='boards':h-=.57*((x*6%1<.035)|((y*2+np.floor(x*6)*.5)%1<.016))
  al=h*(.28 if style=='brushed' else .5)+.046*a
 elif style=='ripple':
  h=.25*sin(T*(y*8+.45*a))+.09*sin(T*(y*17+x*3+.2*b))+.06*c
  al=.15*h
 elif style=='vein':
  line=exp(-9*abs(a+.24*b+.071*c+.025*d))
  h=.13*h-.07*line;al=.085*a-.33*line+.04*c
 elif style=='fleck':
  h=.42*h+.074*grain
  al=.45*h-.29*(d>1.54)+.21*(c>1.46)
  if name in ['CarPaint','Stoneware']:h*=.12;al*=.42
 else:
  h=.44*h+.05*d-.12*(c>1.63);al=h*.31
  if name in ['Porcelain','Skin','Polymer','FrostedGlass']:h*=.23;al*=.48
 dx,dy=[np.roll(h,-1,j)-np.roll(h,1,j) for j in (1,0)]
 normal=unit(np.stack([-dx*strength,dy*strength,np.ones_like(x)],2))
 base=np.clip(rgb(color)*(1+al[:,:,None]),0,1)
 orm=np.stack([np.ones_like(x),np.clip(int(rough)*.01-.09*h,.04,1),np.full_like(x,metal)],2)
 return {k:np.rint(v*255).astype('uint8') for k,v in zip(['BaseColor','Normal','ORM'],[base,.5+.5*normal,orm])}
if __name__=='__main__':
 out=Image.new('RGB',(1200,1780),'#162029');draw=ImageDraw.Draw(out);records=[]
 folder=Path('Materials and Textures');folder.mkdir(exist_ok=True)
 for i,line in enumerate(catalog.splitlines()):
  name,color,rough,style=line.split();key='MAT_%03d'%(i+1);path=folder/(key+'_'+name+'.zip')
  maps=tile(i,name,color,rough,style)
  with zipfile.ZipFile(path,'w') as z:
   for label,arr in maps.items():
    b=io.BytesIO();Image.fromarray(arr).save(b,'PNG');z.writestr(zipfile.ZipInfo(label+'.png'),b.getvalue())
  with zipfile.ZipFile(path) as z:
   assert z.testzip() is None
   for label,arr in maps.items():assert np.array_equal(np.asarray(Image.open(io.BytesIO(z.read(label+'.png')))),arr)
  x=i%6*200;y=i//6*198
  out.paste(Image.fromarray(maps['BaseColor']).resize((194,167)),(x,y));draw.text((x+4,y+172),key+'  '+name,fill='white')
  records.append(dict(id=key,name=name,category=str(folder),path=str(path),format='ZIP / PNG',size=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),textures=3,resolution=256,source='Tools/materials.py',seed=1500+i,version=1,license='original',dependencies=[],preview='Previews/Swatches.jpg',status='REQUIRES_VISUAL_REVIEW',limitations='Surface tile only, no transmission, subsurface or fiber shader. PNG round-trip checked.'))
 out.save('Previews/Swatches.jpg',quality=92)
 Path('materials.json').write_text(json.dumps(records,indent=1))
