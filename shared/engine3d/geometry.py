"""Procedural 3D geometry for the explainer renderer.

Meshes are genuine 3D triangle/quad geometry in local space.  Faces are
stored as quads (triangles repeat the last index) so the renderer can
process them with numpy.  Winding is not relied upon: the renderer shades
double-sided, which keeps cutaway interiors and lathe profiles robust.
"""
import numpy as np


class Mesh:
    __slots__ = ("verts", "faces")

    def __init__(self, verts, faces):
        self.verts = np.asarray(verts, dtype=np.float64).reshape(-1, 3)
        f = []
        for face in faces:
            face = list(face)
            if len(face) == 3:
                face = face + [face[-1]]
            f.append(face[:4])
        self.faces = np.asarray(f, dtype=np.int64).reshape(-1, 4)


def merge(meshes):
    verts, faces, off = [], [], 0
    for m in meshes:
        verts.append(m.verts)
        faces.append(m.faces + off)
        off += len(m.verts)
    return Mesh(np.vstack(verts), np.vstack(faces))


# ---------------------------------------------------------------- transforms
def T(x, y, z):
    m = np.eye(4); m[:3, 3] = (x, y, z); return m


def S(sx, sy=None, sz=None):
    if sy is None:
        sy = sz = sx
    m = np.eye(4); m[0, 0], m[1, 1], m[2, 2] = sx, sy, sz; return m


def Rx(a):
    c, s = np.cos(a), np.sin(a)
    m = np.eye(4); m[1, 1], m[1, 2], m[2, 1], m[2, 2] = c, -s, s, c; return m


def Ry(a):
    c, s = np.cos(a), np.sin(a)
    m = np.eye(4); m[0, 0], m[0, 2], m[2, 0], m[2, 2] = c, s, -s, c; return m


def Rz(a):
    c, s = np.cos(a), np.sin(a)
    m = np.eye(4); m[0, 0], m[0, 1], m[1, 0], m[1, 1] = c, -s, s, c; return m


def compose(*mats):
    out = np.eye(4)
    for m in mats:
        out = out @ m
    return out


def apply(mesh, mat):
    v = mesh.verts @ mat[:3, :3].T + mat[:3, 3]
    return Mesh(v, mesh.faces)


# ---------------------------------------------------------------- primitives
def box(sx, sy, sz, chamfer=0.0):
    """Axis-aligned box centred at origin, optionally with chamfered edges."""
    hx, hy, hz = sx / 2, sy / 2, sz / 2
    c = min(chamfer, hx * 0.49, hy * 0.49, hz * 0.49)
    if c <= 1e-6:
        v = [(x, y, z) for x in (-hx, hx) for y in (-hy, hy) for z in (-hz, hz)]
        f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1),
             (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        return Mesh(v, f)
    verts, faces, index = [], [], {}

    def vid(p):
        key = tuple(round(float(x), 6) for x in p)
        if key not in index:
            index[key] = len(verts)
            verts.append(p)
        return index[key]

    h = np.array([hx, hy, hz])
    # main faces
    for axis in range(3):
        others = [a for a in range(3) if a != axis]
        for sign in (-1, 1):
            pts = []
            for s1 in (-1, 1):
                for s2 in (-1, 1):
                    p = np.zeros(3)
                    p[axis] = sign * h[axis]
                    p[others[0]] = s1 * (h[others[0]] - c)
                    p[others[1]] = s2 * (h[others[1]] - c)
                    pts.append(vid(p))
            faces.append((pts[0], pts[1], pts[3], pts[2]))
    # edge chamfers
    for a1 in range(3):
        for a2 in range(a1 + 1, 3):
            a3 = 3 - a1 - a2
            for s1 in (-1, 1):
                for s2 in (-1, 1):
                    pts = []
                    for s3 in (-1, 1):
                        p = np.zeros(3)
                        p[a1], p[a2], p[a3] = s1 * h[a1], s2 * (h[a2] - c), s3 * (h[a3] - c)
                        pts.append(vid(p))
                        p = np.zeros(3)
                        p[a1], p[a2], p[a3] = s1 * (h[a1] - c), s2 * h[a2], s3 * (h[a3] - c)
                        pts.append(vid(p))
                    faces.append(tuple(pts))
    # corner triangles
    for sx_ in (-1, 1):
        for sy_ in (-1, 1):
            for sz_ in (-1, 1):
                faces.append((
                    vid((sx_ * hx, sy_ * (hy - c), sz_ * (hz - c))),
                    vid((sx_ * (hx - c), sy_ * hy, sz_ * (hz - c))),
                    vid((sx_ * (hx - c), sy_ * (hy - c), sz_ * hz))))
    return Mesh(verts, faces)


def lathe(profile, seg=28, axis="y", cap_start=True, cap_end=True):
    """Revolve a profile of (radius, height) points around an axis.

    Profile points with radius 0 create poles.  Open ends can be capped
    with a fan to the axis.
    """
    prof = [(float(r), float(y)) for r, y in profile]
    verts, faces = [], []
    rings = []
    for r, y in prof:
        if r <= 1e-9:
            rings.append([len(verts)])
            verts.append((0.0, y, 0.0))
        else:
            ring = []
            for i in range(seg):
                a = 2 * np.pi * i / seg
                ring.append(len(verts))
                verts.append((r * np.cos(a), y, r * np.sin(a)))
            rings.append(ring)
    for k in range(len(prof) - 1):
        r0, r1 = rings[k], rings[k + 1]
        if len(r0) == 1 and len(r1) > 1:
            for i in range(seg):
                faces.append((r0[0], r1[i], r1[(i + 1) % seg]))
        elif len(r1) == 1 and len(r0) > 1:
            for i in range(seg):
                faces.append((r0[i], r1[0], r0[(i + 1) % seg]))
        elif len(r0) > 1 and len(r1) > 1:
            for i in range(seg):
                j = (i + 1) % seg
                faces.append((r0[i], r1[i], r1[j], r0[j]))
    if cap_start and prof[0][0] > 1e-9:
        c = len(verts); verts.append((0.0, prof[0][1], 0.0))
        for i in range(seg):
            faces.append((c, rings[0][(i + 1) % seg], rings[0][i]))
    if cap_end and prof[-1][0] > 1e-9:
        c = len(verts); verts.append((0.0, prof[-1][1], 0.0))
        for i in range(seg):
            faces.append((c, rings[-1][i], rings[-1][(i + 1) % seg]))
    mesh = Mesh(verts, faces)
    if axis == "x":
        mesh = apply(mesh, Rz(-np.pi / 2))
    elif axis == "z":
        mesh = apply(mesh, Rx(np.pi / 2))
    return mesh


def cylinder(r, h, seg=28, axis="y", r2=None, bevel=0.0):
    """Cylinder (or tapered) centred at origin, with optional edge bevel."""
    r_top = r if r2 is None else r2
    b = min(bevel, h * 0.45, r * 0.9)
    if b > 1e-6:
        prof = [(r * 0.90, -h / 2), (r, -h / 2 + b),
                (r_top, h / 2 - b), (r_top * 0.90, h / 2)]
    else:
        prof = [(r, -h / 2), (r_top, h / 2)]
    return lathe(prof, seg=seg, axis=axis)


def sphere(r, seg=18, rings=12):
    prof = []
    for i in range(rings + 1):
        a = -np.pi / 2 + np.pi * i / rings
        prof.append((max(r * np.cos(a), 0.0), r * np.sin(a)))
    return lathe(prof, seg=seg, axis="y", cap_start=False, cap_end=False)


def torus(R, r, seg=32, tube=14, axis="z", arc=None):
    verts, faces = [], []
    a0, a1 = arc if arc is not None else (0.0, 2 * np.pi)
    for i in range(seg + (1 if arc is not None else 0)):
        a = a0 + (a1 - a0) * i / seg
        for j in range(tube):
            b = 2 * np.pi * j / tube
            x = (R + r * np.cos(b)) * np.cos(a)
            y = (R + r * np.cos(b)) * np.sin(a)
            z = r * np.sin(b)
            verts.append((x, y, z))
    for i in range(seg):
        for j in range(tube):
            i2 = i + 1 if arc is not None else (i + 1) % seg
            j2 = (j + 1) % tube
            faces.append((i * tube + j, i2 * tube + j,
                          i2 * tube + j2, i * tube + j2))
    mesh = Mesh(verts, faces)
    if axis == "x":
        mesh = apply(mesh, Ry(np.pi / 2))
    elif axis == "y":
        mesh = apply(mesh, Rx(np.pi / 2))
    return mesh


def _earclip(poly):
    """Triangulate a simple 2D polygon (list of (x, y)); returns index tris."""
    pts = list(poly)
    n = len(pts)
    area = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1]
               for i in range(n))
    idx = list(range(n))
    if area < 0:
        idx.reverse()

    def cross(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

    def inside(p, a, b, c):
        d1, d2, d3 = cross(a, b, p), cross(b, c, p), cross(c, a, p)
        return d1 >= -1e-12 and d2 >= -1e-12 and d3 >= -1e-12

    tris, guard = [], 0
    while len(idx) > 3 and guard < 10000:
        guard += 1
        clipped = False
        for k in range(len(idx)):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            a, b, c = pts[i0], pts[i1], pts[i2]
            if cross(a, b, c) <= 1e-12:
                continue
            if any(inside(pts[j], a, b, c) for j in idx if j not in (i0, i1, i2)):
                continue
            tris.append((i0, i1, i2))
            del idx[k]
            clipped = True
            break
        if not clipped:
            break
    if len(idx) == 3:
        tris.append(tuple(idx))
    return tris


def extrude(profile, depth, bevel=0.0, inset=0.94):
    """Extrude a 2D XY profile along Z, centred.  Optional bevel layers
    scale the profile toward its centroid at both caps."""
    prof = [(float(x), float(y)) for x, y in profile]
    cx = np.mean([p[0] for p in prof]); cy = np.mean([p[1] for p in prof])
    d = depth / 2
    if bevel > 1e-6:
        layers = [(-d, inset), (-d + bevel, 1.0), (d - bevel, 1.0), (d, inset)]
    else:
        layers = [(-d, 1.0), (d, 1.0)]
    verts, faces, rings = [], [], []
    for z, s in layers:
        ring = []
        for x, y in prof:
            ring.append(len(verts))
            verts.append((cx + (x - cx) * s, cy + (y - cy) * s, z))
        rings.append(ring)
    n = len(prof)
    for k in range(len(layers) - 1):
        for i in range(n):
            j = (i + 1) % n
            faces.append((rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i]))
    tris = _earclip(prof)
    for a, b, c in tris:
        faces.append((rings[0][a], rings[0][c], rings[0][b]))
        faces.append((rings[-1][a], rings[-1][b], rings[-1][c]))
    return Mesh(verts, faces)


def loft(stations, cap_start=True, cap_end=True):
    """Connect equal-length rings of 3D points into a smooth solid."""
    verts, faces, rings = [], [], []
    for ring_pts in stations:
        ring = []
        for p in ring_pts:
            ring.append(len(verts))
            verts.append(tuple(float(v) for v in p))
        rings.append(ring)
    n = len(stations[0])
    for k in range(len(stations) - 1):
        for i in range(n):
            j = (i + 1) % n
            faces.append((rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i]))
    if cap_start:
        c = len(verts)
        verts.append(tuple(np.mean(np.array(stations[0]), axis=0)))
        for i in range(n):
            faces.append((c, rings[0][(i + 1) % n], rings[0][i]))
    if cap_end:
        c = len(verts)
        verts.append(tuple(np.mean(np.array(stations[-1]), axis=0)))
        for i in range(n):
            faces.append((c, rings[-1][i], rings[-1][(i + 1) % n]))
    return Mesh(verts, faces)


def tube_between(p1, p2, r, seg=16, r2=None):
    """Cylinder spanning two points (local coordinates)."""
    p1, p2 = np.array(p1, float), np.array(p2, float)
    d = p2 - p1
    length = np.linalg.norm(d)
    mesh = cylinder(r, length, seg=seg, axis="y", r2=r2)
    up = np.array([0.0, 1.0, 0.0])
    axis = np.cross(up, d / length)
    if np.linalg.norm(axis) < 1e-9:
        rot = np.eye(4) if d[1] > 0 else Rx(np.pi)
    else:
        axis = axis / np.linalg.norm(axis)
        ang = np.arccos(np.clip(np.dot(up, d / length), -1, 1))
        K = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]],
                      [-axis[1], axis[0], 0]])
        R = np.eye(3) + np.sin(ang) * K + (1 - np.cos(ang)) * (K @ K)
        rot = np.eye(4); rot[:3, :3] = R
    return apply(mesh, compose(T(*((p1 + p2) / 2)), rot))


def arrow(length=0.5, r_shaft=0.035, r_head=0.10, head_frac=0.38, seg=20):
    """Solid arrow pointing +Y, base at origin."""
    hs = length * (1 - head_frac)
    prof = [(r_shaft, 0.0), (r_shaft, hs), (r_head, hs), (0.0, length)]
    return lathe(prof, seg=seg, axis="y")
