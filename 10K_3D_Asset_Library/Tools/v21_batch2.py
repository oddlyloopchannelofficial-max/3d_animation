#!/usr/bin/env python3
"""Select and acquire V21 Batch 002 from the pinned Mint CC0 catalog."""
from __future__ import annotations

import concurrent.futures
import hashlib
import json
import pathlib
import re
import struct
import time
import urllib.request


ROOT = pathlib.Path("repo-v21/10K_3D_Asset_Library").resolve()
WORK = pathlib.Path("v21-research").resolve()
WORK.mkdir(exist_ok=True)
RESULTS = WORK / "batch_002_records"
RESULTS.mkdir(exist_ok=True)
CATALOG_PATH = pathlib.Path("v20-research/mint_catalog.json")
INDIA_HTML = pathlib.Path("v20-research/india_collection.data")
CATALOG_COMMIT = "208079d7a393d4f6efa4050d7856588e21d88efa"
LICENSE_EVIDENCE = (
    "https://github.com/mintdotgg/free-3d-models/blob/"
    + CATALOG_COMMIT
    + "/README.md#license"
)

MINT_TO_V21 = {
    "characters": "01_Humans",
    "clothing": "02_Clothing",
    "farm-animals": "03_Animals",
    "pets": "03_Animals",
    "wild-animals": "03_Animals",
    "sea-life": "03_Animals",
    "birds": "04_Birds",
    "buildings": "07_Buildings",
    "plants": "08_Trees_Plants",
    "trees": "08_Trees_Plants",
    "rocks-nature": "09_Natural_Environments",
    "cars": "10_Vehicles",
    "aircraft": "10_Vehicles",
    "boats": "10_Vehicles",
    "trains-transit": "10_Vehicles",
    "furniture": "11_Furniture",
    "street-props": "12_Everyday_Objects",
    "tools": "13_Mechanical_Components",
}


def used_slugs() -> set[str]:
    old = json.loads(pathlib.Path("repo-v21/3D_MASTER_LIBRARY_10000/asset_index.json").read_text())
    return {asset["source_slug"] for asset in old if asset.get("source") == "Mint"}


def select_queue() -> list[dict]:
    catalog = json.loads(CATALOG_PATH.read_text())
    by_slug = {asset["slug"]: asset for asset in catalog}
    used = used_slugs()
    india_slugs = set(re.findall(r'href="/free-3d-models/([a-z0-9-]+)"', INDIA_HTML.read_text()))
    excluded_as_equivalent = {"auto-rickshaw", "low-poly-auto-rickshaw", "low-poly-taj-mahal"}
    indian = [
        by_slug[slug]
        for slug in sorted(india_slugs - used - excluded_as_equivalent)
        if slug in by_slug
    ]
    if len(indian) != 70:
        raise RuntimeError(f"Expected 70 remaining India-collection assets, found {len(indian)}")

    desired = [("furniture", 10), ("tools", 10), ("trees", 5), ("buildings", 5)]
    international = []
    for category, count in desired:
        candidates = [
            asset
            for asset in catalog
            if asset["category"] == category
            and asset["style"] == "realistic"
            and asset["slug"] not in used
            and asset["slug"] not in india_slugs
        ]
        international.extend(candidates[:count])
    if len(international) != 30:
        raise RuntimeError(f"Expected 30 international assets, found {len(international)}")

    queue = []
    for classification, records in (("Indian", indian), ("International", international)):
        for asset in records:
            category = MINT_TO_V21[asset["category"]]
            queue.append(
                {
                    "asset_id": "V21-MINT-" + asset["slug"].upper(),
                    "asset_name": asset["name"],
                    "category": category,
                    "classification": classification,
                    "original_source_url": asset["url"],
                    "download_url": asset["glbUrl"],
                    "original_creator": "Mint AI 3D Modeler (provider-reported)",
                    "license": "CC0-1.0",
                    "license_evidence": LICENSE_EVIDENCE,
                    "attribution_required": False,
                    "source_version": CATALOG_COMMIT,
                    "source_slug": asset["slug"],
                    "source_category": asset["category"],
                    "description": asset["description"],
                    "provider_file_size": asset["glbBytes"],
                    "provider_triangles": asset["triangles"],
                    "provider_dimensions_m": asset["dimensionsMeters"],
                    "provider_style": asset["style"],
                    "batch": 2,
                }
            )
    (WORK / "batch_002_queue.json").write_text(json.dumps(queue, indent=2) + "\n")
    return queue


def acquire(record: dict) -> dict:
    result_path = RESULTS / (record["asset_id"] + ".json")
    destination = ROOT / record["category"] / record["classification"] / (record["source_slug"] + ".glb")
    if result_path.exists() and destination.exists():
        prior = json.loads(result_path.read_text())
        if prior.get("downloaded") and hashlib.sha256(destination.read_bytes()).hexdigest() == prior["sha256"]:
            return prior
    request = urllib.request.Request(
        record["download_url"],
        headers={"User-Agent": "MuseMasterLibraryV21/1.0 (CC0 Batch 002 acquisition)"},
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        payload = response.read(25 * 1024 * 1024 + 1)
    expected = record["provider_file_size"]
    if len(payload) != expected:
        raise RuntimeError(f"Byte mismatch for {record['asset_id']}: {len(payload)} != {expected}")
    if payload[:4] != b"glTF" or struct.unpack_from("<I", payload, 4)[0] != 2:
        raise RuntimeError(f"Invalid GLB header: {record['asset_id']}")
    if struct.unpack_from("<I", payload, 8)[0] != len(payload):
        raise RuntimeError(f"Invalid GLB length: {record['asset_id']}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix(".part")
    temporary.write_bytes(payload)
    temporary.replace(destination)
    completed = dict(record)
    completed.update(
        downloaded=True,
        repository_path=str(destination.relative_to(ROOT)),
        file_format="GLB",
        file_size_bytes=len(payload),
        sha256=hashlib.sha256(payload).hexdigest(),
        acquisition_status="DOWNLOADED",
    )
    result_path.write_text(json.dumps(completed, indent=2) + "\n")
    time.sleep(0.25)
    return completed


def main() -> None:
    queue = select_queue()
    failures = []
    completed = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
        futures = {executor.submit(acquire, record): record for record in queue}
        for future in concurrent.futures.as_completed(futures):
            record = futures[future]
            try:
                result = future.result()
                completed.append(result)
                print("DOWNLOADED", result["asset_id"], result["file_size_bytes"], flush=True)
            except Exception as exc:
                failures.append({"asset_id": record["asset_id"], "error": str(exc)})
                print("FAILED", record["asset_id"], str(exc), flush=True)
    summary = {
        "target": 100,
        "downloaded": len(completed),
        "Indian": sum(item["classification"] == "Indian" for item in completed),
        "International": sum(item["classification"] == "International" for item in completed),
        "failures": failures,
        "bytes": sum(item["file_size_bytes"] for item in completed),
    }
    (WORK / "batch_002_download_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))
    if failures or len(completed) != 100:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
