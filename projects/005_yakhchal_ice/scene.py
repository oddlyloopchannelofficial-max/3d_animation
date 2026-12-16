"""Project 005 — How Ancient People Made Ice in Deserts (Persian Yakhchal).
45s, 1080x1920, native 60fps, 2700 frames. ModernGL pipeline (shared_prod).
Historical basis: winter shallow-pool freezing by radiative cooling to clear
night sky + evaporation, tall shade wall vs daytime sun, repeated nights
thicken ice, harvest into thick-walled domed ice house with underground pit,
summer use. Moonlight is illumination only.
"""
import os, sys, math, time, json
import numpy as np
sys.path.insert(0, os.path.expanduser("~/workspace/3d_animation/projects/shared_prod"))
from prod import *
import env_assets

PROJ = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.expanduser("~/workspace/your_files/05_How_Ancient_People_Made_Ice_In_Deserts.mp4")
START_EPOCH = 1797422623

CAPTIONS = [
 (0.0, 5.0, "பாலைவனத்தில் மின்சாரம் இல்லாமலேயே பனிக்கட்டிகளை உருவாக்கினார்கள் என்றால் நம்புவீர்களா?"),
 (5.0, 9.0, "பழங்கால பாரசீகர்கள் இதற்காக யக்சால் என்ற அமைப்பைப் பயன்படுத்தினார்கள்."),
 (9.0, 12.5, "குளிர்கால இரவுகளில், ஆழமில்லாத தொட்டியில் தண்ணீரை நிரப்புவார்கள்."),
 (12.5, 17.5, "தெளிவான இரவு வானத்தை நோக்கி தண்ணீர் தனது வெப்பத்தை இழப்பதால், அது பனியாக உறையும்."),
 (17.5, 21.5, "அருகிலுள்ள உயரமான சுவர், பகலில் சூரிய ஒளி படாமல் பாதுகாக்கும்."),
 (21.5, 28.0, "இப்படி பல இரவுகள் உருவான பனியை வெட்டி, நிலத்தடியில் அமைக்கப்பட்ட பெரிய அறைக்குள் சேமிப்பார்கள்."),
 (28.0, 34.0, "தடிமனான மண் சுவர்கள் வெளிப்புற வெப்பம் உள்ளே நுழைவதைக் குறைக்கும்."),
 (34.0, 39.0, "இதனால் கோடைக்காலத்திலும் பனியைப் பயன்படுத்த முடிந்தது."),
 (39.0, 45.0, "மின்சாரம் இல்லாத காலத்திலேயே இயற்கையைப் பயன்படுத்தி உருவாக்கிய அற்புதமான தொழில்நுட்பம் இது!"),
]

# ---------------------------------------------------------------- textures
def _tex(name, arr):
    return (name, np.ascontiguousarray(arr.astype(np.uint8)))

def brick_texture(name="mudbrick", base=(208, 174, 128), mortar=(186, 154, 112), seed=7):
    rng = np.random.default_rng(seed); S = 512
    img = np.zeros((S, S, 4), np.float32); img[..., :3] = mortar; img[..., 3] = 255
    bh, bw = 32, 86
    for row in range(S // bh + 1):
        off = (row % 2) * bw // 2
        for col in range(-1, S // bw + 2):
            x0, y0 = col * bw + off, row * bh
            tone = rng.uniform(0.90, 1.07)
            c = np.array(base) * tone * rng.uniform(0.94, 1.05, 3)
            img[max(y0+3,0):y0+bh-3, max(x0+3,0):x0+bw-3, :3] = c
    img[..., :3] += rng.normal(0, 5, (S, S, 1))
    # straw flecks + pitting
    for _ in range(2600):
        x, y = rng.integers(0, S, 2)
        img[y, x, :3] *= rng.uniform(0.7, 1.25)
    return _tex(name, np.clip(img, 0, 255))

def noise_texture(name, base, amp=14, seed=3, streak=False):
    rng = np.random.default_rng(seed); S = 512
    img = np.zeros((S, S, 4), np.float32); img[..., :3] = base; img[..., 3] = 255
    for cells, a in [(8, amp), (32, amp*0.6), (128, amp*0.35)]:
        small = rng.normal(0, a, (cells, cells, 1))
        big = np.kron(small, np.ones((S//cells, S//cells, 1)))
        img[..., :3] += big
    if streak:
        img[..., :3] += (np.sin(np.arange(S)[None, :] * 0.35) * 7)[..., None]
    return _tex(name, np.clip(img, 0, 255))

def frost_texture(name="frost"):
    rng = np.random.default_rng(11); S = 512
    img = np.zeros((S, S, 4), np.float32)
    img[..., :3] = (196, 226, 242); img[..., 3] = 235
    for cells, a in [(16, 26), (64, 16), (256, 9)]:
        small = rng.normal(0, a, (cells, cells, 1))
        img[..., :3] += np.kron(small, np.ones((S//cells, S//cells, 1)))
    # crack lines (random walks)
    for _ in range(46):
        x, y = rng.uniform(0, S, 2); ang = rng.uniform(0, 6.28)
        for _ in range(rng.integers(40, 150)):
            ang += rng.normal(0, 0.35); x += math.cos(ang)*2.2; y += math.sin(ang)*2.2
            xi, yi = int(x) % S, int(y) % S
            img[yi, xi, :3] = (240, 250, 255)
            if rng.random() < 0.4: img[(yi+1) % S, xi, :3] = (150, 190, 220)
    return _tex(name, np.clip(img, 0, 255))

def strata_texture(name="strata"):
    rng = np.random.default_rng(5); S = 512
    bands = [(168, 128, 84), (146, 108, 70), (178, 140, 96), (128, 96, 64),
             (160, 122, 82), (138, 104, 72), (172, 134, 90)]
    img = np.zeros((S, S, 4), np.float32); img[..., 3] = 255
    y = 0
    for i, c in enumerate(bands * 2):
        h = S // 14
        img[y:y+h, :, :3] = c; y += h
    img[..., :3] += rng.normal(0, 10, (S, S, 1))
    for _ in range(700):  # embedded stones
        x, yy = rng.integers(0, S, 2); r = rng.integers(2, 6)
        img[max(yy-r,0):yy+r, max(x-r,0):x+r, :3] *= rng.uniform(0.75, 1.15)
    return _tex(name, np.clip(img, 0, 255))

def wood_texture(name="wood"):
    rng = np.random.default_rng(9); S = 256
    img = np.zeros((S, S, 4), np.float32); img[..., :3] = (122, 86, 54); img[..., 3] = 255
    img[..., :3] += (np.sin(np.arange(S)[:, None] * 0.9 + rng.normal(0, 2, (S, 1))) * 12)[..., None]
    img[..., :3] += rng.normal(0, 7, (S, S, 1))
    return _tex(name, np.clip(img, 0, 255))

TEX_BRICK = brick_texture()
TEX_BRICK_D = brick_texture("mudbrick_dark", (190, 152, 108), (162, 128, 92), seed=13)
TEX_SAND = noise_texture("sand", (224, 196, 150), 6, seed=4)
TEX_EARTH = noise_texture("packed_earth", (202, 170, 124), 7, seed=6)
TEX_STONE = noise_texture("stone", (176, 164, 146), 8, seed=8)
TEX_FROST = frost_texture()
TEX_STRATA = strata_texture()
TEX_WOOD = wood_texture()
TEX_WATER = noise_texture("water", (112, 156, 172), 8, seed=12, streak=True)

def TM(color, tex, rep=(1, 1), rough=0.95, **kw):
    return Material(color=color, roughness=rough, texture=tex, tex_repeat=rep, **kw)

m_brick      = TM("#f0e4d0", TEX_BRICK, (6, 2))
m_brick_dome = TM("#f0e4d0", TEX_BRICK, (5, 2))
m_brick_wall = TM("#f0e4d0", TEX_BRICK, (11, 3))
m_brick_house= TM("#f2e6d2", TEX_BRICK, (3, 2))
m_brick_dark = TM("#e2d2b4", TEX_BRICK_D, (6, 2))
m_sand  = TM("#ffffff", TEX_SAND, (42, 42), 1.0)
m_earth = TM("#ffffff", TEX_EARTH, (10, 10), 1.0)
m_path  = TM("#d8bd92", TEX_EARTH, (2, 10), 1.0)
m_stone = TM("#e8e0d0", TEX_STONE, (7, 3), 0.98)
m_strata= TM("#ffffff", TEX_STRATA, (2, 1), 1.0)
m_wood  = TM("#ffffff", TEX_WOOD, (1, 1), 0.9)
m_dark  = M("#2e241a", 1.0)
m_clay  = M("#a8643c", 0.88); m_clay2 = M("#8f5130", 0.9)
m_rope  = M("#b99a68", 1.0)
m_straw = M("#d9b96a", 1.0)
m_palm_leaf = M("#3f6b2f", 0.95); m_palm_leaf2 = M("#4d7a36", 0.95)
m_trunk = TM("#a98a68", TEX_WOOD, (2, 4), 1.0)
m_water = Material(color="#a9c6d2", roughness=0.10, alpha=0.90, texture=TEX_WATER,
                   tex_repeat=(3, 2), clearcoat=0.6)
m_ice = Material(color="#dff2fb", roughness=0.32, alpha=0.94, texture=TEX_FROST,
                 tex_repeat=(1, 1), clearcoat=0.5, emissive="#9fd4ee", emissive_strength=0.04)
m_ice_core = Material(color="#bfe6f7", roughness=0.45, alpha=0.55,
                      emissive="#8fcbe8", emissive_strength=0.16)
m_ice_edge = Material(color="#f4fcff", roughness=0.25, emissive="#cfeeff",
                      emissive_strength=0.35)
m_sheet = Material(color="#c7dae6", roughness=0.55, alpha=0.0, texture=TEX_FROST,
                   tex_repeat=(4, 2), clearcoat=0.25, emissive="#a8d8f2", emissive_strength=0.05)
m_metal = M("#6a6f75", 0.45, metal=0.75)
m_lantern = Material(color="#ffca7a", emissive="#ffb84e", emissive_strength=1.6, roughness=0.4)
m_moon = Material(color="#eef2f8", emissive="#dfe8f5", emissive_strength=1.15, roughness=1.0)
m_yellow = Material(color="#ffd400", emissive="#ffd400", emissive_strength=1.1, roughness=0.5)

# ---------------------------------------------------------------- geometry helpers
def sector_lathe(profile, a0, a1, seg=10, flip=False, name="sector"):
    """Lathe profile [(r,y)] over angle range; x=r cos a, z=r sin a."""
    pos, norm, uv, idx = [], [], [], []
    for j, (r, y) in enumerate(profile):
        for i in range(seg + 1):
            a = a0 + (a1 - a0) * i / seg
            pos.append((r * math.cos(a), y, r * math.sin(a)))
            norm.append((math.cos(a), 0.2, math.sin(a)))
            uv.append((i / seg, j / max(len(profile) - 1, 1)))
    for j in range(len(profile) - 1):
        for i in range(seg):
            a = j * (seg + 1) + i; b = a + seg + 1
            if flip: idx += [a, a + 1, b, a + 1, b + 1, b]
            else: idx += [a, b, a + 1, a + 1, b, b + 1]
    m = Mesh(np.array(pos, np.float32), np.array(norm, np.float32),
             np.array(uv, np.float32), np.array(idx, np.uint32), name)
    n = np.zeros_like(m.pos)
    tri = m.pos[m.idx.reshape(-1, 3)]
    fn = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    for k in range(3):
        np.add.at(n, m.idx.reshape(-1, 3)[:, k], fn)
    ln = np.linalg.norm(n, axis=1, keepdims=True); ln[ln == 0] = 1
    m.norm = (n / ln).astype(np.float32)
    return m

def annulus(r0, r1, y, seg=36, name="annulus"):
    pos, norm, uv, idx = [], [], [], []
    for i in range(seg + 1):
        a = 2 * math.pi * i / seg
        pos += [(r0 * math.cos(a), y, r0 * math.sin(a)), (r1 * math.cos(a), y, r1 * math.sin(a))]
        norm += [(0, 1, 0)] * 2; uv += [(i / seg, 0), (i / seg, 1)]
    for i in range(seg):
        b = i * 2; idx += [b, b + 2, b + 1, b + 1, b + 2, b + 3]
    return Mesh(np.array(pos, np.float32), np.array(norm, np.float32),
                np.array(uv, np.float32), np.array(idx, np.uint32), name)

def sector_annulus(r0, r1, y, a0, a1, seg=10, name="sector_annulus"):
    pos, norm, uv, idx = [], [], [], []
    for i in range(seg + 1):
        a = a0 + (a1 - a0) * i / seg
        pos += [(r0 * math.cos(a), y, r0 * math.sin(a)), (r1 * math.cos(a), y, r1 * math.sin(a))]
        norm += [(0, 1, 0)] * 2; uv += [(i / seg, 0), (i / seg, 1)]
    for i in range(seg):
        b = i * 2; idx += [b, b + 2, b + 1, b + 1, b + 2, b + 3]
    return Mesh(np.array(pos, np.float32), np.array(norm, np.float32),
                np.array(uv, np.float32), np.array(idx, np.uint32), name)

def disc(r, y, seg=28, name="disc"):
    return annulus(0.001, r, y, seg, name)

def arch_frame(w, h, depth, mat, name="arch"):
    """Door/window surround: two pillars + semicircular arch of tube segments."""
    items = []
    items.append(Item(box(0.22, h, depth), mat, T(-w/2, h/2, 0)))
    items.append(Item(box(0.22, h, depth), mat, T(w/2, h/2, 0)))
    pts = []
    for i in range(9):
        a = math.pi * i / 8
        pts.append((math.cos(a) * w/2, h + math.sin(a) * w/2, 0))
    for a, b in zip(pts, pts[1:]):
        items.append(Item(tube(a, b, 0.13, 7), mat, np.eye(4)))
    return items

_ice_cache = {}
def ice_block(w=0.62, h=0.42, d=0.42, edges=True):
    """Layered translucent-looking ice block, origin at centre."""
    key = (w, h, d, edges)
    if key in _ice_cache:
        return list(_ice_cache[key])
    items = [Item(box(w, h, d), m_ice, np.eye(4)),
             Item(box(w*0.8, h*0.72, d*0.8), m_ice_core, np.eye(4), cast_shadow=False)]
    if edges:
        x, y, z = w/2, h/2, d/2
        corners = [(sx*x, sy*y, sz*z) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
        for i, a in enumerate(corners):
            for b in corners[i+1:]:
                if sum(1 for k in range(3) if a[k] != b[k]) == 1:
                    items.append(Item(tube(a, b, 0.016, 5), m_ice_edge, np.eye(4), cast_shadow=False))
    _ice_cache[key] = items
    return list(items)

def place(items, matrix):
    return [Item(it.mesh, it.material, matrix @ it.matrix, cast_shadow=it.cast_shadow)
            for it in items]

_vessel_mesh = None
def vessel(s=1.0, mat=m_clay):
    global _vessel_mesh
    if _vessel_mesh is None:
        prof = [(0.02, 0), (0.20, 0.03), (0.30, 0.22), (0.27, 0.44), (0.16, 0.58), (0.19, 0.68)]
        _vessel_mesh = lathe(prof, 16)
    return [Item(_vessel_mesh, mat, S(s)),
            Item(cyl(0.15, 0.15, 0.03, 14), m_water, T(0, 0.64*s, 0) @ S(s), cast_shadow=False)]

_arrow_meshes = None
def colored_arrow(p_from, p_to, mat, scale=1.0):
    global _arrow_meshes
    if _arrow_meshes is None:
        _arrow_meshes = (cyl(0.04, 0.04, 1.0, 9), cyl(0.12, 0.001, 0.32, 11))
    shaft, head = _arrow_meshes
    p_from, p_to = np.asarray(p_from, float), np.asarray(p_to, float)
    d = p_to - p_from; L = np.linalg.norm(d); d = d / max(L, 1e-9)
    head_len = 0.32 * scale; shaft_len = max(L - head_len, 0.05)
    up = np.array([0, 1, 0]) if abs(d[1]) < 0.95 else np.array([1, 0, 0])
    x = np.cross(up, d); x /= np.linalg.norm(x); z = np.cross(d, x)
    R = np.eye(4); R[:3, 0] = x; R[:3, 1] = d; R[:3, 2] = z
    return [Item(shaft, mat, T(*p_from) @ R @ S(scale, shaft_len, scale), cast_shadow=False),
            Item(head, mat, T(*(p_from + d * shaft_len)) @ R @ S(scale), cast_shadow=False)]

m_arrow_heat = Material(color="#ff8a3c", emissive="#ff7a26", emissive_strength=1.0, alpha=0.92)
m_arrow_cool = Material(color="#7fd0f2", emissive="#54b8e8", emissive_strength=0.9, alpha=0.9)

# ---------------------------------------------------------------- world layout
YK = np.array([0.0, 0.0, -7.0])          # yakhchal centre
BASIN = np.array([0.0, 0.0, 5.5])        # freezing basin centre (11 x 5 m)
WALL_Z = 10.6                            # shade wall, south of basin, E-W
CUT_A0, CUT_A1 = -0.20, 1.75             # cutaway sector (E..S, facing camera)
DRUM_PROFILE = [(5.62, 0.0), (5.56, 1.1), (5.48, 2.2), (5.38, 3.4)]
DOME_PROFILE = [(5.38, 3.4), (5.22, 4.15), (4.88, 5.05), (4.34, 5.95), (3.62, 6.8),
                (2.78, 7.55), (1.88, 8.18), (1.02, 8.68), (0.38, 9.02), (0.10, 9.22)]
NSECT = 12

def in_cut(a):
    return CUT_A0 <= a <= CUT_A1

def yakhchal_sectors():
    """Returns (static_items, cut_groups) where cut_groups = [(angle_mid, items)]."""
    static, cut_groups = [], []
    for s in range(NSECT):
        a0 = -math.pi + s * 2 * math.pi / NSECT
        a1 = a0 + 2 * math.pi / NSECT
        amid = (a0 + a1) / 2
        # normalise amid to [-pi, pi] for cut test (cut range is within)
        items = []
        items.append(Item(sector_lathe(DRUM_PROFILE, a0, a1, 7), m_brick, T(*YK)))
        items.append(Item(sector_lathe(DOME_PROFILE, a0, a1, 7), m_brick_dome, T(*YK)))
        # brick course rings on drum + dome base
        for (r, y, hh) in [(5.66, 1.08, 0.14), (5.52, 2.18, 0.14), (5.44, 3.34, 0.20),
                           (4.96, 4.98, 0.13), (3.72, 6.72, 0.12)]:
            items.append(Item(sector_lathe([(r, y), (r, y + hh)], a0, a1, 7), m_brick_dark, T(*YK)))
        if in_cut(amid):
            cut_groups.append((amid, items))
        else:
            static += items
    # buttresses on non-cut side
    for k in range(10):
        a = k * 2 * math.pi / 10 + 0.31
        if in_cut(a) or abs(a - math.pi/2) < 0.4:
            continue
        x, z = YK[0] + 5.75 * math.cos(a), YK[2] + 5.75 * math.sin(a)
        static.append(Item(box(0.85, 3.3, 0.7), m_brick_dark,
                           T(x, 1.65, z) @ RY(-a + math.pi/2) @ RX(0.0)))
        static.append(Item(cyl(0.62, 0.02, 0.8, 4), m_brick_dark,
                           T(x, 3.3, z) @ RY(-a + math.pi/4)))
    # finial + vents (upper dome, non-cut angles)
    static.append(Item(sphere(0.30, 12, 9), m_brick_dark, T(YK[0], 9.38, YK[2])))
    static.append(Item(cyl(0.16, 0.02, 0.55, 10), m_clay2, T(YK[0], 9.55, YK[2])))
    for k in range(8):
        a = k * math.pi / 4 + 0.2
        if in_cut(a):
            continue
        r, y = 4.55, 5.55
        x, z = YK[0] + r * math.cos(a), YK[2] + r * math.sin(a)
        static.append(Item(box(0.34, 0.62, 0.10), m_dark,
                           T(x, y, z) @ RY(-a + math.pi/2) @ RX(-0.42)))
    # inner dome surface (revealed by cutaway)
    inner = [(r - 0.55, y - 0.12) for r, y in DRUM_PROFILE + DOME_PROFILE[1:]]
    static.append(Item(sector_lathe(inner, -math.pi, math.pi, 40, flip=True),
                       m_brick_dark, T(*YK), cast_shadow=False))
    # interior floor annulus around pit mouth
    static.append(Item(annulus(3.65, 4.95, 0.07, 40), m_stone, T(*YK), cast_shadow=False))
    return static, cut_groups

def door_group():
    """Arched south doorway; slides with cutaway sector."""
    items = []
    dz = YK[2] + 5.55
    items += place(arch_frame(1.5, 2.15, 0.35, m_brick_dark), T(0, 0, dz))
    items.append(Item(box(1.34, 2.5, 0.10), m_dark, T(0, 1.25, dz - 0.16)))
    # wooden door, half open
    items.append(Item(box(0.62, 2.3, 0.07), m_wood, T(-0.55, 1.15, dz + 0.10) @ RY(0.55)))
    items.append(Item(box(0.62, 2.3, 0.07), m_wood, T(0.34, 1.15, dz - 0.05) @ RY(-0.12)))
    for yy in (0.55, 1.15, 1.75):
        items.append(Item(box(1.28, 0.09, 0.05), m_metal, T(0, yy, dz + 0.03)))
    # steps
    items.append(Item(box(2.2, 0.16, 0.8), m_stone, T(0, 0.08, dz + 0.55)))
    items.append(Item(box(1.8, 0.16, 0.55), m_stone, T(0, 0.24, dz + 0.32)))
    return items

def chamber_items():
    """Underground pit + earth section (SE sector removed)."""
    items = []
    # earth body around pit, cut sector omitted
    items.append(Item(sector_lathe([(7.65, -4.9), (7.65, 0.02)], CUT_A1, CUT_A0 + 2*math.pi, 44),
                      m_strata, T(*YK), cast_shadow=False))
    # radial cut faces (soil strata) at both sector boundaries
    for a in (CUT_A0, CUT_A1):
        cx, cz = YK[0] + 5.65 * math.cos(a), YK[2] + 5.65 * math.sin(a)
        items.append(Item(box(4.0, 4.9, 0.08), m_strata,
                          T(cx, -2.45, cz) @ RY(-a), cast_shadow=False))
    # chamber inner wall (thick mud-brick, seen from inside) + floor
    items.append(Item(sector_lathe([(3.72, -3.85), (3.72, 0.10)], -math.pi, math.pi, 40, flip=True),
                      m_brick_dark, T(*YK), cast_shadow=False))
    items.append(Item(disc(3.75, -3.85, 36), m_stone, T(*YK), cast_shadow=False))
    # wall-thickness ring at pit mouth (shows ~1.2 m of masonry)
    items.append(Item(annulus(3.72, 4.95, 0.10, 40), m_stone, T(*YK), cast_shadow=False))
    # stacked stored ice with straw layers (west/north side, visible in section)
    rng = np.random.default_rng(21)
    stack_spots = [(-2.2, -1.2), (-2.3, 0.1), (-1.1, -2.2), (0.2, -2.5), (-2.4, 1.3),
                   (1.3, -2.2), (-0.9, 2.4)]
    for (sx, sz) in stack_spots:
        layers = int(rng.integers(3, 6))
        for li in range(layers):
            y = -3.85 + 0.24 + li * 0.52
            rot = rng.uniform(-0.09, 0.09)
            items += place(ice_block(0.95, 0.44, 0.70, edges=False),
                           T(YK[0] + sx, y, YK[2] + sz) @ RY(rot))
            items.append(Item(box(1.0, 0.07, 0.75), m_straw,
                              T(YK[0] + sx, y + 0.26, YK[2] + sz) @ RY(rot), cast_shadow=False))
    # descending steps along east wall of pit
    for i in range(7):
        a = 0.55 + i * 0.16
        x, z = YK[0] + 3.15 * math.cos(a), YK[2] + 3.15 * math.sin(a)
        items.append(Item(box(0.85, 0.18, 0.5), m_stone,
                          T(x, -0.35 - i * 0.5, z) @ RY(-a), cast_shadow=False))
    # lantern inside chamber
    items.append(Item(sphere(0.13, 10, 8), m_lantern,
                      T(YK[0] - 1.6, -1.15, YK[2] - 1.9), cast_shadow=False))
    items.append(Item(tube((YK[0]-1.6, -0.1, YK[2]-1.9), (YK[0]-1.6, -1.05, YK[2]-1.9), 0.02, 5),
                      m_rope, np.eye(4), cast_shadow=False))
    return items

def platform_sectors():
    """Courtyard paving disc sectors; SE sectors slide with cutaway."""
    static, cut = [], []
    for s in range(NSECT):
        a0 = -math.pi + s * 2 * math.pi / NSECT
        a1 = a0 + 2 * math.pi / NSECT
        amid = (a0 + a1) / 2
        items = [Item(sector_annulus(0.01, 12.6, -0.03, a0, a1, 7), m_earth, T(*YK),
                      cast_shadow=False),
                 Item(sector_annulus(0.01, 7.75, 0.035, a0, a1, 7), m_earth, T(*YK),
                      cast_shadow=False)]
        if in_cut(amid):
            cut.append((amid, items))
        else:
            static += items
    return static, cut

def basin_items():
    items = []
    bx, bz = BASIN[0], BASIN[2]
    # rim walls (mud-brick) with stone coping
    for (w, d, x, z) in [(11.8, 0.55, bx, bz - 2.78), (11.8, 0.55, bx, bz + 2.78),
                         (0.55, 5.0, bx - 5.62, bz), (0.55, 5.0, bx + 5.62, bz)]:
        items.append(Item(box(w, 0.62, d), m_brick_house, T(x, 0.31, z)))
        items.append(Item(box(w + 0.12, 0.10, d + 0.12), m_stone, T(x, 0.66, z)))
    # basin floor (dark wet earth under water)
    items.append(Item(box(11.0, 0.10, 5.0), M("#5d4c36", 1.0), T(bx, 0.05, bz), cast_shadow=False))
    # divider bunds making shallow cells (typical of freezing pools)
    for dx in (-2.75, 0.0, 2.75):
        items.append(Item(box(0.28, 0.34, 5.0), m_brick_dark, T(bx + dx, 0.17, bz)))
    return items

def shade_wall_items():
    items = []
    items.append(Item(box(17.5, 6.3, 0.95), m_brick_wall, T(0, 3.15, WALL_Z)))
    items.append(Item(box(17.9, 0.32, 1.25), m_brick_dark, T(0, 6.45, WALL_Z)))   # coping
    items.append(Item(box(17.7, 0.5, 1.2), m_stone, T(0, 0.25, WALL_Z)))          # plinth
    for i in range(7):  # buttresses both faces
        x = -7.8 + i * 2.6
        items.append(Item(box(0.8, 5.4, 0.75), m_brick_dark, T(x, 2.7, WALL_Z + 0.8)))
        items.append(Item(box(0.8, 5.4, 0.75), m_brick_dark, T(x, 2.7, WALL_Z - 0.8)))
        items.append(Item(cyl(0.55, 0.02, 0.7, 4), m_brick_dark,
                          T(x, 5.4, WALL_Z + 0.8) @ RY(math.pi/4)))
    # small arched niches on north face
    for x in (-5.2, 0.0, 5.2):
        items += place(arch_frame(0.8, 1.5, 0.18, m_brick_dark), T(x, 0.5, WALL_Z - 0.52) @ RY(math.pi))
        items.append(Item(box(0.66, 1.85, 0.08), m_dark, T(x, 1.42, WALL_Z - 0.50)))
    return items

def channel_items():
    """Water channel from west into basin, stone-lined."""
    items = []
    z = BASIN[2]
    items.append(Item(box(11.5, 0.34, 0.34), m_stone, T(-11.4, 0.17, z - 0.62)))
    items.append(Item(box(11.5, 0.34, 0.34), m_stone, T(-11.4, 0.17, z + 0.62)))
    items.append(Item(box(11.5, 0.08, 0.95), M("#5d4c36", 1.0), T(-11.4, 0.04, z), cast_shadow=False))
    # sluice gate boards at basin entry
    items.append(Item(box(0.10, 0.75, 0.5), m_wood, T(-5.95, 0.42, z - 0.3)))
    items.append(Item(box(0.10, 0.75, 0.5), m_wood, T(-5.95, 0.42, z + 0.3)))
    items.append(Item(box(0.12, 0.14, 1.25), m_wood, T(-5.95, 0.85, z)))
    # small aqueduct supports further west
    for x in (-15.5, -13.5):
        items.append(Item(box(0.5, 0.7, 1.5), m_brick_dark, T(x, 0.35, z)))
    return items

def persian_house(x, z, rot=0.0, s=1.0, mat=m_brick_house, dome=True):
    items = []; base = T(x, 0, z) @ RY(rot) @ S(s)
    items.append(Item(box(5.6, 2.9, 5.0), mat, base @ T(0, 1.45, 0)))
    items.append(Item(box(6.0, 0.30, 5.4), m_brick_dark, base @ T(0, 3.02, 0)))  # parapet slab
    if dome:
        prof = [(2.05, 0), (1.95, 0.5), (1.62, 1.05), (1.12, 1.5), (0.55, 1.82), (0.08, 2.0)]
        items.append(Item(lathe(prof, 22), mat, base @ T(-0.9, 3.12, -0.4)))
        items.append(Item(sphere(0.16, 10, 8), m_clay2, base @ T(-0.9, 5.2, -0.4)))
    # arched door + windows on +z face
    items += place(arch_frame(0.95, 1.7, 0.22, m_brick_dark), base @ T(1.1, 0, 2.52))
    items.append(Item(box(0.82, 2.05, 0.09), m_wood, base @ T(1.1, 1.02, 2.53)))
    for wx in (-1.7, -0.2):
        items += place(arch_frame(0.62, 0.95, 0.18, m_brick_dark), base @ T(wx, 1.15, 2.52))
        items.append(Item(box(0.52, 1.2, 0.08), m_dark, base @ T(wx, 1.72, 2.53)))
    # protruding roof beams (traditional)
    for i in range(6):
        items.append(Item(tube((-2.5 + i * 1.0, 2.78, 2.3), (-2.5 + i * 1.0, 2.78, 3.05), 0.07, 7),
                          m_wood, base))
    # courtyard wall fragment + pots
    items.append(Item(box(4.6, 1.15, 0.3), mat, base @ T(-0.4, 0.58, 4.3)))
    items += place(vessel(0.9), base @ T(2.3, 0, 3.4))
    items += place(vessel(0.7, m_clay2), base @ T(-2.4, 0, 3.2))
    return items

def palm(x, z, h=5.6, seed=0, sway=0.0):
    rng = np.random.default_rng(seed); items = []
    lean = rng.uniform(0.3, 0.8); la = rng.uniform(0, 6.28)
    pts = [(x, 0, z)]
    for i in range(1, 6):
        f = i / 5
        pts.append((x + math.cos(la) * lean * f * f, h * f, z + math.sin(la) * lean * f * f))
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        items.append(Item(tube(a, b, 0.20 - i * 0.02, 8), m_trunk, np.eye(4)))
        items.append(Item(cyl(0.23 - i * 0.02, 0.23 - i * 0.02, 0.10, 8), m_trunk,
                          T(a[0], a[1] + 0.06, a[2])))
    top = pts[-1]
    for k in range(14):
        a = k / 14 * 2 * math.pi + rng.uniform(-0.12, 0.12)
        droop = rng.uniform(0.45, 0.85)
        # frond: 3-segment bent tapered strip
        p0 = np.array(top) + np.array([0, 0.15, 0])
        d = np.array([math.cos(a), 0, math.sin(a)])
        p1 = p0 + d * 0.95 + np.array([0, 0.38, 0])
        p2 = p0 + d * 1.75 + np.array([0, 0.38 - droop * 0.70, 0])
        p3 = p0 + d * 2.40 + np.array([0, 0.38 - droop * 1.55, 0])
        for (pa, pb, wdt) in [(p0, p1, 0.21), (p1, p2, 0.17), (p2, p3, 0.11)]:
            mid = (pa + pb) / 2; seg = pb - pa; L = np.linalg.norm(seg)
            pitch = math.atan2(-seg[1], math.hypot(seg[0], seg[2]))
            items.append(Item(box(L, 0.025, wdt), m_palm_leaf if k % 2 else m_palm_leaf2,
                              T(*mid) @ RY(-a) @ RZ(pitch + sway)))
    for k in range(3):  # date clusters
        a = rng.uniform(0, 6.28)
        items.append(Item(sphere(0.20, 8, 7), M("#c07a2e", 0.9),
                          T(top[0] + 0.35 * math.cos(a), top[1] - 0.28, top[2] + 0.35 * math.sin(a))
                          @ S(1, 1.5, 1)))
    return items

def build_static():
    items = []
    # ground pieces around yakhchal rect hole (x +-7.7, z -14.7..0.7)
    for (w, d, x, z) in [(150, 55.3, 0, -42.35), (150, 69.3, 0, 35.35),
                         (67.3, 15.4, -41.35, -7.0), (67.3, 15.4, 41.35, -7.0)]:
        items.append(Item(plane(w, d), m_sand, T(x, 0, z), cast_shadow=False))
    # pathways: door->basin, east street, south walkway
    items.append(Item(plane(3.0, 7.5), m_path, T(1.2, 0.045, 1.6), cast_shadow=False))
    items.append(Item(plane(3.2, 26), m_path, T(10.5, 0.045, 2.0), cast_shadow=False))
    items.append(Item(plane(19, 2.2), m_path, T(0, 0.045, 9.45), cast_shadow=False))
    items.append(Item(plane(16, 2.6), m_path, T(-13, 0.045, 5.5), cast_shadow=False))
    yk_static, _ = yakhchal_sectors()
    items += yk_static
    items += chamber_items()
    plat_static, _ = platform_sectors()
    items += plat_static
    items += basin_items() + shade_wall_items() + channel_items()
    # houses (east / west / north clusters)
    spots = [(15.5, -3, -0.5, 1.0), (17, 6.5, -0.9, 0.92), (13.5, -12, -0.25, 1.05),
             (-15, -4, 0.55, 1.0), (-16.5, 8, 0.95, 0.9), (-13, -13, 0.3, 1.05),
             (8.5, -18.5, -0.1, 0.95), (-8, -19, 0.15, 1.0), (20, -11, -0.6, 0.9),
             (-20.5, -10, 0.7, 0.92)]
    for i, (x, z, rot, s) in enumerate(spots):
        items += persian_house(x, z, rot, s, dome=(i % 3 != 2))
    for i, (x, z) in enumerate([(14.5, 11.5), (-11, 10.5), (12.5, -7.5), (-12.5, -8),
                                (7.5, 14.5), (-8.5, 14), (18.5, 1.5), (-18, 2.5)]):
        items += palm(x, z, 5.2 + 0.5 * (i % 3), seed=i * 3 + 1)
    # clay vessels, baskets, tools resting by basin/door
    for (x, z, s) in [(6.6, 8.9, 1.0), (7.2, 8.4, 0.8), (-6.8, 8.8, 0.9), (2.6, -0.6, 1.0),
                      (-2.8, -0.8, 0.85), (9.2, 3.2, 0.9)]:
        items += place(vessel(s), T(x, 0, z))
    # stacked harvested blocks near basin north edge (morning scene dressing, always present)
    for i, (x, z, ry) in enumerate([(4.6, 1.9, 0.1), (4.6, 1.9, -0.06), (5.7, 2.0, 0.2),
                                    (-4.8, 2.0, 0.05)]):
        y = 0.24 + (0.5 if i == 1 else 0)
        items += place(ice_block(0.95, 0.46, 0.68), T(x, y, z) @ RY(ry))
        items.append(Item(box(1.05, 0.08, 0.78), m_straw, T(x, y - 0.27, z) @ RY(ry)))
    # distant displaced mountains + dunes
    m_mtn = Material(color="#96795c", roughness=1.0,
                     texture=env_assets.mountain_texture(), tex_repeat=(3, 1))
    for i, (x, z, r, h) in enumerate([(-42, -58, 34, 13), (-8, -66, 40, 16), (32, -60, 34, 12.5),
                                      (62, -32, 28, 10), (-62, -30, 28, 10), (66, 16, 26, 8),
                                      (-66, 18, 26, 8)]):
        for mesh, _m in env_assets.make_mountain(seed=i * 2 + 1, radius=r, height=h):
            items.append(Item(mesh, m_mtn, T(x, -0.5, z), cast_shadow=False))
    for i, (x, z, r, h) in enumerate([(-30, 34, 26, 5.5), (28, 38, 30, 6.5), (0, 52, 38, 8),
                                      (44, 26, 22, 5), (-44, 24, 22, 5)]):
        items.append(Item(sphere(1.0, 20, 12), m_sand, T(x, -h * 0.55, z) @ S(r, h, r * 0.7),
                          cast_shadow=False))
    # rocks + dry shrubs
    rng = np.random.default_rng(31)
    for i in range(26):
        x, z = rng.uniform(-26, 26), rng.uniform(-22, 22)
        if abs(x) < 11 and -16 < z < 13:
            continue
        s = rng.uniform(0.25, 0.8)
        items.append(Item(sphere(1.0, 9, 7), m_stone, T(x, s * 0.3, z) @ S(s, s * 0.65, s)))
    return merge_items(items)

EARTH_PLUG = [Item(sector_lathe([(7.66, -4.9), (7.66, 0.02)], CUT_A0, CUT_A1, 16),
                   m_strata, T(*YK), cast_shadow=False),
              Item(sector_annulus(0.01, 7.7, 0.045, CUT_A0, CUT_A1, 16),
                   m_earth, T(*YK), cast_shadow=False)]
STATIC = build_static()
_, CUT_GROUPS = yakhchal_sectors()
_, PLAT_CUT = platform_sectors()
DOOR = door_group()
human_m = Human("male", tint=(1.06, 0.94, 0.80))
human_f = Human("female", tint=(1.05, 0.93, 0.82))

# ---------------------------------------------------------------- people
ROBES = {"blue": M("#33506e", 0.95), "maroon": M("#6e2f35", 0.95), "ochre": M("#b07a35", 0.95),
         "brown": M("#6b4a30", 0.95), "cream": M("#d9c9a8", 0.95), "teal": M("#2f5f5a", 0.95),
         "plum": M("#5a3a5e", 0.95), "rust": M("#9a4a2e", 0.95)}
_robe_mesh = lathe([(0.38, 0.04), (0.355, 0.32), (0.31, 0.62), (0.265, 0.86),
                    (0.275, 1.02), (0.235, 1.12), (0.13, 1.19)], 18)
_sash_mesh = lathe([(0.27, 0.0), (0.30, 0.055), (0.27, 0.11)], 18)

def person(kind, pos, rot, walk_t, phase=0.0, robe="brown", headwear=None, pitch=0.0):
    """GLB human + historical robe/headwear. Forward = +Z rotated by rot."""
    h = human_m if kind == "male" else human_f
    scale = 1.15 if kind == "male" else 0.95
    pos = np.asarray(pos, float)
    items = h.items(tuple(pos), rot_y=rot, t=walk_t, phase=phase, scale=scale)
    if pitch:
        lean = T(*pos) @ RY(rot) @ RX(pitch) @ RY(-rot) @ T(*(-pos))
        items = [Item(it.mesh, it.material, lean @ it.matrix, cast_shadow=it.cast_shadow)
                 for it in items]
    bob = 0.025 * math.sin((walk_t + phase) * 2 * math.pi * 2)
    fwd = np.array([math.sin(rot), 0, math.cos(rot)])
    robe_mat = ROBES[robe]
    sy = scale if kind == "male" else 1.16
    items.append(Item(_robe_mesh, robe_mat,
                      T(*(pos + np.array([0, bob * 0.4, 0]))) @ RY(rot) @ RX(pitch)
                      @ S(scale, sy, scale)))
    waist = pos + fwd * math.sin(pitch) * 0.86 * sy + np.array([0, 0.86 * sy * math.cos(pitch), 0])
    items.append(Item(_sash_mesh, m_clay2, T(*waist) @ RY(rot) @ RX(pitch) @ S(scale, sy, scale)))
    head_y = (1.56 if kind == "male" else 1.52)
    head = pos + fwd * math.sin(pitch) * head_y + np.array([0, head_y * math.cos(pitch) + bob, 0])
    if headwear == "turban":
        items.append(Item(sphere(0.148, 14, 10), M("#e6dcc4", 0.95),
                          T(*(head + np.array([0, 0.088, 0]))) @ RY(rot) @ S(1, 0.68, 1)))
        items.append(Item(cyl(0.148, 0.158, 0.075, 14), M("#d8c9a8", 0.95),
                          T(*(head + np.array([0, 0.012, 0]))) @ RY(rot)))
    elif headwear == "cap":
        items.append(Item(sphere(0.152, 14, 10), M("#7a5a3a", 0.95),
                          T(*(head + np.array([0, 0.05, 0]))) @ RY(rot) @ S(1, 0.72, 1)))
    elif headwear == "scarf":
        items.append(Item(sphere(0.162, 14, 10), M("#a83e4e", 0.95),
                          T(*(head + fwd * 0.01 + np.array([0, 0.04, 0]))) @ RY(rot) @ S(1, 0.95, 1.02)))
        items.append(Item(box(0.26, 0.44, 0.04), M("#a83e4e", 0.95),
                          T(*(head - fwd * 0.15 + np.array([0, -0.26, 0]))) @ RY(rot) @ RX(0.10)))
    return items

def path_at(points, t, t0, t1):
    """Position/heading along polyline with smoothstep easing. points=[(x,z)...]"""
    f = seg(t, t0, t1)
    pts = [np.array([p[0], 0, p[1]], float) for p in points]
    segs = [np.linalg.norm(b - a) for a, b in zip(pts, pts[1:])]
    total = sum(segs); dist = f * total; acc = 0
    for (a, b), L in zip(zip(pts, pts[1:]), segs):
        if acc + L >= dist or L == segs[-1]:
            local = clamp01((dist - acc) / max(L, 1e-9))
            p = a + (b - a) * local
            d = (b - a) / max(L, 1e-9)
            return p, math.atan2(d[0], d[2])
        acc += L
    return pts[-1], 0.0

def held(pos, rot, fwd_dist, y):
    fwd = np.array([math.sin(rot), 0, math.cos(rot)])
    return np.asarray(pos, float) + fwd * fwd_dist + np.array([0, y, 0])

def pick_tool():
    items = [Item(tube((0, 0, 0), (0, 0.85, 0.12), 0.03, 7), m_wood, np.eye(4)),
             Item(box(0.07, 0.10, 0.52), m_metal, T(0, 0.88, 0.12) @ RX(0.25)),
             Item(cyl(0.001, 0.045, 0.30, 7), m_metal, T(0, 0.80, 0.42) @ RX(1.15)),
             Item(cyl(0.001, 0.045, 0.26, 7), m_metal, T(0, 0.84, -0.16) @ RX(-1.9))]
    return items

# ---------------------------------------------------------------- environment / seasons
def _env(sun, sun_col, sky_top, sky_hor, amb, gnd, fog, fog_d, expo):
    return dict(sun=np.array(sun, float), sun_col=np.array(sun_col, float),
                sky_top=np.array(sky_top, float), sky_hor=np.array(sky_hor, float),
                amb=np.array(amb, float), gnd=np.array(gnd, float),
                fog=np.array(fog, float), fog_d=fog_d, expo=expo)

def _c(hexs, k=1.0):
    return np.array(hex_color(hexs)) * k

ENV_SUMMER = _env((0.38, 0.92, 0.42), _c("#fff0d4", 3.6), _c("#2f6cb8", 1.28), _c("#f2d9ae", 1.10),
                  _c("#a8c8e8", 0.50), _c("#c9a878", 0.45), _c("#eedcb8"), 0.0045, 1.15)
ENV_WINTER = _env((0.52, 0.60, 0.62), _c("#ffe8c8", 3.0), _c("#4a84c0", 1.22), _c("#e8e4d2", 1.05),
                  _c("#a4c2e0", 0.46), _c("#bfae90", 0.40), _c("#e2ddca"), 0.005, 1.10)
ENV_MORNING = _env((0.34, 0.50, 0.80), _c("#ffd9a8", 3.3), _c("#4d86c2", 1.25), _c("#f6dcae", 1.12),
                   _c("#a8c4e2", 0.47), _c("#c2a87e", 0.42), _c("#ecd9b4"), 0.005, 1.12)
ENV_NIGHT = _env((-0.48, 0.74, -0.42), _c("#b9d2f2", 1.0), _c("#0d2142", 1.15), _c("#2a4a75", 1.05),
                 _c("#4a6ea3", 0.50), _c("#35425a", 0.40), _c("#1a2c47"), 0.004, 1.05)
ENV_KEYS = [(0, ENV_SUMMER), (7.5, ENV_SUMMER), (11, ENV_WINTER), (13.5, ENV_NIGHT),
            (19.5, ENV_NIGHT), (22, ENV_MORNING), (36.5, ENV_MORNING), (40, ENV_SUMMER),
            (45, ENV_SUMMER)]

def apply_env(env, t):
    for (t0, e0), (t1, e1) in zip(ENV_KEYS, ENV_KEYS[1:]):
        if t0 <= t <= t1:
            f = smooth(clamp01((t - t0) / max(t1 - t0, 1e-9)))
            break
    else:
        e0 = e1 = ENV_KEYS[-1][1]; f = 0
    def L(k): return e0[k] * (1 - f) + e1[k] * f
    sun = L("sun"); env.sun_dir = sun / np.linalg.norm(sun)
    env.sun_color = tuple(L("sun_col")); env.sky_top = tuple(L("sky_top"))
    env.sky_horizon = tuple(L("sky_hor")); env.sky_ambient = tuple(L("amb"))
    env.ground_ambient = tuple(L("gnd")); env.fog_color = tuple(L("fog"))
    env.fog_density = float(e0["fog_d"] * (1 - f) + e1["fog_d"] * f)
    env.exposure = float(e0["expo"] * (1 - f) + e1["expo"] * f)
    env.shadow_radius = 21.0; env.shadow_strength = 0.97
    env.bloom_strength = 0.42; env.vignette = 0.30
    return env

ENV = Environment()

CAM = CamPath([
 (0.0, (17.5, 11.5, 17.5), (2.0, 1.6, -2.0)),
 (2.2, (12.8, 6.8, 13.5), (6.5, 1.3, 2.6)),
 (5.0, (9.9, 3.3, 10.6), (6.5, 1.25, 5.1)),
 (7.0, (15.8, 7.6, 9.5), (0.0, 3.2, -3.5)),
 (9.5, (16.8, 7.8, 10.5), (-2.0, 1.0, 3.2)),
 (12.0, (12.5, 4.6, 11.5), (-1.0, 0.8, 5.3)),
 (14.5, (8.6, 2.5, 9.6), (-1.6, 0.55, 5.2)),
 (17.5, (6.2, 1.9, 9.0), (-2.4, 0.6, 5.0)),
 (20.5, (7.8, 2.8, 8.6), (-1.0, 0.7, 5.2)),
 (22.5, (9.8, 3.4, 2.2), (0.8, 0.8, 5.4)),
 (25.0, (7.6, 2.7, -0.6), (2.4, 1.0, 2.9)),
 (28.0, (6.9, 2.7, 3.4), (0.2, 1.3, -1.2)),
 (30.5, (14.8, 6.8, 5.2), (0.0, -1.1, -7.0)),
 (34.0, (15.6, 7.4, 3.4), (0.0, -1.2, -7.0)),
 (37.5, (14.2, 6.4, 5.6), (0.0, -0.7, -6.6)),
 (39.5, (8.8, 3.2, 4.6), (2.2, 1.2, -0.4)),
 (41.5, (8.7, 2.6, 6.4), (5.5, 1.05, 1.7)),
 (42.6, (10.5, 4.2, 9.5), (4.2, 1.1, 0.8)),
 (45.0, (17.5, 12.5, 19.5), (0.0, 2.0, -3.5)),
])

def night_f(t):
    return seg(t, 11.5, 13.5) * (1 - seg(t, 19.5, 21.5))

def scene(t):
    apply_env(ENV, t)
    items = list(STATIC)
    labels = []
    particles = []
    nf = night_f(t)

    # ---- cutaway sectors slide out 28.5-31, return 37-39.5
    cut_f = seg(t, 28.5, 31.0) * (1 - seg(t, 37.0, 39.5))
    swing = T(*YK) @ RY(1.62 * cut_f) @ T(*(-YK)) @ T(0, 0.35 * cut_f, 0)
    for amid, group in CUT_GROUPS:
        items += place(group, swing)
    for amid, group in PLAT_CUT:
        items += place(group, T(0, -5.2 * cut_f, 0))
    items += place(EARTH_PLUG, T(0, -5.2 * cut_f, 0))
    items += place(DOOR, swing)
    if cut_f > 0.55:  # golden outline on wall-thickness cut faces
        for a in (CUT_A0, CUT_A1):
            for r in (4.95, 5.60):
                x, z = YK[0] + r * math.cos(a), YK[2] + r * math.sin(a)
                items.append(Item(tube((x, 0.05, z), (x, 3.4, z), 0.045, 7), m_yellow,
                                  np.eye(4), cast_shadow=False))
            x0, z0 = YK[0] + 3.72 * math.cos(a), YK[2] + 3.72 * math.sin(a)
            x1, z1 = YK[0] + 7.6 * math.cos(a), YK[2] + 7.6 * math.sin(a)
            items.append(Item(tube((x0, 0.08, z0), (x1, 0.08, z1), 0.045, 7), m_yellow,
                              np.eye(4), cast_shadow=False))

    # ---- basin water + ice sheet
    fill_f = seg(t, 7.0, 12.0)
    freeze_f = seg(t, 13.0, 20.5)
    melt_f = seg(t, 37.5, 40.0)          # summer: basin dry again
    water_y = 0.14 + 0.17 * fill_f
    if t > 6.5 and melt_f < 1:
        wm = m_water
        items.append(Item(plane(10.9, 4.9), wm, T(BASIN[0], water_y, BASIN[2]),
                          cast_shadow=False, uv_offset=(t * 0.015, 0)))
        # channel water flowing in
        items.append(Item(plane(11.5, 0.92), wm, T(-11.4, 0.20, BASIN[2]),
                          cast_shadow=False, uv_offset=(t * 0.25, 0)))
    if freeze_f > 0.01 and melt_f < 1:
        m_sheet.alpha = 0.94 * freeze_f * (1 - melt_f)
        sx = 0.30 + 0.70 * freeze_f; sz = 0.35 + 0.65 * freeze_f
        items.append(Item(box(10.9, 0.10, 4.9), m_sheet,
                          T(BASIN[0], water_y + 0.045, BASIN[2]) @ S(sx, 1, sz),
                          cast_shadow=False))
        # frosty edge rim + crystal sparkle points
        if nf > 0.3:
            rng = np.random.default_rng(4)
            for i in range(36):
                f = (t * 0.5 + i / 36) % 1.0
                px = rng.uniform(-5, 5) * sx; pz = BASIN[2] + rng.uniform(-2.2, 2.2) * sz
                particles.append(((px, water_y + 0.16, pz), 0.032,
                                  (0.85, 0.95, 1.0, 0.55 * nf * (1 - f))))
    # harvested cut lines + separated blocks on ice (morning)
    if 20.8 < t < 37:
        for dx in (-0.6, 0.55, 1.7):
            items.append(Item(box(0.045, 0.03, 4.4), M("#7fb8d4", 0.5),
                              T(dx, water_y + 0.11, BASIN[2]), cast_shadow=False))
        for (x, z, ry) in [(1.15, 4.1, 0.08), (1.15, 6.9, -0.05), (-1.9, 5.0, 0.12)]:
            items += place(ice_block(0.95, 0.40, 0.85), T(x, water_y + 0.30, z) @ RY(ry))

    # ---- lanterns (winter dusk/night/morning)
    if nf > 0.15 or 20.5 < t < 24:
        for (x, y, z) in [(6.3, 1.05, 8.6), (-6.3, 1.05, 8.6), (1.9, 1.6, -1.15)]:
            items.append(Item(tube((x, 0, z), (x, y, z), 0.035, 6), m_wood, np.eye(4)))
            items.append(Item(sphere(0.14, 10, 8), m_lantern, T(x, y + 0.14, z), cast_shadow=False))
            particles.append(((x, y + 0.14, z), 0.85, (1.0, 0.72, 0.38, 0.20 * max(nf, 0.4))))

    # ---- moon + stars (night)
    if nf > 0.05:
        items.append(Item(sphere(2.6, 18, 14), m_moon, T(-44, 25, -58), cast_shadow=False))
        rng = np.random.default_rng(17)
        for i in range(150):
            a = rng.uniform(-2.6, 0.6); el = rng.uniform(0.35, 1.35); R = 95
            p = (R * math.cos(el) * math.sin(a), R * math.sin(el), -R * math.cos(el) * math.cos(a) * 0.6 - 18)
            tw = 0.55 + 0.45 * math.sin(t * 2.2 + i * 1.7)
            particles.append((p, rng.uniform(0.5, 1.0), (0.92, 0.96, 1.0, 0.85 * nf * tw)))

    # ---- radiative cooling arrows + evaporation wisps (night)
    if 13.0 < t < 20.8:
        for k in range(6):
            x = -4.2 + k * 1.7
            ph = (t * 0.32 + k * 0.17) % 1.0
            y0 = 0.55 + ph * 1.9
            items += colored_arrow((x, y0, BASIN[2] + (0.9 if k % 2 else -0.9)),
                                   (x - 0.35, y0 + 1.05, BASIN[2] + (0.9 if k % 2 else -0.9)),
                                   m_arrow_heat, scale=0.68 + 0.16 * math.sin(ph * math.pi))
        rng = np.random.default_rng(8)
        for i in range(26):  # evaporation
            f = (t * 0.22 + i / 26) % 1.0
            particles.append(((rng.uniform(-4.8, 4.8), 0.5 + f * 1.6, BASIN[2] + rng.uniform(-2, 2)),
                              0.11 + f * 0.16, (0.75, 0.88, 1.0, 0.17 * nf * (1 - f))))

    # ---- heat arrows pressing on dome/walls, reduced (cutaway)
    if 29.0 < t < 38.0:
        for k, a in enumerate([2.2, 2.9, 3.6, 4.3]):
            ph = (t * 0.45 + k * 0.21) % 1.0
            r0 = 10.5 - ph * 3.4
            p_from = (YK[0] + r0 * math.cos(a), 4.6 + 0.8 * math.sin(k * 2.1), YK[2] + r0 * math.sin(a))
            r1 = r0 - 1.7
            p_to = (YK[0] + r1 * math.cos(a), p_from[1] - 0.35, YK[2] + r1 * math.sin(a))
            items += colored_arrow(p_from, p_to, m_arrow_heat, scale=1.05 - ph * 0.45)
        for k, (ax, az) in enumerate([(-2.5, -9.5), (1.5, -10.5)]):
            ph = (t * 0.45 + k * 0.5) % 1.0
            y0 = 13.2 - ph * 2.6
            items += colored_arrow((ax, y0, az), (ax, y0 - 1.6, az), m_arrow_heat,
                                   scale=1.0 - ph * 0.4)

    # ================= characters =================
    # A: hook carrier (summer) walking toward camera with ice
    if t < 8.0:
        pos, rot = path_at([(6.5, -0.8), (6.5, 5.2), (8.6, 7.8)], t, 0, 7.2)
        bob = 0.03 * math.sin(t * 4 * math.pi)
        items += person("male", pos, rot, t, 0.1, "blue", "turban", pitch=0.06)
        items += place(ice_block(0.54, 0.40, 0.40),
                       T(*held(pos, rot, 0.42, 1.06 + bob)) @ RY(rot))
    # background villagers (summer + payoff)
    if t < 12 or t > 37:
        pos, rot = path_at([(10.5, -7), (10.5, 6)], (t % 24), 0, 24)
        items += person("female", pos, rot, t * 0.9, 0.4, "plum", "scarf")
        pos2, rot2 = path_at([(12.5, 9), (9.2, -3)], (t % 26), 0, 26)
        items += person("male", pos2, rot2, t * 0.85, 0.8, "ochre", "cap")
    # filling workers (winter day -> dusk)
    if 6.5 < t < 13.0:
        # pourer at south walkway
        pitch = 0.26 + 0.07 * math.sin(t * 1.5)
        ppos = np.array([3.4, 0, 9.25]); prot = math.pi
        items += person("male", ppos, prot, t * 0.10, 0.3, "maroon", "turban", pitch=pitch)
        vp = held(ppos, prot, 0.52, 1.02)
        items += place(vessel(0.95), T(*vp) @ RY(prot) @ RX(1.85))
        lip = vp + np.array([0, 0.28, -0.42])
        items.append(Item(tube(tuple(lip), (3.4, water_y + 0.05, 7.95), 0.035, 7),
                          m_water, np.eye(4), cast_shadow=False))
        for i in range(10):
            f = (t * 1.6 + i / 10) % 1.0
            particles.append(((3.4 + 0.14 * math.sin(i * 7), water_y + 0.1 + f * 0.3, 7.95),
                              0.06, (0.75, 0.9, 1.0, 0.65 * (1 - f))))
        # sluice keeper at channel gate
        kpitch = 0.30 + 0.09 * math.sin(t * 0.9 + 1)
        items += person("male", (-6.7, 0, 4.15), 2.25, t * 0.08, 0.6, "brown", "cap", pitch=kpitch)
        # vessel carrier along south walkway
        pos, rot = path_at([(-6.2, 9.45), (1.9, 9.45)], t, 6.8, 12.4)
        items += person("female", pos, rot, t, 0.2, "rust", "scarf", pitch=0.05)
        items += place(vessel(0.9, m_clay2), T(*held(pos, rot, 0.40, 0.78)) @ RY(rot))
    # night watcher with lantern
    if 12.5 < t < 20.8:
        wpos = np.array([6.9, 0, 5.4]); wrot = -math.pi / 2 + 0.15 * math.sin(t * 0.35)
        items += person("male", wpos, wrot, t * 0.06, 0.5, "teal", "turban", pitch=0.05)
        lp = held(wpos, wrot, 0.42, 0.95)
        items.append(Item(sphere(0.12, 10, 8), m_lantern, T(*lp), cast_shadow=False))
        particles.append((tuple(lp), 1.15, (1.0, 0.72, 0.38, 0.24 * nf)))
    # harvest cutters (morning)
    if 20.8 < t < 28.5:
        strike = (t * 0.72) % 1.0
        cpitch = 0.22 + 0.20 * math.sin(strike * 2 * math.pi)
        cpos = np.array([1.15, water_y + 0.02, 5.3]); crot = math.pi / 2
        items += person("male", cpos, crot, t * 0.07, 0.15, "ochre", "cap", pitch=cpitch)
        tool_p = held(cpos, crot, 0.48, 1.05 - 0.45 * max(0.0, math.sin(strike * 2 * math.pi)))
        items += place(pick_tool(), T(*tool_p) @ RY(crot) @ RX(0.9 + 0.75 * math.sin(strike * 2 * math.pi)))
        if strike < 0.12:
            for i in range(7):
                particles.append(((1.85 + 0.12 * math.sin(i * 9 + t), water_y + 0.22 + i * 0.03,
                                   5.3 + 0.16 * math.cos(i * 7)), 0.05,
                                  (0.9, 0.97, 1.0, 0.85)))
        spitch = 0.28 + 0.06 * math.sin(t * 2.4)
        spos = np.array([-2.1, water_y + 0.02, 6.3])
        items += person("male", spos, 0.7, t * 0.07, 0.7, "brown", "turban", pitch=spitch)
        items += place(pick_tool(), T(*held(spos, 0.7, 0.5, 0.62)) @ RY(0.7) @ RX(1.35))
    # carrier: lift at basin north edge -> door (morning)
    if 22.8 < t < 28.6:
        if t < 24.6:
            lift = seg(t, 23.6, 24.6)
            cpos = np.array([2.6, 0, 2.15]); crot = math.pi
            cpitch = 0.38 * (1 - lift) + 0.07 * lift
            items += person("male", cpos, crot, t * 0.08, 0.1, "blue", "turban", pitch=cpitch)
            by = 0.30 + lift * 0.88
            items += place(ice_block(0.62, 0.44, 0.44),
                           T(*held(cpos, crot, 0.46, by)) @ RY(crot))
        else:
            pos, rot = path_at([(2.6, 2.15), (1.1, 0.6), (0.05, -1.05)], t, 24.6, 28.4)
            bob = 0.03 * math.sin(t * 4 * math.pi)
            items += person("male", pos, rot, t, 0.1, "blue", "turban", pitch=0.07)
            items += place(ice_block(0.54, 0.40, 0.40),
                           T(*held(pos, rot, 0.42, 1.06 + bob)) @ RY(rot))
    # worker stacking inside chamber (cutaway)
    if 29.0 < t < 37.5:
        cyc = (t * 0.28) % 1.0
        wpos = np.array([-0.25, -3.85, YK[2] + 1.55])
        wrot = -2.25 + 0.5 * math.sin(t * 0.55)
        wpitch = 0.14 + 0.20 * max(0.0, math.sin(cyc * 2 * math.pi))
        items += person("male", wpos, wrot, t * 0.08, 0.1, "blue", "turban", pitch=wpitch)
        by = 1.12 - 0.42 * max(0.0, math.sin(cyc * 2 * math.pi))
        items += place(ice_block(0.60, 0.42, 0.42),
                       T(*held(wpos, wrot, 0.44, by)) @ RY(wrot))
        for i in range(16):  # cold mist
            f = (t * 0.12 + i / 16) % 1.0
            particles.append(((-2.4 + (i % 5) * 1.1, -3.5 + f * 2.4, YK[2] - 1.6 + (i % 3) * 1.3),
                              0.34 + f * 0.3, (0.80, 0.90, 1.0, 0.13 * (1 - f))))
    # payoff: carrier exits, delivers ice, drink
    if 38.3 < t < 45:
        if t < 40.8:
            pos, rot = path_at([(0.05, -1.05), (2.6, 0.4), (4.75, 1.55)], t, 38.4, 40.8)
            bob = 0.03 * math.sin(t * 4 * math.pi)
            items += person("male", pos, rot, t, 0.1, "blue", "turban", pitch=0.07)
            items += place(ice_block(0.52, 0.38, 0.38),
                           T(*held(pos, rot, 0.42, 1.06 + bob)) @ RY(rot))
        else:
            items += person("male", (4.55, 0, 0.85), 1.15, t * 0.07, 0.1, "blue", "turban",
                            pitch=0.22 * (1 - seg(t, 41.0, 41.8)))
            items += place(ice_block(0.58, 0.42, 0.42), T(5.55, 0.86, 1.72) @ RY(0.3))
        # low table + cup + villager
        items.append(Item(box(0.95, 0.09, 0.7), m_wood, T(5.62, 0.60, 1.78)))
        for dx, dz in [(-0.4, -0.28), (0.4, -0.28), (-0.4, 0.28), (0.4, 0.28)]:
            items.append(Item(box(0.08, 0.58, 0.08), m_wood, T(5.62 + dx, 0.29, 1.78 + dz)))
        cup_prof = [(0.02, 0), (0.11, 0.02), (0.14, 0.16), (0.13, 0.24)]
        cup_y = 0.65 + 0.55 * seg(t, 42.0, 42.9)
        cup_x = 5.95 - 0.35 * seg(t, 42.0, 42.9)
        items.append(Item(lathe(cup_prof, 14), m_clay, T(cup_x, cup_y, 1.95)))
        items.append(Item(cyl(0.115, 0.115, 0.03, 12), m_water, T(cup_x, cup_y + 0.20, 1.95),
                          cast_shadow=False))
        if t > 41.55:  # ice chunk in drink
            drop = seg(t, 41.55, 41.95)
            iy = 1.55 - drop * (1.55 - (cup_y + 0.22))
            items += place(ice_block(0.13, 0.11, 0.11, edges=False), T(cup_x, iy, 1.95) @ RY(0.5))
            if 41.9 < t < 42.5:
                for i in range(8):
                    f = (t - 41.9) / 0.6
                    particles.append(((5.95 + 0.13 * math.sin(i * 8), 0.92 + f * 0.22 - f * f * 0.2,
                                       1.95 + 0.13 * math.cos(i * 8)), 0.045,
                                      (0.8, 0.92, 1.0, 0.8 * (1 - f))))
        items += person("female", (6.45, 0, 2.05), -1.85, t * 0.07, 0.45, "teal", "scarf",
                        pitch=0.10 + 0.08 * seg(t, 42.0, 42.9))

    # ---- desert dust / heat shimmer (summer)
    if t < 8 or t > 38:
        rng = np.random.default_rng(23)
        for i in range(34):
            f = (t * 0.14 + i / 34) % 1.0
            particles.append(((rng.uniform(-15, 16) + f * 5, 0.35 + f * 2.4, rng.uniform(-10, 13)),
                              0.30, (1.0, 0.85, 0.60, 0.10 * (1 - f))))
    # distant birds (summer)
    if t < 9 or t > 39:
        for k in range(5):
            bx = -26 + ((t * 1.7 + k * 7) % 52); by = 15 + k * 1.3; bz = -30 - k * 2.5
            flap = 0.55 * math.sin(t * 7 + k * 2)
            for sgn in (-1, 1):
                items.append(Item(box(0.85, 0.03, 0.22), m_dark,
                                  T(bx + sgn * 0.42, by, bz) @ RZ(sgn * flap), cast_shadow=False))

    # ---- outlines + labels
    if 5.5 < t < 8.6:
        labels.append(("YAKHCHĀL", 0.70))
        ring = [(5.50 * math.cos(a), 3.52, YK[2] + 5.50 * math.sin(a))
                for a in np.linspace(0, 2 * math.pi, 41)]
        for a, b in zip(ring, ring[1:]):
            items.append(Item(tube(a, b, 0.05, 6), m_yellow, np.eye(4), cast_shadow=False))
    if 8.6 < t < 11.6:
        labels.append(("ICE-MAKING BASIN", 0.64))
        labels.append(("SHADE WALL", 0.73))
        for (w, d, x, z) in [(11.9, 0.09, 0, BASIN[2] - 2.78), (11.9, 0.09, 0, BASIN[2] + 2.78)]:
            items.append(Item(box(w, 0.09, d), m_yellow, T(x, 0.74, z), cast_shadow=False))
        items.append(Item(box(17.6, 0.10, 0.10), m_yellow, T(0, 6.66, WALL_Z), cast_shadow=False))
    if 13.5 < t < 19.5:
        labels.append(("RADIATIVE COOLING", 0.70))
    if 19.5 < t < 21.6:
        labels.append(("ICE FORMS OVERNIGHT", 0.70))
    if 22.0 < t < 25.0:
        labels.append(("MORNING HARVEST", 0.70))
    if 29.5 < t < 32.5:
        labels.append(("THICK INSULATING WALLS", 0.70))
    if 32.5 < t < 35.5:
        labels.append(("UNDERGROUND ICE STORAGE", 0.70))
    if 35.5 < t < 38.2:
        labels.append(("REDUCED HEAT TRANSFER", 0.70))
    if 40.2 < t < 42.6:
        labels.append(("STORED ICE IN SUMMER", 0.70))

    cam, tgt = CAM.at(t)
    return items, particles, cam, tgt, labels, tgt

# ---------------------------------------------------------------- audio
def sfx_events():
    ev = [(0, "wind", 0.16, 45), (0, "birds", 0.05, 9), (38, "birds", 0.05, 7),
          (6.8, "water", 0.13, 7), (7.2, "pour", 0.10, 5.5),
          (11, "wind", 0.08, 10), (28.5, "room", 0.16, 10),
          (37, "whoosh", 0.10, 1.6), (11.5, "whoosh", 0.07, 1.6),
          (19.8, "whoosh", 0.07, 1.6), (7.3, "whoosh", 0.06, 1.4)]
    for i in range(16):  # footsteps hook + carry
        ev.append((0.3 + i * 0.42, "step", 0.05, 0.25))
    for i in range(9):
        ev.append((24.7 + i * 0.42, "step", 0.05, 0.25))
        ev.append((38.6 + i * 0.42, "step", 0.045, 0.25))
    for i in range(14):  # ice crystal ticks at night
        ev.append((13.4 + i * 0.52, "tick", 0.05, 0.3))
    for i in range(8):   # harvest pick strikes + cracks
        tt = 21.1 + i * 0.82
        ev.append((tt, "tap", 0.16, 0.4)); ev.append((tt + 0.06, "tick", 0.08, 0.3))
    ev += [(23.9, "creak", 0.06, 1.0), (41.15, "tap", 0.08, 0.3),
           (41.92, "splash", 0.14, 0.7), (41.95, "coin", 0.07, 0.6),
           (42.4, "pour", 0.05, 1.2)]
    return ev

def scene_stats():
    items, _, _, _, _, _ = scene(24.0)
    tris = sum(len(it.mesh.idx) // 3 for it in items)
    verts = sum(len(it.mesh.pos) for it in items)
    mats = {id(it.material) for it in items}
    return dict(items=len(items), triangles=int(tris), vertices=int(verts),
                materials=len(mats), characters_typical=7,
                static_merged_items=len(STATIC))

def main():
    start = time.time()
    wav = os.path.join(PROJ, "sfx.wav")
    write_wav(wav, synth_sfx(sfx_events(), seed=5))
    stats, previews = render_video(scene, CAPTIONS, OUT, os.path.join(PROJ, "render"),
                                   env=ENV, preview_times=(2, 8, 16, 24, 32, 41),
                                   audio_wav=wav)
    for pt, img in previews.items():
        Image.fromarray(img).save(os.path.join(PROJ, f"preview_{int(pt):02d}s.png"))
    contact_sheet(OUT, os.path.join(PROJ, "contact_sheet.png"))
    write_srt(os.path.join(PROJ, "05_How_Ancient_People_Made_Ice_In_Deserts.srt"), CAPTIONS)
    metrics = dict(project="005_yakhchal_ice", start_epoch=START_EPOCH,
                   wall_s=round(time.time() - start, 1), render=stats, probe=probe(OUT),
                   scene=scene_stats(),
                   reused_assets=["human_male_young_walk GLB", "human_female_middleage_walk GLB",
                                  "env_assets.make_mountain (displaced)", "env_assets.mountain_texture",
                                  "shared_prod prod.py pipeline", "persian house/palm procedural patterns"],
                   new_assets=["yakhchal_dome_sectors", "underground_chamber_section",
                               "shade_wall", "freezing_basin", "water_channel", "ice_block_layered",
                               "ice_sheet_freezing", "radiative_arrows", "heat_arrows",
                               "historical_robe_turban_scarf", "pick_tool", "mudbrick_texture",
                               "frost_texture", "strata_texture"])
    json.dump(metrics, open(os.path.join(PROJ, "metrics.json"), "w"), indent=1)
    print(json.dumps(metrics, indent=1))

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] in ("preview", "clay"):
        clay = sys.argv[1] == "clay"
        r = Renderer(W, H, supersample=1.0); r.dynamic = True; r.shadow_every = 2
        env_arr = np.asarray(Image.open(f"{HYBRID}/env_equirect_1024.png").convert("RGBA"))
        r.set_env_texture("hdri_env", env_arr)
        clay_mat = M("#b8b4ac", 0.95)
        for t in [float(x) for x in sys.argv[2:]]:
            t0 = time.time()
            items, particles, cam, tgt, labels, sc = scene(t)
            if clay:
                items = [Item(it.mesh, clay_mat, it.matrix, cast_shadow=it.cast_shadow)
                         for it in items]
                particles = []
            img = r.render(items, particles, cam, tgt, 46, ENV, t, shadow_center=sc)
            if not clay:
                for lab in labels: img = draw_label(img, lab[0], lab[1])
                cap = caption_at(CAPTIONS, t)
                if cap: img = draw_caption(img, cap)
            name = f"{'clay' if clay else 'preview'}_{t:05.1f}s.png"
            Image.fromarray(img).save(os.path.join(PROJ, name))
            print("saved", name, "items", len(items), "frame_s", round(time.time() - t0, 2))
    elif len(sys.argv) > 1 and sys.argv[1] == "stats":
        print(json.dumps(scene_stats(), indent=1))
    else:
        main()
