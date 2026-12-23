"""The movie inside the block. 128 petals are a flower, then the feathers of a bird, then the threads and lids of an eye, all around one dark circle that never leaves the middle.
table() gives every petal at 240 moments a second; movie.cu paints any slice of it. It begins at T0, before the film: that is what the far away block in the window shows."""
import numpy as np
from scipy.optimize import linear_sum_assignment
DUR = 24.; LATE = 6.; T0 = -6.5; RATE = 240; HB = 8 / 9; NF = 28; NG = 16; PI = np.pi; D = PI / 180
# LATE: the first version showed the bird for two more beats of its wings. Everything after the flight comes this much earlier now; its moments below are still those of the first version, read with t + LATE
# fields: 0 x 1 y 2 angle 3 length 4 half width 5 where it is widest 6 roundness 7 bend 8-10 colour at the base 11-13 colour at the tip 14 gold rim 15 dark line around 16 gold rib 17 barbs 18 eye spot 19 order 20 there or not 21 kind: 0 petal 1 disc 2 upright bar 3 window with the picture of the block 4 disc with gold dust 22-23 for the painter 24-26 colour of the very tip 27 where the tip begins
def rgb(h): c = np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]); return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
IV, CR, BL, CO, VE, MA, TE, AQ, DT, INK, HO, SA = map(rgb, ('f4e9d2', 'f7dcb4', 'f3bfa0', 'ea6a4a', 'd2301f', '6d1420', '0e7f86', '6cc4b8', '0a4650', '0a1a20', 'eda63a', 'f6c86a'))
def ease(x): x = np.clip(x, 0, 1); return x * x * x * (x * (x * 6 - 15) + 10)
def mix(a, b, m): return a * (1 - m) + b * m
def glide(x, r=.32): x = np.clip(x, 0, 1); v = 1 / (1 - r); return np.where(x < r, v * x * x / (2 * r), np.where(x > 1 - r, 1 - v * (1 - x) ** 2 / (2 * r), v * (x - r / 2)))      # steady in the middle, soft at both ends
def blank(M, n): a = np.zeros((M, n, NF)); a[..., 5] = .6; a[..., 6] = .6; a[..., 14] = .0032; a[..., 15] = .0030; a[..., 20] = 1; a[..., 27] = 1.2; return a
NR, NP = 8, 16; N = NR * NP; ring = np.repeat(np.arange(NR), NP); jj = np.tile(np.arange(NP), NR)      # ring 0 is the innermost
LEN = np.array([.110, .165, .225, .295, .375, .465, .565, .680]); FC = [(VE, SA, IV, 1.2), (HO, IV, CO, .80), (MA, VE, SA, .84), (DT, AQ, IV, .86), (CO, IV, VE, .86), (DT, TE, HO, .88), (CO, IV, MA, .90), (MA, VE, SA, .90)]

def slow(t): return np.where(t > .3, t, -.116 + .04 * (t + .5) + .6 * np.clip(t + .5, 0, .8) ** 2)      # before the film begins the flower hardly grows
def flower(t):
    M = len(t); a = blank(M, N); T = slow(t)[:, None]; r = ring[None]; born = .15 + (NR - 1 - r) * .92 - 1.9 * (r == NR - 1) - 1.6 * (r == NR - 2) - .9 * (r == NR - 3); age = T - born
    g = ease(age / 4.4) ** .8; br = 1 + .035 * np.sin(2 * PI * t[:, None] / 3 - r * .8); L = LEN[r] * g * br
    spin = np.where(r % 2, 1, -1) * 22.5 * D * 2 * (1 - ease((T - 1.) / 9.5)); th = (jj[None] + .5 * (r % 2)) * 22.5 * D + PI / 2 + spin; b = .030 + .05 * L
    a[..., 0] = b * np.cos(th); a[..., 1] = b * np.sin(th); a[..., 2] = th; a[..., 3] = L; a[..., 4] = np.maximum(.150 * L + .004, 0) * (1.12 - .2 * (1 - g)); a[..., 5] = .66; a[..., 6] = .62; a[..., 7] = .10 * np.where(r % 2, 1, -1) * (1 - ease((T - 5) / 5)) * L / .4
    c0 = np.array([c[0] for c in FC])[ring]; c1 = np.array([c[1] for c in FC])[ring]; a[..., 8:11] = c0; a[..., 11:14] = c1; a[..., 24:27] = np.array([c[2] for c in FC])[ring]; a[..., 27] = np.array([c[3] for c in FC])[ring]; a[..., 16] = .0014 * ease((L - .08) / .06); a[..., 17] = .35; a[..., 19] = 100 - r * 10 + (jj % 2) * .5; a[..., 20] = ease(age / .35); return a

FEATHERS = [('p', 9), ('s', 8), ('c1', 9), ('c2', 8), ('c3', 7), ('t', 8), ('b', 12), ('k', 3)]; SIDE = [(g, i, n) for g, n in FEATHERS for i in range(n)]      # 64 a side
def flap(t): p = 2 * PI * (t - 11.625) / 3.; return p + .40 * (1 - np.cos(p)) + PI / 2      # one wing beat a bar, wings highest on the first beat, down a little faster than up
def side(t):
    M = len(t); a = blank(M, 64); f = flap(t); amp = .35 + .65 * ease((t - 10.4) / 2.) - .62 * ease((t + LATE - 19.2) / 1.6); lift = 13 + 14 * ease((t + LATE - 19) / 2.)
    e1 = (lift + 33 * amp * np.sin(f)) * D; e2 = (lift - 4 + 40 * amp * np.sin(f - .32)) * D; e3 = (lift - 6 + 46 * amp * np.sin(f - .62)) * D; spr = 1 + .16 * amp * np.cos(f)
    Sx, Sy = .046, .050 + .012 * amp * np.sin(f + PI); Ex, Ey = Sx + .165 * np.cos(e1), Sy + .165 * np.sin(e1); Wx, Wy = Ex + .165 * np.cos(e2), Ey + .165 * np.sin(e2)
    def arm(u): k = np.clip(u * 2, 0, 1), np.clip(u * 2 - 1, 0, 1); return mix(mix(Sx, Ex, k[0]), Wx, k[1]) if u > .5 else mix(Sx, Ex, k[0]), mix(mix(Sy, Ey, k[0]), Wy, k[1]) if u > .5 else mix(Sy, Ey, k[0])
    down = -86 * D
    for q, (g, i, n) in enumerate(SIDE):
        o = a[:, q]; u = i / max(n - 1, 1); o[:, 15] = .0026
        if g == 'p': x, y = arm(1 - .20 * u); th = e3 - u * 74 * D * spr + 4 * D; L = .375 - .11 * u ** 1.4; w, um, ro, z, c, rib, bb, ey = .0265 + .005 * u, .70, .52, 10 + i * .1, (HO, IV, VE, .80) if i % 2 == 0 else (SA, CR, MA, .80), .0016, 1., 0
        if g == 's': x, y = arm(.80 - .74 * u); th = mix(e3 - 80 * D, down + 6 * D * (1 - u), .25 + .75 * u); L = .262 - .055 * u; w, um, ro, z, c, rib, bb, ey = .031, .72, .50, 12 + i * .1, (MA, VE, SA, .82) if i % 2 == 0 else (VE, CO, IV, .82), .0016, 1., 0
        if g == 'c1': x, y = arm(1. - .92 * u); th = mix(e3 - (8 + 70 * u) * D, down, .15 + .7 * u); L = .172 - .02 * u; w, um, ro, z, c, rib, bb, ey = .027, .70, .5, 20 + i * .1, (DT, TE, IV, .80), .0012, .8, 0
        if g == 'c2': x, y = arm(1.02 - .92 * u); th = mix(e2 - (12 + 66 * u) * D, down, .1 + .7 * u); L = .112; w, um, ro, z, c, rib, bb, ey = .024, .68, .5, 26 + i * .1, (VE, HO, IV, .80), .001, .6, 0
        if g == 'c3': x, y = arm(1.03 - .95 * u); th = mix(e2 - (14 + 64 * u) * D, down, .1 + .7 * u); L = .070; w, um, ro, z, c, rib, bb, ey = .020, .66, .5, 32 + i * .1, (TE, AQ, IV, .78), 0, .3, 0
        if g == 't': sw = np.sin(f * .5 - .7 - u * .6) * 2.2 * D; x, y = .010 * u + 0 * t, -.120 - .0 * t; th = -PI / 2 + (.9 + 4.2 * i) * D + sw * (1 + u); L = .500 - .030 * i - .012 * i * u; w, um, ro, z, c, rib, bb, ey = .021 + .0004 * i, .84, .46, 8 - i * .1, (MA, HO, IV, 1.2) if i % 2 == 0 else (DT, SA, IV, 1.2), .0016, .8, .8
        if g == 'b': row = i // 2; col = i % 2; x, y = .012 + .024 * col + 0 * t, .100 - .043 * row - .010 * col + 0 * t; th = -PI / 2 + (4 + 14 * col) * D + 0 * t; L = .062 + 0 * t; w, um, ro, z, c, rib, bb, ey = .0185, .62, .5, 60 - row * 1.5 - col * .3, (CO, IV, IV, 1.2) if row % 2 else (VE, SA, IV, 1.2), 0, .2, 0
        if g == 'k': x, y = .004 + .003 * i + 0 * t, .212 + 0 * t; th = PI / 2 - (4 + 20 * i) * D + .08 * np.sin(f - .5 - i * .4); L = .098 - .012 * i + 0 * t; w, um, ro, z, c, rib, bb, ey = .0085, .86, .62, 58 - i, (HO, TE, IV, 1.2), 0, 0, 0
        o[:, 0] = x; o[:, 1] = y; o[:, 2] = th; o[:, 3] = L; o[:, 4] = w; o[:, 5] = um; o[:, 6] = ro; o[:, 8:11] = c[0]; o[:, 11:14] = c[1]; o[:, 24:27] = c[2]; o[:, 27] = c[3]; o[:, 14] = .0026; o[:, 16] = rib; o[:, 17] = bb; o[:, 18] = ey; o[:, 19] = z
    return a
def mirror(a): b = a.copy(); b[..., 0] *= -1; b[..., 2] = PI - b[..., 2]; b[..., 7] *= -1; b[..., 19] -= .05; return b
def bird(t): a = side(t); return np.concatenate([a, mirror(a)], 1)

BS = .93      # size of the bird
LW, LH = .475, .262      # the open eye
def pupil(t): return .046 + .004 * np.sin(2 * PI * t / 3) + (.104 - .046) * ease((t + LATE - 20.4) / 2.6) - .026 * ease((t + LATE - 23.2) / 1.2) 
GL, GY, GH = -.034, .036, .0165; SE = .985; ZE = HB * SE / GH      # the glint in the eye; at the end it fills what the camera sees (SE of the width of the block)
def fall(t): return glide((t + LATE - 24.3) / 4.5)
def zoom(t): return np.exp(np.log(ZE) * fall(t))
def eye(t):
    M = len(t); a = blank(M, 64); rp = pupil(t); ri = np.full(M, .232); lens = LW * LW; op = ease((t + LATE - 21.6) / 2.)
    for i in range(64):
        o = a[:, i]
        if i < 24: th = (i + .5) * 7.5 * D - PI / 2; r0 = rp + .010; L = ri - r0 + .004 * (i % 3 == 0); w, um, ro, z, c, rib, bb = .0122, .74, .5, 40 + (i % 2) * .5, (DT, AQ, IV, .84) if i % 2 == 0 else (TE, HO, VE, .86), .001, .5
        elif i < 40: th = (i - 24 + .5) * 11.25 * D - PI / 2; r0 = rp - .004; L = (ri - rp) * .56; w, um, ro, z, c, rib, bb = .0120, .62, .55, 46, (HO, IV, IV, 1.2) if i % 2 == 0 else (MA, CO, IV, 1.2), 0, .2
        else:
            k = i - 40; up = 1 if k < 12 else -1; u = (k % 12 + .5) / 12; x = LW * .985 * np.sin(u * PI / 2 * .98); y = up * LH * (1 - (x / LW) ** 2) * op; n = np.arctan2(up * 1., 2 * LH * x / lens) ; th = mix(n, up * PI / 2, .25) if up > 0 else mix(n, -PI / 2, .25)
            L = (.235 - .10 * u) if up > 0 else (.175 - .06 * u); w, um, ro, z, c, rib, bb = .036 - .008 * u, .66, .55, 20 - u, ((VE, CO, IV, .84) if k % 2 == 0 else (MA, VE, SA, .84)) if up > 0 else ((DT, TE, IV, .84) if k % 2 == 0 else (TE, AQ, HO, .84)), .0014, .7
            o[:, 0] = x; o[:, 1] = y - up * .012
        if i < 40: o[:, 0] = r0 * np.cos(th); o[:, 1] = r0 * np.sin(th)
        o[:, 2] = th; o[:, 3] = L; o[:, 4] = w; o[:, 5] = um; o[:, 6] = ro; o[:, 8:11] = c[0]; o[:, 11:14] = c[1]; o[:, 24:27] = c[2]; o[:, 27] = c[3]; o[:, 14] = .0024; o[:, 16] = rib; o[:, 17] = bb; o[:, 19] = z
    return np.concatenate([a, mirror(a)], 1)

def pair(A, B, wz):      # which petal becomes which feather: the least travel for all of them together
    def key(p): m = np.stack([p[:, 0] + .6 * p[:, 3] * np.cos(p[:, 2]), p[:, 1] + .6 * p[:, 3] * np.sin(p[:, 2]), .10 * np.cos(p[:, 2]), .10 * np.sin(p[:, 2]), wz * p[:, 19]], 1); return m
    a, b = key(A), key(B); c = ((a[:, None] - b[None]) ** 2).sum(2); return linear_sum_assignment(c)[1]
def blend(a, b, m):
    m = m[..., None]; o = a * (1 - m) + b * m; d = (b[..., 2] - a[..., 2] + PI) % (2 * PI) - PI; o[..., 2] = a[..., 2] + d * m[..., 0]; return o

def table():
    t = T0 + np.arange(int((DUR - T0) * RATE) + 1) / RATE; M = len(t); at = lambda s: int((s - T0) * RATE); F = flower(t); B = bird(t); E = eye(t)
    i1 = pair(F[at(10)], B[at(12)], .0022); B[..., [0, 1, 3, 4, 7]] *= BS; B = B[:, i1]; i2 = pair(B[at(20.6 - LATE)], E[at(22.5 - LATE)], .001); E = E[:, i2]
    dist = np.hypot(F[at(10), :, 0] + .6 * LEN[ring] * np.cos(F[at(10), :, 2]), 0 * ring); s1 = (NR - 1 - ring) / (NR - 1) * .9 + .25 * dist; m1 = ease((t[:, None] - 8.9 - s1[None]) / 2.3)
    s2 = np.argsort(np.argsort(B[at(20.6 - LATE), :, 19])) / N * .8; m2 = ease((t[:, None] + LATE - 20.2 - s2[None]) / 2.3); P = blend(blend(F, B, m1), E, m2)
    fl = ease((t - 9.6) / 1.8) * (1 - ease((t + LATE - 20.3) / 1.6)); ey = ease((t + LATE - 21.2) / 2.2); X = []      # the parts that are not petals
    def disc(x, y, r, c, z, on, rim=.003, line=.003, kind=1, w=None): o = np.zeros((M, NF)); o[:, 0] = x; o[:, 1] = y; o[:, 2] = PI / 2; o[:, 3] = r; o[:, 4] = r if w is None else w; o[:, 8:11] = c; o[:, 11:14] = c; o[:, 14] = rim; o[:, 15] = line; o[:, 19] = z; o[:, 20] = on; o[:, 21] = kind; o[:, 27] = 1.2; X.append(o); return o
    def leaf(x, y, th, L, w, um, ro, c0, c1, z, on, rim=.0026, line=.0026, bb=0., rib=0.): o = disc(x, y, L, c0, z, on, rim, line, 0, w); o[:, 2] = th; o[:, 5] = um; o[:, 6] = ro; o[:, 11:14] = c1; o[:, 17] = bb; o[:, 16] = rib; return o
    f = flap(t); by = .165 + .004 * np.sin(f); leaf(0, by * fl, -PI / 2, .335 * fl + .001, .058 * fl + .0005, .40, .72, VE, IV, 42, fl); hx = .013
    leaf(-.003, .085, 82 * D, .125 * fl + .001, .0205, .30, .62, TE, AQ, 61, fl, bb=.4); disc(hx, .200, .0225 * fl + .0005, TE, 63, fl); q = leaf(hx + .015, .203, -9 * D, .062 * fl + .001, .0085, .26, .80, HO, SA, 62, fl); q[:, 7] = -.012 * fl; disc(hx + .007, .204, .0066 * fl + .0002, IV, 64, fl, .0016, 0); disc(hx + .0078, .204, .0034 * fl + .0001, INK, 65, fl, 0, 0)
    for o in X: o[:, [0, 1, 3, 4, 7]] *= BS
    leaf(-LW, 0, 0., 2 * LW, LH * ease((t + LATE - 21.6) / 2.) + 1e-4, .5, .82, IV, IV, 30, (t + LATE > 21.6) * 1., .0042, .006); disc(0, 0, .236 * ey + .0005, DT, 39, ey, .004, .006)
    rp = pupil(t); disc(0, 0, rp, INK * .35, 80, 1., .0052, .004, 4); gl = mix(mix(-.012, -.016, fl), GL, ey); gy = mix(mix(.013, .016, fl), GY, ey); gh = mix(mix(.0085, .0095, fl), GH, ey)
    disc(gl, gy, gh, IV, 81, 1., .0009 * ey, 0, 3, gh * 9 / 16)[:, 17] = ease((t + LATE - 24.1) / 1.3)
    P = np.concatenate([P] + [x[:, None] for x in X], 1); z = zoom(t)[:, None]; e = 1 - fall(t); P[..., 0] = (P[..., 0] - gl[:, None]) * z + (gl * e)[:, None]; P[..., 1] = (P[..., 1] - gy[:, None]) * z + (gy * e)[:, None]; P[..., 3] *= z; P[..., 4] *= z; P[..., 14] *= z ** .5; P[..., 15] *= z ** .5; P[..., 16] *= z ** .5
    G = np.zeros((M, NG)); G[:, 0] = 1 - ease((t - 9.3) / 2.6); G[:, 2] = ease((t + LATE - 20.6) / 2.4); G[:, 1] = 1 - G[:, 0] - G[:, 2]      # the bands behind: rings, falling waves, rings around the eye
    sp = .42 + .33 * ease((t - 3.5) / 2) + .394 * ease((t - 8) / 2.5) - .544 * ease((t + LATE - 20.) / 3); G[:, 3] = np.cumsum(sp) / RATE; G[:, 3] += 1. - G[at(1.), 3]; G[:, 4] = zoom(t); G[:, 5] = .5 + .5 * np.sin(2 * PI * t / 3); G[:, 6] = ease((t - 9.0) / 3.) * (1 - ease((t + LATE - 19.9) / 3.2)); G[:, 7] = ease((t + LATE - 20.7) / 2.4)      # 6: how far the middle of the rings has risen (1 = endlessly far, the rings are falling waves) 7: rings of the eye 8-11: how the zoom moves things 12: gold dust
    G[:, 8] = gl * e; G[:, 9] = gy * e; G[:, 10] = gl; G[:, 11] = gy; G[:, 12] = ease((t + LATE - 24.5) / 1.2)      # .394: the waves behind the bird fall just fast enough for the bands around the eye to have the colours of the first version (they repeat after ten)
    return P.astype('f4'), np.argsort(-P[..., 19], 1, kind='stable').astype('i4'), G.astype('f4')
