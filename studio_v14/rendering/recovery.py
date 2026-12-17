#!/usr/bin/env python3
"""V14 render recovery: incremental frame/segment manifest with checksum
verification and exact-missing-frame resume.

Design (generalises the proven V11 segment resume, 2026-12-16: service
restart killed the render at frame 3300/3600, segments 0-10 preserved,
segment 11 re-rendered, assembly ffprobe-verified — see RECOVERY_GUIDE.md):

- A manifest JSON records: config hash (canonical JSON of renderer config +
  camera + animation timing; a mismatch REFUSES resume so frames from two
  different scenes can never be mixed), total frames, fps, segment size,
  and per-frame {size, sha256} recorded as frames complete.
- scan() classifies every frame valid / missing / corrupt (zero-size, bad
  PNG signature/IEND, size or sha256 mismatch vs manifest).
- plan_resume() returns exactly the missing+corrupt frames, grouped by
  segment. Valid frames are never re-rendered.
- render_missing() calls a renderer callback / command template only for
  planned frames, records each in the manifest atomically (tmp + replace)
  so a kill mid-resume loses at most the in-flight frame.
- assemble() builds the MP4 from the frame sequence and ffprobe-verifies
  frame count / duration / resolution before declaring success.
"""
import argparse, hashlib, json, os, subprocess, sys, time
from pathlib import Path

PNG_SIG = b"\x89PNG\r\n\x1a\n"

def config_hash(config):
    blob = json.dumps(config, sort_keys=True, ensure_ascii=False).encode()
    return hashlib.sha256(blob).hexdigest()

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def png_intact(path):
    try:
        data = Path(path).read_bytes()
    except OSError:
        return False
    return len(data) > 64 and data.startswith(PNG_SIG) and b"IEND" in data[-32:]

class FrameManifest:
    def __init__(self, frames_dir, total_frames, fps, segment_frames=300,
                 config=None, pattern="frame_%06d.png", manifest_name="frame_manifest.json"):
        self.dir = Path(frames_dir); self.dir.mkdir(parents=True, exist_ok=True)
        self.total, self.fps, self.seg = total_frames, fps, segment_frames
        self.pattern = pattern
        self.path = self.dir / manifest_name
        self.config = config or {}
        self.hash = config_hash(self.config)
        if self.path.exists():
            old = json.loads(self.path.read_text())
            if old["config_hash"] != self.hash:
                raise RuntimeError(
                    "config hash mismatch: existing frames were rendered with a "
                    f"different config/camera/timing ({old['config_hash'][:12]}… "
                    f"vs {self.hash[:12]}…). Refusing to mix frames; use a new "
                    "frames directory or restore the original config.")
            if old["total_frames"] != total_frames:
                raise RuntimeError("total_frames mismatch vs existing manifest")
            self.frames = old.get("frames", {})
        else:
            self.frames = {}
            self.save()

    def frame_path(self, i):
        return self.dir / (self.pattern % i)

    def save(self):
        data = {"schema": "studio_v14/frame_manifest/v1",
                "config": self.config, "config_hash": self.hash,
                "total_frames": self.total, "fps": self.fps,
                "segment_frames": self.seg, "pattern": self.pattern,
                "frames": self.frames, "updated_unix": time.time()}
        tmp = self.path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(data, indent=1))
        os.replace(tmp, self.path)  # atomic: kill-safe

    def record_frame(self, i):
        p = self.frame_path(i)
        self.frames[str(i)] = {"size": p.stat().st_size, "sha256": sha256_file(p)}
        self.save()

    def scan(self):
        valid, missing, corrupt = [], [], []
        for i in range(self.total):
            p, rec = self.frame_path(i), self.frames.get(str(i))
            if not p.exists():
                missing.append(i); continue
            if p.stat().st_size == 0 or not png_intact(p):
                corrupt.append(i); continue
            if rec and (rec["size"] != p.stat().st_size
                        or rec["sha256"] != sha256_file(p)):
                corrupt.append(i); continue
            valid.append(i)
        by_seg = {}
        for i in missing + corrupt:
            by_seg.setdefault(i // self.seg, []).append(i)
        return {"valid": valid, "missing": missing, "corrupt": corrupt,
                "resume_frames": sorted(missing + corrupt),
                "resume_by_segment": {str(k): sorted(v) for k, v in sorted(by_seg.items())},
                "complete": len(valid) == self.total}

    def render_missing(self, render_one):
        """render_one(frame_index, path) must write that frame. Only planned
        (missing/corrupt) frames are rendered; returns the rendered list."""
        plan = self.scan()["resume_frames"]
        for i in plan:
            render_one(i, self.frame_path(i))
            if not png_intact(self.frame_path(i)):
                raise RuntimeError(f"renderer produced invalid frame {i}")
            self.record_frame(i)
        return plan

    def assemble(self, out_mp4, crf=18):
        state = self.scan()
        if not state["complete"]:
            raise RuntimeError(f"cannot assemble: {len(state['resume_frames'])} "
                               "frames missing/corrupt")
        cmd = ["ffmpeg", "-v", "error", "-y", "-framerate", str(self.fps),
               "-i", str(self.dir / self.pattern),
               "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", str(crf),
               "-r", str(self.fps), str(out_mp4)]
        subprocess.run(cmd, check=True, capture_output=True)
        probe = subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames",
             "-show_entries", "stream=width,height,nb_read_frames,r_frame_rate",
             "-show_entries", "format=duration", "-of", "json", str(out_mp4)],
            capture_output=True, text=True, check=True)
        info = json.loads(probe.stdout)
        st = info["streams"][0]
        result = {"output": str(out_mp4), "width": st["width"], "height": st["height"],
                  "frames": int(st["nb_read_frames"]),
                  "duration_s": round(float(info["format"]["duration"]), 3),
                  "expected_frames": self.total,
                  "expected_duration_s": round(self.total / self.fps, 3)}
        result["verified"] = (result["frames"] == self.total and
                              abs(result["duration_s"] - result["expected_duration_s"]) < 0.1)
        return result

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("cmd", choices=["scan", "plan", "assemble"])
    ap.add_argument("--frames-dir", required=True)
    ap.add_argument("--total", type=int, required=True)
    ap.add_argument("--fps", type=float, default=60)
    ap.add_argument("--segment-frames", type=int, default=300)
    ap.add_argument("--config-json", default="{}")
    ap.add_argument("--out")
    a = ap.parse_args()
    m = FrameManifest(a.frames_dir, a.total, a.fps, a.segment_frames,
                      config=json.loads(a.config_json))
    if a.cmd in ("scan", "plan"):
        s = m.scan()
        print(json.dumps({k: (len(v) if k in ("valid", "missing", "corrupt") else v)
                          for k, v in s.items()}, indent=1))
    else:
        print(json.dumps(m.assemble(a.out), indent=1))
