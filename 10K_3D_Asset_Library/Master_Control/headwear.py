"""Costume study after The Met 1996.100.7. All hidden surfaces and dimensions inferred."""
from math import sin,cos,pi
from pathlib import Path
import bpy,sys,hashlib,json
out=Path(sys.argv[-1]).resolve()
bpy.ops.wm.read_factory_settings(use_empty=True)
def surface(name,color,metal=0,rough=.55):
 m=bpy.data.materials.new(name);m.use_nodes=True
 p=m.node_tree.nodes.get('Principled BSDF').inputs
 p['Base Color'].default_value=(*color,1);p['Metallic'].default_value=metal;p['Roughness'].default_value=rough
 return m
red=surface('Madder red',(.48,.023,.015));saffron=surface('Ochre',(.56,.22,.034));gold=surface('Gilt',(.95,.52,.11),.83,.31)
ivory=surface('Pearls',(.94,.85,.65),.18,.24);jade=surface('Green glass',(.01,.24,.14),.3,.15);brown=surface('Fan',(.3,.115,.027))
def finish(o,m,name):
 o.name=name;o.data.materials.append(m)
 for f in o.data.polygons:f.use_smooth=True
def oval(center,scale,m,name,tilt=0,n=20):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=n,ring_count=n//2,location=center)
 o=bpy.context.object;o.scale=scale;o.rotation_euler.y=tilt;finish(o,m,name)
def band(i,h,w,d,m,tilt):
 N,K=120,16;vs=[];fs=[]
 for j in range(N):
  t=2*pi*j/N
  for k in range(K):
   a=k*2*pi/K;r=1+.0018*sin(44*t)
   vs.append(((w+.009*cos(a))*sin(t)*r,-(d+.009*cos(a))*cos(t)*r,h+.014*sin(a)+tilt*sin(t)+.006*cos(2*t+.45)))
   u=(j+1)%N;v=(k+1)%K
   fs.append((j*K+k,u*K+k,u*K+v,j*K+v))
 mesh=bpy.data.meshes.new('Pleat');mesh.from_pydata(vs,[],fs);mesh.update()
 uv=mesh.uv_layers.new()
 for f in mesh.polygons:
  j,k=divmod(f.index,K)
  for l,(a,b) in zip(f.loop_indices,[(0,0),(1,0),(1,1),(0,1)]):uv.data[l].uv=((j+a)/N,(k+b)/K)
 o=bpy.data.objects.new('Fold',mesh);bpy.context.collection.objects.link(o);finish(o,m,'Fold %02d'%i)
oval((0,0,.084),(.109,.122,.066),red,'Crown',-.18,64)
for i in range(11):
 t=i/10;w=.101+.012*sin(pi*t)-.021*t**5
 band(i,.013+i*.011,w,w+.012,(saffron if i<4 else red),-.019 if i<4 else .029)
band(11,.057,.115,.127,gold,0)
for j in range(64):
 t=j*pi/32
 oval((.126*sin(t),-.138*cos(t),.057+.006*cos(2*t+.45)),(.0036,)*3,ivory,'Seed pearl',n=12)
for j in range(23):
 t=j*2*pi/23
 oval((.061+.027*sin(t),-.133,.137+.038*cos(t)),(.008,.002,.037),brown if j%2 else saffron,'Fan rib',t,16)
oval((.061,-.137,.137),(.01,.005,.012),gold,'Setting')
oval((.061,-.142,.137),(.006,.003,.007),jade,'Cabochon')
for i in range(26):
 t=i/25
 oval((.061*t,-.143,.057+.08*t),(.0016,.0016,.003),gold,'Stem',.65,12)
for j in range(12):
 t=pi*j/6
 oval((.015*sin(t),-.144,.057+.015*cos(t)),(.004,.003,.008),gold,'Rosette',t,12)
oval((0,-.148,.057),(.009,.006,.011),jade,'Center')
bpy.ops.export_scene.gltf(filepath=str(out/'CourtWrap.glb'),export_format='GLB')
b=(out/'CourtWrap.glb').read_bytes()
(out/'wrap.json').write_text(json.dumps([dict(id='CourtWrap',path='CourtWrap.glb',sha256=hashlib.sha256(b).hexdigest(),bytes=len(b))]))
