"""glTF skinning + animation sampling (CPU, numpy) for the ModernGL rasterizer."""
import numpy as np
from pygltflib import GLTF2
from hybrid_render import accessor_data, node_matrix


def slerp(q0, q1, t):
    d = np.dot(q0, q1)
    if d < 0:
        q1, d = -q1, -d
    if d > 0.9995:
        q = q0 + t * (q1 - q0)
        return q / np.linalg.norm(q)
    th = np.arccos(np.clip(d, -1, 1))
    return (np.sin((1 - t) * th) * q0 + np.sin(t * th) * q1) / np.sin(th)


def sample_track(times, values, t, is_rot=False):
    if t <= times[0]:
        return values[0]
    if t >= times[-1]:
        return values[-1]
    i = np.searchsorted(times, t) - 1
    f = (t - times[i]) / max(times[i + 1] - times[i], 1e-9)
    if is_rot:
        return slerp(values[i], values[i + 1], f)
    return values[i] * (1 - f) + values[i + 1] * f


def trs_matrix(t, r, s):
    x, y, z, w = r
    R = np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    M = np.eye(4)
    M[:3, :3] = R @ np.diag(s)
    M[:3, 3] = t
    return M


class SkinnedGLB:
    def __init__(self, path):
        self.g = GLTF2().load(path)
        g = self.g
        self.parents = {}
        for i, node in enumerate(g.nodes):
            for c in node.children or []:
                self.parents[c] = i
        self.base_trs = {}
        for i, node in enumerate(g.nodes):
            if node.matrix:
                M = np.array(node.matrix).reshape(4, 4).T
                self.base_trs[i] = (M[:3, 3], np.array([0, 0, 0, 1.0]), np.ones(3))
            else:
                self.base_trs[i] = (np.array(node.translation or [0, 0, 0], float),
                                    np.array(node.rotation or [0, 0, 0, 1], float),
                                    np.array(node.scale or [1, 1, 1], float))
        # skinned primitives
        self.prims = []
        for ni, node in enumerate(g.nodes):
            if node.mesh is None or node.skin is None:
                continue
            skin = g.skins[node.skin]
            ibm = accessor_data(g, skin.inverseBindMatrices).reshape(-1, 4, 4)
            ibm = np.transpose(ibm, (0, 2, 1))  # column-major -> row
            for prim in g.meshes[node.mesh].primitives:
                self.prims.append(dict(
                    node=ni, joints=skin.joints, ibm=ibm,
                    pos=accessor_data(g, prim.attributes.POSITION).astype(np.float64),
                    norm=accessor_data(g, prim.attributes.NORMAL).astype(np.float64),
                    uv=(accessor_data(g, prim.attributes.TEXCOORD_0).astype(np.float32)
                        if prim.attributes.TEXCOORD_0 is not None else None),
                    idx=accessor_data(g, prim.indices).reshape(-1).astype(np.uint32),
                    jidx=accessor_data(g, prim.attributes.JOINTS_0).astype(np.int64),
                    jw=accessor_data(g, prim.attributes.WEIGHTS_0).astype(np.float64),
                    material=prim.material))

    def animation_duration(self, name):
        g = self.g
        anim = next(a for a in g.animations if a.name == name)
        return max(accessor_data(g, anim.samplers[ch.sampler].input)[-1, 0]
                   for ch in anim.channels)

    def pose(self, anim_name, t):
        """Return list of (pos, norm, uv, idx, material_idx) skinned at time t."""
        g = self.g
        trs = {i: [v[0].copy(), v[1].copy(), v[2].copy()] for i, v in self.base_trs.items()}
        if anim_name:
            anim = next(a for a in g.animations if a.name == anim_name)
            dur = self.animation_duration(anim_name)
            tt = t % dur if dur > 0 else 0
            for ch in anim.channels:
                samp = anim.samplers[ch.sampler]
                times = accessor_data(g, samp.input).reshape(-1).astype(np.float64)
                vals = accessor_data(g, samp.output).astype(np.float64)
                node = ch.target.node
                if ch.target.path == "translation":
                    trs[node][0] = sample_track(times, vals, tt)
                elif ch.target.path == "rotation":
                    trs[node][1] = sample_track(times, vals, tt, is_rot=True)
                elif ch.target.path == "scale":
                    trs[node][2] = sample_track(times, vals, tt)
        # world matrices
        world = {}

        def compute(i):
            if i in world:
                return world[i]
            local = trs_matrix(*trs[i])
            p = self.parents.get(i)
            world[i] = compute(p) @ local if p is not None else local
            return world[i]

        for i in range(len(g.nodes)):
            compute(i)
        out = []
        for prim in self.prims:
            joint_mats = np.array([world[j] @ prim["ibm"][k]
                                   for k, j in enumerate(prim["joints"])])  # J,4,4
            # skin matrix per vertex: sum w * joint_mat
            sm = np.einsum("vk,vkij->vij", prim["jw"], joint_mats[prim["jidx"]])
            pos_h = np.hstack([prim["pos"], np.ones((len(prim["pos"]), 1))])
            pos = np.einsum("vij,vj->vi", sm, pos_h)[:, :3]
            norm = np.einsum("vij,vj->vi", sm[:, :3, :3], prim["norm"])
            norm /= np.maximum(np.linalg.norm(norm, axis=1, keepdims=True), 1e-9)
            out.append((pos.astype(np.float32), norm.astype(np.float32),
                        prim["uv"], prim["idx"], prim["material"]))
        return out
