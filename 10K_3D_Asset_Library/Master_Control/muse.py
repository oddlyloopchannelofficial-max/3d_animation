"""Search Muse review assets and verify all file bytes before opening them."""
import gzip,io
from pathlib import Path
import time,base64,concurrent.futures,json,sys,subprocess,re,hashlib,argparse
D=Path(__file__).resolve().parent
def parse():
 p=argparse.ArgumentParser()
 p.add_argument('query');p.add_argument('--categories',type=Path);p.add_argument('--cache',type=Path,default=Path('muse-cache'))
 p.add_argument('--delivery',type=Path,help='Require a verified compact GLB from this delivery folder')
 p.add_argument('--review',action='store_true',help='Fetch the repaired copy when available')
 p.add_argument('--study',action='store_true',help='Fetch the portrait blend file')
 p.add_argument('--id',action='store_true');p.add_argument('--load',action='store_true')
 return p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else None)
def words(text):return set(re.findall('[a-z0-9]+',text.lower()))-set('a an the find realistic create in wearing generate retrieve and of for'.split())
def attribution(a,path):
 if not a.get('attribution_required'):return path
 notice=a.get('attribution_notice')
 if not notice:raise ValueError('Missing required attribution notice')
 dest=path.with_suffix(path.suffix+'.LICENSE.txt')
 if dest.exists():
  if dest.read_text()!=notice:raise ValueError('Existing attribution notice mismatch')
 else:
  with dest.open('x') as out:out.write(notice)
 return path
def resolve(a,args):
 if getattr(args,'delivery',None):
  if args.review or args.study:raise ValueError('Select one derivative')
  match=next((r for r in json.loads((D/'compact.json').read_text()) if r['id']==a['id']),None)
  if not match or (match['repo'],match['path'],match['source_sha256'])!=(a['repo'],a['path'],a['primary_sha256']):raise ValueError('Missing or stale compact profile')
  root=args.delivery.resolve()
  path=(root/match['repo']/match['path']).resolve()
  if root not in path.parents or hashlib.sha256(path.read_bytes()).hexdigest()!=match['sha256']:raise ValueError('Invalid compact file')
  return attribution(a,path)
 files=a['files'];primary=a['path']
 if args.review and a.get('review_files'):
  files=a['review_files'];primary='Review/'+primary
 if args.study:
  files=[a['study_file']];primary=files[0]['path']
 def one(f):
  rel=Path(f['path'])
  if rel.is_absolute() or '..' in rel.parts or a['repo'] not in (D/'repos').read_text().split():raise ValueError(rel)
  dest=(args.cache/a['repo']/rel).resolve()
  if args.cache.resolve() not in dest.parents:raise ValueError('Outside cache')
  candidates=[dest]
  if args.categories:candidates.append(args.categories/a['repo']/rel)
  if a['master_commit'] and not (args.review or args.study):candidates.append(D.parent/rel)
  src=next((p for p in candidates if p.is_file()),None)
  if src:b=src.read_bytes()
  elif 'package' in f:
   pkg=f['package']
   def read_blob(entry):
    blob=entry['git_blob']
    if not re.fullmatch('[0-9a-f]{40}',blob):raise ValueError('Blob')
    local=args.categories/a['repo']/entry['path'] if args.categories else None
    if local and local.is_file():data_bytes=local.read_bytes()
    else:
     url='repos/oddlyloopchannelofficial-max/'+a['repo']+'/git/blobs/'+blob
     data=json.loads(subprocess.check_output(['gh','api',url],timeout=90))
     if data['sha']!=blob or data['encoding']!='base64':raise ValueError('Blob response')
     data_bytes=base64.b64decode(data['content'],validate=False)
    if len(data_bytes)!=entry['bytes'] or hashlib.sha256(data_bytes).hexdigest()!=entry['sha256']:raise ValueError('Corrupt package part')
    return data_bytes
   if pkg.get('parts'):
    if not re.fullmatch(r'Delivery/V32/[A-Z0-9-]+\.(?:glb|stl)\.gz',pkg['path']):raise ValueError('Multipart package path')
    if len(pkg['parts'])>1000:raise ValueError('Too many parts')
    packed_buffer=io.BytesIO()
    for i,part in enumerate(pkg['parts']):
     if part['path']!=pkg['path']+f'.part{i:03d}':raise ValueError('Multipart order or path')
     packed_buffer.write(read_blob(part))
     if packed_buffer.tell()>pkg['bytes']:raise ValueError('Multipart length exceeded')
    packed=packed_buffer.getvalue()
    if len(packed)!=pkg['bytes']:raise ValueError('Multipart length')
   else:
    if not re.fullmatch(r'Delivery/V25/[A-Z0-9-]+\.(?:glb|stl)\.gz',pkg['path']):raise ValueError('Package path')
    packed=read_blob(pkg)
   if hashlib.sha256(packed).hexdigest()!=pkg['sha256']:raise ValueError('Corrupt package')
   with gzip.GzipFile(fileobj=io.BytesIO(packed)) as stream:b=stream.read(f['bytes']+1)
   if len(b)!=f['bytes']:raise ValueError('Invalid expanded length')
  elif f.get('git_blob'):
   blob=f['git_blob'];assert re.fullmatch('[0-9a-f]{40}',blob)
   url='repos/oddlyloopchannelofficial-max/'+a['repo']+'/git/blobs/'+blob
   for attempt in range(4):
    try:
     data=json.loads(subprocess.check_output(['gh','api',url],timeout=75));break
    except (subprocess.CalledProcessError,subprocess.TimeoutExpired):
     if attempt==3:raise
     time.sleep(2**attempt)
   assert data['sha']==blob and data['encoding']=='base64'
   b=base64.b64decode(data['content'])
  else:
   url=('https://raw.githubusercontent.com/oddlyloopchannelofficial-max/3d_animation/'+a['master_commit']+'/10K_3D_Asset_Library/'+rel.as_posix()) if a['master_commit'] else a['download']
   if not url.startswith(('https://raw.githubusercontent.com/oddlyloopchannelofficial-max/','https://cdn.mint.gg/owned-artifacts/')):raise ValueError(url)
   b=subprocess.check_output(['curl','-fsSL','--max-time','90','--retry','2',url])
  if hashlib.sha256(b).hexdigest()!=f['sha256']:raise ValueError('Checksum mismatch '+str(rel))
  if dest!=src:
   dest.parent.mkdir(parents=True,exist_ok=True)
   with dest.open('xb') as out:out.write(b)
 with concurrent.futures.ThreadPoolExecutor(3) as pool:list(pool.map(one,files))
 return attribution(a,(args.cache/a['repo']/primary).resolve())
if __name__=='__main__':
 args=parse();items=json.loads((D/'MASTER_ASSET_INDEX.json').read_text())
 if args.id:
  a=next(i for i in items if i['id']==args.query)
  path=resolve(a,args);print(path)
  if args.load:
   import bpy
   if path.suffix=='.blend':bpy.ops.wm.open_mainfile(filepath=str(path),use_scripts=False)
   elif path.suffix=='.stl':
    if bpy.ops.wm.stl_import(filepath=str(path))!={'FINISHED'}:raise RuntimeError(path)
   elif path.suffix in ('.gltf','.glb'):
    if bpy.ops.import_scene.gltf(filepath=str(path))!={'FINISHED'}:raise RuntimeError(path)
   else:
    for f in a["files"]:bpy.data.images.load(str((args.cache/a["repo"]/f["path"]).resolve()))
 else:
  q=words(args.query)
  def score(a):
   return (-4 if 'cartoon' in a['name'].lower() and 'cartoon' not in q else 0)+5*len(q&words(a['name']))+2*len(q&words(a['region']+' '+a['repo']))+len(q&words(a.get('description','')+' '+' '.join(a.get('tags',[]))))
  for a in sorted(items,key=score,reverse=True)[:8]:
   if score(a):print(a['id'],a['name'],a['status'])
