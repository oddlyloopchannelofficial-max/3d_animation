"""Render individual asset-group previews for the Stage-2 quality gate."""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine import Renderer, Item, Environment
from materials import material_library
import models
from geometry import (plane, mat_translate as T, mat_rot_y as RY, mat_rot_z as RZ,
                      mat_scale as S)

MATS = material_library()
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "preview")


def items_from(parts, group, highlight_tags=(), highlight=0.0, clip=None):
    out = []
    for mesh, mat_key, local, tag in parts:
        out.append(Item(mesh, MATS[mat_key], group @ local,
                        highlight=highlight if tag in highlight_tags else 0.0,
                        clip=clip if tag == "shell" else None))
    return out


def studio_floor(size=30):
    return [Item(plane(size, size), MATS["concrete"], T(0, 0, 0), cast_shadow=False)]


def render_one(renderer, items, cam, target, fov=38, shadow_radius=8):
    env = Environment()
    env.fog_density = 0.004
    env.shadow_radius = shadow_radius
    return renderer.render(items, [], cam, target, fov, env, 0.0, shadow_center=target)


def main():
    os.makedirs(OUT, exist_ok=True)
    r = Renderer(720, 900)
    car = models.build_car()
    wheel = models.build_wheel_assembly()
    hcu = models.build_hcu()
    envm = models.build_environment()
    shots = []

    # 01 car three-quarter
    items = studio_floor()
    for group in ("body", "trim", "interior", "glass"):
        items += items_from(car[group], np.eye(4))
    for ax, sgn in ((models.FRONT_AXLE_X, 1), (models.FRONT_AXLE_X, -1),
                    (models.REAR_AXLE_X, 1), (models.REAR_AXLE_X, -1)):
        g = T(ax, models.WHEEL_Y, sgn * models.TRACK_Z) @ (RY(0) if sgn > 0 else RY(math.pi))
        items += items_from(wheel, g)
    shots.append(("01_car_34", render_one(r, items, (6.4, 2.4, 6.8), (0, 0.62, 0), 36, 7)))
    shots.append(("01_car_side", render_one(r, items, (0.2, 1.15, 10.5), (0, 0.66, 0), 34, 7)))
    shots.append(("01_car_front", render_one(r, items, (8.6, 1.7, 2.6), (0.4, 0.7, 0), 36, 7)))

    # 02 wheel assembly
    items = studio_floor(6)
    items += items_from(wheel, T(0, models.WHEEL_Y, 0) @ RY(0.5))
    shots.append(("02_wheel", render_one(r, items, (0.85, 0.62, 1.25), (0, 0.34, 0), 36, 1.2)))

    # 03 brake exploded
    items = studio_floor(6)
    for mesh, mat_key, local, tag in wheel:
        if tag == "spin_tire":
            g = T(0, models.WHEEL_Y, 0.42) @ RY(0.35)
        elif tag in ("caliper", "pad_in", "pad_out"):
            g = T(-0.16, models.WHEEL_Y, 0) @ RY(0.35)
        else:
            g = T(0, models.WHEEL_Y, 0) @ RY(0.35)
        items.append(Item(mesh, MATS[mat_key], g @ local,
                          highlight=0.9 if tag in ("caliper", "pad_in", "pad_out") else 0.0))
    shots.append(("03_brake_exploded", render_one(r, items, (0.95, 0.66, 1.35), (0, 0.34, 0.1), 36, 1.2)))

    # 04 sensor macro
    items = studio_floor(4)
    items += items_from(wheel, T(0, models.WHEEL_Y, 0) @ RY(0.9),
                        highlight_tags=("sensor",), highlight=0.95)
    shots.append(("04_sensor", render_one(r, items, (-0.75, 0.85, -0.55), (-0.05, 0.42, -0.05), 34, 1.0)))

    # 05 HCU + cross-section
    items = studio_floor(6)
    items += items_from(hcu, T(0, 0.42, 0) @ RY(-0.5))
    items += items_from(models.build_master_cylinder(), T(0.55, 0.62, -0.35) @ RY(-0.5))
    shots.append(("05_hcu", render_one(r, items, (0.85, 0.95, 1.15), (0.05, 0.45, 0), 36, 1.4)))
    items = studio_floor(6)
    clip = (0.0, 0.0, -1.0, 0.02)
    items += items_from(hcu, T(0, 0.42, 0) @ RY(-0.35), clip=clip)
    shots.append(("05_hcu_section", render_one(r, items, (0.7, 0.9, 1.25), (0, 0.42, 0), 36, 1.4)))

    # 06 environment
    items = []
    items.append(Item(envm["road"], MATS["road"], T(0, 0, 0), cast_shadow=False))
    items.append(Item(envm["grass"], MATS["grass"], T(0, -0.02, 26), cast_shadow=False))
    items.append(Item(envm["grass"], MATS["grass"], T(0, -0.02, -26), cast_shadow=False))
    for i, x in enumerate(range(-18, 24, 6)):
        trunk, canopy = envm["trees"][i % 4]
        for sgn, zz in ((1, 8.5), (-1, -9.5)):
            g = T(x + (i % 3), 0, zz + (i % 2) * 2.5) @ S(1.5)
            items.append(Item(trunk, MATS["trunk"], g))
            items.append(Item(canopy, MATS[["foliage", "foliage2", "foliage3"][i % 3]], g))
    items += items_from(envm["cone"], T(2.5, 0, 0.8))
    items += items_from(envm["lamp"], T(-4, 0, 4.6) @ RY(math.pi))
    shots.append(("06_environment", render_one(r, items, (9.5, 3.4, 5.2), (-2, 0.6, 0), 40, 18)))

    # contact sheet 3x3
    tw, th = 480, 600
    sheet = Image.new("RGB", (tw * 3, th * 3), (20, 20, 24))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf", 26)
    except Exception:
        font = ImageFont.load_default()
    for i, (name, img) in enumerate(shots):
        im = Image.fromarray(img).resize((tw, th))
        x, y = (i % 3) * tw, (i // 3) * th
        sheet.paste(im, (x, y))
        draw.rectangle([x, y, x + 330, y + 40], fill=(0, 0, 0))
        draw.text((x + 10, y + 6), name, fill=(255, 212, 0), font=font)
        Image.fromarray(img).save(os.path.join(OUT, f"asset_{name}.png"))
    sheet.save(os.path.join(OUT, "asset_contact_sheet.png"))
    print("wrote", len(shots), "asset previews")


if __name__ == "__main__":
    main()
