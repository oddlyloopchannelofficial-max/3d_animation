"""Cross-check a committed batch range against Git, both catalogues and its Blender evidence."""
import json,subprocess,hashlib,sys
from pathlib import Path
from PIL import Image
from v10_batch import inspect
def read(p):return json.loads(Path(p).read_text())
def verify(start,end):
 index={x['id']:x for x in read('asset_index.json')}
 manifest={x['id']:x for x in read('asset_manifest.json')}
 r=read('Quality Reports/resume.json')
 assert len(index)==len(manifest)==750 and set(index)==set(manifest)
 paths=set(subprocess.check_output(['git','ls-tree','--name-only','-rz','HEAD']).decode().split('\0'))
 assert all(i['path'] in paths and i['sha256']==manifest[k]['sha256'] and i['path']==manifest[k]['uri'] for k,i in index.items())
 assert set(r['completed'])=={i for i,x in manifest.items() if x['stage']=='INITIAL_UPGRADE_COMPLETED'}
 found={}
 for num in range(start,end+1):
  report=read('Quality Reports/V10_%d.json'%num)
  with Image.open(report['preview']) as im:
   assert im.size==(360*len(report['metrics']),330);im.verify()
  for x in report['metrics']:
   k=x['id'];assert k not in found
   item=index[k];path=Path(item['path'])
   actual=inspect(path)
   assert all(actual[field]==x[field]==item[field] for field in actual),k
   assert item['sha256']!=x['previous'] and k in r['completed']
   assert subprocess.check_output(['git','hash-object',str(path)]).strip()==subprocess.check_output(['git','rev-parse','HEAD:3d designs/'+str(path)]).strip()
   rows=report['surface'][k]
   assert all(row[key]==0 for row in rows for key in ('zero_area','nonmanifold_gt2','invalid_normal','collapsed_uv'))
   found[k]=dict(batch=num,sha256=item['sha256'],indexed_boundary_edges=sum(row['boundary'] for row in rows))
 return dict(first=start,last=end,count=len(found),checks='GLB, finite attributes, image decode, catalogues, Git blob and report metrics. Indexed boundaries include UV splits. No watertight, motion, license or visual certification.',models=found)
if __name__=='__main__':print(json.dumps(verify(int(sys.argv[1]),int(sys.argv[2])),separators=(',',':')))
