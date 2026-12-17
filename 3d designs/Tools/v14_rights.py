"""Export recorded provenance without changing rights or asserting new approvals."""
import csv,json
from collections import Counter
from pathlib import Path
rows=[]
for x in json.load(open('asset_index.json')):
 kind='original pack' if x['path'].endswith('.zip') else 'original geometry' if x['license']=='original' else 'CC0 garment' if x['id'].startswith('CLO_') else 'CC0 human'
 rows.append([x['id'],kind,x['license'],x['source'],x.get('source_v10') or x.get('source_v9',''),'Licenses/HM08.md' if kind.startswith('CC0') else 'Licenses/References.md' if x['id'].startswith('HSE_HIST_') else 'asset_index.json'])
assert Counter(r[1] for r in rows)=={'original pack':50,'original geometry':550,'CC0 garment':50,'CC0 human':100}
with open('Licenses/asset_register.csv','w',newline='') as f:
 w=csv.writer(f,lineterminator='\n');w.writerow(['id','classification','recorded_license','original_source','revision_source','reference']);w.writerows(sorted(rows))
