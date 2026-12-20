import json, pathlib, urllib.request, urllib.error, hashlib, struct, concurrent.futures, time, threading, os
root=pathlib.Path('../repo-v20/3D_MASTER_LIBRARY_10000')
queue=json.load(open('pilot_queue.json')); results=pathlib.Path('mint_results'); results.mkdir(exist_ok=True)
stop=threading.Event()
def fetch(a):
 id=a['asset_id']; f=results/(id+'.json')
 if f.exists():
  prior=json.load(open(f))
  if prior.get('downloaded') and (root/prior['storage_path']).exists():return
 path=pathlib.Path(a['category'])/a['classification']/(a['source_slug']+'.glb'); dest=root/path; dest.parent.mkdir(parents=True,exist_ok=True)
 rec={**a,'storage_path':str(path),'downloaded':False}
 if stop.is_set():return
 try:
  u=urllib.request.Request(a['download_url'],headers={'User-Agent':'MuseMasterLibraryV20/1.0 (CC0 pilot acquisition)'})
  with urllib.request.urlopen(u,timeout=50) as r:
   content=r.read(25*1024*1024+1)
  if len(content)!=a['source_bytes']:raise ValueError('byte count mismatch expected %s actual %s'%(a['source_bytes'],len(content)))
  if len(content)<20 or content[:4]!=b'glTF' or struct.unpack_from('<I',content,4)[0]!=2 or struct.unpack_from('<I',content,8)[0]!=len(content):raise ValueError('invalid GLB header')
  sha=hashlib.sha256(content).hexdigest()
  if sha!=a['download_url'].split('/')[-1]: rec['source_url_hash_matches']=False
  else: rec['source_url_hash_matches']=True
  temp=dest.with_suffix('.part');temp.write_bytes(content);temp.replace(dest)
  rec.update(downloaded=True,sha256=sha,file_size_bytes=len(content),quality_status='DOWNLOADED')
 except urllib.error.HTTPError as e:
  rec['download_error']=str(e)
  if e.code in (429,403): stop.set()
 except Exception as e:rec['download_error']=str(e)
 f.write_text(json.dumps(rec,indent=2));print(id,rec.get('file_size_bytes',rec.get('download_error')),flush=True);time.sleep(.6)
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
 list(ex.map(fetch,queue))
