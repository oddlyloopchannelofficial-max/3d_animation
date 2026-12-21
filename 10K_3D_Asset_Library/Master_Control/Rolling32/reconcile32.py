from pathlib import Path as P
import json
D=P('central/10K_3D_Asset_Library');f=D/'Master_Control/STORAGE_TRACKER.json'
r=json.loads(f.read_text());s=json.loads((D/'resume_checkpoint.json').read_text())
a=json.loads((D/'asset_index.json').read_text())
for k,v in r['categories'].items():
 if v['remote_commit']==s['commits'][k]:continue
 xs=[x for x in a if x['repository']==k];new=xs[v['downloads']:]
 assert new and all(x['batch']>=66 for x in new) and new[-1]['revision']==s['commits'][k]
 v.update(remote_commit=s['commits'][k],downloads=len(xs),raw_bytes=v['raw_bytes']+sum(x['files'][0]['bytes'] for x in new),tracked_bytes=v['tracked_bytes']+sum(x['files'][0]['package']['bytes'] for x in new))
if __name__=='__main__' and __import__('sys').argv[1:]:f.write_text(json.dumps(r,indent=2)+'\n')
