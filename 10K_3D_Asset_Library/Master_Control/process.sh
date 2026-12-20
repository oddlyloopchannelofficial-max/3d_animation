#!/bin/bash
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd)
root=$(realpath "$1")
id=$2
python "$D/intake.py" "$root" "$id"
blender -b -t 2 --python-exit-code 1 -P "$D/audit.py" -- "$root" "$root/$id.json" "$D/$id.jsonl"
blender -b -t 2 --python-exit-code 1 -P "$D/proof.py" -- "$root" "$root/$id.json" "$D/Previews"
