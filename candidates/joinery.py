# blender -b -t 2 -P joinery.py -- table_01 ... [final]
from pathlib import Path
exec(Path("studio.py").read_text())
def box(label,pos,size,m,r=.003,taper=1):
 op.mesh.primitive_cube_add(size=1,location=pos);o=b.context.object;o.name=label
 for v in o.data.vertices:
  for j in range(3):v.co[j]*=size[j]*(taper if j<2 and v.co.z<0 else 1)
 uv=o.data.uv_layers.active
 for f in o.data.polygons:
  a,c=sorted([k for k in range(3) if abs(f.normal[k])<.5],key=lambda k:-size[k])
  for l in f.loop_indices:
   p=o.data.vertices[o.data.loops[l].vertex_index].co
   uv.data[l].uv=(.5+.96*p[a]/size[a],.5+.93*p[c]/size[c])
   if label in ('Taper','Post','Door board','Long rail','Return'):
    offset=.12+.76*((len(parts)*.618034)%1)
    uv.data[l].uv=(.5+.94*p[a]/size[a],offset+.2*p[c]/size[c])
 mod=o.modifiers.new('Eased edges','BEVEL');mod.width=r;mod.segments=4
 op.object.modifier_apply(modifier=mod.name)
 o.data.materials.append(m);parts.append(o);return o
def timber(i):
 m=mat('Oiled hardwood',(.3,.1,.06),.36)
 y,x=np.mgrid[:512,:1024];rng=np.random.default_rng(i)
 q=y+.038*x+5*np.sin(x/105+y/67)+14*np.exp(-((x-380)/105)**2-((y-210)/38)**2)
 grain=1+.095*np.sin(q*.45)+.045*np.sin(q*1.6)+.08*np.sin(q*.093)+rng.normal(0,.042,x.shape)
 color=[(.48,.265,.15),(.72,.50,.31),(.36,.215,.165)][i%3]
 im=b.data.images.new('Quarter sawn',1024,512)
 im.pixels.foreach_set(np.dstack([grain[...,None]*color,np.ones_like(x)]).astype('f').ravel());im.pack()
 t=m.node_tree;n=t.nodes.new('ShaderNodeTexImage');n.image=im;t.links.new(n.outputs[0],t.nodes.get('Principled BSDF').inputs[0]);return m
def table():
 X,_,Y=raw['accessors'][0]['max'];x=X-.07;y=Y-.07
 m=timber(int(name[-2:]));brass=mat('Brushed brass',(.62,.31,.09),.27);brass.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value=.94
 box('Top',(0,0,.73),(2*X,2*Y,.055),m,.009)
 for side in [-1,1]:
  box('Long rail',(0,side*y,.65),(2*x-.066,.034,.105),m)
  box('Return',(side*x,0,.65),(.034,2*y-.066,.105),m)
  for end in [-1,1]:
   a=side*x;c=end*y
   box('Post',(a,c,.6375),(.066,.066,.13),m)
   box('Taper',(a,c,.30875),(.066,.066,.5275),m,.002,.64)
   if final:
    box('Shoe',(a,c,.0225),(.04224,.04224,.045),brass,.002)
    box('Collar',(a,c,.5725),(.068,.068,.008),brass,.001)
    for z in (.627,.672):
     box('Peg',(a,c+end*.033,z),(.009,.002,.009),brass,.0008)
   else:box('Foot',(a,c,.0225),(.04224,.04224,.045),m)
exec(Path("cottage.py").read_text())
for row in json.load(open('originals.json')):
 name=row['id']
 if name not in sys.argv:continue
 raw=json.load(open(row['source']));out=Path(name).resolve();out.mkdir(exist_ok=True)
 op.wm.read_factory_settings(use_empty=True);s=b.context.scene;s.render.engine='CYCLES';s.cycles.use_denoising=False;s.render.resolution_percentage=100
 s['pixels']=352 if final else 256
 s['samples']=8 if final else 3
 s['distance']=1.92 if final else 1.25
 s.world=b.data.worlds.new('Studio');s.world.color=(.36,.39,.43)
 op.import_scene.gltf(filepath=str(Path(row['source']).resolve()))
 old=list(s.objects);D=raw['accessors'][0]['max'][0]*2;Dz=.758
 house=name.startswith('cottage')
 if house:
  D=max(D*1.12,5.55);Dz=2*raw['nodes'][1]['translation'][1]+.7
  s['distance']=2.25 if final else 1.25
 op.mesh.primitive_plane_add(size=D*500);b.context.object.data.materials.append(mat('Slate',(.085,.095,.11)))
 op.object.camera_add();cam=s.camera=b.context.object;cam.data.clip_start=.001
 for x,y,z,power in [(-1,-1,1.6,65),(1,.6,1.2,75),(.8,-1,.4,15)]:
  op.object.light_add(type='AREA',location=(D*x,D*y,D*z));o=b.context.object;o.data.energy=power*D**2;o.data.size=D;o.rotation_euler=(Vector((0,0,.4*Dz))-o.location).to_track_quat('-Z','Y').to_euler()
 if not final:render('before')
 for o in old:b.data.objects.remove(o,do_unlink=True)
 parts=[]
 if house:cottage()
 else:table()
 if final:
  op.object.select_all(action='DESELECT')
  for o in parts:
   bm=bmesh.new();bm.from_mesh(o.data);assert all(e.is_manifold and e.is_contiguous for e in bm.edges);bm.free();o.select_set(True)
  op.export_scene.gltf(filepath=str(out/(name+'.glb')),use_selection=True)
  (out/'mesh.json').write_text(json.dumps(dict(parts=len(parts),nonmanifold_edges=0)))
 render('after' if final else 'draft');render('close' if final else 'draft_close')
 clay=mat('Clay',(.52,.49,.46))
 for o in parts:o.data.materials[0]=clay
 render('clay' if final else 'draft_clay')
