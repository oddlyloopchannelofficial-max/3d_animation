from show import *
import hashlib,json,struct
from hybrid_render import accessor_data
from collections import Counter
seen=set();records=[]
def digest(b):return hashlib.sha256(b).hexdigest()
for file in sorted(Path(".").rglob("*.glb"),key=lambda x: (not x.stem.startswith("VEH_"),str(x))):
 if not file.stem.startswith(('HUM_','TER_','OBJ_','ANM_','MEC_','CLO_','FUR_','PLT_','BRD_','HSE_','BLD_','VEH_')):continue
 raw=file.read_bytes()
 assert struct.unpack('<4sII',raw[:12])==(b'glTF',2,len(raw))
 g=GLTF2().load(str(file));assert len(g.buffers)==1 and not g.buffers[0].uri
 for img in g.images:
  v=g.bufferViews[img.bufferView];Image.open(io.BytesIO(g.binary_blob()[v.byteOffset:v.byteOffset+v.byteLength])).verify()
 for t in g.textures:assert t.source<len(g.images)
 pts=[];nt=0;small=0
 for mesh in g.meshes:
  for p in mesh.primitives:
   def read(k):return accessor_data(g,getattr(p.attributes,k))
   v=read('POSITION');n=read('NORMAL');uv=read('TEXCOORD_0');pts.append(v)
   assert np.isfinite(np.c_[v,n,uv]).all() and np.allclose(np.linalg.norm(n,axis=1),1,atol=.001)
   f=accessor_data(g,p.indices).reshape(-1,3);nt+=len(f)
   assert len(f)>0 and f.max()<len(v) and len(np.unique(np.sort(f,axis=1),axis=0))==len(f)
   a,b,c=v[f].transpose(1,0,2);area=np.linalg.norm(np.cross(b-a,c-a),axis=1);small+=int((area<1e-12).sum())
   assert p.material<len(g.materials)
   if g.skins:
    assert read('JOINTS_0').max()<len(g.skins[0].joints) and np.allclose(read('WEIGHTS_0').sum(1),1)
 v=np.vstack(pts);bounds=np.array([v.min(0),v.max(0)]);extent=np.ptp(v,axis=0)
 assert extent.max()<300 and extent.min()>.0001 and (abs(bounds[0,1])<.3 or file.stem.startswith('CLO_')) and small==0,(file,small,bounds)
 sig=digest(v.tobytes());assert sig not in seen;seen.add(sig)
 if g.skins:
  s=SkinnedGLB(str(file))
  for clip in g.animations:
   poses=[np.vstack([a[0] for a in s.pose(clip.name,t)]) for t in np.linspace(0,s.animation_duration(clip.name),17)]
   assert np.isfinite(poses).all() and np.allclose(poses[0],poses[-1],atol=1e-5) and np.max(np.abs(np.array(poses)-poses[0]))>.0001,(file,clip.name)
 else:assert len(build_items(str(file)))>0
 cat=file.parent.name;human=cat in ('Indian','American')
 label=file.stem.split('_')[-1]
 rec=dict(id=file.stem,name=file.stem.replace('_',' '),category=cat,path=str(file),format='GLB',size=file.stat().st_size,sha256=digest(raw),vertices=len(v),triangles=nt,materials=len(g.materials),textures=len(g.images),bones=len(g.skins[0].joints) if g.skins else 0,clips=[c.name for c in g.animations],bounds=bounds.tolist(),units='m',up='Y',version=1,dependencies=[],source='HM08 + Tools/people.py' if human else 'Tools/land.py',license='CC0 inputs, original additions' if human else 'original',status='REQUIRES_VISUAL_REVIEW' if human else 'APPROVED_BACKGROUND',preview='Previews/People.jpg' if human else 'Previews/Relief.jpg',limitations='Inspect hair, neck, cuffs and joint weighting before use.' if human else 'Open heightfield. Water and foliage are surface cues only. Use at landscape scale.',checks='GLB bounds indices area UV normal duplicate material image Muse load'+(' weights and 17 poses' if g.skins else ''))
 if cat=='Marine':rec.update(source='Tools/reef.py',preview='Previews/Reef.jpg',limitations='Illustrative marine profiles. Swim in place, add path translation. Thin fin webs. No mouth rig.',status='APPROVED_WITH_LIMITATIONS')
 if cat=='Everyday Objects':rec.update(source='Tools/pottery.py',preview='Previews/Ceramics.jpg',limitations='Turned studio collection. Open seam and separate handle shells. Visual meshes only.',status='APPROVED_BACKGROUND')
 if cat=='Furniture':rec.update(source='Tools/joinery.py',preview='Previews/Furniture.jpg',limitations='Static furniture. Joined by material. Doors and drawers are fixed.',status='APPROVED_BACKGROUND')
 if cat=='Modern Houses':rec.update(source='Tools/homes.py',preview='Previews/Homes.jpg',limitations='Exterior only. Static doors and reflective opaque windows. Upper floors are shells.',status='APPROVED_BACKGROUND')
 if cat=='Trees and Plants':rec.update(source='Tools/grove.py',preview='Previews/Garden.jpg',limitations='Static landscape silhouettes. No wind rig. Leaf webs use reverse faces for Muse.',status='APPROVED_BACKGROUND')
 if file.stem.startswith('CLO_'):rec.update(source='Tools/wardrobe.py',preview='Previews/Clothing.jpg',limitations='Body-specific fit. Match IND_001 for veshti and AME_001 for tee and trousers. Use body masking.',status='REQUIRES_VISUAL_REVIEW',license='CC0 inputs, original additions')
 if cat=='Mechanical Components':rec.update(source='Tools/machines.py',preview='Previews/Mechanics.jpg',limitations='Illustrative only. No engineering tolerances or contact simulation. Spin tracks rotate the whole assembly.',status='APPROVED_WITH_LIMITATIONS')
 if cat=="Buildings":rec.update(source="Tools/civic.py",preview="Previews/Civic.jpg",limitations="Street exteriors, fixed doors and opaque glass. No working interiors.",status="APPROVED_BACKGROUND")
 if cat=="Birds":rec.update(source="Tools/flight.py",preview="Previews/Flight.jpg",limitations="Flight only. Tucked feet omitted. Add world travel, use at distance.",status="APPROVED_WITH_LIMITATIONS")
 if cat=="Historical Houses":rec.update(source="Tools/heritage.py and Licenses/References.md",preview="Previews/Historic.jpg",limitations="Representative reconstruction only. Cosmetic fenestration, exterior shell.",status="APPROVED_BACKGROUND")
 if cat=='Vehicles':rec.update(source='Tools/transit.py',preview='Previews/Fleet.jpg',limitations='Background exteriors. Opaque cabins. Roll is in place. No steering, suspension or door animation.',status='APPROVED_WITH_LIMITATIONS')
 if cat=="Vehicles" and int(file.stem.split("_")[1])>30:rec.update(source="Tools/harbour.py",limitations="Exterior only. Rail stock rolls in place. Watercraft are static, submerge lower hull in scene.")
 records.append(rec)
print(Counter(i['category'] for i in records))
for row in json.loads(Path("materials.json").read_text()):
 assert digest(Path(row["path"]).read_bytes())==row["sha256"]
 records.append(row)
assert len({r["id"] for r in records})==len(records)
assert all(Path(r["preview"]).is_file() for r in records)
Path('asset_index.json').write_text(json.dumps(records,indent=1))
