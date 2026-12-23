"""The life of the front of 2026, painted at large scale (5 x 5 m, 4096): life_a = worn bright, grease, heat; life_b = rust where water sat, soot, wet oil. Other years borrow it weakly, mirrored. py/bin/python"""
import numpy as np, cv2, math
src = open('parts/drum.py').read(); exec(src[src.index('# ------------------------------------------------------------------ numerals'):src.index('def _march')])
N = 4096; g = np.random.default_rng(2026); cv2.setNumThreads(4); m = N / 5
px = lambda x, z: (int(round((x / 5 + .5) * N * 16)), int(round((.5 - z / 5) * N * 16))); yy, xx = np.mgrid[0:N, 0:N].astype(np.float32); X = (xx + .5) / N * 5 - 2.5; Z = 2.5 - (yy + .5) / N * 5; R = np.hypot(X, Z); TH = np.arctan2(Z, X)
ss = lambda x, a, b: (lambda k: k * k * (3 - 2 * k))(np.clip((x - a) / (b - a), 0, 1)); blur = lambda a, s: cv2.GaussianBlur(a, (0, 0), s)
def fbm(seed, base=6, o=8, p=.6, sx=1):
    r = np.random.default_rng(seed); a = np.zeros((N, N), np.float32); k = 1.
    for i in range(o):
        n = base * 2 ** i
        if n > N: break
        a += k * cv2.resize(r.random((max(3, n // sx) + 3, n + 3)).astype(np.float32), (N, N), interpolation=cv2.INTER_CUBIC); k *= p
    a = (a - a.mean()) / a.std(); return np.clip(.5 + a * .18, 0, 1)
def line(im, p, w, v): cv2.polylines(im, [np.array([px(*q) for q in p], np.int32)], False, float(v), max(1, int(round(w * m))), cv2.LINE_AA, 4)
n1, n2, n3, vert = fbm(1, 3), fbm(2, 14), fbm(3, 90, 5, .75), fbm(4, 40, 6, .6, 9)
q = np.stack([(np.arange(512) + .5) / 512 * 5 - 2.5] * 2); gx, gz = np.meshgrid(q[0], -q[1]); D = np.full(gx.shape, 9., np.float32)
for i, ch in enumerate('2026'):
    S = np.array([(*p[j], *p[j + 1]) for p in _paths(ch) for j in range(len(p) - 1)]); D = np.minimum(D, _dist(np.stack([gx.ravel() - (i - 1.5) * PITCH, gz.ravel()], 1), S)[0].reshape(gx.shape) - HW)
D = cv2.resize(D.astype(np.float32), (N, N), interpolation=cv2.INTER_CUBIC); face = ss(D, -.012, .0)
# --- oil and grease: runs from the bolts, the seams and the feet of the numerals, a greasy lower half, a black pool in the bottom corner
run = np.zeros((N, N), np.float32); wet = run.copy(); srcs = []
for k in range(48): a = math.radians(7.5 * k + 3.75); srcs.append((1.93 * math.cos(a), 1.93 * math.sin(a) - .03, .85 if math.sin(a) > -.3 else .5, 1.))
for k in range(12):
    for j in (-6.6, 0, 6.6): a = math.radians(30 * k + j); srcs.append((2.29 * math.cos(a), 2.29 * math.sin(a) - .05, .8, .7))
    a = math.radians(15 + 30 * k); srcs += [(2.29 * math.cos(a) + g.normal(0, .06), 2.29 * math.sin(a) - .16, .9, .9) for _ in range(3)]
srcs += [(x, .985, .30, .7) for x in np.linspace(-1.5, 1.5, 70)] + [(-.6, 1.28, 1, 1.2), (.6, 1.28, 1, 1.2), (-.58, 1.28, 1, .6), (0, 1.30, 1, .8), (.02, -1.66, 1, .5)]
low = [(x, z) for x, z in zip(gx[(abs(D[::8, ::8] - .02) < .012)], gz[(abs(D[::8, ::8] - .02) < .012)]) if z < -.70]; g.shuffle(low); srcs += [(x, z - .01, 1, 1.) for x, z in low[:46]]
for x, z, pr, lk in srcs:
    if g.random() > pr: continue
    L = min(g.lognormal(-1.15, 1.0) * lk, z + 2.0 if z > 0 else 1.2); w = .0035 + .013 * g.random() ** 2.2; n = 70; wx = np.cumsum(g.normal(0, .0011, n)) * g.uniform(.3, 1.4); v = g.uniform(.45, 1.)
    for i in range(n - 1): u = i / n; line(run, [(x + wx[i], z - L * u), (x + wx[i + 1], z - L * (u + 1 / n))], w * (1.25 - .8 * u) * (1 + .25 * math.sin(i * .9 + x * 40)), v * (1 - .55 * u))
    cv2.circle(run, px(x + wx[-1], z - L), int(16 * w * m * .85), float(v), -1, cv2.LINE_AA, 4); line(wet, [(x + wx[0], z), (x + wx[n // 3], z - L / 3)], w * .7, v)
run = np.clip(run, 0, 1) * face; halo = blur(run, 14) * 1.5; runs = np.clip(np.maximum(blur(run, 1.2), .55 * halo) * (.55 + .8 * n3), 0, 1)
low = ss(Z + (n1 - .5) * 2.0 + (vert - .5) * 1.3, .30, -1.55) * ss(R, 2.07, 2.0); pool = ss(R + (n2 - .5) * .22, 1.62, 2.02) * ss(Z + (n1 - .5) * .7, -.55, -1.35) * (R < 2.06); ringlow = (R > 2.05) * ss(Z + (n1 - .5) * 1.6 + (vert - .5) * .8, -.4, -2.2)
seams = sum(np.exp(-np.maximum(s * (Z - z0), 0) / .004 - np.maximum(-s * (Z - z0), 0) / .16) for z0, s in ((.985, 1), (-.995, 1))) * (np.abs(X) < 1.6) * ss(vert * .6 + n2 * .5, .45, .72)
halo_d = np.exp(-np.clip(D, 0, 9) / .075) * ss(n2 * .6 + n1 * .5, .42, .72); under = np.exp(-np.clip(D, 0, 9) / .20) * ss(vert, .42, .66) * ss(Z, -.62, -.78)
gre = np.clip(.86 * low * (.50 + .9 * n2) + .95 * pool + .75 * ringlow + .85 * runs + .50 * seams + .55 * halo_d + .5 * under, 0, 1)
# --- worn bright: where the chuck, a sling and passing hands rub
bri = np.zeros((N, N), np.float32); ring = R > 2.055
for k in range(12):
    a = math.radians(15 + 30 * k); q = np.abs((TH - a + math.pi) % (2 * math.pi) - math.pi) * 2.29; bri += ring * np.exp(-(np.maximum(q - .16, 0) / .10) ** 2) * g.uniform(.35, 1.)
bri += ring * ss(R + (n2 - .5) * .06, 2.40, 2.47) * .8; arc = np.abs(X * .42 + Z - 1.02 + .10 * (X - .4) ** 2); bri += ss(arc + (n2 - .5) * .08, .13, .02) * ss(R, 2.0, 1.9) * ss(X, -1.5, -.5) * .75
for x, z, r in ((-1.18, -.03, .20), (1.62, -.10, .17), (.98, 1.18, .24), (-.30, -1.05, .16), (-.86, -1.33, .27)): q = np.hypot(X - x, (Z - z) * 1.2); bri += ss(q + (n2 - .5) * .45 + (n3 - .5) * .12, r, r * .1) * (.38 if z < -1 else .8)
bri += np.exp(-np.clip(D, 0, 9) / .022) * ss(n1, .45, .62) * .6
fine = np.zeros((N, N), np.float32)
for _ in range(1500): a = g.uniform(0, 6.283); r = 2.45 * math.sqrt(g.random()); x, z = r * math.cos(a), r * math.sin(a); b = g.normal(.45, .55); L = g.lognormal(-2.3, .8); line(fine, [(x, z), (x + L * math.cos(b), z + L * math.sin(b))], .001, g.uniform(.3, 1))
bri = np.clip(np.clip(bri, 0, 1) * (.35 + .55 * n3 + 1.3 * blur(fine, .8)), 0, 1) * (1 - .75 * runs) * face
# --- heat from the brake reached the right edge; rust only where water stood
hot = np.exp(-np.hypot(X - 2.55, Z - .95) / .62) * 1.35 + (n1 - .5) * .35 * np.exp(-np.hypot(X - 2.55, Z - .95) / 1.1); hot = np.clip(hot, 0, 1)
cor = np.exp(-np.abs(R - 2.015) / .045) * ss(Z + (n1 - .5) * .8, -.9, -1.6) + np.exp(-np.hypot(X, (Z + 1.67) * 1.) / .07) + .9 * np.exp(-np.hypot(X + .60, Z - 1.265) / .05) + .9 * np.exp(-np.hypot(X - .60, Z - 1.265) / .05)
for k in range(12): a = math.radians(15 + 30 * k); cor += .9 * np.exp(-np.hypot(X - 2.29 * math.cos(a), (Z - 2.29 * math.sin(a) + .15) * .8) / .045) * (g.random() < .7)
wr = np.zeros((N, N), np.float32)
for x, z, L in [(-.60, 1.25, .5), (.61, 1.25, .75), (-1.55, .97, .62), (1.36, .97, .4), (.35, -1.0, .5), (-1.30, -.99, .35)] + [(1.93 * math.cos(math.radians(7.5 * k + 3.75)), 1.93 * math.sin(math.radians(7.5 * k + 3.75)), g.uniform(.15, .6)) for k in g.choice(24, 7, False)]: line(wr, [(x + .006 * math.sin(9 * u), z - L * u) for u in np.linspace(0, 1, 20)], g.uniform(.004, .016), g.uniform(.5, 1))
rus = np.clip((cor + np.maximum(blur(wr, 3), 1.6 * blur(wr, 16)) * 1.1) * (.15 + 1.5 * ss(n2 * .5 + n3 * .3 + vert * .3, .40, .72)), 0, 1) * face
soot = np.clip(np.exp(-np.clip(D, 0, 9) / .10) * ss(Z + .45 * (n1 - .5), -.2, 1.0) * ss(n2 * .5 + vert * .6, .45, .75) * .8, 0, 1) * face
s = lambda n, *c: cv2.imwrite(f'assets/drum/{n}', (np.dstack(c[::-1]) * 255 + .5).clip(0, 255).astype(np.uint8)); s('life_a.png', bri, gre, hot); s('life_b.png', rus, soot, blur(wet, 1) * face)
cv2.imwrite('look/drum/life.jpg', cv2.resize((np.hstack([np.dstack([hot, gre, bri]), np.dstack([wet, soot, rus])]) * 255).clip(0, 255).astype(np.uint8), (2000, 1000), interpolation=cv2.INTER_AREA)); print('life painted')
