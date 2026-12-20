import bpy,json,pathlib,os,numpy as np
from mathutils import Vector
root=pathlib.Path(os.environ['MASTER_ROOT']).resolve();research=pathlib.Path(os.environ['RESEARCH_ROOT'])
out=root/'24_Quality_Reports'/'motion';out.mkdir(parents=True,exist_ok=True)
for f in sorted((research/'mint_results').glob('V20-QUAT-*.json')):
 a=json.load(open(f));rec={'asset_id':a['asset_id'],'status':'MOTION_REVIEW_PENDING','clips':[]}
 try:
  bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(root/a['storage_path']))
  rigs=[x for x in bpy.context.scene.objects if x.type=='ARMATURE'];actions=list(bpy.data.actions); rec['rig_count']=len(rigs);rec['clip_count']=len(actions)
  if not rigs or not actions:rec['status']='BLOCKED_NO_IMPORTED_RIG_OR_ACTION'
  else:
   arm=rigs[0];arm.animation_data_create()
   for track in arm.animation_data.nla_tracks:track.mute=True
   for action in actions:
    if not any(k in action.name.lower() for k in ('walk','idle','run','swim','gallop')):continue
    arm.animation_data.action=action;start,end=action.frame_range
    samples=[]
    for frame in np.linspace(start,end,7):
     bpy.context.scene.frame_set(int(frame),subframe=float(frame)-int(frame));bpy.context.view_layer.update()
     sample=np.array([tuple(arm.matrix_world @ b.head) for b in arm.pose.bones]);samples.append(sample)
    max_delta=float(max(np.linalg.norm(x-samples[0],axis=1).max() for x in samples))
    # Bone movement indicates actual pose playback, not visual motion approval.
    rec['clips'].append({'action':action.name,'frame_range':[float(start),float(end)],'sample_count':len(samples),'max_head_displacement_m':max_delta,'pose_changes':max_delta>1e-5})
   rec['status']='POSE_PLAYBACK_PASS_VISUAL_REVIEW_PENDING' if any(x['pose_changes'] for x in rec['clips']) else 'REWORK_REQUIRED_NO_POSE_CHANGE'
 except Exception as e:rec['status']='ERROR';rec['error']=str(e)
 (out/(a['asset_id']+'.json')).write_text(json.dumps(rec,indent=2));print('MOTION_RESULT',rec['asset_id'],rec['status'],len(rec['clips']),flush=True)
