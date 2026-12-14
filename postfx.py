"""Photo finishing for a render: highlight glow, warm grade, gentle vignette, lens fringing, film grain.
Usage: python postfx.py in.png out.png"""
import sys, numpy as np
from PIL import Image, ImageFilter
src, dst = sys.argv[1], sys.argv[2]
im = Image.open(src).convert('RGB'); a = np.asarray(im).astype(np.float32) / 255
h, w, _ = a.shape
# glow from bright areas (bulbs, sun on floor)
lum = a.mean(2); hi = np.clip((lum - 0.72) / 0.28, 0, 1)[..., None] * a
r = max(4, w // 90)
g = np.asarray(Image.fromarray((hi * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))).astype(np.float32) / 255
g2 = np.asarray(Image.fromarray((hi * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r * 4))).astype(np.float32) / 255
a = a + g * 0.35 + g2 * 0.25 * np.array([1.0, 0.85, 0.7])
# warm, slightly lifted blacks (film-like)
a = a * np.array([1.02, 1.0, 0.95]) + np.array([0.012, 0.01, 0.008])
a = np.clip(a, 0, 1); a = a + 0.06 * (a - a ** 2) * (a - 0.5) * 4   # soft S-curve
# lens fringing at the edges
yy, xx = np.mgrid[0:h, 0:w]; cx, cy = (w - 1) / 2, (h - 1) / 2
d = np.sqrt(((xx - cx) / cx) ** 2 + ((yy - cy) / cy) ** 2)
s = 1 + 0.0018 * d
def shift(ch, k):
    xs = np.clip(cx + (xx - cx) * k, 0, w - 1).astype(int); ys = np.clip(cy + (yy - cy) * k, 0, h - 1).astype(int)
    return ch[ys, xs]
a[..., 0] = shift(a[..., 0], 1 / s); a[..., 2] = shift(a[..., 2], s)
# vignette
a *= (1 - 0.28 * np.clip(d - 0.35, 0, 1) ** 1.6)[..., None]
# grain
rng = np.random.default_rng(7); n = rng.normal(0, 0.018, (h, w, 1)) * (0.6 + 0.4 * (1 - a.mean(2, keepdims=True)))
a = np.clip(a + n, 0, 1)
Image.fromarray((a * 255 + .5).astype(np.uint8)).save(dst)
print('POST', dst)
