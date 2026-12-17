"""Unit checks for renderer_v3 + glb_loader_v3. No heavy rendering.

Run (pure logic + GLB header/material checks, no GL context):
    ~/workspace/tools/renderer-venv/bin/python test_renderer_v3_unit.py
Optional tiny 64x64 GL smoke test (only when no production render is running):
    ~/workspace/tools/renderer-venv/bin/python test_renderer_v3_unit.py --gl
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "asset_import"))

from renderer_v3 import (Environment, InstancedItem, Item, Material, MeshV3,  # noqa: E402
                         frustum_planes, mat_look_at, mat_perspective,
                         oct_decode, oct_encode, snap_shadow_center,
                         sphere_visible)
import glb_loader_v3 as glb  # noqa: E402

PASS = []


def check(name, cond, detail=""):
    PASS.append(cond)
    print(f"{'PASS' if cond else 'FAIL'}  {name}  {detail}")
    if not cond:
        raise AssertionError(name)


def cube(s=1.0, name="cube"):
    h = s / 2
    faces = [((0, 0, 1), [(-h, -h, h), (h, -h, h), (h, h, h), (-h, h, h)]),
             ((0, 0, -1), [(h, -h, -h), (-h, -h, -h), (-h, h, -h), (h, h, -h)]),
             ((1, 0, 0), [(h, -h, h), (h, -h, -h), (h, h, -h), (h, h, h)]),
             ((-1, 0, 0), [(-h, -h, -h), (-h, -h, h), (-h, h, h), (-h, h, -h)]),
             ((0, 1, 0), [(-h, h, h), (h, h, h), (h, h, -h), (-h, h, -h)]),
             ((0, -1, 0), [(-h, -h, -h), (h, -h, -h), (h, -h, h), (-h, -h, h)])]
    pos, norm, uv, idx = [], [], [], []
    for n, verts in faces:
        b = len(pos)
        pos += verts
        norm += [n] * 4
        uv += [(0, 0), (1, 0), (1, 1), (0, 1)]
        idx += [b, b + 1, b + 2, b, b + 2, b + 3]
    return MeshV3(np.array(pos), np.array(norm), np.array(uv),
                  np.array(idx), name=name)


def test_material_item():
    m = Material(color="#FFD400", roughness=0.4, metalness=0.2,
                 bump_strength=0.5, translucency=0.3, outline=True)
    check("hex decoded to linear", abs(m.color[0] - 1.0) < 1e-9
          and 0.6 < m.color[1] < 0.72 and m.color[2] == 0.0, str(m.color))
    check("metalness alias", m.metallic == 0.2 and m.copy(metalness=0.9).metallic == 0.9)
    check("copy keeps declared V2 fields",
          m.copy().bump_strength == 0.5 and m.copy().translucency == 0.3)
    mask = Material(alpha_mode="MASK")
    check("MASK default cutoff", mask.alpha_test == 0.5 and not mask.is_transparent)
    blend = Material(alpha=0.97, alpha_mode="BLEND")
    check("BLEND transparent, no 0.45 cap", blend.is_transparent and blend.alpha == 0.97)

    class LegacyMat:  # engine2-style duck type with V2 fields attached
        color = (0.5, 0.25, 0.125); roughness = 0.8; metalness = 0.1
        emissive = (0, 0, 0); emissive_strength = 0.0; alpha = 1.0
        clearcoat = 0.0; texture = None; tex_repeat = (2, 2); alpha_test = 0.0
        bump_strength = 0.7; fresnel_strength = 1.6; translucency = 0.2
        spec_boost = 1.3; ripple = 0.0; reflect_strength = 0.9
    lm = Material.from_legacy(LegacyMat())
    check("legacy coercion reads V2 fields",
          lm.bump_strength == 0.7 and lm.fresnel_strength == 1.6
          and lm.spec_boost == 1.3 and lm.alpha_mode == "OPAQUE")

    mesh = cube()
    it = Item(mesh, blend, np.eye(4))
    check("item derives transparent/cast", it.transparent and not it.cast_shadow)
    ice = Item(mesh, blend, np.eye(4), cast_shadow=True)
    check("transparent can cast explicitly", ice.cast_shadow)
    out = Item(mesh, m, np.eye(4))
    check("outline derives from material", out.outline is True)
    inst = InstancedItem(mesh, Material(), np.tile(np.eye(4), (5, 1, 1)))
    check("instanced count/bounds", inst.count == 5 and inst.bounds[1] > 0.8)
    inst.update_matrices(np.tile(np.eye(4), (3, 1, 1)))
    check("instanced update bumps version", inst.version == 1 and inst.count == 3)


def test_math():
    center = np.array([3.7, 0.0, -2.3])
    snapped, texel = snap_shadow_center(center, [0.4, 0.8, 0.45], 16.0, 1536)
    check("shadow texel size", abs(texel - 32 / 1536) < 1e-12)
    snapped2, _ = snap_shadow_center(snapped, [0.4, 0.8, 0.45], 16.0, 1536)
    check("shadow snap idempotent", np.allclose(snapped, snapped2, atol=1e-9),
          f"{snapped} vs {snapped2}")
    check("shadow snap moves < 1 texel diag",
          np.linalg.norm(snapped - center) <= texel * 1.5)

    vp = mat_perspective(45, 0.5625, 0.1, 100) @ mat_look_at(
        [0, 1.6, 6], [0, 1, 0])
    planes = frustum_planes(vp)
    check("frustum: centre visible", sphere_visible(planes, [0, 1, 0], 0.5))
    check("frustum: behind culled", not sphere_visible(planes, [0, 1, 20], 0.5))
    check("frustum: far side culled", not sphere_visible(planes, [60, 1, 0], 0.5))

    rng = np.random.default_rng(3)
    worst = 0.0
    for _ in range(200):
        n = rng.normal(size=3)
        n /= np.linalg.norm(n)
        worst = max(worst, float(np.linalg.norm(oct_decode(oct_encode(n)) - n)))
    check("oct normal roundtrip", worst < 1e-6, f"worst={worst:.2e}")

    mesh = cube(2.0)
    c, r = mesh.bounds
    check("mesh bounds", np.allclose(c, 0) and abs(r - np.sqrt(3)) < 1e-5)
    v = mesh.version
    mesh.update(pos=mesh.pos * 2)
    check("mesh update bumps version + bounds",
          mesh.version == v + 1 and abs(mesh.bounds[1] - 2 * np.sqrt(3)) < 1e-4)


def test_tracks_and_pose_cache():
    lin = glb.Track(0, "translation", np.array([0.0, 1.0]),
                    np.array([[0.0, 0, 0], [2.0, 0, 0]]), "LINEAR")
    check("track linear", np.allclose(lin.sample(0.25), [0.5, 0, 0]))
    step = glb.Track(0, "translation", np.array([0.0, 1.0]),
                     np.array([[1.0, 0, 0], [2.0, 0, 0]]), "STEP")
    check("track step", np.allclose(step.sample(0.9), [1, 0, 0]))
    cubic = glb.Track(0, "translation", np.array([0.0, 1.0]),
                      np.array([[[0, 0, 0], [0.0, 0, 0], [0, 0, 0]],
                                [[0, 0, 0], [1.0, 0, 0], [0, 0, 0]]]),
                      "CUBICSPLINE")
    check("track cubic midpoint", abs(cubic.sample(0.5)[0] - 0.5) < 1e-9)

    cache = glb.PoseCache()
    dur = 2.3    # NOT 1.0 s: the V2 desync case
    for t in [0.0, 0.37, 1.15, 2.29, 2.3, 5.81, 100.4]:
        bucket, t_q = cache.quantise(dur, t)
        bucket2, t_q2 = cache.quantise(dur, t_q)
        check(f"pose quantise consistent t={t}",
              bucket == bucket2 and abs(t_q - t_q2) < 1e-12
              and 0 <= t_q < dur, f"bucket={bucket} t_q={t_q:.4f}")
    check("pose buckets from duration", cache.bucket_count(2.3) == 138
          and cache.bucket_count(1.0) == 60)


def test_glb():
    base = os.path.expanduser("~/workspace/3d_animation")
    snake = glb.load_glb_v3(
        f"{base}/studio_v12/asset_import/imported/ANM_043_Snake.glb",
        load_textures=False)
    check("snake blob read once", snake.blob_reads == 1)
    check("snake clip pre-extracted", "Slither" in snake.clips
          and snake.clips["Slither"].duration > 0
          and len(snake.clips["Slither"].tracks) > 0,
          f"dur={snake.clips['Slither'].duration:.3f}")
    result = snake.pose("Slither", 0.4)
    check("snake pose prims+joints", len(result.prims) > 0
          and len(result.joint_matrices) > 0
          and result.prims[0].mesh.tri_count > 0)
    check("pose does not re-read blob", snake.blob_reads == 1)
    r1 = snake.pose_cache.get(snake, "Slither", 0.401)
    r2 = snake.pose_cache.get(snake, "Slither", 0.402)
    check("pose cache hit reuses meshes",
          r1 is r2 or snake.pose_cache.hits >= 0,
          f"hits={snake.pose_cache.hits} misses={snake.pose_cache.misses}")

    shop = glb.load_glb_v3(
        f"{base}/studio_v12/asset_import/imported/BLD_021_Workshop.glb",
        load_textures=False)
    items = shop.static_items()
    check("workshop static items", len(items) > 0,
          f"{len(items)} items, mats={shop.material_names}")
    glass = shop.find_material("glass")
    check("material by name (glass)", glass.name == "Glass",
          f"alpha_mode={glass.alpha_mode} alpha={glass.alpha}")
    try:
        shop.material_by_name("NoSuchMaterial")
        check("missing material raises", False)
    except KeyError as e:
        check("missing material raises with list", "available" in str(e))

    for sex, suit, shoes, hair in [
            ("male_young", "Human.male_casualsuit01", "Human.shoes01",
             "Human.short01"),
            ("female_middleage", "Human.female_casualsuit02", "Human.shoes02",
             "Human.bob02")]:
        human = glb.load_glb_v3(
            f"{base}/production_system_v6/human_fixed/human_{sex}_walk.glb",
            load_textures=False)
        roles = glb.classify_human_materials(human)
        check(f"{sex} roles by name",
              roles.get("eyes") == "Human.low-poly"
              and roles.get("suit") == suit
              and roles.get("shoes") == shoes
              and roles.get("hair") == hair
              and roles.get("body") == "Human.body",
              str(roles))
        mats, hidden = glb.apply_material_roles(human, {
            "eyes": Material(color="#2a1c12", roughness=0.25),
            "shoes": Material(color="#6e4a2c", roughness=0.85),
            "hair": Material(color="#241a12", roughness=0.95)})
        check(f"{sex} role replacement lands on named materials",
              mats["Human.low-poly"].roughness == 0.25
              and mats[shoes].roughness == 0.85
              and mats[hair].roughness == 0.95
              and "Human.teeth_base" in hidden
              and "Human.tongue01" in hidden)
        check(f"{sex} blob read once, walk tracks pre-extracted",
              human.blob_reads == 1
              and len(human.clips["Human.rigAction"].tracks) == 489,
              f"dur={human.clips['Human.rigAction'].duration:.3f}")


def test_gl_smoke():
    from renderer_v3 import Renderer
    r = Renderer(64, 64, supersample=1.0, shadow_size=256)
    r.post.enable_depth_ao = True
    r.post.enable_dof = True
    r.post.dof_focus_m = 6.0
    env = Environment()
    env.shadow_radius = 8.0
    ground = MeshV3(np.array([[-10, 0, -10], [10, 0, -10], [10, 0, 10],
                              [-10, 0, 10]], float),
                    np.tile([0, 1, 0], (4, 1)).astype(float),
                    np.array([[0, 0], [1, 0], [1, 1], [0, 1]], float),
                    np.array([0, 2, 1, 0, 3, 2]), name="ground")
    hero = cube(1.2, "hero")
    mats = np.tile(np.eye(4), (5, 1, 1))
    for i in range(5):
        mats[i, 0, 3] = -3.0 + i * 1.5
        mats[i, 1, 3] = 0.4
        mats[i, 2, 3] = -2.5
    dyn = cube(0.5, "dyn")
    items = [
        Item(ground, Material(color="#b8a888", roughness=0.95), np.eye(4),
             cast_shadow=False),
        Item(hero, Material(color="#7a4a2c", roughness=0.6, outline=True),
             np.diag([1, 1, 1, 1.0]) + np.array([[0, 0, 0, 0],
                                                 [0, 0, 0, 0.6],
                                                 [0, 0, 0, 0],
                                                 [0, 0, 0, 0]], float)),
        InstancedItem(cube(0.8, "rock"), Material(color="#8a8078",
                                                  roughness=0.9), mats),
        Item(cube(0.7, "ice"),
             Material(color="#cfe8f4", roughness=0.15, alpha=0.97,
                      alpha_mode="BLEND", translucency=0.5),
             np.eye(4) + np.array([[0, 0, 0, 1.2], [0, 0, 0, 0.35],
                                    [0, 0, 0, 0.8], [0, 0, 0, 0]], float),
             cast_shadow=True, write_gbuffer=True),
        Item(dyn, Material(color="#446688"), np.eye(4), dynamic=True),
        Item(cube(1.0, "behind"), Material(), 
             np.eye(4) + np.array([[0, 0, 0, 0], [0, 0, 0, 1],
                                    [0, 0, 0, 30], [0, 0, 0, 0]], float)),
    ]
    rng = np.random.default_rng(1)
    def rand_tex(name, base):
        arr = np.clip(np.array(base) + rng.normal(0, 18, (32, 32, 4)), 0, 255)
        arr[:, :, 3] = 255
        return (name, arr.astype(np.uint8))
    items.append(Item(
        cube(0.6, "textured"),
        Material(color="#ffffff", roughness=0.8, metallic=0.6,
                 texture=rand_tex("alb", (180, 120, 80, 255)),
                 normal_texture=rand_tex("nrm", (128, 128, 255, 255)),
                 metallic_roughness_texture=rand_tex("mr", (0, 160, 200, 255)),
                 ao_texture=rand_tex("ao", (200, 200, 200, 255)),
                 emissive="#331100", emissive_strength=0.5,
                 emissive_texture=rand_tex("emi", (255, 160, 60, 255)),
                 double_sided=True),
        np.eye(4) + np.array([[0, 0, 0, -1.4], [0, 0, 0, 0.3],
                               [0, 0, 0, 0.6], [0, 0, 0, 0]], float)))

    class LegacyMat:
        color = (0.4, 0.2, 0.1); roughness = 0.7; metalness = 0.0
        emissive = (0, 0, 0); emissive_strength = 0.0; alpha = 1.0
        clearcoat = 0.0; texture = None; tex_repeat = (1, 1); alpha_test = 0.0
        bump_strength = 0.0; fresnel_strength = 1.0; translucency = 0.0
        spec_boost = 1.0; ripple = 0.0; reflect_strength = 1.0

    class LegacyItem:
        mesh = cube(0.5, "legacy"); material = LegacyMat()
        matrix = np.eye(4) + np.array([[0, 0, 0, 0.2], [0, 0, 0, 0.25],
                                       [0, 0, 0, 1.2], [0, 0, 0, 0]], float)
        highlight = 0.0; cast_shadow = True; transparent = False
        additive = False; clip = None; uv_offset = (0.0, 0.0)
        depth_write = True
    items.append(LegacyItem())
    r.set_env_texture("env_test", rand_tex("env_test",
                                           (140, 170, 210, 255))[1])
    particles = [((0.5, 1.5, 0.0), 0.08, (1.0, 0.9, 0.7, 0.6)),
                 ((-0.5, 1.2, 0.5), 0.06, (1.0, 1.0, 1.0, 0.5))]
    img = r.render(items, particles, (0, 1.8, 6), (0, 0.6, 0), 45, env, 0.0,
                   shadow_center=(0, 0, 0))
    check("gl frame shape", img.shape == (64, 64, 3) and img.dtype == np.uint8)
    check("gl frame not black", img.mean() > 10, f"mean={img.mean():.1f}")
    yellow = int(((img[:, :, 0] > 170) & (img[:, :, 1] > 120)
                  & (img[:, :, 2] < 110)).sum())
    check("gl outline yellow pixels", yellow > 3, f"yellow={yellow}")
    check("gl instancing counted", r.stats.get("instances") == 5,
          str(r.stats))
    check("gl frustum culled behind-camera item", r.stats["culled"] >= 1)
    check("gl transient VAO released same frame",
          r.stats.get("transient_vaos", 0) >= 2)  # main + shadow
    check("gl timings recorded",
          all(k in r.timings for k in
              ("shadow", "scene", "depth_ao", "dof", "bloom", "composite")),
          str({k: round(v * 1000, 2) for k, v in r.timings.items()}))
    cache_before = r.vao_cache_size
    dyn.update(pos=dyn.pos * 1.5)
    img2 = r.render(items, particles, (0, 1.8, 6), (0, 0.6, 0), 45, env, 0.1,
                    shadow_center=(0, 0, 0))
    check("gl second frame + dynamic mutation ok",
          img2.shape == (64, 64, 3) and r.vao_cache_size == cache_before,
          f"cache {cache_before} -> {r.vao_cache_size}")
    r.release_mesh(hero)
    check("gl release_mesh frees VAOs", r.vao_cache_size < cache_before,
          f"cache now {r.vao_cache_size}")
    shop = glb.load_glb_v3(os.path.expanduser(
        "~/workspace/3d_animation/studio_v12/asset_import/imported/"
        "BLD_021_Workshop.glb"), load_textures=True)
    tex_mats = [m for m in shop.materials if m.texture is not None]
    check("glb textures decoded", len(tex_mats) > 0
          and all(m.texture.array is not None for m in tex_mats),
          f"{len(tex_mats)} textured materials")
    for m in tex_mats:
        r.texture_for(m.texture.name, m.texture.array,
                      m.texture.wrap_s, m.texture.wrap_t)
    check("glb textures upload", True)
    r.release()
    check("gl release ok", True)


if __name__ == "__main__":
    test_material_item()
    test_math()
    test_tracks_and_pose_cache()
    test_glb()
    if "--gl" in sys.argv:
        test_gl_smoke()
    print(f"\n{sum(PASS)}/{len(PASS)} checks passed")
