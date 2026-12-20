"""Procedural static museum studies. Blender 4.3.2. Front faces -Y. Units are metres."""
import bpy,math,sys
from pathlib import Path
from math import pi,sin,cos,sqrt,exp
src,out=map(Path,sys.argv[sys.argv.index('--')+1:])
out.mkdir(exist_ok=True,parents=True)
for id,radius,front,back in [('688282',.165,(294,289,215,600,583),(302,303,224,599,593)),('27942',.181,(301,241,205,600,480),(294,289,243,599,574))]:
 bundi=id=='688282'
 bpy.ops.wm.read_factory_settings(use_empty=True)
 def mat(name,c,metal,rough,img=None):
  m=bpy.data.materials.new(name);m.use_nodes=True;tree=m.node_tree;b=tree.nodes.get('Principled BSDF')
  for k,v in [('Base Color',(*c,1)),('Metallic',metal),('Roughness',rough)]:b.inputs[k].default_value=v
  if img:
   tex=tree.nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(img.resolve()))
   tree.links.new(tex.outputs['Color'],b.inputs['Base Color'])
  return m
 materials=[mat('Face',(1,1,1),.23 if bundi else .38,.46,src/(id+'.jpg')),mat('Lining',(1,1,1),.05,.75,src/(id+'b.jpg')),mat('Bound iron edge',(.13,.076,.032) if bundi else (.058,.047,.045),.78,.33)]
 N=192;K=96;v=[];polys=[];mi=[]
 def surface(x,z,side):
  rho=math.hypot(x,z)
  h=(.042 if bundi else .024)*(1-rho*rho)
  if side: return h-.004-(.014*exp(-(max(abs(x),abs(z))/.303)**10) if bundi else .005)
  if bundi:
   for u,w in [(222,218),(369,224),(220,365),(364,367)]:
    d=math.hypot(x-(u-294)/215,z-(289-w)/215)
    h+=.012*max(0,1-(d/.083)**2)**.55+.0023*exp(-((d-.09)/.008)**2)
  else:
   h+=.026*max(0,1-(rho/.177)**2)**.65+.046*max(0,1-rho/.064)
   for t in (.41,.464,.52,.58,.645,.71,.775,.836,.898,.966):h+=.00145*exp(-((rho-t)/.009)**2)
  return h+.0019*exp(-((rho-.989)/.012)**2)
 def face(f,idx):polys.append(f);mi.append(idx)
 for side in [0,1]:
  start=len(v);v.append((0,-surface(0,0,side),0))
  for j in range(1,K+1):
   for i in range(N):
    t=2*pi*i/N;x=j/K*cos(t);z=j/K*sin(t)
    v.append((x*radius,-surface(x,z,side),z*radius))
    a=start+1+(j-1)*N+i;b=start+1+(j-1)*N+(i+1)%N
    f=(start,a,b) if j==1 else (a-N,a,b,b-N)
    face(f[::-1] if side else f,side)
 for i in range(N):
  a=1+(K-1)*N+i;b=1+(K-1)*N+(i+1)%N
  face((b,a,a+start,b+start),2)
 mesh=bpy.data.meshes.new('Curved shell');mesh.from_pydata(v,[],polys);mesh.update();assert not mesh.validate()
 obj=bpy.data.objects.new('Bundi dhal' if bundi else 'Wrexham buckler',mesh);bpy.context.collection.objects.link(obj)
 for m in materials:mesh.materials.append(m)
 layer=mesh.uv_layers.new()
 for p,s in zip(mesh.polygons,mi):
  p.material_index=s;p.use_smooth=s!=2
  cx,cy,r,w,h=back if s==1 else front
  for j in p.loop_indices:
   idx=mesh.loops[j].vertex_index;x,y,z=v[idx]
   layer.data[j].uv=(((idx-1)%N)/N,float(idx>=start)) if s==2 else ((cx+(-1 if s else 1)*x/radius*r)/w,1-(cy-z/radius*r)/h)
 if not bundi:
  bpy.ops.mesh.primitive_torus_add(major_radius=radius-.002,minor_radius=.002,major_segments=192,minor_segments=12,rotation=(pi/2,0,0))
  bpy.context.object.data.materials.append(materials[2])
  for sign in (-1,1):
   points=[(0,0,1)];fs=[]
   for j in range(1,20):
    t=pi*j/20
    for i in range(32):
     a=1+32*(j-1)+i;b=1+32*(j-1)+(i+1)%32
     points.append((sin(t)*cos(i*pi/16),sin(t)*sin(i*pi/16),cos(t)))
     fs.append((0,a,b) if j==1 else (a-32,a,b,b-32))
     if j==19:fs.append((609,b,a))
   points.append((0,0,-1))
   gm=bpy.data.meshes.new('Grip');gm.from_pydata(points,[],fs);gm.update()
   ul=gm.uv_layers.new()
   for l in gm.loops:
    x,y,z=points[l.vertex_index];ul.data[l.index].uv=(.5+math.atan2(y,x)/(2*pi),.5+.5*z)
   grip=bpy.data.objects.new('Grip',gm);bpy.context.collection.objects.link(grip);grip.location=(sign*.068,.003,sign*.106);grip.name='Surviving grip fragment';grip.scale=(.011,.012,.058);grip.rotation_euler[1]=.47;grip.data.materials.append(materials[2])
 bpy.ops.export_scene.gltf(filepath=str(out/(id+'.glb')),export_image_format='AUTO',export_yup=True)
