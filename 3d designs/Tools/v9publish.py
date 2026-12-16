"""Stage exactly one tested ten-model revision from the adjacent V9 build directory."""
from v9audit import *
import shutil
start=int(sys.argv[1]);root=Path('../V9')
a=Path('asset_index.json');rows=json.loads(a.read_text())
batch=json.loads((root/f'{start}.json').read_text());passed=json.loads((root/f'pass{start}.json').read_text())
before=json.loads(Path('Quality Reports/V9_baseline.json').read_text())['assets']
after=json.loads((root/'Quality Reports/V9_revised.json').read_text())['assets']
paths=[]
for new in batch:
 k=new['id'];old=next(x for x in rows if x['id']==k);p=Path(new['path'])
 assert digest((root/p).read_bytes())==new['sha256']==passed[k][0]==after[k]['sha256']
 assert digest(p.read_bytes())==old['sha256'] and old['sha256'] in (before[k]['sha256'],new['sha256'])
 assert after[k]['degenerate']<=before[k]['degenerate'] and after[k]['nonmanifold_edges']<=before[k]['nonmanifold_edges']
 old.update(new)
 paths.append(str(p))
for p in paths:shutil.copyfile(root/p,p)
a.write_text(json.dumps(rows,separators=(',',':')))
log=Path('Quality Reports/V9_replacements.json')
history=json.loads(log.read_text()) if log.exists() else {}
for r in batch:
 k=r['id'];history[k]=dict(old=before[k]['sha256'],new=r['sha256'],blender_actions=passed[k][1],batch=start//10+1)
log.write_text(json.dumps(history,separators=(',',':')))
progress=Path('../PROGRESS.md')
line=f"- Mesh batch {start//10+1:02} • {batch[0]['id']} through {batch[-1]['id']}. {len(history)}/700 upgraded. Blender import and bounds passed. Hero approval pending."
if line not in progress.read_text():
 with progress.open('a') as f:print(line,file=f)
print(json.dumps(paths+[str(a),str(log)]))
