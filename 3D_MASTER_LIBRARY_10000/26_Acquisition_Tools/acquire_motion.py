import urllib.request,hashlib,json,pathlib,struct,concurrent.futures
root=pathlib.Path('../repo-v20/3D_MASTER_LIBRARY_10000');results=pathlib.Path('mint_results')
tree=json.load(open('papyszoo_tree.data')); pins={x['path']:x for x in tree['tree']};sha=tree['sha']
specs=[('quaternius-animatedmen','smooth_male_casual','01_Humans','Casual male (smooth stylized)','https://quaternius.com/packs/animatedmen.html'),('quaternius-ultimateanimatedanimals','cow','03_Animals','Cow (stylized rig)','https://quaternius.com/packs/ultimateanimatedanimals.html'),('quaternius-animatedfish','dolphin','05_Aquatic_Creatures','Dolphin (stylized rig)','https://quaternius.com/packs/animatedfish.html')]
def get(u):
 with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'MuseMasterLibraryV20/1.0 (CC0 motion pilot)'}),timeout=50) as r:return r.read()
def get_one(s):
 pack,name,cat,title,license_url=s; repo='https://raw.githubusercontent.com/Papyszoo/CC0-Public-Domain-Models/'+sha+'/packs/'+pack
 try:
  evidence=get(license_url).decode(errors='replace')
  metadata=json.loads(get(repo+'/pack.json'))
  assert 'CC0' in evidence and 'CC0' in str(metadata).upper(),'no CC0 evidence'
  sub='packs/'+pack+'/models/'+name+'/'+name+'.glb';url='https://raw.githubusercontent.com/Papyszoo/CC0-Public-Domain-Models/'+sha+'/'+sub;data=get(url)
  assert len(data)==pins[sub]['size'] and data[:4]==b'glTF' and struct.unpack_from('<I',data,8)[0]==len(data)
  blob=hashlib.sha1(('blob '+str(len(data))+'\0').encode()+data).hexdigest();assert blob==pins[sub]['sha'],'Git blob mismatch'
  path=pathlib.Path(cat)/'International'/'Motion_Trials'/('quaternius-'+name+'.glb');dest=root/path;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
  record=dict(asset_id='V20-QUAT-'+name.upper(),asset_name=title,source='Quaternius via Papyszoo (version-pinned CC0 conversion)',source_slug='quaternius-'+name,category=cat,classification='International',classification_evidence='General-purpose stylized motion test; supplemental, not pilot quota or hero model.',license='CC0-1.0',license_evidence=license_url,source_pack_manifest=repo+'/pack.json',original_asset_url=license_url,download_url=url,source_version=sha,original_creator='Quaternius',description='Supplemental animated rig test. Stylized appearance, hero use not approved.',commercial_use=True,modification=True,redistribution=True,attribution_required=False,storage_path=str(path),sha256=hashlib.sha256(data).hexdigest(),file_size_bytes=len(data),file_format='GLB',downloaded=True,quality_status='DOWNLOADED',muse_status='MUSE_TEST_PENDING',supplemental=True,git_blob_sha1=blob)
  (results/(record['asset_id']+'.json')).write_text(json.dumps(record,indent=2));print(title,'bytes',len(data),flush=True)
  evid=root/'22_Licenses'/'Quaternius';evid.mkdir(parents=True,exist_ok=True);(evid/(pack+'.json')).write_text(json.dumps(metadata,indent=2))
 except Exception as e:print(title,'BLOCKED',str(e),flush=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:list(ex.map(get_one,specs))
