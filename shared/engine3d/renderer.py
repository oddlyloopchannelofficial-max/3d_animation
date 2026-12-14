"""Genuine code-based 3D renderer for educational explainer videos.

Pipeline: procedural 3D geometry -> model transforms -> perspective
camera projection -> per-face Lambert diffuse + Blinn specular lighting
(key / fill / rim directional lights + hemisphere ambient) -> painter's
depth sort -> supersampled rasterisation with Pillow polygons -> soft
planar shadows (projected along the key-light direction, blurred) ->
vignette/grade -> Lanczos downscale for anti-aliasing.

Blender is not available in the production VM, so this renderer is the
documented fallback engine.  It is real 3D geometry, materials, lighting
and camera projection -- not flat 2D drawing.
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter


class Item:
    """One placed mesh: geometry + model matrix + material + flags."""
    __slots__ = ("mesh", "mat4", "material", "layer", "cast_shadow")

    def __init__(self, mesh, mat4, material, layer=2, cast_shadow=True):
        self.mesh = mesh
        self.mat4 = mat4
        self.material = material
        self.layer = layer            # 0 environment, 2 main objects
        self.cast_shadow = cast_shadow


class Camera:
    def __init__(self, pos, target, fov_deg=40.0):
        self.pos = np.asarray(pos, float)
        self.target = np.asarray(target, float)
        self.fov = np.radians(fov_deg)


class Lighting:
    def __init__(self, key_dir, key_color, key_intensity,
                 fill_dir, fill_color, fill_intensity,
                 rim_dir=None, rim_color=(0.7, 0.8, 1.0), rim_intensity=0.0,
                 sky=(0.55, 0.62, 0.72), ground=(0.32, 0.30, 0.28),
                 ambient=0.55, shadow_strength=0.42, shadow_blur=7.0):
        def norm(v):
            v = np.asarray(v, float)
            return v / np.linalg.norm(v)
        self.key_dir = norm(key_dir)      # direction TO the light
        self.key_color = np.asarray(key_color, float) * key_intensity
        self.fill_dir = norm(fill_dir)
        self.fill_color = np.asarray(fill_color, float) * fill_intensity
        self.rim_dir = norm(rim_dir) if rim_dir is not None else None
        self.rim_color = np.asarray(rim_color, float) * rim_intensity
        self.sky = np.asarray(sky, float)
        self.ground = np.asarray(ground, float)
        self.ambient = ambient
        self.shadow_strength = shadow_strength
        self.shadow_blur = shadow_blur


_bg_cache = {}


def background(width, height, top, bottom, glow=None, glow_xy=(0.5, 0.42),
               glow_radius=0.75, glow_strength=0.25):
    """Vertical gradient backdrop with an optional soft radial glow."""
    key = (width, height, top, bottom, glow, glow_xy, glow_radius, glow_strength)
    if key in _bg_cache:
        return _bg_cache[key].copy()
    t = np.linspace(0, 1, height)[:, None, None]
    img = (np.asarray(top, float)[None, None, :] * (1 - t)
           + np.asarray(bottom, float)[None, None, :] * t)
    img = np.repeat(img, width, axis=1)
    if glow is not None:
        yy, xx = np.mgrid[0:height, 0:width]
        dx = (xx / width - glow_xy[0]) / glow_radius
        dy = (yy / height - glow_xy[1]) / (glow_radius * height / width)
        g = np.exp(-(dx ** 2 + dy ** 2) * 2.2)[..., None]
        img = img + np.asarray(glow, float)[None, None, :] * g * glow_strength
    out = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8), "RGB")
    _bg_cache[key] = out
    return out.copy()


_vig_cache = {}


def _vignette(width, height, strength=0.16):
    key = (width, height, strength)
    if key not in _vig_cache:
        yy, xx = np.mgrid[0:height, 0:width]
        dx, dy = xx / width - 0.5, (yy / height - 0.5) * height / width
        d2 = (dx ** 2 + dy ** 2) * 2.6
        _vig_cache[key] = (1 - strength * np.clip(d2, 0, 1))[..., None]
    return _vig_cache[key]


def _collect(items):
    verts, faces, mats, layers, cast = [], [], [], [], []
    off = 0
    for it in items:
        v = it.mesh.verts @ it.mat4[:3, :3].T + it.mat4[:3, 3]
        verts.append(v)
        faces.append(it.mesh.faces + off)
        mats.extend([it.material] * len(it.mesh.faces))
        layers.extend([it.layer] * len(it.mesh.faces))
        cast.extend([it.cast_shadow] * len(it.mesh.faces))
        off += len(v)
    return (np.vstack(verts), np.vstack(faces), mats,
            np.asarray(layers), np.asarray(cast, dtype=bool))


def render(items, camera, lighting, width, height, bg,
           floor_y=0.0, vignette=0.16, grade=None):
    """Render one frame.  `width`/`height` are the supersampled size."""
    verts, faces, mats, layers, cast = _collect(items)
    albedo = np.array([m.color for m in mats])
    spec = np.array([m.spec for m in mats])
    shin = np.array([m.shininess for m in mats])
    emissive = np.array([m.emissive for m in mats])
    alpha = np.array([m.alpha for m in mats])

    # camera basis + perspective projection
    fwd = camera.target - camera.pos
    fwd = fwd / np.linalg.norm(fwd)
    right = np.cross(fwd, [0, 1, 0]); right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    d = verts - camera.pos
    xv, yv, zv = d @ right, d @ up, d @ fwd
    focal = (height / 2) / np.tan(camera.fov / 2)
    with np.errstate(divide="ignore", invalid="ignore"):
        sx = width / 2 + focal * xv / zv
        sy = height / 2 - focal * yv / zv
    screen = np.stack([sx, sy], axis=1)

    fv = verts[faces]                                   # (M,4,3)
    centers = fv.mean(axis=1)
    normals = np.cross(fv[:, 1] - fv[:, 0], fv[:, 2] - fv[:, 0])
    nlen = np.linalg.norm(normals, axis=1, keepdims=True)
    normals = normals / np.maximum(nlen, 1e-12)
    view = camera.pos - centers
    view /= np.linalg.norm(view, axis=1, keepdims=True)
    flip = np.sum(normals * view, axis=1) < 0
    normals[flip] *= -1                                 # double-sided shading
    depth = zv[faces].mean(axis=1)
    visible = (zv[faces] > 0.12).all(axis=1) & (nlen[:, 0] > 1e-12)

    # lighting: hemisphere ambient + key/fill/rim diffuse + Blinn specular
    L = lighting
    hemi = (L.ground[None, :] * (0.5 - 0.5 * normals[:, 1:2])
            + L.sky[None, :] * (0.5 + 0.5 * normals[:, 1:2])) * L.ambient
    light = hemi.copy()
    spec_light = np.zeros_like(light)
    for ldir, lcol in ((L.key_dir, L.key_color), (L.fill_dir, L.fill_color),
                       (L.rim_dir, L.rim_color)):
        if ldir is None:
            continue
        diff = np.clip(normals @ ldir, 0, None)[:, None]
        light += diff * lcol[None, :]
        half = ldir[None, :] + view
        half /= np.linalg.norm(half, axis=1, keepdims=True)
        s = np.clip(np.sum(normals * half, axis=1), 0, None) ** shin
        spec_light += (s * spec)[:, None] * lcol[None, :]
    # gentle distance cueing
    fog = np.clip((depth - 9.0) / 14.0, 0, 0.35)[:, None]
    colors = albedo * light + spec_light + emissive
    colors = colors * (1 - fog) + np.array([0.62, 0.68, 0.74])[None, :] * fog
    colors_u8 = (np.clip(colors, 0, 1) * 255).astype(np.uint8)

    img = bg
    draw = ImageDraw.Draw(img)

    def draw_faces(mask):
        idx = np.where(mask & visible)[0]
        idx = idx[np.argsort(-depth[idx])]
        for i in idx:
            pts = screen[faces[i]]
            # skip degenerate / fully off-screen faces cheaply
            if pts[:, 0].max() < -50 or pts[:, 0].min() > width + 50 \
                    or pts[:, 1].max() < -50 or pts[:, 1].min() > height + 50:
                continue
            c = colors_u8[i]
            draw.polygon([tuple(p) for p in pts], fill=(int(c[0]), int(c[1]), int(c[2])))

    opaque = alpha >= 0.999
    draw_faces(opaque & (layers == 0))

    # soft planar shadows onto the floor plane
    if L.shadow_strength > 0:
        mask_img = Image.new("L", (width, height), 0)
        mdraw = ImageDraw.Draw(mask_img)
        ldir = L.key_dir
        if abs(ldir[1]) > 0.05:
            t = (verts[:, 1] - floor_y) / ldir[1]
            proj = verts - np.outer(t, ldir)
            pd = proj - camera.pos
            pzv = pd @ fwd
            with np.errstate(divide="ignore", invalid="ignore"):
                psx = width / 2 + focal * (pd @ right) / pzv
                psy = height / 2 - focal * (pd @ up) / pzv
            pscreen = np.stack([psx, psy], axis=1)
            idx = np.where(cast & opaque & visible
                           & (centers[:, 1] > floor_y + 0.01))[0]
            for i in idx:
                if (pzv[faces[i]] <= 0.12).any():
                    continue
                mdraw.polygon([tuple(p) for p in pscreen[faces[i]]], fill=255)
            soft = mask_img.filter(ImageFilter.GaussianBlur(L.shadow_blur))
            tight = mask_img.filter(ImageFilter.GaussianBlur(max(L.shadow_blur * 0.3, 1.0)))
            arr = np.asarray(img).astype(np.float32)
            m = (np.asarray(soft, np.float32) / 255.0 * 0.75
                 + np.asarray(tight, np.float32) / 255.0 * 0.45)
            arr *= (1 - L.shadow_strength * np.clip(m, 0, 1))[..., None]
            img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
            draw = ImageDraw.Draw(img)

    draw_faces(opaque & (layers != 0))

    # transparent pass (light shafts, glows)
    tmask = ~opaque & visible
    if tmask.any():
        overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        odraw = ImageDraw.Draw(overlay)
        idx = np.where(tmask)[0]
        idx = idx[np.argsort(-depth[idx])]
        for i in idx:
            c = colors_u8[i]
            odraw.polygon([tuple(p) for p in screen[faces[i]]],
                          fill=(int(c[0]), int(c[1]), int(c[2]),
                                int(alpha[i] * 255)))
        img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")

    if vignette > 0 or grade is not None:
        arr = np.asarray(img).astype(np.float32) / 255.0
        if vignette > 0:
            arr *= _vignette(width, height, vignette)
        if grade is not None:
            arr = np.clip(arr * np.asarray(grade, float)[None, None, :], 0, 1)
        img = Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8), "RGB")
    return img
