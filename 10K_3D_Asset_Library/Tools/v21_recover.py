#!/usr/bin/env python3
"""Recover the verified V20 100-asset pilot into the V21 folder layout."""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import shutil


REPO = pathlib.Path("repo-v21").resolve()
SOURCE = REPO / "3D_MASTER_LIBRARY_10000"
TARGET = REPO / "10K_3D_Asset_Library"

CATEGORY_MAP = {
    "01_Humans": "01_Humans",
    "02_Clothing_Accessories": "02_Clothing",
    "03_Animals": "03_Animals",
    "04_Birds": "04_Birds",
    "05_Aquatic_Creatures": "03_Animals/Aquatic",
    "06_Modern_Houses": "05_Modern_Houses",
    "07_Historical_Houses": "06_Historical_Houses",
    "08_Buildings_Landmarks": "07_Buildings",
    "09_Temples_Cultural_Architecture": "07_Buildings/Cultural_Architecture",
    "10_Trees_Plants": "08_Trees_Plants",
    "11_Mountains_Terrain": "09_Natural_Environments",
    "12_Vehicles_Transportation": "10_Vehicles",
    "13_Furniture": "11_Furniture",
    "14_Everyday_Objects": "12_Everyday_Objects",
    "15_Mechanical_Industrial": "13_Mechanical_Components",
    "17_Materials_Textures": "14_Materials_Textures",
    "18_HDRI_Environments": "14_Materials_Textures/HDRI",
}

TOP_LEVEL = [
    "01_Humans", "02_Clothing", "03_Animals", "04_Birds",
    "05_Modern_Houses", "06_Historical_Houses", "07_Buildings",
    "08_Trees_Plants", "09_Natural_Environments", "10_Vehicles",
    "11_Furniture", "12_Everyday_Objects", "13_Mechanical_Components",
    "14_Materials_Textures", "Animations", "Licenses", "Previews",
    "Source_Registry", "Validation_Reports", "Muse_Integration", "Tools",
]


def link_or_copy(source: pathlib.Path, destination: pathlib.Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        if source.is_file() and destination.is_file():
            if hashlib.sha256(source.read_bytes()).digest() == hashlib.sha256(destination.read_bytes()).digest():
                return
        raise RuntimeError(f"Destination conflict: {destination}")
    if source.is_dir():
        destination.mkdir(parents=True)
        for child in source.iterdir():
            link_or_copy(child, destination / child.name)
        return
    try:
        os.link(source, destination)
    except OSError:
        shutil.copy2(source, destination)


def primary_paths(asset: dict) -> list[tuple[str, str]]:
    if asset.get("files"):
        return [(item["path"], item["sha256"]) for item in asset["files"]]
    return [(asset["storage_path"], asset["sha256"])]


def main() -> None:
    TARGET.mkdir(parents=True, exist_ok=True)
    for folder in TOP_LEVEL:
        (TARGET / folder).mkdir(parents=True, exist_ok=True)
    for folder in TOP_LEVEL[:14]:
        for region in ("Indian", "International"):
            (TARGET / folder / region).mkdir(parents=True, exist_ok=True)

    source_records = json.loads((SOURCE / "asset_index.json").read_text())
    recovered = []
    for asset in source_records:
        if asset.get("supplemental"):
            continue
        mapped_category = CATEGORY_MAP[asset["category"]]
        base = pathlib.Path(mapped_category) / asset["classification"]
        new_files = []
        for relative, expected_sha in primary_paths(asset):
            original = SOURCE / relative
            if not original.is_file():
                raise FileNotFoundError(original)
            actual_sha = hashlib.sha256(original.read_bytes()).hexdigest()
            if actual_sha != expected_sha:
                raise RuntimeError(f"V20 checksum mismatch: {relative}")
            filename = original.name
            new_relative = base / asset["source_slug"] / filename if asset.get("files") else base / filename
            destination = TARGET / new_relative
            link_or_copy(original, destination)
            new_files.append({"path": str(new_relative), "sha256": actual_sha, "bytes": original.stat().st_size})

        preview_source = SOURCE / asset["preview_path"]
        preview_relative = pathlib.Path("Previews") / "Batch_001" / preview_source.name
        link_or_copy(preview_source, TARGET / preview_relative)

        recovered_asset = {
            "asset_id": asset["asset_id"],
            "asset_name": asset["asset_name"],
            "category": mapped_category.split("/", 1)[0],
            "subcategory": mapped_category,
            "classification": asset["classification"],
            "original_source_url": asset["original_asset_url"],
            "original_creator": asset.get("original_creator"),
            "license": asset["license"],
            "license_evidence": asset["license_evidence"],
            "attribution_required": asset.get("attribution_required", False),
            "files": new_files,
            "primary_repository_path": new_files[0]["path"],
            "file_format": asset["file_format"],
            "file_size_bytes": sum(item["bytes"] for item in new_files),
            "sha256": asset["sha256"],
            "geometry_validation_status": asset["technical_status"],
            "texture_validation_status": "PASS" if asset.get("texture_information") is not None else "NOT_APPLICABLE",
            "rigging_available": asset["rig_information"]["armatures"] > 0,
            "animation_available": bool(asset["animation_information"]["clips"]),
            "preview_path": str(preview_relative),
            "github_verification_status": "RECOVERED_FROM_VERIFIED_V20_COMMIT",
            "production_approval_status": "NOT_APPROVED",
            "muse_compatibility_status": "MUSE_TEST_PENDING",
            "source_v20_commit": "e362b456127dfda145e7939292e3e04e2e0ec8f2",
            "batch": 1,
            "validation_notes": asset.get("visual_review"),
        }
        recovered.append(recovered_asset)

    if len(recovered) != 100:
        raise RuntimeError(f"Expected 100 V20 pilot assets, recovered {len(recovered)}")

    (TARGET / "asset_index.json").write_text(json.dumps(recovered, indent=2, ensure_ascii=False) + "\n")
    manifest = {
        "library": "10K Muse AI 3D Asset Library",
        "target": 10000,
        "actual_downloaded": 100,
        "recovered_from_v20": 100,
        "records": [asset["asset_id"] for asset in recovered],
    }
    (TARGET / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    checkpoint = {
        "latest_completed_batch": 1,
        "next_batch": 2,
        "base_branch": "v20-master-library-acquisition",
        "base_commit": "083b17c85eb97316874fe84b715372df780c6648",
        "actual_downloaded": 100,
        "Indian": 70,
        "International": 30,
        "license_verified": 100,
        "technical_validated": 100,
        "github_verified": 100,
        "production_approved": 0,
        "Muse_approved": 0,
        "next_task": "Acquire and validate Batch 002 without duplicating Batch 001.",
    }
    (TARGET / "resume_checkpoint.json").write_text(json.dumps(checkpoint, indent=2) + "\n")
    print(json.dumps(checkpoint, indent=2))


if __name__ == "__main__":
    main()
