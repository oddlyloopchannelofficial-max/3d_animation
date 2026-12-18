from pathlib import Path
import hashlib,json
rows=json.load(open('catalogue.json'))
lines=['# Replacement candidates','', 'Original prototypes remain in place. Studio inputs use the paths and commit in the catalogue. All builds use Blender 4.3.2. Review renders are Cycles previews. Decisions apply to the reviewed GLB hashes only. Target application testing remains open.','','[Candidate mapping](mapping.csv) · [Master inventory](master750.csv) · [Art review](decisions.json) · [Machine-readable catalogue](catalogue.json)','', 'Only verified source links identify master originals. Related entries are independent variants. The inventory records exact Git blob IDs at the pinned studio commit. Conflicting human checksums are flagged.','','Asset | Original | Clay | Candidate | Detail | Checks | Art decision','---|---|---|---|---|---|---']
for r in rows:
 k=r['id'];v=json.load(open(r['validation']))
 assert not (v['issues']['numWarnings'] or v['issues']['numErrors'])
 assert hashlib.sha256(Path(r['glb']).read_bytes()).hexdigest()==r['glb_sha256']
 if 'commit' not in r: assert hashlib.sha256(Path(r['source']).read_bytes()).hexdigest()==r['sha256']
 lines.append(' | '.join([f"[{k}]({r['glb']})"]+[f'![{t}]({k}/{t}.png)' for t in ['before','clay','after','close']]+[f"[{v['info']['totalTriangleCount']:,} tris]({r['validation']}) · [mesh]({k}/topology.json) · [import]({k}/import.json)",r["status"]+" — "+r["review"]]))
Path('README.md').write_text('\n'.join(lines)+'\n')
