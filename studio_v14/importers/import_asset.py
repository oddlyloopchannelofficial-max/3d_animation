#!/usr/bin/env python3
"""V14 import pipeline (workstream A): 14-step asset import.

Steps: 1 validate 2 geometry 3 textures 4 materials 5 rig 6 animation
7 scale-normalize 8 orientation 9 bbox 10 texture-refs (missing detection
+ repair) 11 test-render hook (small still only) 12 movement-test hook
13 save config JSON 14 register in import registry.

Native (stdlib) inspection: GLB, GLTF(+external refs), OBJ, ZIP packages,
PNG/JPG, Radiance HDR header, EXR magic, PBR ZIP contents.
Via Blender 5.2.5 headless (blender_inspect.py): FBX, .blend, USD/USDZ,
and optional cross-check / still render for any format.
GLB loading for the renderer itself remains studio_v12 glb_loader_v3
(needs renderer-venv numpy/pygltflib); `renderer_loader_check()` exercises it.
No step silently fakes success: unsupported/unrun steps say so.
"""
from __future__ import annotations
import argparse, hashlib, json, os, struct, subprocess, sys, zipfile
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
BLENDER = os.path.expanduser(
    "~/workspace/tools/blender-dl/blender-5.2.5-linux-x64/blender")
REGISTRY = os.path.join(HERE, "import_registry.json")
CONFIG_DIR = os.path.join(HERE, "configs")
STEPS = ["validate", "geometry_inspect", "texture_inspect", "material_inspect",
         "rig_inspect", "animation_inspect", "scale_normalize", "orientation",
         "bbox", "texture_refs", "test_render_hook", "movement_test_hook",
         "save_config", "register"]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""): h.update(c)
    return h.hexdigest()


def image_dims(blob):
    if blob[:8] == b"\x89PNG\r\n\x1a\n" and len(blob) > 24:
        return list(struct.unpack_from(">II", blob, 16)), "PNG"
    if blob[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(blob):
            if blob[i] != 0xFF: break
            marker, seglen = blob[i + 1], struct.unpack_from(">H", blob, i + 2)[0]
            if marker in (0xC0, 0xC1, 0xC2):
                h, w = struct.unpack_from(">HH", blob, i + 5)
                return [w, h], "JPEG"
            i += 2 + seglen
    if blob.startswith(b"#?RADIANCE") or blob.startswith(b"#?RGBE"):
        return None, "HDR(Radiance)"
    if blob[:4] == b"\x76\x2f\x31\x01":
        return None, "EXR"
    return None, None


def parse_gltf_json(gltf, bin_chunk=b"", base_dir=None):
    acc = gltf.get("accessors", [])
    tris = verts = prims = 0
    mins, maxs = [1e18] * 3, [-1e18] * 3
    for mesh in gltf.get("meshes", []):
        for prim in mesh.get("primitives", []):
            prims += 1
            pos = acc[prim["attributes"]["POSITION"]]
            verts += pos["count"]
            if "min" in pos:
                for i in range(3):
                    mins[i] = min(mins[i], pos["min"][i])
                    maxs[i] = max(maxs[i], pos["max"][i])
            tris += (acc[prim["indices"]]["count"] if "indices" in prim
                     else pos["count"]) // 3
    anims = []
    for a in gltf.get("animations", []):
        dur = max([acc[s["input"]].get("max", [0])[0]
                   for s in a.get("samplers", [])] or [0])
        targets = sorted({gltf["nodes"][c["target"]["node"]].get("name")
                          for c in a.get("channels", [])})
        anims.append({"name": a.get("name"), "channels": len(a.get("channels", [])),
                      "duration_s": round(dur, 3), "target_nodes": targets})
    images, missing = [], []
    for im in gltf.get("images", []):
        dims = fmt = None; ref = im.get("uri")
        if "bufferView" in im and bin_chunk:
            bv = gltf["bufferViews"][im["bufferView"]]
            s = bv.get("byteOffset", 0)
            dims, fmt = image_dims(bin_chunk[s:s + bv["byteLength"]])
            ref = "embedded(bufferView)"
        elif ref and not ref.startswith("data:"):
            p = os.path.join(base_dir or ".", ref)
            if os.path.isfile(p):
                dims, fmt = image_dims(open(p, "rb").read()[:65536])
            else:
                missing.append(ref)
        images.append({"name": im.get("name"), "mimeType": im.get("mimeType"),
                       "ref": ref, "dimensions_px": dims, "format": fmt})
    buffers_missing = []
    for b in gltf.get("buffers", []):
        uri = b.get("uri")
        if uri and not uri.startswith("data:"):
            if not os.path.isfile(os.path.join(base_dir or ".", uri)):
                buffers_missing.append(uri)
    joints = [[gltf["nodes"][j].get("name") for j in s.get("joints", [])]
              for s in gltf.get("skins", [])]
    return {
        "generator": gltf.get("asset", {}).get("generator"),
        "nodes": len(gltf.get("nodes", [])), "meshes": len(gltf.get("meshes", [])),
        "primitives": prims, "vertices": verts, "triangles": tris,
        "materials": [m.get("name") for m in gltf.get("materials", [])],
        "material_detail": [{"name": m.get("name"),
                             "alphaMode": m.get("alphaMode", "OPAQUE"),
                             "doubleSided": m.get("doubleSided", False),
                             "has_basecolor_tex": bool(m.get("pbrMetallicRoughness", {})
                                                       .get("baseColorTexture")),
                             "metallic": m.get("pbrMetallicRoughness", {}).get("metallicFactor"),
                             "roughness": m.get("pbrMetallicRoughness", {}).get("roughnessFactor")}
                            for m in gltf.get("materials", [])],
        "textures": len(gltf.get("textures", [])), "images": images,
        "skins": len(gltf.get("skins", [])), "joints": joints,
        "animations": anims,
        "bounds_bind_pose_node_transforms_ignored": [mins, maxs] if prims else None,
        "missing_texture_refs": missing, "missing_buffer_refs": buffers_missing,
        "extensions_used": gltf.get("extensionsUsed", []),
    }


def parse_glb(path):
    data = open(path, "rb").read()
    magic, version, length = struct.unpack_from("<4sII", data, 0)
    if magic != b"glTF":
        raise ValueError(f"bad GLB magic {magic!r}")
    off, gltf, bin_chunk = 12, None, b""
    while off + 8 <= len(data):
        clen, ctype = struct.unpack_from("<I4s", data, off)
        chunk = data[off + 8:off + 8 + clen]
        if ctype == b"JSON": gltf = json.loads(chunk)
        elif ctype == b"BIN\x00": bin_chunk = chunk
        off += 8 + clen
    info = parse_gltf_json(gltf, bin_chunk, os.path.dirname(path))
    info.update({"glb_version": version, "declared_length": length,
                 "length_matches_file": length == len(data)})
    return info


def parse_obj(path):
    v = vt = vn = f = 0; mats = []; mins = [1e18] * 3; maxs = [-1e18] * 3
    missing_mtl = []
    for line in open(path, errors="replace"):
        if line.startswith("v "):
            v += 1
            xyz = [float(x) for x in line.split()[1:4]]
            for i in range(3):
                mins[i] = min(mins[i], xyz[i]); maxs[i] = max(maxs[i], xyz[i])
        elif line.startswith("vt "): vt += 1
        elif line.startswith("vn "): vn += 1
        elif line.startswith("f "): f += 1
        elif line.startswith("usemtl "): mats.append(line.split()[1])
        elif line.startswith("mtllib "):
            mtl = line.split()[1]
            if not os.path.isfile(os.path.join(os.path.dirname(path), mtl)):
                missing_mtl.append(mtl)
    return {"vertices": v, "uvs": vt, "normals": vn, "faces": f,
            "materials_used": sorted(set(mats)), "missing_mtl_refs": missing_mtl,
            "bounds": [mins, maxs] if v else None, "meshes": 1 if v else 0,
            "triangles": f, "images": [], "joints": [], "animations": [],
            "materials": sorted(set(mats)), "missing_texture_refs": missing_mtl}


def blender(mode, *args, timeout=180):
    cmd = [BLENDER, "-b", "--factory-startup", "-noaudio", "--python",
           os.path.join(HERE, "blender_inspect.py"), "--", mode, *args]
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    for line in p.stdout.splitlines():
        if line.startswith("RESULT_JSON:"):
            return json.loads(line[len("RESULT_JSON:"):])
    return {"ok": False, "error": "no RESULT_JSON from Blender",
            "stdout_tail": p.stdout[-500:], "stderr_tail": p.stderr[-500:]}


def renderer_loader_check(path):
    """Exercise studio_v12 glb_loader_v3 in renderer-venv (subprocess)."""
    venv_py = os.path.expanduser("~/workspace/tools/renderer-venv/bin/python")
    v12 = os.path.normpath(os.path.join(HERE, "..", "..", "studio_v12", "asset_import"))
    code = (
        "import sys,json;"
        f"sys.path.insert(0,{v12!r});"
        "from glb_loader_v3 import load_glb_v3;"
        f"a=load_glb_v3({os.path.abspath(path)!r});"
        "r=a.pose(list(a.clips)[0] if a.clips else None,0.1);"
        "print('LOADER_JSON:'+json.dumps({'clips':{k:round(v.duration,3) for k,v in a.clips.items()},"
        "'materials':a.material_names,'nodes':len(a.node_names),"
        "'pose_prims':len(r.prims),'joints':len(r.joint_positions),"
        "'warnings':a.warnings,'blob_reads':a.blob_reads}))"
    )
    p = subprocess.run([venv_py, "-c", code], capture_output=True, text=True,
                       timeout=120)
    for line in p.stdout.splitlines():
        if line.startswith("LOADER_JSON:"):
            return {"ok": True, **json.loads(line[len("LOADER_JSON:"):])}
    return {"ok": False, "stdout_tail": p.stdout[-400:],
            "stderr_tail": p.stderr[-600:]}


def repair_missing_textures(gltf_path, search_dirs):
    """Point missing external image URIs at a same-basename file found in
    search_dirs, else at a generated 4x4 placeholder PNG. Writes
    <name>.repaired.gltf beside the original; returns report."""
    gltf = json.load(open(gltf_path))
    base = os.path.dirname(os.path.abspath(gltf_path))
    repairs = []
    for im in gltf.get("images", []):
        uri = im.get("uri")
        if not uri or uri.startswith("data:") or os.path.isfile(os.path.join(base, uri)):
            continue
        found = None
        for d in search_dirs:
            cand = os.path.join(d, os.path.basename(uri))
            if os.path.isfile(cand): found = cand; break
        if found:
            im["uri"] = os.path.relpath(found, base)
            repairs.append({"missing": uri, "repaired_with": im["uri"], "method": "found_same_basename"})
        else:
            ph = os.path.join(base, "placeholder_4x4.png")
            if not os.path.isfile(ph):
                # minimal valid 4x4 RGB PNG (stdlib zlib)
                import zlib
                raw = b"".join(b"\x00" + b"\x80\x80\x80" * 4 for _ in range(4))
                def chunk(t, d):
                    c = struct.pack(">I", len(d)) + t + d
                    return c + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
                png = (b"\x89PNG\r\n\x1a\n"
                       + chunk(b"IHDR", struct.pack(">IIBBBBB", 4, 4, 8, 2, 0, 0, 0))
                       + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))
                open(ph, "wb").write(png)
            im["uri"] = "placeholder_4x4.png"
            repairs.append({"missing": uri, "repaired_with": im["uri"],
                            "method": "generated_placeholder_FLAG_FOR_ARTIST"})
    out = gltf_path.replace(".gltf", ".repaired.gltf")
    json.dump(gltf, open(out, "w"), indent=1)
    return {"repairs": repairs, "repaired_file": out if repairs else None}


def import_asset(path, target_height_m=None, do_still=False, still_path=None,
                 blender_crosscheck=False, register=True):
    path = os.path.abspath(path)
    ext = os.path.splitext(path)[1].lower()
    rec = {"file": path, "format": ext.lstrip(".").upper(),
           "imported_utc": datetime.now(timezone.utc).isoformat(), "steps": {}}
    S = rec["steps"]
    # 1 validate
    if not os.path.isfile(path):
        S["validate"] = {"ok": False, "error": "file not found"}
        rec["ok"] = False; return rec
    rec["bytes"] = os.path.getsize(path); rec["sha256"] = sha256(path)
    head = open(path, "rb").read(16)
    S["validate"] = {"ok": rec["bytes"] > 0, "bytes": rec["bytes"],
                     "magic_hex": head[:4].hex()}
    info = {}
    try:
        if ext == ".glb": info = parse_glb(path)
        elif ext == ".gltf":
            info = parse_gltf_json(json.load(open(path)), b"", os.path.dirname(path))
        elif ext == ".obj": info = parse_obj(path)
        elif ext == ".zip":
            with zipfile.ZipFile(path) as z:
                bad = z.testzip()
                entries = []
                for i in z.infolist():
                    dims = fmt = None
                    if i.filename.lower().endswith((".png", ".jpg", ".jpeg", ".hdr", ".exr")):
                        dims, fmt = image_dims(z.read(i.filename)[:65536])
                    entries.append({"name": i.filename, "bytes": i.file_size,
                                    "dimensions_px": dims, "format": fmt})
                surface = None
                for i in z.infolist():
                    if i.filename.endswith("surface.json"):
                        surface = json.loads(z.read(i.filename))
            info = {"zip_bad_entry": bad, "entries": entries, "surface_json": surface,
                    "meshes": 0, "triangles": 0, "images": [e for e in entries if e["format"]],
                    "joints": [], "animations": [], "materials": [],
                    "missing_texture_refs": []}
            S["validate"]["zip_testzip_bad_entry"] = bad
        elif ext in (".png", ".jpg", ".jpeg", ".hdr", ".exr"):
            dims, fmt = image_dims(open(path, "rb").read()[:65536])
            info = {"images": [{"name": os.path.basename(path), "dimensions_px": dims,
                                "format": fmt}], "meshes": 0, "triangles": 0,
                    "joints": [], "animations": [], "materials": [],
                    "missing_texture_refs": []}
        elif ext in (".fbx", ".blend", ".usd", ".usda", ".usdc", ".usdz"):
            b = blender("inspect", path)
            info = {"blender": b, "meshes": b.get("meshes", 0),
                    "triangles": b.get("polygons", 0), "vertices": b.get("vertices"),
                    "materials": b.get("materials", []), "images": b.get("images", []),
                    "joints": [[f"bone_{i}" for i in range(n)]
                               for n in (b.get("bones") or {}).values()],
                    "animations": [{"name": a} for a in b.get("actions", [])],
                    "bounds": b.get("bbox_world"), "missing_texture_refs": []}
            if not b.get("ok"):
                S["validate"] = {"ok": False, "blender_error": b.get("error")}
        else:
            S["validate"] = {"ok": False, "error": f"unsupported extension {ext}"}
            rec["ok"] = False; return rec
    except Exception as exc:
        S["validate"] = {"ok": False, "error": f"{type(exc).__name__}: {exc}"}
        rec["ok"] = False; return rec
    rec["info"] = info
    bounds = info.get("bounds") or info.get("bounds_bind_pose_node_transforms_ignored")
    size = ([bounds[1][i] - bounds[0][i] for i in range(3)] if bounds else None)
    # 2-6 inspect
    S["geometry_inspect"] = {"ok": True, "meshes": info.get("meshes"),
                             "vertices": info.get("vertices"),
                             "triangles": info.get("triangles")}
    S["texture_inspect"] = {"ok": True, "images": info.get("images", [])}
    S["material_inspect"] = {"ok": True, "materials": info.get("materials", []),
                             "detail": info.get("material_detail")}
    S["rig_inspect"] = {"ok": True, "skins": info.get("skins"),
                        "joints_per_skin": [len(j) for j in info.get("joints", [])],
                        "joint_names": info.get("joints", [])}
    S["animation_inspect"] = {"ok": True, "animations": info.get("animations", [])}
    # 7 scale normalize (report factor; geometry itself not rewritten here)
    height = size[1] if size else None
    S["scale_normalize"] = {
        "ok": True, "bbox_size_m_assumed": size, "height_axis_y_m": height,
        "target_height_m": target_height_m,
        "uniform_scale_to_target": (round(target_height_m / height, 6)
                                    if target_height_m and height else None),
        "unit_suspect": ("height>100 or <0.01: likely cm/mm units"
                         if height and (height > 100 or height < 0.01) else None)}
    # 8 orientation
    S["orientation"] = {"ok": True,
                        "assumed_up": "Y (glTF) / Z (Blender/FBX/USD import converts)",
                        "bbox_size": size,
                        "longest_axis": (["X", "Y", "Z"][size.index(max(size))]
                                         if size else None),
                        "ground_offset_min_y": bounds[0][1] if bounds else None,
                        "note": "forward axis cannot be proven from bbox alone; visual check required"}
    # 9 bbox
    S["bbox"] = {"ok": bool(bounds), "bounds": bounds, "size": size,
                 "caveat": "bind-pose accessor bounds, node transforms ignored for GLB/GLTF"}
    # 10 texture refs
    missing = info.get("missing_texture_refs", []) + info.get("missing_buffer_refs", [])
    S["texture_refs"] = {"ok": not missing, "missing": missing}
    # 11 test-render hook (small still only)
    if do_still and ext in (".glb", ".gltf", ".fbx", ".obj", ".blend",
                            ".usd", ".usdz", ".usda", ".usdc"):
        still_path = still_path or os.path.join(
            HERE, "stills", os.path.splitext(os.path.basename(path))[0] + ".png")
        os.makedirs(os.path.dirname(still_path), exist_ok=True)
        b = blender("render_still", path, still_path)
        S["test_render_hook"] = {"ok": bool(b.get("ok")), "still": still_path,
                                 "still_bytes": b.get("still_bytes"),
                                 "engine": "CYCLES CPU 160x160 4spp (Workbench/EEVEE need absent libEGL)",
                                 "error": b.get("error")}
    else:
        S["test_render_hook"] = {"ok": None, "status": "not_run (hook available; "
                                 "pass do_still=True for a 160px Workbench still)"}
    # 12 movement test hook: channel/target sanity (no render)
    anims = info.get("animations", [])
    joint_names = {j for skin in info.get("joints", []) for j in skin}
    move = []
    for a in anims:
        targets = a.get("target_nodes") or []
        move.append({"clip": a.get("name"), "duration_s": a.get("duration_s"),
                     "channels": a.get("channels"),
                     "targets_in_skin": (sum(t in joint_names for t in targets)
                                         if targets and joint_names else None),
                     "targets_total": len(targets) or None})
    S["movement_test_hook"] = {"ok": True if anims else None,
                               "status": "channel/target check only; deformation needs rendered preview",
                               "clips": move}
    if blender_crosscheck and ext in (".glb", ".gltf", ".obj"):
        rec["blender_crosscheck"] = blender("inspect", path)
    # 13 save config
    os.makedirs(CONFIG_DIR, exist_ok=True)
    cfg = os.path.join(CONFIG_DIR, os.path.splitext(os.path.basename(path))[0]
                       + ".import.json")
    rec["config_file"] = cfg
    S["save_config"] = {"ok": True, "config": cfg}
    # 14 register
    if register:
        reg = {}
        if os.path.isfile(REGISTRY):
            reg = json.load(open(REGISTRY))
        reg[path] = {"sha256": rec["sha256"], "bytes": rec["bytes"],
                     "format": rec["format"], "config": cfg,
                     "registered_utc": rec["imported_utc"]}
        json.dump(reg, open(REGISTRY, "w"), indent=1)
        S["register"] = {"ok": True, "registry": REGISTRY, "entries": len(reg)}
    else:
        S["register"] = {"ok": None, "status": "skipped by caller"}
    rec["ok"] = bool(S["validate"].get("ok"))
    json.dump(rec, open(cfg, "w"), indent=1)
    return rec


def intake(src, intake_dir):
    """Manual-upload intake: copy file (or extract ZIP package) into intake
    dir, then import every importable file found. Returns list of records."""
    import shutil
    os.makedirs(intake_dir, exist_ok=True)
    ext = os.path.splitext(src)[1].lower()
    files = []
    if ext == ".zip":
        dest = os.path.join(intake_dir, os.path.splitext(os.path.basename(src))[0])
        os.makedirs(dest, exist_ok=True)
        with zipfile.ZipFile(src) as z:
            # zip-slip guard
            for i in z.infolist():
                target = os.path.normpath(os.path.join(dest, i.filename))
                if not target.startswith(os.path.normpath(dest)):
                    raise ValueError(f"unsafe zip entry {i.filename}")
            z.extractall(dest)
        for root, _, names in os.walk(dest):
            for n in sorted(names):
                if os.path.splitext(n)[1].lower() in (
                        ".glb", ".gltf", ".fbx", ".obj", ".blend", ".usd", ".usdz",
                        ".png", ".jpg", ".jpeg", ".hdr", ".exr"):
                    files.append(os.path.join(root, n))
    else:
        dest = os.path.join(intake_dir, os.path.basename(src))
        if os.path.abspath(src) != os.path.abspath(dest):
            shutil.copy2(src, dest)
        files = [dest]
    return [import_asset(f) for f in files]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("path")
    ap.add_argument("--target-height", type=float)
    ap.add_argument("--still", action="store_true")
    ap.add_argument("--blender-crosscheck", action="store_true")
    ap.add_argument("--intake-dir")
    args = ap.parse_args(argv)
    if args.intake_dir:
        print(json.dumps(intake(args.path, args.intake_dir), indent=1)[:8000])
    else:
        rec = import_asset(args.path, target_height_m=args.target_height,
                           do_still=args.still,
                           blender_crosscheck=args.blender_crosscheck)
        print(json.dumps(rec, indent=1)[:8000])
    return 0


if __name__ == "__main__":
    sys.exit(main())
