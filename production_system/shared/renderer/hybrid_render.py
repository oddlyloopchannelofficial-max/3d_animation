"""Upgraded rasterizer prototype: yesterday's ModernGL engine + professional GLB assets.

Reuses projects/004 engine.py Renderer (GGX, shadow PCF, bloom, ACES, supersample)
and adds a glTF loader (geometry, node transforms, PBR factors, base-color textures).
"""
import io, os, sys, time, math
import numpy as np
from PIL import Image
from pygltflib import GLTF2

SRC004 = os.path.expanduser("~/workspace/3d_animation/projects/004_abs_braking_realistic_cinematic_50s/src")
sys.path.insert(0, SRC004)
from engine2 import Renderer, Material, Item, Environment  # noqa
from geometry import Mesh, mat_translate, mat_rot_y, mat_scale  # noqa

COMP = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NCOMP = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def accessor_data(g, idx):
    acc = g.accessors[idx]
    bv = g.bufferViews[acc.bufferView]
    buf = g.binary_blob()
    dtype = COMP[acc.componentType]
    n = NCOMP[acc.type]
    start = (bv.byteOffset or 0) + (acc.byteOffset or 0)
    stride = bv.byteStride
    if stride and stride != np.dtype(dtype).itemsize * n:
        raw = np.frombuffer(buf, dtype=np.uint8, count=acc.count * stride, offset=start)
        raw = raw.reshape(acc.count, stride)[:, : np.dtype(dtype).itemsize * n]
        return np.ascontiguousarray(raw).view(dtype).reshape(acc.count, n)
    return np.frombuffer(buf, dtype=dtype, count=acc.count * n, offset=start).reshape(acc.count, n)


def node_matrix(node):
    if node.matrix:
        return np.array(node.matrix, dtype=np.float64).reshape(4, 4).T
    t = node.translation or [0, 0, 0]
    r = node.rotation or [0, 0, 0, 1]
    s = node.scale or [1, 1, 1]
    x, y, z, w = r
    R = np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    M = np.eye(4)
    M[:3, :3] = R @ np.diag(s)
    M[:3, 3] = t
    return M


def load_glb(path):
    """Return list of (Mesh, Material, matrix) in glTF coords (Y-up, -Z forward)."""
    g = GLTF2().load(path)
    buf = g.binary_blob()
    tex_cache = {}

    def texture_array(tex_idx):
        if tex_idx in tex_cache:
            return tex_cache[tex_idx]
        img = g.images[g.textures[tex_idx].source]
        bv = g.bufferViews[img.bufferView]
        data = buf[(bv.byteOffset or 0):(bv.byteOffset or 0) + bv.byteLength]
        arr = np.asarray(Image.open(io.BytesIO(data)).convert("RGBA"))
        tex_cache[tex_idx] = (f"glb_{os.path.basename(path)}_{tex_idx}", arr)
        return tex_cache[tex_idx]

    items = []

    def walk(node_idx, parent):
        node = g.nodes[node_idx]
        M = parent @ node_matrix(node)
        if node.mesh is not None:
            for prim in g.meshes[node.mesh].primitives:
                pos = accessor_data(g, prim.attributes.POSITION).astype(np.float32)
                norm = (accessor_data(g, prim.attributes.NORMAL).astype(np.float32)
                        if prim.attributes.NORMAL is not None else np.tile([0, 1, 0], (len(pos), 1)).astype(np.float32))
                uv = (accessor_data(g, prim.attributes.TEXCOORD_0).astype(np.float32)
                      if prim.attributes.TEXCOORD_0 is not None else np.zeros((len(pos), 2), np.float32))
                idx = (accessor_data(g, prim.indices).reshape(-1).astype(np.uint32)
                       if prim.indices is not None else np.arange(len(pos), dtype=np.uint32))
                mat = Material()
                if prim.material is not None:
                    gm = g.materials[prim.material]
                    p = gm.pbrMetallicRoughness
                    if p:
                        bc = p.baseColorFactor or [1, 1, 1, 1]
                        mat.color = tuple(bc[:3])  # glTF factors are linear
                        mat.alpha = bc[3]
                        mat.metalness = p.metallicFactor if p.metallicFactor is not None else 1.0
                        mat.roughness = p.roughnessFactor if p.roughnessFactor is not None else 1.0
                        if p.baseColorTexture is not None:
                            mat.texture = texture_array(p.baseColorTexture.index)
                    if gm.emissiveFactor and max(gm.emissiveFactor) > 0:
                        mat.emissive = tuple(gm.emissiveFactor)
                        mat.emissive_strength = 1.0
                    if gm.alphaMode == "BLEND":
                        mat.alpha = min(mat.alpha, 0.45)
                    elif gm.alphaMode == "MASK":
                        mat.alpha_test = gm.alphaCutoff if gm.alphaCutoff is not None else 0.5
                        mat.alpha = 1.0
                    # car paint clearcoat heuristic
                    if gm.name and "Paint" in gm.name:
                        mat.clearcoat = 1.0
                        mat.roughness = min(mat.roughness, 0.32)
                items.append((Mesh(pos, norm, uv, idx, name=node.name or "glb"), mat, M))
        for c in node.children or []:
            walk(c, M)

    scene = g.scenes[g.scene or 0]
    for n in scene.nodes:
        walk(n, np.eye(4))
    return items


def ground_item(size=60.0):
    p = np.array([[-size, 0, -size], [size, 0, -size], [size, 0, size], [-size, 0, size]], np.float32)
    n = np.tile([0, 1, 0], (4, 1)).astype(np.float32)
    uv = np.array([[0, 0], [1, 0], [1, 1], [0, 1]], np.float32)
    idx = np.array([0, 2, 1, 0, 3, 2], np.uint32)
    tex = np.asarray(Image.open(os.path.expanduser(
        "~/workspace/tools/assets-test/asphalt_03_Diffuse_2k.jpg")).convert("RGB"))
    mat = Material(color=(0.55, 0.55, 0.55), roughness=0.94, texture=("asphalt", tex),
                   tex_repeat=(28.0, 28.0))
    return Item(Mesh(p, n, uv, idx, "ground"), mat, np.eye(4), cast_shadow=False)


def build_items(glb_path, rot_y=0.0, scale=1.0, y_off=0.0):
    root = mat_translate(0, y_off, 0) @ mat_rot_y(rot_y) @ mat_scale(scale)
    return [Item(mesh, mat, root @ M) for mesh, mat, M in load_glb(glb_path)]


def render_still(glb, out, cam, target, fov=42, rot_y=0.0, scale=1.0, w=1080, h=1920, ss=1.25):
    items = build_items(glb, rot_y=rot_y, scale=scale) + [ground_item()]
    tris = sum(it.mesh.tri_count for it in items)
    r = Renderer(w, h, supersample=ss)
    env = Environment()
    env.shadow_radius = 7.0
    t0 = time.time()
    img = r.render(items, [], cam, target, fov, env, 0.0, shadow_center=(0, 0.4, 0))
    t1 = time.time()
    # second frame = steady-state cost (VAO/texture upload excluded)
    img = r.render(items, [], cam, target, fov, env, 0.0, shadow_center=(0, 0.4, 0))
    t2 = time.time()
    Image.fromarray(img).save(out)
    print(f"{out}: tris={tris} first={t1-t0:.2f}s steady={t2-t1:.2f}s")
    return t2 - t1


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    sedan = os.path.expanduser("~/workspace/tools/assets-test/models/executive-sedan.glb")
    dog = os.path.expanduser("~/workspace/3d_animation/production_system_v6/animals/assets/afk_dog.glb")
    # sedan: 5.0m long (z), 1.5m tall; front 3/4 low camera like validation_01
    render_still(sedan, f"{here}/hybrid_sedan_1080x1920.png",
                 cam=(4.6, 1.35, -5.2), target=(0, 0.55, 0.2), fov=40, rot_y=0.35)
    render_still(dog, f"{here}/hybrid_dog_1080x1920.png",
                 cam=(1.5, 0.75, -1.9), target=(0, 0.42, 0), fov=40, rot_y=0.5)


def materials_from_glb(path):
    """Material list indexed by glTF material index."""
    g = GLTF2().load(path)
    buf = g.binary_blob()
    out = []
    for gm in g.materials:
        mat = Material()
        p = gm.pbrMetallicRoughness
        if p:
            bc = p.baseColorFactor or [1, 1, 1, 1]
            mat.color = tuple(bc[:3]); mat.alpha = bc[3]
            mat.metalness = p.metallicFactor or 0.0
            mat.roughness = p.roughnessFactor if p.roughnessFactor is not None else 0.8
            if p.baseColorTexture is not None:
                img = g.images[g.textures[p.baseColorTexture.index].source]
                bv = g.bufferViews[img.bufferView]
                data = buf[(bv.byteOffset or 0):(bv.byteOffset or 0) + bv.byteLength]
                arr = np.asarray(Image.open(io.BytesIO(data)).convert("RGBA"))
                mat.texture = (f"{os.path.basename(path)}_mat{len(out)}", arr)
        if gm.alphaMode == "BLEND":
            mat.alpha = min(mat.alpha, 0.6)
        elif gm.alphaMode == "MASK":
            mat.alpha_test = gm.alphaCutoff if gm.alphaCutoff is not None else 0.5
            mat.alpha = 1.0
        out.append(mat)
    return out
