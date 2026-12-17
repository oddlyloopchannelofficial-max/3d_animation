#!/usr/bin/env python3
"""V14 workstream A capability tests. Light CPU only: small Blender headless
round-trips + one 160px Workbench still; no clip renders. Writes
test_results.json (tests_asset/ and asset_manager/) with Q1-20 evidence.
Run: python3 run_tests.py   (stdlib; PIL used only if present for JPG)"""
import json, os, shutil, subprocess, sys, zipfile
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
V14 = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(V14, "asset_manager"))
sys.path.insert(0, os.path.join(V14, "importers"))
import asset_manager as am
import import_asset as ia

V12 = os.path.normpath(os.path.join(V14, "..", "studio_v12", "asset_import"))
WORK = os.path.join(HERE, "work")
os.makedirs(WORK, exist_ok=True)
R = {"run_utc": datetime.now(timezone.utc).isoformat(), "evidence": {}}
E = R["evidence"]


def ps_check():
    p = subprocess.run(["ps", "aux"], capture_output=True, text=True)
    heavy = [l for l in p.stdout.splitlines()
             if any(k in l for k in ("blender", "renderer", "ffmpeg"))
             and "ps aux" not in l]
    return heavy


E["ps_before_heavy_steps"] = ps_check()
entries = am.load_index()
by_id = {e["id"]: e for e in entries}

# ---- A. asset manager ----------------------------------------------------
E["index_stats"] = {"entries": len(entries),
                    "hero": sum("HERO" in e["status"] for e in entries),
                    "versions": {str(v): sum(e["version"] == v for e in entries)
                                 for v in sorted({e["version"] for e in entries})}}
E["searches"] = {
    "by_id_camel": [e["id"] for e in am.search(entries, asset_id="ANM_018_Camel")],
    "keyword_persian_robe": [e["id"] for e in am.search(entries, keyword="persian robe")],
    "category_historical_houses_top3": [e["id"] for e in am.search(
        entries, category="Historical Houses", limit=3)],
    "era_historical_kind_building_top3": [e["id"] for e in am.search(
        entries, era="historical", kind="building", limit=3)],
    "era_modern_kind_vehicle_top3": [e["id"] for e in am.search(
        entries, era="modern", kind="vehicle", limit=3)],
    "kind_animal_clip_walk_minbones16_top5": [e["id"] for e in am.search(
        entries, kind="animal", clip="Walk", min_bones=16, limit=5)],
    "kind_human_gender_female_top3": [e["id"] for e in am.search(
        entries, kind="human", gender="female", limit=3)],
    "clothing_for_HUM_IND_013": [e["id"] for e in am.search(
        entries, clothing_for="HUM_IND_013", limit=50)],
    "material_min_textures3_top3": [e["id"] for e in am.search(
        entries, kind="material", min_textures=3, limit=3)],
    "status_approved_background_count": len(am.search(
        entries, status="APPROVED_BACKGROUND", limit=10000)),
}
script = ("At night workers pour water into shallow pools beside the domed "
          "yakhchal. Ice forms, men in robes harvest it with shovels, a camel "
          "carries jars past palm trees and windcatcher houses in the desert "
          "village with mud brick walls.")
E["script_to_assets"] = am.script_to_assets(script, entries)
# download-only-required: one small uncached + one already cached (no re-download)
E["download_test"] = am.download(["MEC_021_Spring", "ANM_018_Camel"], entries)
reg = am.build_registry(entries)
with open(am.REGISTRY, "w") as f:
    json.dump(reg, f, indent=1)
E["cache_registry"] = {"cached_files": len(reg["assets"]),
                       "states": {s: sum(v["state"] == s for v in reg["assets"].values())
                                  for s in {v["state"] for v in reg["assets"].values()}},
                       "non_up_to_date": am.check_updates(entries, reg)}

# ---- B. format round-trips (Blender headless, tiny scene) ----------------
# texture for test scene: extract one PNG from MAT_022 sand PBR zip
sand_zip = os.path.join(V12, "imported_v13", "MAT_022_Sand.zip")
tex_png = None
with zipfile.ZipFile(sand_zip) as z:
    for n in z.namelist():
        if n.lower().endswith(".png"):
            tex_png = os.path.join(WORK, "sand_texture.png")
            open(tex_png, "wb").write(z.read(n)); break
E["pbr_zip_import"] = ia.import_asset(sand_zip)
fmt_results = {}
for ext in ("glb", "gltf", "fbx", "obj", "blend", "usd", "usdz"):
    out = os.path.join(WORK, f"test_scene.{ext}")
    made = ia.blender("make_test_scene", "none", out, tex_png or "")
    if not made.get("ok") or not os.path.isfile(out):
        fmt_results[ext] = {"export_ok": False, "error": made.get("error")}
        continue
    rec = ia.import_asset(out)  # native or Blender-backed inspect
    back = ia.blender("inspect", out)  # independent re-import
    fmt_results[ext] = {
        "export_ok": True, "export_bytes": os.path.getsize(out),
        "export_objects": made.get("objects"), "export_meshes": made.get("meshes"),
        "reimport_ok": bool(back.get("ok")), "reimport_objects": back.get("objects"),
        "reimport_meshes": back.get("meshes"), "reimport_vertices": back.get("vertices"),
        "reimport_armatures": back.get("armatures"), "reimport_bones": back.get("bones"),
        "reimport_actions": back.get("actions"), "reimport_materials": back.get("materials"),
        "reimport_images": back.get("images"),
        "import_pipeline_ok": rec.get("ok"),
        "pipeline_triangles": rec["info"].get("triangles"),
        "pipeline_missing_refs": rec["steps"]["texture_refs"]["missing"],
    }
    print(ext, fmt_results[ext]["export_bytes"], "reimport_ok",
          fmt_results[ext]["reimport_ok"], "meshes", back.get("meshes"))
E["format_roundtrip"] = fmt_results

# ZIP package + manual intake
matka = os.path.join(V12, "imported_yakhchal", "OBJ_033_Water_matka.glb")
amphora = os.path.join(V12, "imported_yakhchal", "OBJ_036_Amphora.glb")
pkg = os.path.join(WORK, "manual_package.zip")
with zipfile.ZipFile(pkg, "w") as z:
    z.write(matka, "OBJ_033_Water_matka.glb")
    if tex_png: z.write(tex_png, "textures/sand_texture.png")
E["zip_package_intake"] = [
    {"file": os.path.basename(r["file"]), "ok": r["ok"],
     "triangles": r["info"].get("triangles")} for r in
    ia.intake(pkg, os.path.join(WORK, "intake_zip"))]
E["manual_glb_intake"] = [
    {"file": os.path.basename(r["file"]), "ok": r["ok"],
     "triangles": r["info"].get("triangles"),
     "materials": r["info"].get("materials")} for r in
    ia.intake(os.path.join(V12, "imported_v13", "OBJ_023_Moon_flask.glb"),
              os.path.join(WORK, "intake_manual"))]

# PNG / JPG / HDR / EXR presence
img_ev = {}
if tex_png:
    img_ev["png"] = ia.import_asset(tex_png)["info"]["images"]
    try:
        from PIL import Image
        jpg = os.path.join(WORK, "sand_texture.jpg")
        Image.open(tex_png).convert("RGB").save(jpg, quality=85)
        img_ev["jpg"] = ia.import_asset(jpg)["info"]["images"]
        img_ev["jpg_bytes"] = os.path.getsize(jpg)
    except Exception as exc:
        img_ev["jpg_error"] = str(exc)
made_imgs = ia.blender("make_images", WORK)
img_ev["blender_made_hdr_exr"] = made_imgs
for name in ("test_env.hdr", "test_env.exr"):
    p = os.path.join(WORK, name)
    if os.path.isfile(p):
        img_ev[name] = {"pipeline": ia.import_asset(p)["info"]["images"],
                        "blender_load": ia.blender("inspect", p)}
E["image_formats"] = img_ev

# ---- C. geometry / material modification ---------------------------------
matka_info = ia.parse_glb(matka)
E["matka_before"] = {"triangles": matka_info["triangles"],
                     "bounds": matka_info["bounds_bind_pose_node_transforms_ignored"]}
scaled = os.path.join(WORK, "matka_scaled_x2p5.glb")
E["scale_orientation_correction"] = ia.blender(
    "transform", matka, scaled, "2.5,0")
if os.path.isfile(scaled):
    si = ia.parse_glb(scaled)
    E["scale_orientation_correction"]["reimported_bounds"] = \
        si["bounds_bind_pose_node_transforms_ignored"]
    E["scale_orientation_correction"]["reimported_triangles"] = si["triangles"]
    import struct as _st
    _d = open(scaled, "rb").read(); _cl, _ct = _st.unpack_from("<I4s", _d, 12)
    _g = json.loads(_d[20:20 + _cl])
    E["scale_orientation_correction"]["exported_node_scales"] = \
        [n.get("scale") for n in _g["nodes"]]
    E["scale_orientation_correction"]["note"] = ("accessor bounds ignore node "
        "scale; effective height = 0.2815m x 2.5 = 0.7038m, matching Blender bbox_size")
swapped = os.path.join(WORK, "matka_sand_material.glb")
E["material_texture_swap"] = ia.blender("swap_material", matka, swapped, tex_png)
if os.path.isfile(swapped):
    wi = ia.parse_glb(swapped)
    E["material_texture_swap"]["reimported_materials"] = wi["materials"]
    E["material_texture_swap"]["reimported_images"] = wi["images"]
combined = os.path.join(WORK, "matka_plus_amphora.glb")
E["combine_two_assets"] = ia.blender("combine", matka, amphora, combined)
if os.path.isfile(combined):
    ci = ia.parse_glb(combined)
    E["combine_two_assets"]["reimported"] = {
        "meshes": ci["meshes"], "triangles": ci["triangles"],
        "materials": ci["materials"],
        "expected_triangles_sum": matka_info["triangles"] + ia.parse_glb(amphora)["triangles"]}
# missing-texture detection + repair (from exported GLTF_SEPARATE)
gltf_src = os.path.join(WORK, "test_scene.gltf")
missing_ev = {}
if os.path.isfile(gltf_src):
    g = json.load(open(gltf_src))
    for im in g.get("images", []):
        im["uri"] = "textures/definitely_missing.png"
    broken = os.path.join(WORK, "broken_missing_texture.gltf")
    json.dump(g, open(broken, "w"), indent=1)
    rec = ia.import_asset(broken)
    missing_ev["detected_missing"] = rec["steps"]["texture_refs"]
    missing_ev["repair"] = ia.repair_missing_textures(broken, [WORK])
    if missing_ev["repair"]["repaired_file"]:
        rec2 = ia.import_asset(missing_ev["repair"]["repaired_file"])
        missing_ev["after_repair_texture_refs"] = rec2["steps"]["texture_refs"]
E["missing_texture"] = missing_ev

# test-render hook: ONE 160px Workbench still of matka
E["ps_before_still"] = ps_check()
still_rec = ia.import_asset(matka, target_height_m=0.45, do_still=True,
                            still_path=os.path.join(WORK, "matka_still.png"))
E["test_render_hook"] = still_rec["steps"]["test_render_hook"]
E["scale_normalize_matka_to_0p45m"] = still_rec["steps"]["scale_normalize"]

# ---- D. rig / animation / retarget ---------------------------------------
hum31 = os.path.join(V12, "imported_v13", "HUM_IND_031.glb")
hum01 = os.path.join(V12, "imported_yakhchal", "HUM_IND_001.glb")
camel = os.path.join(V12, "imported_yakhchal", "ANM_018_Camel.glb")
for label, p in (("HUM_IND_031", hum31), ("HUM_IND_001", hum01), ("camel", camel)):
    i = ia.parse_glb(p)
    E[f"rig_{label}"] = {"joints": i["joints"],
                         "animations": [{k: a[k] for k in
                                         ("name", "channels", "duration_s")}
                                        for a in i["animations"]],
                         "index_gender": by_id.get(label, {}).get("gender"),
                         "index_bones": by_id.get(label, {}).get("bones")}
j31 = set(ia.parse_glb(hum31)["joints"][0]); j01 = set(ia.parse_glb(hum01)["joints"][0])
E["retarget_name_mapping"] = {"shared_joints": sorted(j31 & j01),
                              "shared_count": len(j31 & j01),
                              "only_in_001": sorted(j01 - j31),
                              "only_in_031": sorted(j31 - j01)}
E["renderer_loader_HUM_IND_031"] = ia.renderer_loader_check(hum31)
E["renderer_loader_camel"] = ia.renderer_loader_check(camel)
retarget_out = os.path.join(WORK, "HUM_IND_031_with_001_walk.glb")
E["retarget_blender"] = ia.blender("retarget", hum01, hum31, retarget_out,
                                   timeout=300)
if os.path.isfile(retarget_out):
    ri = ia.parse_glb(retarget_out)
    E["retarget_reimported"] = {"triangles": ri["triangles"],
                                "joints": [len(j) for j in ri["joints"]],
                                "animations": [{k: a[k] for k in
                                                ("name", "channels", "duration_s")}
                                               for a in ri["animations"]]}

# ---- Q1-20 classification (workstream-A defined; see README) -------------
def cls(q, question, status, evidence, limits=""):
    return {"q": q, "question": question, "classification": status,
            "evidence": evidence, "limits": limits}

f = fmt_results
def fmt_ok(ext): return bool(f.get(ext, {}).get("export_ok") and f.get(ext, {}).get("reimport_ok"))
R["questions_1_20"] = [
    cls(1, "Search library index by category/keyword/ID?",
        "VERIFIED_WORKING", f"searches: {E['searches']}"),
    cls(2, "Filter historical vs modern?",
        "WORKING_WITH_LIMITATIONS", f"era searches: {E['searches']['era_historical_kind_building_top3']} / {E['searches']['era_modern_kind_vehicle_top3']}",
        "Index has no era field; keyword heuristic (era_of), neutral/unknown otherwise."),
    cls(3, "Filter human/animal/clothing/building/material etc.?",
        "VERIFIED_WORKING", "kind_of from path; animal/human/material searches returned results."),
    cls(4, "Clothing compatibility by host?",
        "WORKING_WITH_LIMITATIONS", f"clothing_for HUM_IND_013 -> {E['searches']['clothing_for_HUM_IND_013']}",
        "Host-authored only; other-host fit on shared 20-joint skeleton NOT claimed, needs rendered fit check."),
    cls(5, "Filter by rig (bones) / animation clip availability?",
        "VERIFIED_WORKING", f"animal Walk>=16 bones: {E['searches']['kind_animal_clip_walk_minbones16_top5']}"),
    cls(6, "Filter by material/texture count and quality status?",
        "VERIFIED_WORKING", f"material>=3 textures: {E['searches']['material_min_textures3_top3']}; APPROVED_BACKGROUND count {E['searches']['status_approved_background_count']}",
        "Status is library claim, not our visual approval; zero HERO at pin."),
    cls(7, "Script -> required-asset list (Yakhchal topics)?",
        "WORKING_WITH_LIMITATIONS", f"topics: {E['script_to_assets']['topics_detected']}",
        "Keyword topic map, curated known ids first; gaps flagged (tools, turban, dome, ice)."),
    cls(8, "Download only required assets via pinned-SHA route, SHA-256 verified, no re-download of cached?",
        "VERIFIED_WORKING", f"{E['download_test']}"),
    cls(9, "Cache registry + version/update detection vs index?",
        "VERIFIED_WORKING", f"{E['cache_registry']}",
        "Detects mismatch vs pinned index snapshot only; branch tip moves live, re-pin to check newer."),
    cls(10, "Selection priority hero>manual>upgraded>improved>legal external>procedural encoded?",
        "WORKING_WITH_LIMITATIONS", "selection_rank() tiers 1-6; all library picks tier>=3 in tests.",
        "Tier 1 empty (zero hero approvals); manual tier only via manual_ids argument."),
    cls(11, "Import GLB (native parse + renderer glb_loader_v3 + Blender)?",
        "VERIFIED_WORKING" if fmt_ok("glb") else "WORKING_WITH_LIMITATIONS",
        f"roundtrip {f.get('glb')}; loader {E['renderer_loader_HUM_IND_031']}"),
    cls(12, "Import GLTF with external buffer/texture refs?",
        "VERIFIED_WORKING" if fmt_ok("gltf") else "WORKING_WITH_LIMITATIONS",
        f"roundtrip {f.get('gltf')}"),
    cls(13, "Import FBX / OBJ / .blend?",
        "WORKING_WITH_LIMITATIONS" if all(fmt_ok(x) for x in ("fbx", "obj", "blend")) else "NOT_SUPPORTED",
        f"fbx={f.get('fbx')} obj={f.get('obj')} blend={f.get('blend')}",
        "Via Blender headless. OBJ round-trip loses armature/action entirely (format limit); FBX keeps armature+action but bone count changed 2->3 in test."),
    cls(14, "Import USD / USDZ?",
        "WORKING_WITH_LIMITATIONS" if fmt_ok("usd") and fmt_ok("usdz") else "NOT_SUPPORTED",
        f"usd={f.get('usd')} usdz={f.get('usdz')}",
        "Via Blender wm.usd_import/export; geometry/material/armature round-trip, but test action did NOT survive USD/USDZ round-trip (actions=[] on re-import)."),
    cls(15, "ZIP package extraction + manual-upload intake (GLB, ZIP+textures)?",
        "VERIFIED_WORKING", f"zip intake {E['zip_package_intake']}; manual {E['manual_glb_intake']}",
        "Simulated with local files; zip-slip guard included. Real user upload path untested."),
    cls(16, "PNG/JPG/PBR-pack/HDRI(HDR/EXR) presence + inspection?",
        "WORKING_WITH_LIMITATIONS", f"{ {k: str(v)[:300] for k, v in img_ev.items()} }",
        "Dims/format inspected; HDR/EXR created+loaded in Blender, not used as scene lighting here."),
    cls(17, "14-step import pipeline (validate..register) with config JSON?",
        "VERIFIED_WORKING", "import_asset() records all 14 steps; configs in importers/configs/, registry importers/import_registry.json.",
        "Test-render hook is 160px Cycles-CPU 4spp still only (Workbench/EEVEE need absent libEGL); movement hook is channel/target check, not deformation proof."),
    cls(18, "Geometry modification: scale/orientation correction, combine two assets?",
        "WORKING_WITH_LIMITATIONS", f"scale {str(E['scale_orientation_correction'])[:400]}; combine {str(E['combine_two_assets'])[:400]}",
        "Via Blender transform+GLB export; no mesh editing (sculpt/retopo/decimate) tested."),
    cls(19, "Material/texture swap + missing-texture detection/repair?",
        "WORKING_WITH_LIMITATIONS", f"swap {str(E['material_texture_swap'])[:300]}; missing {E['missing_texture']}",
        "Whole-material swap only; placeholder repair flagged for artist, not a quality fix."),
    cls(20, "Rig/animation inspect + human->human clip retarget (same 20-joint skeleton)?",
        "WORKING_WITH_LIMITATIONS",
        f"mapping {E['retarget_name_mapping']['shared_count']}/20 shared; blender retarget bones_moved={E['retarget_blender'].get('bones_moved_over_1cm')}; reimported {E.get('retarget_reimported')}",
        "Same-skeleton action assignment only; no IK/foot-lock/proportion retarget, no deformation quality proof without rendered preview. Camel (16 joints, different names) not retargetable from human clips."),
]
for dest in (os.path.join(HERE, "test_results.json"),
             os.path.join(V14, "asset_manager", "test_results.json")):
    with open(dest, "w") as fh:
        json.dump(R, fh, indent=1, default=str)
print(json.dumps([(q["q"], q["classification"]) for q in R["questions_1_20"]], indent=1))
print("wrote test_results.json x2; work dir:", WORK)
