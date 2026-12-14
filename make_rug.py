"""Generate a worn Persian rug texture (original design) at knot resolution.

Built on a knot grid (each knot one flat colour, like a real hand-knotted rug), then
upscaled with per-knot jitter, abrash colour bands, fading and walked-on wear.
Usage: python make_rug.py out.png
"""
import sys, numpy as np
from PIL import Image

rng = np.random.default_rng(11)
KW, KH = 960, 660                      # knots along the length / across the width
x = (np.arange(KW) + .5) / KW * 2 - 1     # -1..1 along length
y = (np.arange(KH) + .5) / KH * 2 - 1
X, Y = np.meshgrid(x * (KW / KH), y)    # equal-sized knots, aspect kept
A = KW / KH

P = {  # vegetable-dye palette
    'red': (0.50, 0.10, 0.08), 'red2': (0.38, 0.07, 0.07), 'navy': (0.07, 0.09, 0.19), 'ivory': (0.80, 0.74, 0.60),
    'gold': (0.70, 0.50, 0.20), 'teal': (0.16, 0.29, 0.27), 'brown': (0.13, 0.08, 0.06), 'rose': (0.66, 0.36, 0.30),
    'sky': (0.16, 0.22, 0.3)}
img = np.zeros((KH, KW, 3));
def put(mask, c):
    img[mask] = P[c]

# ---------------------------------------------------------------- field: herati lattice on red
put(np.ones_like(X, bool), 'red')
cell = .16
u = (X / cell) % 1 - .5; v = (Y / cell) % 1 - .5
iu = np.floor(X / cell); iv = np.floor(Y / cell)
d_rhomb = np.abs(np.abs(u) + np.abs(v) - .5)
put(d_rhomb < .035, 'navy')                                            # lattice lines
r = np.hypot(u, v)
put(r < .13, 'ivory'); put(r < .08, 'navy'); put(r < .035, 'gold')       # rosettes
for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):                    # four leaves around each rosette
    lu = (u - sx * .27) ; lv = (v - sy * .27)
    a = (lu + lv * sx * sy) / np.sqrt(2); b = (lu - lv * sx * sy) / np.sqrt(2)
    leaf = (a / .2) ** 2 + (b / .06) ** 2 < 1
    put(leaf, 'teal' if (sx * sy) > 0 else 'gold')
    put(leaf & ((a / .2) ** 2 + (b / .02) ** 2 < 1), 'brown')
# small florets at lattice corners
cu = ((X / cell + .5) % 1) - .5; cv = ((Y / cell + .5) % 1) - .5
put(np.hypot(cu, cv) < .07, 'rose'); put(np.hypot(cu, cv) < .03, 'ivory')

# ---------------------------------------------------------------- central medallion + pendants
th = np.arctan2(Y, X); R = np.hypot(X * .82, Y)
def lobed(rad, k, amp): return R < rad * (1 + amp * np.cos(k * th))
put(lobed(.62, 16, .07), 'navy'); put(lobed(.57, 16, .07), 'ivory'); put(lobed(.53, 16, .07), 'navy')
put(lobed(.5, 16, .07), 'red2')
# petal ring inside
pet = (np.cos(12 * th) > .3) & (R > .26) & (R < .44)
put(pet, 'gold'); put(pet & (np.cos(12 * th) > .8) & (R > .3) & (R < .4), 'brown')
put(lobed(.25, 8, .12), 'navy'); put(lobed(.2, 8, .12), 'teal'); put(R < .12, 'ivory'); put(R < .07, 'red'); put(R < .03, 'navy')
dots = (np.abs(((th / (2 * np.pi) * 32) % 1) - .5) < .18) & (np.abs(R - .47) < .012)
put(dots, 'ivory')
for s in (-1, 1):   # pendants along the length
    px = X - s * .78
    pend = (np.abs(px) * 1.4 + np.abs(Y) * 2.2 < .22)
    put(pend, 'navy'); put(np.abs(px) * 1.4 + np.abs(Y) * 2.2 < .16, 'ivory'); put(np.abs(px) * 1.4 + np.abs(Y) * 2.2 < .08, 'gold')
    stem = (np.abs(Y) < .018) & (s * X > .6) & (s * X < .7)
    put(stem, 'navy')

# ---------------------------------------------------------------- corner spandrels
fx, fy = A - .34, 1 - .34
for sx in (-1, 1):
    for sy in (-1, 1):
        cx, cy = sx * fx, sy * fy
        rr = np.hypot((X - cx) * .9, Y - cy)
        inside = (sx * (X - cx) > -.45) & (sy * (Y - cy) > -.45)
        q = rr > .0
        put((rr > .0) & (np.hypot(X - sx * (A - .2), Y - sy * .86) < .42) & inside, 'navy')
        put((np.hypot(X - sx * (A - .2), Y - sy * .86) < .36) & inside, 'sky')
        put((np.hypot(X - sx * (A - .2), Y - sy * .86) < .3) & inside, 'navy')
        cu2 = ((X / .07) % 1) - .5; cv2 = ((Y / .07) % 1) - .5
        put((np.hypot(X - sx * (A - .2), Y - sy * .86) < .29) & (np.hypot(cu2, cv2) < .17), 'rose')

# ---------------------------------------------------------------- borders
dx = A - np.abs(X); dy = 1 - np.abs(Y); de = np.minimum(dx, dy)     # distance to edge
along = np.where(dx < dy, Y, X)                                        # coordinate running along the border
B0, B1, B2, B3 = .045, .075, .25, .28
put(de < B3, 'navy')
put((de > B0) & (de < B1), 'ivory')
put((de > B2) & (de < B3), 'ivory')
put(de < .03, 'brown')
# guard stripes: reciprocal dots
g = (np.abs(((along / .04) % 1) - .5) < .22)
put((de > .053) & (de < .067) & g, 'red')
put((de > B2 + .008) & (de < B3 - .008) & g, 'red')
# main border: meandering vine with rosettes
mid = (B1 + B2) / 2; amp = .045
phase = along / .2 * 2 * np.pi
vine = np.abs(de - (mid + amp * np.sin(phase))) < .012
put(vine & (de > B1) & (de < B2), 'gold')
k = np.round(along / .1) * .1
ros = np.hypot(along - k, de - (mid + amp * np.sin(k / .2 * 2 * np.pi) * -1)) < .045
put(ros & (de > B1) & (de < B2), 'red');
put(np.hypot(along - k, de - (mid - amp * np.sin(k / .2 * 2 * np.pi))) < .022, 'ivory')
leafb = (np.abs(((along / .1) % 1) - .25) < .08) & (np.abs(de - mid) < .03)
put(leafb & (de > B1) & (de < B2), 'teal')
put((np.abs(dx - dy) < .012) & (de < B3), 'gold')          # mitred corners

# ---------------------------------------------------------------- age: abrash, fading, wear
rows = rng.normal(0, 1, KW)
abr = np.convolve(rows, np.ones(25) / 25, mode='same') * 0.6
img *= (1 + .09 * abr[None, :, None])
lum = img.mean(-1, keepdims=True)
img = img * .88 + lum * .12                               # sun fading
def smooth_noise(sh, scale, seed):
    r_ = np.random.default_rng(seed); g_ = r_.normal(0, 1, (sh[0] // scale + 3, sh[1] // scale + 3))
    yy = np.linspace(0, g_.shape[0] - 3, sh[0]); xx = np.linspace(0, g_.shape[1] - 3, sh[1])
    y0 = yy.astype(int); x0 = xx.astype(int); fy_ = (yy - y0)[:, None]; fx_ = (xx - x0)[None, :]
    a = g_[y0][:, x0]; b = g_[y0][:, x0 + 1]; c = g_[y0 + 1][:, x0]; d = g_[y0 + 1][:, x0 + 1]
    fy_ = fy_ * fy_ * (3 - 2 * fy_); fx_ = fx_ * fx_ * (3 - 2 * fx_)
    return (a * (1 - fx_) + b * fx_) * (1 - fy_) + (c * (1 - fx_) + d * fx_) * fy_
wear = smooth_noise((KH, KW), 90, 3) * .7 + smooth_noise((KH, KW), 25, 4) * .3
path = np.exp(-((Y + .1 - .25 * X / A) / .55) ** 2)       # a walked lane across the rug
wm = np.clip((wear + .7 * path - .75) * 1.2, 0, 1)[..., None] * (rng.random((KH, KW, 1)) < .75)
warp = np.array((.62, .55, .44))
img = img * (1 - .28 * wm) + warp * (.28 * wm) * (.7 + .3 * rng.random((KH, KW, 1)))
img *= (1 + .06 * rng.normal(0, 1, (KH, KW, 1)))          # every knot a slightly different yarn

# ---------------------------------------------------------------- upscale with knot texture
S = 3
big = np.repeat(np.repeat(img, S, 0), S, 1)
kx = (np.arange(KW * S) % S) / (S - 1); ky = (np.arange(KH * S) % S) / (S - 1)
knot = 1 - .12 * ((kx[None, :] - .5) ** 2 + (ky[:, None] - .5) ** 2) * 2
big *= knot[..., None]
big *= (1 + .04 * np.random.default_rng(5).normal(0, 1, big.shape[:2]))[..., None]
srgb = np.clip(big, 0, 1) ** (1 / 2.2)
Image.fromarray((srgb * 255).astype(np.uint8)).save(sys.argv[1])
print('rug', big.shape)
