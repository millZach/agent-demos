"""py/bin/python look/tex.py : draws the masks for the floor and the plywood into look/tex/ (3 mm per pixel)"""
import cv2, numpy as np, os, glob
from PIL import Image, ImageDraw, ImageFont
os.makedirs('/work/crash/look/tex', exist_ok=True); r = np.random.default_rng(5); O = '/work/crash/look/tex/'
X0, X1, Y0, Y1, S = -1., 19., -6., 6., .003; W, H = int((X1 - X0) / S), int((Y1 - Y0) / S)
px = lambda x, y: (int(round((x - X0) / S)), int(round((Y1 - y) / S)))
def noise(h, w, cells, seed, octv=4):
    q = np.random.default_rng(seed); o = np.zeros((h, w), np.float32); a = 1; s = 0
    for k in range(octv): ch, cw = max(2, int(cells * h / w * 2 ** k)) + 1, max(2, int(cells * 2 ** k)) + 1; o += a * cv2.resize(q.random((ch, cw), np.float32), (w, h), interpolation=cv2.INTER_CUBIC); s += a; a *= .55
    return o / s
st = lambda a, b, v: (lambda k: k * k * (3 - 2 * k))(np.clip((v - a) / (b - a), 0, 1))
# ---- tire marks
tyre = np.zeros((H, W), np.float32); fine = noise(H, W, 900, 1, 2); long_ = cv2.resize(r.random((H // 3, 60), np.float32), (W, H), interpolation=cv2.INTER_LINEAR)
def mark(pts, w, a, tread=True):
    global tyre
    m = np.zeros((H, W), np.uint8); P = np.array([px(*p) for p in pts], np.int32); cv2.polylines(m, [P], False, 255, max(1, int(w / S)), cv2.LINE_AA)
    x0, y0 = np.maximum(P.min(0) - 90, 0); x1, y1 = np.maximum(P.max(0) + 90, 0); s = (slice(y0, y1), slice(x0, x1))
    if not m[s].size: return
    q = cv2.GaussianBlur(m[s], (0, 0), 1.6).astype(np.float32) / 255
    if tread: rows = np.arange(q.shape[0])[:, None] * S; q = q * (.55 + .45 * (np.sin(rows * 2 * np.pi / .034) > -.55))
    q *= a * (.35 + .9 * long_[s]) * (.45 + fine[s] * 1.1); tyre[s] = 1 - (1 - tyre[s]) * (1 - np.clip(q, 0, 1))
for i in range(10):                                                # the test cars of the last months: straight in, stopping short of the block
    dy = r.normal(0, .13); x0, x1 = r.uniform(.3, 2.4), r.uniform(2.5, 19); a = r.uniform(.05, .30); k = r.uniform(.70, .82); b = r.normal(0, .05)
    for s in (-1, 1): mark([(x, s * k + dy + b * np.exp(-x / 1.5) * 2) for x in np.linspace(x0, x1, 30)], r.uniform(.15, .21), a)
for i in range(9):                                                 # forklifts and trolleys
    cx, cy, R = r.uniform(0, 14), r.uniform(-9, 9), r.uniform(2.5, 7); a0 = r.uniform(0, 6.28); da = r.uniform(.4, 1.3)
    for o in (0, 1.05): mark([(cx + (R + o) * np.cos(a), cy + (R + o) * np.sin(a)) for a in np.linspace(a0, a0 + da, 40)], r.uniform(.10, .15), r.uniform(.06, .22), False)
for i in range(16): x, y = r.uniform(.2, 12), r.uniform(-4, 4); d = r.uniform(-1, 1); mark([(x, y), (x + r.uniform(.2, 1), y + d * .5)], .02, r.uniform(.2, .6), False)
# ---- stains, drips, cracks, joints, scratches
sta = np.zeros((H, W), np.uint8)
def blob(x, y, R, a, n=26):
    t = np.linspace(0, 2 * np.pi, n, endpoint=False); q = 1 + np.convolve(np.tile(r.normal(0, .22, n), 3), np.ones(4) / 4, 'same')[n:2 * n]; P = np.array([px(x + R * k * np.cos(b), y + R * k * np.sin(b)) for k, b in zip(q, t)], np.int32)
    m = np.zeros((H, W), np.uint8) if R > .12 else None
    if m is None: cv2.fillPoly(sta, [P], int(255 * a), cv2.LINE_AA)
    else: cv2.fillPoly(m, [P], int(255 * a), cv2.LINE_AA); x0, y0 = np.maximum(P.min(0) - 40, 0); x1, y1 = P.max(0) + 40; s = (slice(y0, y1), slice(x0, x1)); e = cv2.GaussianBlur(m[s], (0, 0), 5); rim = cv2.absdiff(m[s], cv2.erode(m[s], np.ones((9, 9)))); sta[s] = np.maximum(sta[s], (e * .5).astype(np.uint8) + (rim * .45).astype(np.uint8))
for i in range(26): blob(r.exponential(1.8) + .1, r.normal(0, 1.1), r.exponential(.07) + .03, r.uniform(.12, .5))
for i in range(900): blob(r.exponential(2.6) + .02, r.normal(0, 1.8), r.exponential(.006) + .003, r.uniform(.3, .9), 9)
for x in (3.2, 7.2, 11.2, 15.2): cv2.line(sta, px(x, -6), px(x, 6), 235, 2)
for y in (-3.1, 3.1): cv2.line(sta, px(-1, y), px(19, y), 235, 2)
for i in range(9):
    x, y, a = r.uniform(.2, 14), r.uniform(-4.5, 4.5), r.uniform(0, 6.28); P = []
    for k in range(int(r.uniform(20, 90))): P.append(px(x, y)); a += r.normal(0, .28); x += .02 * np.cos(a); y += .02 * np.sin(a)
    cv2.polylines(sta, [np.array(P, np.int32)], False, 170, 1, cv2.LINE_AA)
wear = np.zeros((H, W), np.uint8)
for i in range(420): x, y, a, l = r.exponential(3) + .02, r.normal(0, 1.7), r.normal(0, .5), r.exponential(.18); cv2.line(wear, px(x, y), px(x + l * np.cos(a), y + l * np.sin(a)), int(r.uniform(60, 230)), int(r.choice([1, 1, 1, 2])), cv2.LINE_AA)
for i in range(1500): x, y = r.exponential(2.2) + .01, r.normal(0, 1.5); cv2.circle(wear, px(x, y), int(r.exponential(1.3) + 1), int(r.uniform(90, 255)), -1, cv2.LINE_AA)
# ---- painted scale with numbers (dark) and lane lines (yellow)
f = (glob.glob('/usr/share/fonts/**/DejaVuSans-Bold.ttf', recursive=True) + glob.glob('/opt/**/DejaVuSans-Bold.ttf', recursive=True) + [None])[0]; print('font', f); font = ImageFont.truetype(f, int(.27 / S)) if f else ImageFont.load_default(int(.27 / S))
im = Image.new('L', (W, H), 0); d = ImageDraw.Draw(im)
rect = lambda x0, x1, y0, y1: d.rectangle([px(x0, y1), px(x1, y0)], fill=255)
for s in (-1, 1):
    y = s * 1.50; rect(0.02, 18.9, y - .025, y + .025)
    for i in range(1, 190): x = i * .1; l = .30 if i % 10 == 0 else .17 if i % 5 == 0 else .09; rect(x - .009, x + .009, y - l if s < 0 else y, y if s < 0 else y + l)
    for i in range(1, 19): d.text(px(i + .05, (y - .34) if s < 0 else (y + .34)), str(i), font=font, fill=255, anchor='lm')
num = np.array(im); yl = np.zeros((H, W), np.uint8)
for y in (-2.45, 2.45): cv2.rectangle(yl, px(-1, y + .05), px(19, y - .05), 255, -1)
for i in range(-10, 11): cv2.fillPoly(yl, [np.array([px(.10, i * .24), px(.10, i * .24 + .12), px(.40, i * .24 + .30), px(.40, i * .24 + .18)], np.int32)], 255, cv2.LINE_AA)
img = np.dstack([wear.astype(np.float32), sta.astype(np.float32), np.clip(tyre, 0, 1) * 255]); cv2.imwrite(O + 'floor_a.png', img.clip(0, 255).astype(np.uint8))      # R tire, G stain, B wear
cv2.imwrite(O + 'floor_b.png', np.dstack([np.zeros_like(yl), yl, num]))                                                                                          # R dark paint, G yellow paint
# ---- plywood face 4.0 x 2.2 m, 2 mm: R dark scuffs, G seams and screws, B gouges to bare wood
S = .002; X0, X1, Y0, Y1 = -2., 2., 0., 2.2; W, H = 2000, 1100; sc = np.zeros((H, W), np.float32); se = np.zeros((H, W), np.uint8); go = np.zeros((H, W), np.uint8); fine = noise(H, W, 500, 3, 2)
for x in (-.78, .44): cv2.line(se, px(x, 0), px(x, 2.2), 255, 2)
soft = noise(H, W, 26, 8, 4); soft = st(.35, .65, soft); cv2.line(se, px(-2, 1.62), px(-.78, 1.62), 255, 2); cv2.line(se, px(.44, .52), px(2, .52), 255, 2)
for x in (-1.96, -1.38, -.81, -.75, -.17, .41, .47, 1.2, 1.96):
    for y in np.arange(.06, 2.2, .30): cv2.circle(se, px(x + r.normal(0, .004), y + r.normal(0, .008)), 3, 255, -1, cv2.LINE_AA)
for i in range(330):
    x, y = r.normal(0, .62), abs(r.normal(.55, .33)); a = r.normal(0, .5) + (np.pi / 2 if r.random() < .3 else 0); l = r.exponential(.16) + .02; w = int(r.exponential(9) + 1); m = np.zeros((H, W), np.uint8); cv2.line(m, px(x, y), px(x + l * np.cos(a), y + l * np.sin(a)), 255, w, cv2.LINE_AA); q = cv2.GaussianBlur(m, (0, 0), 1.5 + w * .5).astype(np.float32) / 255 * r.uniform(.05, .6) * (.1 + 1.4 * fine) * (.3 + .9 * soft); sc = 1 - (1 - sc) * (1 - np.clip(q, 0, 1))
for i in range(7): x, y = r.normal(0, .5), r.uniform(.3, .9); m = np.zeros((H, W), np.uint8); cv2.ellipse(m, px(x, y), (int(r.uniform(40, 170)), int(r.uniform(14, 60))), r.uniform(-20, 20), 0, 360, 255, -1); sc = 1 - (1 - sc) * (1 - np.clip(cv2.GaussianBlur(m, (0, 0), 14).astype(np.float32) / 255 * .5 * st(.35, .7, fine), 0, 1))
def sliver(x, y, a, l, w, v):
    """torn strip of paint: pointed ends, ragged sides, mostly along the grain"""
    k = np.linspace(0, 1, 9); h = w * np.sin(np.pi * k) ** .7; u = np.array([np.cos(a), np.sin(a)]); n = np.array([-u[1], u[0]]); c = np.array([x, y]) + np.outer(k * l, u) + np.outer(np.cumsum(r.normal(0, w * .25, 9)), n); up = c + n * (h * r.uniform(.3, 1.2, 9))[:, None]; dn = c - n * (h * r.uniform(.3, 1.2, 9))[:, None]
    cv2.fillPoly(go, [np.array([px(*q) for q in np.concatenate([up, dn[::-1]])], np.int32)], int(v), cv2.LINE_AA)
for i in range(330): sliver(r.normal(0, .70), abs(r.normal(.62, .34)), r.normal(np.pi / 2, .22), r.exponential(.055) + .01, r.exponential(.0030) + .0012, r.uniform(150, 255))
for i in range(60): sliver(r.normal(0, .8), abs(r.normal(.62, .36)), r.normal(0, .5), r.exponential(.09) + .02, .0012, r.uniform(120, 230))
cv2.imwrite(O + 'ply.png', np.dstack([go, se, (sc * 255).clip(0, 255).astype(np.uint8)])); print('tex done')
