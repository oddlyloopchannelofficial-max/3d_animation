"""Material library + procedural textures (seeded, reproducible)."""
import numpy as np
from engine import Material

RNG = np.random.default_rng(20261214)


def _noise(h, w, scale=1.0, octaves=4):
    out = np.zeros((h, w))
    amp = 1.0
    for o in range(octaves):
        gh, gw = max(2, int(h / (2 ** (octaves - o)) * scale)), max(2, int(w / (2 ** (octaves - o)) * scale))
        g = RNG.random((gh, gw))
        # bilinear upsample with wrap
        ys = np.linspace(0, gh - 1, h); xs = np.linspace(0, gw - 1, w)
        y0 = np.floor(ys).astype(int); x0 = np.floor(xs).astype(int)
        y1 = (y0 + 1) % gh; x1 = (x0 + 1) % gw
        fy = (ys - y0)[:, None]; fx = (xs - x0)[None, :]
        top = g[y0][:, x0] * (1 - fx) + g[y0][:, x1] * fx
        bot = g[y1][:, x0] * (1 - fx) + g[y1][:, x1] * fx
        out += (top * (1 - fy) + bot * fy) * amp
        amp *= 0.55
    out /= out.max()
    return out


def asphalt_texture(size=512):
    n = _noise(size, size, octaves=5)
    grain = RNG.random((size, size)) * 0.16
    v = 0.30 + n * 0.16 + grain
    img = np.stack([v * 0.96, v * 0.99, v * 1.06], axis=2)
    return (np.clip(img, 0, 1) * 255).astype(np.uint8)


def road_texture(w=1024, h=512):
    """One tile: 12 m long (x) by 7.6 m wide (y in texture = across road).
    Two lanes, edge lines, dashed centre line, subtle wear tracks."""
    n = _noise(h, w, octaves=5)
    grain = RNG.random((h, w)) * 0.14
    v = 0.295 + n * 0.15 + grain
    img = np.stack([v * 0.97, v, v * 1.07], axis=2)
    # darker tyre tracks in each lane
    yy = np.linspace(0, 1, h)[:, None]
    for centre in (0.25, 0.75):
        for off in (-0.085, 0.085):
            track = np.exp(-((yy - centre - off) ** 2) / (2 * 0.028 ** 2))
            img *= (1 - track[:, :, None] * 0.16)
    white = np.array([0.92, 0.93, 0.94])
    # edge lines
    for c in (0.035, 0.965):
        m = np.abs(yy - c) < 0.008
        img = np.where(m[:, :, None], white * (0.82 + n[:, :, None] * 0.18), img)
    # dashed centre line: 3 m dash, 9 m gap over 12 m tile -> dash = 25% of tile
    xx = np.linspace(0, 1, w)[None, :]
    dash = (xx < 0.25) & (np.abs(yy - 0.5) < 0.010)
    img = np.where(dash[:, :, None], white * (0.85 + n[:, :, None] * 0.15), img)
    return (np.clip(img, 0, 1) * 255).astype(np.uint8)


def grass_texture(size=512):
    n = _noise(size, size, octaves=5)
    n2 = _noise(size, size, octaves=3)
    r = 0.125 + n * 0.075
    g = 0.265 + n * 0.145 + n2 * 0.045
    b = 0.105 + n * 0.05
    img = np.stack([r, g, b], axis=2)
    return (np.clip(img, 0, 1) * 255).astype(np.uint8)


def rotor_texture(size=512):
    yy, xx = np.mgrid[0:size, 0:size]
    cx = cy = size / 2
    r = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / (size / 2)
    ang = np.arctan2(yy - cy, xx - cx)
    grooves = 0.5 + 0.5 * np.sin(r * 220)
    v = 0.62 + grooves * 0.10 - r * 0.08
    img = np.stack([v, v * 1.01, v * 1.05], axis=2)
    # drilled holes: two rings
    for ring_r, count, hole in ((0.78, 24, 0.030), (0.60, 18, 0.026)):
        for i in range(count):
            a = 2 * np.pi * i / count + ring_r
            hx, hy = cx + ring_r * size / 2 * np.cos(a), cy + ring_r * size / 2 * np.sin(a)
            d = np.sqrt((xx - hx) ** 2 + (yy - hy) ** 2) / (size / 2)
            img[d < hole] *= 0.25
    # swept slots
    slot = (np.abs(np.sin(ang * 6 + r * 4.0)) > 0.965) & (r > 0.45) & (r < 0.92)
    img[slot] *= 0.55
    img[r > 0.98] *= 0.4
    img[r < 0.30] *= 0.75
    return (np.clip(img, 0, 1) * 255).astype(np.uint8)


def brushed_texture(size=256):
    n = _noise(size, size, octaves=3)
    lines = 0.5 + 0.5 * np.sin(np.linspace(0, size * 2.2, size))[:, None]
    v = 0.72 + n * 0.12 + lines * 0.05
    img = np.stack([v, v, v * 1.02], axis=2)
    return (np.clip(img, 0, 1) * 255).astype(np.uint8)


def plastic_texture(size=256):
    n = _noise(size, size, octaves=4)
    v = 0.82 + n * 0.18
    return (np.clip(np.stack([v, v, v], axis=2), 0, 1) * 255).astype(np.uint8)


TEX = {}


def build_textures():
    if TEX:
        return TEX
    TEX["asphalt"] = ("asphalt", asphalt_texture())
    TEX["road"] = ("road", road_texture())
    TEX["grass"] = ("grass", grass_texture())
    TEX["rotor"] = ("rotor", rotor_texture())
    TEX["brushed"] = ("brushed", brushed_texture())
    TEX["plastic"] = ("plastic", plastic_texture())
    return TEX


def leaf_texture(seed=7):
    rng = np.random.default_rng(seed)
    base = np.zeros((256, 256, 3), np.float32)
    base[:] = (0.85, 0.95, 0.85)
    for _ in range(2600):
        x, y = rng.integers(0, 256, 2)
        r = rng.integers(2, 7)
        shade = 0.55 + rng.random() * 0.75
        tint = np.array([shade * (0.8 + rng.random() * 0.35), shade,
                         shade * (0.75 + rng.random() * 0.3)])
        y0, y1 = max(0, y - r), min(256, y + r)
        x0, x1 = max(0, x - r), min(256, x + r)
        base[y0:y1, x0:x1] = tint
    return (np.clip(base, 0, 1) * 255).astype(np.uint8)


def material_library():
    tex = build_textures()
    m = {}
    # car
    m["paint"] = Material("#0f5c8f", roughness=0.32, metalness=0.25, clearcoat=0.85)
    m["paint_dark"] = Material("#174a6e", roughness=0.36, metalness=0.25, clearcoat=0.7)
    m["glass"] = Material("#5f93ad", roughness=0.08, metalness=0.1, alpha=0.72, clearcoat=1.0)
    m["chrome"] = Material("#d7dde2", roughness=0.16, metalness=1.0)
    m["black_trim"] = Material("#17191c", roughness=0.62, metalness=0.1,
                               texture=tex["plastic"], tex_repeat=(3, 3))
    m["grille"] = Material("#101216", roughness=0.45, metalness=0.35)
    m["headlight"] = Material("#cfe6f2", roughness=0.12, metalness=0.2,
                              emissive="#bfe0f5", emissive_strength=0.55, clearcoat=1.0)
    m["taillight"] = Material("#8f1620", roughness=0.25, metalness=0.1,
                              emissive="#c01824", emissive_strength=0.85, clearcoat=0.8)
    m["plate"] = Material("#e8eaec", roughness=0.5)
    # wheel / brake
    m["tire"] = Material("#1a1b1d", roughness=0.94, metalness=0.0,
                         texture=tex["plastic"], tex_repeat=(24, 2))
    m["tire_tread"] = Material("#222326", roughness=0.97)
    m["alloy"] = Material("#dde3ea", roughness=0.22, metalness=1.0,
                          texture=tex["brushed"], tex_repeat=(2, 2))
    m["alloy_dark"] = Material("#3c4148", roughness=0.4, metalness=0.9)
    m["rotor"] = Material("#ffffff", roughness=0.34, metalness=0.95,
                          texture=tex["rotor"], tex_repeat=(1, 1))
    m["rotor_edge"] = Material("#7d838c", roughness=0.45, metalness=0.95)
    m["caliper"] = Material("#b3232a", roughness=0.38, metalness=0.35, clearcoat=0.5)
    m["pad"] = Material("#4a4038", roughness=0.9)
    m["hub"] = Material("#565c64", roughness=0.42, metalness=0.95)
    m["steel"] = Material("#9aa1a9", roughness=0.36, metalness=1.0,
                          texture=tex["brushed"], tex_repeat=(2, 2))
    m["dark_steel"] = Material("#43484f", roughness=0.5, metalness=0.9)
    # ABS hardware
    m["sensor"] = Material("#23262b", roughness=0.5, metalness=0.2,
                           texture=tex["plastic"], tex_repeat=(2, 2))
    m["sensor_tip"] = Material("#c8a23a", roughness=0.3, metalness=1.0)
    m["tone_ring"] = Material("#6b7178", roughness=0.4, metalness=1.0)
    m["hcu_block"] = Material("#a7adb5", roughness=0.38, metalness=1.0,
                              texture=tex["brushed"], tex_repeat=(3, 3))
    m["hcu_dark"] = Material("#2b2e33", roughness=0.55, metalness=0.3,
                             texture=tex["plastic"], tex_repeat=(3, 3))
    m["solenoid"] = Material("#31597e", roughness=0.35, metalness=0.6, clearcoat=0.4)
    m["copper"] = Material("#b87333", roughness=0.32, metalness=1.0)
    m["fluid_high"] = Material("#e8762a", roughness=0.25, emissive="#e8762a",
                               emissive_strength=0.55)
    m["fluid_low"] = Material("#2a7fd4", roughness=0.25, emissive="#2a7fd4",
                              emissive_strength=0.5)
    m["hose"] = Material("#1d1f22", roughness=0.8)
    m["pipe"] = Material("#8b929b", roughness=0.3, metalness=1.0)
    # environment
    m["road"] = Material("#ffffff", roughness=0.93, texture=tex["road"], tex_repeat=(10, 1))
    m["asphalt"] = Material("#ffffff", roughness=0.95, texture=tex["asphalt"], tex_repeat=(24, 24))
    m["grass"] = Material("#93a58c", roughness=1.0, texture=tex["grass"], tex_repeat=(30, 30))
    m["concrete"] = Material("#b9bcbe", roughness=0.9, texture=tex["plastic"], tex_repeat=(8, 8))
    m["trunk"] = Material("#5d4630", roughness=0.95)
    m["foliage"] = Material("#2e6b34", roughness=0.95, texture=("leaf7", leaf_texture(7)), tex_repeat=(6, 6))
    m["foliage2"] = Material("#3d7d3c", roughness=0.95, texture=("leaf11", leaf_texture(11)), tex_repeat=(3, 3))
    m["foliage3"] = Material("#24582c", roughness=0.95, texture=("leaf17", leaf_texture(17)), tex_repeat=(3, 3))
    m["hill"] = Material("#4c7a54", roughness=1.0)
    m["cone"] = Material("#e8641e", roughness=0.55, clearcoat=0.3)
    m["cone_white"] = Material("#f2f2f0", roughness=0.5)
    m["skid"] = Material("#101112", roughness=1.0, alpha=0.82)
    m["lamp_pole"] = Material("#4c5258", roughness=0.5, metalness=0.8)
    m["sign"] = Material("#1f6f43", roughness=0.5, clearcoat=0.4)
    m["yellow_paint"] = Material("#FFD400", roughness=0.45, emissive="#FFD400",
                                 emissive_strength=0.35)
    return m
