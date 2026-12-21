import json,hashlib,gzip,sys,subprocess,shutil
from pathlib import Path as P
B=int(sys.argv[1]);root=P('central/10K_3D_Asset_Library');M=root/'Master_Control';repo='muse-3d-objects';owner='oddlyloopchannelofficial-max/'
def git(d,*args):return subprocess.check_output(['git','-C',d,*args]).decode().strip()
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p):return json.loads(p.read_text())
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
a=read(root/'asset_index.json');m=read(root/'manifest.json');s=read(root/'resume_checkpoint.json');q=read(M/'QUALITY_TRACKER.json');l=read(M/'LICENSE_REGISTRY.json');t=read(M/'STORAGE_TRACKER.json');c=read(M/'MASTER_ASSET_INDEX.json')
assert len(a)==s['actual_downloaded']==m['actual_downloaded'] and s['next_batch']==B
rev=git('objects','rev-parse','HEAD');prev=git('central','rev-parse','HEAD')
assert rev==git('objects','ls-remote','origin','HEAD').split()[0]
region='Indian' if B==14 else 'International'
entries=[];raw=packed=0
plan=read(P('plans'+str(B)));data=plan['eligible']
pin='a028d38f220534dfbc9f1ec486f6d2a4f0470c64'
src='https://github.com/mintdotgg/free-3d-models/blob/'+pin+'/README.md#license'
assert 'CC0 1.0 Universal' in P('lic28').read_text()
for p in sorted(P('objects/Delivery/V25').glob('V29-MINT-*.glb.gz')):
 id=p.name.split('.')[0];i=id.split('-')[-1]
 if id in m['asset_ids']:continue
 x=data[id];i=x['slug'];region='Indian' if x['ref'] else 'International';s[region]+=1;f=P('b'+str(B)+'/'+i+'.glb');v=read(P(str(f)+'.json'));b=f.read_bytes();z=p.read_bytes();path=str(p.relative_to('objects'));blob=git('objects','rev-parse',rev+':'+path)
 assert len(z)<100*1024**2 and gzip.decompress(z)==b and sha(b)==x['sha256'] and x['geometry']==v['geometry']
 assert sha(b) not in [r['sha256'] for r in a] and git('objects','hash-object',str(p.absolute()))==blob
 if B>14 or i in ['150702','145695','387678']:assert (P('verify')/path).read_bytes()==z
 raw+=len(b);packed+=len(z)
 name=x['name'];url=x['url'];creator='Mint AI 3D Modeler (provider reported)';lic='CC0-1.0'
 pp='Previews/'+id+'.jpg';shutil.copyfile(str(f)+'.jpg',M/pp);pic=(M/pp).read_bytes();preview='Master_Control/'+pp
 pu='https://github.com/'+s['repository']+'/blob/'+s['branch']+'/'+root.name+'/'+preview
 dest='Assets/'+region+'/'+id+'.glb'
 files=[dict(path=dest,bytes=len(b),sha256=sha(b),package=dict(path=path,git_blob=blob,sha256=sha(z),bytes=len(z),retrieval_url='https://api.github.com/repos/'+owner+repo+'/git/blobs/'+blob))]
 context=x['scene']+'. Generic Mint AI model. Scene reference only, physical dimensions and local origin unverified.'
 a.append(dict(asset_id=id,asset_name=name,classification=region,category='objects',batch=B,original_source_url=url,original_creator=creator,license=lic,license_evidence=src,primary_repository_path=dest,repository=repo,revision=rev,files=files,sha256=sha(b),preview_path=pu,github_verification_status='PINNED',validation='Master_Control/QUALITY_TRACKER.json#'+id,production_approval_status='PENDING',muse_compatibility_status='PENDING',context=context,regional_reference=x['ref']))
 c.append(dict(id=id,name=name,source=url,download=x['download'],sha256=sha(b),bytes=len(b),path=dest,batch=B,region=region,context=context,regional_reference=x['ref'],repo=repo,category='objects',primary_sha256=sha(b),files=files,remote_commit=rev,remote_verified=True,master_commit=None,repository_url='https://github.com/'+owner+repo,preview=preview,preview_local=pp,preview_file=dict(path=pp,bytes=len(pic),sha256=sha(pic)),preview_url=pu,license=lic,creator=creator,evidence=src,redistribution=lic,attribution_required=False,quality_grade='REVIEW_REQUIRED',status='REVIEW_REQUIRED',selectable=False,counted_download=True,dependencies=[],textures=len(v['textures']),muse_compatibility='LIVE_TEST_PENDING',tags=(name+' '+context).lower().split(),validation='Master_Control/QUALITY_TRACKER.json',visual_review='Single view screened. Production review pending.'))
 q[id]=v;l['records'][id]=[lic,src];m['asset_ids'].append(id)
 entries.append(dict(path=path,sha=blob,verified=True,source=url,license=lic,evidence=src,packed_sha256=sha(z),**x))
N=len(entries);total=len(a);assert N==len(data) and len(set(m['asset_ids']))==total
exclude=plan['held']
for x in exclude.values():x['status']='excluded from count'
report=f'V29_{B:03}.json'
write(M/report,dict(candidate_review=read(P('notes'+str(B))),catalog='https://github.com/mintdotgg/free-3d-models/blob/'+pin+'/catalog.json',catalog_sha256=sha(P('c28').read_bytes()),license_sha256=sha(P('lic28').read_bytes()),previous_master=prev,receipts=[dict(sha=rev,repo=owner+repo,entries=entries)],original_bytes=raw,packed_bytes=packed,excluded=exclude,verification='Remote Git checkout, blob ID, gzip CRC and catalog byte count and original SHA256, normalized vertices compared against available fingerprints. Blender mesh and image checks. Single view screened.'))
s['commits'][repo]=rev
s.update(version=29,verified_prior_master=prev,latest_verified_commit_sha=prev,completed_batch=B,next_batch=B+1,unfinished_batch=B+1,actual_downloaded=total,remaining=10000-total,remaining_Indian=7000-s['Indian'],remaining_International=3000-s['International'],catalog_count=len(c),license_records=total,basic_checks=total,github_stored_verified=total,source_files=s['source_files']+N,total_asset_bytes=s['total_asset_bytes']+raw,pending_uploads=[],batch_receipt='Master_Control/'+report,review_pending=s["review_pending"]+list(exclude),next='Verify current master head and category pins. Keep component and checksum exclusions. Continue Indian discovery.')
s.pop('remote_metadata_and_preview_sha_matches',None)
for p,d in [('asset_index',a),('resume_checkpoint',s),('Master_Control/RESUME_CHECKPOINT',s),('Master_Control/MASTER_ASSET_INDEX',c),('Master_Control/QUALITY_TRACKER',q),('Master_Control/LICENSE_REGISTRY',l)]:write(root/(p+'.json'),d)
m['categories']['objects']+=N;m.update(actual_downloaded=total,Indian=s['Indian'],International=s['International'],github_stored_verified=total,latest_completed_batch=B,asset_bytes=s['total_asset_bytes'],asset_index_sha256=sha((root/'asset_index.json').read_bytes()),master_catalog_sha256=sha((M/'MASTER_ASSET_INDEX.json').read_bytes()))
write(root/'manifest.json',m)
o=t['categories'][repo];o.update(remote_commit=rev,downloads=o['downloads']+N,raw_bytes=o['raw_bytes']+raw,tracked_bytes=o['tracked_bytes']+packed)
t.update(version=29,projection_raw=round(s['total_asset_bytes']*10000/total))
write(M/'STORAGE_TRACKER.json',t)
(root/'PROGRESS.md').write_text(f"""# V29 · Batch {B:03}

{total:,} of 10,000 downloaded and stored. {10000-total:,} remaining. Indian focus {s['Indian']:,} of 7,000 and international {s['International']:,} of 3,000. Prior scene classifications remain provisional. Two generated studies excluded.

Mint supplied {N} CC0 models in this batch. Original size {raw:,} bytes, packed size {packed:,} bytes. See [receipt and exclusions](Master_Control/{report}). The library contains {s['total_asset_bytes']:,} original bytes. Storage for the full target remains unconfirmed.

Regional counts describe scene use. Generic models are not authenticated local objects. {len(exclude)} candidates remain excluded. Next batch {B+1:03}.

Blender 4.3.2 imported the new models. Geometry, textures and single views were checked. Scale, cultural context, production approval, rigging, animation and live Muse support require separate review. Additional spend ₹0.
""")
print(total,N,raw,packed,o)
