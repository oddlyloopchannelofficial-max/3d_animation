"""Frame rendering and video assembly.

Frames are rendered supersampled (config: 1.5x) and downscaled with
Lanczos for anti-aliasing, written as PNGs to a scratch directory, then
encoded with ffmpeg to H.264 yuv420p.  Rendering is parallelised across
CPU cores with multiprocessing; every frame is a pure function of its
frame number, so ranges can be re-rendered independently.
"""
import json
import os
import subprocess
import sys
from multiprocessing import Pool

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__),
                                                "..", "..", "..")))
from shared.engine3d.renderer import render, background   # noqa: E402
import animation                                          # noqa: E402

PROJECT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
with open(os.path.join(PROJECT_DIR, "config.json")) as fh:
    CONFIG = json.load(fh)
OUT = CONFIG["output"]
SS = CONFIG["render"]["supersample"]
RW, RH = int(OUT["width"] * SS), int(OUT["height"] * SS)


def render_frame(frame):
    """Render one output frame at final resolution (PIL Image)."""
    layers = animation.frame_layers(frame)
    acc = None
    for items, camera, light, bg, grade, weight in layers:
        img = render(items, camera, light, RW, RH,
                     background(RW, RH, **bg), grade=grade)
        arr = np.asarray(img).astype(np.float32) * weight
        acc = arr if acc is None else acc + arr
    img = Image.fromarray(np.clip(acc, 0, 255).astype(np.uint8), "RGB")
    if SS != 1.0:
        img = img.resize((OUT["width"], OUT["height"]), Image.LANCZOS)
    return img


def _render_to_file(job):
    frame, path = job
    render_frame(frame).save(path)
    return frame


def render_frames(frames, out_dir, workers=4):
    os.makedirs(out_dir, exist_ok=True)
    jobs = [(f, os.path.join(out_dir, f"frame_{f:04d}.png")) for f in frames]
    if workers <= 1:
        for job in jobs:
            _render_to_file(job)
    else:
        with Pool(workers) as pool:
            for done in pool.imap_unordered(_render_to_file, jobs, chunksize=4):
                if done % 100 == 0:
                    print(f"  frame {done} done", flush=True)
    return out_dir


def encode(frames_dir, out_path):
    cmd = ["ffmpeg", "-y", "-framerate", str(OUT["fps"]),
           "-i", os.path.join(frames_dir, "frame_%04d.png"),
           "-frames:v", str(OUT["frames"]),
           "-c:v", OUT["codec"], "-pix_fmt", OUT["pix_fmt"],
           "-crf", str(OUT["crf"]), "-preset", OUT["preset"],
           "-r", str(OUT["fps"]), "-an",
           "-movflags", "+faststart", out_path]
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True)
    return out_path
