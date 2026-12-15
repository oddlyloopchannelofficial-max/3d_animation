"""Environment v2 for validation 01: graded verges, instanced vegetation
(grass tufts + hedge blobs + leaf-card trees, procedural alpha textures),
guardrail + edge posts, light atmospheric volume. Original procedural work.
"""
import bpy, bmesh, math, os, random
from mathutils import Vector
from common import (principled, add_noise_bump, rounded_box, cyl, cyl_between,
                    empty, finish_obj, mesh_from_bmesh, recalc, ASSETS)

RNG = random.Random(20261215)


# ---------------------------------------------------------------- textures
def _make_image(name, size, painter):
    img = bpy.data.images.new(name, size, size, alpha=True)
    px = [0.0] * (size * size * 4)
    painter(px, size)
    img.pixels = px
    img.update()
    return img


def leaf_texture():
    def paint(px, s):
        for _ in range(3200):
            cx, cy = RNG.uniform(0, s), RNG.uniform(0, s)
            r = RNG.uniform(2, 6)
            g = RNG.uniform(0.16, 0.42)
            col = (g * RNG.uniform(0.35, 0.6), g, g * RNG.uniform(0.25, 0.45))
            for yy in range(int(cy - r), int(cy + r) + 1):
                for xx in range(int(cx - r), int(cx + r) + 1):
                    if 0 <= xx < s and 0 <= yy < s:
                        d = ((xx - cx) / r) ** 2 + ((yy - cy) / (r * 0.62)) ** 2
                        if d < 1.0:
                            i = (yy * s + xx) * 4
                            px[i:i + 4] = [col[0], col[1], col[2], 1.0]
    return _make_image("LeafCards", 256, paint)


def grass_texture():
    def paint(px, s):
        for _ in range(260):
            bx = RNG.uniform(0, s)
            h = RNG.uniform(s * 0.45, s * 0.98)
            lean = RNG.uniform(-14, 14)
            w = RNG.uniform(1.2, 2.6)
            g = RNG.uniform(0.12, 0.34)
            col = (g * 0.45, g, g * 0.32)
            steps = int(h)
            for t in range(steps):
                f = t / steps
                cx = bx + lean * f * f
                ww = w * (1 - f * 0.85)
                for xx in range(int(cx - ww), int(cx + ww) + 1):
                    if 0 <= xx < s and t < s:
                        i = (t * s + xx) * 4
                        shade = 0.55 + 0.45 * f
                        px[i:i + 4] = [col[0] * shade, col[1] * shade,
                                       col[2] * shade, 1.0]
    return _make_image("GrassBlades", 256, paint)


def alpha_card_mat(name, img, rough=0.9):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    bsdf.inputs["Roughness"].default_value = rough
    m.surface_render_method = "DITHERED"
    return m


def _card_mesh(name, w, h, crosses=1):
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    for c in range(crosses):
        a = math.pi * c / crosses
        dx, dy = math.cos(a) * w / 2, math.sin(a) * w / 2
        vs = [bm.verts.new((-dx, -dy, 0)), bm.verts.new((dx, dy, 0)),
              bm.verts.new((dx, dy, h)), bm.verts.new((-dx, -dy, h))]
        f = bm.faces.new(vs)
        for loop, co in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
            loop[uv].uv = co
        vs2 = [bm.verts.new(v.co) for v in vs]
        f2 = bm.faces.new(list(reversed(vs2)))   # back side (own verts)
        for loop, co in zip(f2.loops, ((1, 0), (0, 0), (0, 1), (1, 1))):
            loop[uv].uv = co
    return mesh_from_bmesh(name, bm)


# ---------------------------------------------------------------- ground
def _asphalt_mat():
    m = bpy.data.materials.new("Asphalt")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (2.2, 2.2, 2.2)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

    def tex(fname, cs="sRGB"):
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(os.path.join(ASSETS, fname))
        n.image.colorspace_settings.name = cs
        n.extension = "REPEAT"
        nt.links.new(mp.outputs["Vector"], n.inputs["Vector"])
        return n

    diff = tex("asphalt_03_Diffuse_2k.jpg")
    rough = tex("asphalt_03_Rough_2k.jpg", "Non-Color")
    ao = tex("asphalt_03_AO_2k.jpg", "Non-Color")
    nor = tex("asphalt_03_nor_gl_2k.jpg", "Non-Color")
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs[0].default_value = 0.85
    nt.links.new(diff.outputs["Color"], mix.inputs[6])
    nt.links.new(ao.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    nt.links.new(rough.outputs["Color"], bsdf.inputs["Roughness"])
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nm.inputs["Strength"].default_value = 0.85
    nt.links.new(nor.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def _grass_ground_mat():
    m = principled("GrassGround", (0.016, 0.045, 0.010), rough=1.0)
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 1.6
    noise.inputs["Detail"].default_value = 6.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.010, 0.030, 0.007, 1)
    ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements[1].color = (0.045, 0.085, 0.018, 1)
    el = ramp.color_ramp.elements.new(0.92)
    el.color = (0.075, 0.062, 0.026, 1)      # dry patches
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bump_n = nt.nodes.new("ShaderNodeTexNoise")
    bump_n.inputs["Scale"].default_value = 90.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.8
    bump.inputs["Distance"].default_value = 0.06
    nt.links.new(tc.outputs["Object"], bump_n.inputs["Vector"])
    nt.links.new(bump_n.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def _verge(name, side, mat):
    """Graded verge strip: rises away from road with noise undulation."""
    bm = bmesh.new()
    xs = [(-60 + 4 * i) for i in range(31)]
    rows = []
    for j in range(9):
        t = j / 8
        y = side * (3.65 + 26 * t ** 1.35)
        row = []
        for x in xs:
            z = -0.03 + 1.5 * t ** 2 + 0.10 * math.sin(x * 0.35 + side) * t \
                + RNG.uniform(-0.03, 0.03) * t
            row.append(bm.verts.new((x, y, z)))
        rows.append(row)
    for j in range(8):
        for i in range(len(xs) - 1):
            bm.faces.new((rows[j][i], rows[j][i + 1],
                          rows[j + 1][i + 1], rows[j + 1][i]))
    recalc(bm)
    return finish_obj(name, mesh_from_bmesh(name, bm), mat)


# ---------------------------------------------------------------- vegetation
def _hedge_blob(mat):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1.0)
    o = bpy.context.active_object
    o.name = "HedgeBlob"
    for v in o.data.vertices:
        n = 1.0 + RNG.uniform(-0.16, 0.16)
        v.co.x *= n
        v.co.y *= n
        v.co.z *= n * 0.82
    o.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return o


def _tree(x, y, scale, trunk_mat, leaf_mat, card_mesh):
    g = empty("Tree", loc=(x, y, 0.55))
    bpy.ops.mesh.primitive_cone_add(vertices=14, radius1=0.16 * scale,
                                    radius2=0.07 * scale, depth=2.6 * scale,
                                    location=(0, 0, 1.3 * scale))
    trunk = bpy.context.active_object
    trunk.name = "Trunk"
    trunk.data.materials.append(trunk_mat)
    trunk.parent = g
    from mathutils import Matrix
    trunk.matrix_parent_inverse = Matrix.Identity(4)
    for i in range(4):
        a = RNG.uniform(0, 2 * math.pi)
        cyl_between("Branch", (0, 0, 2.1 * scale),
                    (0.9 * scale * math.cos(a), 0.9 * scale * math.sin(a),
                     3.1 * scale), 0.045 * scale, trunk_mat, parent=g,
                    vertices=10)
    # dark inner canopy mass + leaf cards shell
    blob = _hedge_blob(leaf_mat)
    blob.location = (0, 0, 3.6 * scale)
    blob.scale = (1.55 * scale, 1.55 * scale, 1.35 * scale)
    blob.parent = g
    blob.matrix_parent_inverse = Matrix.Identity(4)
    for i in range(24):
        a = RNG.uniform(0, 2 * math.pi)
        el = RNG.uniform(-0.5, 0.9)
        r = 1.45 * scale
        card = bpy.data.objects.new("LeafCard", card_mesh)
        bpy.context.scene.collection.objects.link(card)
        card.location = (r * math.cos(a) * math.cos(el),
                         r * math.sin(a) * math.cos(el),
                         3.6 * scale + r * math.sin(el))
        card.rotation_euler = (RNG.uniform(0, 3.14), RNG.uniform(0, 3.14),
                               RNG.uniform(0, 3.14))
        s = RNG.uniform(0.75, 1.15) * scale
        card.scale = (s, s, s)
        card.visible_shadow = False
        card.parent = g
        card.matrix_parent_inverse = Matrix.Identity(4)
    return g


def build_environment_v2():
    # road (7.4 m wide) + markings
    bpy.ops.mesh.primitive_plane_add(size=10, location=(0, 0, 0))
    road = bpy.context.active_object
    road.name = "Road"
    road.scale = (12, 0.74, 1)
    bpy.ops.object.transform_apply(scale=True)
    road.data.materials.append(_asphalt_mat())
    line_mat = add_noise_bump(principled("RoadPaint", (0.62, 0.62, 0.60),
                                         rough=0.85), 90, 0.4, 0.01)
    for sy in (-3.35, 3.35):
        bpy.ops.mesh.primitive_plane_add(size=1, location=(0, sy, 0.004))
        el = bpy.context.active_object
        el.name = "EdgeLine"
        el.scale = (60, 0.13, 1)
        bpy.ops.object.transform_apply(scale=True)
        el.data.materials.append(line_mat)
    for i in range(-8, 9):
        if i == 0:
            continue
        bpy.ops.mesh.primitive_plane_add(size=1, location=(i * 4.5, 0, 0.004))
        d = bpy.context.active_object
        d.name = "Dash"
        d.scale = (1.6, 0.13, 1)
        bpy.ops.object.transform_apply(scale=True)
        d.data.materials.append(line_mat)

    grass_mat = _grass_ground_mat()
    _verge("VergeFar", -1, grass_mat)
    _verge("VergeNear", 1, grass_mat)

    leaf_img = leaf_texture()
    grass_img = grass_texture()
    leaf_mat = alpha_card_mat("LeafCardMat", leaf_img)
    tuft_mat = alpha_card_mat("GrassTuftMat", grass_img)
    hedge_mat = add_noise_bump(principled("HedgeLeaf", (0.022, 0.062, 0.014),
                                          rough=0.95), 26, 0.9, 0.09)
    trunk_mat = add_noise_bump(principled("Bark", (0.045, 0.030, 0.018),
                                          rough=0.95), 60, 0.7, 0.03)

    # instanced grass tufts along both road edges (shared mesh/material)
    tuft_mesh = _card_mesh("GrassTuft", 0.42, 0.30, crosses=3)
    tuft_mesh.materials.append(tuft_mat)
    proto = bpy.data.objects.new("GrassTuft", tuft_mesh)
    bpy.context.scene.collection.objects.link(proto)
    proto.location = (0, -4.1, 0)
    proto.visible_shadow = False
    for i in range(280):
        side = -1 if i % 3 else 1
        o = proto.copy()          # linked copy: shared mesh = instancing
        bpy.context.scene.collection.objects.link(o)
        o.location = (RNG.uniform(-26, 26),
                      side * RNG.uniform(3.85, 5.6),
                      RNG.uniform(-0.02, 0.05))
        o.rotation_euler = (0, 0, RNG.uniform(0, 3.14))
        s = RNG.uniform(0.7, 1.5)
        o.scale = (s, s, s * RNG.uniform(0.8, 1.25))

    # hedge row behind guardrail (background side)
    proto_blob = _hedge_blob(hedge_mat)
    proto_blob.location = (-19, -7.6, 0.75)
    proto_blob.scale = (1.5, 1.1, 0.95)
    for i in range(34):
        o = proto_blob.copy()
        bpy.context.scene.collection.objects.link(o)
        o.location = (-25 + i * 1.52 + RNG.uniform(-0.25, 0.25),
                      -7.6 + RNG.uniform(-0.4, 0.4), 0.72)
        o.rotation_euler = (0, 0, RNG.uniform(0, 3.14))
        s = RNG.uniform(0.85, 1.3)
        o.scale = (1.5 * s, 1.1 * s, 0.95 * s)

    # trees behind hedge + a couple on near side far from camera axis
    card_mesh = _card_mesh("LeafCard", 1.5, 1.5, crosses=1)
    card_mesh.materials.append(leaf_mat)
    for (x, y, s) in [(-16, -12.5, 1.25), (-9.5, -10.5, 1.0), (-3.5, -13, 1.4),
                      (3.0, -11, 1.05), (9.5, -12.5, 1.3), (16, -10.5, 1.0),
                      (22, -13.5, 1.35), (-22, -11.5, 1.1)]:
        _tree(x, y, s, trunk_mat, hedge_mat, card_mesh)

    # guardrail (background side): posts + twin beams
    rail_mat = principled("GuardrailSteel", (0.42, 0.44, 0.46), metallic=0.9,
                          rough=0.42)
    post_mat = principled("RailPost", (0.16, 0.16, 0.17), metallic=0.7, rough=0.6)
    for i in range(-6, 7):
        rounded_box("RailPost", (0.14, 0.09, 0.78), (i * 4.0, -4.55, 0.36),
                    post_mat, radius=0.015)
    for rz in (0.52, 0.72):
        rounded_box("RailBeam", (52, 0.055, 0.17), (0, -4.48, rz), rail_mat,
                    radius=0.02)
    # delineator posts near side with red reflectors
    refl = principled("Reflector", (0.5, 0.02, 0.01), rough=0.3,
                      emission=(0.6, 0.03, 0.01), emission_strength=0.6)
    for i in range(-3, 4):
        if i == 0:
            continue
        rounded_box("Delineator", (0.09, 0.05, 0.95), (i * 7.0, 4.15, 0.45),
                    principled("PostWhite", (0.75, 0.75, 0.73), rough=0.6),
                    radius=0.012)
        rounded_box("ReflectorBand", (0.095, 0.055, 0.09), (i * 7.0, 4.15, 0.82),
                    refl, radius=0.01)

    # NOTE: volumetric atmosphere was tested and removed — Cycles CPU cost
    # was prohibitive (540x960 preview exceeded 6 min vs 38 s baseline).
    # Depth cueing instead comes from hedge/tree layering + HDRI haze.
