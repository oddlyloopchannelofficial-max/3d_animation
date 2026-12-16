#!/usr/bin/env python3
"""Resumable production checkpoint manager (ten-layer quality gates).

State file JSON: {"project":..., "layers": {"SHAPES": {"status":"PASS",
"evidence":[...], "updated":...}, ...}, "segments_done": [0,1,...],
"next_action": "..."}
Usage:
  checkpoint.py init state.json --project name
  checkpoint.py set state.json SHAPES PASS --evidence preview.png
  checkpoint.py segment state.json 3
  checkpoint.py show state.json
"""
import argparse, json, os, sys, time

LAYERS = ["SHAPES","CLAY","SUN","COLOR","PEOPLE","AIR","CAMERA","EFFECTS","AUDIO","QUALITY"]

def load(path):
    if os.path.exists(path):
        return json.load(open(path, encoding="utf-8"))
    return {"project": None, "layers": {}, "segments_done": [], "next_action": None}

def save(path, state):
    tmp = path + ".tmp"
    json.dump(state, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.replace(tmp, path)  # atomic: crash-safe

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("cmd"); ap.add_argument("state")
    ap.add_argument("args", nargs="*"); ap.add_argument("--project"); ap.add_argument("--evidence", action="append", default=[])
    a = ap.parse_args(); st = load(a.state)
    if a.cmd == "init":
        st = {"project": a.project, "layers": {l: {"status": "PENDING", "evidence": []} for l in LAYERS},
              "segments_done": [], "next_action": "LAYER 01 SHAPES"}
    elif a.cmd == "set":
        layer, status = a.args[0], a.args[1]
        assert layer in LAYERS and status in ("PASS","FAIL","BLOCKED","PENDING")
        st["layers"][layer] = {"status": status, "evidence": a.evidence, "updated": time.strftime("%Y-%m-%dT%H:%M:%S")}
        nxt = [l for l in LAYERS if st["layers"].get(l, {}).get("status") != "PASS"]
        st["next_action"] = ("LAYER " + nxt[0]) if nxt else "FINAL RENDER"
    elif a.cmd == "segment":
        n = int(a.args[0])
        if n not in st["segments_done"]:
            st["segments_done"] = sorted(st["segments_done"] + [n])
    elif a.cmd == "show":
        print(json.dumps(st, ensure_ascii=False, indent=1)); sys.exit(0)
    save(a.state, st)
    print(json.dumps({"next_action": st["next_action"], "segments_done": st["segments_done"]}, ensure_ascii=False))
