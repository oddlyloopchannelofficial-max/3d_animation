#!/bin/bash
set -euo pipefail
cd "$1"
code=$2
[[ "$code" =~ ^[0-9]{3}$ ]]
test "$((10#$code))" = "$(python -c 'import json;print(json.load(open("control/RESUME_CHECKPOINT.json"))["unfinished_batch"])')"
python control/intake.py intake "$code"
blender -b -t 2 --python-exit-code 1 -P control/audit.py -- "$PWD/intake" "intake/$code.json" "control/$code.jsonl"
PYTHONPATH=scratch:scratch/deps python control/qualify.py . "$code"
blender -b -t 2 --python-exit-code 1 -P control/proof.py -- "$PWD/intake" "intake/$code.json" "$PWD/control/Previews"
python control/sheet.py "$code"
