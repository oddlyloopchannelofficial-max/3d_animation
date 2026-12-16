"""Classify reviewed assets and link the proof sheets. No model writes."""
from pathlib import Path
import json,collections,hashlib
p=Path('asset_index.json')
rows=json.loads(p.read_text())
issues={'ANM_034':'Rebuild primate torso and joint hierarchy for climbing.','ANM_035':'Quadruped template does not capture gorilla shoulders, arms or knuckle contact.','ANM_036':'Primate anatomy and hand support are inadequate.','ANM_037':'Requires bipedal hopping, long hind feet and tail support.','ANM_045':'Shell and limb intersections require rebuilding.','CLO_015':'Drape reads as a towel rather than a broad shoulder wrap.','CLO_023':'Bib and straps need a continuous sewn structure.','BRD_013':'Train needs continuous feather vanes and a natural folded pose.'}
for r in rows:
 if r['format']=='GLB':
  group=r['id'].split('_')[0];r['proof']='Previews/Proof_'+group+'.jpg'
  assert Path(r['proof']).exists(),r['id']
  if not r.get('preview'):r['preview']=r['proof']
 if r['id'][:7] in issues and r.get('version',1)<3:
  r.update(status='REJECTED',limitations=issues[r['id'][:7]],default_selection=False)
 elif r['status']=='REQUIRES_VISUAL_REVIEW':r['default_selection']=False
 assert hashlib.sha256(Path(r['path']).read_bytes()).hexdigest()==r['sha256']
assert len(rows)==len(set(x['sha256'] for x in rows))==750
p.write_text(json.dumps(rows,indent=1))
status=collections.Counter(r['status'] for r in rows)
print(status)
Path('Quality Reports/Review.json').write_text(json.dumps(dict(inventory=len(rows),quality=status,blocked=issues,revision_note='Eight failed first versions were revised. Keep the current studies out of automatic selection until detailed motion review. The blocked map records the original findings.',technical='700 Blender imports. 50 ZIP integrity checks. No hero sign-off.',scope='Rest poses, sampled movement and staged Blender frames. No complete Muse playback or collision certification.'),indent=2))
