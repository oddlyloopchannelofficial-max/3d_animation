"""Bake MPFB human materials into glTF-compatible PBR textures and export GLB.

Fixes the pink-legs / white-hair rasterizer defect, whose root causes were:
1. MASK modifiers ("Hide helpers", "Delete.<clothes>") not applied on glTF
   export -> helper skirt/tights geometry rendered as a pink dress.
2. MPFB node graphs (MixRGB diffuseIntensity / AO multiply, Alpha linked
   from diffuse texture) export as alphaMode=BLEND for every material; the
   rasterizer ignored texture alpha -> hair cards rendered as white slabs.
3. Floor/wall/lights exported into the character GLB.

Pipeline: apply MASK+SUBSURF modifiers, bake diffuse*tint*AO into a new
1024px albedo image per material (alpha preserved only for hair/brows/
lashes), rebuild each material as clean Principled + baked texture, export
GLB with embedded textures and animation.

Usage:
  blender -b --python bake_export_human.py -- <in.blend> <out.glb> [action_from.blend]
"""
import bpy, os, sys
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, OUT = argv[0], argv[1]
ACTION_SRC = argv[2] if len(argv) > 2 else None
ALPHA_MATS = ("short01", "bob02", "eyebrow", "eyelashes")  # keep texture alpha (MASK)
TEX_SIZE = 1024

bpy.ops.wm.open_mainfile(filepath=os.path.expanduser(SRC))

# --- optional: borrow walk action (same MPFB rig) for variants without one
if ACTION_SRC and not bpy.data.actions:
    with bpy.data.libraries.load(os.path.expanduser(ACTION_SRC)) as (src, dst):
        dst.actions = list(src.actions)
    rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    rig.animation_data_create()
    rig.animation_data.action = bpy.data.actions[0]
    print("borrowed action", bpy.data.actions[0].name)

# --- remove non-character objects
for o in list(bpy.data.objects):
    if o.type in ("LIGHT", "CAMERA") or o.name.startswith(("Plane", "Floor", "Wall")):
        bpy.data.objects.remove(o, do_unlink=True)

# --- bake MASK+SUBSURF via evaluated depsgraph (shape keys block modifier_apply;
#     armature temporarily disabled so rest pose + vertex groups are preserved)
for o in list(bpy.data.objects):
    if o.type != "MESH":
        continue
    arm = [m for m in o.modifiers if m.type == "ARMATURE"]
    others = [m for m in o.modifiers if m.type != "ARMATURE"]
    if not others:
        continue
    for m in arm:
        m.show_viewport = False
    dg = bpy.context.evaluated_depsgraph_get()
    ev = o.evaluated_get(dg)
    new_mesh = bpy.data.meshes.new_from_object(ev, depsgraph=dg)
    old_mesh = o.data
    o.data = new_mesh
    for m in others:
        o.modifiers.remove(m)
    for m in arm:
        m.show_viewport = True
    print("evaluated-baked", o.name, len(old_mesh.vertices), "->", len(new_mesh.vertices),
          "vgroups", len(o.vertex_groups))


def img_pixels(img, size=TEX_SIZE):
    """Return float32 RGBA array (size,size,4) resampled from a Blender image."""
    w, h = img.size
    px = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(px)
    arr = px.reshape(h, w, 4)
    # nearest-neighbour resample (textures are photographic; 1024 is enough)
    yi = (np.arange(size) * h / size).astype(int)
    xi = (np.arange(size) * w / size).astype(int)
    return arr[np.ix_(yi, xi)]


def find_tex(node, seen=None):
    """Collect (diffuse_image, tint_rgb, ao_image) from a Principled base-color chain."""
    seen = seen or set()
    if node is None or node.name in seen:
        return None, None, None
    seen.add(node.name)
    if node.type == "TEX_IMAGE":
        return node.image, None, None
    diffuse = tint = ao = None
    for inp in node.inputs:
        for link in inp.links:
            d, t, a = find_tex(link.from_node, seen)
            diffuse = diffuse or d
            ao = ao or a
            if t is not None:
                tint = t
    if node.type == "MIX_RGB":
        # Color1 default = tint when Color2 is the texture (MPFB diffuseIntensity);
        # MULTIPLY node (aoMix): one input is diffuse chain, other is AO texture.
        c1 = node.inputs["Color1"]
        if node.blend_type == "MULTIPLY":
            for inp in (node.inputs["Color1"], node.inputs["Color2"]):
                for link in inp.links:
                    src = link.from_node
                    if src.type == "TEX_IMAGE" and src.image and "ao" in src.image.name.lower():
                        ao = src.image
        elif not c1.links:
            tint = tuple(c1.default_value[:3])
    return diffuse, tint, ao


for mat in list(bpy.data.materials):
    if not mat.node_tree or not mat.name.startswith("Human"):
        continue
    princ = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if princ is None:
        continue
    bc = princ.inputs["Base Color"]
    diffuse = tint = ao = None
    if bc.links:
        diffuse, tint, ao = find_tex(bc.links[0].from_node)
    roughness = princ.inputs["Roughness"].default_value
    keep_alpha = any(k in mat.name for k in ALPHA_MATS)

    baked = None
    if diffuse is not None:
        arr = img_pixels(diffuse)
        if tint is not None:
            arr[:, :, :3] *= np.array(tint, np.float32)
        if ao is not None:
            arr[:, :, :3] *= img_pixels(ao)[:, :, :3]
        if any(k in mat.name for k in ("short01", "bob02")):
            arr[:, :, :3] *= 0.30  # hair cards blow out under rasterizer env light
        if not keep_alpha:
            arr[:, :, 3] = 1.0
        baked = bpy.data.images.new(mat.name + "_baked", TEX_SIZE, TEX_SIZE, alpha=True)
        baked.pixels.foreach_set(np.clip(arr, 0, 1).reshape(-1))
        baked.pack()
        print(f"baked {mat.name}: diffuse={diffuse.name} tint={tint} ao={ao.name if ao else None} alpha={keep_alpha}")

    # rebuild clean Principled material
    mat.node_tree.nodes.clear()
    out_n = mat.node_tree.nodes.new("ShaderNodeOutputMaterial")
    bsdf = mat.node_tree.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = 0.0
    if baked is not None:
        tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
        tex.image = baked
        mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        if keep_alpha:
            mat.node_tree.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    else:
        bsdf.inputs["Base Color"].default_value = bc.default_value
    mat.node_tree.links.new(bsdf.outputs["BSDF"], out_n.inputs["Surface"])
    # glTF alpha mode: MASK for hair/brows/lashes, OPAQUE otherwise
    for attr, val in (("alpha_threshold", 0.8 if keep_alpha else 0.0),
                      ("blend_method", "CLIP" if keep_alpha else "OPAQUE")):
        if hasattr(mat, attr):
            try:
                setattr(mat, attr, val)
            except Exception:
                pass

os.makedirs(os.path.dirname(os.path.expanduser(OUT)), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=os.path.expanduser(OUT), export_format="GLB",
                          export_animations=True, export_apply=False, export_yup=True)
print("exported", OUT, os.path.getsize(os.path.expanduser(OUT)))

# --- post-process GLB: Blender 5.2 exporter emits BLEND for alpha-linked
#     materials; hair/brows/lashes must be MASK for alpha-test rendering.
import json, struct
p = os.path.expanduser(OUT)
data = open(p, "rb").read()
magic, ver, length = struct.unpack("<III", data[:12])
clen, ctype = struct.unpack("<II", data[12:20])
gltf = json.loads(data[20:20 + clen])
for m in gltf.get("materials", []):
    if any(k in m.get("name", "") for k in ALPHA_MATS):
        m["alphaMode"] = "MASK"
        m["alphaCutoff"] = 0.8
js = json.dumps(gltf, separators=(",", ":")).encode()
js += b" " * ((4 - len(js) % 4) % 4)
rest = data[20 + clen:]
out = struct.pack("<III", magic, ver, 12 + 8 + len(js) + len(rest))
out += struct.pack("<II", len(js), ctype) + js + rest
open(p, "wb").write(out)
print("alphaMode MASK applied, final size", len(out))
