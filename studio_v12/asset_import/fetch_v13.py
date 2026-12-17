#!/usr/bin/env python3
"""V13 hero-correction asset sync: download NEW candidates pinned to
ba902f3dacc5 (V11 resume batch 64, 383/700), verify size+SHA-256 against
asset_index_latest.json, structurally parse GLB/ZIP, write
imported_v13/manifest.json. Assets whose index sha256/version are unchanged
vs imported_yakhchal/manifest.json are NOT re-downloaded; their local files
are re-verified against the latest index instead. No rendering. Stdlib only.
Read-only w.r.t. the library repo (raw.githubusercontent.com GETs only)."""
import hashlib, json, os, struct, subprocess, urllib.parse, zipfile
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
REF = "ba902f3dacc5eeee704ff1f24d923262163a183d"  # batch 64, 2026-12-17T08:30:50Z
REPO = "oddlyloopchannelofficial-max/3d_animation"
INDEX = os.path.join(HERE, "asset_index_latest.json")
OLD_MANIFEST = os.path.join(HERE, "imported_yakhchal", "manifest.json")
DEST = os.path.join(HERE, "imported_v13")

# New candidates (not in V12 imported_yakhchal set), chosen 2026-12-17:
# role -> ids. Persian clothing/humans/camel/palm/terrain/houses are all
# still v1 (unrevised) except humans/camel/materials (v9) and OBJ_001-030 (v10).
NEW = {
    "human_alt_male_sized": ["HUM_IND_031"],      # 1.75m, 29138 tris (crowd max)
    "human_alt_female_sized": ["HUM_IND_043"],    # 1.58m, 29170 tris (crowd max)
    "clothing_merchant": ["CLO_042_Historical_merchant_clothing"],
    "clothing_shawl_headscarf_proxy": ["CLO_015_Traditional_shawl"],  # v3, newest garment
    "clothing_female": ["CLO_014_Salwar_kameez"],
    "palm_variant": ["PLT_003_Palm"],
    "mountains": ["TER_003_Alpine", "TER_045_Mesa"],
    "materials": ["MAT_017", "MAT_022", "MAT_027", "MAT_043"],  # Brick Sand FrostedGlass(ice proxy) Sandstone
    "vessels_v10": ["OBJ_023_Moon_flask", "OBJ_025_Gourd_vase"],
    "vessel_storage": ["OBJ_037_Storage_jar"],
    "windcatcher_variant": ["HSE_HIST_007_Windcatcher"],
    "historical_house_alt": ["HSE_HIST_030_Terrace"],
}
# Conservative classification: structural parse alone never = HERO.
# REQUIRES_VISUAL_REVIEW unless V12 rendered evidence exists for that asset.
CLASS = {
    "HUM_IND_031": ("REQUIRES_VISUAL_REVIEW", "01,02,03,09,10 crowd/alt host; gender unrecorded, verify visually"),
    "HUM_IND_043": ("REQUIRES_VISUAL_REVIEW", "01,03,09,10 crowd/alt host; gender unrecorded, verify visually"),
    "CLO_042_Historical_merchant_clothing": ("REQUIRES_VISUAL_REVIEW", "03 merchant variant; same template family as robe/tunic"),
    "CLO_015_Traditional_shawl": ("REQUIRES_VISUAL_REVIEW", "03 headscarf/shawl proxy only; not a turban"),
    "CLO_014_Salwar_kameez": ("REQUIRES_VISUAL_REVIEW", "03 female garment candidate; historical accuracy unverified"),
    "PLT_003_Palm": ("BACKGROUND", "06,09 palm variety at distance; V12 test06 palm cartoonish, no close-up"),
    "TER_003_Alpine": ("BACKGROUND", "06 far backdrop only; V12 test06 mountains cone-like FAIL"),
    "TER_045_Mesa": ("BACKGROUND", "06 far plateau backdrop only, haze required"),
    "MAT_017": ("REQUIRES_VISUAL_REVIEW", "05,08,10 mud-brick wall/dome surface alt to Adobe"),
    "MAT_022": ("REQUIRES_VISUAL_REVIEW", "06,09 sand ground tiling check"),
    "MAT_027": ("REQUIRES_VISUAL_REVIEW", "07 ice-surface proxy only; no true ice pack exists"),
    "MAT_043": ("REQUIRES_VISUAL_REVIEW", "05,10 sandstone wall/buttress alt"),
    "OBJ_023_Moon_flask": ("REQUIRES_VISUAL_REVIEW", "02,04,07 v10 vessel, glaze/scale check"),
    "OBJ_025_Gourd_vase": ("REQUIRES_VISUAL_REVIEW", "02,04,07 v10 vessel, glaze/scale check"),
    "OBJ_037_Storage_jar": ("MIDGROUND", "04,05,10 storage prop; same turned-pottery family as V12 matka/amphora"),
    "HSE_HIST_007_Windcatcher": ("BACKGROUND", "05,06,09 village variety >=15m only (V12 test05)"),
    "HSE_HIST_030_Terrace": ("BACKGROUND", "05,06,09 village massing only; not Persian-specific"),
}
# V12 visual evidence (QUALITY_GATES.json) for reused assets
REUSED_CLASS = {
    "HUM_IND_001": ("MIDGROUND", "01,02,03,09,10 primary host; V12 portrait PASS_WITH_LIMITS, not hero close-up"),
    "HUM_IND_002": ("MIDGROUND", "01,03,09,10 second host; gender still unconfirmed in metadata"),
    "CLO_039_Historical_Persian_robe": ("REQUIRES_IMPROVEMENT", "03 robe; identical template to tunic, tint/fit limits in V12"),
    "CLO_040_Historical_Persian_tunic": ("REQUIRES_IMPROVEMENT", "03 tunic; length-only difference from robe"),
    "ANM_018_Camel": ("MIDGROUND", "04 camel; V12 one hump+gait ok, texture/muzzle/feet limit"),
    "PLT_005_Palm": ("BACKGROUND", "06,09; V12 test06 cartoonish, distance only"),
    "TER_016_Dunes": ("BACKGROUND", "06,09 far ground; V12 dunes read as dark arches up close"),
    "HSE_HIST_009_Windcatcher": ("BACKGROUND", "05,06,09 >=15m; primitive up close (V12 test05)"),
    "OBJ_036_Amphora": ("MIDGROUND", "02,04,05 prop, scale x2-3"),
    "OBJ_033_Water_matka": ("MIDGROUND", "02,04 prop, scale to ~0.45m"),
    "MAT_018": ("REQUIRES_IMPROVEMENT", "05,08,10 adobe; V12 blocks read large, tiling/scale fix needed"),
    "MAT_026": ("REQUIRES_IMPROVEMENT", "07,09,10 water surface cue only, no transmission"),
}

def sha_size(path):
    data = open(path, "rb").read()
    return len(data), hashlib.sha256(data).hexdigest()

def fetch(entry):
    url = f"https://raw.githubusercontent.com/{REPO}/{REF}/" + urllib.parse.quote("3d designs/" + entry["path"])
    out = os.path.join(DEST, os.path.basename(entry["path"]))
    os.makedirs(DEST, exist_ok=True)
    p = subprocess.run(["curl", "-sS", "-L", "--fail", "--max-time", "120", "-o", out, url],
                       capture_output=True, text=True)
    if p.returncode != 0:
        raise SystemExit(f"curl failed for {entry['id']}: {p.stderr.strip()}")
    n, digest = sha_size(out)
    ok = n == entry["size"] and digest == entry["sha256"]
    print(f"{entry['id']}: {n} bytes size_match={n==entry['size']} sha_match={digest==entry['sha256']}")
    if not ok:
        os.rename(out, out + ".MISMATCH")
        raise SystemExit(f"VERIFICATION FAILED for {entry['id']} (kept as .MISMATCH)")
    return out, {"url": url, "bytes": n, "sha256": digest, "size_match": True, "sha_match": True}

def png_dims(blob):
    if blob[:8] == b"\x89PNG\r\n\x1a\n" and len(blob) > 24:
        return list(struct.unpack_from(">II", blob, 16))
    if blob[:2] == b"\xff\xd8":  # JPEG SOF scan
        i = 2
        while i + 9 < len(blob):
            if blob[i] != 0xFF: break
            marker, seglen = blob[i+1], struct.unpack_from(">H", blob, i+2)[0]
            if marker in (0xC0, 0xC1, 0xC2):
                h, w = struct.unpack_from(">HH", blob, i+5); return [w, h]
            i += 2 + seglen
    return None

def parse_glb(path):
    data = open(path, "rb").read()
    magic, version, length = struct.unpack_from("<4sII", data, 0)
    assert magic == b"glTF", magic
    off, gltf, bin_chunk = 12, None, b""
    while off + 8 <= len(data):
        clen, ctype = struct.unpack_from("<I4s", data, off)
        chunk = data[off+8:off+8+clen]
        if ctype == b"JSON": gltf = json.loads(chunk)
        elif ctype == b"BIN\x00": bin_chunk = chunk
        off += 8 + clen
    acc = gltf.get("accessors", [])
    tris = verts = prims = 0
    mins, maxs = [1e18]*3, [-1e18]*3
    for mesh in gltf.get("meshes", []):
        for prim in mesh.get("primitives", []):
            prims += 1
            pos = acc[prim["attributes"]["POSITION"]]
            verts += pos["count"]
            if "min" in pos:
                for i in range(3):
                    mins[i] = min(mins[i], pos["min"][i]); maxs[i] = max(maxs[i], pos["max"][i])
            tris += (acc[prim["indices"]]["count"] if "indices" in prim else pos["count"]) // 3
    anims = []
    for a in gltf.get("animations", []):
        dur = max([acc[s["input"]].get("max", [0])[0] for s in a.get("samplers", [])] or [0])
        anims.append({"name": a.get("name"), "channels": len(a.get("channels", [])),
                      "duration_s": round(dur, 3)})
    images = []
    for im in gltf.get("images", []):
        dims = None
        if "bufferView" in im:
            bv = gltf["bufferViews"][im["bufferView"]]
            start = bv.get("byteOffset", 0)
            dims = png_dims(bin_chunk[start:start+bv["byteLength"]])
        images.append({"name": im.get("name"), "mimeType": im.get("mimeType"), "dimensions_px": dims})
    joint_names = []
    for s in gltf.get("skins", []):
        joint_names.append([gltf["nodes"][j].get("name") for j in s.get("joints", [])])
    return {
        "glb_version": version, "declared_length": length, "length_matches_file": length == len(data),
        "generator": gltf.get("asset", {}).get("generator"),
        "extensions_used": gltf.get("extensionsUsed", []),
        "nodes": len(gltf.get("nodes", [])), "meshes": len(gltf.get("meshes", [])),
        "primitives": prims, "materials": len(gltf.get("materials", [])),
        "material_names": [m.get("name") for m in gltf.get("materials", [])],
        "textures": len(gltf.get("textures", [])), "images": images,
        "skins": len(gltf.get("skins", [])),
        "joints_per_skin": [len(s.get("joints", [])) for s in gltf.get("skins", [])],
        "joint_names": joint_names, "animations": anims,
        "vertices": verts, "triangles": tris,
        "position_bounds_bind_pose_node_transforms_ignored": [mins, maxs],
    }

def parse_zip(path):
    with zipfile.ZipFile(path) as z:
        entries, surface = [], None
        for i in z.infolist():
            dims = png_dims(z.read(i.filename)) if i.filename.lower().endswith((".png", ".jpg", ".jpeg")) else None
            entries.append({"name": i.filename, "bytes": i.file_size, "dimensions_px": dims})
            if i.filename.endswith("surface.json"):
                surface = json.loads(z.read(i.filename))
        return {"zip_test_bad_entry": z.testzip(), "entries": entries, "surface_json": surface}

if __name__ == "__main__":
    idx_list = json.load(open(INDEX))
    idx = {e["id"]: e for e in idx_list}
    old = json.load(open(OLD_MANIFEST))
    manifest = {
        "purpose": "V13 hero correction asset sync (download/classify only, no rendering)",
        "repo": REPO, "branch": "codex-v8-studio-01", "pinned_commit": REF,
        "pinned_commit_message": "V11 resume batch 64 - recovered geometry, fresh previews and verified index",
        "pinned_commit_date_utc": "2026-12-17T08:30:50Z",
        "index_snapshot": "asset_index_latest.json", "index_entries": len(idx_list),
        "fetched_utc": datetime.now(timezone.utc).isoformat(),
        "new_downloads": [], "reused_unchanged": [],
    }
    total = 0
    for role, ids in NEW.items():
        for i in ids:
            entry = idx[i]
            out, dl = fetch(entry); total += dl["bytes"]
            parsed = parse_zip(out) if out.endswith(".zip") else parse_glb(out)
            cls, rec = CLASS[i]
            manifest["new_downloads"].append({
                "id": i, "role": role, "file": os.path.basename(out),
                "index_entry": entry, "download": dl, "parsed": parsed,
                "classification": cls, "recommendation_tests": rec})
            print("  ", cls, parsed.get("triangles"), parsed.get("animations"))
    for a in old["assets"]:
        entry, old_entry = idx[a["id"]], a["index_entry"]
        local = os.path.join(HERE, "imported_yakhchal", a["file"])
        n, digest = sha_size(local)
        unchanged = entry["sha256"] == old_entry["sha256"] and entry["version"] == old_entry["version"]
        verified = n == entry["size"] and digest == entry["sha256"]
        cls, rec = REUSED_CLASS[a["id"]]
        manifest["reused_unchanged"].append({
            "id": a["id"], "file": "../imported_yakhchal/" + a["file"],
            "version_old": old_entry["version"], "version_latest": entry["version"],
            "sha256_unchanged_vs_v12": unchanged, "local_size": n,
            "local_sha256_matches_latest_index": verified,
            "index_entry": entry, "classification": cls, "recommendation_tests": rec})
        print(f"REUSED {a['id']}: unchanged={unchanged} local_verified={verified}")
        assert unchanged and verified, a["id"]
    manifest["new_downloads_total_bytes"] = total
    os.makedirs(DEST, exist_ok=True)
    with open(os.path.join(DEST, "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=2)
    print(f"\nTOTAL new {total} bytes ({total/1e6:.2f} MB), "
          f"{len(manifest['new_downloads'])} downloads, {len(manifest['reused_unchanged'])} reused -> {DEST}")
