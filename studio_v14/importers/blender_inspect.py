"""Run INSIDE Blender headless: blender -b --factory-startup -noaudio \
  --python blender_inspect.py -- <mode> <in> [out] [json_out]
Modes: inspect (import any supported format, report objects/meshes/verts/
armatures/actions/materials/images/bbox), convert (import then export by
out extension: .glb/.gltf/.fbx/.obj/.usd/.usdz/.blend), make_test_scene
(cube+sphere+armature-less, textured material, export by extension),
render_still (import, Workbench 160x160 still), combine (import two files
offset apart, export GLB), transform (import, uniform scale + rotate,
export), swap_material (import, replace all materials with named PBR
material using given texture image, export).
Prints one line: RESULT_JSON:{...}
"""
import json, math, os, sys
import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
mode, inp = argv[0], argv[1]
out = argv[2] if len(argv) > 2 else None
extra = argv[3] if len(argv) > 3 else None


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def import_file(path):
    ext = os.path.splitext(path)[1].lower()
    before = set(bpy.data.objects)
    if ext in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=path)
    elif ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=path)
    elif ext == ".obj":
        bpy.ops.wm.obj_import(filepath=path)
    elif ext in (".usd", ".usda", ".usdc", ".usdz"):
        bpy.ops.wm.usd_import(filepath=path)
    elif ext == ".blend":
        with bpy.data.libraries.load(path) as (src, dst):
            dst.objects = list(src.objects)
        for o in dst.objects:
            if o and o.name not in bpy.context.scene.collection.objects:
                try: bpy.context.scene.collection.objects.link(o)
                except Exception: pass
    elif ext in (".png", ".jpg", ".jpeg", ".hdr", ".exr"):
        img = bpy.data.images.load(path)
        return {"image": img.name, "size_px": list(img.size)}
    else:
        raise ValueError(f"unsupported extension {ext}")
    return {"new_objects": [o.name for o in bpy.data.objects if o not in before]}


def export_file(path):
    ext = os.path.splitext(path)[1].lower()
    if ext in (".glb", ".gltf"):
        bpy.ops.export_scene.gltf(filepath=path,
                                  export_format="GLB" if ext == ".glb" else "GLTF_SEPARATE")
    elif ext == ".fbx":
        bpy.ops.export_scene.fbx(filepath=path)
    elif ext == ".obj":
        bpy.ops.wm.obj_export(filepath=path)
    elif ext in (".usd", ".usda", ".usdc", ".usdz"):
        bpy.ops.wm.usd_export(filepath=path)
    elif ext == ".blend":
        bpy.ops.wm.save_as_mainfile(filepath=path)
    else:
        raise ValueError(f"unsupported export {ext}")


def report():
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    verts = sum(len(o.data.vertices) for o in meshes)
    polys = sum(len(o.data.polygons) for o in meshes)
    mins, maxs = [1e18] * 3, [-1e18] * 3
    for o in meshes:
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            for i in range(3):
                mins[i] = min(mins[i], w[i]); maxs[i] = max(maxs[i], w[i])
    return {
        "objects": len(bpy.data.objects),
        "object_names": [o.name for o in bpy.data.objects][:40],
        "meshes": len(meshes), "vertices": verts, "polygons": polys,
        "armatures": [o.name for o in bpy.data.objects if o.type == "ARMATURE"],
        "bones": {o.name: len(o.data.bones) for o in bpy.data.objects if o.type == "ARMATURE"},
        "actions": [a.name for a in bpy.data.actions],
        "materials": [m.name for m in bpy.data.materials],
        "images": [{"name": i.name, "size_px": list(i.size),
                    "filepath": i.filepath} for i in bpy.data.images],
        "bbox_world": [mins, maxs] if meshes else None,
        "bbox_size": [maxs[i] - mins[i] for i in range(3)] if meshes else None,
    }


result = {"mode": mode, "input": inp}
try:
    clear()
    if mode == "make_test_scene":
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0.5))
        cube = bpy.context.active_object; cube.name = "TestCube"
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.35, location=(1.2, 0, 0.35))
        sph = bpy.context.active_object; sph.name = "TestSphere"
        mat = bpy.data.materials.new("TestPBR"); mat.use_nodes = True
        bsdf = mat.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (0.7, 0.25, 0.1, 1)
        bsdf.inputs["Roughness"].default_value = 0.45
        if extra and os.path.isfile(extra):  # texture image path
            tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
            tex.image = bpy.data.images.load(extra)
            mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        cube.data.materials.append(mat); sph.data.materials.append(mat)
        # simple 2-bone armature + action so rig/animation round-trip is testable
        bpy.ops.object.armature_add(location=(0, 1.5, 0))
        arm = bpy.context.active_object; arm.name = "TestArmature"
        bpy.ops.object.mode_set(mode="EDIT")
        eb = arm.data.edit_bones
        b0 = eb[0]; b0.name = "root"; b0.head = (0, 1.5, 0); b0.tail = (0, 1.5, 0.6)
        b1 = eb.new("spine"); b1.head = (0, 1.5, 0.6); b1.tail = (0, 1.5, 1.2); b1.parent = b0
        bpy.ops.object.mode_set(mode="POSE")
        pb = arm.pose.bones["spine"]
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = (0, 0, 0); pb.keyframe_insert("rotation_euler", frame=1)
        pb.rotation_euler = (0.4, 0, 0); pb.keyframe_insert("rotation_euler", frame=12)
        if arm.animation_data and arm.animation_data.action:
            arm.animation_data.action.name = "TestWave"
        bpy.ops.object.mode_set(mode="OBJECT")
        export_file(out)
        result.update(report()); result["exported"] = out
        result["export_bytes"] = os.path.getsize(out)
    elif mode == "inspect":
        result.update(import_file(inp)); result.update(report())
    elif mode == "convert":
        result.update(import_file(inp)); export_file(out)
        result.update(report()); result["exported"] = out
        result["export_bytes"] = os.path.getsize(out)
    elif mode == "combine":
        import_file(inp)
        first = list(bpy.data.objects)
        import_file(out)  # second input passed in 'out' slot
        for o in bpy.data.objects:
            if o not in first and o.parent is None:
                o.location.x += 2.0
        export_file(extra)
        result.update(report()); result["exported"] = extra
        result["export_bytes"] = os.path.getsize(extra)
    elif mode == "transform":
        # extra = "scale,rotx_deg" ; out = export path
        import_file(inp)
        scale, rotx = [float(v) for v in extra.split(",")]
        for o in bpy.data.objects:
            if o.parent is None:
                o.scale = tuple(s * scale for s in o.scale)
                o.rotation_euler.x += math.radians(rotx)
        bpy.context.view_layer.update()
        export_file(out)
        result.update(report()); result["exported"] = out
        result["export_bytes"] = os.path.getsize(out)
    elif mode == "swap_material":
        # extra = texture image path; out = export path
        import_file(inp)
        mat = bpy.data.materials.new("SwappedSandPBR"); mat.use_nodes = True
        bsdf = mat.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Roughness"].default_value = 0.95
        tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(extra)
        mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        for o in bpy.data.objects:
            if o.type == "MESH":
                o.data.materials.clear(); o.data.materials.append(mat)
        export_file(out)
        result.update(report()); result["exported"] = out
        result["export_bytes"] = os.path.getsize(out)
    elif mode == "render_still":
        import_file(inp)
        rep = report(); result.update(rep)
        scene = bpy.context.scene
        # Workbench/EEVEE need libEGL (absent on this VM, verified); Cycles CPU
        # at 160px/4spp is the light still hook.
        scene.render.engine = "CYCLES"
        scene.cycles.samples = 4
        scene.cycles.device = "CPU"
        scene.cycles.use_denoising = False
        scene.render.resolution_x = scene.render.resolution_y = 160
        scene.render.filepath = out
        sun = bpy.data.lights.new("StillSun", "SUN"); sun.energy = 3
        so = bpy.data.objects.new("StillSun", sun)
        scene.collection.objects.link(so)
        bpy.ops.object.camera_add(location=(2.5, -2.5, 1.8))
        cam = bpy.context.active_object
        cam.rotation_euler = (math.radians(65), 0, math.radians(45))
        scene.camera = cam
        bpy.ops.render.render(write_still=True)
        result["still"] = out; result["still_bytes"] = os.path.getsize(out)
    elif mode == "retarget":
        # inp=source GLB (clip donor), out=target GLB, extra=export GLB
        import_file(inp)
        src_arms = [o for o in bpy.data.objects if o.type == "ARMATURE"]
        src_actions = list(bpy.data.actions)
        before = set(bpy.data.objects)
        import_file(out)
        dst_arms = [o for o in bpy.data.objects
                    if o.type == "ARMATURE" and o not in before]
        result["src_armatures"] = {o.name: [b.name for b in o.data.bones]
                                   for o in src_arms}
        result["dst_armatures"] = {o.name: [b.name for b in o.data.bones]
                                   for o in dst_arms}
        result["src_actions"] = [a.name for a in src_actions]
        walk = next((a for a in src_actions if "walk" in a.name.lower()), None)
        if src_arms and dst_arms and walk:
            dst = dst_arms[0]
            if not dst.animation_data:
                dst.animation_data_create()
            dst.animation_data.action = walk
            if len(walk.slots):
                dst.animation_data.action_slot = walk.slots[0]
            result["dst_armature_name"] = dst.name
            result["walk_frame_range"] = list(walk.frame_range)
            # measure pose-bone head movement frame 1 vs mid-clip
            def heads(frame):
                bpy.context.scene.frame_set(frame)
                bpy.context.view_layer.update()
                return {pb.name: list(dst.matrix_world @ pb.head)
                        for pb in dst.pose.bones}
            h1 = heads(1); h2 = heads(15)
            moved = {k: round(sum((h2[k][i] - h1[k][i]) ** 2
                                   for i in range(3)) ** 0.5, 4)
                     for k in h1}
            result["assigned_action"] = walk.name
            result["bone_head_movement_m_f1_to_f15"] = moved
            result["bones_moved_over_1cm"] = sum(v > 0.01 for v in moved.values())
            # remove donor objects, export target only
            for o in list(bpy.data.objects):
                if o in before:
                    bpy.data.objects.remove(o, do_unlink=True)
            export_file(extra)
            result["exported"] = extra
            result["export_bytes"] = os.path.getsize(extra)
        result.update(report())
    elif mode == "make_images":
        # inp=out dir; create tiny HDR + EXR via Blender image save
        os.makedirs(inp, exist_ok=True)
        for name, fmt in (("test_env.hdr", "HDR"), ("test_env.exr", "OPEN_EXR")):
            img = bpy.data.images.new(name, 16, 8, float_buffer=True)
            img.pixels = [0.8, 0.6, 0.3, 1.0] * (16 * 8)
            img.filepath_raw = os.path.join(inp, name)
            img.file_format = fmt
            img.save()
            result[name] = os.path.getsize(img.filepath_raw)
    else:
        raise ValueError(f"unknown mode {mode}")
    result["ok"] = True
except Exception as exc:  # honest failure record
    import traceback
    result["ok"] = False; result["error"] = f"{type(exc).__name__}: {exc}"
    result["traceback_tail"] = traceback.format_exc()[-800:]
print("RESULT_JSON:" + json.dumps(result))
