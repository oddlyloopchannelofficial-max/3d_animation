#!/usr/bin/env python3
"""Verify final MP4: duration, resolution, fps, counted frames, audio. Usage: verify.py file.mp4 [expected_seconds]"""
import json, subprocess, sys
path = sys.argv[1]; exp = float(sys.argv[2]) if len(sys.argv) > 2 else 60.0
out = subprocess.check_output(["ffprobe","-v","error","-count_frames","-show_entries",
  "stream=codec_name,width,height,avg_frame_rate,nb_read_frames,pix_fmt,sample_rate,channels",
  "-show_entries","format=duration,size,bit_rate","-of","json",path], text=True)
d = json.loads(out); v = [s for s in d["streams"] if s["codec_name"]=="h264"][0]
a = [s for s in d["streams"] if s["codec_name"]!="h264"]
dur = float(d["format"]["duration"]); frames = int(v["nb_read_frames"])
checks = {"duration": abs(dur-exp) < 0.05, "resolution": (v["width"],v["height"])==(1080,1920),
  "fps60": v["avg_frame_rate"]=="60/1", "frames": frames==int(exp*60),
  "yuv420p": v.get("pix_fmt")=="yuv420p", "audio": len(a)>0}
print(json.dumps({"file":path,"duration":dur,"frames_counted":frames,"size":int(d["format"]["size"]),
  "checks":checks,"PASS":all(checks.values())}, indent=2))
sys.exit(0 if all(checks.values()) else 1)
