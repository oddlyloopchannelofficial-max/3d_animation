#!/usr/bin/env python3
"""Project 001: How a Hydraulic Car Jack Lifts a Heavy Car (25 s, 750 f).

Usage:
    python3 src/main.py preview [frame ...]   # stills into qa/
    python3 src/main.py render                # full 750-frame MP4
    python3 src/main.py render-range A B      # re-render frames A..B only

Requires: numpy, Pillow, ffmpeg on PATH.  Blender is not used (it is not
installed in the production VM); rendering is done by the shared
code-based 3D engine in ../../shared/engine3d.
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render as R                                        # noqa: E402

PREVIEW_FRAMES = [30, 60, 90, 150, 200, 232, 270, 315, 335, 375,
                  420, 455, 490, 525, 575, 620, 660, 685, 720, 745]


def main(argv):
    cmd = argv[1] if len(argv) > 1 else "preview"
    if cmd == "preview":
        frames = [int(a) for a in argv[2:]] or PREVIEW_FRAMES
        out_dir = os.path.join(R.PROJECT_DIR, "qa", "preview")
        t0 = time.time()
        for f in frames:
            os.makedirs(out_dir, exist_ok=True)
            R.render_frame(f).save(os.path.join(out_dir, f"preview_{f:04d}.png"))
            print(f"preview frame {f} ({time.time() - t0:.1f}s)", flush=True)
    elif cmd == "render":
        frames_dir = os.environ.get("JACK_FRAMES_DIR", "/tmp/jack_frames")
        t0 = time.time()
        R.render_frames(range(R.OUT["frames"]), frames_dir, workers=4)
        print(f"rendered {R.OUT['frames']} frames in {time.time() - t0:.0f}s")
        out = os.path.join(R.PROJECT_DIR, R.OUT["file"])
        R.encode(frames_dir, out)
        print("wrote", out)
    elif cmd == "render-range":
        a, b = int(argv[2]), int(argv[3])
        frames_dir = os.environ.get("JACK_FRAMES_DIR", "/tmp/jack_frames")
        R.render_frames(range(a, b + 1), frames_dir, workers=4)
        print(f"re-rendered frames {a}..{b} into {frames_dir}")
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
