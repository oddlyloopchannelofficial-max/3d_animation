"""Render entry point: preview frames, contact sheet, or the full video.

Full render pipes raw RGB frames straight into FFmpeg (H.264, yuv420p,
native 60 fps, 3000 frames, exactly 50 s, silent).
"""
import argparse
import os
import subprocess
import sys
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import animation
from captions import CaptionTrack
from annotations import AnnotationLayer
from engine import Renderer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def render_frame(renderer, captions, frame, ann_layer=None):
    items, particles, cam, target, fov, env, shadow_center, anns = animation.frame_state(frame)
    img = renderer.render(items, particles, cam, target, fov, env,
                          frame / animation.FPS, shadow_center=shadow_center)
    pil = Image.fromarray(img)
    if ann_layer is not None and anns:
        pil = ann_layer.apply(pil, anns, cam, target, fov)
    pil = captions.apply(pil, animation.remap(frame / animation.FPS))
    return pil


def preview(frames, width=540, height=960, sheet_name="scene_contact_sheet.png"):
    renderer = Renderer(width, height)
    captions = CaptionTrack(width, height)
    ann_layer = AnnotationLayer(width, height)
    out_dir = os.path.join(ROOT, "preview")
    os.makedirs(out_dir, exist_ok=True)
    images = []
    for f in frames:
        t0 = time.time()
        pil = render_frame(renderer, captions, f, ann_layer)
        path = os.path.join(out_dir, f"frame_{f:04d}.png")
        pil.save(path)
        images.append((f, pil))
        print(f"frame {f} ({f / 60:.2f}s) {time.time() - t0:.2f}s -> {path}")
    cols = 4
    rows = (len(images) + cols - 1) // cols
    tw, th = width // 2, height // 2
    sheet = Image.new("RGB", (cols * tw, rows * th), (16, 16, 20))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf", 22)
    except Exception:
        font = ImageFont.load_default()
    for i, (f, pil) in enumerate(images):
        x, y = (i % cols) * tw, (i // cols) * th
        sheet.paste(pil.resize((tw, th)), (x, y))
        draw.rectangle([x, y, x + 190, y + 34], fill=(0, 0, 0))
        draw.text((x + 8, y + 5), f"f{f}  {f / 60:.1f}s", fill=(255, 212, 0), font=font)
    sheet_path = os.path.join(out_dir, sheet_name)
    sheet.save(sheet_path)
    print("contact sheet:", sheet_path)


def full_render(out_path, width=1080, height=1920):
    renderer = Renderer(width, height)
    captions = CaptionTrack(width, height)
    ann_layer = AnnotationLayer(width, height)
    cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{width}x{height}", "-r", str(animation.FPS),
        "-i", "-",
        "-an",
        "-c:v", "libx264", "-preset", "medium",
        "-crf", "10", "-maxrate", "29M", "-bufsize", "58M",
        "-pix_fmt", "yuv420p", "-profile:v", "high",
        "-r", str(animation.FPS),
        "-movflags", "+faststart",
        out_path,
    ]
    print(" ".join(cmd))
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    t0 = time.time()
    try:
        for frame in range(animation.TOTAL_FRAMES):
            pil = render_frame(renderer, captions, frame, ann_layer)
            proc.stdin.write(np.asarray(pil, dtype=np.uint8).tobytes())
            if frame % 120 == 0 or frame == animation.TOTAL_FRAMES - 1:
                el = time.time() - t0
                print(f"frame {frame}/{animation.TOTAL_FRAMES} "
                      f"elapsed {el:.0f}s", flush=True)
    finally:
        proc.stdin.close()
    err = proc.stderr.read().decode(errors="replace")
    proc.wait()
    if proc.returncode != 0:
        print(err[-3000:])
        raise SystemExit(f"ffmpeg failed rc={proc.returncode}")
    print(f"done in {time.time() - t0:.0f}s -> {out_path}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", type=str, default="",
                    help="comma-separated frame numbers")
    ap.add_argument("--sheet", type=str, default="scene_contact_sheet.png")
    ap.add_argument("--full", type=str, default="", help="output mp4 path")
    args = ap.parse_args()
    if args.preview:
        preview([int(x) for x in args.preview.split(",") if x.strip()],
                sheet_name=args.sheet)
    elif args.full:
        full_render(args.full)
    else:
        ap.print_help()
