"""Hand painted decoration for the moderator lamp's vase, drawn in code. Writes tex/lmp_vase/{col,gilt}.png
x = once round the vase (0.36 m), y = height 0.232 m (top) to 0.035 m (bottom)."""
import numpy as np, math, os
from PIL import Image, ImageDraw, ImageFilter
R = np.random.RandomState(12); S = 2; W, H = 3600, 1970; PX = 10000   # px per metre
OUT = '/root/work/alice/tex/lmp_vase'; os.makedirs(OUT, exist_ok=True)
Yz = lambda z: (.232 - z) * PX
def fbm(w, h, cells, seed, oct=5):
    r = np.random.RandomState(seed); a = np.zeros((h, w)); amp = 1; tot = 0
    for o in range(oct):
        c = cells * 2 ** o; g = r.rand(max(2, int(c * h / w) + 2), c); g[:, -1] = g[:, 0]
        a += amp * np.asarray(Image.fromarray((g * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), float) / 255; tot += amp; amp *= .55
    return a / tot
ivory = np.array([196, 184, 156.]); ground = np.array([62, 80, 86.])
n = fbm(W, H, 9, 1)[..., None]; n2 = fbm(W, H, 60, 2)[..., None]
img = ivory * (.93 + .14 * n)
yy, xx = np.mgrid[0:H, 0:W].astype(float)
wob = (fbm(W, H, 14, 3) - .5) * 14
band = (yy + wob > Yz(.2015)) & (yy + wob < Yz(.1105))
def cart(x0, k=1.0):   # reserved panel, a soft cusped oval
    dx = (xx - x0 + W / 2) % W - W / 2; dy = yy - Yz(.156); a = np.arctan2(dy / 400, dx / 620); r = np.hypot(dx / 620, dy / 400)
    return r - k * (1 + .045 * np.cos(4 * a) + .02 * np.cos(8 * a)) + wob / 900
c = np.minimum(cart(W * .75), cart(W * .25))          # front (-Y) is at three quarters of the turn
m = (band & (c > 0)).astype(float); m = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.2)), float)[..., None] / 255
img = img * (1 - m) + (ground * (.72 + .55 * n * .6 + .28 * n2)) * m
base = Image.fromarray(img.clip(0, 255).astype(np.uint8)).resize((W * S, H * S)); D = ImageDraw.Draw(base, 'RGBA')
gilt = Image.new('L', (W * S, H * S), 0); GD = ImageDraw.Draw(gilt)
# gilt lines, hand held
def gline(z, w):
    pts = []; k = 0
    for i in range(0, W + 1, 20):
        a = i / W * math.tau; pts.append((i * S, (Yz(z) + 2.5 * math.sin(3 * a + z * 900) + 1.6 * math.sin(7 * a)) * S))
    GD.line(pts, fill=255, width=int(w * S))
for z, w in ((.2025, 13), (.2000, 5), (.1095, 13), (.1120, 5), (.0890, 7), (.2205, 9), (.0420, 12)): gline(z, w)
ci = np.asarray(Image.fromarray(((np.abs(c - .012) < .010) & band).astype(np.uint8) * 255).resize((W * S, H * S)))
ci2 = np.asarray(Image.fromarray(((np.abs(c - .050) < .004) & band).astype(np.uint8) * 255).resize((W * S, H * S)))
gilt = Image.fromarray(np.maximum(np.asarray(gilt), np.maximum(ci, ci2))); GD = ImageDraw.Draw(gilt)
def petal(x, y, L, w, a, col, dr=D, tip=.75):
    P = []
    for t in np.linspace(0, 1, 16): P.append((t * L, w * math.sin(math.pi * t ** tip) ** .8))
    for t in np.linspace(1, 0, 16): P.append((t * L, -w * math.sin(math.pi * t ** tip) ** .8))
    c_, s_ = math.cos(a), math.sin(a); j = 1 + R.uniform(-.05, .05)
    dr.polygon([((x + px * c_ - py * s_ * j) * S, (y + px * s_ + py * c_ * j) * S) for px, py in P], fill=col)
def leaf(x, y, L, a, k=0):
    g = [(66, 78, 48), (84, 92, 52), (54, 70, 54), (104, 98, 58)][R.randint(4)]
    petal(x, y, L, L * .24, a, g + (225,), tip=.8); petal(x, y, L * .92, L * .11, a + .09, tuple(int(q * 1.35) for q in g) + (150,), tip=.8)
    D.line([(x * S, y * S), ((x + L * .92 * math.cos(a)) * S, (y + L * .92 * math.sin(a)) * S)], fill=(38, 44, 30, 190), width=int(2.2 * S))
    for q in (.3, .5, .7):
        for sg in (-1, 1): D.line([((x + L * q * math.cos(a)) * S, (y + L * q * math.sin(a)) * S), ((x + L * (q + .16) * math.cos(a + sg * .16)) * S, (y + L * (q + .16) * math.sin(a + sg * .16)) * S)], fill=(40, 46, 32, 120), width=S)
def rose(x, y, r, col):
    for ring, (rr, n_, sh) in enumerate(((1.0, 7, .70), (.80, 6, .88), (.58, 5, 1.05), (.36, 4, .85), (.18, 3, .66))):
        o = R.uniform(0, 6)
        for i in range(n_):
            a = o + math.tau * i / n_ + R.uniform(-.15, .15); q = sh * R.uniform(.88, 1.12); cc = tuple(int(min(255, v * q)) for v in col)
            cx, cy = x + r * rr * .52 * math.cos(a), y + r * rr * .46 * math.sin(a); w = r * rr * .50
            D.ellipse([(cx - w) * S, (cy - w * .88) * S, (cx + w) * S, (cy + w * .88) * S], fill=cc + (215,))
            D.arc([(cx - w) * S, (cy - w * .88) * S, (cx + w) * S, (cy + w * .88) * S], math.degrees(a) - 70, math.degrees(a) + 70, fill=tuple(int(v * .62) for v in cc) + (170,), width=int(2.4 * S))
            D.arc([(cx - w * .8) * S, (cy - w * .7) * S, (cx + w * .8) * S, (cy + w * .7) * S], math.degrees(a) - 40, math.degrees(a) + 50, fill=tuple(min(255, int(v * 1.28)) for v in cc) + (150,), width=int(4 * S))
def small(x, y, r, col):
    o = R.uniform(0, 6)
    for i in range(5): petal(x, y, r, r * .42, o + i * math.tau / 5, tuple(int(v * R.uniform(.85, 1.1)) for v in col) + (230,), tip=1.1)
    D.ellipse([(x - r * .2) * S, (y - r * .2) * S, (x + r * .2) * S, (y + r * .2) * S], fill=(168, 128, 48, 255))
def stem(p, w=5):
    P = np.array(p, float); t = np.linspace(0, 1, 40)[:, None]; q = (1 - t) ** 2 * P[0] + 2 * t * (1 - t) * P[1] + t * t * P[2]
    D.line([tuple(v * S) for v in q], fill=(70, 72, 42, 235), width=int(w * S)); return q
def spray(x0, y0, k):
    for (ex, ey, bx, by) in ((-430, -120, -200, 60), (430, 90, 210, -80), (-330, 190, -170, 170), (330, -210, 130, -190), (-120, -270, -90, -120), (140, 260, 110, 130)):
        q = stem([(x0, y0), (x0 + bx * k, y0 + by * k), (x0 + ex * k, y0 + ey * k)])
        for i in (12, 18, 24, 30, 36):
            d = q[min(39, i + 1)] - q[i]; a = math.atan2(d[1], d[0]); leaf(q[i][0], q[i][1], R.uniform(60, 105) * k, a + R.choice([-1, 1]) * R.uniform(.5, 1.0))
        small(q[-1][0], q[-1][1], R.uniform(34, 48) * k, [(120, 124, 150), (188, 160, 96), (160, 92, 84)][R.randint(3)])
    for a in np.arange(0, 6.28, .55): leaf(x0 + 60 * k * math.cos(a), y0 + 60 * k * math.sin(a), R.uniform(110, 150) * k, a + R.uniform(-.2, .2))
    rose(x0 - 62 * k, y0 + 18 * k, 118 * k, (168, 92, 82)); rose(x0 + 92 * k, y0 - 40 * k, 92 * k, (196, 150, 120)); rose(x0 + 60 * k, y0 + 92 * k, 66 * k, (150, 76, 74))
for x0 in (W * .75, W * .25): spray(x0, Yz(.156), .94)
for i in range(9):   # little sprigs on the ivory foot and neck
    for z, k in ((.066, 1), (.2115, .55)):
        x = (i + .5 * (z > .1)) * W / 9 + R.uniform(-14, 14) + 60; y = Yz(z) + R.uniform(-8, 8)
        for a in (-2.4, -.8, .3, 2.7): leaf(x, y, 52 * k, a + R.uniform(-.2, .2))
        small(x, y, 34 * k, [(120, 124, 150), (160, 92, 84)][i % 2])
for i in range(26):  # gilt sprigs over the blue
    x = i / 26 * W; y = Yz(.156) + (170 if i % 2 else -170) + R.uniform(-20, 20)
    if c[int(y), int(x)] < .12: continue
    for a in np.arange(0, 6.28, math.tau / 6): petal(x, y, 26, 6, a + .3, 255, GD)
col = np.asarray(base.filter(ImageFilter.GaussianBlur(1.6)).resize((W, H), Image.LANCZOS), float)
col *= (.95 + .10 * fbm(W, H, 120, 5, 4))[..., None]     # brush and glaze unevenness
Image.fromarray(col.clip(0, 255).astype(np.uint8)).save(OUT + '/col.png'); gilt.filter(ImageFilter.GaussianBlur(1.5)).resize((W, H), Image.LANCZOS).save(OUT + '/gilt.png'); print('painted')
