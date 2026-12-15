"""Selective #FFD400 outline (inverted hull) for the ModernGL rasterizer.

Replaces the old highlight *tint* for component emphasis: the original
material is rendered untouched and a flat yellow shell is drawn around the
silhouette only.

How it works
------------
The same mesh is drawn a second time with vertices extruded along their
(smoothed) normals, front faces culled so only the far side of the inflated
shell survives, and a flat emissive fragment shader.  The object's own front
faces occlude the shell interior via the depth test, leaving a clean ring
around the silhouette.  Because the shell is real geometry it is correctly
occluded by other objects, follows skinned/dynamic meshes, and needs no
post-process edge detection.

Two APIs
--------
1. ``OutlinePass`` (preferred): shader extrusion, optional constant
   screen-space width, alpha-test aware (hair cards), welded smooth normals
   so hard-edge meshes do not crack open.  Attach once, then set the
   highlighted items each frame::

       from outline import OutlinePass
       outline = OutlinePass(width=0.018)          # metres, world mode
       outline.attach(renderer)
       outline.set_items(sedan_items)              # static: VAOs cached
       outline.set_items([(dog_item, None, True)]) # dynamic/skinned mesh
       outline.set_items([])                       # no outline

   Requires the additive ``outline_hook`` call in ``engine2.Renderer.render``
   (drawn after opaque items, before transparent ones, so glass blends over
   the ring and the ring is depth-occluded by opaque geometry).

2. ``make_outline_item(item, width)``: CPU-extruded, winding-flipped copy as
   a plain ``Item`` for pipelines without the hook.  Static meshes only in
   practice (rebuild per frame for skinned meshes); no alpha test, so hair
   cards become a solid blob -- prefer ``OutlinePass`` there.

Width guidance (1080x1920, fov ~42): 0.012-0.02 m on a car at 5-7 m,
0.008-0.014 m on a human/dog at 3 m.  Or use ``mode="pixels"`` with
``width=5`` for a constant ~5 px ring at the supersampled resolution
regardless of distance -- usually the right choice for annotations, since
the ring then survives camera dollies unchanged.

Limitations (inherent to inverted hulls)
----------------------------------------
* Per-part rings: outlining a multi-item model (e.g. the 93-item sedan)
  also rings internal part boundaries that are not covered by a neighbouring
  part (wheel arches, mirrors).  Usually reads as component definition;
  reduce width if it gets busy.  A single merged mesh gives a pure outer
  silhouette.
* Thin features (fingers, ears, brake-disc vents, antennae) thinner than
  ~2x width fill in solid yellow.
* Concavities narrower than the width bridge over.
* Alpha-tested hair: the fragment shader discards by the same texture, so
  the ring follows the card alpha silhouette, but extrusion is along card
  normals, so at grazing angles the hair ring can look chunky/offset.
  ``skip_alpha_test=True`` excludes hair from the outline entirely.
* Winding must be outward (CCW front faces, as in glTF).  Inward-wound
  meshes outline as a solid fill -- note ``geometry.sphere`` is currently
  inward-wound; flip its index order before outlining.
* Transparent items (glass) are skipped by default
  (``skip_transparent=True``); their hull would otherwise show through the
  blended surface.
"""
import numpy as np
import moderngl

from engine2 import Material, Item, srgb_to_linear, YELLOW
from geometry import Mesh

OUTLINE_VERT = """
#version 330
in vec3 in_pos;
in vec3 in_norm;
in vec2 in_uv;
uniform mat4 u_vp;
uniform mat4 u_model;
uniform mat3 u_normal_mat;
uniform vec3 u_cam;
uniform float u_width;        // world metres, or pixels in pixel mode
uniform float u_px_scale;     // 0 = world mode; else world-per-pixel at dist 1
uniform float u_depth_bias;   // clip-space pull toward camera (0 = correct occlusion)
out vec2 v_uv;
out vec3 v_world;
void main() {
    vec4 wp = u_model * vec4(in_pos, 1.0);
    vec3 wn = normalize(u_normal_mat * in_norm);
    float w = u_width;
    if (u_px_scale > 0.0) {
        float dist = length(u_cam - wp.xyz);
        w = u_width * u_px_scale * dist;
    }
    wp.xyz += wn * w;
    v_world = wp.xyz;
    v_uv = in_uv;
    gl_Position = u_vp * wp;
    gl_Position.z -= u_depth_bias * gl_Position.w;
}
"""

OUTLINE_FRAG = """
#version 330
in vec2 v_uv;
in vec3 v_world;
out vec4 f_color;
uniform vec3 u_color;          // linear HDR emissive colour (pre-tonemap)
uniform sampler2D u_tex;
uniform float u_alpha_test;    // 0 = off
uniform vec2 u_uv_scale;
uniform vec2 u_uv_offset;
uniform vec4 u_clip;
uniform float u_clip_on;
void main() {
    if (u_clip_on > 0.5 && dot(u_clip.xyz, v_world) + u_clip.w < 0.0) discard;
    if (u_alpha_test > 0.0) {
        float a = texture(u_tex, v_uv * u_uv_scale + u_uv_offset).a;
        if (a < u_alpha_test) discard;
    }
    f_color = vec4(u_color, 1.0);
}
"""


def _weld_groups(pos):
    """Groups of coincident vertices (for smooth outline normals).

    Returns (inverse_index, group_count).  Topology-only: safe to cache and
    reuse for skinned meshes whose positions change every frame, as long as
    coincident vertices stay coincident (true for standard skinning).
    """
    q = np.round(np.asarray(pos, dtype=np.float64) * 4000.0).astype(np.int64)
    _, inverse = np.unique(q, axis=0, return_inverse=True)
    return inverse.reshape(-1), int(inverse.max()) + 1 if len(inverse) else 0


def smoothed_normals(pos, norm, groups=None):
    """Average normals over coincident vertices so the hull does not crack
    at hard edges / UV seams.  Falls back to the raw normal where the
    average degenerates (opposite-facing coincident faces)."""
    norm = np.asarray(norm, dtype=np.float64)
    if groups is None:
        groups = _weld_groups(pos)
    inverse, count = groups
    if count == len(pos):
        out = norm.copy()
    else:
        acc = np.stack([np.bincount(inverse, weights=norm[:, c],
                                     minlength=count) for c in range(3)], axis=1)
        out = acc[inverse]
    ln = np.linalg.norm(out, axis=1, keepdims=True)
    bad = (ln[:, 0] < 1e-6)
    if bad.any():
        out[bad] = norm[bad]
        ln = np.linalg.norm(out, axis=1, keepdims=True)
    return (out / np.maximum(ln, 1e-12)).astype(np.float32)


class OutlineTarget:
    """One outlined item.  ``dynamic=True`` for meshes rebuilt per frame
    (skinned): buffers are re-uploaded each draw instead of cached."""
    __slots__ = ("item", "width", "dynamic")

    def __init__(self, item, width=None, dynamic=False):
        self.item = item
        self.width = width
        self.dynamic = dynamic


def _as_target(t):
    if isinstance(t, OutlineTarget):
        return t
    if isinstance(t, (tuple, list)):
        return OutlineTarget(*t)
    return OutlineTarget(t)


class OutlinePass:
    def __init__(self, width=0.016, color=YELLOW, strength=1.45,
                 mode="world", smooth_normals=True,
                 skip_transparent=True, skip_alpha_test=False,
                 depth_bias=0.0):
        """width: metres (mode="world") or pixels at supersampled res
        (mode="pixels").  strength: HDR emissive multiplier; ~1.45 lands
        near #FFD400 after the renderer's ACES + exposure + gamma, with a
        slight bloom halo (bloom threshold is 1.05).  Lower to ~1.1 for a
        flatter, less glowing ring; raise for emphasis pulses."""
        assert mode in ("world", "pixels")
        self.width = float(width)
        self.mode = mode
        self.color = tuple(float(c) * strength
                           for c in srgb_to_linear(color))
        self.smooth_normals = smooth_normals
        self.skip_transparent = skip_transparent
        self.skip_alpha_test = skip_alpha_test
        self.depth_bias = float(depth_bias)
        self.targets = []
        self._prog = None
        self._vao_cache = {}    # (id(mesh), id(mesh.pos)) -> (vao, buffers)
        self._weld_cache = {}   # (id(idx), len(pos)) -> weld groups

    # ------------------------------------------------------------- setup
    def attach(self, renderer):
        renderer.outline_hook = self._draw
        return self

    def detach(self, renderer):
        if getattr(renderer, "outline_hook", None) == self._draw:
            renderer.outline_hook = None

    def set_items(self, items):
        """Items to outline next frame(s): Item, OutlineTarget, or
        (item[, width[, dynamic]]) tuples.  Per-target width overrides the
        pass width (same units/mode)."""
        self.targets = [_as_target(t) for t in items]
        return self

    def invalidate(self):
        """Drop cached VAOs (call if a cached static mesh was mutated or
        replaced in place)."""
        for vao, bufs in self._vao_cache.values():
            vao.release()
            for b in bufs:
                b.release()
        self._vao_cache.clear()

    # ------------------------------------------------------------- draw
    def _program(self, ctx):
        if self._prog is None:
            self._prog = ctx.program(vertex_shader=OUTLINE_VERT,
                                     fragment_shader=OUTLINE_FRAG)
        return self._prog

    def _build_vao(self, renderer, mesh):
        ctx = renderer.ctx
        if self.smooth_normals:
            key = (id(mesh.idx), len(mesh.pos))
            groups = self._weld_cache.get(key)
            if groups is None:
                if len(self._weld_cache) > 64:
                    self._weld_cache.clear()
                groups = _weld_groups(mesh.pos)
                self._weld_cache[key] = groups
            norm = smoothed_normals(mesh.pos, mesh.norm, groups)
        else:
            norm = mesh.norm
        data = np.hstack([mesh.pos, norm, mesh.uv]).astype("f4")
        vbo = ctx.buffer(data.tobytes())
        ibo = ctx.buffer(mesh.idx.astype("u4").tobytes())
        vao = ctx.vertex_array(self._program(ctx),
                               [(vbo, "3f 3f 2f", "in_pos", "in_norm", "in_uv")],
                               ibo)
        return vao, (vbo, ibo)

    def _vao_for(self, renderer, target):
        mesh = target.item.mesh
        if target.dynamic:
            return self._build_vao(renderer, mesh) + (True,)
        key = (id(mesh), id(mesh.pos), len(mesh.pos), len(mesh.idx))
        hit = self._vao_cache.get(key)
        if hit is None:
            if len(self._vao_cache) > 512:
                self.invalidate()
            hit = self._build_vao(renderer, mesh)
            self._vao_cache[key] = hit
        return hit + (False,)

    def _draw(self, renderer, vp, cam_pos, fov):
        if not self.targets:
            return
        ctx = renderer.ctx
        prog = self._program(ctx)
        # world units per pixel at distance 1, at supersampled height
        px_scale = (np.tan(np.radians(fov) / 2.0) / (renderer.sh / 2.0)
                    if self.mode == "pixels" else 0.0)
        prog["u_color"].value = self.color
        prog["u_cam"].value = tuple(float(c) for c in cam_pos)
        prog["u_px_scale"].value = float(px_scale)
        prog["u_depth_bias"].value = self.depth_bias
        renderer._write_mat(prog["u_vp"], vp)
        prog["u_tex"].value = 0

        # NOTE: moderngl's cull_face property defaults to 'front_and_back'
        # unsynced with GL's actual GL_BACK default; restoring the read-back
        # value would cull the whole scene next frame.  Always restore to
        # 'back', which is what engine2's scene pass assumes.
        ctx.enable(moderngl.CULL_FACE)
        ctx.cull_face = "front"        # inverted hull: keep far side only
        ctx.enable(moderngl.DEPTH_TEST)
        ctx.disable(moderngl.BLEND)
        ctx.depth_mask = True
        try:
            for target in self.targets:
                it = target.item
                if self.skip_transparent and it.transparent:
                    continue
                alpha_test = float(getattr(it.material, "alpha_test", 0.0))
                if self.skip_alpha_test and alpha_test > 0:
                    continue
                renderer._write_mat(prog["u_model"], it.matrix)
                m3 = it.matrix[:3, :3]
                nm = m3 / np.maximum(np.sum(m3 * m3, axis=0), 1e-12)
                prog["u_normal_mat"].write(
                    np.ascontiguousarray(nm.T, dtype="f4").tobytes())
                prog["u_width"].value = float(
                    self.width if target.width is None else target.width)
                if alpha_test > 0 and it.material.texture is not None:
                    name, array = it.material.texture
                    renderer.texture_for(name, array).use(location=0)
                    prog["u_alpha_test"].value = alpha_test
                    prog["u_uv_scale"].value = tuple(it.material.tex_repeat)
                    prog["u_uv_offset"].value = tuple(it.uv_offset)
                else:
                    prog["u_alpha_test"].value = 0.0
                if it.clip is not None:
                    prog["u_clip_on"].value = 1.0
                    prog["u_clip"].value = tuple(float(c) for c in it.clip)
                else:
                    prog["u_clip_on"].value = 0.0
                vao, bufs, transient = self._vao_for(renderer, target)
                vao.render()
                if transient:
                    vao.release()
                    for b in bufs:
                        b.release()
        finally:
            ctx.cull_face = "back"


def draw_outlines(renderer, items, vp, cam_pos=(0, 0, 0), fov=42.0, **kw):
    """One-shot helper for custom render loops that own the scene pass:
    call after opaque items are drawn (depth populated), before transparent.
    ``kw`` goes to OutlinePass (width, mode, strength, ...)."""
    OutlinePass(**kw).set_items(items)._draw(renderer, vp, cam_pos, fov)


def make_outline_item(item, width=0.016, color=YELLOW, strength=1.45,
                      smooth_normals=True):
    """CPU inverted-hull copy as a plain Item (no renderer hook needed).

    Vertices are extruded along smoothed normals in model space (so a
    non-uniform item matrix scales the ring too) and triangle winding is
    flipped, which makes the renderer's default back-face culling keep only
    the far side of the shell.  Draw order vs the original does not matter
    (depth test resolves the interior either way).  No alpha test: hair
    cards outline as a solid blob.  Rebuild every frame for skinned meshes.
    """
    mesh = item.mesh
    norm = (smoothed_normals(mesh.pos, mesh.norm) if smooth_normals
            else mesh.norm)
    pos = (mesh.pos + norm * np.float32(width)).astype(np.float32)
    idx = mesh.idx.reshape(-1, 3)[:, ::-1].reshape(-1).copy()
    hull = Mesh(pos, mesh.norm.copy(), mesh.uv.copy(), idx,
                name=mesh.name + "_outline")
    mat = Material(color=(0.0, 0.0, 0.0), roughness=1.0, metalness=0.0,
                   emissive=color, emissive_strength=strength)
    return Item(hull, mat, item.matrix, highlight=0.0, cast_shadow=False,
                transparent=False, clip=item.clip, uv_offset=item.uv_offset)
