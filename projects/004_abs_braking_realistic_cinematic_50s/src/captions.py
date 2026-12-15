"""Professional animated educational captions (PIL overlay, post-3D)."""
import os
from PIL import Image, ImageDraw, ImageFont

FONT_PATH = "/usr/share/fonts/truetype/noto/NotoSans-ExtraBold.ttf"
YELLOW = (255, 212, 0, 255)
WHITE = (255, 255, 255, 255)

# (start, end, [(line, [keywords])], placement)
SEGMENTS = [
    (0.40, 4.90, [("WHY DO", []), ("WHEELS LOCK?", ["WHEELS LOCK?"])], "lower"),
    (5.60, 10.90, [("BRAKE PADS SQUEEZE", ["BRAKE PADS"]), ("THE ROTOR", ["ROTOR"])], "lower"),
    (11.60, 17.90, [("THE SENSOR MONITORS", ["SENSOR"]), ("WHEEL SPEED", ["WHEEL SPEED"])], "lower"),
    (18.60, 23.90, [("ABS DETECTS", ["ABS"]), ("IMPENDING LOCKUP", ["LOCKUP"])], "lower"),
    (24.15, 26.60, [("PRESSURE HOLD", ["HOLD"])], "lower"),
    (26.85, 30.25, [("PRESSURE REDUCTION", ["REDUCTION"])], "lower"),
    (30.50, 33.95, [("PRESSURE RESTORATION", ["RESTORATION"])], "lower"),
    (34.60, 37.90, [("ABS PREVENTS", ["ABS"]), ("SUSTAINED WHEEL LOCK", ["WHEEL LOCK"])], "lower"),
    (38.30, 41.90, [("STEERING CONTROL", ["STEERING CONTROL"]), ("IS MAINTAINED", [])], "lower"),
    (42.60, 47.60, [("WITHOUT ABS", ["ABS"])], "chip_top"),
    (42.60, 47.60, [("WITH ABS", ["ABS"])], "chip_bottom"),
    (47.80, 49.97, [("ABS HELPS YOU MAINTAIN", ["ABS"]), ("STEERING CONTROL", ["STEERING CONTROL"])], "lower"),
]


def _font(size):
    return ImageFont.truetype(FONT_PATH, size)


def _line_width(draw, line, keywords, font):
    total = 0
    for word in line.split(" "):
        total += draw.textlength(word + " ", font=font)
    return total - draw.textlength(" ", font=font)


def _draw_line(draw, x, y, line, keywords, font, align_center_width=None):
    words = line.split(" ")
    kw = set()
    for k in keywords:
        kw.update(k.split(" "))
    if align_center_width:
        x = x + (align_center_width - _line_width(draw, line, keywords, font)) / 2
    for word in words:
        color = YELLOW if word in kw else WHITE
        draw.text((x + 3, y + 4), word, font=font, fill=(0, 0, 0, 190))
        draw.text((x, y), word, font=font, fill=color)
        x += draw.textlength(word + " ", font=font)


def make_sprite(lines, placement, frame_w):
    scale = frame_w / 1080.0
    if placement.startswith("chip"):
        font = _font(int(46 * scale))
        pad_x, pad_y = int(30 * scale), int(16 * scale)
    else:
        # shrink font until the widest line fits 92% of frame width
        size = 68
        while size > 30:
            font = _font(int(size * scale))
            probe = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
            widest = max(_line_width(probe, ln, kw, font) for ln, kw in lines)
            if widest <= frame_w * 0.86:
                break
            size -= 4
        pad_x, pad_y = int(42 * scale), int(24 * scale)
    probe = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    line_h = int(font.size * 1.22)
    text_w = max(_line_width(probe, ln, kw, font) for ln, kw in lines)
    w = int(text_w + pad_x * 2)
    h = int(line_h * len(lines) + pad_y * 2)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    radius = int(26 * scale)
    draw.rounded_rectangle([0, 0, w - 1, h - 1], radius=radius,
                           fill=(8, 13, 20, 168))
    draw.rounded_rectangle([0, 0, w - 1, h - 1], radius=radius,
                           outline=(255, 255, 255, 46), width=max(1, int(2 * scale)))
    # golden accent bar
    bar_w = int(54 * scale)
    draw.rounded_rectangle([(w - bar_w) / 2, int(10 * scale),
                            (w + bar_w) / 2, int(16 * scale)],
                           radius=int(3 * scale), fill=YELLOW)
    y = pad_y + int(8 * scale)
    for ln, kw in lines:
        _draw_line(draw, pad_x, y, ln, kw, font, align_center_width=w - pad_x * 2)
        y += line_h
    return img


class CaptionTrack:
    def __init__(self, frame_w, frame_h):
        self.w, self.h = frame_w, frame_h
        self.sprites = [(s, e, make_sprite(lines, place, frame_w), place)
                        for s, e, lines, place in SEGMENTS]

    def _placement_xy(self, sprite, placement):
        sw, sh = sprite.size
        if placement == "lower":
            return (self.w - sw) // 2, int(self.h * 0.775) - sh // 2
        if placement == "chip_top":
            return int(self.w * 0.065), int(self.h * 0.285)
        if placement == "chip_bottom":
            return int(self.w * 0.065), int(self.h * 0.615)
        return (self.w - sw) // 2, int(self.h * 0.12)

    def apply(self, frame_img, t):
        """frame_img: PIL RGB. Returns composited RGB image."""
        out = None
        for start, end, sprite, placement in self.sprites:
            if not (start <= t < end):
                continue
            fade_in = min(1.0, (t - start) / 0.28)
            fade_out = min(1.0, (end - t) / 0.24)
            a = max(0.0, min(fade_in, fade_out))
            ease = 1 - (1 - fade_in) ** 3
            rise = int((1 - ease) * self.h * 0.016)
            scale = 0.96 + 0.04 * ease
            spr = sprite
            if scale < 0.999:
                spr = sprite.resize((max(1, int(sprite.width * scale)),
                                     max(1, int(sprite.height * scale))),
                                    Image.LANCZOS)
            if a < 0.999:
                alpha = spr.split()[3].point(lambda v: int(v * a))
                spr = spr.copy(); spr.putalpha(alpha)
            x, y = self._placement_xy(sprite, placement)
            x += (sprite.width - spr.width) // 2
            y += (sprite.height - spr.height) // 2 + rise
            if out is None:
                out = frame_img.convert("RGBA")
            out.alpha_composite(spr, (x, y))
        return out.convert("RGB") if out is not None else frame_img
