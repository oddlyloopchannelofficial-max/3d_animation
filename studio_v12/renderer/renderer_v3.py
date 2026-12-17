"""Renderer V3 (V12 studio) — fork/evolution of renderer_v2, shader core preserved.

Fixes from RENDERER_AUDIT.md / HUMAN_CLOTHING_AUDIT.md implemented here:
  * ONE declared Material/Item dataclass pair (all V2 duck-typed fields declared:
    bump/fresnel/translucency/spec_boost/ripple/reflect + normal/MR/AO/emissive
    maps, alpha mode, double-sided, clearcoat, outline flag). Legacy engine2 /
    prod.py materials and items are coerced explicitly via Material.from_legacy /
    Item.from_legacy instead of silent getattr defaults.
  * VAO cache keyed by mesh UUID + version (never id(mesh) alone) with real GL
    release, LRU eviction, explicit release_mesh()/invalidate_mesh(), and
    per-frame transient handling for Item(dynamic=True) meshes (uploaded,
    drawn, released the same frame — no leak, no id-reuse wrong geometry).
  * MRT G-buffer-lite: RT0 HDR colour + RT1 packed oct-normal / linear view
    depth / roughness. Post: depth-based AO (honestly NOT true SSAO — no
    hemisphere integration against reconstructed positions beyond depth taps),
    DOF (focus distance + aperture gather blur), bloom (both levels now
    composited), ACES + grade. Every pass toggleable, with timing counters.
  * Real selective #FFD400 inverted-hull outline (back faces expanded in clip
    space by a pixel width), material preserved underneath. Not tube geometry.
  * Shadow texel snapping + texel-scaled normal offset + alpha-tested shadow
    casters + cast_shadow independent of transparency.
  * Instancing API (InstancedItem) for repeated meshes (palms/rocks/dates),
    frustum culling from mesh bounds, instanced particles with preallocated
    buffers (no per-frame GL allocation).
  * Standalone: matrix helpers inlined, no `geometry`/`prod` import needed.

Colour spaces: hex colours are sRGB (decoded to linear); tuple colours and
GLB factors are linear; albedo/emissive textures are sRGB (exact decode in
shader, replacing V2 pow(2.2)); normal/MR/AO textures are linear data.

API compatibility: Renderer(w, h, supersample, shadow_size),
render(items, particles, cam_pos, cam_target, fov, env, time_s,
shadow_center=None) -> uint8 HxWx3, texture_for(name, array),
set_env_texture(name, array), shadow_every, outline_hook, dynamic flag.
tests_v2-style scenes adapt by importing Material/Item/Environment from here
(or keep legacy items — they are coerced, with V2 fields read if present).
"""
from __future__ import annotations

import math
import time
import uuid as _uuid
from collections import OrderedDict
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from typing import Any, Optional

import numpy as np
import moderngl

YELLOW = (1.0, 0.831, 0.0)  # #FFD400 (sRGB components)
OUTLINE_YELLOW_LINEAR = None  # filled after srgb_to_linear is defined


# --------------------------------------------------------------------- colour
def srgb_to_linear(c):
    c = np.asarray(c, dtype=np.float64)
    return tuple(np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4))


def hex_color(h):
    h = h.lstrip("#")
    return srgb_to_linear(tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)))


OUTLINE_YELLOW_LINEAR = srgb_to_linear(YELLOW)


def _as_linear(c):
    """Hex string -> linear tuple; tuple/list assumed already linear."""
    if isinstance(c, str):
        return hex_color(c)
    return tuple(float(x) for x in c)


# --------------------------------------------------------------------- matrices
# Inlined from production_system_v6/hybrid/geometry.py (same conventions) so
# renderer_v3 imports standalone — V2 failed to import without prod.py path setup.
def mat_look_at(eye, target, up=(0, 1, 0)):
    eye = np.asarray(eye, float)
    target = np.asarray(target, float)
    f = target - eye
    f = f / np.linalg.norm(f)
    r = np.cross(f, np.asarray(up, float))
    r = r / np.linalg.norm(r)
    u = np.cross(r, f)
    m = np.eye(4)
    m[0, :3] = r
    m[1, :3] = u
    m[2, :3] = -f
    m[:3, 3] = (-r @ eye, -u @ eye, f @ eye)
    return m


def mat_perspective(fov_deg, aspect, near, far):
    f = 1.0 / math.tan(math.radians(fov_deg) / 2)
    m = np.zeros((4, 4))
    m[0, 0] = f / aspect
    m[1, 1] = f
    m[2, 2] = (far + near) / (near - far)
    m[2, 3] = 2 * far * near / (near - far)
    m[3, 2] = -1
    return m


def mat_ortho(l, r, b, t, n, f):
    m = np.eye(4)
    m[0, 0] = 2 / (r - l)
    m[1, 1] = 2 / (t - b)
    m[2, 2] = -2 / (f - n)
    m[0, 3] = -(r + l) / (r - l)
    m[1, 3] = -(t + b) / (t - b)
    m[2, 3] = -(f + n) / (f - n)
    return m


def frustum_planes(vp):
    """6 normalized planes (a,b,c,d), inside = dot(n, p) + d >= 0."""
    vp = np.asarray(vp, float)
    rows = [vp[3] + vp[0], vp[3] - vp[0], vp[3] + vp[1],
            vp[3] - vp[1], vp[3] + vp[2], vp[3] - vp[2]]
    planes = []
    for p in rows:
        n = np.linalg.norm(p[:3])
        planes.append(p / n if n > 0 else p)
    return planes


def sphere_visible(planes, center, radius):
    c = np.asarray(center, float)
    return all(float(p[:3] @ c) + p[3] >= -radius for p in planes)


def world_sphere(matrix, center, radius):
    m = np.asarray(matrix, float)
    c = m[:3, :3] @ np.asarray(center, float) + m[:3, 3]
    scale = max(np.linalg.norm(m[:3, i]) for i in range(3))
    return c, radius * scale


def snap_shadow_center(center, sun_dir, radius, shadow_size):
    """Snap shadow camera centre to the shadow-texel grid in light space.

    Returns (snapped_center, texel_world_size). Kills shadow swimming when
    the centre follows the camera (audit §2.4). Pure function, unit-tested.
    """
    center = np.asarray(center, float)
    sun = np.asarray(sun_dir, float)
    sun = sun / np.linalg.norm(sun)
    up = np.array([0.0, 0.0, 1.0]) if abs(sun[1]) > 0.99 else np.array([0.0, 1.0, 0.0])
    f = -sun                                    # light forward (eye -> centre)
    r = np.cross(f, up)
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    texel = 2.0 * radius / max(int(shadow_size), 1)
    a, b = float(center @ r), float(center @ u)
    a_s = round(a / texel) * texel
    b_s = round(b / texel) * texel
    return center + r * (a_s - a) + u * (b_s - b), texel


def oct_encode(n):
    """Python mirror of the GLSL octahedral normal encode (unit-tested)."""
    n = np.asarray(n, float)
    n = n / max(np.linalg.norm(n), 1e-12)
    p = n[:2] / (abs(n[0]) + abs(n[1]) + abs(n[2]))
    if n[2] < 0:
        p = (1.0 - np.abs(p[::-1])) * np.sign(np.where(p == 0, 1.0, p))
    return p * 0.5 + 0.5


def oct_decode(e):
    p = np.asarray(e, float) * 2.0 - 1.0
    n = np.array([p[0], p[1], 1.0 - abs(p[0]) - abs(p[1])])
    if n[2] < 0:
        n[0], n[1] = ((1.0 - abs(n[1])) * (1 if n[0] >= 0 else -1),
                      (1.0 - abs(n[0])) * (1 if n[1] >= 0 else -1))
    return n / max(np.linalg.norm(n), 1e-12)


# --------------------------------------------------------------------- mesh
@dataclass(eq=False)
class MeshV3:
    """Mesh with stable identity: UUID + version. Bump version on mutation.

    Accepts the same pos/norm/uv/idx arrays as geometry.Mesh. The renderer
    also accepts legacy geometry.Mesh (identity assigned by its registry,
    assumed immutable — call renderer.invalidate_mesh(mesh) after mutating
    its arrays in place, or use MeshV3.update()).
    """
    pos: np.ndarray
    norm: np.ndarray
    uv: np.ndarray
    idx: np.ndarray
    name: str = "mesh"
    uuid: str = field(default_factory=lambda: _uuid.uuid4().hex)
    version: int = 0
    _bounds: Optional[tuple] = field(default=None, repr=False)

    def __post_init__(self):
        self.pos = np.asarray(self.pos, dtype=np.float32).reshape(-1, 3)
        self.norm = np.asarray(self.norm, dtype=np.float32).reshape(-1, 3)
        self.uv = np.asarray(self.uv, dtype=np.float32).reshape(-1, 2)
        self.idx = np.asarray(self.idx, dtype=np.uint32).reshape(-1)

    @property
    def tri_count(self):
        return len(self.idx) // 3

    @property
    def bounds(self):
        """(center(3), radius) bounding sphere in local space, cached."""
        if self._bounds is None:
            if len(self.pos) == 0:
                self._bounds = (np.zeros(3), 0.0)
            else:
                lo, hi = self.pos.min(axis=0), self.pos.max(axis=0)
                center = (lo + hi) * 0.5
                self._bounds = (center.astype(np.float64),
                                float(np.linalg.norm(hi - lo) * 0.5))
        return self._bounds

    def update(self, pos=None, norm=None, uv=None, idx=None):
        if pos is not None:
            self.pos = np.asarray(pos, dtype=np.float32).reshape(-1, 3)
        if norm is not None:
            self.norm = np.asarray(norm, dtype=np.float32).reshape(-1, 3)
        if uv is not None:
            self.uv = np.asarray(uv, dtype=np.float32).reshape(-1, 2)
        if idx is not None:
            self.idx = np.asarray(idx, dtype=np.uint32).reshape(-1)
        self.version += 1
        self._bounds = None
        return self

    @classmethod
    def from_legacy(cls, mesh, name=None):
        return cls(mesh.pos, mesh.norm, mesh.uv, mesh.idx,
                   name=name or getattr(mesh, "name", "mesh"))


def mesh_bounds(mesh):
    """Bounds for MeshV3 or legacy Mesh (computed, not cached on legacy)."""
    b = getattr(mesh, "bounds", None)
    if b is not None:
        return b
    pos = np.asarray(mesh.pos, float)
    if len(pos) == 0:
        return np.zeros(3), 0.0
    lo, hi = pos.min(axis=0), pos.max(axis=0)
    return (lo + hi) * 0.5, float(np.linalg.norm(hi - lo) * 0.5)


@dataclass(frozen=True)
class TextureRef:
    """Texture identity + data. Legacy (name, array) tuples are also accepted
    everywhere a TextureRef is; the name is the cache identity either way."""
    name: str
    array: Any = None            # uint8 HxWx3/4, or None if already uploaded by name
    wrap_s: str = "repeat"       # repeat | clamp | mirror
    wrap_t: str = "repeat"
    srgb: bool = True            # informational; decode choice is per-slot in shader


def _tex_name_array(tex):
    if tex is None:
        return None, None, "repeat", "repeat"
    if isinstance(tex, TextureRef):
        return tex.name, tex.array, tex.wrap_s, tex.wrap_t
    name, array = tex[0], tex[1]     # legacy (name, array)
    return name, array, "repeat", "repeat"


# --------------------------------------------------------------------- material / item
ALPHA_OPAQUE, ALPHA_MASK, ALPHA_BLEND = "OPAQUE", "MASK", "BLEND"


@dataclass(init=False, eq=False)
class Material:
    """THE single material definition for V12 (audit §1: no dual classes).

    color/emissive: hex string (sRGB) or linear RGB tuple.
    texture slots: TextureRef or legacy (name, uint8 array) tuple or None.
    metallic_roughness_texture follows glTF packing: G=roughness, B=metallic.
    ao_texture: R channel. normal_texture: tangent-space, cotangent frame.
    alpha_mode: OPAQUE | MASK (uses alpha_test) | BLEND.
    outline: selective #FFD400 inverted hull (Item.outline overrides).
    """
    color: Any = "#ffffff"
    roughness: float = 0.55
    metallic: float = 0.0
    emissive: Any = "#000000"
    emissive_strength: float = 0.0
    alpha: float = 1.0
    clearcoat: float = 0.0
    clearcoat_roughness: float = 0.08
    texture: Any = None                       # albedo (legacy name kept)
    normal_texture: Any = None
    metallic_roughness_texture: Any = None
    ao_texture: Any = None
    emissive_texture: Any = None
    tex_repeat: tuple = (1.0, 1.0)
    uv_offset: tuple = (0.0, 0.0)   # albedo texture-transform offset
    alpha_test: float = 0.0
    alpha_mode: str = ALPHA_OPAQUE
    double_sided: bool = False
    # V2 art controls, now declared (were duck-typed getattr defaults):
    bump_strength: float = 0.0                # albedo-luminance bump (legacy)
    normal_strength: float = 1.0
    ao_strength: float = 1.0
    fresnel_strength: float = 1.0
    translucency: float = 0.0
    spec_boost: float = 1.0
    ripple: float = 0.0
    reflect_strength: float = 1.0
    outline: bool = False
    outline_width_px: float = 3.0
    outline_color: Any = None                 # None -> #FFD400
    name: str = ""

    def __init__(self, color="#ffffff", roughness=0.55, metallic=0.0,
                 metalness=None, emissive="#000000", emissive_strength=0.0,
                 alpha=1.0, clearcoat=0.0, clearcoat_roughness=0.08,
                 texture=None, normal_texture=None,
                 metallic_roughness_texture=None, ao_texture=None,
                 emissive_texture=None, tex_repeat=(1.0, 1.0),
                 uv_offset=(0.0, 0.0), alpha_test=0.0,
                 alpha_mode=ALPHA_OPAQUE, double_sided=False,
                 bump_strength=0.0, normal_strength=1.0, ao_strength=1.0,
                 fresnel_strength=1.0, translucency=0.0, spec_boost=1.0,
                 ripple=0.0, reflect_strength=1.0, outline=False,
                 outline_width_px=3.0, outline_color=None, name=""):
        # explicit init (not generated) so legacy metalness= kwarg works;
        # dataclasses.replace()/copy() still work via field names above.
        if metalness is not None:
            metallic = metalness
        self.color, self.roughness, self.metallic = color, roughness, metallic
        self.emissive, self.emissive_strength = emissive, emissive_strength
        self.alpha, self.clearcoat = alpha, clearcoat
        self.clearcoat_roughness = clearcoat_roughness
        self.texture = texture
        self.normal_texture = normal_texture
        self.metallic_roughness_texture = metallic_roughness_texture
        self.ao_texture = ao_texture
        self.emissive_texture = emissive_texture
        self.tex_repeat, self.uv_offset = tex_repeat, uv_offset
        self.alpha_test, self.alpha_mode = alpha_test, alpha_mode
        self.double_sided = double_sided
        self.bump_strength, self.normal_strength = bump_strength, normal_strength
        self.ao_strength, self.fresnel_strength = ao_strength, fresnel_strength
        self.translucency, self.spec_boost = translucency, spec_boost
        self.ripple, self.reflect_strength = ripple, reflect_strength
        self.outline, self.outline_width_px = outline, outline_width_px
        self.outline_color, self.name = outline_color, name
        self.__post_init__()

    def __post_init__(self):
        self.color = _as_linear(self.color)
        self.emissive = _as_linear(self.emissive)
        if self.outline_color is not None:
            self.outline_color = _as_linear(self.outline_color)
        self.alpha_mode = str(self.alpha_mode).upper()
        if self.alpha_mode not in (ALPHA_OPAQUE, ALPHA_MASK, ALPHA_BLEND):
            raise ValueError(f"alpha_mode must be OPAQUE/MASK/BLEND, got {self.alpha_mode!r}")
        if self.alpha_mode == ALPHA_MASK and self.alpha_test <= 0.0:
            self.alpha_test = 0.5
        self.tex_repeat = tuple(float(x) for x in self.tex_repeat)

    # legacy aliases ------------------------------------------------------
    @property
    def metalness(self):
        return self.metallic

    @metalness.setter
    def metalness(self, v):
        self.metallic = float(v)

    @property
    def albedo(self):
        return self.color

    @albedo.setter
    def albedo(self, v):
        self.color = _as_linear(v)

    @property
    def is_transparent(self):
        return self.alpha_mode == ALPHA_BLEND or self.alpha < 0.999

    def copy(self, **kw):
        if "metalness" in kw:
            kw["metallic"] = kw.pop("metalness")
        return replace(self, **kw)

    @classmethod
    def from_legacy(cls, m):
        """Coerce an engine2/prod Material (or anything duck-typed) explicitly."""
        if isinstance(m, cls):
            return m
        alpha = float(getattr(m, "alpha", 1.0))
        alpha_test = float(getattr(m, "alpha_test", 0.0))
        mode = getattr(m, "alpha_mode", None)
        if mode is None:
            mode = ALPHA_MASK if alpha_test > 0 else (
                ALPHA_BLEND if alpha < 0.999 else ALPHA_OPAQUE)
        return cls(
            color=tuple(getattr(m, "color", (1, 1, 1))),
            roughness=float(getattr(m, "roughness", 0.55)),
            metallic=float(getattr(m, "metallic", getattr(m, "metalness", 0.0))),
            emissive=tuple(getattr(m, "emissive", (0, 0, 0))),
            emissive_strength=float(getattr(m, "emissive_strength", 0.0)),
            alpha=alpha,
            clearcoat=float(getattr(m, "clearcoat", 0.0)),
            texture=getattr(m, "texture", None),
            normal_texture=getattr(m, "normal_texture", None),
            metallic_roughness_texture=getattr(m, "metallic_roughness_texture", None),
            ao_texture=getattr(m, "ao_texture", None),
            emissive_texture=getattr(m, "emissive_texture", None),
            tex_repeat=tuple(getattr(m, "tex_repeat", (1.0, 1.0))),
            alpha_test=alpha_test,
            alpha_mode=mode,
            double_sided=bool(getattr(m, "double_sided", False)),
            bump_strength=float(getattr(m, "bump_strength", 0.0)),
            normal_strength=float(getattr(m, "normal_strength", 1.0)),
            ao_strength=float(getattr(m, "ao_strength", 1.0)),
            fresnel_strength=float(getattr(m, "fresnel_strength", 1.0)),
            translucency=float(getattr(m, "translucency", 0.0)),
            spec_boost=float(getattr(m, "spec_boost", 1.0)),
            ripple=float(getattr(m, "ripple", 0.0)),
            reflect_strength=float(getattr(m, "reflect_strength", 1.0)),
            outline=bool(getattr(m, "outline", False)),
            name=str(getattr(m, "name", "")),
        )


@dataclass(eq=False)
class Item:
    """One draw. transparent/cast_shadow/outline = None means derive:
    transparent from material alpha mode; cast_shadow True unless BLEND
    (set cast_shadow=True explicitly for carried ice etc. — audit §2.4);
    outline from material.outline. dynamic=True: mesh is transient this
    frame — VAO uploaded and released within the frame, never cached."""
    mesh: Any
    material: Material
    matrix: np.ndarray = field(default_factory=lambda: np.eye(4))
    highlight: float = 0.0
    cast_shadow: Optional[bool] = None
    transparent: Optional[bool] = None
    additive: bool = False
    clip: Optional[tuple] = None
    uv_offset: tuple = (0.0, 0.0)
    depth_write: bool = True
    outline: Optional[bool] = None
    dynamic: bool = False
    write_gbuffer: bool = False   # hero transparent: also write normal/depth
    visible: bool = True
    name: str = ""

    def __post_init__(self):
        self.material = Material.from_legacy(self.material)
        self.matrix = np.asarray(self.matrix, dtype=np.float64).reshape(4, 4)
        if self.transparent is None:
            self.transparent = self.material.is_transparent
        if self.cast_shadow is None:
            self.cast_shadow = not self.transparent
        if self.outline is None:
            self.outline = bool(self.material.outline)

    @classmethod
    def from_legacy(cls, it):
        if isinstance(it, (cls, InstancedItem)):
            return it
        return cls(
            mesh=it.mesh, material=it.material, matrix=it.matrix,
            highlight=float(getattr(it, "highlight", 0.0)),
            # legacy cast_shadow defaulted True even for transparent items,
            # which V2 then skipped; preserve that net effect explicitly:
            cast_shadow=bool(getattr(it, "cast_shadow", True))
                        and not bool(getattr(it, "transparent", False)),
            transparent=bool(getattr(it, "transparent", False))
                        or Material.from_legacy(it.material).is_transparent,
            additive=bool(getattr(it, "additive", False)),
            clip=getattr(it, "clip", None),
            uv_offset=tuple(getattr(it, "uv_offset", (0.0, 0.0))),
            depth_write=bool(getattr(it, "depth_write", True)),
            outline=getattr(it, "outline", None),
            dynamic=bool(getattr(it, "dynamic", False)),
            name=str(getattr(it, "name", "")),
        )


@dataclass(eq=False)
class InstancedItem:
    """Many copies of one mesh+material in one draw (palms, rocks, dates).

    matrices: (N,4,4) array-like. Call update_matrices() to change them
    (bumps version; the instance buffer is re-uploaded and the old released).
    Per-instance highlight/uv_offset/clip are not supported (deferred).
    """
    mesh: Any
    material: Material
    matrices: Any
    cast_shadow: Optional[bool] = None
    transparent: Optional[bool] = None
    outline: Optional[bool] = None
    visible: bool = True
    name: str = ""
    uuid: str = field(default_factory=lambda: _uuid.uuid4().hex)
    version: int = 0
    _bounds: Optional[tuple] = field(default=None, repr=False)

    def __post_init__(self):
        self.material = Material.from_legacy(self.material)
        self.matrices = np.asarray(self.matrices, dtype=np.float64).reshape(-1, 4, 4)
        if self.transparent is None:
            self.transparent = self.material.is_transparent
        if self.cast_shadow is None:
            self.cast_shadow = not self.transparent
        if self.outline is None:
            self.outline = bool(self.material.outline)

    @property
    def count(self):
        return len(self.matrices)

    def update_matrices(self, matrices):
        self.matrices = np.asarray(matrices, dtype=np.float64).reshape(-1, 4, 4)
        self.version += 1
        self._bounds = None
        return self

    @property
    def bounds(self):
        """World-space bounding sphere over all instances (cached)."""
        if self._bounds is None:
            center, radius = mesh_bounds(self.mesh)
            if self.count == 0:
                self._bounds = (np.zeros(3), 0.0)
            else:
                cs, rs = [], []
                for m in self.matrices:
                    c, r = world_sphere(m, center, radius)
                    cs.append(c)
                    rs.append(r)
                cs = np.array(cs)
                mid = cs.mean(axis=0)
                rad = max(float(np.linalg.norm(c - mid)) + r
                          for c, r in zip(cs, rs))
                self._bounds = (mid, rad)
        return self._bounds


@dataclass
class Environment:
    """Same fields/defaults as V2 Environment, plus post defaults."""
    sun_dir: Any = field(default_factory=lambda: np.array([-0.45, 0.78, 0.55]))
    sun_color: Any = None
    fill_dir: Any = field(default_factory=lambda: np.array([0.6, 0.35, -0.7]))
    fill_color: Any = None
    sky_top: Any = None
    sky_horizon: Any = None
    sky_ambient: Any = None
    ground_ambient: Any = None
    fog_color: Any = None
    fog_density: float = 0.011
    exposure: float = 1.12
    bloom_strength: float = 0.38
    vignette: float = 0.32
    shadow_radius: float = 16.0
    shadow_strength: float = 0.92

    def __post_init__(self):
        self.sun_dir = np.asarray(self.sun_dir, float)
        self.sun_dir = self.sun_dir / np.linalg.norm(self.sun_dir)
        self.fill_dir = np.asarray(self.fill_dir, float)
        self.fill_dir = self.fill_dir / np.linalg.norm(self.fill_dir)
        defaults = {
            "sun_color": tuple(np.array(hex_color("#ffedd0")) * 3.1),
            "fill_color": tuple(np.array(hex_color("#bcd6ff")) * 0.38),
            "sky_top": tuple(np.array(hex_color("#2e6db4")) * 1.25),
            "sky_horizon": tuple(np.array(hex_color("#cfe4f2")) * 1.05),
            "sky_ambient": tuple(np.array(hex_color("#9fc3e8")) * 0.46),
            "ground_ambient": tuple(np.array(hex_color("#6d7a63")) * 0.42),
            "fog_color": tuple(np.array(hex_color("#c3d9ea")) * 1.02),
        }
        for k, v in defaults.items():
            if getattr(self, k) is None:
                setattr(self, k, v)


@dataclass
class PostSettings:
    """Toggleable post passes. Depth AO is a depth-tap approximation, NOT
    true SSAO (no hemisphere sampling of reconstructed geometry)."""
    enable_bloom: bool = True
    enable_depth_ao: bool = False
    ao_strength: float = 0.55        # cap on darkening (ambient-fraction approx)
    ao_radius_m: float = 0.4         # world-space tap radius at focus depth
    ao_bias_m: float = 0.03
    enable_dof: bool = False
    dof_focus_m: float = 4.0
    dof_aperture_px: float = 14.0    # max CoC radius, output pixels
    dither: bool = True


# Aliases for tests_v2-style imports
MaterialV3, ItemV3, EnvironmentV3 = Material, Item, Environment


# --------------------------------------------------------------------- shaders
# V2 shader core preserved (GGX-ish sun, wrap translucency, haze, highlight
# tint, split-tone grade). Changes: MRT outputs, exact sRGB decode, normal /
# MR / AO / emissive maps, texel-correct bump step, texel-scaled shadow
# normal offset, roughness-LOD env sampling, grade after gamma + dither.
VERT = """
#version 330
in vec3 in_pos;
in vec3 in_norm;
in vec2 in_uv;
#ifdef INSTANCED
in vec4 in_m0; in vec4 in_m1; in vec4 in_m2; in vec4 in_m3;
uniform mat4 u_vp;
#else
uniform mat4 u_mvp;
uniform mat4 u_model;
uniform mat3 u_normal_mat;
#endif
uniform mat4 u_view;
uniform vec2 u_uv_scale;
uniform vec2 u_uv_offset;
out vec3 v_world;
out vec3 v_norm;
out vec2 v_uv;
out float v_viewz;
void main() {
#ifdef INSTANCED
    mat4 model = mat4(in_m0, in_m1, in_m2, in_m3);
    mat3 nm = mat3(model);
    nm[0] /= max(dot(nm[0], nm[0]), 1e-12);
    nm[1] /= max(dot(nm[1], nm[1]), 1e-12);
    nm[2] /= max(dot(nm[2], nm[2]), 1e-12);
    vec4 wp = model * vec4(in_pos, 1.0);
    v_norm = nm * in_norm;
    gl_Position = u_vp * wp;
#else
    vec4 wp = u_model * vec4(in_pos, 1.0);
    v_norm = u_normal_mat * in_norm;
    gl_Position = u_mvp * vec4(in_pos, 1.0);
#endif
    v_world = wp.xyz;
    v_uv = in_uv * u_uv_scale + u_uv_offset;
    v_viewz = -(u_view * wp).z;
}
"""

FRAG = """
#version 330
in vec3 v_world;
in vec3 v_norm;
in vec2 v_uv;
in float v_viewz;
layout(location = 0) out vec4 f_color;
layout(location = 1) out vec4 f_gbuf;   // octNormal.xy, linearDepth, roughness

uniform vec3 u_cam;
uniform vec3 u_color;
uniform float u_roughness;
uniform float u_metalness;
uniform float u_alpha;
uniform vec3 u_emissive;
uniform float u_emissive_strength;
uniform float u_clearcoat;
uniform float u_highlight;
uniform vec3 u_highlight_color;
uniform sampler2D u_tex;
uniform sampler2D u_normal_tex;
uniform sampler2D u_mr_tex;
uniform sampler2D u_ao_tex;
uniform sampler2D u_emissive_tex;
uniform float u_use_tex;
uniform float u_use_normal_tex;
uniform float u_use_mr_tex;
uniform float u_use_ao_tex;
uniform float u_use_emissive_tex;
uniform vec2 u_texel;            // one albedo texel in scaled-UV units
uniform float u_alpha_test;
uniform vec4 u_clip;
uniform float u_clip_on;
uniform vec3 u_sun_dir;
uniform vec3 u_sun_color;
uniform vec3 u_fill_dir;
uniform vec3 u_fill_color;
uniform vec3 u_sky_color;
uniform vec3 u_ground_color;
uniform vec3 u_fog_color;
uniform float u_fog_density;
uniform sampler2D u_shadow_map;
uniform sampler2D u_env_tex;
uniform float u_use_env;
uniform float u_env_max_lod;
uniform mat4 u_shadow_vp;
uniform float u_shadow_strength;
uniform float u_shadow_normal_offset;
uniform float u_time;
uniform float u_bump_strength;
uniform float u_normal_strength;
uniform float u_ao_strength;
uniform float u_fresnel_strength;
uniform float u_translucency;
uniform float u_spec_boost;
uniform float u_ripple;
uniform float u_reflect_strength;

vec3 srgb_decode(vec3 c) {
    return mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)),
               step(0.04045, c));
}
vec2 oct_encode(vec3 n) {
    n /= (abs(n.x) + abs(n.y) + abs(n.z));
    vec2 p = n.xy;
    if (n.z < 0.0)
        p = (1.0 - abs(p.yx)) * sign(vec2(p.x == 0.0 ? 1.0 : p.x,
                                          p.y == 0.0 ? 1.0 : p.y));
    return p * 0.5 + 0.5;
}
vec3 env_gradient(vec3 dir, float rough) {
    if (u_use_env > 0.5) {
        vec2 euv = vec2(atan(dir.z, dir.x) / 6.28318 + 0.5,
                        acos(clamp(dir.y, -1.0, 1.0)) / 3.14159);
        return srgb_decode(textureLod(u_env_tex, euv,
                                      rough * u_env_max_lod).rgb) * 0.5;
    }
    float t = clamp(dir.y * 0.5 + 0.5, 0.0, 1.0);
    vec3 col = mix(u_ground_color, u_sky_color, pow(t, 1.4));
    float sun = pow(max(dot(dir, u_sun_dir), 0.0), 90.0);
    col += u_sun_color * sun * 1.6;
    float horizon = pow(1.0 - abs(dir.y), 6.0);
    col += u_fog_color * horizon * 0.55;
    return col;
}
float shadow_factor(vec3 wp, vec3 n) {
    vec4 sp = u_shadow_vp * vec4(wp, 1.0);
    vec3 proj = sp.xyz / sp.w * 0.5 + 0.5;
    if (proj.z > 1.0 || proj.x < 0.0 || proj.x > 1.0 || proj.y < 0.0 || proj.y > 1.0)
        return 1.0;
    float bias = max(0.0009 * (1.0 - dot(n, u_sun_dir)), 0.00025);
    float sum = 0.0;
    vec2 texel = 1.0 / vec2(textureSize(u_shadow_map, 0));
    for (int x = -1; x <= 1; x++)
        for (int y = -1; y <= 1; y++) {
            float d = texture(u_shadow_map, proj.xy + vec2(x, y) * texel * 1.6).r;
            sum += (proj.z - bias > d) ? 0.0 : 1.0;
        }
    return mix(1.0, sum / 9.0, u_shadow_strength);
}
void main() {
    if (u_clip_on > 0.5 && dot(u_clip.xyz, v_world) + u_clip.w < 0.0) discard;
    vec3 base = u_color;
    float alpha = u_alpha;
    if (u_use_tex > 0.5) {
        vec4 tex = texture(u_tex, v_uv);
        if (u_alpha_test > 0.0 && tex.a < u_alpha_test) discard;
        base *= srgb_decode(tex.rgb);
        alpha *= tex.a;
    }
    float rough = clamp(u_roughness, 0.04, 1.0);
    float metal = clamp(u_metalness, 0.0, 1.0);
    if (u_use_mr_tex > 0.5) {
        vec3 mr = texture(u_mr_tex, v_uv).rgb;   // glTF: G=rough, B=metal
        rough = clamp(rough * mr.g, 0.04, 1.0);
        metal = clamp(metal * mr.b, 0.0, 1.0);
    }
    float ao = 1.0;
    if (u_use_ao_tex > 0.5)
        ao = mix(1.0, texture(u_ao_tex, v_uv).r, u_ao_strength);

    vec3 n = normalize(v_norm);
    vec3 v = normalize(u_cam - v_world);
    if (dot(n, v) < 0.0) n = -n;
    // cotangent frame (shared by normal map and legacy luminance bump)
    vec3 dpdx = dFdx(v_world); vec3 dpdy = dFdy(v_world);
    vec2 duvdx = dFdx(v_uv); vec2 duvdy = dFdy(v_uv);
    vec3 t = dpdx * duvdy.y - dpdy * duvdx.y;
    vec3 b = dpdy * duvdx.x - dpdx * duvdy.x;
    float tl = length(t); float bl = length(b);
    bool have_frame = tl > 1e-6 && bl > 1e-6;
    if (have_frame) { t /= tl; b /= bl; }
    if (u_use_normal_tex > 0.5 && have_frame) {
        vec3 tn = texture(u_normal_tex, v_uv).rgb * 2.0 - 1.0;
        tn.xy *= u_normal_strength;
        n = normalize(t * tn.x + b * tn.y + n * tn.z);
    } else if (u_use_tex > 0.5 && u_bump_strength > 0.001 && have_frame) {
        float h0 = dot(texture(u_tex, v_uv).rgb, vec3(0.333));
        float hx = dot(texture(u_tex, v_uv + vec2(u_texel.x * 1.5, 0.0)).rgb,
                       vec3(0.333)) - h0;
        float hy = dot(texture(u_tex, v_uv + vec2(0.0, u_texel.y * 1.5)).rgb,
                       vec3(0.333)) - h0;
        n = normalize(n - (t * hx + b * hy) * u_bump_strength * 14.0);
    }
    if (u_ripple > 0.001) {
        vec2 q = v_world.xz;
        float w1 = sin(q.x * 6.1 + u_time * 2.6) * cos(q.y * 5.3 - u_time * 2.1);
        float w2 = sin((q.x + q.y) * 11.7 - u_time * 3.7);
        float w3 = sin(q.x * 23.0 - q.y * 17.0 + u_time * 5.2);
        n = normalize(n + vec3(w1 * 0.55 + w3 * 0.18, 0.0,
                               w2 * 0.55 - w3 * 0.15) * u_ripple);
    }

    vec3 f0 = mix(vec3(0.04), base, metal);
    vec3 ambient = mix(u_ground_color, u_sky_color, n.y * 0.5 + 0.5);
    vec3 col = base * ambient * (1.0 - metal * 0.85) * ao;
    vec3 refl = reflect(-v, n);
    float fres = pow(clamp(1.0 - dot(n, v), 0.0, 1.0), 5.0);
    vec3 env = env_gradient(refl, rough);
    col += env * mix(f0, vec3(1.0), clamp(fres * u_fresnel_strength, 0.0, 1.0))
         * (1.0 - rough * 0.82) * (0.16 + 0.72 * metal + 0.5 * u_clearcoat)
         * u_reflect_strength * ao;

    vec3 l = u_sun_dir;
    vec3 h = normalize(l + v);
    float ndl = max(dot(n, l), 0.0);
    float ndh = max(dot(n, h), 0.0);
    float a = rough * rough;
    float denom = ndh * ndh * (a * a - 1.0) + 1.0;
    float ggx = (a * a) / (3.14159 * denom * denom + 1e-5);
    float sh = shadow_factor(v_world + n * u_shadow_normal_offset, n);
    vec3 spec = u_sun_color * ggx * ndl
              * mix(f0, vec3(1.0), pow(clamp(1.0 - dot(h, v), 0.0, 1.0), 5.0))
              * u_spec_boost;
    float wrap = u_translucency * 0.65;
    float ndl_w = clamp((dot(n, l) + wrap) / (1.0 + wrap), 0.0, 1.0);
    float back = pow(max(dot(v, -l), 0.0), 3.0) * u_translucency;
    col += (base * u_sun_color * mix(ndl, ndl_w, u_translucency) * (1.0 - metal)
            + spec) * sh;
    col += base * u_sun_color * back * 0.85 * sh;
    float cc = pow(ndh, 240.0) * u_clearcoat * ndl;
    col += u_sun_color * cc * sh * 0.9;

    float ndl2 = max(dot(n, u_fill_dir), 0.0);
    col += base * u_fill_color * ndl2 * (1.0 - metal * 0.6);
    float rim = pow(clamp(1.0 - dot(n, v), 0.0, 1.0), 3.0);
    col += u_fill_color * rim * 0.16;

    vec3 emis = u_emissive;
    if (u_use_emissive_tex > 0.5)
        emis *= srgb_decode(texture(u_emissive_tex, v_uv).rgb);
    col += emis * u_emissive_strength;

    if (u_highlight > 0.001) {
        float pulse = 0.85 + 0.15 * sin(u_time * 7.0);
        col = mix(col, col * 0.72 + u_highlight_color * 0.85,
                  u_highlight * 0.30 * pulse);
        col += u_highlight_color * rim * u_highlight * 0.85 * pulse;
        col += u_highlight_color * u_highlight * 0.12 * pulse;
    }

    vec3 to_frag = v_world - u_cam;
    float dist = length(to_frag);
    float fog = 1.0 - exp(-u_fog_density * u_fog_density * dist * dist);
    float height_haze = exp(-max(v_world.y, 0.0) * 0.10)
                      * (1.0 - exp(-dist * 0.010)) * 0.20;
    float inscatter = pow(max(dot(normalize(to_frag), u_sun_dir), 0.0), 6.0);
    vec3 haze_col = mix(u_fog_color, u_sun_color * 0.42, inscatter * 0.65);
    col = mix(col, haze_col, clamp(fog + height_haze * (1.0 - fog), 0.0, 0.92));

    if (any(isnan(col)) || any(isinf(col))) col = vec3(0.0);
    f_color = vec4(col, alpha);
    f_gbuf = vec4(oct_encode(n), v_viewz, rough);
}
"""

SHADOW_VERT = """
#version 330
in vec3 in_pos;
in vec2 in_uv;
#ifdef INSTANCED
in vec4 in_m0; in vec4 in_m1; in vec4 in_m2; in vec4 in_m3;
uniform mat4 u_vp;
#else
uniform mat4 u_mvp;
#endif
uniform vec2 u_uv_scale;
uniform vec2 u_uv_offset;
out vec2 v_uv;
void main() {
    v_uv = in_uv * u_uv_scale + u_uv_offset;
#ifdef INSTANCED
    gl_Position = u_vp * mat4(in_m0, in_m1, in_m2, in_m3) * vec4(in_pos, 1.0);
#else
    gl_Position = u_mvp * vec4(in_pos, 1.0);
#endif
}
"""
SHADOW_FRAG = """
#version 330
in vec2 v_uv;
out vec4 f;
uniform sampler2D u_tex;
uniform float u_use_tex;
uniform float u_alpha_test;
void main() {
    if (u_use_tex > 0.5 && u_alpha_test > 0.0
        && texture(u_tex, v_uv).a < u_alpha_test) discard;
    f = vec4(gl_FragCoord.z, 0.0, 0.0, 1.0);
}
"""

OUTLINE_VERT = """
#version 330
in vec3 in_pos;
in vec3 in_norm;
in vec2 in_uv;
#ifdef INSTANCED
in vec4 in_m0; in vec4 in_m1; in vec4 in_m2; in vec4 in_m3;
uniform mat4 u_vp;
#else
uniform mat4 u_mvp;
#endif
uniform vec2 u_uv_scale;
uniform vec2 u_uv_offset;
uniform float u_width_px;
uniform vec2 u_viewport;
out vec2 v_uv;
void main() {
    v_uv = in_uv * u_uv_scale + u_uv_offset;
#ifdef INSTANCED
    mat4 mvp = u_vp * mat4(in_m0, in_m1, in_m2, in_m3);
#else
    mat4 mvp = u_mvp;
#endif
    vec4 clip = mvp * vec4(in_pos, 1.0);
    vec2 cn = (mvp * vec4(in_norm, 0.0)).xy;
    float len = length(cn);
    vec2 dir = len > 1e-6 ? cn / len : vec2(0.0);
    // constant screen-space width: offset in NDC, scaled by w
    clip.xy += dir * (2.0 * u_width_px / u_viewport) * clip.w;
    gl_Position = clip;
}
"""
OUTLINE_FRAG = """
#version 330
in vec2 v_uv;
out vec4 f;
uniform vec3 u_color;
uniform sampler2D u_tex;
uniform float u_use_tex;
uniform float u_alpha_test;
void main() {
    if (u_use_tex > 0.5 && u_alpha_test > 0.0
        && texture(u_tex, v_uv).a < u_alpha_test) discard;
    f = vec4(u_color, 1.0);
}
"""

SKY_VERT = """
#version 330
in vec2 in_pos;
out vec2 v_ndc;
void main() { v_ndc = in_pos; gl_Position = vec4(in_pos, 0.9999, 1.0); }
"""
SKY_FRAG = """
#version 330
in vec2 v_ndc;
layout(location = 0) out vec4 f;
layout(location = 1) out vec4 f_gbuf;
uniform mat4 u_inv_vp;
uniform vec3 u_cam;
uniform vec3 u_sun_dir;
uniform vec3 u_sun_color;
uniform vec3 u_sky_top;
uniform vec3 u_sky_horizon;
uniform vec3 u_ground_color;
uniform float u_far;
void main() {
    vec4 p = u_inv_vp * vec4(v_ndc, 1.0, 1.0);
    vec3 dir = normalize(p.xyz / p.w - u_cam);
    float t = clamp(dir.y, -1.0, 1.0);
    vec3 col;
    if (t >= 0.0) col = mix(u_sky_horizon, u_sky_top, pow(t, 0.62));
    else col = mix(u_sky_horizon, u_ground_color, pow(-t, 0.5));
    float sd = max(dot(dir, u_sun_dir), 0.0);
    col += u_sun_color * (pow(sd, 600.0) * 5.0 + pow(sd, 90.0) * 0.85
                        + pow(sd, 18.0) * 0.34 + pow(sd, 3.0) * 0.12);
    float cl = sin(dir.x * 7.0 + dir.y * 22.0) * sin(dir.z * 5.0 - dir.y * 14.0);
    float cloud = smoothstep(0.55, 0.95, cl) * smoothstep(0.02, 0.22, dir.y) * 0.16;
    col = mix(col, vec3(1.05, 1.03, 1.0), cloud);
    f = vec4(col, 1.0);
    f_gbuf = vec4(0.5, 0.5, u_far, 1.0);   // sky: depth=far, normal masked by depth
}
"""

PART_VERT = """
#version 330
in vec2 in_corner;
in vec3 in_center;
in float in_size;
in vec4 in_color;
uniform mat4 u_vp;
uniform vec3 u_cam_right;
uniform vec3 u_cam_up;
out vec2 v_uv;
out vec4 v_color;
void main() {
    v_uv = in_corner * 0.5 + 0.5;
    v_color = in_color;
    vec3 wp = in_center + (u_cam_right * in_corner.x + u_cam_up * in_corner.y) * in_size;
    gl_Position = u_vp * vec4(wp, 1.0);
}
"""
PART_FRAG = """
#version 330
in vec2 v_uv;
in vec4 v_color;
out vec4 f;
void main() {
    float d = length(v_uv - 0.5) * 2.0;
    float a = smoothstep(1.0, 0.15, d) * v_color.a;
    if (a < 0.003) discard;
    f = vec4(v_color.rgb, a);
}
"""

POST_VERT = """
#version 330
in vec2 in_pos;
out vec2 v_uv;
void main() { v_uv = in_pos * 0.5 + 0.5; gl_Position = vec4(in_pos, 0.0, 1.0); }
"""
BLUR_FRAG = """
#version 330
in vec2 v_uv;
out vec4 f;
uniform sampler2D u_tex;
uniform vec2 u_dir;
uniform float u_threshold;
vec3 tap(vec2 uv) {
    vec3 c = texture(u_tex, uv).rgb;
    if (u_threshold > 0.0) {
        float lum = max(c.r, max(c.g, c.b));
        c *= smoothstep(u_threshold, u_threshold + 0.55, lum);
    }
    return c;
}
void main() {
    vec2 o1 = u_dir * 1.3846;
    vec2 o2 = u_dir * 3.2308;
    vec3 s = tap(v_uv) * 0.2270;
    s += tap(v_uv + o1) * 0.3162;
    s += tap(v_uv - o1) * 0.3162;
    s += tap(v_uv + o2) * 0.0703;
    s += tap(v_uv - o2) * 0.0703;
    f = vec4(s, 1.0);
}
"""

# Depth AO: half-res. For each pixel, taps at a world-scaled screen radius
# that are significantly CLOSER than the centre occlude it. This is a depth
# approximation (no hemisphere integration) — labelled depth AO, not SSAO.
AO_FRAG = """
#version 330
in vec2 v_uv;
out vec4 f;
uniform sampler2D u_gbuf;
uniform float u_radius_px;    // tap radius in half-res pixels at centre depth scale
uniform float u_bias;
uniform float u_far;
vec3 oct_decode(vec2 e) {
    vec2 p = e * 2.0 - 1.0;
    vec3 n = vec3(p.x, p.y, 1.0 - abs(p.x) - abs(p.y));
    if (n.z < 0.0)
        n.xy = (1.0 - abs(n.yx)) * sign(vec2(n.x == 0.0 ? 1.0 : n.x,
                                             n.y == 0.0 ? 1.0 : n.y));
    return normalize(n);
}
void main() {
    vec4 g = texture(u_gbuf, v_uv);
    float d = g.z;
    if (d >= u_far * 0.999) { f = vec4(1.0); return; }
    vec3 n = oct_decode(g.xy);
    vec2 px = 1.0 / vec2(textureSize(u_gbuf, 0));
    // world radius -> screen: radius shrinks with depth (u_radius_px is at 1 m)
    float r = clamp(u_radius_px / max(d, 0.2), 1.0, 48.0);
    vec2 taps[12] = vec2[12](
        vec2(1.0, 0.0), vec2(-1.0, 0.0), vec2(0.0, 1.0), vec2(0.0, -1.0),
        vec2(0.7, 0.7), vec2(-0.7, 0.7), vec2(0.7, -0.7), vec2(-0.7, -0.7),
        vec2(0.38, 0.92), vec2(-0.38, -0.92), vec2(0.92, -0.38), vec2(-0.92, 0.38));
    float occ = 0.0;
    for (int i = 0; i < 12; i++) {
        float ring = (i < 4) ? 0.45 : 1.0;
        vec4 gs = texture(u_gbuf, v_uv + taps[i] * r * ring * px);
        float ds = gs.z;
        if (ds >= u_far * 0.999) continue;
        float closer = d - ds;                 // >0: tap surface is nearer
        // occlude only within the AO range; fade with distance difference
        float w = smoothstep(u_bias, u_bias * 4.0, closer)
                * (1.0 - smoothstep(0.4, 1.6, closer));
        // taps behind the surface plane (normal-facing) occlude less
        w *= 0.35 + 0.65 * clamp(dot(n, oct_decode(gs.xy)) * 0.5 + 0.5, 0.0, 1.0);
        occ += w;
    }
    float ao = clamp(1.0 - occ / 12.0 * 1.6, 0.0, 1.0);
    f = vec4(vec3(ao), 1.0);
}
"""
AO_APPLY_FRAG = """
#version 330
in vec2 v_uv;
out vec4 f;
uniform sampler2D u_scene;
uniform sampler2D u_ao;
uniform sampler2D u_gbuf;
uniform float u_strength;
void main() {
    vec3 col = texture(u_scene, v_uv).rgb;
    float d = texture(u_gbuf, v_uv).z;
    vec2 px = 1.0 / vec2(textureSize(u_ao, 0));
    float sum = 0.0, wsum = 0.0;
    for (int x = -1; x <= 1; x++)
        for (int y = -1; y <= 1; y++) {
            vec2 uv = v_uv + vec2(x, y) * px;
            float ds = texture(u_gbuf, uv).z;
            float w = exp(-abs(ds - d) * 6.0);   // bilateral by depth
            sum += texture(u_ao, uv).r * w;
            wsum += w;
        }
    float ao = sum / max(wsum, 1e-5);
    // ambient-fraction approximation: cap total darkening at u_strength
    col *= mix(1.0, ao, u_strength);
    f = vec4(col, 1.0);
}
"""

DOF_BLUR_FRAG = """
#version 330
in vec2 v_uv;
out vec4 f;
uniform sampler2D u_scene;
uniform sampler2D u_gbuf;
uniform float u_focus;
uniform float u_aperture_px;   // max CoC radius, full-res pixels
float coc_px(float depth) {
    return u_aperture_px * clamp(abs(1.0 - u_focus / max(depth, 0.05)), 0.0, 1.0);
}
void main() {
    float d = texture(u_gbuf, v_uv).z;
    float coc = coc_px(d) * 0.5;              // half-res pixels
    vec2 px = 1.0 / vec2(textureSize(u_scene, 0));
    vec2 taps[16] = vec2[16](
        vec2(-0.94, -0.40), vec2(0.94, 0.40), vec2(-0.09, -0.99), vec2(0.09, 0.99),
        vec2(-0.72, 0.69), vec2(0.72, -0.69), vec2(-0.99, 0.09), vec2(0.99, -0.09),
        vec2(-0.45, -0.89), vec2(0.45, 0.89), vec2(-0.89, 0.45), vec2(0.89, -0.45),
        vec2(-0.25, 0.25), vec2(0.25, -0.25), vec2(-0.25, -0.25), vec2(0.25, 0.25));
    vec3 sum = texture(u_scene, v_uv).rgb;
    float wsum = 1.0;
    for (int i = 0; i < 16; i++) {
        vec2 uv = v_uv + taps[i] * coc * px;
        float dt = texture(u_gbuf, uv).z;
        // reduce foreground bleed: taps much sharper than centre weigh less
        float w = clamp(coc_px(dt) / max(coc_px(d), 1.0), 0.15, 1.0);
        sum += texture(u_scene, uv).rgb * w;
        wsum += w;
    }
    f = vec4(sum / wsum, 1.0);
}
"""
DOF_COMP_FRAG = """
#version 330
in vec2 v_uv;
out vec4 f;
uniform sampler2D u_scene;
uniform sampler2D u_blur;
uniform sampler2D u_gbuf;
uniform float u_focus;
uniform float u_aperture_px;
void main() {
    float d = texture(u_gbuf, v_uv).z;
    float coc = u_aperture_px * clamp(abs(1.0 - u_focus / max(d, 0.05)), 0.0, 1.0);
    float k = smoothstep(1.5, 6.0, coc);       // sharp near focus plane
    f = vec4(mix(texture(u_scene, v_uv).rgb, texture(u_blur, v_uv).rgb, k), 1.0);
}
"""

COMPOSITE_FRAG = """
#version 330
in vec2 v_uv;
out vec4 f;
uniform sampler2D u_scene;
uniform sampler2D u_bloom;
uniform sampler2D u_bloom2;
uniform sampler2D u_ao;
uniform float u_ao_strength;
uniform float u_bloom_strength;
uniform float u_exposure;
uniform float u_vignette;
uniform float u_dither;
vec3 aces(vec3 x) {
    return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0);
}
float hash(vec2 p) {
    return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}
void main() {
    vec2 px = 1.0 / vec2(textureSize(u_scene, 0));
    vec3 col = (texture(u_scene, v_uv + px * vec2(-0.5, -0.5)).rgb
              + texture(u_scene, v_uv + px * vec2(0.5, -0.5)).rgb
              + texture(u_scene, v_uv + px * vec2(-0.5, 0.5)).rgb
              + texture(u_scene, v_uv + px * vec2(0.5, 0.5)).rgb) * 0.25;
    // depth AO fused here (was a separate full-res 9-tap bilateral pass,
    // measured 0.66s/frame in software GL; quarter-res AO tex bilinear)
    if (u_ao_strength > 0.0)
        col *= mix(1.0, texture(u_ao, v_uv).r, u_ao_strength);
    col += (texture(u_bloom, v_uv).rgb + texture(u_bloom2, v_uv).rgb * 0.6)
         * u_bloom_strength;
    col *= u_exposure;
    col = aces(col);
    col = pow(col, vec3(1.0 / 2.2));
    // grade in display space (V2 graded pre-gamma; numbers re-tune once)
    float lum = dot(col, vec3(0.299, 0.587, 0.114));
    col = mix(vec3(lum), col, 1.04);
    col += vec3(0.028, 0.012, -0.018) * smoothstep(0.45, 1.0, lum);
    col += vec3(-0.012, 0.006, 0.026) * (1.0 - smoothstep(0.0, 0.45, lum));
    col = mix(col, col * col * (3.0 - 2.0 * col), 0.22);
    float d = distance(v_uv, vec2(0.5, 0.52));
    col *= 1.0 - u_vignette * smoothstep(0.55, 1.05, d);
    col += (hash(gl_FragCoord.xy) - 0.5) / 255.0 * u_dither;
    f = vec4(col, 1.0);
}
"""


def _prog(ctx, vert, frag, instanced=False):
    if instanced:
        vert = vert.replace("#version 330", "#version 330\n#define INSTANCED 1", 1)
    return ctx.program(vertex_shader=vert, fragment_shader=frag)


# --------------------------------------------------------------------- renderer
class _CacheEntry:
    __slots__ = ("key", "vao", "buffers", "mesh_uuid", "version", "last_frame",
                 "legacy_id")

    def __init__(self, key, vao, buffers, mesh_uuid, version, legacy_id=None):
        self.key, self.vao, self.buffers = key, vao, buffers
        self.mesh_uuid, self.version = mesh_uuid, version
        self.last_frame = -1
        self.legacy_id = legacy_id

    def release(self):
        try:
            self.vao.release()
        except Exception:
            pass
        for b in self.buffers:
            try:
                b.release()
            except Exception:
                pass


class Renderer:
    """ModernGL forward renderer V3. See module docstring for the contract."""

    def __init__(self, width, height, supersample=1.25, shadow_size=2048,
                 max_vao_entries=1024, max_particles=8192):
        self.w, self.h = int(width), int(height)
        self.sw = int(round(width * supersample / 2) * 2)
        self.sh = int(round(height * supersample / 2) * 2)
        self.supersample = supersample
        self.shadow_size = int(shadow_size)
        self.max_vao_entries = int(max_vao_entries)
        self.post = PostSettings()
        self.frustum_culling = True
        self.shadow_culling = True
        self.outline_from_highlight = False
        self.shadow_every = 1
        self.dynamic = False          # legacy compat: release all VAOs per frame
        self.outline_hook = None      # legacy compat hook(self, vp, cam, fov)
        self.profile_sync = False     # True: ctx.finish() around timed passes
        self.timings = {}             # last frame: pass -> seconds (wall)
        self.timings_total = {}
        self.stats = {}               # last frame counters
        self.frames_rendered = 0

        self.ctx = moderngl.create_standalone_context()
        ctx = self.ctx
        self.prog = _prog(ctx, VERT, FRAG)
        self.prog_inst = _prog(ctx, VERT, FRAG, instanced=True)
        self.shadow_prog = _prog(ctx, SHADOW_VERT, SHADOW_FRAG)
        self.shadow_prog_inst = _prog(ctx, SHADOW_VERT, SHADOW_FRAG, instanced=True)
        self.outline_prog = _prog(ctx, OUTLINE_VERT, OUTLINE_FRAG)
        self.outline_prog_inst = _prog(ctx, OUTLINE_VERT, OUTLINE_FRAG, instanced=True)
        self.sky_prog = _prog(ctx, SKY_VERT, SKY_FRAG)
        self.part_prog = _prog(ctx, PART_VERT, PART_FRAG)
        self.blur_prog = _prog(ctx, POST_VERT, BLUR_FRAG)
        self.ao_prog = _prog(ctx, POST_VERT, AO_FRAG)
        self.ao_apply_prog = _prog(ctx, POST_VERT, AO_APPLY_FRAG)
        self.dof_blur_prog = _prog(ctx, POST_VERT, DOF_BLUR_FRAG)
        self.dof_comp_prog = _prog(ctx, POST_VERT, DOF_COMP_FRAG)
        self.comp_prog = _prog(ctx, POST_VERT, COMPOSITE_FRAG)
        self._progs = {"main": self.prog, "main_inst": self.prog_inst,
                       "shadow": self.shadow_prog,
                       "shadow_inst": self.shadow_prog_inst,
                       "outline": self.outline_prog,
                       "outline_inst": self.outline_prog_inst}

        quad = np.array([-1, -1, 1, -1, -1, 1, 1, 1], dtype="f4")
        self.quad_vbo = ctx.buffer(quad.tobytes())
        self._quad_vaos = {}
        for name, prog in [("sky", self.sky_prog), ("blur", self.blur_prog),
                           ("ao", self.ao_prog), ("ao_apply", self.ao_apply_prog),
                           ("dof_blur", self.dof_blur_prog),
                           ("dof_comp", self.dof_comp_prog),
                           ("comp", self.comp_prog)]:
            self._quad_vaos[name] = ctx.vertex_array(
                prog, [(self.quad_vbo, "2f", "in_pos")])

        def hdr_tex(w, h):
            t = ctx.texture((w, h), 4, dtype="f2")
            t.filter = (moderngl.LINEAR, moderngl.LINEAR)
            t.repeat_x = t.repeat_y = False
            return t

        # MRT G-buffer-lite: colour + packed normal/depth/roughness, shared depth.
        # Transparent/outline/particles render into a colour-only FBO sharing
        # the same colour texture and depth renderbuffer, so they depth-test
        # against opaque geometry without corrupting the G-buffer.
        self.scene_tex = hdr_tex(self.sw, self.sh)
        self.gbuf_tex = hdr_tex(self.sw, self.sh)
        self.depth_rb = ctx.depth_renderbuffer((self.sw, self.sh))
        self.mrt_fbo = ctx.framebuffer(
            color_attachments=[self.scene_tex, self.gbuf_tex],
            depth_attachment=self.depth_rb)
        self.color_fbo = ctx.framebuffer(color_attachments=[self.scene_tex],
                                         depth_attachment=self.depth_rb)
        # legacy attribute names (V2 scenes/tools may poke these)
        self.msaa_fbo = self.mrt_fbo
        self.scene_fbo = self.color_fbo

        self.post_a = hdr_tex(self.sw, self.sh)
        self.post_a_fbo = ctx.framebuffer(color_attachments=[self.post_a])
        self.post_b = hdr_tex(self.sw, self.sh)
        self.post_b_fbo = ctx.framebuffer(color_attachments=[self.post_b])
        hw, hh = max(self.sw // 4, 1), max(self.sh // 4, 1)
        self.ao_tex = hdr_tex(hw, hh)
        self.ao_fbo = ctx.framebuffer(color_attachments=[self.ao_tex])
        self.dof_tex = hdr_tex(max(self.sw // 2, 1), max(self.sh // 2, 1))
        self.dof_fbo = ctx.framebuffer(color_attachments=[self.dof_tex])

        self.bloom_levels = []
        w, h = max(self.sw // 4, 1), max(self.sh // 4, 1)
        for _ in range(2):
            tex_a, tex_b = hdr_tex(w, h), hdr_tex(w, h)
            self.bloom_levels.append(
                (tex_a, ctx.framebuffer(color_attachments=[tex_a]),
                 tex_b, ctx.framebuffer(color_attachments=[tex_b])))
            w, h = max(w // 2, 1), max(h // 2, 1)

        self.out_tex = ctx.texture((self.w, self.h), 4, dtype="f1")
        self.out_fbo = ctx.framebuffer(color_attachments=[self.out_tex])
        self.shadow_tex = ctx.depth_texture((self.shadow_size, self.shadow_size))
        # moderngl depth textures default to compare_func='<='; sampling
        # one through sampler2D (manual PCF in FRAG) is then undefined and
        # llvmpipe returns 0 -> whole scene shadowed (measured 2026-12-16
        # capability Test 08: AO/shadow variants identical, no cast shadow).
        self.shadow_tex.compare_func = ""
        self.shadow_tex.filter = (moderngl.LINEAR, moderngl.LINEAR)
        self.shadow_tex.repeat_x = self.shadow_tex.repeat_y = False
        self.shadow_fbo = ctx.framebuffer(depth_attachment=self.shadow_tex)
        self._shadow_vp_cache = None
        self._frame_no = 0

        self._dummy_tex = ctx.texture((1, 1), 4, bytes([255, 255, 255, 255]))
        self._vao_cache = OrderedDict()       # key -> _CacheEntry (LRU)
        self._mesh_registry = {}              # id(legacy mesh) -> [mesh, uuid, version, bounds]
        self._mesh_versions = {}              # uuid -> last seen version (MeshV3)
        self._tex_cache = {}                  # name -> [tex, fingerprint]
        self._env_tex = None
        self._transient = []                  # entries to release after frame

        # preallocated instanced particles (no per-frame GL allocation)
        self._max_particles = int(max_particles)
        corners = np.array([[-1, -1], [1, -1], [-1, 1], [1, 1]], dtype="f4")
        self._part_corner_vbo = ctx.buffer(corners.tobytes())
        self._part_buffers = None
        self._part_vao = None
        self._alloc_particles(self._max_particles)

    # ------------------------------------------------------------ resources
    def _alloc_particles(self, capacity):
        ctx = self.ctx
        if self._part_vao is not None:
            self._part_vao.release()
        if self._part_buffers:
            for b in self._part_buffers:
                b.release()
        center = ctx.buffer(reserve=capacity * 3 * 4, dynamic=True)
        size = ctx.buffer(reserve=capacity * 4, dynamic=True)
        color = ctx.buffer(reserve=capacity * 4 * 4, dynamic=True)
        self._part_buffers = [center, size, color]
        self._part_vao = ctx.vertex_array(self.part_prog, [
            (self._part_corner_vbo, "2f", "in_corner"),
            (center, "3f/i", "in_center"),
            (size, "1f/i", "in_size"),
            (color, "4f/i", "in_color"),
        ])
        self._max_particles = capacity

    def _mesh_identity(self, mesh):
        """(uuid, version, bounds, legacy_id|None). Never keyed by id alone:
        legacy meshes are held by strong ref in the registry while cached,
        so their id cannot be reused by a different mesh."""
        if isinstance(mesh, MeshV3):
            seen = self._mesh_versions.get(mesh.uuid)
            if seen is not None and seen != mesh.version:
                self._release_uuid(mesh.uuid)     # stale version VAOs
            self._mesh_versions[mesh.uuid] = mesh.version
            return mesh.uuid, mesh.version, mesh.bounds, None
        ent = self._mesh_registry.get(id(mesh))
        if ent is None or ent[0] is not mesh:
            ent = [mesh, _uuid.uuid4().hex, 0, mesh_bounds(mesh)]
            self._mesh_registry[id(mesh)] = ent
        return ent[1], ent[2], ent[3], id(mesh)

    def invalidate_mesh(self, mesh):
        """Call after mutating a legacy mesh's arrays in place."""
        if isinstance(mesh, MeshV3):
            mesh.version += 1
            mesh._bounds = None
            self._release_uuid(mesh.uuid)
            self._mesh_versions[mesh.uuid] = mesh.version
            return
        ent = self._mesh_registry.get(id(mesh))
        if ent is not None and ent[0] is mesh:
            ent[2] += 1
            ent[3] = mesh_bounds(mesh)
            self._release_uuid(ent[1])

    def release_mesh(self, mesh):
        """Release all GL buffers for a mesh and drop its registry reference."""
        if isinstance(mesh, MeshV3):
            self._release_uuid(mesh.uuid)
            self._mesh_versions.pop(mesh.uuid, None)
            return
        ent = self._mesh_registry.pop(id(mesh), None)
        if ent is not None:
            self._release_uuid(ent[1])

    def _release_uuid(self, mesh_uuid):
        for key in [k for k, e in self._vao_cache.items()
                    if e.mesh_uuid == mesh_uuid]:
            self._vao_cache.pop(key).release()

    def clear_vao_cache(self):
        for entry in self._vao_cache.values():
            entry.release()
        self._vao_cache.clear()
        self._mesh_registry.clear()
        self._mesh_versions.clear()

    @property
    def vao_cache_size(self):
        return len(self._vao_cache)

    def _evict_if_needed(self):
        while len(self._vao_cache) > self.max_vao_entries:
            key, entry = next(iter(self._vao_cache.items()))
            if entry.last_frame == self._frame_no and len(self._vao_cache) > 1:
                # everything is hot this frame; allow temporary overflow
                if all(e.last_frame == self._frame_no
                       for e in self._vao_cache.values()):
                    break
                self._vao_cache.move_to_end(key)
                continue
            del self._vao_cache[key]
            entry.release()
            self.stats["vao_evictions"] = self.stats.get("vao_evictions", 0) + 1
            # drop legacy registry ref once no VAOs remain for that mesh,
            # so the mesh can be GC'd and its id safely reused later
            if entry.legacy_id is not None and not any(
                    e.mesh_uuid == entry.mesh_uuid
                    for e in self._vao_cache.values()):
                self._mesh_registry.pop(entry.legacy_id, None)

    def _build_vao(self, kind, mesh, matrices=None):
        ctx = self.ctx
        prog = self._progs[kind]
        data = np.hstack([np.asarray(mesh.pos, np.float32),
                          np.asarray(mesh.norm, np.float32),
                          np.asarray(mesh.uv, np.float32)]).astype("f4")
        vbo = ctx.buffer(data.tobytes())
        ibo = ctx.buffer(np.asarray(mesh.idx, np.uint32).astype("u4").tobytes())
        if kind.startswith("shadow"):
            attrs = [(vbo, "3f 12x 2f", "in_pos", "in_uv")]
        else:
            attrs = [(vbo, "3f 3f 2f", "in_pos", "in_norm", "in_uv")]
        buffers = [vbo, ibo]
        if matrices is not None:
            # one buffer per matrix column: '4f/i' is the well-supported form
            cols = np.transpose(np.asarray(matrices, np.float64),
                                (0, 2, 1)).astype("f4")   # (N, col, row)
            for c in range(4):
                buf = ctx.buffer(np.ascontiguousarray(cols[:, c]).tobytes())
                buffers.append(buf)
                attrs.append((buf, "4f/i", f"in_m{c}"))
        vao = ctx.vertex_array(prog, attrs, ibo)
        self.stats["vao_uploads"] = self.stats.get("vao_uploads", 0) + 1
        return vao, buffers

    def _vao_for(self, item, kind):
        """kind: main|shadow|outline (+_inst for InstancedItem)."""
        mesh = item.mesh
        mesh_uuid, version, _bounds, legacy_id = self._mesh_identity(mesh)
        instanced = isinstance(item, InstancedItem)
        if instanced:
            key = (mesh_uuid, version, kind, item.uuid, item.version)
        else:
            key = (mesh_uuid, version, kind)
        if getattr(item, "dynamic", False):
            vao, buffers = self._build_vao(
                kind, mesh, item.matrices if instanced else None)
            entry = _CacheEntry(key, vao, buffers, mesh_uuid, version, legacy_id)
            entry.last_frame = self._frame_no
            self._transient.append(entry)
            return entry
        entry = self._vao_cache.get(key)
        if entry is not None:
            entry.last_frame = self._frame_no
            self._vao_cache.move_to_end(key)
            return entry
        matrices = item.matrices if instanced else None
        vao, buffers = self._build_vao(kind, mesh, matrices)
        entry = _CacheEntry(key, vao, buffers, mesh_uuid, version, legacy_id)
        entry.last_frame = self._frame_no
        self._vao_cache[key] = entry
        self._evict_if_needed()
        return entry

    def vao_for(self, mesh, prog=None):
        """Legacy V2 helper: VAO for a mesh (main or shadow program)."""
        kind = "shadow" if prog is self.shadow_prog else "main"
        fake = Item(mesh, Material(), np.eye(4))
        return self._vao_for(fake, kind).vao

    # ------------------------------------------------------------ textures
    @staticmethod
    def _fingerprint(array, wrap_s, wrap_t):
        a = np.asarray(array)
        step_y = max(a.shape[0] // 16, 1)
        step_x = max(a.shape[1] // 16, 1)
        sample = np.ascontiguousarray(a[::step_y, ::step_x])
        return (a.shape, str(a.dtype), hash(sample.tobytes()), wrap_s, wrap_t)

    def texture_for(self, name, array, wrap_s="repeat", wrap_t="repeat"):
        """Cached by name; re-uploads (releasing the old GL texture) if the
        array shape/content fingerprint or wrap mode changed under that name."""
        if array is None:
            ent = self._tex_cache.get(name)
            if ent is None:
                raise KeyError(f"texture {name!r} not uploaded and no array given")
            return ent[0]
        fp = self._fingerprint(array, wrap_s, wrap_t)
        ent = self._tex_cache.get(name)
        if ent is not None and ent[1] == fp:
            return ent[0]
        if ent is not None:
            ent[0].release()
        arr = np.asarray(array)
        if arr.ndim == 2:
            arr = arr[:, :, None]
        if arr.shape[2] == 1:
            arr = np.repeat(arr, 4, axis=2)
        elif arr.shape[2] == 3:
            arr = np.dstack([arr, np.full(arr.shape[:2], 255, np.uint8)])
        tex = self.ctx.texture((arr.shape[1], arr.shape[0]), 4,
                               np.flipud(arr).astype("u1").tobytes())
        tex.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
        tex.repeat_x = wrap_s in ("repeat", "mirror")
        tex.repeat_y = wrap_t in ("repeat", "mirror")
        tex.build_mipmaps()
        tex.anisotropy = 8.0
        self._tex_cache[name] = [tex, fp]
        return tex

    def invalidate_texture(self, name):
        ent = self._tex_cache.pop(name, None)
        if ent is not None:
            ent[0].release()

    def _bind_texture_slot(self, tex_ref, location):
        name, array, ws, wt = _tex_name_array(tex_ref)
        if name is None:
            self._dummy_tex.use(location=location)
            return None
        tex = self.texture_for(name, array, ws, wt)
        tex.use(location=location)
        return tex

    def set_env_texture(self, name, array):
        self._env_tex = self.texture_for(name, array)

    @staticmethod
    def _write_mat(uniform, m):
        uniform.write(np.ascontiguousarray(
            np.asarray(m, dtype=np.float64).T, dtype="f4").tobytes())

    @contextmanager
    def _timed(self, name):
        if self.profile_sync:
            self.ctx.finish()
        t0 = time.perf_counter()
        yield
        if self.profile_sync:
            self.ctx.finish()
        dt = time.perf_counter() - t0
        self.timings[name] = self.timings.get(name, 0.0) + dt
        self.timings_total[name] = self.timings_total.get(name, 0.0) + dt

    def _set_cull(self, double_sided, front=False):
        ctx = self.ctx
        ctx.enable(moderngl.CULL_FACE)
        try:
            ctx.cull_face = "front" if front else "back"
        except Exception:
            pass
        if double_sided and not front:
            ctx.disable(moderngl.CULL_FACE)

    # ------------------------------------------------------------ draw helpers
    def _draw_item(self, item, vp, view, time_s, kind="main"):
        ctx = self.ctx
        instanced = isinstance(item, InstancedItem)
        prog = self._progs[kind + ("_inst" if instanced else "")]
        m = item.material
        self._set_cull(m.double_sided)
        if instanced:
            self._write_mat(prog["u_vp"], vp)
        else:
            self._write_mat(prog["u_mvp"], vp @ item.matrix)
            self._write_mat(prog["u_model"], item.matrix)
            m3 = item.matrix[:3, :3]
            nm = m3 / np.maximum(np.sum(m3 * m3, axis=0), 1e-12)
            prog["u_normal_mat"].write(
                np.ascontiguousarray(nm.T, dtype="f4").tobytes())
        self._write_mat(prog["u_view"], view)
        prog["u_color"].value = tuple(float(c) for c in m.color[:3])
        prog["u_roughness"].value = float(m.roughness)
        prog["u_metalness"].value = float(m.metallic)
        prog["u_alpha"].value = float(m.alpha)
        prog["u_alpha_test"].value = float(m.alpha_test)
        prog["u_emissive"].value = tuple(float(c) for c in m.emissive[:3])
        prog["u_emissive_strength"].value = float(m.emissive_strength)
        prog["u_clearcoat"].value = float(m.clearcoat)
        prog["u_highlight"].value = float(getattr(item, "highlight", 0.0))
        prog["u_bump_strength"].value = float(m.bump_strength)
        prog["u_normal_strength"].value = float(m.normal_strength)
        prog["u_ao_strength"].value = float(m.ao_strength)
        prog["u_fresnel_strength"].value = float(m.fresnel_strength)
        prog["u_translucency"].value = float(m.translucency)
        prog["u_spec_boost"].value = float(m.spec_boost)
        prog["u_ripple"].value = float(m.ripple)
        prog["u_reflect_strength"].value = float(m.reflect_strength)
        prog["u_uv_scale"].value = tuple(m.tex_repeat)
        _io = getattr(item, "uv_offset", (0.0, 0.0))
        prog["u_uv_offset"].value = (_io[0] + m.uv_offset[0],
                                     _io[1] + m.uv_offset[1])
        clip = getattr(item, "clip", None)
        if clip is not None:
            prog["u_clip_on"].value = 1.0
            prog["u_clip"].value = tuple(float(c) for c in clip)
        else:
            prog["u_clip_on"].value = 0.0
        tex = self._bind_texture_slot(m.texture, 0)
        prog["u_use_tex"].value = 1.0 if tex is not None else 0.0
        if tex is not None:
            prog["u_texel"].value = (m.tex_repeat[0] / tex.width,
                                     m.tex_repeat[1] / tex.height)
        for slot, ref, uniform in [
                (3, m.normal_texture, "u_use_normal_tex"),
                (4, m.metallic_roughness_texture, "u_use_mr_tex"),
                (5, m.ao_texture, "u_use_ao_tex"),
                (6, m.emissive_texture, "u_use_emissive_tex")]:
            bound = self._bind_texture_slot(ref, slot)
            prog[uniform].value = 1.0 if bound is not None else 0.0
        entry = self._vao_for(item, kind + ("_inst" if instanced else ""))
        if instanced:
            entry.vao.render(instances=item.count)
            self.stats["instances"] = self.stats.get("instances", 0) + item.count
            self.stats["triangles"] = self.stats.get("triangles", 0) \
                + item.mesh.tri_count * item.count
        else:
            entry.vao.render()
            self.stats["triangles"] = self.stats.get("triangles", 0) \
                + item.mesh.tri_count
        self.stats["draw_calls"] = self.stats.get("draw_calls", 0) + 1

    def _draw_outline(self, item, vp):
        instanced = isinstance(item, InstancedItem)
        prog = self._progs["outline" + ("_inst" if instanced else "")]
        m = item.material
        self._set_cull(False, front=True)     # inverted hull: back faces only
        if instanced:
            self._write_mat(prog["u_vp"], vp)
        else:
            self._write_mat(prog["u_mvp"], vp @ item.matrix)
        prog["u_uv_scale"].value = tuple(m.tex_repeat)
        prog["u_uv_offset"].value = tuple(getattr(item, "uv_offset", (0.0, 0.0)))
        prog["u_width_px"].value = float(m.outline_width_px) * self.supersample
        prog["u_viewport"].value = (float(self.sw), float(self.sh))
        col = m.outline_color if m.outline_color is not None \
            else OUTLINE_YELLOW_LINEAR
        prog["u_color"].value = tuple(float(c) for c in col[:3])
        prog["u_alpha_test"].value = float(m.alpha_test)
        tex = self._bind_texture_slot(m.texture, 0)
        prog["u_use_tex"].value = 1.0 if tex is not None else 0.0
        entry = self._vao_for(item, "outline" + ("_inst" if instanced else ""))
        if instanced:
            entry.vao.render(instances=item.count)
        else:
            entry.vao.render()
        self.stats["outline_draws"] = self.stats.get("outline_draws", 0) + 1
        self.stats["draw_calls"] = self.stats.get("draw_calls", 0) + 1
        self._set_cull(False)

    def _draw_shadow_caster(self, item, shadow_vp):
        instanced = isinstance(item, InstancedItem)
        prog = self._progs["shadow" + ("_inst" if instanced else "")]
        m = item.material
        self._set_cull(m.double_sided)
        if instanced:
            self._write_mat(prog["u_vp"], shadow_vp)
        else:
            self._write_mat(prog["u_mvp"], shadow_vp @ item.matrix)
        prog["u_uv_scale"].value = tuple(m.tex_repeat)
        prog["u_uv_offset"].value = tuple(getattr(item, "uv_offset", (0.0, 0.0)))
        prog["u_alpha_test"].value = float(m.alpha_test)
        tex = self._bind_texture_slot(m.texture, 0) \
            if m.alpha_test > 0 else None
        if tex is None:
            self._dummy_tex.use(location=0)
        prog["u_use_tex"].value = 1.0 if tex is not None else 0.0
        entry = self._vao_for(item, "shadow" + ("_inst" if instanced else ""))
        if instanced:
            entry.vao.render(instances=item.count)
        else:
            entry.vao.render()
        self.stats["shadow_casters"] = self.stats.get("shadow_casters", 0) + 1

    def _item_visible(self, item, planes):
        if not getattr(item, "visible", True):
            return False
        if planes is None:
            return True
        if isinstance(item, InstancedItem):
            center, radius = item.bounds
            return sphere_visible(planes, center, radius)
        _uuid_, _ver, bounds, _lid = self._mesh_identity(item.mesh)
        center, radius = world_sphere(item.matrix, bounds[0], bounds[1])
        return sphere_visible(planes, center, radius)

    @staticmethod
    def _item_center(item):
        if isinstance(item, InstancedItem):
            return item.bounds[0]
        return np.asarray(item.matrix, float)[:3, 3]

    # ------------------------------------------------------------ render
    def render(self, items, particles, cam_pos, cam_target, fov, env, time_s,
               shadow_center=None, near=0.1, far=220.0):
        ctx = self.ctx
        self._frame_no += 1
        self.timings = {}
        self.stats = {"draw_calls": 0, "triangles": 0, "culled": 0,
                      "vao_uploads": 0, "vao_evictions": 0}
        post = getattr(env, "post", None) or self.post
        items = [Item.from_legacy(it) for it in items]
        items = [it for it in items if getattr(it, "visible", True)]
        cam_pos = np.asarray(cam_pos, float)
        cam_target = np.asarray(cam_target, float)
        view = mat_look_at(cam_pos, cam_target)
        proj = mat_perspective(fov, self.w / self.h, near, far)
        vp = proj @ view
        planes = frustum_planes(vp) if self.frustum_culling else None

        visible, culled = [], 0
        for it in items:
            if self._item_visible(it, planes):
                visible.append(it)
            else:
                culled += 1
        self.stats["culled"] = culled
        self.stats["items"] = len(items)

        # ---- shadow pass (texel-snapped centre, alpha-tested casters)
        center = np.asarray(
            shadow_center if shadow_center is not None else cam_target, float)
        r = float(env.shadow_radius)
        snapped, texel = snap_shadow_center(center, env.sun_dir, r,
                                            self.shadow_size)
        self.stats["shadow_texel_m"] = texel
        up = (0, 0, 1) if abs(float(np.asarray(env.sun_dir)[1])) > 0.99 else (0, 1, 0)
        light_eye = snapped + np.asarray(env.sun_dir, float) * 60.0
        light_view = mat_look_at(light_eye, snapped, up=up)
        light_proj = mat_ortho(-r, r, -r, r,
                               max(1.0, 60.0 - (r + 20.0)), 60.0 + r + 20.0)
        do_shadow = self.shadow_every <= 1 \
            or (self._frame_no % self.shadow_every == 1) \
            or self._shadow_vp_cache is None
        if do_shadow:
            shadow_vp = light_proj @ light_view
            self._shadow_vp_cache = shadow_vp
        else:
            shadow_vp = self._shadow_vp_cache
        if do_shadow:
            with self._timed("shadow"):
                self.shadow_fbo.use()
                ctx.viewport = (0, 0, self.shadow_size, self.shadow_size)
                ctx.clear(depth=1.0)
                ctx.enable(moderngl.DEPTH_TEST)
                ctx.disable(moderngl.BLEND)
                ctx.depth_mask = True
                splanes = frustum_planes(shadow_vp) if self.shadow_culling else None
                for it in items:      # casters need not be camera-visible
                    if not it.cast_shadow:
                        continue
                    if splanes is not None and not self._item_visible(it, splanes):
                        continue
                    self._draw_shadow_caster(it, shadow_vp)

        # ---- scene pass (MRT: sky + opaque + hero transparent)
        with self._timed("scene"):
            self.mrt_fbo.use()
            ctx.viewport = (0, 0, self.sw, self.sh)
            ctx.clear(0.0, 0.0, 0.0, 1.0, depth=1.0)
            # sky pass below writes every G-buffer pixel (depth=far)
            ctx.disable(moderngl.DEPTH_TEST)
            ctx.depth_mask = False
            ctx.disable(moderngl.BLEND)
            sp = self.sky_prog
            self._write_mat(sp["u_inv_vp"], np.linalg.inv(vp))
            sp["u_cam"].value = tuple(cam_pos)
            sp["u_sun_dir"].value = tuple(np.asarray(env.sun_dir, float))
            sp["u_sun_color"].value = tuple(env.sun_color)
            sp["u_sky_top"].value = tuple(env.sky_top)
            sp["u_sky_horizon"].value = tuple(env.sky_horizon)
            sp["u_ground_color"].value = tuple(env.ground_ambient)
            sp["u_far"].value = float(far)
            self._quad_vaos["sky"].render(moderngl.TRIANGLE_STRIP)
            ctx.depth_mask = True
            ctx.enable(moderngl.DEPTH_TEST)

            for prog in (self.prog, self.prog_inst):
                prog["u_cam"].value = tuple(cam_pos)
                prog["u_sun_dir"].value = tuple(np.asarray(env.sun_dir, float))
                prog["u_sun_color"].value = tuple(env.sun_color)
                prog["u_fill_dir"].value = tuple(np.asarray(env.fill_dir, float))
                prog["u_fill_color"].value = tuple(env.fill_color)
                prog["u_sky_color"].value = tuple(env.sky_ambient)
                prog["u_ground_color"].value = tuple(env.ground_ambient)
                prog["u_fog_color"].value = tuple(env.fog_color)
                prog["u_fog_density"].value = float(env.fog_density)
                prog["u_highlight_color"].value = OUTLINE_YELLOW_LINEAR
                prog["u_time"].value = float(time_s)
                prog["u_shadow_strength"].value = float(env.shadow_strength)
                # normal offset scaled by shadow texel (V2: fixed 0.025 m)
                prog["u_shadow_normal_offset"].value = float(
                    min(max(texel * 1.2, 0.015), 0.06))
                self._write_mat(prog["u_shadow_vp"], shadow_vp)
                prog["u_shadow_map"].value = 1
                prog["u_tex"].value = 0
                prog["u_normal_tex"].value = 3
                prog["u_mr_tex"].value = 4
                prog["u_ao_tex"].value = 5
                prog["u_emissive_tex"].value = 6
                prog["u_env_tex"].value = 2
                prog["u_use_env"].value = 1.0 if self._env_tex is not None else 0.0
                prog["u_env_max_lod"].value = (
                    float(math.floor(math.log2(max(self._env_tex.width,
                                                   self._env_tex.height))))
                    if self._env_tex is not None else 0.0)
            self.shadow_tex.use(location=1)
            if self._env_tex is not None:
                self._env_tex.use(location=2)
            else:
                self._dummy_tex.use(location=2)

            opaque = [it for it in visible if not it.transparent]
            transparent = [it for it in visible if it.transparent]
            opaque.sort(key=lambda it: float(
                np.linalg.norm(self._item_center(it) - cam_pos)))  # front-to-back
            transparent.sort(key=lambda it: -float(
                np.linalg.norm(self._item_center(it) - cam_pos)))  # back-to-front

            ctx.disable(moderngl.BLEND)
            ctx.depth_mask = True
            for it in opaque:
                self._draw_item(it, vp, view, time_s)

            hero = [it for it in transparent
                    if getattr(it, "write_gbuffer", False)]
            hero_ids = {id(it) for it in hero}
            rest = [it for it in transparent if id(it) not in hero_ids]
            if hero:
                # NOTE: blending also blends the G-buffer attachment; intended
                # for near-opaque hero transparents (ice alpha ~0.97).
                ctx.enable(moderngl.BLEND)
                for it in hero:
                    ctx.blend_func = (moderngl.SRC_ALPHA, moderngl.ONE) \
                        if it.additive else \
                        (moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA)
                    ctx.depth_mask = it.depth_write
                    self._draw_item(it, vp, view, time_s)
                ctx.depth_mask = True
                ctx.disable(moderngl.BLEND)

            # ---- colour-only phase: outline, legacy hook, transparent, particles
            self.color_fbo.use()
            ctx.viewport = (0, 0, self.sw, self.sh)
            self.shadow_tex.use(location=1)
            if self._env_tex is not None:
                self._env_tex.use(location=2)
            outlined = [it for it in visible
                        if it.outline or (self.outline_from_highlight
                                          and getattr(it, "highlight", 0.0) > 0.0)]
            if outlined:
                with self._timed("outline"):
                    ctx.enable(moderngl.DEPTH_TEST)
                    ctx.depth_mask = False
                    ctx.disable(moderngl.BLEND)
                    for it in outlined:
                        self._draw_outline(it, vp)
                    ctx.depth_mask = True
            if self.outline_hook is not None:
                self.outline_hook(self, vp, cam_pos, fov)
            ctx.enable(moderngl.BLEND)
            for it in rest:
                ctx.blend_func = (moderngl.SRC_ALPHA, moderngl.ONE) \
                    if it.additive else \
                    (moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA)
                ctx.depth_mask = it.depth_write
                self._draw_item(it, vp, view, time_s)
            ctx.depth_mask = True
            if particles:
                self._draw_particles(particles, vp, view)

        ctx.disable(moderngl.CULL_FACE)
        ctx.disable(moderngl.DEPTH_TEST)
        ctx.disable(moderngl.BLEND)
        ctx.depth_mask = True

        # ---- post: depth AO -> DOF -> bloom -> composite
        current = self.scene_tex
        ping = [(self.post_a, self.post_a_fbo), (self.post_b, self.post_b_fbo)]
        ping_i = 0

        def next_target():
            nonlocal ping_i
            tex, fbo = ping[ping_i % 2]
            ping_i += 1
            return tex, fbo

        if post.enable_depth_ao:
            with self._timed("depth_ao"):
                self.ao_fbo.use()
                ctx.viewport = (0, 0, self.ao_tex.width, self.ao_tex.height)
                self.gbuf_tex.use(location=0)
                self.ao_prog["u_gbuf"].value = 0
                focal_ao = (self.ao_tex.height / 2.0) / math.tan(
                    math.radians(fov) / 2)
                self.ao_prog["u_radius_px"].value = float(
                    post.ao_radius_m * focal_ao)
                self.ao_prog["u_bias"].value = float(post.ao_bias_m)
                self.ao_prog["u_far"].value = float(far)
                self._quad_vaos["ao"].render(moderngl.TRIANGLE_STRIP)

        if post.enable_dof:
            with self._timed("dof"):
                self.dof_fbo.use()
                ctx.viewport = (0, 0, self.dof_tex.width, self.dof_tex.height)
                current.use(location=0)
                self.dof_blur_prog["u_scene"].value = 0
                self.gbuf_tex.use(location=1)
                self.dof_blur_prog["u_gbuf"].value = 1
                self.dof_blur_prog["u_focus"].value = float(post.dof_focus_m)
                self.dof_blur_prog["u_aperture_px"].value = float(
                    post.dof_aperture_px * self.supersample)
                self._quad_vaos["dof_blur"].render(moderngl.TRIANGLE_STRIP)
                tex, fbo = next_target()
                fbo.use()
                ctx.viewport = (0, 0, self.sw, self.sh)
                current.use(location=0)
                self.dof_comp_prog["u_scene"].value = 0
                self.dof_tex.use(location=1)
                self.dof_comp_prog["u_blur"].value = 1
                self.gbuf_tex.use(location=2)
                self.dof_comp_prog["u_gbuf"].value = 2
                self.dof_comp_prog["u_focus"].value = float(post.dof_focus_m)
                self.dof_comp_prog["u_aperture_px"].value = float(
                    post.dof_aperture_px * self.supersample)
                self._quad_vaos["dof_comp"].render(moderngl.TRIANGLE_STRIP)
                current = tex

        bloom_tex = bloom2_tex = self._dummy_tex
        if post.enable_bloom and float(env.bloom_strength) > 0:
            with self._timed("bloom"):
                src = current
                for li, (tex_a, fbo_a, tex_b, fbo_b) in enumerate(self.bloom_levels):
                    fbo_a.use()
                    ctx.viewport = (0, 0, tex_a.width, tex_a.height)
                    src.use(location=0)
                    self.blur_prog["u_tex"].value = 0
                    self.blur_prog["u_dir"].value = (1.0 / tex_a.width, 0.0)
                    self.blur_prog["u_threshold"].value = 1.05 if li == 0 else 0.0
                    self._quad_vaos["blur"].render(moderngl.TRIANGLE_STRIP)
                    fbo_b.use()
                    ctx.viewport = (0, 0, tex_b.width, tex_b.height)
                    tex_a.use(location=0)
                    self.blur_prog["u_dir"].value = (0.0, 1.0 / tex_b.height)
                    self.blur_prog["u_threshold"].value = 0.0
                    self._quad_vaos["blur"].render(moderngl.TRIANGLE_STRIP)
                    src = tex_b
                bloom_tex = self.bloom_levels[0][2]    # half res
                bloom2_tex = self.bloom_levels[1][2]   # quarter res (V2 used only this)

        with self._timed("composite"):
            self.out_fbo.use()
            ctx.viewport = (0, 0, self.w, self.h)
            current.use(location=0)
            self.comp_prog["u_scene"].value = 0
            bloom_tex.use(location=1)
            self.comp_prog["u_bloom"].value = 1
            bloom2_tex.use(location=2)
            self.comp_prog["u_bloom2"].value = 2
            self.ao_tex.use(location=3)
            self.comp_prog["u_ao"].value = 3
            self.comp_prog["u_ao_strength"].value = float(post.ao_strength) \
                if post.enable_depth_ao else 0.0
            self.comp_prog["u_bloom_strength"].value = float(env.bloom_strength) \
                if post.enable_bloom else 0.0
            self.comp_prog["u_exposure"].value = float(env.exposure)
            self.comp_prog["u_vignette"].value = float(env.vignette)
            self.comp_prog["u_dither"].value = 1.0 if post.dither else 0.0
            self._quad_vaos["comp"].render(moderngl.TRIANGLE_STRIP)
            raw = self.out_fbo.read(components=3)
        img = np.frombuffer(raw, dtype=np.uint8).reshape(self.h, self.w, 3)
        img = np.flipud(img).copy()

        # transient dynamic VAOs live exactly one frame
        for entry in self._transient:
            entry.release()
        self.stats["transient_vaos"] = len(self._transient)
        self._transient = []
        if self.dynamic:
            self.clear_vao_cache()
        self.stats["vao_cache_entries"] = len(self._vao_cache)
        self.frames_rendered += 1
        return img

    def _draw_particles(self, particles, vp, view):
        ctx = self.ctx
        n = len(particles)
        if n > self._max_particles:
            self._alloc_particles(max(n, self._max_particles * 2))
            self.stats["particle_buffer_grows"] = \
                self.stats.get("particle_buffer_grows", 0) + 1
        centers = np.array([p[0] for p in particles], dtype="f4")
        sizes = np.array([p[1] for p in particles], dtype="f4")
        colors = np.array([p[2] for p in particles], dtype="f4")
        center_b, size_b, color_b = self._part_buffers
        center_b.write(np.ascontiguousarray(centers).tobytes())
        size_b.write(np.ascontiguousarray(sizes).tobytes())
        color_b.write(np.ascontiguousarray(colors).tobytes())
        ctx.enable(moderngl.BLEND)
        ctx.blend_func = (moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA)
        ctx.depth_mask = False
        ctx.disable(moderngl.CULL_FACE)
        self._write_mat(self.part_prog["u_vp"], vp)
        self.part_prog["u_cam_right"].value = tuple(view[0, :3])
        self.part_prog["u_cam_up"].value = tuple(view[1, :3])
        self._part_vao.render(moderngl.TRIANGLE_STRIP, instances=n)
        ctx.depth_mask = True
        ctx.disable(moderngl.BLEND)
        self.stats["particles"] = n

    # ------------------------------------------------------------ lifecycle
    def release(self):
        for entry in list(self._vao_cache.values()):
            entry.release()
        self._vao_cache.clear()
        for entry in self._transient:
            entry.release()
        self._transient = []
        for tex, _fp in self._tex_cache.values():
            tex.release()
        self._tex_cache.clear()
        for vao in self._quad_vaos.values():
            vao.release()
        if self._part_vao is not None:
            self._part_vao.release()
            self._part_vao = None
        for b in self._part_buffers or []:
            b.release()
        self._part_buffers = None
        self._part_corner_vbo.release()
        self.quad_vbo.release()
        for obj in [self.mrt_fbo, self.color_fbo, self.post_a_fbo,
                    self.post_b_fbo, self.ao_fbo, self.dof_fbo, self.out_fbo,
                    self.shadow_fbo, self.scene_tex, self.gbuf_tex,
                    self.depth_rb, self.post_a, self.post_b, self.ao_tex,
                    self.dof_tex, self.out_tex, self.shadow_tex,
                    self._dummy_tex]:
            try:
                obj.release()
            except Exception:
                pass
        for tex_a, fbo_a, tex_b, fbo_b in self.bloom_levels:
            for obj in (fbo_a, fbo_b, tex_a, tex_b):
                try:
                    obj.release()
                except Exception:
                    pass
        for prog in [self.prog, self.prog_inst, self.shadow_prog,
                     self.shadow_prog_inst, self.outline_prog,
                     self.outline_prog_inst, self.sky_prog, self.part_prog,
                     self.blur_prog, self.ao_prog, self.ao_apply_prog,
                     self.dof_blur_prog, self.dof_comp_prog, self.comp_prog]:
            try:
                prog.release()
            except Exception:
                pass

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.release()
        return False


RendererV3 = Renderer
