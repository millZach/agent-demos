"""can every year be read on a paused 1080p picture? nice -n 10 blender -b --factory-startup -t 2 -P lead/readable.py
For each year 1940 to 2026: the picture (60 a second, 24 to 31.9 s) in which its four digits are whole inside the frame and tallest, how tall they are in 1920x1080, and how far they smear during the exposure."""
import sys; sys.path[:0] = ['/root/work/lastminute/src', '/root/work/lastminute']
from stage import *
import timeline as tl, cam
W, H, HALF_W, HALF_H = 1920, 1080, (3 * .885 / 2 + .262 + .110), .75
def home(y): r, c = divmod(y - 1940, 10); x = (c - 5) * 6.5 + 6.25 if c >= 5 else (c - 4) * 6.5 - 6.25; return Vector((x, 41.0, -80 + 8 * r))
print('[read] 2026 hangs at', home(2026), 'and the crane parks at', tl.PARK)
S = {}; F0 = int(sys.argv[sys.argv.index("--") + 1]) if "--" in sys.argv else 1440
def st(t):
    if t not in S: p, q, h = cam.state(t); S[t] = (p.copy(), q.inverted(), 1 / math.tan(math.radians(h) / 2))
    return S[t]
def px(w, t):
    p, q, k = st(t); v = q @ (w - p)
    return None if v.z > -.1 else (W / 2 + v.x / -v.z * k * W / 2, H / 2 - v.y / -v.z * k * W / 2)
rows = []
for y in range(1940, 2027):
    c = home(y); best = None; n = 0
    for f in range(F0, 1914):
        t = f / 60; P = [px(c + Vector((sx * HALF_W, 0, sz * HALF_H)), t) for sx in (-1, 1) for sz in (-1, 1)]
        if None in P or not all(12 < x < W - 12 and 12 < q < H - 12 for x, q in P): continue
        a, b = px(c + Vector((0, 0, HALF_H)), t), px(c - Vector((0, 0, HALF_H)), t); h = math.dist(a, b); m0, m1 = px(c, t - 1 / 240), px(c, t + 1 / 240); s = math.dist(m0, m1); n += h >= 35 and s < h / 6
        if best is None or (h - 1.5 * s) > best[0]: best = (h - 1.5 * s, h, s, t)
    rows.append((y, best, n))
bad = [y for y, b, n in rows if b is None or b[1] < 35 or n < 6]
for i in range(0, 87, 10): print('[read]', '  '.join(f'{y}: {b[1]:.0f}px/{b[2]:.0f} {b[3]:.1f}s x{n}' if b else f'{y}: NEVER' for y, b, n in rows[i:i + 10]))
print('[read] years that fail (under 35 px, or fewer than 6 pictures in which they are tall and sharp enough):', bad or 'none')
