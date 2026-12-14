"""Camera choreography: exact-frame keyframe tracks per scene.

Movements are slow orbits / dollies / low tracking shots only -- no whip
pans, no handheld shake (style lock).
"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__),
                                                "..", "..", "..")))
from shared.engine3d.animation import track          # noqa: E402
from shared.engine3d.renderer import Camera          # noqa: E402

# (frame, position) and (frame, target) keys; fov in degrees
TRACKS = {
    1: {"pos": [(0, (5.7, 2.35, 6.5)), (60, (4.7, 1.75, 5.6)),
                (119, (3.55, 1.18, 4.75))],
        "tgt": [(0, (-0.1, 0.78, 0.0)), (119, (0.85, 0.45, 0.55))],
        "fov": 40},
    2: {"pos": [(120, (4.9, 2.05, 6.3)), (180, (4.15, 1.75, 5.9)),
                (239, (3.35, 1.45, 5.45))],
        "tgt": [(120, (0.3, 0.70, 0.4)), (239, (1.0, 0.52, 0.85))],
        "fov": 40},
    3: {"pos": [(240, (2.35, 1.55, 3.30)), (315, (3.05, 1.72, 2.62)),
                (389, (2.70, 1.60, 3.05))],
        "tgt": [(240, (-0.18, 0.82, 0.0)), (389, (-0.18, 0.82, 0.0))],
        "fov": 40},
    4: {"pos": [(390, (0.95, 1.62, 5.15)), (465, (0.50, 1.45, 4.80)),
                (539, (0.15, 1.35, 4.60))],
        "tgt": [(390, (-0.05, 0.98, 0.0)), (539, (-0.05, 1.02, 0.0))],
        "fov": 38},
    5: {"pos": [(540, (4.75, 0.92, 5.05)), (615, (3.85, 0.82, 4.70)),
                (689, (3.05, 0.78, 4.40))],
        "tgt": [(540, (0.95, 0.50, 0.80)), (689, (1.02, 0.56, 0.85))],
        "fov": 40},
    6: {"pos": [(690, (4.95, 1.98, 5.95)), (749, (4.45, 1.82, 5.45))],
        "tgt": [(690, (0.10, 0.72, 0.30)), (749, (0.10, 0.72, 0.30))],
        "fov": 40},
}


def camera_for(scene, frame):
    tr = TRACKS[scene]
    return Camera(track(frame, tr["pos"]), track(frame, tr["tgt"]), tr["fov"])
