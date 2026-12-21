#!/usr/bin/env python3
"""Bounded lossless packaging; produces parts and hashes, never deletes originals.
Example: python v32_lossless_package.py pack asset.glb out/ASSET.glb.gz
Then use the authorized remote uploader, independently fetch each part,
and run verify against the fetched parts and the original SHA-256.
"""
import argparse, gzip, hashlib, json, shutil
from pathlib import Path
CHUNK=1024*1024
def sha256(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(CHUNK),b''):h.update(b)
    return h.hexdigest()
def pack(source, prefix, limit):
    source=Path(source);prefix=Path(prefix)
    if not source.is_file() or source.stat().st_size <= 0:raise ValueError('Empty/missing source')
    if limit<1024 or limit>10*1024*1024:raise ValueError('Part size out of range')
    prefix.parent.mkdir(parents=True,exist_ok=True)
    # Conservative peak estimate: original already exists, gzip + split + retrieval headroom.
    if shutil.disk_usage(prefix.parent).free < 3*source.stat().st_size+128*1024*1024:raise OSError('Insufficient staging headroom')
    if prefix.exists() or any(prefix.parent.glob(prefix.name+'.part*')):raise FileExistsError(prefix)
    with source.open('rb') as raw,prefix.open('xb') as out:
        with gzip.GzipFile(fileobj=out,mode='wb',filename='',mtime=0) as gz:
            shutil.copyfileobj(raw,gz,CHUNK)
    parts=[]
    if prefix.stat().st_size>limit:
        with prefix.open('rb') as f:
            for i,b in enumerate(iter(lambda:f.read(limit),b'')):
                if i>=1000:raise ValueError('Too many parts')
                part=prefix.with_name(prefix.name+f'.part{i:03d}')
                with part.open('xb') as out:out.write(b)
                parts.append({'path':str(part),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()})
    result={'original':str(source),'original_bytes':source.stat().st_size,'original_sha256':sha256(source),'package':str(prefix),'packed_bytes':prefix.stat().st_size,'packed_sha256':sha256(prefix),'parts':parts}
    verify(result)
    return result
def verify(meta):
    # Verify each independently retrieved chunk in manifest order before reconstructing.
    entries=meta.get('parts') or [{'path':meta['package'],'bytes':meta['packed_bytes'],'sha256':meta['packed_sha256']}]
    h=hashlib.sha256();total=0
    import tempfile
    with tempfile.TemporaryFile() as packed:
        for item in entries:
            p=Path(item['path'])
            if p.stat().st_size!=item['bytes'] or sha256(p)!=item['sha256']:raise ValueError('Part mismatch: '+str(p))
            with p.open('rb') as f:
                for b in iter(lambda:f.read(CHUNK),b''):
                    h.update(b);total+=len(b);packed.write(b)
        if total!=meta['packed_bytes'] or h.hexdigest()!=meta['packed_sha256']:raise ValueError('Aggregate packed hash mismatch')
        packed.seek(0);original=hashlib.sha256();original_bytes=0
        with gzip.GzipFile(fileobj=packed,mode='rb') as source:
            for b in iter(lambda:source.read(CHUNK),b''):
                original_bytes+=len(b)
                if original_bytes>meta['original_bytes']:raise ValueError('Expanded size exceeded')
                original.update(b)
        if original_bytes!=meta['original_bytes'] or original.hexdigest()!=meta['original_sha256']:raise ValueError('Original checksum mismatch')
    return True
def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='op',required=True)
    a=s.add_parser('pack');a.add_argument('source');a.add_argument('prefix');a.add_argument('--part-size',type=int,default=2400000);a.add_argument('--report',required=True)
    a=s.add_parser('verify');a.add_argument('report')
    args=p.parse_args()
    if args.op=='pack':
        result=pack(args.source,args.prefix,args.part_size)
        Path(args.report).write_text(json.dumps(result,indent=2)+'\n')
    else:verify(json.loads(Path(args.report).read_text()));print('PASS local package integrity; remote retrieval must be performed separately')
if __name__=='__main__':main()
