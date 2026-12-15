import bpy, math
from mathutils import Vector

HDRI = "/home/hatch/workspace/tools/assets-test/sunny_country_road_2k.exr"
DOG = "/home/hatch/workspace/3d_animation/production_system_v6/animals/assets/afk_dog.glb"

def load_dog(action=None, frame=1):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=DOG)
    for o in list(bpy.data.objects):
        if o.name == 'Icosphere':
            bpy.data.objects.remove(o)
    arm = [o for o in bpy.data.objects if o.type=='ARMATURE'][0]
    # normalize: model is ~5.2 long / 2.78 tall; scale so height ~0.72m (Labrador head height)
    root = [o for o in bpy.data.objects if o.parent is None]
    for o in root:
        o.scale = (0.26, 0.26, 0.26)
    bpy.context.view_layer.update()
    if action:
        act = bpy.data.actions[action]
        if not arm.animation_data: arm.animation_data_create()
        arm.animation_data.action = act
        bpy.context.scene.frame_set(frame)
    return arm

def dog_bbox():
    pts=[]
    for o in bpy.data.objects:
        if o.type=='MESH':
            dg = bpy.context.evaluated_depsgraph_get()
            eo = o.evaluated_get(dg)
            for c in eo.bound_box: pts.append(eo.matrix_world @ Vector(c))
    mn=Vector((min(p[i] for p in pts) for i in range(3)))
    mx=Vector((max(p[i] for p in pts) for i in range(3)))
    return mn, mx

def setup_world(hdri_strength=1.0, sun_energy=2.5):
    sc = bpy.context.scene
    w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(HDRI)
    nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = hdri_strength
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun",'SUN'))
    sc.collection.objects.link(sun)
    sun.data.energy = sun_energy; sun.data.angle = math.radians(2)
    sun.rotation_euler = (math.radians(48), 0, math.radians(40))
    return sc

def add_ground(z=0.0, size=60):
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0,0,z))
    g = bpy.context.object; g.name="Ground"
    m = bpy.data.materials.new("Grass"); m.use_nodes=True
    nt=m.node_tree; bsdf=nt.nodes["Principled BSDF"]
    noise=nt.nodes.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value=2.5
    noise.inputs["Detail"].default_value=6
    ramp=nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color=(0.04,0.12,0.02,1)
    ramp.color_ramp.elements[1].color=(0.14,0.28,0.07,1)
    bump=nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value=0.25
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value=0.95
    g.data.materials.append(m)
    return g

def add_camera(loc, target, lens=50):
    sc=bpy.context.scene
    cam=bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    sc.collection.objects.link(cam); sc.camera=cam
    cam.location=loc; cam.data.lens=lens
    d=Vector(target)-Vector(loc)
    cam.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
    return cam

def render_settings(x, y, samples, filepath, motion_blur=False):
    sc=bpy.context.scene
    sc.render.engine='CYCLES'
    sc.cycles.samples=samples; sc.cycles.use_denoising=True
    sc.cycles.use_adaptive_sampling=True; sc.cycles.adaptive_threshold=0.02
    sc.cycles.max_bounces=6; sc.cycles.transparent_max_bounces=4
    sc.cycles.device='CPU'
    sc.render.resolution_x=x; sc.render.resolution_y=y
    sc.render.filepath=filepath
    sc.render.image_settings.file_format='PNG'
    sc.view_settings.view_transform='AgX'
    sc.render.use_motion_blur=motion_blur
    return sc

def add_fur(mesh_obj, count=4000, length=0.012):
    bpy.context.view_layer.objects.active = mesh_obj
    mesh_obj.select_set(True)
    bpy.ops.object.particle_system_add()
    ps = mesh_obj.particle_systems[-1]
    s = ps.settings
    s.type='HAIR'; s.count=count; s.hair_length=length
    s.render_type='PATH'; s.child_type='INTERPOLATED'
    s.rendered_child_count=8; s.child_length=0.9
    s.root_radius=0.0012; s.tip_radius=0.0004
    mat = bpy.data.materials.new("Fur"); mat.use_nodes=True
    nt=mat.node_tree; nt.nodes.clear()
    out=nt.nodes.new("ShaderNodeOutputMaterial")
    hair=nt.nodes.new("ShaderNodeBsdfHairPrincipled")
    hair.inputs["Color"].default_value=(0.62,0.48,0.32,1)
    hair.inputs["Roughness"].default_value=0.55
    nt.links.new(hair.outputs[0], out.inputs["Surface"])
    mesh_obj.data.materials.append(mat)
    s.material = len(mesh_obj.data.materials)
    return ps
