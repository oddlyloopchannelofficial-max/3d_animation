import sys,glob,json,hashlib,gzip
from pathlib import Path as P
def read(p):return json.loads(P(p).read_text())
B=sys.argv[1];m=P(glob.glob('central/10*/Master_Control')[0]);a=read(m/'MASTER_ASSET_INDEX.json');q=read(m/'QUALITY_TRACKER.json')
seen={v.get('geometry') for v in q.values()};hashes={x.get('primary_sha256') for x in a}
data={x['slug']:x for x in read('c28')};eligible={};held={}
review=open('pass'+B).read().split();notes=read(P('notes'+B))
for i in open('sel'+B).read().split():
 x=data[i];p=P('b'+B+'/'+i+'.glb');hold=dict(source=x['url'],download=x['glbUrl'])
 if not p.exists():held[i]=dict(**hold,reason='Unavailable');continue
 b=p.read_bytes();sha=hashlib.sha256(b).hexdigest();hold.update(sha256=sha)
 if i not in review:held[i]=dict(**hold,reason='Import, texture or tiny triangle hold');continue
 n=review.index(i)+1;v=read(str(p)+'.json')
 assert x['glbBytes']==len(b) and v['uv'] and v['textures'] and v['faces']>0 and not v['small_faces']
 if sha in hashes or v['geometry'] in seen or n in notes['omit']:
  held[i]=dict(**hold,geometry=v['geometry'],reason='Duplicate' if sha in hashes or v['geometry'] in seen else 'Visual or variant review');continue
 hashes.add(sha);seen.add(v['geometry'])
 ref=next((r for r in notes['refs'] if n in r['numbers']),None)
 id='V29-MINT-'+i.upper()
 eligible[id]=dict(slug=i,sha256=sha,ref=ref['url'] if ref else None,url=x['url'],download=x['glbUrl'],name=x['name'],geometry=v['geometry'],scene=ref['label'] if ref else notes['scene'])
 (P('objects/Delivery/V25')/(id+'.glb.gz')).write_bytes(gzip.compress(b,mtime=0))
P('plans'+B).write_text(json.dumps(dict(eligible=eligible,held=held),indent=2));print(len(eligible),len(held))
