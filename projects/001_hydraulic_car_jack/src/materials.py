"""Locked palette for project 001 (style/object/environment locks).

Colour meaning, fixed for the whole video:
- deep teal-blue  = the car (hero object)
- deep red        = the hydraulic jack / tool cabinet (solution)
- amber           = hydraulic fluid + small input force
- green           = multiplied output force
- neutral slate / warm gray = garage and technical backdrop
"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__),
                                                "..", "..", "..")))
from shared.engine3d.materials import Material, hexcol  # noqa: E402


def M(hex_color, spec=0.0, shininess=24.0, emissive=(0, 0, 0), alpha=1.0):
    return Material(hexcol(hex_color), spec=spec, shininess=shininess,
                    emissive=emissive, alpha=alpha)


# car
CAR_PAINT = M("#1d6f8e", spec=0.55, shininess=55)
CAR_PAINT_DARK = M("#175a74", spec=0.5, shininess=50)
GLASS = M("#141e28", spec=0.95, shininess=90, emissive=(0.015, 0.03, 0.045))
TYRE = M("#24262a", spec=0.16, shininess=16)
RIM = M("#c9ced6", spec=0.85, shininess=70)
BRAKE = M("#8f959d", spec=0.6, shininess=40)
TRIM_DARK = M("#22252a", spec=0.25, shininess=30)
CHROME = M("#dde3ea", spec=1.0, shininess=90)
HEADLIGHT = M("#dfe9f0", spec=0.65, shininess=55, emissive=(0.16, 0.20, 0.23))
TAILLIGHT = M("#a31621", spec=0.5, shininess=50, emissive=(0.22, 0.02, 0.02))
ARCH_DARK = M("#101214", spec=0.0)

# jack
JACK_RED = M("#b3232a", spec=0.38, shininess=42)
JACK_RED_DARK = M("#8f1c22", spec=0.35, shininess=40)
STEEL = M("#9aa1a9", spec=0.8, shininess=65)
STEEL_DARK = M("#4a4f55", spec=0.55, shininess=45)
SADDLE_PAD = M("#1b1c1e", spec=0.1, shininess=14)
GRIP = M("#24262a", spec=0.15, shininess=20)

# hydraulics (cross-section)
FLUID = M("#e8890c", spec=0.35, shininess=40, emissive=(0.20, 0.09, 0.0))
FLUID_BRIGHT = M("#f59e0b", spec=0.4, shininess=40, emissive=(0.30, 0.15, 0.0))
HOUSING = M("#37404a", spec=0.45, shininess=40)
CUT_EDGE = M("#d8dee6", spec=0.5, shininess=45)
SEAL = M("#1d1f22", spec=0.1)

# force indicators
FORCE_IN = M("#f59e0b", spec=0.2, emissive=(0.38, 0.20, 0.0))
FORCE_OUT = M("#22a35a", spec=0.2, emissive=(0.04, 0.30, 0.10))

# garage
FLOOR_A = M("#a9abad", spec=0.18, shininess=26)
FLOOR_B = M("#9fa2a6", spec=0.18, shininess=26)
FLOOR_SEAM = M("#6d7176")
WALL = M("#ded9cd", spec=0.05)
WALL_BAND = M("#8d979e", spec=0.08)
ROLLER = M("#aeb6bd", spec=0.35, shininess=35)
ROLLER_DARK = M("#98a1a9", spec=0.35, shininess=35)
WINDOW = M("#eaf4fb", emissive=(0.55, 0.62, 0.66))
CABINET = M("#a52a30", spec=0.35, shininess=40)
SHELF = M("#6b7280", spec=0.4, shininess=35)
CARDBOARD = M("#b08d5f", spec=0.02)
CARDBOARD2 = M("#9a7a52", spec=0.02)
BOTTLE_BLUE = M("#2e6da4", spec=0.5, shininess=50)
BOTTLE_GREEN = M("#2e8b6e", spec=0.5, shininess=50)
CONE = M("#e86a17", spec=0.2, emissive=(0.05, 0.01, 0.0))
LIGHT_PANEL = M("#f4f7fa", emissive=(0.65, 0.68, 0.70))
BEAM = M("#8b9299", spec=0.3, shininess=30)

# technical backdrop
TECH_FLOOR = M("#b6bec8", spec=0.12, shininess=22)
TECH_GRID = M("#9fabba")
GUIDE_LINE = M("#8fa3b8", spec=0.2, emissive=(0.03, 0.05, 0.07))
