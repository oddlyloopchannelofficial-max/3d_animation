"""Search the V24 manifest and resolve an exact asset with verified dependencies."""
from pathlib import Path
import json,sys,subprocess,re,hashlib,argparse
D=Path(__file__).resolve().parent
def parse():
 p=argparse.ArgumentParser()
 p.add_argument('query');p.add_argument('--categories',type=Path);p.add_argument('--cache',type=Path,default=Path('muse-cache'))
 p.add_argument('--id',action='store_true');p.add_argument('--load',action='store_true')
 return p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else None)
def words(text):return set(re.findall('[a-z0-9]+',text.lower()))-set('a an the find realistic create in wearing generate retrieve and of for'.split())
def resolve(a,args):
 for f in a['files']:
  rel=Path(f['path'])
  if rel.is_absolute() or '..' in rel.parts or a['repo'] not in (D/'repos').read_text().split():raise ValueError(rel)
  dest=args.cache/a['repo']/rel
  candidates=[dest]
  if args.categories:candidates.append(args.categories/a['repo']/rel)
  if a['master_commit']:candidates.append(D.parent/rel)
  src=next((p for p in candidates if p.is_file()),None)
  if src:b=src.read_bytes()
  else:
   url=('https://raw.githubusercontent.com/oddlyloopchannelofficial-max/3d_animation/'+a['master_commit']+'/10K_3D_Asset_Library/'+rel.as_posix()) if a['master_commit'] else a['download']
   if not url.startswith(('https://raw.githubusercontent.com/oddlyloopchannelofficial-max/','https://cdn.mint.gg/owned-artifacts/')):raise ValueError(url)
   b=subprocess.check_output(['curl','-fsSL','--max-time','90','--retry','2',url])
  if hashlib.sha256(b).hexdigest()!=f['sha256']:raise ValueError('Checksum mismatch '+str(rel))
  if dest!=src:
   dest.parent.mkdir(parents=True,exist_ok=True)
   with dest.open('xb') as out:out.write(b)
 return (args.cache/a['repo']/a['path']).resolve()
if __name__=='__main__':
 args=parse();items=json.loads((D/'MASTER_ASSET_INDEX.json').read_text())
 if args.id:
  a=next(i for i in items if i['id']==args.query)
  path=resolve(a,args);print(path)
  if args.load:
   import bpy
   if path.suffix in ('.gltf','.glb'):assert bpy.ops.import_scene.gltf(filepath=str(path))=={'FINISHED'}
   else:
    for f in a['files']:bpy.data.images.load(str((args.cache/a['repo']/f['path']).resolve()))
 else:
  q=words(args.query)
  def score(a):
   return (-4 if 'cartoon' in a['name'].lower() and 'cartoon' not in q else 0)+5*len(q&words(a['name']))+2*len(q&words(a['region']+' '+a['repo']))+len(q&words(a.get('description','')))
  for a in sorted(items,key=score,reverse=True)[:8]:
   if score(a):print(a['id'],a['name'],a['status'])
