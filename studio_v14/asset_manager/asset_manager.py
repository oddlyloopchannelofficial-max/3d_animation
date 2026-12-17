#!/usr/bin/env python3
"""V14 Asset Manager (workstream A). Stdlib only, zero cost.

Reads the pinned library index snapshot (studio_v12/asset_import/
asset_index_latest.json; repo oddlyloopchannelofficial-max/3d_animation,
branch codex-v8-studio-01, pinned commit ba902f3d... see V13_ASSET_SYNC.md),
searches/filters it, maps a narration script to a required-asset list,
downloads ONLY required assets via the pinned-SHA raw.githubusercontent route
(reusing fetch_v13.py logic; never re-downloads a SHA-verified cached file),
and maintains a cache registry with update detection vs the index.

Selection priority (encoded in selection_rank):
  1 HERO-approved  2 manual upload  3 upgraded (v>=9)  4 improved (v2..v8)
  5 legal external (CC0/original licence, v1)  6 procedural (no asset -> gap)
NOTE: at the pin the library has ZERO hero approvals, so tier 1 is empty
in practice; nothing here promotes an asset to hero.
"""
from __future__ import annotations
import argparse, hashlib, json, os, re, subprocess, sys, urllib.parse
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
V12_IMPORT = os.path.normpath(os.path.join(HERE, "..", "..", "studio_v12", "asset_import"))
DEFAULT_INDEX = os.path.join(V12_IMPORT, "asset_index_latest.json")
CACHE_DIR = os.path.join(HERE, "cache")
REGISTRY = os.path.join(HERE, "cache_registry.json")
REPO = "oddlyloopchannelofficial-max/3d_animation"
PINNED_REF = "ba902f3dacc5eeee704ff1f24d923262163a183d"  # batch 64, 383/700
# Existing verified caches (read-only; never modified by this tool)
KNOWN_CACHE_DIRS = [os.path.join(V12_IMPORT, d) for d in
                    ("imported", "imported_yakhchal", "imported_v13")] + [CACHE_DIR]

HIST_WORDS = ("historical", "hist", "traditional", "persian", "ancient", "medieval")
MODERN_WORDS = ("modern", "vehicle", "sedan", "phone", "computer", "professional",
                "warehouse", "office", "suv", "truck")


def load_index(path=DEFAULT_INDEX):
    with open(path) as f:
        entries = json.load(f)
    return entries


def kind_of(e):
    p = e.get("path", "")
    top = p.split("/")[0].lower()
    if top == "humans": return "human"
    if top == "animals": return "animal"
    if top == "clothing": return "clothing"
    if top.startswith("materials"): return "material"
    if top.startswith("historical") or top.startswith("modern houses") or top == "buildings":
        return "building"
    if top.startswith("trees"): return "plant"
    if top.startswith("mountains"): return "terrain"
    if top.startswith("mechanical"): return "mechanical"
    if top == "vehicles": return "vehicle"
    if top == "furniture": return "furniture"
    return "object"


def era_of(e):
    """Heuristic only (index has no era field) — flagged as such in output."""
    hay = f"{e['id']} {e.get('name','')} {e.get('category','')} {e.get('path','')}".lower()
    if any(w in hay for w in HIST_WORDS): return "historical"
    if any(w in hay for w in MODERN_WORDS): return "modern"
    return "neutral/unknown"


def selection_rank(e, manual_ids=frozenset()):
    """Lower = preferred. Tiers per module docstring."""
    status = (e.get("status") or "").upper()
    if "HERO" in status: tier = 1
    elif e["id"] in manual_ids: tier = 2
    elif e.get("version", 1) >= 9: tier = 3
    elif e.get("version", 1) >= 2: tier = 4
    elif re.search(r"cc0|original", (e.get("license") or "").lower()): tier = 5
    else: tier = 6
    # Within a tier: approved-ish status first, then newer version, then tris
    status_rank = {"APPROVED_BACKGROUND": 0, "APPROVED_WITH_LIMITATIONS": 1,
                   "VISUAL_REVIEW_PENDING": 2, "REQUIRES_VISUAL_REVIEW": 3}.get(status, 4)
    return (tier, status_rank, -e.get("version", 1), -(e.get("triangles") or 0))


def search(entries, category=None, keyword=None, asset_id=None, era=None,
           kind=None, host=None, clothing_for=None, min_bones=None, clip=None,
           has_material=None, min_textures=None, status=None, min_version=None,
           gender=None, limit=50):
    out = []
    for e in entries:
        if asset_id and e["id"] != asset_id: continue
        if category and category.lower() not in e.get("category", "").lower(): continue
        if keyword:
            hay = f"{e['id']} {e.get('name','')} {e.get('category','')} {e.get('path','')} {e.get('outfit','')}".lower()
            if not all(w.lower() in hay for w in keyword.split()): continue
        if era and era_of(e) != era: continue
        if kind and kind_of(e) != kind: continue
        if host and e.get("host") != host: continue
        if clothing_for:
            # Garment is compatible if authored for this host, or host-agnostic
            # fitted clothing sharing the 20-joint human skeleton (needs visual fit check).
            if kind_of(e) != "clothing": continue
            # Host-authored garments are host-specific (index limitations say so);
            # a different host is NOT claimed compatible even on the shared
            # 20-joint skeleton — that needs a rendered fit check.
            if e.get("host") not in (clothing_for, None): continue
        if min_bones is not None and (e.get("bones") or 0) < min_bones: continue
        if clip and clip.lower() not in [c.lower() for c in e.get("clips", [])]: continue
        if has_material and not (e.get("materials") or 0): continue
        if min_textures is not None and (e.get("textures") or 0) < min_textures: continue
        if status and status.upper() not in (e.get("status") or "").upper(): continue
        if min_version is not None and e.get("version", 1) < min_version: continue
        if gender and e.get("gender") != gender: continue
        out.append(e)
    out.sort(key=selection_rank)
    return out[:limit]


# --- script -> required assets -------------------------------------------
# topic -> (script trigger words, index search terms, known-good ids, gap note)
TOPIC_MAP = {
    "yakhchal_dome": (["yakhchal", "yakhchāl", "ice house", "dome", "domed"],
                      ["windcatcher"], [], "No domed mud-brick yakhchal in library; dome is procedural, windcatcher houses are background only."),
    "ice": (["ice", "frozen", "freeze", "frost"],
            ["frostedglass", "mat_027"], ["MAT_027"], "No true ice material/model; MAT_027 FrostedGlass is a proxy only."),
    "desert_sand": (["desert", "sand", "dune"],
                    ["dunes", "sand"], ["TER_016_Dunes", "MAT_022"], None),
    "mountains": (["mountain", "hill", "mesa"],
                  ["alpine", "mesa", "mountain"], ["TER_003_Alpine", "TER_045_Mesa"], "v1 terrain; far backdrop only (V12 test06 cone-mountain FAIL)."),
    "water_pool_qanat": (["water", "pool", "qanat", "channel", "canal", "stream"],
                         ["mat_026", "matka"], ["MAT_026", "OBJ_033_Water_matka"], "No qanat/channel geometry; procedural channel + MAT_026 surface cue."),
    "worker_human": (["worker", "man", "men", "people", "villager", "farmer", "woman", "women"],
                     ["hum_ind"], ["HUM_IND_001", "HUM_IND_002", "HUM_IND_031", "HUM_IND_043"],
                     "No historical/Persian human; modern Indian hosts re-dressed. Index DOES record gender (031=female) despite V13 sync note."),
    "persian_clothing": (["robe", "tunic", "clothing", "dress", "turban", "shawl"],
                         ["persian", "merchant", "shawl"], ["CLO_039_Historical_Persian_robe",
                          "CLO_040_Historical_Persian_tunic", "CLO_042_Historical_merchant_clothing",
                          "CLO_015_Traditional_shawl"], "No turban/headscarf asset; procedural turban required."),
    "camel": (["camel"], ["camel"], ["ANM_018_Camel"], "Exactly one camel in library."),
    "palm_trees": (["palm", "tree", "oasis"], ["palm"], ["PLT_005_Palm", "PLT_003_Palm"],
                   "v1 palms, cartoonish up close (V12 test06); distance only."),
    "village_houses": (["village", "house", "houses", "windcatcher", "town"],
                       ["windcatcher", "terrace"], ["HSE_HIST_009_Windcatcher",
                        "HSE_HIST_007_Windcatcher", "HSE_HIST_030_Terrace"], "v1, background >=15 m only."),
    "vessels": (["jar", "pot", "matka", "amphora", "flask", "vase", "vessel", "bucket"],
                ["matka", "amphora", "flask", "vase", "storage_jar"],
                ["OBJ_033_Water_matka", "OBJ_036_Amphora", "OBJ_023_Moon_flask",
                 "OBJ_025_Gourd_vase", "OBJ_037_Storage_jar"], None),
    "mud_brick": (["brick", "mud", "adobe", "clay", "wall"],
                  ["adobe", "brick", "sandstone"], ["MAT_018", "MAT_017", "MAT_043"], None),
    "tools": (["shovel", "pick", "axe", "hammer", "saw", "basket", "ladder", "rope",
               "cart", "harvest", "dig", "cut"],
              ["shovel", "basket", "ladder", "rope"], [],
              "GAP: no harvesting/ice tools in the 750; procedural or manual request."),
    "night_sky": (["night", "star", "moon", "sky", "cold night"],
                  ["moon_flask"], ["OBJ_023_Moon_flask"], "No sky/HDRI asset in index; procedural sky/HDRI manual request."),
    "food_storage": (["food", "store", "storage", "summer", "preserve"],
                     ["storage"], ["OBJ_037_Storage_jar"], None),
}


def script_to_assets(text, entries):
    by_id = {e["id"]: e for e in entries}
    low = text.lower()
    required = []
    for topic, (triggers, terms, known, gap) in TOPIC_MAP.items():
        hits = [t for t in triggers if t in low]
        if not hits:
            continue
        cands = {}
        for kid in known:
            if kid in by_id: cands[kid] = by_id[kid]
        for term in terms:
            for e in search(entries, keyword=term, limit=8):
                cands[e["id"]] = e
        # Curated known ids (topic relevance, V12/V13 evidence) first, in
        # listed order; remaining search hits by selection priority tier.
        known_ranked = [by_id[k] for k in known if k in by_id]
        rest = sorted((e for i, e in cands.items() if i not in known),
                      key=selection_rank)
        ranked = known_ranked + rest
        required.append({
            "topic": topic, "script_triggers": hits,
            "candidates": [{"id": e["id"], "version": e.get("version"),
                            "status": e.get("status"), "kind": kind_of(e),
                            "era_heuristic": era_of(e),
                            "selection_tier": selection_rank(e)[0],
                            "bones": e.get("bones"), "clips": e.get("clips")}
                           for e in ranked[:6]],
            "chosen": ranked[0]["id"] if ranked else None,
            "gap_or_limit": gap,
            "fallback": "procedural" if not ranked else None,
        })
    return {"topics_detected": [r["topic"] for r in required], "required": required}


# --- download (pinned SHA, download-only-required, no re-download) -------
def sha_size(path):
    h = hashlib.sha256(); n = 0
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk); n += len(chunk)
    return n, h.hexdigest()


def find_cached(entry):
    name = os.path.basename(entry["path"])
    for d in KNOWN_CACHE_DIRS:
        p = os.path.join(d, name)
        if os.path.isfile(p):
            n, digest = sha_size(p)
            if n == entry["size"] and digest == entry["sha256"]:
                return p
    return None


def download(ids, entries, dest=CACHE_DIR, ref=PINNED_REF):
    by_id = {e["id"]: e for e in entries}
    os.makedirs(dest, exist_ok=True)
    results = []
    for aid in ids:
        if aid not in by_id:
            results.append({"id": aid, "result": "NOT_IN_INDEX"}); continue
        e = by_id[aid]
        cached = find_cached(e)
        if cached:
            results.append({"id": aid, "result": "already_cached_sha_verified",
                            "path": cached, "bytes": e["size"]}); continue
        url = (f"https://raw.githubusercontent.com/{REPO}/{ref}/"
               + urllib.parse.quote("3d designs/" + e["path"]))
        out = os.path.join(dest, os.path.basename(e["path"]))
        p = subprocess.run(["curl", "-sS", "-L", "--fail", "--max-time", "120",
                            "-o", out, url], capture_output=True, text=True)
        if p.returncode != 0:
            results.append({"id": aid, "result": "DOWNLOAD_FAILED",
                            "error": p.stderr.strip()[:300], "url": url}); continue
        n, digest = sha_size(out)
        ok = n == e["size"] and digest == e["sha256"]
        if not ok:
            os.rename(out, out + ".MISMATCH")
            results.append({"id": aid, "result": "SHA_MISMATCH_kept_as_.MISMATCH",
                            "bytes": n, "expected_bytes": e["size"]}); continue
        results.append({"id": aid, "result": "downloaded_sha_verified",
                        "path": out, "bytes": n, "sha256": digest, "url": url})
    return results


# --- cache registry + update detection ------------------------------------
def build_registry(entries, extra_dirs=()):
    by_name = {os.path.basename(e["path"]): e for e in entries}
    reg = {"generated_utc": datetime.now(timezone.utc).isoformat(),
           "pinned_ref": PINNED_REF, "index_entries": len(entries), "assets": {}}
    for d in list(KNOWN_CACHE_DIRS) + list(extra_dirs):
        if not os.path.isdir(d): continue
        for name in sorted(os.listdir(d)):
            if name.endswith((".json", ".md", ".MISMATCH")): continue
            p = os.path.join(d, name)
            if not os.path.isfile(p): continue
            n, digest = sha_size(p)
            e = by_name.get(name)
            if e is None:
                state, aid, ver = "not_in_index_manual_or_external", None, None
            elif digest == e["sha256"] and n == e["size"]:
                state, aid, ver = "up_to_date_at_pin", e["id"], e.get("version")
            else:
                state, aid, ver = "UPDATE_AVAILABLE_OR_MISMATCH", e["id"], e.get("version")
            reg["assets"][name] = {"id": aid, "path": p, "bytes": n, "sha256": digest,
                                   "index_version": ver, "state": state,
                                   "source": "manual" if e is None else "library"}
    return reg


def check_updates(entries, registry=None):
    registry = registry or build_registry(entries)
    return {k: v for k, v in registry["assets"].items()
            if v["state"] != "up_to_date_at_pin"}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--index", default=DEFAULT_INDEX)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("search")
    for a in ("category", "keyword", "asset-id", "era", "kind", "host",
              "clothing-for", "clip", "status", "gender"):
        s.add_argument(f"--{a}")
    s.add_argument("--min-bones", type=int); s.add_argument("--min-textures", type=int)
    s.add_argument("--min-version", type=int); s.add_argument("--limit", type=int, default=20)
    s.add_argument("--has-material", action="store_true")
    sc = sub.add_parser("script"); sc.add_argument("--text", required=True)
    d = sub.add_parser("download"); d.add_argument("ids", nargs="+")
    sub.add_parser("registry"); sub.add_parser("check-updates"); sub.add_parser("stats")
    args = ap.parse_args(argv)
    entries = load_index(args.index)
    if args.cmd == "search":
        res = search(entries, category=args.category, keyword=args.keyword,
                     asset_id=args.asset_id, era=args.era, kind=args.kind,
                     host=args.host, clothing_for=args.clothing_for,
                     min_bones=args.min_bones, clip=args.clip,
                     has_material=args.has_material, min_textures=args.min_textures,
                     status=args.status, min_version=args.min_version,
                     gender=args.gender, limit=args.limit)
        print(json.dumps([{k: e.get(k) for k in
                           ("id", "category", "version", "status", "bones", "clips",
                            "triangles", "host", "gender", "license")} |
                          {"kind": kind_of(e), "era_heuristic": era_of(e),
                           "selection_tier": selection_rank(e)[0]} for e in res], indent=1))
    elif args.cmd == "script":
        print(json.dumps(script_to_assets(args.text, entries), indent=1))
    elif args.cmd == "download":
        print(json.dumps(download(args.ids, entries), indent=1))
    elif args.cmd == "registry":
        reg = build_registry(entries)
        with open(REGISTRY, "w") as f: json.dump(reg, f, indent=1)
        print(f"{len(reg['assets'])} cached assets -> {REGISTRY}")
    elif args.cmd == "check-updates":
        print(json.dumps(check_updates(entries), indent=1))
    elif args.cmd == "stats":
        from collections import Counter
        print(json.dumps({"entries": len(entries),
                          "categories": Counter(e["category"] for e in entries),
                          "status": Counter(e["status"] for e in entries),
                          "version": Counter(e["version"] for e in entries),
                          "hero": sum("HERO" in e["status"] for e in entries)}, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
