"""Run benchmark configs sequentially, measuring wall time + peak child RSS.
(/usr/bin/time is not installed on this VM; resource.getrusage(RUSAGE_CHILDREN)
ru_maxrss is the equivalent peak-memory measure.)
Usage: python3 run_benchmarks.py [config ...]
"""
import json, os, resource, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
BLENDER = os.path.expanduser(
    "~/workspace/tools/blender-dl/blender-5.2.5-linux-x64/blender")
CONFIGS = {
    "cycles16_540": "bench_cycles_540x960_16spp.png",
    "cycles16_1080": "bench_cycles_1080x1920_16spp.png",
    "cycles32_1080": "bench_cycles_1080x1920_32spp.png",
    "cycles32_1080_noadaptive": "bench_cycles_1080x1920_32spp_noadaptive.png",
    "eevee_1080": "bench_eevee_1080x1920.png",
}

results = {}
for cfg in (sys.argv[1:] or list(CONFIGS)):
    out = os.path.join(HERE, CONFIGS[cfg])
    env = dict(os.environ, BENCH_CONFIG=cfg, BENCH_OUT=out)
    env.pop("PREVIEW", None)
    t0 = time.time()
    try:
        p = subprocess.run(
            [BLENDER, "-b", "--factory-startup", "--python",
             os.path.join(HERE, "benchmark_scene.py")],
            capture_output=True, text=True, timeout=660, env=env)
        wall = time.time() - t0
        peak_kb = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
        render_s = None
        for line in p.stdout.splitlines():
            if "BENCH_RENDER_SECONDS" in line:
                render_s = float(line.split()[1])
        tail = "\n".join((p.stdout + p.stderr).splitlines()[-6:])
        results[cfg] = {"png": CONFIGS[cfg], "wall_s": round(wall, 1),
                        "render_s": render_s, "peak_rss_mb": round(peak_kb / 1024),
                        "exit": p.returncode,
                        "png_exists": os.path.exists(out), "tail": tail}
    except subprocess.TimeoutExpired:
        results[cfg] = {"png": CONFIGS[cfg], "wall_s": round(time.time() - t0, 1),
                        "render_s": None, "exit": "TIMEOUT>660s",
                        "png_exists": os.path.exists(out)}
    print(cfg, json.dumps(results[cfg]), flush=True)

with open(os.path.join(HERE, "benchmark_results.json"), "w") as f:
    json.dump(results, f, indent=2)
print("saved benchmark_results.json")
