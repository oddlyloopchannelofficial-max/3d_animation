#!/usr/bin/env python3
"""Technical verification of a finished video via ffprobe.
Usage: verify.py file.mp4 --duration 60 --width 1080 --height 1920 --fps 60
Exit 0 = all checks pass, 1 = failure (details printed as JSON)."""
import argparse, json, subprocess, sys

def probe(path):
    out = subprocess.check_output(["ffprobe","-v","error","-count_frames",
        "-show_entries","stream=codec_type,width,height,r_frame_rate,nb_read_frames",
        "-show_entries","format=duration,size","-of","json",path], text=True)
    return json.loads(out)

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("file")
    ap.add_argument("--duration", type=float); ap.add_argument("--width", type=int)
    ap.add_argument("--height", type=int); ap.add_argument("--fps", type=float)
    ap.add_argument("--tol", type=float, default=0.1)
    a = ap.parse_args(); p = probe(a.file)
    v = next(s for s in p["streams"] if s["codec_type"] == "video")
    num, den = v["r_frame_rate"].split("/"); fps = float(num)/float(den)
    result = {"duration": float(p["format"]["duration"]), "size_bytes": int(p["format"]["size"]),
              "width": v["width"], "height": v["height"], "fps": fps,
              "frames": int(v.get("nb_read_frames", 0)),
              "audio": any(s["codec_type"]=="audio" for s in p["streams"]), "checks": {}}
    c = result["checks"]
    if a.duration: c["duration"] = abs(result["duration"]-a.duration) <= a.tol
    if a.width: c["width"] = result["width"] == a.width
    if a.height: c["height"] = result["height"] == a.height
    if a.fps:
        c["fps"] = abs(fps-a.fps) < 0.01
        if a.duration: c["frames"] = abs(result["frames"] - a.duration*a.fps) <= a.fps*a.tol
    result["pass"] = all(c.values()) and result["audio"]
    print(json.dumps(result, indent=1)); sys.exit(0 if result["pass"] else 1)
