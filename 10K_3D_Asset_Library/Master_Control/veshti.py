"""Contemporary wrap study. Run with Blender --background -P veshti.py -- output.glb [waist_m length_m pleats]."""
import bpy,sys,math,hashlib,json
from pathlib import Path
from math import sin,cos,pi,exp
args=sys.argv[sys.argv.index('--')+1:];path=Path(args[0]).resolve()
waist,length,pleats=(float(args[1]),float(args[2]),int(args[3])) if len(args)>1 else (.84,1.01,7)
assert .6<=waist<=1.5 and .6<=length<=1.3 and 3<=pleats<=12
bpy.ops.wm.read_factory_settings(use_empty=True)
verts=[];faces=[];uv=[];mats=[]
N=384
rows=sorted(set([i/100 for i in range(101)]+[.026,.032,.036,.051,.055,.061,.064,.069,.974,.981,.986]))
def band(d):
 if .032<=d<.051 or .055<=d<.061 or .064<=d<.069:return 1
 if .026<=d<.032 or .051<=d<.055:return 2
 return 0
for j,t in enumerate(rows):
 for i in range(N+1):
  u=i/N;angle=-.57+(2*pi+1.01)*u
  f=exp(-((u-.926)/.052)**4)
  fold=.011*sin(14*angle+2*t)+.005*sin(23*angle-t)
  r=waist/5.65+.057*(1-t)**.8+.025*exp(-((t-.78)/.17)**2)
  r+=fold*(1-.73*t)+f*(.019+.012*sin((u-.926)*pi*pleats/.056))+.055*u
  r+=.008*exp(-((t-.982)/.02)**2)
  z=.075+length*t+.009*sin(6*angle+.3)*(1-t)**3+.011*t**6*sin(2*angle)
  verts.append((r*sin(angle),-.80*r*cos(angle),z));uv.append((u,t))
  if i and j:
   a=len(verts)-1;faces.append((a-N-2,a-N-1,a,a-1))
   mats.append(band((t+rows[j-1])/2) or band((1-u+.5/N)*2.4) or int(t>.98))
mesh=bpy.data.meshes.new('Continuous pleated cloth');mesh.from_pydata(verts,[],faces);mesh.update()
assert not mesh.validate()
obj=bpy.data.objects.new('Veshti | wrap study',mesh);bpy.context.collection.objects.link(obj)
layer=mesh.uv_layers.new()
for l in mesh.loops:layer.data[l.index].uv=uv[l.vertex_index]
for name,color,metal,rough in [('Unbleached cotton',(.83,.78,.66,1),0,.83),('Gold border',(.82,.46,.09,1),.68,.32),('Maroon accent',(.28,.022,.027,1),0,.61)]:
 m=bpy.data.materials.new(name);m.use_nodes=True;b=m.node_tree.nodes.get('Principled BSDF')
 for k,v in [('Base Color',color),('Metallic',metal),('Roughness',rough)]:b.inputs[k].default_value=v
 mesh.materials.append(m)
for p,i in zip(mesh.polygons,mats):p.material_index=i;p.use_smooth=True
mod=obj.modifiers.new('Cloth edge','SOLIDIFY');mod.thickness=.0012
bpy.ops.export_scene.gltf(filepath=str(path),export_apply=True,export_yup=True)
