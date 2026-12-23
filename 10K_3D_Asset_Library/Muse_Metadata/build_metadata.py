import json, csv, pathlib, re, hashlib, gzip, base64, struct, collections, io, datetime, urllib.parse, concurrent.futures,argparse
from PIL import Image
P=pathlib.Path
ap=argparse.ArgumentParser();ap.add_argument('--workspace',type=P,default=P('/workspace/scratch/9f37d0e34031'));ap.add_argument('--base',type=P);ap.add_argument('--out',type=P,default=P('staging/Muse_Metadata'));ap.add_argument('--source-commit',default='43ed7750e2250c94478865b6ac1b6955195bef2b');ap.add_argument('--date',default='2026-12-23');ap.add_argument('--sample-readbacks',type=P,default=P('sample_readbacks.json'));args=ap.parse_args()
ROOT=args.workspace;BASE=args.base or ROOT/'batch108/master_staged';OUT=args.out;PARENT=args.source_commit
OWNER='oddlyloopchannelofficial-max'
UNKNOWN='UNKNOWN'; PENDING='PENDING_VALIDATION'
def read(p): return json.loads(P(p).read_text())
def write(p,x): p=OUT/p; p.parent.mkdir(parents=True,exist_ok=True); p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def jl(p,rows):
 p=OUT/p;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(''.join(json.dumps(x,ensure_ascii=False,separators=(',',':'))+'\n' for x in rows))
def sha(b):return hashlib.sha256(b).hexdigest()
def first(*v):return next((x for x in v if x is not None and x!='' and x!=[] and x!='UNKNOWN'),UNKNOWN)
a=read(BASE/'asset_index.json'); catalog=read(BASE/'Master_Control/MASTER_ASSET_INDEX.json'); b={x['id']:x for x in catalog}; quality=read(BASE/'Master_Control/QUALITY_TRACKER.json'); license_reg=read(BASE/'Master_Control/LICENSE_REGISTRY.json'); manifest=read(BASE/'Master_Control/MASTER_MANIFEST.json'); checkpoint=read(BASE/'resume_checkpoint.json')
assert len(a)==checkpoint['actual_downloaded'] and len({x['asset_id'] for x in a})==len(a)
ids={x['asset_id'] for x in a}; assert ids <= b.keys()
assert all(x['sha256']==b[x['asset_id']]['primary_sha256'] for x in a)
assert all(x['asset_id'] in quality for x in a)
assert all(x['asset_id'] in manifest for x in a)
# Independently retrieve original sample payloads already fetched from exact remote revisions.
sample_info=read(args.sample_readbacks) if args.sample_readbacks.exists() else []; sample_results=[]; remote_dir=P('sample_originals');remote_dir.mkdir(exist_ok=True)
for rr in sample_info:
 r=next(x for x in a if x['asset_id']==rr['id']); errs=list(rr['errors']); good=[]
 for f in r['files']:
  try:
   found=[x for x in rr['files'] if x['original']==f['path']]
   parts=f.get('package',{}).get('parts') or ([f['package']] if 'package' in f else [f]); assert len(found)==len(parts)
   rawparts=[]
   for p,x in zip(parts,found):
    assert x['part']==p['path'];raw=base64.b64decode(''.join((args.sample_readbacks.parent/(x['base']+'.'+str(k))).read_text().strip() for k in range(x['chunks'])))
    assert len(raw)==p['bytes'] and sha(raw)==p['sha256'];rawparts.append(raw)
   data=b''.join(rawparts)
   if 'package' in f:
    assert sha(data)==f['package']['sha256'] and len(data)==f['package']['bytes'];data=gzip.decompress(data)
   assert len(data)==f['bytes'] and sha(data)==f['sha256']
   dest=remote_dir/r['asset_id']/f['path'];dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data);good.append(f['path'])
  except Exception as e: errs.append({'file':f['path'],'error':str(e) or 'verification assertion failed'})
 sample_results.append(dict(id=r['asset_id'],category=r['category'],commit=r['revision'],verified_files=good,expected_files=len(r['files']),status='PASS' if not errs and len(good)==len(r['files']) else 'FAIL',errors=errs))
print('remote sample results',collections.Counter(x['status'] for x in sample_results),flush=True)
# Hash original binaries that already exist locally; never modify them.
wanted={x['sha256'] for x in a}; local={}
files=[p for p in ROOT.rglob('*') if p.is_file() and p.suffix.lower() in {'.glb','.gltf','.obj','.stl','.fbx','.blend'} and 'master_staged' not in p.parts and 'staging' not in p.parts]
def fingerprint(p):
 try:return sha(p.read_bytes()),p
 except OSError:return None,p
with concurrent.futures.ThreadPoolExecutor(max_workers=12) as e:
 for h,p in e.map(fingerprint,files):
  if h in wanted:local.setdefault(h,p)
print('original binaries matched by SHA',len(local),flush=True)
def parse_gltf(p):
 raw=p.read_bytes()
 if p.suffix.lower()=='.glb':
  magic,version,n=struct.unpack_from('<4sII',raw);assert magic==b'glTF' and version==2 and n==len(raw)
  l,t=struct.unpack_from('<II',raw,12);assert t==0x4e4f534a;d=json.loads(raw[20:20+l]);binary=b''
  pos=20+l
  while pos+8<=len(raw):
   l,t=struct.unpack_from('<II',raw,pos);pos+=8
   if t==0x004e4942:binary=raw[pos:pos+l]
   pos+=l
 else:d=json.loads(raw);binary=b''
 meshes=d.get('meshes',[]); ac=d.get('accessors',[]); prim=[x for m in meshes for x in m.get('primitives',[])]; modes=collections.Counter(x.get('mode',4) for x in prim)
 # Positions are accessor counts; do not equate with Blender evaluated vertices.
 positions=sum(ac[x['attributes']['POSITION']]['count'] for x in prim if 'POSITION'in x.get('attributes',{}))
 def tris(x):
  mode=x.get('mode',4); n=ac[x['indices']]['count'] if 'indices' in x else ac[x['attributes']['POSITION']]['count'] if 'POSITION' in x.get('attributes',{}) else 0
  return n//3 if mode==4 else max(0,n-2) if mode in (5,6) else 0
 im=[]
 for i,x in enumerate(d.get('images',[])):
  entry={'name':x.get('name',x.get('uri',f'image_{i}')),'uri':x.get('uri',UNKNOWN),'mime_type':x.get('mimeType',UNKNOWN),'resolution':UNKNOWN}
  try:
   if 'bufferView' in x:
    bv=d['bufferViews'][x['bufferView']];assert bv.get('buffer',0)==0;data=binary[bv.get('byteOffset',0):bv.get('byteOffset',0)+bv['byteLength']]
   elif x.get('uri','').startswith('data:'):data=base64.b64decode(x['uri'].split(',',1)[1]);entry['uri']='embedded_data_uri'
   else:
    rel=P(urllib.parse.unquote(x['uri']));assert not rel.is_absolute() and '..' not in rel.parts;data=(p.parent/rel).read_bytes()
   with Image.open(io.BytesIO(data)) as im0:entry['resolution']=list(im0.size)
  except Exception:pass
  if isinstance(entry['name'],str) and entry['name'].startswith('data:'):entry['name']=f'image_{i}'
  im.append(entry)
 anim=[]
 for i,x in enumerate(d.get('animations',[])):
  times=[ac[s['input']] for s in x.get('samplers',[]) if 'input'in s];mins=[v['min'][0] for v in times if v.get('min')];maxs=[v['max'][0] for v in times if v.get('max')]
  anim.append({'name':x.get('name',f'unnamed_animation_{i}'),'duration_seconds':max(maxs)-min(mins) if mins and maxs else UNKNOWN,'channel_count':len(x.get('channels',[]))})
 materials=[{'name':m.get('name',f'unnamed_material_{i}'),'base_color_factor':m.get('pbrMetallicRoughness',{}).get('baseColorFactor',[1,1,1,1]),'has_base_color_texture':'baseColorTexture' in m.get('pbrMetallicRoughness',{}),'alpha_mode':m.get('alphaMode','OPAQUE')} for i,m in enumerate(d.get('materials',[]))]
 nodes=d.get('nodes',[])
 return dict(format='GLB' if p.suffix.lower()=='.glb' else 'GLTF',mesh_count=len(meshes),node_count=len(nodes),mesh_node_count=sum('mesh' in n for n in nodes),material_count=len(materials),materials=materials,texture_count=len(d.get('textures',[])),images=im,uv_available=any(any(k.startswith('TEXCOORD_') for k in x.get('attributes',{})) for x in prim),position_accessor_vertices=positions,triangle_primitive_count=sum(tris(x) for x in prim),primitive_modes=dict(modes),skin_count=len(d.get('skins',[])),joint_counts=[len(x.get('joints',[])) for x in d.get('skins',[])],animations=anim,animation_count=len(anim),origin_pivot_status='node transforms retained, pivot not evaluated',lod_available=any('MSFT_lod' in n.get('extensions',{}) for n in nodes) or 'MSFT_lod' in d.get('extensionsUsed',[]),units='metre (glTF convention; actual physical scale not verified)',orientation='Y-up (glTF convention; imported/world orientation not tested)')
parsed={}
def extract(item):
 h,p=item
 try:
  if p.suffix.lower() in {'.glb','.gltf'}:return h,parse_gltf(p)
 except Exception as e:return h,{'parse_error':str(e) or 'parse assertion failed'}
 return h,{'parse_error':'Non-glTF format; existing verified measurements retained'}
with concurrent.futures.ThreadPoolExecutor(max_workers=12) as e:
 for h,meta in e.map(extract,local.items()):parsed[h]=meta
print('fresh GLB/GLTF parse successes',sum('mesh_count' in x for x in parsed.values()),flush=True)
def words(s):
 s=re.sub(r'([a-z0-9])([A-Z])',r'\1 \2',str(s));s=re.sub(r'([A-Z])([A-Z][a-z])',r'\1 \2',s); return re.findall(r"[\w]+",s.replace('_',' ').replace('-',' '),re.UNICODE)
def name(s):
 t=' '.join(words(s));return t[0].upper()+t[1:] if t else UNKNOWN
def uniq(vals):return list(dict.fromkeys(x for x in vals if isinstance(x,str) and x and x!=UNKNOWN))
synmap={'sofa':['couch','settee'],'couch':['sofa'],'chair':['seat'],'table':['desk (related furniture)'],'rickshaw':['ricksha','tuk tuk'],'thali':['meal platter'],'dabba':['tiffin carrier'],'elephant':['pachyderm'],'car':['automobile'],'truck':['lorry'],'train':['railway vehicle'],'boat':['watercraft'],'ship':['vessel'],'house':['dwelling','residence'],'temple':['shrine'],'statue':['sculpture'],'sculpture':['statue'],'fort':['fortress'],'stove':['cooker'],'fridge':['refrigerator'],'television':['TV'],'lamp':['light fixture'],'plant':['vegetation'],'tree':['vegetation'],'jeans':['denim trousers'],'trousers':['pants'],'cup':['drinking vessel'],'bowl':['dish'],'sword':['blade'],'shark':['fish'],'bronze':['bronze alloy'],'gate':['entrance'],'window':['opening'],'rail':['track'],'washer':['washing machine'],'dryer':['clothes dryer'],'bed':['sleeping furniture'],'cabinet':['storage cupboard'],'bookcase':['bookshelf'],'rug':['floor mat']}
tamil={'elephant':'யானை','tiger':'புலி','cow':'மாடு','dog':'நாய்','cat':'பூனை','tree':'மரம்','house':'வீடு','temple':'கோவில்','rice':'அரிசி','banana':'வாழைப்பழம்','chair':'நாற்காலி','table':'மேசை','boat':'படகு','fish':'மீன்','water':'தண்ணீர்','horse':'குதிரை','door':'கதவு','window':'ஜன்னல்','sun':'சூரியன்','moon':'நிலா','mountain':'மலை','river':'ஆறு','flower':'பூ','car':'கார்','train':'ரயில்'}
colors=['red','orange','yellow','green','blue','purple','pink','black','white','gray','grey','brown','tan','beige','gold','silver','ivory','cream','turquoise']
matwords=['wood','wooden','stone','sandstone','bronze','marble','metal','steel','iron','glass','ceramic','clay','fabric','cotton','leather','plastic','brick','concrete','granite','sand','water','soil','denim','copper']
scene={'historical humans':'historical or museum-inspired scene','modern humans':'contemporary scene or character reference','clothing':'character wardrobe or costume reference','animals':'animal or wildlife scene','birds aquatic':'bird, aquatic, or wildlife scene','architecture':'built environment or architectural scene','environments':'landscape or environment scene','vehicles machinery':'transport or machinery scene','objects':'prop or object scene','materials':'surface or material review scene'}
provisional=set([r['asset_id'] for r in a if r['classification']=='Indian'][:495])
assert len(provisional)==495
canonical=[]; problems=[]; license_ok=0; tech_existing=0; originals_parsed=0
for r in a:
 i=r['asset_id'];z=b[i];q=quality[i];meta=parsed.get(r['sha256'],{});fresh='mesh_count' in meta
 title=name(r['asset_name']);pack=UNKNOWN
 if '/vendor/kenney/' in r['original_source_url']:pack=r['original_source_url'].split('/vendor/kenney/')[1].split('/')[0]
 collection=pack if pack!=UNKNOWN else first(r.get('original_creator'),z.get('creator'))
 desc=first(r.get('description'),z.get('description'))
 if desc==UNKNOWN:desc=f'{title}; {r["category"]} asset identified by source title. Visual characteristics not independently inspected.'
 desc_is_source=first(r.get('description'),z.get('description'))!=UNKNOWN
 context=first(r.get('context'),z.get('context'));text=desc+' '+title;tokens=uniq([w.lower() for w in words(title)]+[str(x).lower() for x in z.get('tags',[])]+[w.lower() for w in words(r['category'])])
 sy=uniq([s for w in tokens for s in synmap.get(w,[])])
 names=[{'language':'ta','term':tamil[w],'basis':'Tamil translation of title token; not provenance'} for w in words(title.lower()) if w in tamil]
 detected_colors=uniq([c for c in colors if re.search(r'\b'+c+r'\b',text.lower())]);detected_materials=uniq([c for c in matwords if re.search(r'\b'+c+r'\b',text.lower())])
 style='low-poly' if 'kenney' in str(r['original_creator']).lower() or 'low-poly' in desc.lower() or 'low poly' in desc.lower() else 'realistic (catalog-described)' if 'realistic' in desc.lower() else 'stylized (catalog-described)' if 'stylized' in desc.lower() else UNKNOWN
 region=r['classification'];geo_status='PROVISIONAL_LEGACY' if i in provisional else 'INTERNATIONAL_AS_RECORDED' if region=='International' else 'INDIA_FOCUSED_EVIDENCE_RETAINED_NOT_REAUDITED'
 country='India' if region=='Indian' and i not in provisional and re.search(r'museum.authenticated|museum open metadata identifies country India|museum source identifies Indian provenance',str(context),re.I) else UNKNOWN
 geo_text=str(context)
 states=['Tamil Nadu','Karnataka','Sikkim','Uttar Pradesh','Gujarat','Maharashtra','Kerala','Rajasthan','Bengal','Andhra Pradesh','Odisha','Madhya Pradesh']
 state_matches=[x for x in states if re.search(r'\b'+re.escape(x)+r'\b',geo_text,re.I)] if region=='Indian' and i not in provisional and not re.search(r'not.*(?:location|origin)|no specific|unverified',geo_text,re.I) else []
 period_matches=re.findall(r'(?:circa|c\.)\s*\d{3,4}|(?:early |late )?\d{1,2}(?:st|nd|rd|th)(?:[–—-]\d{1,2}(?:st|nd|rd|th))?[- ]centur(?:y|ies)',geo_text,re.I) if context!=UNKNOWN and not re.search(r'(?:unverified|uncertain|not independently authenticated)',geo_text,re.I) else []
 subcat=pack if pack!=UNKNOWN else next((w for w in tokens if w in synmap),UNKNOWN)
 bbox=q.get('bounds');shape=UNKNOWN
 if isinstance(bbox,list) and len(bbox)==3 and all(isinstance(x,(int,float)) for x in bbox) and max(bbox)>0:
  ratios=sorted(bbox);shape={'basis':'prior measured bounding-box proportions, not visual inspection','proportions': 'thin/flat envelope' if ratios[0]/ratios[-1]<0.15 else 'elongated envelope' if ratios[1]/ratios[-1]<0.45 else 'volumetric envelope','dimensions_as_recorded':bbox}
 detailed=desc
 if context!=UNKNOWN and context!=desc:detailed=desc+' Existing provenance/context: '+str(context)
 if fresh:detailed+=' Original glTF structure: '+str(meta['mesh_count'])+' mesh definitions, '+str(meta['material_count'])+' material definitions, '+str(meta['animation_count'])+' animation definitions. Physical scale and runtime behavior are not validated.'
 f=next((f for f in r['files'] if f['sha256']==r['sha256']),None);assert f
 license=r['license'];evidence=r['license_evidence'];lr=license_reg['records'].get(i);licmatch=bool(lr and lr[0]==license and lr[1]==evidence)
 attr=bool(z.get('attribution_required') or r.get('attribution_required') or license=='CC-BY-4.0');notice=first(r.get('attribution_notice'),z.get('attribution_notice'),license_reg.get('attribution_records',{}).get(i))
 lic_ok=licmatch and license in ('CC0-1.0','CC-BY-4.0') and (not attr or notice!=UNKNOWN)
 license_ok+=lic_ok
 if fresh:originals_parsed+=1
 existing=any(k in q for k in ('vertices','faces','textures','images','geometry'));tech_existing+=existing
 rig=bool(meta['skin_count']) if fresh else bool(q['armatures']) if isinstance(q.get('armatures'),int) else UNKNOWN
 an_count=meta.get('animation_count',q.get('actions',UNKNOWN));animations=meta.get('animations',UNKNOWN)
 source_path=urllib.parse.unquote(urllib.parse.urlparse(r['original_source_url']).path);original_filename=P(source_path).name if P(source_path).suffix.lower() in ('.glb','.gltf','.obj','.fbx','.stl','.blend','.zip') else P(f['path']).name
 primary_format=P(f['path']).suffix.lstrip('.').upper()
 validation=first(q.get('basic_status'),'PREVIOUS_GEOMETRY_MEASUREMENTS_RECORDED' if existing else UNKNOWN)
 issues=['full technical validation pending','Muse runtime not tested','physical scale and pivot unverified']
 if not fresh:issues.append('fresh original binary inspection pending; existing measurements preserved')
 if not detected_colors:issues.append('visual colours not verified')
 if not detected_materials:issues.append('visible material identification pending')
 if region=='Indian':issues.append('geographic evidence retained; independent provenance audit pending' if i not in provisional else 'legacy Indian-focused classification provisional')
 if not lic_ok:issues.append('license registry or attribution needs review')
 quality_record={'acquisition_verification':'VERIFIED_AT_EXISTING_PINNED_CHECKPOINT','license_verification':'VERIFIED_REGISTRY_CONSISTENCY' if lic_ok else PENDING,'remote_storage_verification':r['github_verification_status'],'geometry_validation':validation,'full_technical_validation':PENDING,'texture_validation':first(q.get('texture_check'),PENDING),'animation_validation':PENDING,'scale_validation':PENDING,'visual_inspection':first(q.get('visual_review'),z.get('visual_review'),PENDING),'production_readiness':PENDING,'muse_runtime_compatibility':PENDING,'selectable':False,'metadata_completeness':'RECORD_PRESENT_UNKNOWN_FIELDS_EXPLICIT','metadata_confidence':'MEASURED_ORIGINAL_AND_EXISTING_REGISTRY' if fresh else 'EXISTING_REGISTRY_WITH_PENDING_FIELDS','pending_issues':issues,'last_metadata_verification_date':args.date,'original_binary_fresh_parse':fresh}
 record={'asset_id':i,'identity':{'title':title,'original_title':r['asset_name'],'original_filename':original_filename,'human_readable_name':title,'alternative_names':sy,'common_names':sy,'regional_names':names,'model_type':first(r.get('model_type'),primary_format+' model'),'category':r['category'],'subcategory':subcat,'collection':collection},'appearance':{'short_description':desc,'detailed_description':detailed,'object_appearance':desc if desc_is_source else UNKNOWN,'primary_colours':detected_colors[:1] or UNKNOWN,'secondary_colours':detected_colors[1:] or UNKNOWN,'shape':shape,'visible_materials':detected_materials or UNKNOWN,'surface_appearance':UNKNOWN,'texture_characteristics':first(q.get('texture_check'),UNKNOWN),'distinguishing_features':UNKNOWN,'visual_style':style,'condition':UNKNOWN,'main_components_and_accessories':UNKNOWN,'evidence_status':'EXISTING_CATALOG_DESCRIPTION_NOT_FRESH_VISUAL_INSPECTION' if desc_is_source else 'INFERRED_FROM_TITLE'},'semantic':{'keywords':tokens,'tags':uniq(tokens+sy),'synonyms':sy,'alternative_search_terms':sy,'natural_language_queries':uniq([title,f'{title} in {scene.get(r["category"],"review scene")}',f'{region} {title}']),'related_objects':sy,'relevant_scene_types':[scene.get(r['category'],'review scene')],'relevant_environments':UNKNOWN,'intended_usage':'Offline reference or review candidate; not production approved','functional_purpose':UNKNOWN,'semantic_classification':r['category'],'regional_names':names,'evidence_status':'INFERRED_SEARCH_TERMS_AND_SUGGESTED_USAGE'},'geography':{'classification':region,'country':country,'state_region':state_matches or UNKNOWN,'city_locality':UNKNOWN,'cultural_association':context if region=='Indian' else UNKNOWN,'historical_significance':UNKNOWN,'historical_period':period_matches or UNKNOWN,'creation_period':UNKNOWN,'documented_subject_period':period_matches or UNKNOWN,'traditional_modern_classification':UNKNOWN,'authenticity_status':geo_status,'classification_evidence':first(r.get('regional_reference'),z.get('regional_reference'),context),'museum_identifier':first(r.get('museum_accession'),z.get('museum_accession')),'existing_provenance_context':context},'function':{'static_or_movable':UNKNOWN,'rigged':rig,'animation_available':an_count>0 if isinstance(an_count,int) else UNKNOWN,'animation_names':[x['name'] for x in animations] if isinstance(animations,list) else first(z.get('animations'),UNKNOWN),'animation_count':an_count,'skeleton_available':rig,'articulated_components':UNKNOWN,'movable_parts':UNKNOWN,'character_type':UNKNOWN,'potential_interactions':UNKNOWN,'suggested_usage_scenarios':[scene.get(r['category'],'review scene')],'scene_placement':UNKNOWN,'functionality_status':'UNTESTED; suggested usage is not supported interaction'},'technical':{'file_format':primary_format,'original_bytes':f['bytes'],'compressed_package_bytes':f.get('package',{}).get('bytes','NOT_APPLICABLE'),'vertex_count':q.get('vertices',UNKNOWN),'face_count':q.get('faces',UNKNOWN),'triangle_count':meta.get('triangle_primitive_count',q.get('faces',UNKNOWN) if q.get('basic_status')=='PASS_MINIMUM_INTEGRITY' else UNKNOWN),'mesh_count':meta.get('mesh_count',q.get('meshes',UNKNOWN)),'object_count':meta.get('node_count',UNKNOWN),'mesh_node_count':meta.get('mesh_node_count',UNKNOWN),'material_count':meta.get('material_count',q.get('materials',UNKNOWN)),'texture_count':meta.get('texture_count',z.get('textures',UNKNOWN)),'texture_filenames':[x['name'] for x in meta['images']] if 'images' in meta else UNKNOWN,'texture_resolutions':[x['resolution'] for x in meta['images']] if 'images' in meta else first(q.get('textures'),q.get('images')),'uv_available':meta.get('uv_available',q.get('uv',UNKNOWN)),'bounds_dimensions':q.get('bounds',UNKNOWN),'original_units':meta.get('units',UNKNOWN),'physical_scale':PENDING,'origin_and_pivot':meta.get('origin_pivot_status',UNKNOWN),'coordinate_orientation':meta.get('orientation',UNKNOWN),'rig_skin_count':meta.get('skin_count',q.get('armatures',UNKNOWN)),'joint_counts':meta.get('joint_counts',UNKNOWN),'animation_details':animations,'dependencies':[x['path'] for x in r['files'] if x is not f],'lod_available':meta.get('lod_available',UNKNOWN),'geometry_validation':validation,'import_compatibility':first(q.get('blender'),PENDING),'fresh_extraction_status':'OBSERVED_FROM_SHA_MATCHED_ORIGINAL' if fresh else 'PENDING_ORIGINAL_FILE_INSPECTION','gltf_details':meta if fresh else UNKNOWN,'existing_quality_measurement_reference':'Master_Control/QUALITY_TRACKER.json#'+i},'license':{'creator':r['original_creator'],'publisher':UNKNOWN,'source_platform':urllib.parse.urlparse(r['original_source_url']).netloc,'original_asset_url':r['original_source_url'],'download_url':first(z.get('download'),r['original_source_url']),'source_identifier':r['original_source_url'],'exact_license':license,'license_version':'1.0' if license=='CC0-1.0' else '4.0' if license=='CC-BY-4.0' else UNKNOWN,'license_url':'https://creativecommons.org/publicdomain/zero/1.0/' if license=='CC0-1.0' else 'https://creativecommons.org/licenses/by/4.0/' if license=='CC-BY-4.0' else UNKNOWN,'commercial_use':True if lic_ok else UNKNOWN,'redistribution':True if lic_ok else UNKNOWN,'modification':True if lic_ok else UNKNOWN,'attribution_required':attr,'copyright_notice':notice if notice!=UNKNOWN else 'NOT_APPLICABLE' if not attr else UNKNOWN,'license_evidence':evidence,'acquisition_date':UNKNOWN,'acquisition_batch':r['batch'],'provenance_status':'EXISTING_LICENSE_EVIDENCE_CHECKED_AGAINST_REGISTRY_NOT_FRESH_SOURCE_RESEARCH' if lic_ok else PENDING},'storage':{'github_account':OWNER,'repository':r['repository'],'branch':'main (category delivery branch; pinned revision authoritative)','pinned_commit':r['revision'],'original_filename':original_filename,'repository_relative_path':r['primary_repository_path'],'original_sha256':r['sha256'],'original_bytes':f['bytes'],'compressed_package_sha256':f.get('package',{}).get('sha256','NOT_APPLICABLE'),'compression_format':f.get('package',{}).get('format','NOT_APPLICABLE'),'files':r['files'],'manifest_location':'Master_Control/MASTER_MANIFEST.json#'+i,'retrieval_instructions':'Retrieve each recorded direct blob or package part at pinned category revision; verify individual byte length and SHA-256; concatenate ordered parts, gzip-decompress package, verify original bytes and SHA-256; preserve dependency paths and attribution.','preview':first(r.get('preview_path'),z.get('preview_url'))},'quality':quality_record,'evidence':{'source_checkpoint':PARENT,'asset_index':'asset_index.json#'+i,'catalog':'Master_Control/MASTER_ASSET_INDEX.json#'+i,'license_registry':'Master_Control/LICENSE_REGISTRY.json#'+i,'source_context':context,'facts_vs_inference':'Identity, original storage, checksum and license from existing pinned records. Technical fresh data labelled separately. Search terms and usage suggestions inferred; visual characteristics from existing catalog/title only, not fresh visual inspection. Unknown fields are not claimed.'}}
 canonical.append(record)
 problems.append(dict(asset_id=i,issues=issues))
# Shard full canonical records by category in groups of 200; master JSONL/CSV are generated compact locators.
category_index={};master=[];search={};retrieval={};slug=lambda s:s.replace(' ','-')
for cat in sorted({r['identity']['category'] for r in canonical}):
 rows=[r for r in canonical if r['identity']['category']==cat];category_index[cat]={'count':len(rows),'shards':[]}
 for j in range(0,len(rows),200):
  part=rows[j:j+200];path='records/'+slug(cat)+f'/part-{j//200+1:03}.jsonl';category_index[cat]['shards'].append({'path':path,'records':len(part)})
  for k,r in enumerate(part,1):
   i=r['asset_id'];loc={'path':path,'line':k};r['storage']['metadata_record_location']=loc
   x={'asset_id':i,'title':r['identity']['title'],'category':cat,'classification':r['geography']['classification'],'license':r['license']['exact_license'],'creator':r['license']['creator'],'format':r['technical']['file_format'],'description':r['appearance']['short_description'],'original_sha256':r['storage']['original_sha256'],'repository':r['storage']['repository'],'pinned_commit':r['storage']['pinned_commit'],'metadata_record':loc,'selectable':False,'fresh_technical_parse':r['quality']['original_binary_fresh_parse']};master.append(x)
   search[i]={'title':x['title'],'keywords':r['semantic']['keywords'],'synonyms':r['semantic']['synonyms'],'description':x['description'],'category':cat,'region':x['classification'],'license':x['license'],'format':x['format'],'style':r['appearance']['visual_style'],'colors':r['appearance']['primary_colours'],'materials':r['appearance']['visible_materials'],'period':r['geography']['historical_period'],'rigged':r['function']['rigged'],'animations':r['function']['animation_count'],'scene':r['semantic']['relevant_scene_types'],'regional_names':r['identity']['regional_names'],'record':loc,'selectable':False}
   retrieval[i]={'repository':x['repository'],'revision':x['pinned_commit'],'original_sha256':x['original_sha256'],'primary_path':r['storage']['repository_relative_path'],'record':loc,'manifest_ref':r['storage']['manifest_location'],'files':r['storage']['files'],'attribution_required':r['license']['attribution_required'],'notice':r['license']['copyright_notice']}
  jl(path,part)
jl('master_asset_metadata.jsonl',master)
with (OUT/'master_asset_metadata.csv').open('w',newline='') as f:
 cols=list(master[0]);w=csv.DictWriter(f,cols);w.writeheader();w.writerows({**r,'metadata_record':json.dumps(r['metadata_record'],separators=(',',':'))} for r in master)
# Write compact JSON indexes to keep storage and retrieval practical.
for fn,obj in [('search_index.json',search),('asset_retrieval_index.json',retrieval),('category_index.json',category_index)]:
 (OUT/fn).write_text(json.dumps(obj,ensure_ascii=False,separators=(',',':'))+'\n')
jl('pending_metadata_review.jsonl',problems)
write('pending_metadata_review.json',{'summary':'All detailed pending fields in canonical rows and pending_metadata_review.jsonl','record_count':len(problems),'queue':'pending_metadata_review.jsonl','unknown_fields_preserved':True})
write('reference_only_catalog.json',[{'id':x['id'],'name':x['name'],'category':x['category'],'status':x['status'],'counted_download':False,'previous_catalog_reference':'Master_Control/MASTER_ASSET_INDEX.json#'+x['id']} for x in catalog if x['id'] not in ids])
# Verify all canonical row locations, identity, category and checksum.
assert len(master)==len(search)==len(retrieval)==len(ids)==len(a)
seen=set()
for cat,data in category_index.items():
 for shard in data['shards']:
  rr=[json.loads(x) for x in (OUT/shard['path']).read_text().splitlines()]
  assert len(rr)==shard['records']
  for k,r in enumerate(rr,1):
   i=r['asset_id'];assert i in ids and i not in seen and r['identity']['category']==cat and r['storage']['metadata_record_location']=={'path':shard['path'],'line':k};seen.add(i)
   assert r['storage']['original_sha256']==b[i]['primary_sha256'] and r['license']['exact_license']==b[i]['license']
assert seen==ids
assert len(list(csv.DictReader((OUT/'master_asset_metadata.csv').open())))==len(a)
counts={cat:v['count'] for cat,v in category_index.items()}; assert counts==dict(collections.Counter(r['category'] for r in a))
assert all(x['status']=='PASS' for x in sample_results) # actual sample coverage reported separately
write('metadata_validation_report.json',{'checkpoint':PARENT,'assets':len(ids),'canonical_rows':len(seen),'no_duplicate_ids':True,'no_orphan_metadata':True,'category_match':True,'original_sha256_preserved':True,'license_fields_preserved':True,'jsonl_csv_parse_pass':True,'search_coverage':len(search),'retrieval_reference_coverage':len(retrieval),'fresh_remote_retrieval_samples':sample_results,'existing_quality_measurement_coverage':tech_existing,'fresh_original_parse_coverage':originals_parsed,'license_registry_consistent':license_ok,'full_technical_validation':'PENDING','connected_muse_runtime':'NOT_TESTED','noncounted_reference_records':len(catalog)-len(a),'provisional_indian_records':495,'category_counts':counts})
write('metadata_progress.json',{'source_checkpoint':PARENT,'existing_verified_assets':len(ids),'metadata_records':len(seen),'enriched_metadata_records':len(seen),'metadata_record_coverage_percent':100.0,'fully_populated_applicable_records':0,'records_with_unknown_pending_fields':len(problems),'fresh_original_parse_coverage':originals_parsed,'prior_measurement_coverage':tech_existing,'license_registry_consistency_coverage':license_ok,'search_index_coverage':len(search),'retrieval_index_coverage':len(retrieval),'category_coverage':counts,'completed_metadata_batches':sum(len(v['shards']) for v in category_index.values()),'additional_expenditure_INR':0,'scope':'counted originals; reference-only records separate'})
write('metadata_checkpoint.json',{'version':42,'source_acquisition_commit':PARENT,'source_asset_count':len(ids),'state':'COMPLETE_LOCAL_RECONCILIATION_PENDING_REMOTE_COMMIT','next_metadata_batch':'append newly verified assets after current source commit','canonical_records':'records/<category>/part-NNN.jsonl','pending_reviews':'pending_metadata_review.jsonl','acquisition_count_unchanged':True,'last_verified_metadata_commit':'resolve pinned commit containing this file after remote verification'})
print('coverage',len(seen),'fresh',originals_parsed,'prior measurement',tech_existing,'license',license_ok,'shards',sum(len(v['shards']) for v in category_index.values()),flush=True)
