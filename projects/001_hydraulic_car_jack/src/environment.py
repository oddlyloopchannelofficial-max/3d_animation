"""Environments: professional garage (scenes 1, 2, 5, 6) and the clean
technical backdrop (scenes 3, 4).  One coherent environment per location,
reused across scenes (environment lock)."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__),
                                                "..", "..", "..")))
from shared.engine3d import geometry as G          # noqa: E402
import materials as MAT                            # noqa: E402
from models import part                            # noqa: E402


def garage():
    parts = []
    # tiled floor over a dark seam plane
    parts.append(part(G.box(16, 0.04, 13), MAT.FLOOR_SEAM, G.T(0, -0.045, 1.0),
                      layer=0, cast=False))
    tile = 0.95
    for ix in range(-8, 9):
        for iz in range(-5, 9):
            mat = MAT.FLOOR_A if (ix + iz) % 2 == 0 else MAT.FLOOR_B
            parts.append(part(G.box(tile - 0.025, 0.05, tile - 0.025,
                                    chamfer=0.008), mat,
                              G.T(ix * tile, -0.025, iz * tile - 0.4),
                              layer=0, cast=False))
    # back wall + wainscot band + panel seams
    parts.append(part(G.box(22, 5.2, 0.2), MAT.WALL, G.T(-1, 2.6, -4.75),
                      layer=0, cast=False))
    parts.append(part(G.box(22, 0.95, 0.06), MAT.WALL_BAND, G.T(-1, 0.475, -4.62),
                      layer=0, cast=False))
    for px in range(-8, 9, 2):
        parts.append(part(G.box(0.03, 3.4, 0.03), MAT.WALL_BAND,
                          G.T(px, 2.65, -4.63), layer=0, cast=False))
    # left side wall
    parts.append(part(G.box(0.2, 5.2, 14), MAT.WALL, G.T(-6.4, 2.6, 0.5),
                      layer=0, cast=False))
    parts.append(part(G.box(0.06, 0.95, 14), MAT.WALL_BAND, G.T(-6.27, 0.475, 0.5),
                      layer=0, cast=False))

    # segmented roller door (back-left)
    dx, dw, dh = -3.6, 3.3, 3.05
    parts.append(part(G.box(dw + 0.24, dh + 0.18, 0.10, chamfer=0.02),
                      MAT.STEEL_DARK, G.T(dx, dh / 2 + 0.04, -4.60),
                      layer=0, cast=False))
    for i in range(9):
        mat = MAT.ROLLER if i % 2 == 0 else MAT.ROLLER_DARK
        parts.append(part(G.box(dw, dh / 9 - 0.018, 0.07, chamfer=0.012), mat,
                          G.T(dx, 0.06 + dh / 18 + i * dh / 9, -4.545),
                          layer=0, cast=False))
    for i in range(4):  # small door windows
        parts.append(part(G.box(0.52, 0.20, 0.03, chamfer=0.01), MAT.GLASS,
                          G.T(dx - 1.05 + i * 0.70, 2.42, -4.50),
                          layer=0, cast=False))

    # bright window (back-right): the key-light source
    wx, wy, ww, wh = 3.35, 2.45, 2.5, 1.55
    parts.append(part(G.box(ww, wh, 0.05), MAT.WINDOW, G.T(wx, wy, -4.615),
                      layer=0, cast=False))
    for fx, fy, fw, fh in ((wx, wy + wh / 2 + 0.04, ww + 0.16, 0.09),
                           (wx, wy - wh / 2 - 0.04, ww + 0.16, 0.09),
                           (wx - ww / 2 - 0.04, wy, 0.09, wh),
                           (wx + ww / 2 + 0.04, wy, 0.09, wh)):
        parts.append(part(G.box(fw, fh, 0.09, chamfer=0.015), MAT.STEEL_DARK,
                          G.T(fx, fy, -4.60), layer=0, cast=False))
    parts.append(part(G.box(0.055, wh, 0.06), MAT.STEEL_DARK, G.T(wx, wy, -4.585),
                      layer=0, cast=False))
    parts.append(part(G.box(ww, 0.055, 0.06), MAT.STEEL_DARK, G.T(wx, wy, -4.585),
                      layer=0, cast=False))

    # ceiling beams + hanging light panels
    for bx in (-4.5, 0.0, 4.5):
        parts.append(part(G.box(0.22, 0.30, 11), MAT.BEAM, G.T(bx, 4.45, 0.6),
                          layer=0, cast=False))
    for lx in (-2.6, 1.8):
        parts.append(part(G.box(0.05, 0.55, 0.05), MAT.STEEL_DARK,
                          G.T(lx, 3.95, -3.6), layer=0, cast=False))
        parts.append(part(G.box(1.7, 0.07, 0.5, chamfer=0.02), MAT.STEEL_DARK,
                          G.T(lx, 3.66, -3.6), layer=0, cast=False))
        parts.append(part(G.box(1.58, 0.03, 0.40), MAT.LIGHT_PANEL,
                          G.T(lx, 3.615, -3.6), layer=0, cast=False))
    # left-wall stripe, clock and extinguisher so the wall is not empty
    parts.append(part(G.box(0.05, 0.28, 11), MAT.JACK_RED_DARK,
                      G.T(-6.26, 2.55, 0.6), layer=0, cast=False))
    parts.append(part(G.cylinder(0.30, 0.06, seg=28, axis="x"), MAT.RIM,
                      G.T(-6.24, 3.05, -1.6), layer=0, cast=False))
    parts.append(part(G.cylinder(0.26, 0.07, seg=28, axis="x"), MAT.WINDOW,
                      G.T(-6.23, 3.05, -1.6), layer=0, cast=False))
    parts.append(part(G.box(0.03, 0.20, 0.035), MAT.TRIM_DARK,
                      G.compose(G.T(-6.18, 3.10, -1.6), G.Rx(0.5)),
                      layer=0, cast=False))
    parts.append(part(G.box(0.03, 0.15, 0.035), MAT.TRIM_DARK,
                      G.compose(G.T(-6.18, 3.02, -1.53), G.Rx(-1.1)),
                      layer=0, cast=False))
    parts.append(part(G.cylinder(0.085, 0.46, seg=16, axis="y", bevel=0.03),
                      MAT.CABINET, G.T(-5.95, 0.25, -3.9)))
    parts.append(part(G.cylinder(0.03, 0.12, seg=10, axis="y"), MAT.STEEL_DARK,
                      G.T(-5.95, 0.53, -3.9)))

    # red tool cabinet with drawers (back-left, beside roller door)
    cx, cz = -0.95, -4.18
    parts.append(part(G.box(1.15, 1.12, 0.58, chamfer=0.03), MAT.CABINET,
                      G.T(cx, 0.63, cz)))
    for i in range(4):
        parts.append(part(G.box(1.0, 0.20, 0.025, chamfer=0.008),
                          MAT.JACK_RED_DARK, G.T(cx, 0.30 + i * 0.245, cz + 0.30)))
        parts.append(part(G.box(0.55, 0.03, 0.03, chamfer=0.008), MAT.CHROME,
                          G.T(cx, 0.30 + i * 0.245 + 0.06, cz + 0.325)))
    for sx in (-0.45, 0.45):
        for sz in (-0.20, 0.20):
            parts.append(part(G.cylinder(0.055, 0.04, seg=16, axis="z"),
                              MAT.TYRE, G.T(cx + sx, 0.055, cz + sz)))

    # shelving with boxes and bottles (back-right)
    sx0, sz0 = 5.35, -4.15
    for ux in (-0.85, 0.85):
        parts.append(part(G.box(0.07, 2.15, 0.55, chamfer=0.01), MAT.SHELF,
                          G.T(sx0 + ux, 1.075, sz0)))
    rng = np.random.default_rng(7)
    for level in range(4):
        sy = 0.28 + level * 0.56
        parts.append(part(G.box(1.8, 0.05, 0.58, chamfer=0.01), MAT.SHELF,
                          G.T(sx0, sy, sz0)))
        x = sx0 - 0.72
        while x < sx0 + 0.62:
            if rng.random() < 0.55:
                bw = float(rng.uniform(0.26, 0.42)); bh = float(rng.uniform(0.24, 0.40))
                parts.append(part(G.box(bw, bh, 0.42, chamfer=0.015),
                                  MAT.CARDBOARD if rng.random() < 0.6 else MAT.CARDBOARD2,
                                  G.T(x + bw / 2, sy + 0.025 + bh / 2, sz0)))
                x += bw + 0.06
            else:
                for _ in range(2):
                    parts.append(part(G.cylinder(0.055, 0.30, seg=14, axis="y",
                                                 bevel=0.015),
                                      MAT.BOTTLE_BLUE if rng.random() < 0.5 else MAT.BOTTLE_GREEN,
                                      G.T(x + 0.07, sy + 0.175, sz0 + float(rng.uniform(-0.1, 0.1)))))
                    x += 0.15
                x += 0.04

    # workbench under the window
    bx0, bz0 = 2.55, -4.22
    parts.append(part(G.box(1.9, 0.08, 0.7, chamfer=0.015), MAT.CARDBOARD2,
                      G.T(bx0, 0.92, bz0)))
    for lx in (-0.85, 0.85):
        for lz in (-0.28, 0.28):
            parts.append(part(G.box(0.07, 0.88, 0.07), MAT.STEEL_DARK,
                              G.T(bx0 + lx, 0.44, bz0 + lz)))
    parts.append(part(G.box(0.5, 0.22, 0.34, chamfer=0.02), MAT.CABINET,
                      G.T(bx0 - 0.55, 1.07, bz0)))
    parts.append(part(G.cylinder(0.09, 0.26, seg=16, axis="y", bevel=0.02),
                      MAT.BOTTLE_BLUE, G.T(bx0 + 0.45, 1.09, bz0)))
    parts.append(part(G.box(0.34, 0.12, 0.24, chamfer=0.015), MAT.SHELF,
                      G.T(bx0 + 0.05, 1.02, bz0 + 0.08)))

    # tyre stack (left mid-ground) + traffic cone (right foreground edge)
    for i in range(3):
        prof = [(0.20, -0.105), (0.30, -0.105), (0.335, -0.06), (0.34, 0.0),
                (0.335, 0.06), (0.30, 0.105), (0.20, 0.105)]
        parts.append(part(G.lathe(prof, seg=30, axis="y"), MAT.TYRE,
                          G.T(-5.35, 0.11 + i * 0.215, -2.35)))
    cone_prof = [(0.16, 0.0), (0.16, 0.025), (0.075, 0.05), (0.028, 0.42),
                 (0.0, 0.46)]
    parts.append(part(G.lathe(cone_prof, seg=24, axis="y"), MAT.CONE,
                      G.T(5.65, 0, -2.55)))
    parts.append(part(G.cylinder(0.058, 0.09, seg=24, axis="y", r2=0.047),
                      MAT.RIM, G.T(5.65, 0.24, -2.55)))
    return parts


def technical_backdrop():
    """Clean studio floor with a subtle grid for exploded/cross-section."""
    parts = []
    parts.append(part(G.box(20, 0.04, 24), MAT.TECH_FLOOR, G.T(0, -0.02, -3),
                      layer=0, cast=False))
    for i in range(-7, 8):
        parts.append(part(G.box(0.016, 0.006, 8.5), MAT.TECH_GRID,
                          G.T(i * 0.8, 0.004, -0.6), layer=0, cast=False))
        parts.append(part(G.box(11, 0.006, 0.016), MAT.TECH_GRID,
                          G.T(0, 0.004, i * 0.8 - 1.2), layer=0, cast=False))
    return parts
