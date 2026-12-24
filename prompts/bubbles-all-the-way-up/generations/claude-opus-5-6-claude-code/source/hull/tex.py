"""Draws what is on the glass: hull/tex/glass_in.png and glass_out.png (R veil of scratches, pits and dust, G grease of hands and a nose, B frost). py/bin/python hull/tex.py
Both cover .88 x .88 m, middle = middle of the window, 2048 pixels, x to the right and z up as seen from inside looking along +y, so x = x and up = z."""
import numpy as np, cv2, os, math
N, S = 2048, .88; os.makedirs("hull/tex", exist_ok=True); P = N / S
def px(x, z): return ((x / S + .5) * N, (.5 - z / S) * N)
def blur(a, s): return cv2.GaussianBlur(a, (0, 0), s)
def cloud(rng, sizes=(256, 96, 32, 12), w=(1, .7, .5, .35)):
    a = np.zeros((N, N), np.float32)
    for s, k in zip(sizes, w): q = rng.normal(0, 1, (N // s + 3, N // s + 3)).astype(np.float32); a += k * cv2.resize(q, (N, N), interpolation=cv2.INTER_CUBIC)
    a -= a.min(); return a / a.max()
yy, xx = np.mgrid[0:N, 0:N].astype(np.float32); X, Z = (xx / N - .5) * S, (.5 - yy / N) * S; RAD = np.hypot(X, Z)

def scratches(rng, n, long=.10, deep=.30):
    """hair-fine, slightly bent, broken lines; most of them hardly there, a few deep"""
    a = np.zeros((N, N), np.float32); hand = rng.uniform(0, math.pi, 5)
    for i in range(n):
        L = long * rng.exponential(.45) + .004; t = (hand[rng.integers(5)] + rng.normal(0, .16)) if rng.random() < .7 else rng.uniform(0, math.pi); bend = rng.normal(0, .5) / max(L, .02) * .02; x, z = rng.uniform(-.44, .44, 2); k = 12; s = np.linspace(0, L, k); an = t + bend * s / L; xs, zs = x + np.cumsum(np.cos(an)) * L / k, z + np.cumsum(np.sin(an)) * L / k; v = deep * rng.exponential(.22)
        layer = np.array([px(u, w) for u, w in zip(xs, zs)], np.float32)
        for j in range(k - 1):
            if rng.random() < .85: c = float(v * math.sin(math.pi * (j + .7) / k) * rng.uniform(.5, 1.)); cv2.line(a, tuple(np.round(layer[j] * 16).astype(int)), tuple(np.round(layer[j + 1] * 16).astype(int)), min(1., c), 1, cv2.LINE_AA, 4)
    return a

def pits(rng, n, big=.0011):
    a = np.zeros((N, N), np.float32)
    for i in range(n):
        x, y = rng.uniform(0, N, 2); r = max(.45, big * P * rng.exponential(.22)); v = float(min(1., .12 + .35 * rng.exponential(.5))); cv2.circle(a, (int(x * 16), int(y * 16)), int(r * 16), v, -1, cv2.LINE_AA, 4)
        if r > 1.7:
            for k in range(rng.integers(3, 8)): t = rng.uniform(0, 6.28); L = r * rng.uniform(1.2, 3.); cv2.line(a, (int(x * 16), int(y * 16)), (int((x + L * math.cos(t)) * 16), int((y + L * math.sin(t)) * 16)), v * .6, 1, cv2.LINE_AA, 4)
    return a

def finger(g, rng, x, z, turn, w=.0085, h=.0125, v=.8, drag=0.):
    """one print: ridges bent round a core, patchy, sometimes dragged"""
    m = int(.024 * P); cx, cy = px(x, z); cx, cy = int(cx), int(cy)
    if not (m < cx < N - m and m < cy < N - m): return
    v0, u0 = np.mgrid[-m:m, -m:m].astype(np.float32) / P; c, s = math.cos(turn), math.sin(turn); u, q = u0 * c + v0 * s, -u0 * s + v0 * c; d = np.sqrt((u / w) ** 2 + (q / h) ** 2); rr = np.hypot(u * 1.15, (q + .002) * .8) + .0006 * np.sin(q * 900 + rng.uniform(0, 6)); ridge = .5 + .5 * np.sin(rr * 2 * math.pi / .00095); body = np.clip((1.05 - d) * 5, 0, 1); patch = cloud_small(rng, 2 * m); a = v * body * (.35 + .65 * ridge) * np.clip(patch * 1.7 - .25, 0, 1)
    if drag: k = np.zeros((31, 31), np.float32); cv2.line(k, (15, 15), (int(15 + 14 * math.cos(turn + 1.4)), int(15 + 14 * math.sin(turn + 1.4))), 1., 1); a = np.maximum(a * .6, cv2.filter2D(a, -1, k / k.sum()) * .9)
    g[cy - m:cy + m, cx - m:cx + m] = np.maximum(g[cy - m:cy + m, cx - m:cx + m], a)
def cloud_small(rng, n): return np.clip(cv2.resize(rng.random((7, 7)).astype(np.float32), (n, n), interpolation=cv2.INTER_CUBIC), 0, 1)

def hand(g, rng, x, z, turn, k=1., v=.7):
    """four fingertips and part of a palm, k = size (a child .72)"""
    for i, (a, b) in enumerate(((-.036, .070), (-.013, .086), (.011, .083), (.033, .064))): u, w = a * k, b * k; c, s = math.cos(turn), math.sin(turn); finger(g, rng, x + u * c - w * s, z + u * s + w * c, -turn + (i - 1.5) * .12, .0085 * k, .0125 * k, v * rng.uniform(.5, 1.), rng.random() < .3)
    m = blur(np.clip(1.1 - np.hypot((X - x) / (.040 * k), (Z - z) / (.046 * k)), 0, 1), 6); g[:] = np.maximum(g, .32 * v * m * cloud(rng, (64, 24, 9, 5)))

def frost(rng, seeds, reach):
    """feathers: a stem grows from the rim inwards, bends, throws side branches at about 60 degrees, those throw smaller ones"""
    a = np.zeros((N, N), np.float32)
    def grow(x, z, t, L, w, depth):
        s = .0011; n = max(2, int(L / s)); bend = rng.normal(0, 7.)
        for i in range(n):
            f = i / n; t += (bend * s + rng.normal(0, .035)); x1, z1 = x + s * math.cos(t), z + s * math.sin(t); p, q = px(x, z), px(x1, z1); c = float(w * (1 - .75 * f)); cv2.line(a, (int(p[0] * 16), int(p[1] * 16)), (int(q[0] * 16), int(q[1] * 16)), max(float(a[min(N - 1, max(0, int(q[1]))), min(N - 1, max(0, int(q[0])))]), c), 1, cv2.LINE_AA, 4); x, z = x1, z1
            if depth and i % (2 if depth == 2 else 3) == 0:
                for sg in (-1, 1):
                    if rng.random() < .75: grow(x, z, t + sg * rng.normal(1.02, .10), L * (1 - f) * rng.uniform(.22, .42), w * .72, depth - 1)
    for i in range(seeds):
        b = rng.uniform(0, 2 * math.pi); k = .5 + .5 * math.sin(b * 2 + 1.1) * math.sin(b * 3 + .4); L = reach * (.25 + 1.1 * k * k) * rng.uniform(.5, 1.1); grow(.434 * math.cos(b), .434 * math.sin(b), b + math.pi + rng.normal(0, .5), L, .85, 2)
    return a

def save(name, veil, grease, ice): im = np.stack([veil, grease, ice], 2).clip(0, 1); cv2.imwrite(f"hull/tex/{name}.png", (im[:, :, ::-1] * 255 + .5).astype(np.uint8)); print(name, [round(float(q.mean()), 4) for q in (veil, grease, ice)])

rng = np.random.default_rng(11); c = cloud(rng); rim = np.clip((RAD - .30) / .13, 0, 1)
veil = scratches(rng, 900, .06, .30) + .40 * pits(rng, 900, .0006) + .018 * c ** 2 + .05 * rim ** 3 * c; g = .10 * np.clip(cloud(rng) * 1.8 - .8, 0, 1)
hand(g, rng, -.16, -.12, .25, .74, .75); hand(g, rng, .19, -.06, -.35, .72, .6); hand(g, rng, .05, .22, .1, 1.05, .35)
for i in range(46): t = rng.uniform(0, 6.28); r = .42 * math.sqrt(rng.random()); finger(g, rng, r * math.cos(t), r * math.sin(t), rng.uniform(-.8, .8), .0085 * rng.uniform(.7, 1.05), .0125 * rng.uniform(.7, 1.05), rng.uniform(.15, .6), rng.random() < .35)
nose = np.maximum(np.clip(1.1 - np.hypot((X - .02) / .0105, (Z + .03) / .0085), 0, 1), .55 * np.clip(1.1 - np.hypot((X - .021) / .021, (Z + .072) / .0075), 0, 1)); breath = np.clip(1. - np.hypot((X - .02) / .075, (Z + .075) / .055), 0, 1); g = np.maximum(g, np.clip(blur(nose, 3) * 1.4, 0, .9) * (.55 + .45 * cloud(rng, (40, 14, 6, 4)))); g = np.maximum(g, .22 * breath ** .7)
swipe = np.zeros((N, N), np.float32)
for k in range(26): d = .0035 * k + rng.normal(0, .0009); a0 = np.linspace(2.2, 3.5, 40); q = np.array([px(.05 + (.20 + d) * math.cos(t), .02 + (.17 + d) * math.sin(t)) for t in a0]); cv2.polylines(swipe, [np.round(q * 16).astype(int)], False, float(rng.uniform(.05, .30)), int(rng.integers(1, 5)), cv2.LINE_AA, 4)
g = np.maximum(g, .8 * blur(swipe, 1.6)); save("glass_in", veil, g, blur(frost(rng, 70, .055), .7) * .30 + .12 * rim ** 6)
rng = np.random.default_rng(12); c = cloud(rng); veil = scratches(rng, 420, .05, .30) + .62 * pits(rng, 3000, .0009) + .03 * c ** 2 + .10 * rim ** 3 * c; save("glass_out", veil, .25 * np.clip(cloud(rng) * 1.7 - .8, 0, 1), blur(frost(rng, 90, .035), .7) * .22 + .10 * rim ** 7)

# ---------------------------------------------------------------- hairlines that show only where they lie across the direction of a lamp behind the glass (rings of light round every lamp seen through old glass)
def hair(rng, n):
    """R how deep, G and B the direction as cosine and sine of twice the angle. Thousands of hair-fine lines from years of wiping"""
    i, c, q = np.zeros((N, N), np.float32), np.full((N, N), .5, np.float32), np.full((N, N), .5, np.float32)
    for k in range(n):
        L = min(.09, .004 + rng.exponential(.014)); t = rng.uniform(0, math.pi); x, z = rng.uniform(-.45, .45, 2); m = 4; s = np.linspace(0, 1, m + 1); a = t + rng.normal(0, .10) * s; xs, zs = x + np.cumsum(np.cos(a)) * L / m, z + np.cumsum(np.sin(a)) * L / m; v = float(min(1., .05 + rng.exponential(.12) + (rng.random() < .012) * .6)); p = [px(u, w) for u, w in zip(xs, zs)]
        for j in range(m):
            A, B = [tuple(int(round(h * 16)) for h in p[j + e]) for e in (0, 1)]; th = 2 * (a[j] + a[j + 1]) / 2; f = v * (.55 + .45 * math.sin(math.pi * (j + .5) / m)); cv2.line(c, A, B, .5 + .5 * math.cos(th), 5, cv2.LINE_8, 4); cv2.line(q, A, B, .5 + .5 * math.sin(th), 5, cv2.LINE_8, 4); cv2.line(i, A, B, f, 1, cv2.LINE_AA, 4)
    return i, c, q
i, c, q = hair(np.random.default_rng(13), 30000); cv2.imwrite("hull/tex/glass_hair.png", (np.stack([i, c, q], 2).clip(0, 1)[:, :, ::-1] * 255 + .5).astype(np.uint8)); print("glass_hair", round(float(i.mean()), 4))
