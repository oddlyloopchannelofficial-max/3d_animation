"""Shared helpers for Production System V5 validation renders.
Blender 5.2 headless, Cycles CPU. All scenes rebuildable from scripts + CC0 assets.
"""
import bpy, bmesh, math, os, time
from mathutils import Vector, Quaternion, Matrix

ASSETS = os.path.expanduser("~/workspace/tools/assets-test")
HDRI = os.path.join(ASSETS, "sunny_country_road_2k.exr")
PREVIEW = os.environ.get("PREVIEW") == "1"


def clean_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def setup_render(samples=64, exposure=0.0):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 24 if PREVIEW else samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.01
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.max_bounces = 8
    sc.cycles.transmission_bounces = 4
    sc.cycles.caustics_reflective = False
    sc.cycles.caustics_refractive = False
    sc.render.resolution_x = 540 if PREVIEW else 1080
    sc.render.resolution_y = 960 if PREVIEW else 1920
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = exposure
    sc.render.film_transparent = False
    return sc


def render_to(path):
    sc = bpy.context.scene
    if PREVIEW:
        path = path.replace(".png", "_preview.png")
    sc.render.filepath = path
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    dt = time.time() - t0
    print(f"RENDER_SECONDS {dt:.1f} -> {path} "
          f"({sc.render.resolution_x}x{sc.render.resolution_y}, {sc.cycles.samples}spp max)")
    return dt


# ---------------------------------------------------------------- materials
def principled(name, color, metallic=0.0, rough=0.5, coat=0.0, coat_rough=0.1,
               alpha=1.0, emission=None, emission_strength=0.0, transmission=0.0,
               ior=1.45, specular=0.5):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Coat Weight"].default_value = coat
    bsdf.inputs["Coat Roughness"].default_value = coat_rough
    bsdf.inputs["Alpha"].default_value = alpha
    bsdf.inputs["Transmission Weight"].default_value = transmission
    bsdf.inputs["IOR"].default_value = ior
    bsdf.inputs["Specular IOR Level"].default_value = specular
    if emission is not None:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    if alpha < 1.0:
        m.surface_render_method = "DITHERED"
    return m


def add_noise_bump(mat, scale=40.0, strength=0.25, distance=0.002):
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 4.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = strength
    bump.inputs["Distance"].default_value = distance
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def paint_mat(name="CarPaint", color=(0.008, 0.07, 0.42)):
    return principled(name, color, metallic=0.55, rough=0.32, coat=1.0, coat_rough=0.06)


def glass_mat(name="Glass"):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    fres = nt.nodes.new("ShaderNodeFresnel")
    fres.inputs["IOR"].default_value = 1.5
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (0.85, 0.92, 0.95, 1)
    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.inputs["Color"].default_value = (0.75, 0.85, 0.9, 1)
    glossy.inputs["Roughness"].default_value = 0.05
    # mostly transparent, reflective at grazing angles; slight tint via mix floor
    ramp = nt.nodes.new("ShaderNodeMapRange")
    ramp.inputs["From Min"].default_value = 0.0
    ramp.inputs["From Max"].default_value = 1.0
    ramp.inputs["To Min"].default_value = 0.07
    ramp.inputs["To Max"].default_value = 0.95
    nt.links.new(fres.outputs["Fac"], ramp.inputs["Value"])
    nt.links.new(ramp.outputs["Result"], mix.inputs["Fac"])
    nt.links.new(transp.outputs[0], mix.inputs[1])
    nt.links.new(glossy.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return m


# ---------------------------------------------------------------- mesh utils
def finish_obj(name, mesh, mat=None, loc=(0, 0, 0), rot=(0, 0, 0), parent=None,
               smooth_angle=0.6):
    o = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = rot
    if mat:
        mesh.materials.append(mat)
    if parent:
        o.parent = parent
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    try:
        bpy.ops.object.shade_smooth_by_angle(angle=smooth_angle)
    except Exception:
        bpy.ops.object.shade_smooth()
    o.select_set(False)
    return o


def mesh_from_bmesh(name, bm):
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    return mesh


def recalc(bm):
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))


def lathe(name, profile, mat, segments=72, loc=(0, 0, 0), rot=(0, 0, 0),
          parent=None, smooth_angle=0.6):
    """Revolve (r, z) profile polygon around Z axis."""
    bm = bmesh.new()
    rings = []
    for (r, z) in profile:
        ring = []
        for i in range(segments):
            a = 2 * math.pi * i / segments
            ring.append(bm.verts.new((r * math.cos(a), r * math.sin(a), z)))
        rings.append(ring)
    n = len(profile)
    for j in range(n):
        r0, r1 = rings[j], rings[(j + 1) % n]
        if profile[j][0] == 0 and profile[(j + 1) % n][0] == 0:
            continue
        for i in range(segments):
            bm.faces.new((r0[i], r0[(i + 1) % segments],
                          r1[(i + 1) % segments], r1[i]))
    recalc(bm)
    return finish_obj(name, mesh_from_bmesh(name, bm), mat, loc, rot, parent,
                      smooth_angle)


def loft(name, stations, mat, parent=None):
    """stations: list of (x, [(y, z), ...]) half-section bottom-centre -> top-centre.
    Mirrored to full ring; end caps as ngons."""
    bm = bmesh.new()
    rings = []
    for (x, half) in stations:
        full = list(half) + [( -y, z) for (y, z) in reversed(half[1:-1])]
        ring = [bm.verts.new((x, y, z)) for (y, z) in full]
        rings.append(ring)
    m = len(rings[0])
    for j in range(len(rings) - 1):
        for i in range(m):
            bm.faces.new((rings[j][i], rings[j][(i + 1) % m],
                          rings[j + 1][(i + 1) % m], rings[j + 1][i]))
    bm.faces.new(tuple(reversed(rings[0])))
    bm.faces.new(tuple(rings[-1]))
    recalc(bm)
    return finish_obj(name, mesh_from_bmesh(name, bm), mat, parent=parent)


def rounded_box(name, dims, loc, mat, radius=0.01, rot=(0, 0, 0), parent=None,
                segments=4, subdiv=0):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bev = o.modifiers.new("bev", "BEVEL")
    bev.width = min(radius, min(dims) * 0.49)
    bev.segments = segments
    if subdiv:
        sub = o.modifiers.new("sub", "SUBSURF")
        sub.levels = subdiv
        sub.render_levels = subdiv
    if mat:
        o.data.materials.append(mat)
    if parent:
        o.parent = parent
        o.matrix_parent_inverse = Matrix.Identity(4)  # loc/rot are local to parent
    try:
        bpy.ops.object.shade_smooth_by_angle(angle=0.6)
    except Exception:
        bpy.ops.object.shade_smooth()
    return o


def cyl(name, radius, depth, loc, mat, rot=(0, 0, 0), parent=None, vertices=40,
        bevel=0.0):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius,
                                        depth=depth, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    if bevel:
        bev = o.modifiers.new("bev", "BEVEL")
        bev.width = bevel
        bev.segments = 3
        bev.limit_method = "ANGLE"
    if mat:
        o.data.materials.append(mat)
    if parent:
        o.parent = parent
        o.matrix_parent_inverse = Matrix.Identity(4)  # loc/rot are local to parent
    try:
        bpy.ops.object.shade_smooth_by_angle(angle=0.6)
    except Exception:
        bpy.ops.object.shade_smooth()
    return o


def cyl_between(name, p1, p2, radius, mat, parent=None, vertices=24):
    p1, p2 = Vector(p1), Vector(p2)
    d = p2 - p1
    o = cyl(name, radius, d.length, (p1 + p2) / 2, mat, parent=parent,
            vertices=vertices)
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
    if parent:
        o.matrix_parent_inverse = Matrix.Identity(4)  # loc/rot are local to parent
    return o


def tube(name, points, radius, mat, parent=None, resolution=4):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = radius
    cu.bevel_resolution = 4
    cu.resolution_u = resolution
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(points) - 1)
    for bp, p in zip(sp.bezier_points, points):
        bp.co = p
        bp.handle_left_type = "AUTO"
        bp.handle_right_type = "AUTO"
    o = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(o)
    if mat:
        cu.materials.append(mat)
    if parent:
        o.parent = parent
        o.matrix_parent_inverse = Matrix.Identity(4)  # loc/rot are local to parent
    return o


def torus(name, major, minor, loc, mat, rot=(0, 0, 0), parent=None):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor,
                                     major_segments=64, minor_segments=16,
                                     location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    if mat:
        o.data.materials.append(mat)
    if parent:
        o.parent = parent
        o.matrix_parent_inverse = Matrix.Identity(4)  # loc/rot are local to parent
    bpy.ops.object.shade_smooth()
    return o


def empty(name, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = rot
    if parent:
        o.parent = parent
    bpy.context.view_layer.update()
    return o


def apply_modifiers(o):
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    for mod in list(o.modifiers):
        try:
            bpy.ops.object.modifier_apply(modifier=mod.name)
        except Exception as e:
            print("modifier apply failed", o.name, mod.name, e)
    o.select_set(False)


def boolean_cut(obj, cutter, material_mode="TRANSFER"):
    """Apply existing modifiers on obj, cut with cutter mesh, delete cutter."""
    apply_modifiers(obj)
    mod = obj.modifiers.new("cut", "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.solver = "EXACT"
    mod.material_mode = material_mode
    mod.object = cutter
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    obj.select_set(False)
    bpy.data.objects.remove(cutter, do_unlink=True)


def subdiv(o, levels=2):
    sub = o.modifiers.new("sub", "SUBSURF")
    sub.levels = levels
    sub.render_levels = levels
    return o


def look_at(o, target, roll=0.0, up_hint=(0, 0, 1)):
    fwd = (Vector(target) - Vector(o.location)).normalized()
    zaxis = -fwd
    xaxis = Vector(up_hint).cross(zaxis).normalized()
    yaxis = zaxis.cross(xaxis)
    m = Matrix.Identity(4)
    m.col[0].xyz = xaxis
    m.col[1].xyz = yaxis
    m.col[2].xyz = zaxis
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = m.to_quaternion()
    if roll:
        q = Quaternion(fwd, roll)
        o.rotation_quaternion = q @ o.rotation_quaternion


def camera(name, loc, target, lens=50, fstop=None, focus_dist=None, up_hint=(0, 0, 1)):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.clip_start = 0.02
    cd.clip_end = 200
    o = bpy.data.objects.new(name, cd)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    look_at(o, target, up_hint=up_hint)
    if fstop:
        cd.dof.use_dof = True
        cd.dof.aperture_fstop = fstop
        cd.dof.focus_distance = focus_dist or (Vector(target) - Vector(loc)).length
    bpy.context.scene.camera = o
    return o


# ---------------------------------------------------------------- world/light
def hdri_world(strength=0.8, rot_z=0.0, visible=True):
    w = bpy.data.worlds.new("World")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(HDRI)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value[2] = rot_z
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
    if visible:
        nt.links.new(env.outputs["Color"], bg.inputs["Color"])
        nt.links.new(bg.outputs[0], out.inputs["Surface"])
    else:
        # HDRI lights the scene; camera sees a clean dark gradient
        bg2 = nt.nodes.new("ShaderNodeBackground")
        bg2.inputs["Color"].default_value = (0.012, 0.014, 0.018, 1)
        bg2.inputs["Strength"].default_value = 1.0
        lp = nt.nodes.new("ShaderNodeLightPath")
        mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(env.outputs["Color"], bg.inputs["Color"])
        nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
        nt.links.new(bg.outputs[0], mix.inputs[1])
        nt.links.new(bg2.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return w


def sun(name, energy, rot_deg, angle_deg=2.0, color=(1, 0.96, 0.9)):
    ld = bpy.data.lights.new(name, "SUN")
    ld.energy = energy
    ld.angle = math.radians(angle_deg)
    ld.color = color
    o = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(o)
    o.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    return o


def area_light(name, loc, target, energy, size, color=(1, 1, 1)):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy
    ld.shape = "RECTANGLE"
    ld.size = size
    ld.size_y = size * 0.6
    ld.color = color
    o = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    look_at(o, target)
    return o


def backdrop(name="Backdrop", dist=0.55, size=3.0, color=(0.03, 0.035, 0.045)):
    """Curved studio backdrop behind subject (subject near origin, camera +Z)."""
    bm = bmesh.new()
    rows = []
    for i in range(13):
        t = i / 12
        z = -dist - 0.35 * (t ** 2)
        y = -size / 2 + size * t
        row = [bm.verts.new((-size / 2, y, z)), bm.verts.new((size / 2, y, z))]
        rows.append(row)
    for j in range(12):
        bm.faces.new((rows[j][0], rows[j][1], rows[j + 1][1], rows[j + 1][0]))
    recalc(bm)
    m = principled(name + "Mat", color, rough=0.95)
    # radial falloff so edges fall to near-black
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    grad = nt.nodes.new("ShaderNodeTexGradient")
    grad.gradient_type = "SPHERICAL"
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.72
    ramp.color_ramp.elements[0].color = (*color, 1)
    ramp.color_ramp.elements[1].position = 1.0
    ramp.color_ramp.elements[1].color = (0.004, 0.005, 0.007, 1)
    nt.links.new(tc.outputs["Object"], grad.inputs["Vector"])
    nt.links.new(grad.outputs["Color"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    o = finish_obj(name, mesh_from_bmesh(name, bm), m)
    return o


# ---------------------------------------------------------------- environment
def asphalt_ground():
    def asphalt_mat():
        m = bpy.data.materials.new("Asphalt")
        m.use_nodes = True
        nt = m.node_tree
        bsdf = nt.nodes["Principled BSDF"]
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (2.2, 2.2, 2.2)  # ~4.5 m tile on 10 m UV
        nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

        def tex(fname, colorspace="sRGB"):
            n = nt.nodes.new("ShaderNodeTexImage")
            n.image = bpy.data.images.load(os.path.join(ASSETS, fname))
            n.image.colorspace_settings.name = colorspace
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


    bpy.ops.mesh.primitive_plane_add(size=10, location=(0, 0, 0))
    road = bpy.context.active_object
    road.name = "Road"
    road.scale = (9, 1.35, 1)
    bpy.ops.object.transform_apply(scale=True)
    road.data.materials.append(asphalt_mat())

    # grass verges either side, noise-displaced, blending to HDRI fields
    grass_mat = add_noise_bump(principled("Grass", (0.010, 0.028, 0.007), rough=1.0),
                               60, 0.7, 0.05)
    for side in (1, -1):
        bpy.ops.mesh.primitive_plane_add(size=10, location=(0, side * 19.5, -0.04))
        g = bpy.context.active_object
        g.name = "Verge"
        g.scale = (12, 2.2, 1)
        bpy.ops.object.transform_apply(scale=True)
        g.data.materials.append(grass_mat)

    # worn white edge line + centre dashes
    line_mat = add_noise_bump(principled("RoadPaint", (0.62, 0.62, 0.60), rough=0.85),
                              90, 0.4, 0.01)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -2.6, 0.004))
    el = bpy.context.active_object
    el.name = "EdgeLine"
    el.scale = (45, 0.13, 1)
    bpy.ops.object.transform_apply(scale=True)
    el.data.materials.append(line_mat)
    for i in range(-4, 5):
        if i == 0:
            continue
        bpy.ops.mesh.primitive_plane_add(size=1, location=(i * 4.5, 2.9, 0.004))
        d = bpy.context.active_object
        d.name = "Dash"
        d.scale = (1.6, 0.13, 1)
        bpy.ops.object.transform_apply(scale=True)
        d.data.materials.append(line_mat)

