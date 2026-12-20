import json,pathlib,urllib.request,urllib.error,hashlib,time,concurrent.futures,os,threading
root=pathlib.Path('../repo-v20/3D_MASTER_LIBRARY_10000'); results=pathlib.Path('poly_results');results.mkdir(exist_ok=True)
sources={'model':json.load(open('poly_models.data')),'texture':json.load(open('poly_textures.json')),'hdri':json.load(open('poly_hdris.json'))}
selection=[('model','ArmChair_01','13_Furniture'),('model','SchoolDesk_01','13_Furniture'),('model','CoffeeCart_01','14_Everyday_Objects'),('texture','bamboo_wall','17_Materials_Textures'),('texture','aerial_mud_1','17_Materials_Textures'),('texture','anti_skid_tiles','17_Materials_Textures'),('texture','american_walnut_veneer','17_Materials_Textures'),('hdri','aarfontein_sunrise','18_HDRI_Environments'),('hdri','abandoned_greenhouse','18_HDRI_Environments'),('hdri','abandoned_bakery','18_HDRI_Environments')]
stop=threading.Event()
def get(url):
 with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'MuseMasterLibraryV20/1.0 (CC0 asset validation; Powered by Poly Haven)'}),timeout=50) as r:return r.read(32*1024*1024+1)
def acquire(t):
 kind,key,cat=t
 if stop.is_set():return
 a=sources[kind][key]
 rec=dict(asset_id='V20-PH-'+key.upper(),asset_name=a['name'],source='Poly Haven',source_slug=key,category=cat,classification='International',classification_evidence='General-use material/model or non-Indian location; no India claim.',license='CC0-1.0',license_evidence='https://polyhaven.com/license',api_terms='https://github.com/Poly-Haven/Public-API/blob/master/ToS.md',commercial_use=True,modification=True,redistribution=True,attribution_required=False,original_asset_url='https://polyhaven.com/a/'+key,original_creator=', '.join(a.get('authors',{})),description=a.get('description',''),source_version=a.get('files_hash'),files=[],quality_status='DOWNLOAD_PENDING',muse_status='MUSE_TEST_PENDING',downloaded=False)
 sub=pathlib.Path(cat)/'International'/key
 d=root/sub;d.mkdir(parents=True,exist_ok=True)
 try:
  manifest_url='https://api.polyhaven.com/files/'+key
  files=json.loads(get(manifest_url)); rec['download_manifest_url']=manifest_url; rec['storage_path']=str(sub)
  chosen={}
  if kind=='model':
   g=files['gltf']['1k']['gltf']; chosen[g['url'].split('/')[-1]]=g
   chosen.update(g.get('include',{}));rec['entry_file']=g['url'].split('/')[-1]; rec['file_format']='glTF+BIN+textures'
  elif kind=='texture':
   for channel in ['Diffuse','diff','nor_gl','Rough','rough','Metal','metal','Displacement','disp','AO','ao','arm']:
    if channel not in files:continue
    opts=files[channel].get('1k',{})
    item=opts.get('jpg') or opts.get('png') or opts.get('exr')
    if item:chosen[item['url'].split('/')[-1]]=item
   if len(chosen)<2: raise ValueError('No complete material map set: '+str(list(files)))
   rec['file_format']='PBR map set'
  else:
   o=files['hdri']['1k']; item=o.get('hdr') or o.get('exr');chosen[item['url'].split('/')[-1]]=item;rec['entry_file']=item['url'].split('/')[-1];rec['file_format']='HDRI'
  for rel,item in chosen.items():
   path=d/rel;path.parent.mkdir(parents=True,exist_ok=True);data=get(item['url'])
   if len(data)!=item['size'] or hashlib.md5(data).hexdigest()!=item['md5']:raise ValueError('Hash/size mismatch: '+rel)
   path.write_bytes(data);rec['files'].append(dict(path=str(sub/pathlib.Path(rel)),url=item['url'],bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),provider_md5=item['md5']))
   time.sleep(.3)
  rec.update(downloaded=True,quality_status='DOWNLOADED',file_size_bytes=sum(x['bytes'] for x in rec['files']),sha256=hashlib.sha256(''.join(sorted(x['sha256'] for x in rec['files'])).encode()).hexdigest(),hash_type='SHA-256 of sorted constituent SHA-256 strings')
 except urllib.error.HTTPError as e:
  rec['download_error']=str(e)
  if e.code in (429,403):stop.set()
 except Exception as e:rec['download_error']=str(e)
 (results/(key+'.json')).write_text(json.dumps(rec,indent=2)); print(key,rec.get('file_size_bytes',rec.get('download_error')),flush=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:list(ex.map(acquire,selection))
