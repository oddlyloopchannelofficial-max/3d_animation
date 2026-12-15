"""Round-2 zero-cost benchmarks on validation-01 sedan scene.
Env: CFG, OUT. Prints BENCH seconds."""
import bpy, os, sys, time, math
VAL = os.path.expanduser("~/workspace/3d_animation/production_system_v5/validation")
sys.path.insert(0, VAL)
src = open(os.path.join(VAL, "build_01_vehicle.py")).read()
exec(src[:src.index("here =")])
sc = bpy.context.scene
cfg = os.environ["CFG"]; out = os.environ["OUT"]

def cycles(spp, res, fastgi=True, paths=True):
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"
    sc.cycles.samples = spp; sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.01
    sc.cycles.use_denoising = True; sc.cycles.denoiser = "OPENIMAGEDENOISE"
    if paths:
        lp = sc.cycles; lp.max_bounces = 4; lp.diffuse_bounces = 2
        lp.glossy_bounces = 2; lp.transmission_bounces = 2; lp.transparent_max_bounces = 4
    if fastgi:
        sc.cycles.use_fast_gi = True; sc.cycles.fast_gi_method = "REPLACE"
        sc.cycles.ao_bounces_render = 1
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.use_persistent_data = True

def render(tag):
    sc.render.image_settings.file_format = "PNG"; sc.render.filepath = out
    t0 = time.time(); bpy.ops.render.render(write_still=True)
    print(f"BENCH {tag} {time.time()-t0:.1f}s -> {out}", flush=True)

if cfg == "opt8_1080": cycles(8, (1080,1920)); render(cfg)
elif cfg == "opt4_1080": cycles(4, (1080,1920)); render(cfg)
elif cfg == "opt8_720": cycles(8, (720,1280)); render(cfg)
elif cfg == "opt8_540": cycles(8, (540,960)); render(cfg)
elif cfg == "complexity_540":
    cycles(8, (540,960))
    # texture cap 1K, light clamping, simplify, camera culling
    try: sc.cycles.texture_limit_render = "1024"
    except Exception as e: print("texlimit", e)
    sc.cycles.sample_clamp_indirect = 5.0
    sc.render.use_simplify = True
    sc.render.simplify_subdivision_render = 0
    sc.render.simplify_child_particles_render = 0.5
    try:
        sc.cycles.use_camera_cull = True; sc.cycles.camera_cull_margin = 0.1
        for o in bpy.data.objects:
            if hasattr(o, "cycles"): o.cycles.use_camera_cull = True
    except Exception as e: print("cull", e)
    render(cfg)
elif cfg.startswith("threads"):
    cycles(8, (540,960))
    n = int(cfg[-1]); sc.render.threads_mode = "FIXED"; sc.render.threads = n
    render(cfg)
elif cfg == "bake_ground":
    # Bake combined lighting into ground diffuse texture, then swap material
    cycles(16, (540,960))
    ground = None
    for o in bpy.data.objects:
        if o.type == "MESH" and o.dimensions.x > 20: ground = o
    print("GROUND", ground.name if ground else None, [o.name for o in bpy.data.objects if o.type=="MESH"][:20])
    # add bake image to ground material
    mat = ground.data.materials[0]; nt = mat.node_tree
    img = bpy.data.images.new("ground_bake", 1024, 1024)
    node = nt.nodes.new("ShaderNodeTexImage"); node.image = img
    nt.nodes.active = node
    bpy.ops.object.select_all(action="DESELECT"); ground.select_set(True)
    bpy.context.view_layer.objects.active = ground
    sc.cycles.bake_type = "COMBINED"
    sc.render.bake.use_pass_direct = True; sc.render.bake.use_pass_indirect = True
    sc.render.bake.use_pass_color = True; sc.render.bake.margin = 4
    t0 = time.time(); bpy.ops.object.bake(type="COMBINED")
    print(f"BENCH bake_ground_bake {time.time()-t0:.1f}s", flush=True)
    img.filepath_raw = os.path.join(os.path.dirname(out), "ground_bake.png")
    img.file_format = "PNG"; img.save()
    # swap: emission-ish diffuse from baked texture (unlit)
    nt.nodes.clear()
    tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = img
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 1.0
    outn = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(tex.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs[0], outn.inputs["Surface"])
    cycles(4, (540,960)); render("bake_ground_frame4spp")
    cycles(8, (540,960)); render("bake_ground_frame8spp")
else:
    raise SystemExit(cfg)
