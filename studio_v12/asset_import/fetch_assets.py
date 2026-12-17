#!/usr/bin/env python3
"""Fetch library assets from GitHub branch codex-v8-studio-01 by asset id.

Route proven 2026-12-16: unauthenticated raw.githubusercontent.com pinned to a
commit SHA (repo is publicly readable; no credentials used). Every download is
verified against asset_index.json size + SHA-256 before being kept.

Usage:
  python3 fetch_assets.py HUM_IND_030 BLD_021_Workshop [--ref <commit-sha>]
  python3 fetch_assets.py --list-category Buildings
Index snapshot: asset_index_snapshot_3e1715f2.json beside this script.
Refresh it via the GitHub connector get_file_contents on
'3d designs/asset_index.json' when the branch advances.
"""
import argparse, hashlib, json, os, subprocess, sys, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_REF = "3e1715f272f8ebc1d9a43cbdf068b632835882dc"  # batch 23 tip, 2026-12-16
REPO = "oddlyloopchannelofficial-max/3d_animation"

def load_index():
    snap = os.path.join(HERE, "asset_index_snapshot_3e1715f2.json")
    return {e["id"]: e for e in json.load(open(snap))}

def fetch(entry, ref, dest_dir):
    repo_path = "3d designs/" + entry["path"]
    url = f"https://raw.githubusercontent.com/{REPO}/{ref}/" + urllib.parse.quote(repo_path)
    out = os.path.join(dest_dir, os.path.basename(entry["path"]))
    os.makedirs(dest_dir, exist_ok=True)
    p = subprocess.run(["curl", "-sS", "-L", "--fail", "--max-time", "120", "-o", out, url],
                       capture_output=True, text=True)
    if p.returncode != 0:
        raise SystemExit(f"curl failed for {entry['id']}: {p.stderr.strip()}")
    data = open(out, "rb").read()
    digest = hashlib.sha256(data).hexdigest()
    ok = len(data) == entry["size"] and digest == entry["sha256"]
    print(f"{entry['id']}: {len(data)} bytes sha256={digest} "
          f"size_match={len(data)==entry['size']} sha_match={digest==entry['sha256']}")
    if not ok:
        os.rename(out, out + ".MISMATCH")
        raise SystemExit(f"VERIFICATION FAILED for {entry['id']} (kept as .MISMATCH)")
    return out

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--ref", default=DEFAULT_REF)
    ap.add_argument("--dest", default=os.path.join(HERE, "imported"))
    ap.add_argument("--list-category")
    a = ap.parse_args()
    idx = load_index()
    if a.list_category:
        for e in idx.values():
            if e["category"] == a.list_category:
                print(e["id"], e["size"], e["status"], e["path"])
        sys.exit(0)
    for i in a.ids:
        if i not in idx:
            raise SystemExit(f"unknown id {i}")
        fetch(idx[i], a.ref, a.dest)
