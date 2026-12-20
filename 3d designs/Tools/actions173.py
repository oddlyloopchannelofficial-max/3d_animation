"""Build the offline action lookup from the master folder. Never write approvals."""
import json
from pathlib import Path
from runtime168 import checked
a,b,groups=checked(*[json.loads(Path(n+'.json').read_text()) for n in ['asset_index','asset_manifest']])
actions={}
for uid,x in b.items():
 for action in x.get('clips',[]):
  row={'id':uid,'path':x['uri'],'sha256':x['sha256'],'joints':x.get('joints'),'host':x.get('host'),'status':x['status'],'use':'review_only'}
  if action=='Walk' and uid in ['HUM_AME_001','ANM_007_Dog']:
   row['trial_only']={'model':'human169.glb' if uid.startswith('HUM') else 'dog171.glb','speed_m_s':.81*.88 if uid.startswith('HUM') else .31257795440303643*1.44,'playback_rate':.88 if uid.startswith('HUM') else 1.44,'axis':'glTF +Z, Blender -Y','evidence':'Quality Reports/V18/travel172.json'}
  actions.setdefault(action,[]).append(row)
data={'scope':'Primary embedded clips only. Idle trial excluded. Resolve by asset ID and verify the hash. Do not retarget by bone count. Match hierarchy, rest matrices, joint order and scale. Crossfade at compatible contacts only after checking foot drift. Apply parent travel once. No automatic selection.','assets':len({x['id'] for rows in actions.values() for x in rows}),'bindings':sum(map(len,actions.values())),'actions':actions}
print(data['assets'],data['bindings'],len(actions))
Path('actions173.json').write_text(json.dumps(data,separators=(',',':')))
