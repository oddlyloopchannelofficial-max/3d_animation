"""Benchmark harness: builds the SAME validation-01 scene, overrides render
config from BENCH_CONFIG env, renders to BENCH_OUT.
Configs: cycles16_540, cycles16_1080, cycles32_1080, cycles32_1080_noadaptive,
eevee_1080.
"""
import bpy, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "build_01_vehicle.py")).read()
src = src[:src.index("here =")]
exec(src)

cfg = os.environ["BENCH_CONFIG"]
out = os.environ["BENCH_OUT"]
sc = bpy.context.scene

if cfg.startswith("cycles"):
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 32 if "32" in cfg else 16
    sc.cycles.use_adaptive_sampling = "noadaptive" not in cfg
    sc.cycles.adaptive_threshold = 0.01
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    if cfg.endswith("_540"):
        sc.render.resolution_x, sc.render.resolution_y = 540, 960
    else:
        sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
elif cfg == "eevee_1080":
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
    ee = sc.eevee
    ee.taa_render_samples = 64
    ee.use_shadows = True
    ee.shadow_ray_count = 4
    ee.shadow_step_count = 8
    ee.use_raytracing = True
    try:
        ee.shadow_resolution_scale = 1.0
    except Exception as e:
        print("shadow_resolution_scale unavailable:", e)
    print("EEVEE_SETTINGS taa=64 shadows=on ray_count=4 step_count=8 raytracing=on")
else:
    raise SystemExit(f"unknown config {cfg}")

sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = "PNG"
sc.render.filepath = out
t0 = time.time()
bpy.ops.render.render(write_still=True)
print(f"BENCH_RENDER_SECONDS {time.time() - t0:.1f} config={cfg} -> {out}")
