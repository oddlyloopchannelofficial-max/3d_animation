"""Object-tracked technical annotations: animated golden arrows + name labels.

Animation supplies 3D anchor points; this module projects them through the
same camera used for the 3D render and draws a thin #FFD400 arrow (with an
animated draw-on effect and glowing endpoint) to a stable label pill.
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from geometry import mat_look_at, mat_perspective

FONT_PATH = "/usr/share/fonts/truetype/noto/NotoSans-ExtraBold.ttf"
YELLOW = (255, 212, 0)


def project(point, cam, target, fov, w, h):
    view = mat_look_at(np.asarray(cam, float), np.asarray(target, float))
    proj = mat_perspective(fov, w / h, 0.08, 220.0)
    clip = proj @ view @ np.append(np.asarray(point, float), 1.0)
    if clip[3] <= 1e-6:
        return None
    ndc = clip[:3] / clip[3]
    if abs(ndc[0]) > 1.15 or abs(ndc[1]) > 1.15:
        return None
    return ((ndc[0] * 0.5 + 0.5) * w, (0.5 - ndc[1] * 0.5) * h)


class AnnotationLayer:
    def __init__(self, frame_w, frame_h):
        self.w, self.h = frame_w, frame_h
        self.scale = frame_w / 1080.0
        self._font = ImageFont.truetype(FONT_PATH, max(12, int(41 * self.scale)))
        self._cache = {}

    def _label_sprite(self, text):
        if text in self._cache:
            return self._cache[text]
        probe = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
        tw = probe.textlength(text, font=self._font)
        pad_x, pad_y = int(26 * self.scale), int(15 * self.scale)
        w = int(tw + pad_x * 2 + 14 * self.scale)
        h = int(self._font.size * 1.18 + pad_y * 2)
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        r = int(18 * self.scale)
        d.rounded_rectangle([0, 0, w - 1, h - 1], radius=r, fill=(7, 12, 19, 196))
        d.rounded_rectangle([0, 0, w - 1, h - 1], radius=r,
                            outline=(255, 212, 0, 210), width=max(1, int(2.5 * self.scale)))
        bar_w = max(3, int(9 * self.scale))
        d.rounded_rectangle([int(12 * self.scale), int(13 * self.scale),
                             int(12 * self.scale) + bar_w, h - int(13 * self.scale)],
                            radius=bar_w // 2, fill=YELLOW + (255,))
        d.text((pad_x + 10 * self.scale, pad_y - 2 * self.scale), text,
               font=self._font, fill=(255, 255, 255, 255))
        self._cache[text] = img
        return img

    def apply(self, frame_img, annotations, cam, target, fov):
        """annotations: list of dicts {text, point, alpha, draw, side, dy}."""
        if not annotations:
            return frame_img
        out = frame_img.convert("RGBA")
        overlay = Image.new("RGBA", out.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay)
        s = self.scale
        for ann in annotations:
            alpha = max(0.0, min(1.0, ann.get("alpha", 1.0)))
            if alpha <= 0.01:
                continue
            anchor = project(ann["point"], cam, target, fov, self.w, self.h)
            if anchor is None:
                continue
            ax, ay = anchor
            sprite = self._label_sprite(ann["text"])
            side = ann.get("side", 1)
            gap = ann.get("gap", 150) * s
            lx = ax + side * gap - (sprite.width if side < 0 else 0)
            ly = ay + ann.get("dy", -120) * s - sprite.height / 2
            lx = max(14 * s, min(self.w - sprite.width - 14 * s, lx))
            ly = max(self.h * 0.055, min(self.h * 0.70 - sprite.height, ly))
            # arrow start: label edge nearest the anchor, vertically centred
            sx = lx + sprite.width if side < 0 else lx
            sy = ly + sprite.height / 2
            # elbow path: horizontal stub then diagonal to anchor
            stub = 46 * s * side
            mx, my = sx + stub, sy
            draw_u = max(0.0, min(1.0, ann.get("draw", 1.0)))
            ease = 1 - (1 - draw_u) ** 2
            pts = [(sx, sy), (mx, my), (ax, ay)]
            # walk the polyline by eased fraction
            segs = [math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1])
                    for i in range(2)]
            total = sum(segs) or 1.0
            want = total * ease
            drawn = [pts[0]]
            acc = 0.0
            for i in range(2):
                if acc + segs[i] <= want:
                    drawn.append(pts[i + 1]); acc += segs[i]
                else:
                    f = (want - acc) / segs[i] if segs[i] else 0
                    drawn.append((pts[i][0] + (pts[i + 1][0] - pts[i][0]) * f,
                                  pts[i][1] + (pts[i + 1][1] - pts[i][1]) * f))
                    break
            a255 = int(255 * alpha)
            lw = max(2, int(4.5 * s))
            if len(drawn) >= 2:
                d.line(drawn, fill=YELLOW + (a255,), width=lw, joint="curve")
            if ease > 0.97:
                # arrowhead at anchor pointing along final segment
                ang = math.atan2(ay - my, ax - mx)
                hl = 26 * s
                for da in (2.65, -2.65):
                    d.line([(ax, ay),
                            (ax + hl * math.cos(ang + da), ay + hl * math.sin(ang + da))],
                           fill=YELLOW + (a255,), width=lw)
                # glowing endpoint
                for r, ga in ((17 * s, 70), (10 * s, 130), (5.5 * s, 255)):
                    d.ellipse([ax - r, ay - r, ax + r, ay + r],
                              fill=YELLOW + (int(ga * alpha),))
            # label pill (fades in slightly after arrow starts)
            la = alpha * min(1.0, draw_u * 2.2)
            spr = sprite
            if la < 0.999:
                spr = sprite.copy()
                spr.putalpha(sprite.split()[3].point(lambda v: int(v * la)))
            overlay.alpha_composite(spr, (int(lx), int(ly)))
        out.alpha_composite(overlay)
        return out.convert("RGB")
