#!/usr/bin/env python3
"""Fetch Yakhchal candidate assets pinned to a commit, verify size+SHA-256
against the refreshed index snapshot, parse GLB headers, write manifest.
Same pattern as fetch_assets.py; uses asset_index_snapshot_e29eb98a.json.
No rendering. Stdlib only."""
import hashlib, json, os, struct, subprocess, sys, urllib.parse, zipfile
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
REF = "e29eb98aa329f8b4e90234234b187e93502e6c44"  # V9.3 batch 41 tip, 2026-12-16T17:05:24Z
REPO = "oddlyloopchannelofficial-max/3d_animation"
SNAPSHOT = os.path.join(HERE, "asset_index_snapshot_e29eb98a.json")
DEST = os.path.join(HERE, "imported_yakhchal")

IDS = [
    "HSE_HIST_009_Windcatcher",          # Persian house (badgir), background village
    "ANM_018_Camel",                     # camel, V9-revised, Look/Walk
    "PLT_005_Palm",                      # palm tree, tallest/most tris of 5
    "OBJ_036_Amphora",                   # clay storage vessel
    "OBJ_033_Water_matka",               # clay water vessel
    "CLO_039_Historical_Persian_robe",   # Persian garment
    "CLO_040_Historical_Persian_tunic",  # Persian garment
    "HUM_IND_001",                       # human host A (50k tris, V9)
    "HUM_IND_002",                       # human host B (38k tris, V9)
    "TER_016_Dunes",                     # desert terrain heightfield
    "MAT_018",                           # Adobe material pack (mud-brick surface)
    "MAT_026",                           # Water material pack (ice/water-related)
]

def fetch(entry):
    repo_path = "3d designs/" + entry["path"]
    url = f"https://raw.githubusercontent.com/{REPO}/{REF}/" + urllib.parse.quote(repo_path)
    out = os.path.join(DEST, os.path.basename(entry["path"]))
    os.makedirs(DEST, exist_ok=True)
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
    return out, {"url": url, "bytes": len(data), "sha256": digest,
                 "size_match": True, "sha_match": True}

def parse_glb(path):
    data = open(path, "rb").read()
    magic, version, length = struct.unpack_from("<4sII", data, 0)
    assert magic == b"glTF", magic
    clen, ctype = struct.unpack_from("<I4s", data, 12)
    assert ctype == b"JSON"
    gltf = json.loads(data[20:20 + clen])
    accessors = gltf.get("accessors", [])
    tris = verts = 0
    mins, maxs = [1e18] * 3, [-1e18] * 3
    prims = 0
    for mesh in gltf.get("meshes", []):
        for prim in mesh.get("primitives", []):
            prims += 1
            pos = accessors[prim["attributes"]["POSITION"]]
            verts += pos["count"]
            if "min" in pos and "max" in pos:
                for i in range(3):
                    mins[i] = min(mins[i], pos["min"][i])
                    maxs[i] = max(maxs[i], pos["max"][i])
            if "indices" in prim:
                tris += accessors[prim["indices"]]["count"] // 3
            else:
                tris += pos["count"] // 3
    anims = []
    for a in gltf.get("animations", []):
        dur = 0.0
        for s in a.get("samplers", []):
            inp = accessors[s["input"]]
            if "max" in inp:
                dur = max(dur, inp["max"][0])
        anims.append({"name": a.get("name"), "channels": len(a.get("channels", [])),
                      "duration_s": round(dur, 3)})
    return {
        "glb_version": version, "declared_length": length,
        "length_matches_file": length == len(data),
        "generator": gltf.get("asset", {}).get("generator"),
        "extensions_used": gltf.get("extensionsUsed", []),
        "extensions_required": gltf.get("extensionsRequired", []),
        "nodes": len(gltf.get("nodes", [])),
        "meshes": len(gltf.get("meshes", [])), "primitives": prims,
        "materials": len(gltf.get("materials", [])),
        "material_names": [m.get("name") for m in gltf.get("materials", [])],
        "textures": len(gltf.get("textures", [])),
        "images": len(gltf.get("images", [])),
        "image_mime_types": sorted({i.get("mimeType") for i in gltf.get("images", [])}),
        "skins": len(gltf.get("skins", [])),
        "joints": [len(s.get("joints", [])) for s in gltf.get("skins", [])],
        "animations": anims,
        "vertices": verts, "triangles": tris,
        "position_bounds_bind_pose_node_transforms_ignored": [mins, maxs],
    }

def parse_zip(path):
    with zipfile.ZipFile(path) as z:
        bad = z.testzip()
        entries = [{"name": i.filename, "bytes": i.file_size} for i in z.infolist()]
        surface = None
        for i in z.infolist():
            if i.filename.endswith("surface.json"):
                surface = json.loads(z.read(i.filename))
    return {"zip_test_bad_entry": bad, "entries": entries, "surface_json": surface}

if __name__ == "__main__":
    idx = {e["id"]: e for e in json.load(open(SNAPSHOT))}
    manifest = {
        "purpose": "V12 Yakhchal + studio asset acquisition (metadata/download only, no rendering)",
        "repo": REPO, "branch": "codex-v8-studio-01", "pinned_commit": REF,
        "pinned_commit_message": "V9.3 batch 41 - BLD 011 Station through BLD 015 Station (268/700)",
        "index_snapshot": os.path.basename(SNAPSHOT),
        "fetched_utc": datetime.now(timezone.utc).isoformat(),
        "assets": [],
    }
    total = 0
    for i in IDS:
        entry = idx[i]
        out, dl = fetch(entry)
        total += dl["bytes"]
        parsed = parse_zip(out) if out.endswith(".zip") else parse_glb(out)
        manifest["assets"].append({
            "id": i, "file": os.path.basename(out), "index_entry": entry,
            "download": dl, "parsed": parsed,
        })
        print("  parsed:", json.dumps({k: parsed[k] for k in parsed
              if k in ("meshes", "primitives", "materials", "textures", "images",
                       "skins", "joints", "vertices", "triangles", "generator")}))
        if "animations" in parsed and parsed["animations"]:
            print("  animations:", parsed["animations"])
        if "entries" in parsed:
            print("  zip entries:", parsed["entries"], "surface:", parsed["surface_json"])
    manifest["total_bytes"] = total
    with open(os.path.join(DEST, "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=2)
    print(f"\nTOTAL {total} bytes ({total/1e6:.2f} MB) for {len(IDS)} assets -> {DEST}")
