"""5-frame camera dolly, 540x960 opt4. Env: FRAMES=1-5 or single range."""
import bpy, os, sys, math
VAL = os.path.expanduser("~/workspace/3d_animation/production_system_v5/validation")
sys.path.insert(0, VAL)
src = open(os.path.join(VAL, "build_01_vehicle.py")).read()
exec(src[:src.index("here =")])
sc = bpy.context.scene
sc.render.engine="CYCLES"; sc.cycles.samples=4
sc.cycles.use_denoising=True; sc.cycles.denoiser="OPENIMAGEDENOISE"
sc.cycles.max_bounces=4; sc.cycles.diffuse_bounces=2; sc.cycles.glossy_bounces=2
sc.cycles.use_fast_gi=True; sc.cycles.fast_gi_method="REPLACE"
sc.render.resolution_x, sc.render.resolution_y = 540, 960
sc.render.resolution_percentage=100; sc.render.use_persistent_data=True
sc.render.image_settings.file_format="PNG"
cam = bpy.data.objects["Cam"]
sc.frame_start, sc.frame_end = 1, 5
for f, x in [(1,7.7),(5,6.7)]:
    cam.location.x = x; cam.keyframe_insert("location", frame=f)
outdir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", "seq")
os.makedirs(outdir, exist_ok=True)
sc.render.filepath = os.path.join(outdir, "frame_")
a,b = os.environ.get("FRAMES","1-5").split("-")
sc.frame_start, sc.frame_end = int(a), int(b)
bpy.ops.render.render(animation=True)
print("SEQ DONE", a, b)
