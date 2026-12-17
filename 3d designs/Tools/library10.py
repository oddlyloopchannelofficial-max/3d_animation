"""Run inside 3d designs. Search never grants production clearance."""
from pathlib import Path
import json,sys,hashlib,re,collections
def save(path,data):
 Path(path).write_text(json.dumps(data,separators=(',',':'),ensure_ascii=False)+'\n')
def category(x):
 p=x['path'].split('/')
 return '/'.join(p[:2] if p[0]=='Humans' else p[:1])
def rebuild(a,parent,batch):
 assert len(a)==len(set(x['id'] for x in a))==len(set(x['path'].casefold() for x in a))==750
 assert collections.Counter(collections.Counter(map(category,a)).values())=={50:15}
 assert sum(x['path'].endswith('.glb') for x in a)==700
 rows=[]; done=[]; todo=[];packs=[]
 for x in a:
  p=Path(x['path']);assert not p.is_absolute() and '..' not in p.parts
  pack=p.suffix=='.zip';i=x['id']
  (packs if pack else done if x['version']>=9 else todo).append(i)
  row=dict(id=i,name=x['name'],category=category(x),uri=x['path'],sha256=x['sha256'],status='VISUAL_REVIEW_PENDING',stage='INITIAL_UPGRADE_COMPLETED' if i in done else 'CREATED',muse='PENDING',source=x.get('source_v10') or x.get('source_v9') or x.get('refinement') or x['source'],preview=x.get('preview'),evidence=x.get('report_v10',x.get('checks')),selectable=False)
  if pack:row.update(surface=x.get('surface'))
  else:row.update(up=x.get('up'),units=x.get('units'),bounds=x.get('bounds'),joints=x.get('bones'),clips=x.get('clips',[]),host=x.get('host'),materials='GLB primitive bindings')
  if x.get('status')=='REWORK_REQUIRED':row['status']='REWORK_REQUIRED'
  rows.append(row)
 todo.sort(key=lambda i:({'FUR':0,'OBJ':1}.get(i.split('_')[0],2),i))
 save('asset_manifest.json',rows)
 save('Quality Reports/resume.json',dict(parent_sha=parent,tip='git rev-parse HEAD',batch=batch,phase='Initial upgrades',completed=done,remaining=todo,next_id=todo[0] if todo else None,materials=packs,visual_pending=[x['id'] for x in a],muse_pending='All IDs in visual_pending. No connected Muse runtime.',hero=[],production_ready=[],failures='See Quality Reports and index limitations. Missing evidence is pending.',resume='Read PROGRESS.md. Verify current branch SHA, then check original SHA256 against index before editing next_id. Use source in manifest. Review five or fewer, update both catalogues and evidence, push fast-forward, read back hashes.'))
 Path('PROGRESS.md').write_text(f"""# Library checkpoint · batch {batch}

{len(done)}/700 initial model upgrades. {len(todo)} remaining. Next **{todo[0] if todo else 'full visual review'}**.
Zero hero and material approvals. All 750 need final visual and runtime tests.
Parent commit `{parent}`. The containing commit supplies its own SHA via git rev-parse HEAD.
See [resume list](Quality%20Reports/resume.json) for exact IDs and [history](../PROGRESS.md) for prior batches.
""")
if __name__=='__main__':
 args=sys.argv[1:]
 if args[0]=='build':rebuild(json.load(open('asset_index.json')),args[1],int(args[2]))
 else:
  for x in json.load(open('asset_manifest.json')):
   if all(t.casefold() in (' '.join([x['id'],x['name'],x['category'],*x.get('clips',[])])).casefold() for t in args if t!='--verify'):
    if '--verify' in args:assert hashlib.sha256(Path(x['uri']).read_bytes()).hexdigest()==x['sha256'],x['id']
    print(json.dumps(x,ensure_ascii=False))
