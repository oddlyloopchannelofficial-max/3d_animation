import pathlib,json,glob,collections,hashlib,shutil,re,base64,os
P=pathlib.Path('.');root=pathlib.Path('../repo-v20/3D_MASTER_LIBRARY_10000')
def dump(path,obj):path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n')
cats=['01_Humans','02_Clothing_Accessories','03_Animals','04_Birds','05_Aquatic_Creatures','06_Modern_Houses','07_Historical_Houses','08_Buildings_Landmarks','09_Temples_Cultural_Architecture','10_Trees_Plants','11_Mountains_Terrain','12_Vehicles_Transportation','13_Furniture','14_Everyday_Objects','15_Mechanical_Industrial','16_Food_Agriculture','17_Materials_Textures','18_HDRI_Environments']
india=[800,500,350,200,150,450,400,500,500,450,250,400,350,500,350,350,400,100];international=[350,200,200,100,100,150,100,200,100,200,150,200,150,200,250,100,200,50]
for c in cats:
 for sub in ('Indian','International'):
  d=root/c/sub;d.mkdir(parents=True,exist_ok=True)
  if not list(d.iterdir()):(d/'.gitkeep').touch()
for c in ['19_Animations','20_Rigs','21_Preview_Renders','22_Licenses','23_Source_Manifests','24_Quality_Reports','25_Muse_Integration','26_Acquisition_Tools']:
 d=root/c;d.mkdir(parents=True,exist_ok=True)
 if not list(d.iterdir()):(d/'.gitkeep').touch()
records=[]
old=json.load(open('old_asset_index.json')); oldhash={x.get('sha256'):x['id'] for x in old}
motion={}
for f in (root/'24_Quality_Reports/motion').glob('*.json'):
 x=json.load(open(f));motion[x['asset_id']]=x
for f in sorted(glob.glob('mint_results/*.json')+glob.glob('poly_results/*.json')):
 a=json.load(open(f));a.pop('source_url_hash_matches',None) # URL identifier is not asserted to be a checksum
 if a['asset_name']=='Anatomical Human Heart':
  # Organ model belongs to human anatomy, not mechanical equipment.
  oldpath=root/a['storage_path'];newpath=pathlib.Path('01_Humans/International/Anatomy')/oldpath.name
  (root/newpath).parent.mkdir(parents=True,exist_ok=True)
  if oldpath.exists():oldpath.rename(root/newpath)
  a['storage_path']=str(newpath);a['category']='01_Humans';a['subcategory']='Anatomy';dump(pathlib.Path(f),a)
 if a['asset_name']=='Indian Runner Duck':
  a['classification_evidence']='Named Indian Runner duck breed; actual regional provenance and local relevance need verification. Candidate allocation only.'
 b=json.load(open(root/'24_Quality_Reports/technical'/(a['asset_id']+'.json')))
 # Explicit separation between actual bytes, technical tests, preliminary visual review and production approval.
 a['license_status']='LICENSE_VERIFIED_PROVIDER_DECLARATION'
 a['acquisition_status']='DOWNLOADED'
 a['storage_status']='PHYSICALLY_STORED_IN_CHECKPOINT_WORKTREE'
 a['technical_status']=b['technical_status'];a['technical_report']='24_Quality_Reports/technical/'+a['asset_id']+'.json'
 a['preview_path']=b.get('preview_path');a['preview_status']=b.get('preview_status')
 a['geometry_statistics']={k:b.get(k) for k in ('vertices','triangles','mesh_count','materials','uv_meshes','bounds_m','geometry_fingerprint')}
 a['texture_information']=b.get('images',[])
 a['rig_information']={'armatures':b.get('rigs',0),'classification':'RIGGED' if b.get('rigs') else 'NOT_RIGGED_OR_NOT_APPLICABLE'}
 a['animation_information']={'clips':b.get('animation_clips',[]),'motion_report':('24_Quality_Reports/motion/'+a['asset_id']+'.json') if a['asset_id'] in motion else None,'pose_playback_status':motion.get(a['asset_id'],{}).get('status')}
 a['normalized_file_sha256']=b.get('normalized_sha256',a.get('sha256'));a['normalized_file_path']=b.get('normalized_glb',a['storage_path'])
 a['compatible_host']='Blender 4.3.2 offline import / image decode; Muse untested'
 a['validation_status']='VISUAL_REVIEW_PENDING';a['quality_level']='UNAPPROVED';a['visual_review']='Preliminary rendered thumbnail reviewed; close-up, scale, physical accuracy and final context pending.'
 if a['source']=='Mint':
  if a['category'] in ('01_Humans','03_Animals','04_Birds','05_Aquatic_Creatures'):
   a['visual_review']='Static AI-generated mesh, textured preview triaged; anatomy, face/limbs/species, and animatable topology not certified. Needs rig and motion for moving scenes.'
  if a['category']=='02_Clothing_Accessories':
   a['validation_status']='REWORK_REQUIRED';a['visual_review']='Rendered as static garment/mannequin-like asset; independent wearable geometry, host fitting and deformation not validated.'
  if a['category'] in ('08_Buildings_Landmarks','09_Temples_Cultural_Architecture'):
   a['visual_review']='AI-generated architectural approximation; exact landmark or heritage fidelity not validated. Do not use as factual reconstruction until compared with references.'
  if a['asset_name'] in ('Granite Cliff Rock','Desert Sand Dune','Neem Tree','Mango Tree','Banyan Tree','Peacock','Gaur','Kathakali Dancer','Kedarnath Temple','Golden Temple','Mysore Palace','Brihadeeswara Temple','Konark Sun Temple','Adjustable Wrench','Anatomical Human Heart','AC Generator Model'):
   a['validation_status']='REWORK_REQUIRED';a['visual_review']+=' Specific visual/accuracy gate: appearance or functional fidelity requires further review and correction.'
 elif a['source']=='Poly Haven':
  a['visual_review']='PBR model or asset material preview inspected; artifact-level production check still pending. 1K resolution selected for compact pilot.'
 else:
  a['visual_review']='Supplemental stylized motion trial, not part of 100-asset pilot quota and not a hero model.'
  if motion.get(a['asset_id'],{}).get('status')=='BLOCKED_NO_IMPORTED_RIG_OR_ACTION':
   a['validation_status']='REWORK_REQUIRED';a['visual_review']+=' Mirror GLB did not preserve an armature or actions; find original format and revalidate.'
 if b.get('technical_status')!='TECHNICAL_PASS':a['validation_status']='REWORK_REQUIRED'
 a.update(muse_compatibility_status='MUSE_TEST_PENDING',production_ready=False,quota_approved=False,region=a.get('region') or 'REGIONAL_AUTHENTICITY_PENDING',historical_period='UNVERIFIED_OR_NOT_APPLICABLE',search_keywords=re.findall(r'[a-z0-9]+', (a['asset_name']+' '+a['description']).lower()),file_size_bytes=a['file_size_bytes'],third_party_rights='No provider-reported restriction on CC0 copyright; likeness, brand and exact cultural/architectural accuracy remain separate review gates.',git_commit='See introduction commit of the file on v20-master-library-acquisition; not an invented self-reference')
 a.setdefault('subcategory',a.get('category').split('_',1)[-1]);a.setdefault('download_availability','Verified downloaded from original linked file')
 records.append(a)
dump(root/'asset_index.json',records)
# Original 750 are mapped but not automatically merged/approved.
dump(root/'23_Source_Manifests'/'legacy_mapping.json',{'source_branch':'codex-v8-studio-01','source_commit':'15ea0f23854aa5605146839fe3f756904d659089','original_count':len(old),'existing_records':[dict(asset_id=x['id'],name=x['name'],path='3d designs/'+x['path'],sha256=x.get('sha256'),recorded_license=x.get('license'),recorded_status=x.get('status'),V20_status='LEGACY_REVIEW_PENDING',V20_counted=False) for x in old]})
# exact SHA and within pilot mesh fingerprints
h=collections.defaultdict(list);g=collections.defaultdict(list)
for a in records:
 h[a['sha256']].append(a['asset_id'])
 if a['geometry_statistics'].get('geometry_fingerprint'):g[a['geometry_statistics']['geometry_fingerprint']].append(a['asset_id'])
dump(root/'24_Quality_Reports'/'duplicates.json',{'hash_collisions':[x for x in h.values() if len(x)>1],'geometry_fingerprint_collisions':[x for x in g.values() if len(x)>1],'legacy_exact_matches':[{'new':a['asset_id'],'old':oldhash[a['sha256']]} for a in records if a['sha256'] in oldhash],'limits':'Geometry fingerprint within new acquisition only; old geometry_sha256 uses unspecified different scheme. Near-duplicate mesh/texture perceptual comparison and legacy geometry comparison still pending.'})
queue=json.load(open('pilot_queue.json'));dump(root/'23_Source_Manifests'/'mint_catalog_pilot_selection.json',queue)
# Source data — metadata/search discovery is not a download or an asset-license grant.
repos={}
for f in glob.glob('search_*.data'):
 for x in json.load(open(f)).get('items',[]):repos[x['full_name']]=x
inspected={}
for f in glob.glob('initial_inspections/*/metadata.json'):
 x=json.load(open(f));repos[x['full_name']]=x;inspected[x['full_name']]=pathlib.Path(f).parent
sources=[]
for key,x in sorted(repos.items()):
 lic=(x.get('license') or {}).get('spdx_id')
 branch=x.get('default_branch')
 row=dict(source_name=key,source_url=x.get('html_url','https://github.com/'+key),original_publisher=x.get('owner',{}).get('login'),original_creator=None,latest_inspected_commit_or_version=None,available_model_count=None,estimated_relevant_asset_count=None,Indian_asset_availability=None,International_asset_availability=None,categories=[],file_formats=[],rigging_availability=None,animation_availability=None,texture_availability=None,license_declared=lic,license_evidence_url=None,commercial_use_permission=None,modification_permission=None,redistribution_permission=None,attribution_requirements=None,download_method=None,estimated_repository_bytes=(x.get('size') or 0)*1024,quality_assessment='Not verified; repository search metadata only.',status='DISCOVERED',inspection_depth='SEARCH_METADATA_ONLY',description=x.get('description'))
 if key in inspected:
  d=inspected[key]; row['inspection_depth']='REPOSITORY_ROOT_AND_LICENSE_ENDPOINT';row['status']='PENDING_ASSET_SPECIFIC_LICENSE'
  if (d/'root.json').exists():
   row['root_entries']=[z['name'] for z in json.load(open(d/'root.json'))]
  if (d/'license.json').exists():
   z=json.load(open(d/'license.json'));row['license_evidence_url']=z.get('html_url'); row['repo_license_name']=z.get('name')
  row['quality_assessment']='Repository files inspected; no blanket asset approval.'
 if key=='mintdotgg/free-3d-models':
  row.update(latest_inspected_commit_or_version='208079d7a393d4f6efa4050d7856588e21d88efa',available_model_count=8529,estimated_relevant_asset_count=90,Indian_asset_availability='127 in India collection (catalog matches; not 7,000 unique approvals)',International_asset_availability='Broad catalog',categories=list(collections.Counter(x['category'] for x in json.load(open('mint_catalog.json')))),file_formats=['GLB'],rigging_availability='0 armatures in 90 pilot imports',animation_availability='0 clips in 90 pilot imports',texture_availability='90 pilot files decoded',license_evidence_url='https://github.com/mintdotgg/free-3d-models/blob/208079d7a393d4f6efa4050d7856588e21d88efa/README.md#license',commercial_use_permission=True,modification_permission=True,redistribution_permission=True,attribution_requirements='None for Mint originals in pinned catalog',download_method='Official catalog GLB URL',status='ACCEPTED_FOR_PILOT_ACQUISITION_ONLY',inspection_depth='PINNED_TREE_CATALOG_LICENSE_90_FILE_IMPORTS',quality_assessment='Mostly AI-generated static. No hero approval; visual and accurate scale/rigging gates remain.')
 if key=='Papyszoo/CC0-Public-Domain-Models':
  row.update(latest_inspected_commit_or_version='77343cac874f06b73d16ad0063339df7c9ca254c',available_model_count=9988,estimated_relevant_asset_count=4,Indian_asset_availability='No explicit India-term path match in tree; other suitability unknown.',International_asset_availability='152 packs, predominantly third-party re-exports; original provider duplication likely.',file_formats=['GLB'],commercial_use_permission=None,modification_permission=None,redistribution_permission=None,download_method='Pinned file URL, only after per-pack original provider license',status='PARTIAL_PILOT_ACCEPTANCE_ONLY',inspection_depth='RECURSIVE_TREE_README_AND_SELECTED_PACK_MANIFESTS',quality_assessment='Mixed base meshes, often stylized. Four original CC0 Quaternius model trials; two imported rigs, not full catalog approval.')
 if key in ['makehumancommunity/makehuman','makehumancommunity/mpfb2']:
  row.update(license_evidence_url='https://github.com/'+key+'/blob/'+branch+'/LICENSE.ASSETS.md',license_declared='CC0-1.0 core assets; code separate license',quality_assessment='Core asset license file inspected; third-party asset library licenses not assumed.',status='PENDING_ASSET_SPECIFIC_ACQUISITION')
 if key=='gitfalconhub/surat-diamond-bourse-gujarat-india':
  row.update(Indian_asset_availability='One specific Surat architectural project candidate; official source rights documentation inspected.',license_evidence_url='https://github.com/'+key+'/blob/main/ASSET_LICENSES.md',quality_assessment='Review main building rights and actual model file, preserve photo restrictions. Ground textures separately CC0.',status='PENDING_ASSET_SPECIFIC_ACQUISITION')
 if key=='project-tirtha/tirtha-public':row['quality_assessment']='Software repository; AGPL code license does not grant scan-content redistribution.'
 if key=='Smithsonian/OpenAccess':row['quality_assessment']='Metadata repository; only item-specific CC0 3D scans qualify.'
 sources.append(row)
# Original providers and collection pages
def provider(name,url,**extra):
 row=dict(source_name=name,source_url=url,original_publisher=name,original_creator=None,latest_inspected_commit_or_version='2026-12-20 live catalog inspection',available_model_count=None,estimated_relevant_asset_count=None,Indian_asset_availability=None,International_asset_availability=None,categories=[],file_formats=[],rigging_availability=None,animation_availability=None,texture_availability=None,license_declared=None,license_evidence_url=None,commercial_use_permission=None,modification_permission=None,redistribution_permission=None,attribution_requirements=None,download_method=None,estimated_repository_bytes=None,quality_assessment='Source inspected; file-level verification pending',status='PENDING_ASSET_SPECIFIC_LICENSE',inspection_depth='PROVIDER_PAGE')
 row.update(extra);sources.append(row)
provider('Poly Haven','https://polyhaven.com/models',available_model_count=522,estimated_relevant_asset_count=10,Indian_asset_availability='No explicit India terms in inspected IDs; not claimed',International_asset_availability='522 models, 877 textures, 1,004 HDRIs at inspection',categories=['Models','PBR textures','HDRIs'],file_formats=['glTF','GLB conversion','JPG','HDR'],rigging_availability=False,animation_availability=False,texture_availability=True,license_declared='CC0-1.0',license_evidence_url='https://polyhaven.com/license',commercial_use_permission=True,modification_permission=True,redistribution_permission=True,attribution_requirements='CC0 files no attribution. Live API credit: Powered by Poly Haven.',download_method='api.polyhaven.com/files/<id> official dependencies; individual MD5 verified',quality_assessment='10 pilot sets downloaded and Blender checked; three models converted and reimported. Final production/Muse pending.',status='ACCEPTED_FOR_PILOT_ACQUISITION_ONLY',inspection_depth='LICENSE_CATALOG_API_AND_10_FILE_IMPORTS')
provider('ambientCG','https://ambientcg.com/',license_declared='CC0 provider declaration',license_evidence_url='https://ambientcg.com/',commercial_use_permission=True,modification_permission=True,redistribution_permission=True,download_method='Official API per asset',inspection_depth='PROVIDER_AND_API_SAMPLE',quality_assessment='PBR/HDRI source, 30-item API page inspected; individual files not acquired.')
provider('The Base Mesh','https://www.thebasemesh.com/',available_model_count=1250,license_declared='CC0 provider declaration',license_evidence_url='https://www.thebasemesh.com/faq',commercial_use_permission=True,modification_permission=True,redistribution_permission=True,quality_assessment='1250+ base meshes; often require material, rig, geometry refinement.')
provider('Quaternius','https://quaternius.com/',license_declared='CC0 selected packs only',license_evidence_url='https://quaternius.com/packs/ultimateanimatedanimals.html',commercial_use_permission=True,modification_permission=True,redistribution_permission=True,quality_assessment='Four supplemental version-pinned converted files acquired; two retained armatures/actions.',status='ACCEPTED_FOR_SUPPLEMENTAL_MOTION_TRIALS')
provider('Kenney','https://kenney.nl/assets',quality_assessment='Stylized and low-poly background candidate; official pack license to verify individually.')
provider('Mint India collection','https://mint.gg/free-3d-models/collection/india',available_model_count=127,estimated_relevant_asset_count=70,license_declared='CC0 pinned Mint original catalog models',license_evidence_url='https://github.com/mintdotgg/free-3d-models/blob/208079d7a393d4f6efa4050d7856588e21d88efa/README.md#license',quality_assessment='70 India-allocated pilot candidates drawn from India collection plus locally relevant animals/plants; exact classification remains pending.')
provider('Mint Indian Cultural Architecture collection','https://mint.gg/free-3d-models/collection/indian-cultural-architecture',available_model_count=135,quality_assessment='Includes non-Indian global subjects and repeats India collection; cannot add raw counts.')
provider('3dassets.dev Indian Bazaar','https://3dassets.dev/packs/indian-bazaar-street-and-temple',quality_assessment='Package title inspected; no verified free redistributable download yet.')
provider('AnimalAnimator','https://animalanimator.itch.io/',quality_assessment='Mixed per-product licenses; retrieve only after explicit redistribution permission.')
provider('Smithsonian Open Access','https://www.si.edu/openaccess',license_declared='Item-specific CC0',license_evidence_url='https://www.si.edu/openaccess/faq',quality_assessment='3D scans only if the actual media is CC0; cultural relevance and source rights need item-specific review.')
# Priority ordering: evaluated sources first, then pending, then metadata-only.
sources.sort(key=lambda s: (0 if s['status'].startswith('ACCEPTED') else 1 if s['status'].startswith('PARTIAL') else 2 if s['inspection_depth']!='SEARCH_METADATA_ONLY' else 3,s['source_name'].lower()))
for i,s in enumerate(sources,1):s['priority_rank']=i
dump(root/'source_registry.json',sources)
rows=['# Source research report','Inspected 2026-12-20. Metadata-only discovery is not acquisition or asset-specific license approval. The initial repositories and original providers are represented.','', '| Priority | Source | Scope | Status | Available count |','|---:|---|---|---|---:|']
for s in sources:rows.append(f"| {s['priority_rank']} | [{s['source_name']}]({s['source_url']}) | {s['inspection_depth']} | {s['status']} | {s['available_model_count'] if s['available_model_count'] is not None else 'Unknown'} |")
(root/'23_Source_Manifests'/'SOURCE_REPORT.md').write_text('\n'.join(rows)+'\n')
# Save provider evidence, source queue, and actual file-level manifests, never claim unverified catalog rows.
license_dir=root/'22_Licenses';shutil.copy('mint_license.data',license_dir/'Mint_CC0_Legalcode.txt');shutil.copy('raw_githubusercontent_com_Poly-Haven_Public-API_master_ToS_md',license_dir/'Poly_Haven_API_Terms.md')
(license_dir/'LICENSE_EVIDENCE.md').write_text('# Asset copyright scope and evidence\n\n- Mint original GLB entries: pinned official catalog and [provider README license section](https://github.com/mintdotgg/free-3d-models/blob/208079d7a393d4f6efa4050d7856588e21d88efa/README.md#license) explicitly cover linked models. AI-generated origin recorded.\n- Poly Haven: [asset license](https://polyhaven.com/license) and [API terms](https://github.com/Poly-Haven/Public-API/blob/master/ToS.md). Powered by Poly Haven. No blanket credit requirement on CC0 files; live-service credit retained.\n- Quaternius: each tested pack original page declares CC0; pack manifests and pinned conversion URLs are saved beside records.\n- CC0 copyright does not guarantee trademark, publicity, accuracy or all other rights. No source-wide production approval.\n')
for f in glob.glob('mint_results/*.json')+glob.glob('poly_results/*.json'):
 a=json.load(open(f));a.pop('source_url_hash_matches',None);dump(root/'23_Source_Manifests'/'acquired'/pathlib.Path(f).name,a)
# Quality and tracker
pilot=[a for a in records if not a.get('supplemental')]; extra=[a for a in records if a.get('supplemental')]
stats=collections.Counter(a['classification'] for a in pilot); bycat=collections.Counter((a['category'],a['classification']) for a in pilot)
target=[dict(category=c,Indian_target=i,International_target=j,Indian_candidates=bycat[c,'Indian'],International_candidates=bycat[c,'International'],Indian_production_approved=0,International_production_approved=0) for c,i,j in zip(cats,india,international)]
dump(root/'category_targets.json',target)
storage=sum(a['file_size_bytes'] for a in pilot);actual=sum(p.stat().st_size for p in root.rglob('*') if p.is_file())
tracker={'base_commit':'15ea0f23854aa5605146839fe3f756904d659089','target_production_ready':10000,'Indian_target':7000,'International_target':3000,'sources_discovered':len(sources),'github_candidates':len(repos),'repository_root_inspections':len(inspected),'candidate_sources_with_trial_acquisitions':['Mint','Poly Haven','Quaternius via Papyszoo'],'pilot_downloaded':len(pilot),'pilot_Indian_candidates':stats['Indian'],'pilot_International_candidates':stats['International'],'supplemental_motion_trials':len(extra),'all_downloaded':len(records),'all_technical_pass':sum(a['technical_status']=='TECHNICAL_PASS' for a in records),'pilot_technical_pass':sum(a['technical_status']=='TECHNICAL_PASS' for a in pilot),'all_previews_rendered':sum(a['preview_status']=='RENDERED' for a in records),'rigged_imports':sum(a['rig_information']['armatures']>0 for a in records),'animated_imports':sum(bool(a['animation_information']['clips']) for a in records),'pose_playback_pass':sum(x['status']=='POSE_PLAYBACK_PASS_VISUAL_REVIEW_PENDING' for x in motion.values()),'hero_approved':0,'material_approved':0,'production_ready':0,'Muse_runtime_approved':0,'legacy_preserved':len(old),'pilot_original_bytes':storage,'mean_pilot_original_bytes':round(storage/len(pilot)),'estimated_10000_original_bytes_linear':round(storage/len(pilot)*10000),'checkpoint_worktree_bytes':actual,'repo_reported_size_kib_before':711263,'financial_additional_spend_inr':0,'physical_storage':'Cloud checkout; verify remote commit after push','pilot_gate':'NOT_PASSED — visual, scale, culturally accurate references, rig/animation, near-duplicates and Muse runtime outstanding','next':'Review and replace inaccurate AI geometry; acquire rigged human/animal models and verified Indian source assets; confirm storage plan before additional hundreds.'}
dump(root/'progress.json',tracker)
notes=['# V20 — pilot checkpoint','',f"Base: {tracker['base_commit']} (V18 Batch 175). V20 branch isolated; legacy 750 not overwritten.",'',f"- Verified provider-declared CC0 pilot candidates: {len(pilot)} (70 India-allocated, 30 International).",f"- Supplemental motion trials: {len(extra)}. Technical passes: {tracker['all_technical_pass']}/{len(records)}. Actual Blender preview renders: {tracker['all_previews_rendered']}.",f"- Rigged/animated imports: {tracker['rigged_imports']}/{len(records)}; sampled pose playback: {tracker['pose_playback_pass']}.",f"- Production-ready approval: 0/10,000. Hero, material and Muse approvals: 0. Source descriptions and visual thumbnails are not production gates.",f"- Source registry: {len(sources)} candidate records, {len(repos)} distinct GitHub repositories, {len(inspected)} concrete repository root/license endpoint inspections. Catalog listing counts overlap and do not count toward inventory.",f"- Original pilot bytes: {storage:,}. Mean: {storage/len(pilot):,.0f} bytes. Linear 10K estimate: {tracker['estimated_10000_original_bytes_linear']:,} bytes before previews, history and sources.",'- GitHub reported existing 711,263 KiB. GitHub recommends keeping repositories small, preferably below 1 GB and strongly below 5 GB; [limits](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github). No LFS enabled or paid storage provisioned; account-specific LFS allowance not accessible. Do not push a 23 GB projected binary library. Keep the single logical master directory and hash/version-pinned retrieval, with honest physical vs reference classification.','', '## Visual review','Contact sheets inspected across all pilot assets. The AI-generated characters and animals are static. Several garments include a mannequin-like display surface; they fail wearability until separated and fitted. Named landmark models are approximations rather than surveyed geometry. Many trees have stylized foliage; scale, anatomy, landmark fidelity and fact-specific mechanical use are outstanding. The 1K Poly Haven previews show materially differentiated objects/sample spheres, but seam, close-up and real-world scale tests remain. Two Quaternius converted models lack a rig or action despite the original animated pack; do not use as animated. Cow and worker pose samples change bones over selected clips; natural movement/contact, clothing fit and Muse runtime are still pending.','', '## Gap and resume','Keep 7,000/3,000 as approved quotas. No pilot entries count toward approved totals until gates pass. See category_targets.json. Resume with source-specific adaptation and rigorous reference review, original-format motion assets, and storage feasibility. Do not scale to 500 until the pilot quality gate passes.']
(root/'PROGRESS.md').write_text('\n'.join(notes)+'\n')
(root/'24_Quality_Reports'/'pilot_review.md').write_text('\n'.join(notes[10:])+'\n')
(root/'README.md').write_text('# 3D Master Library 10000\n\nV20 acquisition and validation checkpoint. Start with PROGRESS.md, asset_index.json and source_registry.json. The 18 asset categories each contain Indian and International directories. The first 100 are acquisition candidates, not production approvals; additional motion trials are separate. Original 750 records are preserved on the base branch and mapped in 23_Source_Manifests/legacy_mapping.json. Use 25_Muse_Integration/find_assets.py to search and validate local asset bytes; default search excludes all unapproved records. No runtime training or Muse integration approval is asserted.\n')
print(json.dumps(tracker,indent=2))
