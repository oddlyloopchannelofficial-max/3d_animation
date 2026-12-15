"""Bloom post-process for validation 03 (Blender compositor unavailable headless).
Usage: python3 post_bloom.py in.png out.png
Thresholds bright yellow highlights, blurs, screen-composites."""
import sys
import numpy as np
from PIL import Image, ImageFilter

src, dst = sys.argv[1], sys.argv[2]
img = Image.open(src).convert("RGB")
a = np.asarray(img).astype(np.float32) / 255.0
# highlight mask: bright and yellow-dominant
lum = a.max(axis=2)
yellowish = (a[..., 0] > 0.55) & (a[..., 1] > 0.38) & (a[..., 2] < a[..., 1] * 0.75)
mask = np.clip((lum - 0.55) / 0.45, 0, 1) * yellowish
glow_src = (a * mask[..., None] * 255).astype(np.uint8)
glow = Image.fromarray(glow_src)
radius = max(6, img.width // 90)
glow = glow.filter(ImageFilter.GaussianBlur(radius))
glow = glow.filter(ImageFilter.GaussianBlur(radius * 2))
g = np.asarray(glow).astype(np.float32) / 255.0
out = 1.0 - (1.0 - a) * (1.0 - g * 0.85)  # screen blend
Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).save(dst)
print(f"bloom applied radius={radius} -> {dst}")
