from pathlib import Path as P
import json,shutil
M=P('central/10K_3D_Asset_Library/Master_Control')
r=json.loads((M/'REPOSITORY_REGISTRY.json').read_text());f=M/'STORAGE_TRACKER.json';t=json.loads(f.read_text())
for k,x in t['categories'].items():
 if 'tracked_bytes' not in x:
  assert x['remote_commit']==r[k]['remote_commit']
  x['tracked_bytes']=r[k]['tracked_bytes']
s=json.loads((M/'RESUME_CHECKPOINT.json').read_text())
t.update(tracked_snapshot_bytes=sum(x['tracked_bytes'] for x in t['categories'].values()),scope='Category working trees from prior measurements plus packed additions. Excludes Git history and central repository. Actual free quota unknown.',additional_projected_raw_bytes=t['projection_raw']-s['total_asset_bytes'],limits=s['storage_limits']['source'],limits_summary='GitHub file enforcement 100 MB, push limit 2 GB, recommended repository size 10 GB. Check history size and provider restrictions before scaling.',staging_free_at_checkpoint=shutil.disk_usage('.').free)
f.write_text(json.dumps(t,indent=2)+'\n')
