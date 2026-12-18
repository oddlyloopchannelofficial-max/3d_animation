# Run from candidates: blender -b -t 2 -P build.py -- draft or final
import bpy as b, math, json, sys, numpy as np, bmesh
from pathlib import Path
from mathutils import Vector
from math import sin,cos,pi
op=b.ops
final='final' in sys.argv
def mat(name,color,rough=.5):
 m=b.data.materials.new(name);m.use_nodes=True
 p=m.node_tree.nodes.get("Principled BSDF")
 p.inputs['Base Color'].default_value=(*color,1);p.inputs['Roughness'].default_value=rough
 return m
def finish(i):
 m=mat('Wheel thrown '+name,(1,1,1))
 t=m.node_tree;p=t.nodes.get('Principled BSDF')
 rng=np.random.default_rng(i)
 h,w=512,1024
 y,x=np.mgrid[:h,:w];v=y/h;u=x/w
 n=rng.normal(size=x.shape)
 bands=np.sin(490*v+0.8*np.sin(2*pi*u)+.25*n)
 c=np.array([(.72,.345,.20),(.14,.46,.46),(.86,.79,.65)][i])
 col=c*((1+.035*n+.024*bands+.035*np.sin(18*pi*u+np.sin(v*12)))[...,None])
 rough=[.76,.21,.32][i]+.035*n
 if final:
  edge=v+.005*np.sin(16*pi*u)+.002*n
  mask=edge<[.08,.155,.14][i]
  col[mask]=(.55,.32,.22);rough[mask]=.78
  col[n>2.62]*=.35
  a=[.72,.81,.68][i]
  stripe=(abs(v-a)<.009)|(abs(v-a+.037)<.004)|(v>.978)
  if i==0:stripe|=abs(v-.61-.03*np.sin(36*pi*u))<.006
  col[stripe]=[(.31,.145,.095),(.72,.55,.31),(.19,.27,.32)][i]
 if final:
  # The inner wall has its own slip. Avoid painting the exterior foot and banding through the body.
  inside=np.array([(.59,.28,.16),(.19,.53,.53),(.88,.815,.70)][i])*(1+.021*n[...,None]+.01*bands[...,None])
  gloss=[.75,.17,.255][i]+.018*n
  inside[n>2.84]*=.51
  inside[v>.978]=col[v>.978];gloss[v>.978]=rough[v>.978]
  col=np.concatenate((col,inside[::-1]));rough=np.concatenate((rough,gloss[::-1]));h*=2
  for arr in (col,rough):arr[:,-1]=arr[:,0]
 for label,arr,slot in [('Slip',col,'Base Color'),('Finish',np.repeat(rough[...,None],3,2),'Roughness')]:
  im=b.data.images.new(name+label,w,h)
  if slot=='Roughness':im.colorspace_settings.name='Non-Color'
  im.pixels.foreach_set(np.dstack([arr.clip(0,1),np.ones((h,w))]).astype('f').ravel());im.pack()
  node=t.nodes.new('ShaderNodeTexImage');node.image=im;node.extension='EXTEND'
  t.links.new(node.outputs[0],p.inputs[slot])
 return m
def pot(i,profile):
 P=np.array(profile,float);H=P[:,1].max()
 if final:
  r=P[1,0];P=np.vstack(([[0,H*.009],[.76*r,H*.009],[.79*r,0]],P[1:]))
 for _ in range(3):
  P=np.vstack((P[0],np.stack((.75*P[:-1]+.25*P[1:],.25*P[:-1]+.75*P[1:]),1).reshape(-1,2),P[-1]))
 peak=int(P[:,1].argmax())
 # Reserve UV area for near-horizontal surfaces at the interior floor and recessed base.
 arc=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
 vmap=.5*P[:,1]/P[peak,1]
 vmap[:peak+1]=.94*vmap[:peak+1]+.03*arc[:peak+1]/arc[peak]
 vmap[peak:]=.5+.5*(arc[peak:]-arc[peak])/(arc[-1]-arc[peak])
 N=160;verts=[];faces=[];rings=[]
 for r,z in P:
  row=[]
  for j in range(N if r else 1):
   a=2*pi*j/N;R=r*(1+.0018*sin(3*a+z/H*4)+.0012*sin(150*z/H))
   row.append(len(verts));verts.append((R*cos(a),R*sin(a),z))
  rings.append(row)
 for A,B in zip(rings,rings[1:]):
  for j in range(N):
   k=(j+1)%N;faces.append(list(dict.fromkeys([A[j%len(A)],A[k%len(A)],B[k%len(B)],B[j%len(B)]])))
 me=b.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update()
 uv=me.uv_layers.new()
 for f in me.polygons:
  f.use_smooth=True;j=f.index%N
  for l in f.loop_indices:
   idx=me.loops[l].vertex_index
   ring=0 if idx==0 else len(P)-1 if idx==len(verts)-1 else 1+(idx-1)//N
   uv.data[l].uv=((j+(.5 if idx in (0,len(verts)-1) else int((idx-1)%N!=j)))/N, .001+.998*vmap[ring] if final else .002+.996*verts[idx][2]/H)
 ob=b.data.objects.new(name,me);b.context.collection.objects.link(ob);me.materials.append(finish(i))
 bm=bmesh.new();bm.from_mesh(me);assert all(e.is_manifold and e.is_contiguous for e in bm.edges) and bm.calc_volume(signed=True)>0
 return dict(triangles=sum(len(f.verts)-2 for f in bm.faces),volume_m3=bm.calc_volume(),nonmanifold_edges=0)
def render(tag):
 close='close' in tag
 s.render.resolution_x=s.render.resolution_y=s.get('pixels',480 if final and tag!='before' else 352)
 s.cycles.max_bounces=3;s.cycles.samples=s.get('samples',16 if final else 6)
 target=Vector((0,0,Dz*(.78 if close else .47)))
 cam.location=target+Vector((.65,-1,.55 if close else .58)).normalized()*D*(s.get('distance',1.72) if close else 2.85)
 cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
 s.render.filepath=str(out/(tag+'.png'));op.render.render(write_still=True)
