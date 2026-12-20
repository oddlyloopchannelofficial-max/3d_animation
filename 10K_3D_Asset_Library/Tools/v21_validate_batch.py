#!/usr/bin/env python3
"""Validate one shard of V21 Batch 002 in Blender and render previews."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import pathlib
import sys

import bpy
import numpy as np
from mathutils import Vector


ROOT = pathlib.Path("repo-v21/10K_3D_Asset_Library").resolve()
RECORDS = pathlib.Path("v21-research/batch_002_records").resolve()
REPORTS = ROOT / "Validation_Reports" / "Batch_002"
PREVIEWS = ROOT / "Previews" / "Batch_002"
REPORTS.mkdir(parents=True, exist_ok=True)
PREVIEWS.mkdir(parents=True, exist_ok=True)


def geometry_fingerprint(meshes: list[bpy.types.Object]) -> str:
    points = []
    for obj in meshes:
        points.extend(tuple(obj.matrix_world @ vertex.co) for vertex in obj.data.vertices)
    array = np.asarray(points, dtype=np.float64)
    low = array.min(axis=0)
    high = array.max(axis=0)
    largest = float(max(high - low))
    if not np.isfinite(array).all() or largest <= 1e-8:
        raise ValueError("Degenerate or non-finite geometry")
    normalized = np.round((array - low) / largest, 5)
    order = np.lexsort((normalized[:, 2], normalized[:, 1], normalized[:, 0]))
    return hashlib.sha256(normalized[order].astype("<f4").tobytes()).hexdigest()


def render_preview(meshes: list[bpy.types.Object], low: Vector, high: Vector, destination: pathlib.Path) -> None:
    scene = bpy.context.scene
    center = (low + high) / 2
    size = max(high - low)
    camera_data = bpy.data.cameras.new("V21Camera")
    camera = bpy.data.objects.new("V21Camera", camera_data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera.location = center + Vector((1.8, -2.8, 1.35)) * size
    camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera_data.type = "ORTHO"
    camera_data.ortho_scale = size * 1.42
    world = bpy.data.worlds.new("V21World")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.42, 0.47, 0.54, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.7
    scene.world = world
    for index, (offset, energy) in enumerate((((2, -3, 4), 350), ((-3, -1, 2), 180), ((1, 3, 3), 240))):
        light_data = bpy.data.lights.new(f"V21Light{index}", "AREA")
        light = bpy.data.objects.new(light_data.name, light_data)
        scene.collection.objects.link(light)
        light.location = center + Vector(offset) * size
        light.rotation_euler = (center - light.location).to_track_quat("-Z", "Y").to_euler()
        light_data.energy = energy * size * size
        light_data.shape = "DISK"
        light_data.size = size * 2
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.render.resolution_x = 224
    scene.render.resolution_y = 224
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.render.filepath = str(destination)
    bpy.ops.render.render(write_still=True)


def validate(record_path: pathlib.Path) -> None:
    record = json.loads(record_path.read_text())
    report_path = REPORTS / (record["asset_id"] + ".json")
    preview_path = PREVIEWS / (record["asset_id"] + ".png")
    if report_path.exists() and preview_path.exists():
        prior = json.loads(report_path.read_text())
        if prior.get("geometry_status") == "TECHNICAL_PASS" and prior.get("preview_status") == "RENDERED":
            print("SKIPPED", record["asset_id"], flush=True)
            return
    source = ROOT / record["repository_path"]
    report = {
        "asset_id": record["asset_id"],
        "source_path": record["repository_path"],
        "file_readable": False,
        "checksum_pass": False,
        "blender_import": False,
        "geometry_status": "REWORK_REQUIRED",
        "texture_status": "REWORK_REQUIRED",
        "scale_status": "REVIEW_REQUIRED",
        "orientation_status": "REVIEW_REQUIRED",
        "preview_status": "NOT_RENDERED",
        "production_approval_status": "NOT_APPROVED",
        "muse_compatibility_status": "MUSE_TEST_PENDING",
    }
    try:
        payload = source.read_bytes()
        report["file_readable"] = True
        actual_sha = hashlib.sha256(payload).hexdigest()
        report["actual_sha256"] = actual_sha
        report["checksum_pass"] = actual_sha == record["sha256"]
        if not report["checksum_pass"]:
            raise ValueError("SHA-256 mismatch")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(source))
        meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
        if not meshes:
            raise ValueError("No mesh objects after import")
        report["blender_import"] = True
        vertices = triangles = uv_meshes = 0
        points = []
        for obj in meshes:
            obj.data.calc_loop_triangles()
            vertices += len(obj.data.vertices)
            triangles += len(obj.data.loop_triangles)
            uv_meshes += int(bool(obj.data.uv_layers))
            points.extend(tuple(obj.matrix_world @ vertex.co) for vertex in obj.data.vertices)
        array = np.asarray(points, dtype=np.float64)
        low_array = array.min(axis=0)
        high_array = array.max(axis=0)
        dimensions = high_array - low_array
        materials = {material.name for obj in meshes for material in obj.data.materials if material}
        images = []
        for image in bpy.data.images:
            if image.name in {"Render Result", "Viewer Node"}:
                continue
            decoded = image.size[0] > 0 and image.size[1] > 0 and len(image.pixels) > 0
            if decoded:
                _ = image.pixels[0]
            images.append({"name": image.name, "size": list(image.size), "decoded": decoded})
        arms = [obj for obj in bpy.context.scene.objects if obj.type == "ARMATURE"]
        actions = [action.name for action in bpy.data.actions]
        report.update(
            mesh_count=len(meshes),
            vertices=vertices,
            triangles=triangles,
            materials=len(materials),
            uv_meshes=uv_meshes,
            textures=images,
            bounds_m=[low_array.tolist(), high_array.tolist()],
            dimensions_m=dimensions.tolist(),
            geometry_fingerprint=geometry_fingerprint(meshes),
            armatures=len(arms),
            animation_clips=actions,
            geometry_status="TECHNICAL_PASS",
            texture_status="PASS" if images and all(item["decoded"] for item in images) else "REVIEW_REQUIRED",
        )
        render_preview(meshes, Vector(low_array), Vector(high_array), preview_path)
        report["preview_status"] = "RENDERED"
        report["preview_path"] = str(preview_path.relative_to(ROOT))
    except Exception as exc:
        report["error"] = str(exc)
    report_path.write_text(json.dumps(report, indent=2) + "\n")
    print("VALIDATED", record["asset_id"], report["geometry_status"], report["preview_status"], flush=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--shard", type=int, required=True)
    parser.add_argument("--shards", type=int, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    files = sorted(RECORDS.glob("*.json"))
    for index, path in enumerate(files):
        if index % args.shards == args.shard:
            validate(path)


if __name__ == "__main__":
    main()
