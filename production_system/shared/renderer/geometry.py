"""Procedural 3D geometry builders.

Every builder returns a Mesh with positions, smooth normals, uvs and indices.
Units are metres.  Car forward is +X, up is +Y, left side of car is +Z.
"""
import math
import numpy as np


class Mesh:
    __slots__ = ("pos", "norm", "uv", "idx", "name")

    def __init__(self, pos, norm, uv, idx, name="mesh"):
        self.pos = np.asarray(pos, dtype=np.float32).reshape(-1, 3)
        self.norm = np.asarray(norm, dtype=np.float32).reshape(-1, 3)
        self.uv = np.asarray(uv, dtype=np.float32).reshape(-1, 2)
        self.idx = np.asarray(idx, dtype=np.uint32).reshape(-1)
        self.name = name

    @property
    def tri_count(self):
        return len(self.idx) // 3


def _normals_from_faces(pos, idx):
    n = np.zeros_like(pos)
    tris = pos[idx].reshape(-1, 3, 3)
    fn = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    for c in range(3):
        np.add.at(n, idx.reshape(-1, 3)[:, c], fn)
    ln = np.linalg.norm(n, axis=1, keepdims=True)
    ln[ln == 0] = 1.0
    return (n / ln).astype(np.float32)


def mesh_from(pos, idx, uv=None, name="mesh", smooth=True):
    pos = np.asarray(pos, dtype=np.float32).reshape(-1, 3)
    idx = np.asarray(idx, dtype=np.uint32).reshape(-1)
    if uv is None:
        uv = np.zeros((len(pos), 2), dtype=np.float32)
    if smooth:
        norm = _normals_from_faces(pos, idx)
    else:
        # flat shading: expand vertices per face
        tris = pos[idx].reshape(-1, 3, 3)
        fn = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
        ln = np.linalg.norm(fn, axis=1, keepdims=True)
        ln[ln == 0] = 1.0
        fn = (fn / ln).astype(np.float32)
        pos = tris.reshape(-1, 3)
        norm = np.repeat(fn, 3, axis=0)
        uv = np.asarray(uv, dtype=np.float32).reshape(-1, 2)[idx]
        idx = np.arange(len(pos), dtype=np.uint32)
    return Mesh(pos, norm, uv, idx, name)


def transform_mesh(mesh, matrix):
    m = np.asarray(matrix, dtype=np.float64)
    pos = mesh.pos @ m[:3, :3].T + m[:3, 3]
    nm = np.linalg.inv(m[:3, :3]).T
    norm = mesh.norm @ nm.T
    ln = np.linalg.norm(norm, axis=1, keepdims=True)
    ln[ln == 0] = 1.0
    return Mesh(pos.astype(np.float32), (norm / ln).astype(np.float32),
                mesh.uv.copy(), mesh.idx.copy(), mesh.name)


def merge(meshes, name="merged"):
    pos, norm, uv, idx = [], [], [], []
    off = 0
    for m in meshes:
        pos.append(m.pos); norm.append(m.norm); uv.append(m.uv)
        idx.append(m.idx + off)
        off += len(m.pos)
    return Mesh(np.vstack(pos), np.vstack(norm), np.vstack(uv),
                np.concatenate(idx), name)


# ---------------------------------------------------------------- matrices
def mat_identity():
    return np.eye(4)


def mat_translate(x, y, z):
    m = np.eye(4); m[:3, 3] = (x, y, z); return m


def mat_scale(x, y=None, z=None):
    if y is None:
        y = z = x
    m = np.eye(4); m[0, 0], m[1, 1], m[2, 2] = x, y, z; return m


def mat_rot_x(a):
    c, s = math.cos(a), math.sin(a)
    m = np.eye(4); m[1, 1], m[1, 2], m[2, 1], m[2, 2] = c, -s, s, c; return m


def mat_rot_y(a):
    c, s = math.cos(a), math.sin(a)
    m = np.eye(4); m[0, 0], m[0, 2], m[2, 0], m[2, 2] = c, s, -s, c; return m


def mat_rot_z(a):
    c, s = math.cos(a), math.sin(a)
    m = np.eye(4); m[0, 0], m[0, 1], m[1, 0], m[1, 1] = c, -s, s, c; return m


def mat_look_at(eye, target, up=(0, 1, 0)):
    eye = np.asarray(eye, float); target = np.asarray(target, float)
    f = target - eye; f /= np.linalg.norm(f)
    r = np.cross(f, up); r /= np.linalg.norm(r)
    u = np.cross(r, f)
    m = np.eye(4)
    m[0, :3] = r; m[1, :3] = u; m[2, :3] = -f
    m[:3, 3] = (-r @ eye, -u @ eye, f @ eye)
    return m


def mat_perspective(fov_deg, aspect, near, far):
    f = 1.0 / math.tan(math.radians(fov_deg) / 2)
    m = np.zeros((4, 4))
    m[0, 0] = f / aspect; m[1, 1] = f
    m[2, 2] = (far + near) / (near - far)
    m[2, 3] = 2 * far * near / (near - far)
    m[3, 2] = -1
    return m


def mat_ortho(l, r, b, t, n, f):
    m = np.eye(4)
    m[0, 0] = 2 / (r - l); m[1, 1] = 2 / (t - b); m[2, 2] = -2 / (f - n)
    m[0, 3] = -(r + l) / (r - l); m[1, 3] = -(t + b) / (t - b)
    m[2, 3] = -(f + n) / (f - n)
    return m


# ---------------------------------------------------------------- primitives
def rounded_box(w, h, d, r=0.02, seg=3, name="rbox"):
    """Box with beveled edges (subdivided cube projected to rounded shape)."""
    r = min(r, min(w, h, d) / 2 - 1e-4)
    hx, hy, hz = w / 2 - r, h / 2 - r, d / 2 - r
    # build via 6 grids on cube faces then push out by r along normal of clamp
    pos, uv, idx = [], [], []
    faces = [
        ((1, 0, 0), (0, 1, 0), (0, 0, 1), hx, hy, hz),
        ((-1, 0, 0), (0, 1, 0), (0, 0, -1), hx, hy, hz),
        ((0, 1, 0), (0, 0, 1), (1, 0, 0), hy, hz, hx),
        ((0, -1, 0), (0, 0, -1), (1, 0, 0), hy, hz, hx),
        ((0, 0, 1), (1, 0, 0), (0, 1, 0), hz, hx, hy),
        ((0, 0, -1), (-1, 0, 0), (0, 1, 0), hz, hx, hy),
    ]
    n = seg * 2 + 1
    for axis, uax, vax, ha, hu, hv in faces:
        base = len(pos)
        axis = np.array(axis, float); uax = np.array(uax, float); vax = np.array(vax, float)
        for i in range(n):
            for j in range(n):
                fu = -1 + 2 * i / (n - 1); fv = -1 + 2 * j / (n - 1)
                # ease distribution toward edges for rounder corners
                pu = math.sin(fu * math.pi / 2); pv = math.sin(fv * math.pi / 2)
                core = axis * ha + uax * (pu * hu) + vax * (pv * hv)
                # direction from clamped core point
                d = axis + uax * (pu * 0.0) + vax * 0.0
                # offset direction: blend of axes by edge proximity
                off_dir = axis.copy()
                if abs(fu) > 0.001:
                    off_dir = off_dir + uax * math.copysign(max(0, abs(pu) - 0.0), fu) * 0.0
                # simpler: normal of rounded box = normalize(pos - clamp(pos))
                p = core + axis * r
                # pull corners: recompute with spherical corner treatment
                inner = np.clip(p, [-hx, -hy, -hz], [hx, hy, hz])
                delta = p - inner
                ln = np.linalg.norm(delta)
                if ln > 1e-6:
                    p = inner + delta / ln * r
                pos.append(p)
                uv.append((i / (n - 1), j / (n - 1)))
        for i in range(n - 1):
            for j in range(n - 1):
                a = base + i * n + j; b = a + n; c = a + 1; dd = b + 1
                idx += [a, b, c, c, b, dd]
    return mesh_from(np.array(pos), idx, np.array(uv), name, smooth=True)


def box(w, h, d, name="box"):
    return rounded_box(w, h, d, r=min(0.001, min(w, h, d) * 0.01), seg=1, name=name)


def cylinder(r1, r2, h, seg=32, cap=True, name="cyl", axis="y"):
    pos, uv, idx = [], [], []
    for i in range(seg + 1):
        a = 2 * math.pi * i / seg
        ca, sa = math.cos(a), math.sin(a)
        pos.append((r1 * ca, -h / 2, r1 * sa)); uv.append((i / seg, 0))
        pos.append((r2 * ca, h / 2, r2 * sa)); uv.append((i / seg, 1))
    for i in range(seg):
        a = i * 2; idx += [a, a + 2, a + 1, a + 1, a + 2, a + 3]
    if cap:
        for sgn, r, y in ((-1, r1, -h / 2), (1, r2, h / 2)):
            base = len(pos)
            pos.append((0, y, 0)); uv.append((0.5, 0.5))
            for i in range(seg + 1):
                a = 2 * math.pi * i / seg
                pos.append((r * math.cos(a), y, r * math.sin(a)))
                uv.append((0.5 + 0.5 * math.cos(a), 0.5 + 0.5 * math.sin(a)))
            for i in range(seg):
                if sgn > 0:
                    idx += [base, base + 1 + i, base + 2 + i]
                else:
                    idx += [base, base + 2 + i, base + 1 + i]
    m = mesh_from(np.array(pos), idx, np.array(uv), name, smooth=True)
    # fix cap normals bleeding: acceptable for stylized use
    if axis == "x":
        m = transform_mesh(m, mat_rot_z(-math.pi / 2))
    elif axis == "z":
        m = transform_mesh(m, mat_rot_x(math.pi / 2))
    return m


def sphere(r, seg=24, rings=16, name="sphere"):
    pos, uv, idx = [], [], []
    for i in range(rings + 1):
        th = math.pi * i / rings
        for j in range(seg + 1):
            ph = 2 * math.pi * j / seg
            pos.append((r * math.sin(th) * math.cos(ph), r * math.cos(th),
                        r * math.sin(th) * math.sin(ph)))
            uv.append((j / seg, i / rings))
    for i in range(rings):
        for j in range(seg):
            a = i * (seg + 1) + j; b = a + seg + 1
            idx += [a, b, a + 1, a + 1, b, b + 1]
    return mesh_from(np.array(pos), idx, np.array(uv), name, smooth=True)


def torus(R, r, seg=40, tube_seg=16, name="torus"):
    pos, uv, idx = [], [], []
    for i in range(seg + 1):
        a = 2 * math.pi * i / seg
        for j in range(tube_seg + 1):
            b = 2 * math.pi * j / tube_seg
            cx, cz = R * math.cos(a), R * math.sin(a)
            pos.append((cx + r * math.cos(b) * math.cos(a), r * math.sin(b),
                        cz + r * math.cos(b) * math.sin(a)))
            uv.append((i / seg, j / tube_seg))
    for i in range(seg):
        for j in range(tube_seg):
            a = i * (tube_seg + 1) + j; b = a + tube_seg + 1
            idx += [a, b, a + 1, a + 1, b, b + 1]
    return mesh_from(np.array(pos), idx, np.array(uv), name, smooth=True)


def lathe(profile, seg=48, name="lathe", axis="z"):
    """profile: list of (radius, y) revolved around Y, then rotated to axis."""
    pos, uv, idx = [], [], []
    np_ = len(profile)
    for i in range(seg + 1):
        a = 2 * math.pi * i / seg
        ca, sa = math.cos(a), math.sin(a)
        for k, (r, y) in enumerate(profile):
            pos.append((r * ca, y, r * sa))
            uv.append((i / seg, k / (np_ - 1)))
    for i in range(seg):
        for k in range(np_ - 1):
            a = i * np_ + k; b = a + np_
            idx += [a, b, a + 1, a + 1, b, b + 1]
    m = mesh_from(np.array(pos), idx, np.array(uv), name, smooth=True)
    if axis == "z":
        m = transform_mesh(m, mat_rot_x(math.pi / 2))
    elif axis == "x":
        m = transform_mesh(m, mat_rot_z(-math.pi / 2))
    return m


def tube(points, radius, seg=10, name="tube", radius_end=None):
    """Tube along a polyline with parallel-transport-ish frames."""
    pts = [np.asarray(p, float) for p in points]
    # smooth with Catmull-Rom if enough points
    if len(pts) >= 4:
        smooth = []
        ext = [pts[0]] + pts + [pts[-1]]
        for i in range(len(ext) - 3):
            p0, p1, p2, p3 = ext[i:i + 4]
            for t in np.linspace(0, 1, 8, endpoint=False):
                smooth.append(0.5 * ((2 * p1) + (-p0 + p2) * t +
                                     (2 * p0 - 5 * p1 + 4 * p2 - p3) * t ** 2 +
                                     (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
        smooth.append(pts[-1])
        pts = smooth
    pos, uv, idx = [], [], []
    up = np.array([0.0, 1.0, 0.0])
    prev_n = None
    for i, p in enumerate(pts):
        if i == 0:
            tan = pts[1] - pts[0]
        elif i == len(pts) - 1:
            tan = pts[-1] - pts[-2]
        else:
            tan = pts[i + 1] - pts[i - 1]
        tan = tan / (np.linalg.norm(tan) + 1e-9)
        if prev_n is None:
            n = np.cross(up, tan)
            if np.linalg.norm(n) < 0.1:
                n = np.cross(np.array([1.0, 0, 0]), tan)
            n /= np.linalg.norm(n)
        else:
            n = prev_n - tan * (prev_n @ tan)
            ln = np.linalg.norm(n)
            n = prev_n if ln < 1e-6 else n / ln
        prev_n = n
        b = np.cross(tan, n)
        r = radius if radius_end is None else radius + (radius_end - radius) * i / (len(pts) - 1)
        for j in range(seg + 1):
            a = 2 * math.pi * j / seg
            d = math.cos(a) * n + math.sin(a) * b
            pos.append(p + d * r)
            uv.append((j / seg, i / (len(pts) - 1)))
    ring = seg + 1
    for i in range(len(pts) - 1):
        for j in range(seg):
            a = i * ring + j; bb = a + ring
            idx += [a, bb, a + 1, a + 1, bb, bb + 1]
    return mesh_from(np.array(pos), idx, np.array(uv), name, smooth=True)


def extrude(profile_xy, depth, name="extrude", bevel=0.0):
    """Extrude a 2D polygon (x,y) along Z, centred."""
    pts = [np.array(p, float) for p in profile_xy]
    n = len(pts)
    pos, uv, idx = [], [], []
    for sgn in (-1, 1):
        for p in pts:
            pos.append((p[0], p[1], sgn * depth / 2)); uv.append((p[0], p[1]))
    # caps via fan (profile assumed convex-ish / star-shaped from centroid)
    c = np.mean(pts, axis=0)
    for sgn, off in ((-1, 0), (1, n)):
        ci = len(pos)
        pos.append((c[0], c[1], sgn * depth / 2)); uv.append((c[0], c[1]))
        for i in range(n):
            j = (i + 1) % n
            if sgn > 0:
                idx += [ci, off + i, off + j]
            else:
                idx += [ci, off + j, off + i]
    for i in range(n):
        j = (i + 1) % n
        idx += [i, j, n + i, j, n + j, n + i]
    return mesh_from(np.array(pos), idx, np.array(uv), name, smooth=False)


def loft(sections, name="loft", cap_ends=True):
    """sections: list of (x, [(y,z),...]) with identical point counts, ordered
    around the section.  Builds a smooth skin along X."""
    pos, uv, idx = [], [], []
    counts = [len(s[1]) for s in sections]
    assert len(set(counts)) == 1
    np_ = counts[0]
    for si, (x, pts) in enumerate(sections):
        for k, (y, z) in enumerate(pts):
            pos.append((x, y, z))
            uv.append((si / (len(sections) - 1), k / np_))
    for si in range(len(sections) - 1):
        for k in range(np_):
            k2 = (k + 1) % np_
            a = si * np_ + k; b = (si + 1) * np_ + k
            a2 = si * np_ + k2; b2 = (si + 1) * np_ + k2
            idx += [a, b, a2, a2, b, b2]
    if cap_ends:
        for si, flip in ((0, True), (len(sections) - 1, False)):
            x, pts = sections[si]
            cy = np.mean([p[0] for p in pts]); cz = np.mean([p[1] for p in pts])
            ci = len(pos)
            pos.append((x, cy, cz)); uv.append((0.5, 0.5))
            base = si * np_
            for k in range(np_):
                k2 = (k + 1) % np_
                if flip:
                    idx += [ci, base + k2, base + k]
                else:
                    idx += [ci, base + k, base + k2]
    return mesh_from(np.array(pos), idx, np.array(uv), name, smooth=True)


def plane(w, d, name="plane", segx=1, segz=1):
    pos, uv, idx = [], [], []
    for i in range(segz + 1):
        for j in range(segx + 1):
            pos.append((-w / 2 + w * j / segx, 0, -d / 2 + d * i / segz))
            uv.append((j / segx, i / segz))
    for i in range(segz):
        for j in range(segx):
            a = i * (segx + 1) + j; b = a + segx + 1
            idx += [a, b, a + 1, a + 1, b, b + 1]
    return mesh_from(np.array(pos), idx, np.array(uv), name, smooth=True)


def cone(r, h, seg=24, name="cone"):
    return cylinder(r, 0.001, h, seg=seg, cap=True, name=name)
