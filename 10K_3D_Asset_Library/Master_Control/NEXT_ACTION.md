# Resume batch 003

Inspect the acquisition branch and category access first. The latest control SHA is the remote branch tip. The pinned payload SHA is recorded separately.

```sh
git ls-remote origin refs/heads/v21-10k-real-acquisition
gh repo list oddlyloopchannelofficial-max --limit 100
```

Use the saved category repositories if available. Run `python verify.py /workspace/categories` from Master_Control. Inspect existing branches before pushing. For empty private destinations only, use each local category repo and push its main branch normally. Never overwrite an existing branch. Run `python remote_check.py` and record all ten fresh SHA and hash results. Update the state and trackers after verification. Batch 004 should prioritize referenced historical Indian humans. Exclude derivatives from new counts.

## Rebuild after workspace loss

From a fresh checkout of the verified branch, run inside 10K_3D_Asset_Library/Master_Control with an empty staging location. Rebuild creates new local Git commit IDs. Preserve old evidence and compare before updating remote records.

```sh
mkdir -p /tmp/v24/categories
cp -R . /tmp/v24/control
L="$(cd .. && pwd)"
cd /tmp/v24/control
while read -r name; do git init -q -b main "../categories/$name"; done < repos
curl -fsSL https://raw.githubusercontent.com/mintdotgg/free-3d-models/208079d7a393d4f6efa4050d7856588e21d88efa/catalog.json -o ../catalog.json
python acquire.py ../categories
```

For a clean rebuild, continue with these operations. Re-check that all 80 new records match the pinned SHA-256 values before replacing any catalog.

```sh
python repair.py "$L" repairs.json
blender -b --python-exit-code 1 -P audit.py -- "$L" "$L/asset_index.json" recovery.jsonl
blender -b --python-exit-code 1 -P audit.py -- "$L" repairs.json repairs.jsonl
blender -b --python-exit-code 1 -P audit.py -- "$PWD/../categories" ../categories/003.json 003.jsonl
blender -b --python-exit-code 1 -P proof.py -- "$PWD/../categories" ../categories/003.json "$PWD/Previews"
python stage.py "$L" ../categories ../catalog.json
python verify.py ../categories
python report.py
```

Recovery is checkpoint-based. No unattended reset job is running.

After access is confirmed, check private empty destinations with `python publish.py /workspace/categories`. Run with `--push` to populate eligible empty repositories only. Run `python remote_check.py` independently before changing the records. No credentials are saved by these scripts.
