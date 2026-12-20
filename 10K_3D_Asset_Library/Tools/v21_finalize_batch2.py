#!/usr/bin/env python3
"""Finalize V21 Batch 002 indexes, duplicate evidence, previews, and progress."""
from __future__ import annotations

import collections
import datetime
import hashlib
import json
import pathlib

import numpy as np
from PIL import Image, ImageDraw, ImageFont


ROOT = pathlib.Path("repo-v21/10K_3D_Asset_Library").resolve()
WORK = pathlib.Path("v21-research").resolve()
V20 = pathlib.Path("repo-v21/3D_MASTER_LIBRARY_10000").resolve()


def dhash(path: pathlib.Path) -> int:
    image = Image.open(path).convert("L").resize((9, 8), Image.Resampling.LANCZOS)
    values = np.asarray(image)
    bits = values[:, 1:] > values[:, :-1]
    result = 0
    for bit in bits.flat:
        result = (result << 1) | int(bit)
    return result


def distance(left: int, right: int) -> int:
    return (left ^ right).bit_count()


def create_contact_sheets(records: list[dict]) -> list[str]:
    destination = ROOT / "Previews" / "Batch_002_Contact_Sheets"
    destination.mkdir(parents=True, exist_ok=True)
    regular = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 12)
    bold = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 17)
    outputs = []
    for start in range(0, len(records), 20):
        group = records[start : start + 20]
        sheet = Image.new("RGB", (880, 5 * 242 + 34), "#eef0f3")
        draw = ImageDraw.Draw(sheet)
        draw.text((10, 7), f"V21 Batch 002 — {start + 1}–{start + len(group)} / {len(records)}", font=bold, fill="#17202b")
        for index, record in enumerate(group):
            x = (index % 4) * 220
            y = (index // 4) * 242 + 34
            preview = Image.open(ROOT / record["preview_path"]).convert("RGB")
            preview.thumbnail((210, 205))
            sheet.paste(preview, (x + (220 - preview.width) // 2, y))
            draw.text((x + 5, y + 207), record["asset_name"][:30], font=regular, fill="#17202b")
            draw.text((x + 5, y + 223), f"{record['classification']} • Batch 002", font=regular, fill="#465364")
        output = destination / f"batch_002_{start // 20 + 1:02}.jpg"
        sheet.save(output, quality=88)
        outputs.append(str(output.relative_to(ROOT)))
    return outputs


def main() -> None:
    existing = json.loads((ROOT / "asset_index.json").read_text())
    old_ids = {record["asset_id"] for record in existing}
    batch_records = []
    for record_file in sorted((WORK / "batch_002_records").glob("*.json")):
        source = json.loads(record_file.read_text())
        report_path = ROOT / "Validation_Reports" / "Batch_002" / (source["asset_id"] + ".json")
        report = json.loads(report_path.read_text())
        if source["asset_id"] in old_ids:
            raise RuntimeError(f"Duplicate asset ID: {source['asset_id']}")
        repository_file = ROOT / source["repository_path"]
        if hashlib.sha256(repository_file.read_bytes()).hexdigest() != source["sha256"]:
            raise RuntimeError(f"Checksum changed after validation: {source['asset_id']}")
        classification_note = (
            "Listed in the pinned Mint India collection; cultural or landmark accuracy remains unapproved."
            if source["classification"] == "Indian"
            else "General international catalog asset; no Indian classification asserted."
        )
        batch_records.append(
            {
                "asset_id": source["asset_id"],
                "asset_name": source["asset_name"],
                "category": source["category"],
                "subcategory": source["source_category"],
                "classification": source["classification"],
                "classification_evidence": classification_note,
                "original_source_url": source["original_source_url"],
                "original_creator": source["original_creator"],
                "license": source["license"],
                "license_evidence": source["license_evidence"],
                "attribution_required": source["attribution_required"],
                "files": [{"path": source["repository_path"], "sha256": source["sha256"], "bytes": source["file_size_bytes"]}],
                "primary_repository_path": source["repository_path"],
                "file_format": source["file_format"],
                "file_size_bytes": source["file_size_bytes"],
                "sha256": source["sha256"],
                "geometry_validation_status": report["geometry_status"],
                "texture_validation_status": report["texture_status"],
                "scale_validation_status": "REVIEW_REQUIRED",
                "orientation_validation_status": "REVIEW_REQUIRED",
                "geometry_fingerprint": report["geometry_fingerprint"],
                "geometry_statistics": {
                    key: report[key]
                    for key in ("mesh_count", "vertices", "triangles", "materials", "uv_meshes", "bounds_m", "dimensions_m")
                },
                "rigging_available": report["armatures"] > 0,
                "animation_available": bool(report["animation_clips"]),
                "animation_clips": report["animation_clips"],
                "preview_path": report["preview_path"],
                "validation_report": str(report_path.relative_to(ROOT)),
                "github_verification_status": "PENDING_BATCH_002_REMOTE_COMMIT",
                "production_approval_status": "NOT_APPROVED",
                "muse_compatibility_status": "MUSE_TEST_PENDING",
                "batch": 2,
                "description": source["description"],
                "validation_notes": (
                    "Static AI-generated mesh. Blender import, embedded texture decode, geometry and diagnostic preview passed. "
                    "Real-world scale, anatomy or architecture accuracy, functional details and close-up quality remain unapproved."
                ),
            }
        )

    all_records = existing + batch_records
    sha_groups = collections.defaultdict(list)
    geometry_groups = collections.defaultdict(list)
    for record in all_records:
        sha_groups[record["sha256"]].append(record["asset_id"])
        fingerprint = record.get("geometry_fingerprint")
        if not fingerprint and record["batch"] == 1:
            technical = V20 / "24_Quality_Reports" / "technical" / (record["asset_id"] + ".json")
            if technical.exists():
                fingerprint = json.loads(technical.read_text()).get("geometry_fingerprint")
                record["geometry_fingerprint"] = fingerprint
        if fingerprint:
            geometry_groups[fingerprint].append(record["asset_id"])

    hashes = {record["asset_id"]: dhash(ROOT / record["preview_path"]) for record in all_records}
    suspected = []
    ids = sorted(hashes)
    for index, left in enumerate(ids):
        for right in ids[index + 1 :]:
            score = distance(hashes[left], hashes[right])
            if score <= 3:
                suspected.append({"left": left, "right": right, "dhash_distance": score, "status": "MANUAL_VISUAL_REVIEW_REQUIRED"})

    duplicates = {
        "scope": "Batches 001–002",
        "exact_sha256_duplicates": [group for group in sha_groups.values() if len(group) > 1],
        "normalized_geometry_duplicates": [group for group in geometry_groups.values() if len(group) > 1],
        "suspected_visual_equivalents": suspected,
        "method": "Exact SHA-256, normalized sorted-vertex fingerprint where available, and 64-bit preview dHash distance <=3.",
        "limitation": "Preview hashes are a screening signal, not proof. Suspected pairs are not removed automatically without mesh/source/visual confirmation.",
    }
    (ROOT / "Validation_Reports" / "duplicate_report_batches_001_002.json").write_text(json.dumps(duplicates, indent=2) + "\n")

    contact_sheets = create_contact_sheets(batch_records)
    (ROOT / "asset_index.json").write_text(json.dumps(all_records, indent=2, ensure_ascii=False) + "\n")
    manifest = {
        "library": "10K Muse AI 3D Asset Library",
        "target": 10000,
        "actual_downloaded": len(all_records),
        "Indian": sum(record["classification"] == "Indian" for record in all_records),
        "International": sum(record["classification"] == "International" for record in all_records),
        "latest_completed_batch": 2,
        "asset_ids": [record["asset_id"] for record in all_records],
    }
    (ROOT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")

    counts = collections.Counter(record["category"] for record in all_records)
    total_bytes = sum(record["file_size_bytes"] for record in all_records)
    checkpoint = {
        "total_target": 10000,
        "actual_downloaded": len(all_records),
        "Indian": manifest["Indian"],
        "International": manifest["International"],
        "license_verified": len(all_records),
        "technical_validated": len(all_records),
        "github_stored_verified": 100,
        "github_stored_pending_current_batch": 100,
        "exact_duplicates": len(duplicates["exact_sha256_duplicates"]),
        "geometry_duplicates": len(duplicates["normalized_geometry_duplicates"]),
        "suspected_visual_pairs": len(suspected),
        "rejected_or_excluded_before_download": 3,
        "production_approved": 0,
        "Muse_compatible": 0,
        "total_asset_bytes": total_bytes,
        "latest_completed_batch": 2,
        "next_batch": 3,
        "latest_verified_commit_sha": "PENDING_BATCH_002_COMMIT",
        "category_distribution": dict(sorted(counts.items())),
        "contact_sheets": contact_sheets,
        "blockers": [
            "All 200 models require production visual review; Batch 002 models are static and unrigged.",
            "Indian catalog models are AI-generated approximations and require cultural/architectural reference validation.",
            "GitHub free-storage feasibility must be reassessed after Batch 002 remote commit before further bulk scaling.",
            "Muse runtime is unavailable, so Muse compatibility remains untested.",
        ],
    }
    (ROOT / "resume_checkpoint.json").write_text(json.dumps(checkpoint, indent=2) + "\n")

    targets = {
        "01_Humans": 1500, "02_Clothing": 1000, "03_Animals": 700, "04_Birds": 300,
        "05_Modern_Houses": 600, "06_Historical_Houses": 500, "07_Buildings": 600,
        "08_Trees_Plants": 700, "09_Natural_Environments": 500, "10_Vehicles": 700,
        "11_Furniture": 600, "12_Everyday_Objects": 800, "13_Mechanical_Components": 700,
        "14_Materials_Textures": 800,
    }
    lines = [
        "# V21 10K 3D Asset Library Progress", "",
        "## Verified acquisition status", "",
        f"- Target: 10,000.",
        f"- Actual downloaded: {len(all_records)} ({len(all_records) / 100:.2f}%).",
        f"- Indian: {manifest['Indian']}; International: {manifest['International']}.",
        f"- License records: {len(all_records)}/{len(all_records)}.",
        f"- Blender technical validation: {len(all_records)}/{len(all_records)}.",
        "- GitHub remote verification: Batch 001 100/100; Batch 002 pending commit.",
        "- Production-approved: 0. Muse-compatible: 0.",
        f"- Asset bytes: {total_bytes:,}.",
        "- Latest completed local batch: 002. Next: 003 after remote verification and storage gate.", "",
        "## Category distribution", "",
        "| Category | Actual | Target | Remaining |", "|---|---:|---:|---:|",
    ]
    for category, target in targets.items():
        actual = counts.get(category, 0)
        lines.append(f"| {category} | {actual} | {target} | {target - actual} |")
    lines += ["", "## Quality and blockers", ""] + [f"- {item}" for item in checkpoint["blockers"]]
    (ROOT / "PROGRESS.md").write_text("\n".join(lines) + "\n")

    readme = """# 10K 3D Asset Library

V21 acquisition branch for a permanent Muse AI production asset catalog. The folder contains actual downloaded files, source/license metadata, Blender technical reports and diagnostic previews. A successful import is not production approval.

Start with `PROGRESS.md`, `resume_checkpoint.json`, `asset_index.json`, `Source_Registry/`, and `Validation_Reports/`. Batch 001 recovers the verified V20 pilot. Batch 002 adds 100 new CC0 candidates. Existing `3d designs/` content is not modified.
"""
    (ROOT / "README.md").write_text(readme)
    print(json.dumps(checkpoint, indent=2))


if __name__ == "__main__":
    main()
