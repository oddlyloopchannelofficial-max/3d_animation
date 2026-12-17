"""GLB/glTF loader V3 (V12 studio) — fixes from RENDERER_AUDIT.md §2.2 and
HUMAN_CLOTHING_AUDIT.md §2 (female material-index bug).

What changed vs hybrid_render.load_glb / skinning.SkinnedGLB / HumanV2.pose:
  * binary_blob() is read ONCE at load; every accessor, animation track and
    texture is decoded from the stored buffers. pose() never re-parses the
    blob (V2 re-extracted 489 channels per uncached pose). `asset.blob_reads`
    counts blob reads so tests can assert this.
  * Animation tracks are pre-extracted once into AnimationClip/Track objects
    (LINEAR / STEP / CUBICSPLINE), with clip durations precomputed.
  * Materials are looked up BY NAME (material_by_name / find_material /
    classify_human_materials), never by hard-coded index. The male/female
    MPFB GLBs order materials differently; index-based replacement gave the
    woman leather eyes and hair shoes.
  * Full PBR material import into renderer_v3.Material: base colour,
    metallic-roughness (G/B), normal (+scale), occlusion (+strength),
    emissive factor+texture, alphaMode OPAQUE/MASK/BLEND with authored alpha
    (no V2 0.45 BLEND cap), alphaCutoff, doubleSided, KHR_materials_clearcoat,
    KHR_texture_transform (offset/scale; rotation unsupported, warned),
    sampler wrap modes.
  * Skins + CPU linear-blend skinning returning joint positions AND joint
    world matrices (attachments can follow head/spine orientation).
  * PoseCache keyed by (clip, duration, quantised bucket, overrides key):
    the sampled time IS the quantised bucket time, so bucket and pose can
    never desync for clips whose duration is not exactly 1.0 s (audit §2.2).
    LRU eviction instead of wholesale clear.

Unsupported (recorded in asset.warnings, not silently faked): morph targets,
vertex colours, tangent attribute use (renderer uses cotangent frame),
TEXCOORD_1+, Draco compression (raises), texture-transform rotation.
"""
from __future__ import annotations

import base64
import hashlib
import io
import os
import re
import sys
from collections import OrderedDict
from dataclasses import dataclass, field
from typing import Optional

import numpy as np
from PIL import Image
from pygltflib import GLTF2

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "..", "renderer"))
from renderer_v3 import (ALPHA_BLEND, ALPHA_MASK, ALPHA_OPAQUE, Item,  # noqa: E402
                         Material, MeshV3, TextureRef)

COMP = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16,
        5125: np.uint32, 5126: np.float32}
NCOMP = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT2": 4,
         "MAT3": 9, "MAT4": 16}
WRAP = {33071: "clamp", 33648: "mirror", 10497: "repeat"}


# --------------------------------------------------------------------- math
def slerp(q0, q1, t):
    q0 = np.asarray(q0, float)
    q1 = np.asarray(q1, float)
    d = float(np.dot(q0, q1))
    if d < 0:
        q1, d = -q1, -d
    if d > 0.9995:
        q = q0 + t * (q1 - q0)
        return q / max(np.linalg.norm(q), 1e-12)
    th = np.arccos(np.clip(d, -1, 1))
    return (np.sin((1 - t) * th) * q0 + np.sin(t * th) * q1) / np.sin(th)


def trs_matrix(t, r, s):
    x, y, z, w = [float(v) for v in r]
    R = np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    M = np.eye(4)
    M[:3, :3] = R @ np.diag(np.asarray(s, float))
    M[:3, 3] = t
    return M


def node_matrix(node):
    if node.matrix:
        return np.array(node.matrix, dtype=np.float64).reshape(4, 4).T
    return trs_matrix(node.translation or [0, 0, 0],
                      node.rotation or [0, 0, 0, 1],
                      node.scale or [1, 1, 1])


# --------------------------------------------------------------------- data
@dataclass
class Track:
    node: int
    path: str                    # translation | rotation | scale | weights
    times: np.ndarray            # (K,) float64, pre-extracted once
    values: np.ndarray           # (K, C) or (K, 3, C) for CUBICSPLINE
    interpolation: str = "LINEAR"

    def sample(self, t):
        times, values = self.times, self.values
        if len(times) == 0:
            return None
        if t <= times[0]:
            return values[0, 1] if self.interpolation == "CUBICSPLINE" else values[0]
        if t >= times[-1]:
            return values[-1, 1] if self.interpolation == "CUBICSPLINE" else values[-1]
        i = int(np.searchsorted(times, t) - 1)
        dt = max(times[i + 1] - times[i], 1e-9)
        f = (t - times[i]) / dt
        if self.interpolation == "STEP":
            return values[i]
        if self.interpolation == "CUBICSPLINE":
            p0, m0 = values[i, 1], values[i, 2] * dt
            p1, m1 = values[i + 1, 1], values[i + 1, 0] * dt
            f2, f3 = f * f, f * f * f
            out = ((2 * f3 - 3 * f2 + 1) * p0 + (f3 - 2 * f2 + f) * m0
                   + (-2 * f3 + 3 * f2) * p1 + (f3 - f2) * m1)
            if self.path == "rotation":
                out = out / max(np.linalg.norm(out), 1e-12)
            return out
        if self.path == "rotation":
            return slerp(values[i], values[i + 1], f)
        return values[i] * (1 - f) + values[i + 1] * f


@dataclass
class AnimationClip:
    name: str
    tracks: list
    duration: float


@dataclass
class PrimResult:
    mesh: MeshV3
    material_name: str
    material: Material
    uv_offset: tuple = (0.0, 0.0)


@dataclass
class PoseResult:
    prims: list                  # list[PrimResult]
    joint_positions: dict        # node name -> (3,) local-space position
    joint_matrices: dict         # node name -> (4,4) local-space world matrix
    clip: Optional[str]
    time: float                  # exact sampled time (quantised if via cache)


class PoseCache:
    """LRU pose cache with correct quantisation for any clip duration.

    bucket = floor(((t mod duration) / duration) * buckets) mod buckets
    sampled_time = bucket / buckets * duration   <-- pose uses THIS time,
    so a cached pose always matches its key (V2 assumed duration == 1.0 s).
    """

    def __init__(self, max_entries=256, buckets=None):
        self.max_entries = int(max_entries)
        self.buckets = buckets        # None -> round(duration*60), clamped
        self._cache = OrderedDict()
        self.hits = 0
        self.misses = 0

    def bucket_count(self, duration):
        if self.buckets:
            return int(self.buckets)
        return int(min(max(round(duration * 60), 24), 360))

    def quantise(self, duration, t):
        """(bucket, sampled_time) for time t in a clip of `duration`."""
        if duration <= 0:
            return 0, 0.0
        buckets = self.bucket_count(duration)
        frac = (t % duration) / duration
        bucket = int(frac * buckets + 1e-9) % buckets  # epsilon: t_q re-quantises to same bucket
        return bucket, bucket / buckets * duration

    def get(self, asset, clip, t, overrides=None, overrides_key=None,
            extra_key=None, materials_by_name=None, hidden_names=frozenset()):
        duration = asset.clip_duration(clip) if clip else 0.0
        bucket, t_q = self.quantise(duration, t) if clip else (0, 0.0)
        key = (clip, round(duration, 6), bucket,
               overrides_key if overrides_key is not None
               else (tuple(sorted(overrides)) if overrides else None),
               extra_key,
               tuple(sorted((k, id(v)) for k, v in materials_by_name.items()))
               if materials_by_name else None,
               tuple(sorted(hidden_names)))
        hit = self._cache.get(key)
        if hit is not None:
            self.hits += 1
            self._cache.move_to_end(key)
            return hit
        self.misses += 1
        result = asset.pose(clip, t_q, overrides=overrides,
                            materials_by_name=materials_by_name,
                            hidden_names=hidden_names)
        self._cache[key] = result
        while len(self._cache) > self.max_entries:
            self._cache.popitem(last=False)
        return result

    def clear(self):
        self._cache.clear()


# --------------------------------------------------------------------- asset
class GLBAsset:
    def __init__(self, path, load_textures=True):
        self.path = os.path.abspath(os.path.expanduser(str(path)))
        self.load_textures = load_textures
        self.warnings = []
        self.blob_reads = 0
        g = GLTF2().load(self.path)
        self.g = g
        ext_req = getattr(g, "extensionsRequired", None) or []
        if "KHR_draco_mesh_compression" in ext_req:
            raise ValueError(f"{self.path}: Draco-compressed GLB not supported")
        for ext in ext_req:
            if ext not in ("KHR_materials_clearcoat", "KHR_texture_transform"):
                self.warnings.append(f"unsupported required extension: {ext}")
        self._buffers = self._load_buffers()
        self._texture_cache = {}
        self.materials = [self._convert_material(i, gm)
                          for i, gm in enumerate(g.materials or [])]
        self.material_names = [m.name for m in self.materials]
        self.materials_by_name = {}
        for m in self.materials:
            if m.name in self.materials_by_name:
                self.warnings.append(f"duplicate material name: {m.name!r}")
            self.materials_by_name[m.name] = m
        self.node_names = [n.name or f"node_{i}"
                           for i, n in enumerate(g.nodes or [])]
        self.node_by_name = {name: i for i, name in enumerate(self.node_names)}
        self.parents = {}
        for i, node in enumerate(g.nodes or []):
            for c in node.children or []:
                self.parents[c] = i
        self.base_trs = {}
        for i, node in enumerate(g.nodes or []):
            if node.matrix:
                M = np.array(node.matrix).reshape(4, 4).T
                self.base_trs[i] = (M[:3, 3].copy(),
                                    np.array([0, 0, 0, 1.0]), np.ones(3))
                if np.linalg.norm(M[:3, :3] - np.eye(3)) > 1e-6:
                    self.warnings.append(
                        f"node {self.node_names[i]!r}: matrix node decomposed "
                        "as translation only for animation")
            else:
                self.base_trs[i] = (
                    np.array(node.translation or [0, 0, 0], float),
                    np.array(node.rotation or [0, 0, 0, 1], float),
                    np.array(node.scale or [1, 1, 1], float))
        self.clips = {}
        for anim in g.animations or []:
            tracks = []
            duration = 0.0
            for ch in anim.channels:
                samp = anim.samplers[ch.sampler]
                times = self._accessor(samp.input).reshape(-1).astype(np.float64)
                values = self._accessor(samp.output).astype(np.float64)
                interp = (samp.interpolation or "LINEAR").upper()
                if interp == "CUBICSPLINE":
                    values = values.reshape(len(times), 3, -1)
                if ch.target.path == "weights":
                    self.warnings.append(
                        f"animation {anim.name!r}: morph weights track ignored")
                    continue
                tracks.append(Track(ch.target.node, ch.target.path,
                                    times, values, interp))
                if len(times):
                    duration = max(duration, float(times[-1]))
            self.clips[anim.name] = AnimationClip(anim.name, tracks, duration)
        self.skinned_prims = self._collect_skinned_prims()
        self.pose_cache = PoseCache()

    # ---------------------------------------------------------- buffers/accessors
    def _load_buffers(self):
        g = self.g
        buffers = []
        for i, buf in enumerate(g.buffers or []):
            uri = buf.uri
            if uri is None:
                self.blob_reads += 1
                buffers.append(g.binary_blob() or b"")   # the ONE blob read
            elif uri.startswith("data:"):
                buffers.append(base64.b64decode(uri.split(",", 1)[1]))
            else:
                with open(os.path.join(os.path.dirname(self.path), uri), "rb") as fh:
                    buffers.append(fh.read())
        return buffers

    def _accessor(self, idx):
        """Decode an accessor from stored buffers (never re-reads the blob)."""
        g = self.g
        acc = g.accessors[idx]
        dtype = COMP[acc.componentType]
        n = NCOMP[acc.type]
        if acc.bufferView is None:
            out = np.zeros((acc.count, n), dtype=np.float64)
        else:
            bv = g.bufferViews[acc.bufferView]
            buf = self._buffers[bv.buffer or 0]
            start = (bv.byteOffset or 0) + (acc.byteOffset or 0)
            stride = bv.byteStride
            item = np.dtype(dtype).itemsize * n
            if stride and stride != item:
                raw = np.frombuffer(buf, dtype=np.uint8,
                                    count=acc.count * stride, offset=start)
                raw = raw.reshape(acc.count, stride)[:, :item]
                out = np.ascontiguousarray(raw).view(dtype).reshape(acc.count, n)
            else:
                out = np.frombuffer(buf, dtype=dtype,
                                    count=acc.count * n,
                                    offset=start).reshape(acc.count, n).copy()
            out = out.astype(np.float64) if acc.normalized else out
            if acc.normalized:
                info = np.iinfo(dtype)
                if np.issubdtype(dtype, np.signedinteger):
                    out = np.maximum(out / info.max, -1.0)
                else:
                    out = out / info.max
        if getattr(acc, "sparse", None) is not None:
            sp = acc.sparse
            idx_bv = g.bufferViews[sp.indices.bufferView]
            val_bv = g.bufferViews[sp.values.bufferView]
            idtype = COMP[sp.indices.componentType]
            indices = np.frombuffer(
                self._buffers[idx_bv.buffer or 0], dtype=idtype,
                count=sp.count,
                offset=(idx_bv.byteOffset or 0) + (sp.indices.byteOffset or 0))
            values = np.frombuffer(
                self._buffers[val_bv.buffer or 0], dtype=dtype,
                count=sp.count * n,
                offset=(val_bv.byteOffset or 0) + (sp.values.byteOffset or 0)
            ).reshape(sp.count, n)
            out = np.asarray(out, dtype=np.float64)
            out[indices] = values
        return out

    # ---------------------------------------------------------- textures/materials
    def _texture_ref(self, tex_info, slot, srgb):
        """TextureRef for a glTF textureInfo, or (None, (1,1), (0,0))."""
        if tex_info is None:
            return None, (1.0, 1.0), (0.0, 0.0)
        tex_idx = tex_info.index
        scale, offset = (1.0, 1.0), (0.0, 0.0)
        ext = (getattr(tex_info, "extensions", None) or {}).get(
            "KHR_texture_transform")
        if ext:
            scale = tuple(ext.get("scale", [1, 1]))
            offset = tuple(ext.get("offset", [0, 0]))
            if ext.get("rotation"):
                self.warnings.append("KHR_texture_transform rotation unsupported")
            if ext.get("texCoord", tex_info.texCoord or 0) not in (0, None):
                self.warnings.append("texture transform texCoord != 0 unsupported")
        if (tex_info.texCoord or 0) != 0:
            self.warnings.append(f"{slot}: texCoord != 0 unsupported, using UV0")
        key = (tex_idx, slot)
        if key in self._texture_cache:
            return self._texture_cache[key], scale, offset
        g = self.g
        tex = g.textures[tex_idx]
        img = g.images[tex.source]
        sampler = g.samplers[tex.sampler] if tex.sampler is not None \
            and g.samplers else None
        wrap_s = WRAP.get(getattr(sampler, "wrapS", None), "repeat")
        wrap_t = WRAP.get(getattr(sampler, "wrapT", None), "repeat")
        stem = os.path.splitext(os.path.basename(self.path))[0]
        digest = hashlib.sha1(self.path.encode()).hexdigest()[:6]
        name = f"{stem}_{digest}:{slot}:{tex_idx}:{img.name or 'img'}"
        array = None
        if self.load_textures:
            if img.bufferView is not None:
                bv = g.bufferViews[img.bufferView]
                data = self._buffers[bv.buffer or 0][
                    (bv.byteOffset or 0):(bv.byteOffset or 0) + bv.byteLength]
            elif img.uri and img.uri.startswith("data:"):
                data = base64.b64decode(img.uri.split(",", 1)[1])
            else:
                with open(os.path.join(os.path.dirname(self.path), img.uri),
                          "rb") as fh:
                    data = fh.read()
            array = np.asarray(Image.open(io.BytesIO(data)).convert("RGBA"))
        ref = TextureRef(name=name, array=array, wrap_s=wrap_s, wrap_t=wrap_t,
                         srgb=srgb)
        self._texture_cache[key] = ref
        return ref, scale, offset

    def _convert_material(self, index, gm):
        name = gm.name or f"material_{index}"
        mat = Material(name=name)
        p = gm.pbrMetallicRoughness
        if p:
            bc = p.baseColorFactor or [1, 1, 1, 1]
            mat.color = tuple(float(c) for c in bc[:3])   # glTF factors: linear
            mat.alpha = float(bc[3])
            mat.metallic = float(p.metallicFactor
                                 if p.metallicFactor is not None else 1.0)
            mat.roughness = float(p.roughnessFactor
                                  if p.roughnessFactor is not None else 1.0)
            ref, scale, offset = self._texture_ref(p.baseColorTexture,
                                                   "albedo", srgb=True)
            mat.texture = ref
            mat.tex_repeat = scale
            mat.uv_offset = offset
            ref, _s, _o = self._texture_ref(p.metallicRoughnessTexture,
                                            "metallic_roughness", srgb=False)
            mat.metallic_roughness_texture = ref
        ref, _s, _o = self._texture_ref(getattr(gm, "normalTexture", None),
                                        "normal", srgb=False)
        mat.normal_texture = ref
        if gm.normalTexture is not None and gm.normalTexture.scale is not None:
            mat.normal_strength = float(gm.normalTexture.scale)
        ref, _s, _o = self._texture_ref(getattr(gm, "occlusionTexture", None),
                                        "ao", srgb=False)
        mat.ao_texture = ref
        if gm.occlusionTexture is not None \
                and gm.occlusionTexture.strength is not None:
            mat.ao_strength = float(gm.occlusionTexture.strength)
        if gm.emissiveFactor:
            mat.emissive = tuple(float(c) for c in gm.emissiveFactor[:3])
            mat.emissive_strength = 1.0 if max(gm.emissiveFactor) > 0 else 0.0
        ref, _s, _o = self._texture_ref(getattr(gm, "emissiveTexture", None),
                                        "emissive", srgb=True)
        mat.emissive_texture = ref
        if ref is not None and mat.emissive_strength == 0.0:
            self.warnings.append(
                f"material {name!r}: emissive texture with black factor "
                "(glTF multiplies; emissive will be off)")
        mode = (gm.alphaMode or "OPAQUE").upper()
        mat.alpha_mode = mode if mode in (ALPHA_OPAQUE, ALPHA_MASK, ALPHA_BLEND) \
            else ALPHA_OPAQUE
        if mat.alpha_mode == ALPHA_MASK:
            mat.alpha_test = float(gm.alphaCutoff
                                   if gm.alphaCutoff is not None else 0.5)
            mat.alpha = 1.0
        mat.double_sided = bool(gm.doubleSided)
        ext = (getattr(gm, "extensions", None) or {}).get(
            "KHR_materials_clearcoat")
        if ext:
            mat.clearcoat = float(ext.get("clearcoatFactor", 0.0))
            mat.clearcoat_roughness = float(
                ext.get("clearcoatRoughnessFactor", 0.08))
        elif name and "Paint" in name:
            mat.clearcoat = 1.0          # V2 car-paint heuristic, kept explicit
            mat.roughness = min(mat.roughness, 0.32)
        return mat

    # ---------------------------------------------------------- material lookup
    def material_by_name(self, name):
        try:
            return self.materials_by_name[name]
        except KeyError:
            raise KeyError(
                f"material {name!r} not in {os.path.basename(self.path)}; "
                f"available: {self.material_names}") from None

    def find_material(self, *patterns):
        """First material whose name matches any pattern (regex, case-insens.)."""
        for pat in patterns:
            rx = re.compile(pat, re.IGNORECASE)
            for m in self.materials:
                if rx.search(m.name):
                    return m
        raise KeyError(f"no material matches {patterns} in "
                       f"{os.path.basename(self.path)}; "
                       f"available: {self.material_names}")

    def require_materials(self, **role_patterns):
        """{role: Material} or raise listing what is available. Use this
        instead of index arithmetic so a reordered GLB fails loudly."""
        return {role: self.find_material(pat)
                for role, pat in role_patterns.items()}

    # ---------------------------------------------------------- geometry
    def _prim_arrays(self, prim):
        attrs = prim.attributes
        pos = self._accessor(attrs.POSITION).astype(np.float32)
        if attrs.NORMAL is not None:
            norm = self._accessor(attrs.NORMAL).astype(np.float32)
        else:
            norm = np.tile([0, 1, 0], (len(pos), 1)).astype(np.float32)
        if attrs.TEXCOORD_0 is not None:
            uv = self._accessor(attrs.TEXCOORD_0).astype(np.float32)
        else:
            uv = np.zeros((len(pos), 2), np.float32)
        if prim.indices is not None:
            idx = self._accessor(prim.indices).reshape(-1).astype(np.uint32)
        else:
            idx = np.arange(len(pos), dtype=np.uint32)
        if getattr(attrs, "COLOR_0", None) is not None:
            self.warnings.append("COLOR_0 vertex colours ignored (no slot)")
        if getattr(prim, "targets", None):
            self.warnings.append("morph targets ignored")
        return pos, norm, uv, idx

    def _material_for_prim(self, prim, materials_by_name):
        if prim.material is None:
            return "", Material(name="")
        name = self.material_names[prim.material]
        if materials_by_name is not None:
            return name, materials_by_name.get(name, self.materials[prim.material])
        return name, self.materials[prim.material]

    def static_items(self, root_matrix=None, materials_by_name=None,
                     hidden_names=frozenset()):
        """Items for non-skinned nodes (skinned nodes come from pose())."""
        g = self.g
        root = np.eye(4) if root_matrix is None \
            else np.asarray(root_matrix, float)
        items = []

        def walk(node_idx, parent):
            node = g.nodes[node_idx]
            M = parent @ node_matrix(node)
            if node.mesh is not None and node.skin is None:
                for prim in g.meshes[node.mesh].primitives:
                    if (prim.mode if prim.mode is not None else 4) != 4:
                        self.warnings.append(
                            f"primitive mode {prim.mode} skipped (not triangles)")
                        continue
                    name, mat = self._material_for_prim(prim, materials_by_name)
                    if name in hidden_names:
                        continue
                    pos, norm, uv, idx = self._prim_arrays(prim)
                    mesh = MeshV3(pos, norm, uv, idx,
                                  name=node.name or "glb")
                    items.append(Item(mesh, mat, M))  # uv offset on material
            for c in node.children or []:
                walk(c, M)

        scene = g.scenes[g.scene or 0]
        for n in scene.nodes:
            walk(n, root)
        return items

    def _collect_skinned_prims(self):
        g = self.g
        prims = []
        for ni, node in enumerate(g.nodes or []):
            if node.mesh is None or node.skin is None:
                continue
            skin = g.skins[node.skin]
            if skin.inverseBindMatrices is not None:
                ibm = self._accessor(skin.inverseBindMatrices).reshape(-1, 4, 4)
                ibm = np.transpose(ibm, (0, 2, 1))    # column-major -> row
            else:
                ibm = np.tile(np.eye(4), (len(skin.joints), 1, 1))
            for prim in g.meshes[node.mesh].primitives:
                pos, norm, uv, idx = self._prim_arrays(prim)
                prims.append(dict(
                    node=ni, joints=list(skin.joints), ibm=ibm,
                    pos=pos.astype(np.float64), norm=norm.astype(np.float64),
                    uv=uv, idx=idx,
                    jidx=self._accessor(prim.attributes.JOINTS_0).astype(np.int64),
                    jw=self._accessor(prim.attributes.WEIGHTS_0).astype(np.float64),
                    material=prim.material))
        return prims

    # ---------------------------------------------------------- animation / pose
    def clip_duration(self, clip):
        return self.clips[clip].duration

    def pose(self, clip=None, t=0.0, overrides=None, loop=True,
             materials_by_name=None, hidden_names=frozenset()):
        """CPU-skin at time t using pre-extracted tracks (no blob access).

        overrides: {node_name or index: (quat_xyzw, blend)} rotation blends.
        Returns PoseResult with joint positions AND matrices.
        """
        trs = {i: [v[0].copy(), v[1].copy(), v[2].copy()]
               for i, v in self.base_trs.items()}
        sampled_t = 0.0
        if clip:
            anim = self.clips[clip]
            sampled_t = (t % anim.duration) if loop and anim.duration > 0 \
                else min(max(t, 0.0), anim.duration)
            for track in anim.tracks:
                value = track.sample(sampled_t)
                if value is None:
                    continue
                slot = {"translation": 0, "rotation": 1, "scale": 2}[track.path]
                trs[track.node][slot] = np.asarray(value, float)
        if overrides:
            for key, (quat, blend) in overrides.items():
                ni = self.node_by_name[key] if isinstance(key, str) else key
                trs[ni][1] = slerp(trs[ni][1], np.asarray(quat, float), blend)
        world = {}

        def compute(i):
            if i not in world:
                local = trs_matrix(*trs[i])
                p = self.parents.get(i)
                world[i] = compute(p) @ local if p is not None else local
            return world[i]

        for i in range(len(self.g.nodes or [])):
            compute(i)
        joint_matrices = {self.node_names[i]: world[i] for i in world}
        joint_positions = {name: m[:3, 3].copy()
                           for name, m in joint_matrices.items()}
        prims = []
        for prim in self.skinned_prims:
            mat_idx = prim["material"]
            name = self.material_names[mat_idx] if mat_idx is not None else ""
            if name in hidden_names:
                continue
            if materials_by_name is not None and name in materials_by_name:
                mat = materials_by_name[name]
            elif mat_idx is not None:
                mat = self.materials[mat_idx]
            else:
                mat = Material(name="")
            joint_mats = np.array([world[j] @ prim["ibm"][k]
                                   for k, j in enumerate(prim["joints"])])
            sm = np.einsum("vk,vkij->vij", prim["jw"], joint_mats[prim["jidx"]])
            pos_h = np.hstack([prim["pos"], np.ones((len(prim["pos"]), 1))])
            pos = np.einsum("vij,vj->vi", sm, pos_h)[:, :3]
            norm = np.einsum("vij,vj->vi", sm[:, :3, :3], prim["norm"])
            norm /= np.maximum(np.linalg.norm(norm, axis=1, keepdims=True), 1e-9)
            mesh = MeshV3(pos.astype(np.float32), norm.astype(np.float32),
                          prim["uv"], prim["idx"], name="skinned")
            prims.append(PrimResult(mesh, name, mat))
        return PoseResult(prims, joint_positions, joint_matrices,
                          clip, sampled_t)

    def pose_items(self, clip, t, matrix=None, cached=True, **kw):
        """(items, PoseResult) with items placed by `matrix` (default identity).
        Cached poses reuse the same meshes, so renderer VAOs are reused."""
        if cached:
            result = self.pose_cache.get(self, clip, t, **kw)
        else:
            result = self.pose(clip, t, **kw)
        M = np.eye(4) if matrix is None else np.asarray(matrix, float)
        items = [Item(p.mesh, p.material, M, uv_offset=p.uv_offset)
                 for p in result.prims]
        return items, result


def load_glb_v3(path, load_textures=True):
    return GLBAsset(path, load_textures=load_textures)


# --------------------------------------------------------------------- human roles
HUMAN_ROLE_PATTERNS = {
    "teeth": r"teeth",
    "tongue": r"tongue",
    "brows": r"eyebrow",
    "lashes": r"eyelash",
    "eyes": r"low-poly|high-poly|\.eyes?$|eye(?!brow|lash)",
    "hair": r"bob|short|braid|ponytail|afro|long\d|hair",
    "suit": r"casualsuit|suit|robe|dress|shirt|top",
    "shoes": r"shoes|boot|sandal",
    "lips": r"lips",
    "nails": r"fingernails|nails",
    "body": r"\.body$|body|skin|complexion",
}


def classify_human_materials(asset):
    """{role: material_name} by NAME — the female-GLB index bug fix.
    Roles not present are omitted; check with require-style asserts in scenes."""
    roles = {}
    claimed = set()
    for role, pat in HUMAN_ROLE_PATTERNS.items():
        rx = re.compile(pat, re.IGNORECASE)
        for name in asset.material_names:
            if name not in claimed and rx.search(name):
                roles[role] = name
                claimed.add(name)
                break
    return roles


def apply_material_roles(asset, role_materials, hide_roles=("teeth", "tongue")):
    """Build (materials_by_name, hidden_names) with role replacements.

    role_materials: {role: Material} e.g. {"eyes": dark, "suit": robe,
    "shoes": leather, "hair": near_black}. Unreplaced materials are copies,
    so retuning them never mutates the asset's canonical materials.
    """
    roles = classify_human_materials(asset)
    out = {name: mat.copy() for name, mat in asset.materials_by_name.items()}
    for role, mat in role_materials.items():
        if role not in roles:
            raise KeyError(f"role {role!r} not found in "
                           f"{os.path.basename(asset.path)}; roles={roles}, "
                           f"materials={asset.material_names}")
        out[roles[role]] = mat
    hidden = frozenset(roles[r] for r in hide_roles if r in roles)
    return out, hidden
