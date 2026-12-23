"""Into the Ink, version 2: what every sheet of ink, drop and ripple does at a given moment. Plain numpy. The renderer is ink.cu, driven by render.py.
The rule of the film: every shape is made by the drops. A ring of drops lands on the floor, each opens a round hole, the holes melt into a flower or a star, and the next floor lies below.
Every landing also pushes us down, turns the walls and sends a swelling and a wave of gold up through everything that is already open."""
import os
import numpy as np
FPS, DUR, NF = 60, 30., 1800; BEAT, T0 = .625, .5; NP = 52; F_PX = 1251.
DARK, GOLD, IVORY, RED, TEAL = 0, 1, 2, 3, 4
def ss(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def s5(x): x = np.clip(x, 0, 1); return x ** 3 * (x * (x * 6 - 15) + 10)
def ramp(x, a, b): return ss((np.asarray(x, float) - a) / (b - a))
def mix(a, b, k): return a * (1 - k) + b * k
def tb(b): return T0 + BEAT * np.asarray(b, float)
def soft(a, d): return s5(np.asarray(a, float) / d)      # opens gently and comes to rest gently, done after d seconds
def pop(a, w=.075, p=1.4): return 1 - np.exp(-(np.maximum(a, 0) / w) ** p)      # a hole springs open
def turn(a): a = np.maximum(a, 0); return 1 - np.exp(-a / .12) * (np.cos(8 * a) + .9 * np.sin(8 * a))      # one step of a wheel that swings a little past its mark
def kick(a, up=.045, down=.24): a = np.maximum(a, 0); return 1.45 * (1 - np.exp(-a / up)) * np.exp(-a / down)      # a push that comes fast and fades slowly
# ---------- the fall. Speed over time, with a surge after every landing
NECK, EYEB = 28, 40; T_NECK, T_EYE, T_PUPIL = float(tb(NECK)), float(tb(EYEB)), 29.68; EYE_AT, IRIS_DEEP = 5.7, .78
_T = np.arange(0, 31, 1 / 960)
def path(last):
    ks = np.array([0, .45, 2.4, 5.2, 8.5, 8.95, 10.2, 13., 17.4, 18.3, 19.7, 25.3, 27.5, 29.6, 31]); vs = np.array([0, 0, .62, 1.35, 1.55, 3.3, 1.75, 1.75, 2.1, 2.6, 1.8, .95, last * .75, last, last]); i = np.clip(np.searchsorted(ks, _T, 'right') - 1, 0, len(ks) - 2)
    v = mix(vs[i], vs[i + 1], ss((_T - ks[i]) / (ks[i + 1] - ks[i]))); since = (_T - T0) % BEAT; p = (1 - np.exp(-since / .04)) * np.exp(-since / .19); A = np.interp(_T, [0, .5, 3, 24.4, 25.3, 28.4, 29.2, 31], [0, .5, 2., 2., .8, .8, 0, 0]); v = v * (1 + A * (p - p[_T < 6.25].mean()))
    return np.concatenate([[0], np.cumsum((v[1:] + v[:-1]) / 2)]) / 960
lo, hi = .5, 8.
for _ in range(40):
    LAST = (lo + hi) / 2; _C = path(LAST)
    if np.interp(T_PUPIL, _T, _C) - np.interp(T_EYE, _T, _C) < EYE_AT + IRIS_DEEP: lo = LAST
    else: hi = LAST
def fall(t): return np.interp(t, _T, _C)
D0 = 2.6
def ahead(b): return D0 + 2.2 * ss(np.asarray(b, float) / 10)      # how far below us the floor lies when its drops land
# ---------- the floors, one for every beat: how many drops, what they become, the colour they bring, and in how many steps the ring lands. The drops play the music: 1 step is a chord,
# 4 steps are four fast notes with the same number of drops landing on each, evenly around the ring
SEQ = [(1, 'circle', GOLD, 1), (2, 'flower', TEAL, 2), (3, 'flower', IVORY, 3), (4, 'flower', RED, 4), (5, 'star', GOLD, 1), (8, 'flower', TEAL, 4), (6, 'star', IVORY, 2), (12, 'gear', RED, 4),
       (3, 'spiral', GOLD, 1), (8, 'star', TEAL, 4), (6, 'lace', IVORY, 2), (4, 'flower', RED, 4), (8, 'pin', GOLD, 1), (12, 'lace', TEAL, 1), (4, 'star', IVORY, 4), (8, 'flower', RED, 4),
       (6, 'poly', GOLD, 1), (8, 'gear', TEAL, 4), (3, 'flower', IVORY, 3), (8, 'pin', RED, 4), (6, 'flower', GOLD, 2), (8, 'spiral', TEAL, 4), (8, 'star', IVORY, 4), (8, 'spiral', RED, 8),
       (4, 'star', GOLD, 4), (12, 'gear', TEAL, 4), (8, 'pin', IVORY, 8), (12, 'flower', RED, 12), (12, 'flower', TEAL, 1)]
STEPS = dict(zip(range(NECK + 1, EYEB), (4, 2, 4, 1, 4, 2, 6, 1, 4, 4, 1)))      # the same for the rings of 12 that open the great flower
EXTRA = {13: [(8, 'star', GOLD), (6, 'spiral', RED)]}      # floors that burst open by themselves right after a landing
FLOORS = []      # beat, opening time, drops, style, colour of this sheet, one after the other
under = DARK
for b, (m, st, c, seq) in enumerate(SEQ):
    FLOORS.append([b, float(tb(b)), m, st, under, seq, 1]); under = c
    for j, (m2, s2, c2) in enumerate(EXTRA.get(b, [])): FLOORS.append([b, float(tb(b)) + .075 * (j + 1), m2, s2, under, 0, 0]); under = c2
K = len(FLOORS); fb_ = np.array([f[0] for f in FLOORS]); ftau = np.array([f[1] for f in FLOORS]); fm = np.array([f[2] for f in FLOORS]); fcol = [f[4] for f in FLOORS]; fseq = np.array([f[5] for f in FLOORS]); LAND = [k for k in range(K) if FLOORS[k][6]]
fZ = np.zeros(K)
for i in range(K): fZ[i] = max(fall(ftau[i]) + float(ahead(fb_[i])), fZ[i - 1] + (.075 if fb_[i] < 3 else .35 if FLOORS[i][6] else .95)) if i else D0
fgap = np.append(np.diff(fZ), 1.)
def sharp(m): return 2 + .36 * (m - 2)
def petals(m, wide=1.3): d = 1 / (1 + wide * np.sin(np.pi / max(m, 2))); return d, 1 - d
def style(st, m):
    """distance of the round holes from the middle, their size, the middle hole, how much they melt together, star, its sharpness, its tips, its rounding, winding"""
    d, s = petals(m)
    return {'circle': [0, 0, 1, .1, 0, 2, 1, 0, 0], 'flower': [d, s, .86 * d, .10, 0, 2, 1, 0, 0], 'star': [d, s, .7 * d, .12, 1, sharp(m), 1.16, .035, 0], 'poly': [d, s, .8 * d, .12, 1, 2.02, 1.10, .10, 0],
            'spiral': [d, s, .74 * d, .10, 0, 2, 1, 0, 1.25], 'pin': [d, s, .7 * d, .12, 1, sharp(m), 1.18, .03, .95], 'lace': [1.02, 1.02 * np.sin(np.pi / m) * .74, .68, .05, 0, 2, 1, 0, 0], 'gear': [.86, .86 * np.sin(np.pi / m) * .92, .84, .06, 0, 2, 1, 0, 0]}[st]
def inside(st, m):      # how much of the hole stays open right around the middle, whatever its petals do
    p = style(st, m); q = np.pi / max(m, 2)
    if st == 'circle': return 1.
    if p[4] > .5: return p[6] * (np.cos(q) - np.sin(q) / np.tan(np.pi / p[5])) + p[7]
    return p[2] if st in ('lace', 'gear') else max(p[2], p[0] * np.cos(q) + np.sqrt(max(p[1] ** 2 - (p[0] * np.sin(q)) ** 2, 0)))
def middle(k): return FLOORS[k][2] >= 6 or not FLOORS[k][6]      # rings of six and more bring one more drop for the middle; so do the floors that burst open by themselves
# ---------- all sheets, from the top down: the floors with four thin sheets each, the great bowl, the white of the eye, the iris, and black water again
ENDING = os.environ.get('ENDING', 'eye'); EYE = ENDING == 'eye'      # what the sheets line up into at the big note: an eye, or a flower with a dark centre
IRIS = {'eye': [(0, 1, .05, .06, DARK, 1., 0), (.03, .42, .28, .20, TEAL, 1.6, .12), (.25, .05, .42, .20, TEAL, 2.0, .34), (.78, 0, .05, .06, DARK, 1., 0)],
        'flower': [(0, 1, .05, .09, DARK, 1., 0), (.05, .92, .05, .09, GOLD, 1., 0), (.11, .80, .05, .09, TEAL, .8, 0), (.17, .70, .05, .09, TEAL, 1.3, 0), (.23, .60, .05, .09, TEAL, 1.9, 0), (.29, .50, .05, .09, GOLD, 1., 0), (.36, .40, .05, .09, RED, 1., 0), (.43, .32, .05, .09, RED, 1.2, 0), (.50, .24, .05, .09, IVORY, 1., 0), (.57, .15, .05, .09, GOLD, 1., 0), (.78, 0, .05, .09, DARK, 1., 0)]}[ENDING]; IRIS = np.array(IRIS, float)
GB, G0 = 8, 7      # the great flower: rings of 8 sheets; 7 rings burst open at the big note, then every beat opens one more from the middle
SUB = 4; NT, NB, NS, NI = K * (SUB + 1), GB * (G0 + EYEB - NECK - 1), 2, len(IRIS); ZN = fZ[-1]; ZI = fall(T_EYE) + EYE_AT; ZP = fall(T_PUPIL)
CONT = {DARK: [(GOLD, 1.), (DARK, 1.), (GOLD, 1.), (DARK, 1.)], GOLD: [(DARK, 1.), (TEAL, .7), (TEAL, 1.4), (GOLD, 1.)], TEAL: [(GOLD, 1.), (IVORY, 1.), (DARK, 1.), (GOLD, 1.)], IVORY: [(GOLD, 1.), (RED, .8), (RED, 1.25), (DARK, 1.)], RED: [(GOLD, 1.), (DARK, 1.), (TEAL, 1.3), (GOLD, 1.)]}
N = NT + NB + NS + NI + 1; I = np.arange(N); W0 = N - 1; well = I < NT; fl = np.minimum(I // (SUB + 1), K - 1); sub = np.where(well, I % (SUB + 1), 0); main = well & (sub == 0)
bowl = (I >= NT) & (I < NT + NB); white = (I >= NT + NB) & (I < NT + NB + NS); iris = (I >= NT + NB + NS) & (I < W0); kb = I - NT; fb = np.clip(kb / (NB - 1), 0, 1); fi = np.clip((I - NT - NB - NS) / (NI - 1), 0, 1)
Zw = (fZ[:, None] + np.minimum(fgap, 1.15)[:, None] * np.array([0, .17, .30, .43, .56])[None]).ravel(); bg = np.arange(NECK + 1, EYEB + 1); deepb = lambda t: mix(7.4, 5.5, np.clip((np.asarray(t, float) - 18.6) / 6.3, 0, 1)); Zg = np.append(fall(tb(bg[:-1])) + deepb(tb(bg[:-1])), ZI - .40); Zb = np.interp(np.arange(NB), np.append(0, GB * (G0 + np.arange(len(bg)))), np.append(ZN + .9, Zg)); bbeat = np.where(kb < GB * G0, NECK, NECK + 1 + (kb - GB * G0) // GB); Z = np.concatenate([Zw, Zb, ZI - np.array([.27, .14]), ZI + IRIS[:, 0], [ZP + D0]])
tau = np.where(well, ftau[fl] + .030 * sub, np.where(bowl, np.where(kb < GB * G0, T_NECK + .03 + .33 * kb / (GB * G0 - 1), tb(bbeat) + .028 * (kb % GB)), -9.)); born = np.where(bowl, bbeat, fb_[fl]); late = bowl & (kb >= GB * G0); disc = late & (kb % GB == 0)
P1 = np.zeros((N, 9)); mm = np.zeros(N)
for i in range(NT): P1[i] = style(FLOORS[fl[i]][3], fm[fl[i]]); mm[i] = 0 if FLOORS[fl[i]][3] == 'circle' else fm[fl[i]]
mm[bowl] = 12; steps = np.where(well, fseq[fl], np.where(late, [STEPS.get(b, 1) for b in bbeat], 1)); seqd = np.where(steps > 1, BEAT / np.maximum(steps, 1), 0)      # seconds between the steps of a ring
dirn = np.where(well, np.where(fl % 2 == 0, 1., -1.), 1.); phi0 = np.where(well, np.pi / 2 + fl * .0, 0)
# colours
col = np.zeros(N, int); tone = np.ones(N)
for i in range(NT): col[i], tone[i] = (fcol[fl[i]], 1.) if sub[i] == 0 else CONT[fcol[fl[i]]][sub[i] - 1]
RING = {TEAL: [(TEAL, 1.35), (TEAL, 1.1), (TEAL, .9), (TEAL, .7), (GOLD, 1.), (DARK, 1.), (IVORY, 1.), (GOLD, 1.)], RED: [(RED, 1.25), (RED, 1.05), (RED, .88), (RED, .72), (GOLD, 1.), (DARK, 1.), (TEAL, 1.2), (GOLD, 1.)],
        IVORY: [(IVORY, 1.), (IVORY, .95), (IVORY, .9), (GOLD, 1.), (RED, 1.2), (RED, .85), (DARK, 1.), (GOLD, 1.)], GOLD: [(GOLD, 1.), (GOLD, .95), (DARK, 1.), (TEAL, .7), (TEAL, 1.), (TEAL, 1.3), (DARK, 1.), (GOLD, 1.)],
        DARK: [(TEAL, 1.3), (TEAL, 1.), (TEAL, .75), (GOLD, 1.), (DARK, 1.), (GOLD, 1.), (DARK, 1.), (DARK, 1.)]}      # the colours of one ring of the flower, from outside in; the last one is the edge of the eye's lids
MAIN = [RED, IVORY, TEAL, GOLD, RED, IVORY, TEAL] + [GOLD, RED, IVORY, TEAL, RED, GOLD, TEAL, IVORY, RED, GOLD, DARK]
for i in range(NB): col[NT + i], tone[NT + i] = RING[MAIN[i // GB]][i % GB]
col[white] = IVORY; tone[white] = [.93, 1.]; col[iris] = IRIS[:, 4]; tone[iris] = IRIS[:, 5]
def put(j, d): x = np.zeros(N); x[iris] = IRIS[:, j]; return np.where(iris, x, d)      # a column of the iris table for the iris, something else for the rest
group = np.floor(kb / GB); gdir = np.where(group % 2 == 0, 1., -1.)
# the eye's outline, chosen by how large it is on screen at the big note
dE = Z - fall(T_EYE); jl = np.clip(NB - 1 - kb, 0, 200); EH = (262 + 12. * jl + .36 * jl ** 2) * np.maximum(dE, 1.2) / F_PX; EW = (505 + 15. * jl + .3 * jl ** 2) * np.maximum(dE, 1.2) / F_PX; R_IRIS = 246 * (EYE_AT - .14) / F_PX
def pupil(t): a = max(t - T_EYE - .08, 0); return float(mix(.47, .33, s5((t - T_EYE + .14) / .22)) + .035 * np.exp(-a * 5) * np.sin(a * 20) + .75 * s5((t - 26.4) / 2.9) + .05 * kick((t - T0) % BEAT) * float(ramp(t, 18.6, 19.2) * (1 - ramp(t, 28.2, 28.7))))
# ---------- what the bowl turns into on each big landing: same numbers as style(), and the last one makes every second petal bigger
KEYS = [(28, [.80, .24, .78, .08, 0, 4, 1.14, .02, 0, 0]), (30, [.80, .24, .78, .08, 1, 5.5, 1.20, .02, 0, 0]), (32, [.78, .27, .66, .10, 0, 4, 1.14, .02, .0, .34]), (34, [.80, .26, .70, .08, .75, 6., 1.24, .02, 1.05, 0]), (36, [.84, .20, .80, .05, 0, 4, 1.1, .02, -.5, .22]), (38, [.76, .30, .58, .08, .35, 6, 1.24, .02, 0, 0])]
WAVES = [(float(tb(b)), .85 if b % 4 == 0 else .36) for b in range(1, NECK)]; BARS = [(float(tb(b)), 1. if b in (28, 32, 36) else .5) for b in range(NECK, 39)]      # gold that runs out along the edges after every landing: when, how much
TB = tb(np.arange(48)); ZL = np.array([fZ[[k for k in LAND if fb_[k] == b][0]] if b <= NECK else Zg[min(b, EYEB) - NECK - 1] for b in range(48)]); LAG = np.maximum(ZL[:, None] - Z[None], 0) / np.where(np.arange(48) > NECK, 30., 13.)[:, None]; LATER = (np.arange(48)[:, None] > np.where(well | bowl, born, 99)[None]) & (np.arange(48)[:, None] < EYEB)
TICK = np.array(sorted({round(float(tb(b)) + BEAT * i / h, 4) for b, h in [(b, s[3]) for b, s in enumerate(SEQ)] + list(STEPS.items()) for i in range(h)}))      # the moment of every landing
def flat(t): return float(s5((t - .5) / 3.4))      # 0 a flat drawing on water, 1 deep
def ticks(t): a = np.maximum(t - TICK, 0); return float((1 - np.exp(-(a / .045) ** 1.2)).sum())      # everything clicks round a little with every single drop
def roll(t): return .05 * t + .030 * ticks(min(t, T_NECK + 1.))
def zs(t):
    z = Z - fall(t)
    if t > 20: d = z[-1] - D0; z[-1] = D0 + (d if d > .25 else .25 * np.exp((d - .25) / .25))
    return z
def phase(t, i=None):      # how far each floor has turned
    A = t - TB[:, None] - LAG; P = phi0 + roll(t) + dirn * (.17 * np.maximum(t - tau, 0) + .23 * np.where(LATER, turn(A), 0).sum(0)) + dirn * .055 * sub; return P if i is None else P[i]
def calm(t): return 1 - float(s5((t - 22.9) / 2.55))
def bloom(t): a = np.maximum(t - tb(np.arange(NECK, EYEB)), 0); return GB * (G0 - 1 + float((.68 * (1 - np.exp(-(a / .12) ** 1.3)) + .32 * np.minimum(a / BEAT, 1)).sum()))      # how many sheets of the flower are open: a push on every beat, never standing still
POUR = np.where(late & (kb >= GB * 12), np.interp(kb % GB, [3, 4, 5, 6, 7], [1, .9, .8, .65, .5]), 1.)      # near the end the sheets lie close together: the lowest ones of a ring hang down less, so the floor below never pokes through
GROW0, GROW = .03 + .33 * np.clip(kb / (GB * G0 - 1), 0, 1), .80 - .54 * np.clip(kb / (GB * G0 - 1), 0, 1)      # the big note: when each ring of the flower leaves the centre, and how long it takes; the outer ones go first and have the longest way
def theta(t): return .20 + .0178 * np.maximum(bloom(t) - kb, 0)      # how far from the middle each of them stands in the picture
def bphase(t): A = t - TB[:, None] - LAG; return calm(t) * ((group % 2) * np.pi / 12 + gdir * (np.pi / 12 * np.where(LATER, turn(A), 0).sum(0) + .045 * (kb % GB) + .03 * (t - T_NECK) + .020 * (ticks(t) - ticks(T_NECK))) + .6 * (1 - fb))
def key(t, zz):      # the shape of the petals at depth zz
    Q = np.array(KEYS[0][1])[None].repeat(len(zz), 0)
    for b, q in KEYS[1:]: E = ss((t - tb(b) - np.maximum(ZI - zz, 0) / 30.) / .55)[:, None]; Q = Q * (1 - E) + np.array(q)[None] * E
    return Q
FIRST = np.where(well & (fl == 0), .065 * sub, 0.)      # the first landing: its rings run out one after another
FS = np.ones(K)      # makes a floor smaller where its ring of drops would land out of sight behind the floors above it
def size(t):
    b = born; a = np.maximum(t - tau, 0); r = (.50 + .62 * ss(b / 8.)) * (1 - .035 * sub) * (.84 + .16 * (1 - np.exp(-a / .3)) + .34 * ss(b / 7.) * (1 - np.exp(-a / .55))) + .40 * (1 - ss(b / 9.)) * a ** 1.15; r = r * FS[fl]
    at = t - T_NECK - .04 - np.clip(ZN - Z, 0, 5) / 40.; return r * (1 + 2.6 * soft(at, .86) + 4.4 * soft(at - .80, .60))      # the walls make room at the pace of the flower
def state(t):
    """All sheets at time t: N x NP numbers (see ink.cu)."""
    L = np.zeros((N, NP)); z = zs(t); S = flat(t); L[:, 0] = z; a = t - tau; A = t - TB[:, None] - LAG; hit = np.where(LATER, kick(A), 0).sum(0); slow = hit; opened = a - FIRST > 0
    # how large the hole is
    TH = theta(t); Rb = TH * np.maximum(z, .3) * np.where(late, 1., soft(t - T_NECK - GROW0, GROW)) * (1 + .025 * hit * calm(t)); pu = pupil(t); Ri = pu + (R_IRIS * .97 - pu) * put(1, 0)
    L[:, 3] = np.where(well, np.where(opened, size(t) * (1 + .085 * hit) * np.where(well & (fl == 0), soft(a - FIRST, .42), 1.), -5.), np.where(bowl, np.where(opened, Rb, -5.), np.where(white, R_IRIS, Ri))); R = np.maximum(L[:, 3], .02)
    # its shape
    P = np.zeros((N, 10)); sq = seqd > 0; P[:, :9] = P1; P[well, 1] *= np.where(sq, 1., pop(a))[well]; P[well, 2] *= np.where(P1[:, 1] > 0, pop(a - np.where(mm >= 6, 0, np.where(sq, (steps - 1) * seqd + .03, .045)), .095), pop(a, .10))[well]; P[well, 4] *= ss((a - np.where(sq, .62, .16)) / .42)[well]; P[well, 8] *= (dirn * ss(a / .8) * (1 + .5 * slow))[well]; P[well, 1] *= (1 + .10 * hit)[well]
    if t >= T_NECK:
        Q = key(t, Z); Q[:, 8] *= gdir; Q[:, 1] *= 1 + .12 * hit; Q[late, 1] *= np.where(sq, 1., pop(a))[late]; Q[late, 2] *= pop(a, .095)[late]; Q[late, 4] *= ss((a - .16) / .42)[late]; Q[late, 8] *= ss(a / .8)[late]; P[bowl] = Q[bowl]
    L[:, 9] = mm; L[:, 5] = np.where(well, phase(t), np.where(bowl, bphase(t), 0))
    if not EYE: q = white | iris; L[q, 9] = 12; P[q, :9] = [.82, .23, .80, .05, 0, 2, 1, 0, 0]; L[q, 5] = (I[q] % 2) * np.pi / 12
    L[:, 10:14] = P[:, :4]; L[:, 14] = P[:, 4]; L[:, 15] = P[:, 5]; L[:, 35] = P[:, 6]; L[:, 43] = P[:, 7]; L[:, 40] = P[:, 8]; L[:, 44] = P[:, 9]; m = np.maximum(L[:, 9], 1); en = np.pi / np.maximum(P[:, 5], 2.0); L[:, 41], L[:, 42] = np.cos(np.pi / m), np.sin(np.pi / m); L[:, 47], L[:, 48] = np.cos(2 * np.pi / m), np.sin(2 * np.pi / m); L[:, 49], L[:, 50] = np.cos(en), np.sin(en); L[:, 45] = a; L[:, 46] = seqd; L[:, 38] = steps
    # thickness and how the ink pours over the edge
    thin = np.where(well, np.clip(fgap[fl] * .05, .010, .046), .024); ink = np.where(iris, .020, thin) * np.where(main, 1.15, 1); sc = np.where(bowl | white, .8, np.where(iris, .5, 1.)); L[:, 39] = sc
    L[:, 2] = ink; deepw = np.clip(fgap[fl] / .9, 0, 1); L[:, 7] = np.where(bowl | white, .055 * POUR, put(2, mix(-.010, .15, deepw) * ss(a / .22))) * ss(L[:, 3] / .4); L[:, 8] = np.where(bowl | white, .13, put(3, mix(.05, .20, deepw)))
    # the eye
    e = EYE * np.where(bowl, s5((t - 22.7 - .7 * fb) / (2.75 - .7 * fb)), 0); a2 = max(t - T_EYE, 0); over = 1 + .035 * np.exp(-a2 * 6) * np.sin(a2 * 22); L[:, 16] = e; oe = np.where(late, np.maximum(pop(a, .14), 1e-3), 1.); L[:, 17] = EW * over * oe / R; L[:, 18] = EH * over * oe / R
    L[:, 19] = np.where(iris & EYE, .030 + .028 * np.sin(fi * np.pi), 0); L[:, 20] = 64; L[:, 32] = put(6, 0); L[:, 33] = np.where(well, .008, 0) * S
    # nearest and furthest the edge gets from the middle
    circ = L[:, 9] < .5; w = L[:, 14]; far1 = np.maximum(P[:, 2], P[:, 0] + P1[:, 1] * np.where(sq, 1.15, 0) + P[:, 1] * np.where(sq & well, 0, 1) * (1 + np.abs(P[:, 9]))) + .25 * P[:, 3]; rin = P[:, 6] * (L[:, 41] - L[:, 42] * L[:, 49] / np.maximum(L[:, 50], 1e-3)); far = np.where(circ, 1., np.where(w > 0, np.maximum(far1, P[:, 6] + P[:, 7] + .02), far1)); near = np.where(circ, 1., np.where(w <= 0, P[:, 2], np.where(w >= 1, rin, np.minimum(P[:, 2], rin)))); wig = np.abs(L[:, 33]) + 1.2 * L[:, 19]
    lo_, hi_ = R * np.maximum(near - wig, 0), R * (far + wig); lo_ = np.where(e > 0, np.minimum(lo_, EH * .93 * oe), lo_); hi_ = np.where(e > 0, np.maximum(hi_, EW * 1.08), hi_); L[:, 21] = np.where(L[:, 3] > 0, lo_ - L[:, 2] - .01, -1); L[:, 22] = np.where(L[:, 3] > 0, hi_ + 5 * L[:, 8] + .02, 0.); L[W0, 21] = -1; L[W0, 22] = 0.; L[W0, 3] = -5; L[W0, 9] = 0
    # colour and light
    zf = np.zeros(N)
    for b, k in BARS:
        if 0 <= t - b < 1.2: zf = zf + k * float(ss((t - b) / .07)) * np.exp(-((TH - (.14 + .95 * (t - b))) / .05) ** 2) * bowl * (1 - ramp(t, 24.2, 24.9))
    for T, k in WAVES:
        if 0 <= t - T < 1.: zf = zf + k * float(ss((t - T) / .15)) * np.exp(-((z - (ahead(20) - .5 - 11. * (t - T - .04))) / .7) ** 2) * well * ss(born / 3.) * ss((a - .25) / .1)
    if 0 <= t - T_EYE < 1.4: a3 = t - T_EYE; zf = zf + np.exp(-((z - 6.1 + 5.09 * a3) / .5) ** 2) * bowl * float(ss(a3 / .14))
    L[:, 51] = np.where(bowl, .13, .30)
    L[:, 23] = col; L[:, 24] = tone; L[:, 25] = np.where(iris | white | (I == W0), 0, zf); L[:, 26] = np.where(iris, ss((z + .42) / .40), ss((z + 1.3) / 1.2)) * np.where(bowl, 1 - ss((TH - .85) / .2) * calm(t), 1.) * (1 - (iris | white | bowl) * float(ramp(t, 28.5, 29.4))); L[:, 27] = np.where(iris, 3, I % 97 + 1); L[:, 28] = np.where(col == DARK, .035, .055); L[0, 28] = L[W0, 28] = .02; L[:, 31] = np.where(col == DARK, 0., np.where(col == IVORY, .42, .8))
    L[:, 36] = np.where(iris, mix(.30, 2.0, float(ss((t - 24.3) / 1.2))) * (1 - .4 * float(ramp(t, 28.4, 29.0))), np.where(white, mix(.8, 1.5, float(ss((t - 24.3) / 1.2))), 1.)); L[W0, 36] = float(ramp(t, 28.5, 29.3)) if t > 9 else 1.
    L[:, 37] = np.where(main & (col != GOLD) & (I > 0), .0046, 0) * S; L[:, 30] = np.where((I == 0) | (I == W0), 0, .035 * S) * sc; rip = np.where(I == W0, 1., np.where(main, mix(1., .55, S) * (t < tau + 1.2) * (t > np.append(ftau, 99)[fl] - 1.6), np.where(disc, 1. * (t < tau + 1.) * (t > tau - .7), 0))); L[:, 34] = rip; L[:, 29] = .5 * L[:, 30] + .045 * (rip > 0) + np.where(iris, .022, 0)
    return L
# ---------- drops: (landing time, colour, floor, number in the ring, how many)
def hue(k): return FLOORS[k + 1][4] if k + 1 < K else TEAL
DROPS = [(float(ftau[k] + seqd[k * (SUB + 1)] * (max(i, 0) % fseq[k] if fseq[k] else 0)), hue(k), k, i, int(fm[k])) for k in range(1, K) for i in range(-1 if middle(k) else 0, fm[k] if FLOORS[k][6] else 0)]      # number -1 is the one for the middle
BD = []      # the drops that open the great flower, a ring of 12 and one for the middle on every beat: time, colour, place, depth, size
for b in range(NECK + 1, EYEB):
    T = float(tb(b)); i0 = NT + GB * (G0 + b - NECK - 1); zl = float(Z[i0] - fall(T)); q0 = float(key(T, Z[i0:i0 + 1])[0, 0]); c = GOLD if b == EYEB - 1 else TEAL if b == EYEB - 2 else MAIN[G0 + b - NECK]
    for i in range(-1, 12): T1 = T + BEAT / STEPS[b] * (max(i, 0) % STEPS[b]); g0 = float(bphase(T1)[i0]); BD.append((T1, c, q0 * float(theta(T1)[i0] * (Z[i0] - fall(T1))) * (i >= 0), g0 + 2 * np.pi * (i if i >= 0 else -.5) / 12, float(gdir[i0]), float(Z[i0]), .130 * zl / 7. * (1.15 if i < 0 else 1)))
HITS = [(b, float(tb(b)), s[2], s[0], s[3]) for b, s in enumerate(SEQ)] + [(b, float(tb(b)), GOLD, 12, h) for b, h in STEPS.items()]      # for the sound: beat, time, colour, how many drops, in how many steps they land
def lead(t):
    """The drop that opens and closes the film. It passes us while we look at the eye, falls just ahead of us through the pupil and lands on the black water."""
    s = t - T0 - (DUR if t > 9 else 0)
    if not -3.5 < s < .07: return []
    x = .55 * np.exp(-(s + 3.5) / .45); r = .125 * (1 - .5 * max(s, 0) / .07); return [[x * np.cos(.9), x * np.sin(.9), 1.35 - 1.3 * np.exp(-(s + 3.5) / .55) + 1.033 * max(min(s, 0) + 1.1, 0) ** 2 + (.8 * r * s / .07 if s > 0 else -r * .9), 0, 0, 0, r, 1.10 - .4 * max(s, 0) / .07, GOLD, 1]]
def ringpos(u, rad, ang, way, zl, r, sink):      # a drop on its way: it comes in over the edge of the picture and winds down to exactly its place in the ring
    z = .10 + (zl - .10) * u ** 1.5; out = (rad / zl + (.75 - rad / zl) * (1 - u) ** (2.1 if rad > 0 else 1.5)) * z + .42 * (1 - u) ** 4; th = ang - way * 2.1 * (1 - u) ** 1.35; return [out * np.cos(th), out * np.sin(th), z + (.8 * r * sink if sink > 0 else -r * .9), 0, 0, 0, r * (1 - .5 * sink), 1.10 - .4 * sink]
def dropsize(k, i, m): b = float(fb_[k]); return mix(.095, .145, float(ss(b / 7))) * (3. / max(m, 3)) ** .42 * (1.15 if i < 0 else 1)
def drops(t):
    out = lead(t); fz = fZ - fall(t)
    for T, c, k, i, m in DROPS:
        dur = 1.; a = (t - T) / dur + 1
        if not 0 < a < 1.06: continue
        j = k * (SUB + 1); rad = RAD[(k, i)]; out.append(ringpos(min(a, 1.), rad, float(PH[(k, i)]), dirn[j], fz[k], dropsize(k, i, m), max(0., a - 1) / .06) + [c, 1 + .5 * float(ss((fb_[k] - 6) / 5))])
    for T, c, rad, g, way, zz, r in BD:
        a = (t - T) / 1.05 + 1
        if 0 < a < 1.06: out.append(ringpos(min(a, 1.), rad, g, way, zz - fall(t), r, max(0., a - 1) / .06) + [c, .95])
    return np.array(out, 'f8').reshape(-1, 10)
PH = {(k, i): phase(T, k * (SUB + 1)) + 2 * np.pi * (i if i >= 0 else -.5) / m for T, c, k, i, m in DROPS}      # the hole turns while its ring is still landing, so every drop aims at where its place will be
def places(): return {(k, i): float(P1[k * (SUB + 1), 0] * size(T + 1e-4)[k * (SUB + 1)]) * (i >= 0) for T, c, k, i, m in DROPS}
for k in range(1, K):      # every ring must land where we can see it: inside the openings of all the floors above
    T = float(ftau[k]); s = size(T + 1e-4); f0 = fall(T); see = min(inside(FLOORS[j][3], fm[j]) * s[j * (SUB + 1)] / (fZ[j] - f0) for j in range(k) if fZ[j] - f0 > .25); j = k * (SUB + 1); need = (P1[j, 0] * s[j] + .5 * dropsize(k, 0, fm[k])) / (fZ[k] - f0); FS[k] = min(1., max(.55, .96 * see / need))
RAD = places()
T_WAKE = T0 + BEAT * 45.5
def ripples(t):
    """age, speed, length and height of each ring wave, and where it started"""
    R = [(T0, .020, 0., 0.), (T_WAKE, .024, 0., 0.), (T_WAKE - DUR, .024, 0., 0.)]      # the black water is already moving when we come through the pupil, and still is when the film starts again
    out = [[t - T, .95, .17, h, x, y] for T, h, x, y in R if -.02 < t - T < 2.6]
    for T, c, k, i, m in DROPS:
        if -.02 < t - T < .9: rad = RAD[(k, i)]; g = PH[(k, i)]; out.append([t - T, .95, .15, .015 * (3. / max(m, 3)) ** .6, rad * np.cos(g), rad * np.sin(g)])
    for T, c, rad, g, way, zz, r in BD:
        if -.02 < t - T < .9: out.append([t - T, 1.5, .24, .012, rad * np.cos(g), rad * np.sin(g)])
    return np.array(out, 'f8').reshape(-1, 6)
def frame(t, shutter=.5 / FPS):
    """Everything the renderer needs for the moment t."""
    A, B = state(max(t - shutter / 2, 0.)), state(t + shutter / 2); L = state(t); ok = (A[:, 3] > 0) & (B[:, 3] > 0); L[:, 1] = B[:, 0] - A[:, 0]; L[:, 4] = np.where(ok, B[:, 3] - A[:, 3], 0); L[:, 6] = np.where(ok, B[:, 5] - A[:, 5], 0)
    shut = (well | bowl) & (tau >= t + shutter); floor = int(np.argmax(shut)) if shut.any() else N; keep = (L[:, 0] > -1.35) & (I <= floor + 1); keep[W0] = True; L = L[keep]
    d, d1 = drops(t), drops(t + shutter / 2)
    if len(d) and len(d1) == len(d): d[:, 3:6] = 2 * (d1[:, :3] - d[:, :3])
    n0 = int(np.argmax(L[:, 0] + np.maximum(L[:, 7], 0) + L[:, 2] + L[:, 29] > .02)); S = flat(t); deep = float(ramp(t, 17.9, 18.9)); out = float(ramp(t, 28.6, 29.5)); near = float(np.interp(t, ftau, fZ - fall(ftau))) if t < T_NECK else 5.
    G = np.zeros(24); G[0] = F_PX; G[1] = mix(mix(mix(.010, .0075, S), .009, deep), .010, out); G[2] = mix(mix(near, float(deepb(t)) - .3 + .4 * float(ramp(t, 24.6, 25.5)), deep), D0, float(ramp(t, 27.2, 29.0))); G[3] = mix(mix(mix(30., 11., S), 16., deep), 30., out); G[4] = 1.7
    zi = ZI - fall(t); G[16], G[17], G[18] = zi + .9, 1.5, EYE * float(ramp(t, 24.6, 25.5) * (1 - ramp(t, 26.7, 27.5)))      # the wet front of the eye: a clear dome that only mirrors the lights
    G[5] = mix(0., mix(.06, .05, deep), S) * (1 - out); G[6] = mix(mix(mix(4., 1.5, S), mix(1.3, 4.5, float(ramp(t, 23.9, 25.3))), deep), 4., out); G[7] = mix(mix(mix(.82, 1.80, S), 1.02 + .26 * float(ramp(t, 19.6, 22.)), deep), 2.6, float(ramp(t, 23.9, 25.4))) * (1 + .28 * float(ramp(t, 24.7, 25.5) * (1 - ramp(t, 26.6, 27.9)))) * (1 - out) + .82 * out; G[10] = t; G[11] = shutter; G[12] = 1.; G[13:16] = np.array([.0004, .0011, .0015]) * (1 - deep + out)
    return L.astype('f4'), n0, G.astype('f4'), d.astype('f4'), ripples(t).astype('f4')
def lights(t):
    S = flat(t); deep = float(ramp(t, 17.9, 18.9)); zen = mix(mix(mix(1.5, 3.0, S), 2.0, deep), 1.5, float(ramp(t, 27.6, 29.4)))      # more light from straight above while we are inside the well
    def box(c, sa, sb, colr, soft):
        c = np.array(c, float); c /= np.linalg.norm(c); up = np.array([0, 1., 0]) if abs(c[1]) < .9 else np.array([1., 0, 0]); a = np.cross(up, c); a /= np.linalg.norm(a); b = np.cross(c, a); return [*c, *a, *b, sa, sb, *colr, soft, 0]
    B = [box((-.84, .66, -.46), .48, .36, (12.0, 10.8, 9.4), .28), box((.95, .12, -.42), .30, 1.0, (2.6, 3.1, 3.7), .35), box((.15, -.95, -.40), .17, 1.0, (6.0, 5.2, 4.2), .35), box((.06, .30, -1.), .46, .28, (1.0 * zen, .92 * zen, .80 * zen), .95), box((-.9, -.55, -.35), .22, .5, (2.6, 2.3, 2.0), .4)]
    return np.array([.16, .165, .17, .055, .065, .075, len(B), 0] + sum(B, []), 'f4')
if __name__ == '__main__':
    print('sheets', N, 'floors', K, 'neck', round(ZN, 2), 'iris', round(ZI, 2), 'pupil', round(ZP, 2), 'last speed', round(LAST, 2)); print('floor: beat, drops, style, depth below us when it opens, gap to the next'); print('  '.join(f'{f[0]}:{f[2]} {f[3]} {z - fall(f[1]):.2f} {g:.2f} x{q:.2f}' for f, z, g, q in zip(FLOORS, fZ, fgap, FS)))
    for t in np.arange(0, 30.01, 1.25):
        L, n0, G, d, r = frame(t); print(round(float(t), 2), 'sheets', len(L), 'first', n0, 'drops', len(d), 'ripples', len(r), 'finite', all(np.isfinite(x).all() for x in (L, G, d, r)))
