"""Cycles optimization benchmark on validation-01 automotive scene.
Env: OPT_CONFIG, OPT_OUT. Prints OPT_RENDER_SECONDS."""
import bpy, os, sys, time
VAL = os.path.expanduser("~/workspace/3d_animation/production_system_v5/validation")
sys.path.insert(0, VAL)
src = open(os.path.join(VAL, "build_01_vehicle.py")).read()
exec(src[:src.index("here =")])

cfg = os.environ["OPT_CONFIG"]; out = os.environ["OPT_OUT"]
sc = bpy.context.scene; cy = sc.cycles
sc.render.engine = "CYCLES"; cy.device = "CPU"
W=int(os.environ.get("OPT_W","1080")); sc.render.resolution_x, sc.render.resolution_y = W, int(W*16/9)
sc.render.resolution_percentage = 100
cy.use_denoising = True; cy.denoiser = "OPENIMAGEDENOISE"

def paths(maxb, diff, gloss, trans, transp):
    cy.max_bounces = maxb; cy.diffuse_bounces = diff; cy.glossy_bounces = gloss
    cy.transmission_bounces = trans; cy.volume_bounces = 0
    cy.transparent_max_bounces = transp

if cfg == "base16":            # replication of V5 baseline
    cy.samples = 16; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.01
elif cfg == "spp8":
    cy.samples = 8; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.01
elif cfg == "spp8_paths":
    cy.samples = 8; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.01
    paths(4, 2, 2, 2, 4)
elif cfg == "spp4_paths_fastgi":
    cy.samples = 4; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.01
    paths(4, 2, 2, 2, 4)
    try:
        cy.use_fast_gi = True
        print("FAST_GI on, method:", getattr(cy, "fast_gi_method", "?"),
              "ao_factor:", getattr(cy, "ao_factor", "?"),
              "ao_distance:", getattr(cy, "ao_distance", "?"))
    except Exception as e:
        print("FAST_GI unavailable:", e)
elif cfg == "spp16_thr05":
    cy.samples = 16; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.05
    cy.adaptive_min_samples = 4
elif cfg == "spp8_nodof_paths":
    cy.samples = 8; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.01
    paths(4, 2, 2, 2, 4)
    sc.camera.data.dof.use_dof = False
else:
    raise SystemExit(cfg)

# simplify / tiles info
print("tile:", cy.use_auto_tile, getattr(cy, "tile_size", "?"),
      "threads:", sc.render.threads_mode, sc.render.threads)
sc.render.image_settings.file_format = "PNG"
sc.render.filepath = out
t0 = time.time()
bpy.ops.render.render(write_still=True)
print(f"OPT_RENDER_SECONDS {time.time()-t0:.1f} config={cfg} -> {out}")
