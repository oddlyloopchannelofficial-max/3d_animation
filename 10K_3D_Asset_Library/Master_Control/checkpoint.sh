#!/bin/bash
set -euo pipefail
cd "$1"
batch=$2
lib=master/10K_3D_Asset_Library
dst="$lib/Master_Control"
test "$(git -C master rev-parse HEAD)" = "$(git -C master ls-remote origin refs/heads/v21-10k-real-acquisition | cut -f1)"
python control/pin.py categories
python control/verify.py categories
cp -R control/Previews/. "$dst/Previews"
python control/similar.py "$lib"
python control/summary.py
python control/catalog.py categories V24-Catalog.html
python - "$batch" <<'PY'
import sys,json,pathlib
D=pathlib.Path('control')
b=int(sys.argv[1]);s=json.loads((D/'RESUME_CHECKPOINT.json').read_text())
assert s['completed_batch']==b
p=D/'NEXT_ACTION.md'
text=p.read_text().split('## Recovery workflow')[-1]
if '## Recovery workflow' not in p.read_text():text=text[text.index('Check origin'):]
import re
text=re.sub(r'\d{3} source selection',f'{b+1:03} source selection',text)
text=re.sub(r'all \d+ entries',f"all {s['catalog_count']} entries",text)
p.write_text(f'# Resume after batch {b:03}\n\n## Recovery workflow\n\n'+text.strip()+'\n')
PY
cp -R control/. "$dst/"
git -C master add -- 10K_3D_Asset_Library/Master_Control
git -C master commit -qm "Checkpoint verified Muse V24 batch $batch and refresh searchable catalog"
git -C master push origin HEAD:refs/heads/v21-10k-real-acquisition
head=$(git -C master rev-parse HEAD)
test "$head" = "$(git -C master ls-remote origin refs/heads/v21-10k-real-acquisition | cut -f1)"
echo "MASTER VERIFIED $head"
