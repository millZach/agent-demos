"""The shaft of clocks: every tick at the moment its own pendulum crosses the middle, unwinding with gravity; the strike at 33.0; the watch."""
from core import *

PART = sys.argv[1] if len(sys.argv) > 1 else 'a'
B = Bus('clocks' + PART); r = rng('clocks', PART); END = tl.B['stop']
G = np.maximum(np.interp(FT, [0, 24.0, 28.5, 30.2, 33.0, 33.05, 40], [1, 1, .22, 0, 0, 1, 1]), 0); RATE = np.sqrt(G); PH = np.concatenate([[0], np.cumsum(RATE[:-1])]) / FPS

# real ticks, cut out one by one: (recording, from, to, cleaning)
SRC = dict(longcase=[(797574, 21, 78, .6), (609763, 1, 23, .8)], regulator=[(657259, 6, 56, 1.0), (657255, 40, 64, 1.0)], bracket=[(323626, 0, 13.4, .8), (48413, 0, 44, .8)], skeleton=[(376193, 1, 40, .5), (670889, 3, 27, 1.0)],
           lantern=[(539880, 1, 28, .6), (584890, 1, 20, .8)], painted=[(223131, 1, 31, 1.0), (164080, 5, 58, 1.0)], hooded=[(658589, 0, 7, .8), (657255, 80, 98, 1.0)], carriage=[(171043, 2, 40, 1.0)], dial=[(813355, 1, 43, 1.0), (164080, 5, 58, 1.0)], tower=[(722593, 60, 120, .8)], watch=[(275802, 0, 3.9, 0), (171043, 45, 110, 1.0)])
LIB = {}
def ticks(kind):
    if kind not in LIB:
        LIB[kind] = []
        for i, a, b, c in SRC[kind]:
            h = hits(i, a, b, 0.17 if kind in ('carriage', 'watch', 'skeleton') else 0.3); h = [h[k] for k in np.linspace(0, len(h) - 1, min(len(h), 26)).astype(int)]; S = []
            for t in h:
                x = rec(i, t - 0.003, 0.17 if kind in ('carriage', 'watch') else 0.26, clean=c, lo=90, fo=0.07, fi=0.0015); m = np.abs(x).max()
                if m < 1e-4: continue
                s = first(np.c_[x, x], .62) / SR - .003       # the recording may click softly first: line up the beat itself
                if abs(s) > .0012: x = rec(i, t - .003 + s, len(x) / SR, clean=c, lo=90, fo=.07, fi=.0015); m = np.abs(x).max()
                S.append(x / m)
            LIB[kind].append(S)
    return LIB[kind]


KIND = dict(CLK_longcase='longcase', CLK_regulator='regulator', CLK_bracket='bracket', CLK_skeleton='skeleton', CLK_lantern='lantern', CLK_painted='painted', CLK_hooded='hooded', CLK_carriage='carriage', CLK_english='dial', CLK_tavern='dial')
LEVEL = dict(longcase=-6, regulator=-9, bracket=-12, skeleton=-14, lantern=-10, painted=-11, hooded=-10, carriage=-19, dial=-13)
BODY = dict(longcase=(104, .12, .3), regulator=(140, .1, .3), hooded=(170, .09, .28), lantern=(310, .07, .22), painted=(230, .06, .2), bracket=(260, .06, .2), dial=(290, .05, .15), skeleton=(480, .03, .08), carriage=(700, .02, .05))


def crossings(p):
    a = np.array(p['a']); f0, st = p['f0'], p['step']; n = int(4.4 * FPS / st); c = (a[:n].max() + a[:n].min()) / 2; s = a - c; k = np.where((s[:-1] < 0) != (s[1:] < 0))[0]
    return [((f0 + (i + s[i] / (s[i] - s[i + 1])) * st) / FPS, bool(s[i + 1] > 0)) for i in k]


clk = []
for p in SCENE['pend']:
    n = p['name']; kind = next(v for k, v in KIND.items() if n.startswith(k)); clk.append(dict(kind=kind, p=p['p'], x=crossings(p), name=n))
have = {tuple(np.round(c['p'], 1)) for c in clk}
for n, p, _ in SCENE['static']:            # clocks whose movement cannot be seen still run by the same gravity
    k = next((v for q, v in KIND.items() if n.startswith(q)), None)
    if k in ('carriage', 'dial') and p[2] < -38:
        T_ = {'carriage': 0.2, 'dial': 0.52}[k] * r.uniform(.92, 1.08); ph = np.arange(PH[f0] if (f0 := int(19 * FPS)) else 0, PH[int(END * FPS)], T_) + r.uniform(0, T_); clk.append(dict(kind=k, p=[p[0] * .93, p[1] * .93, p[2] + .1], x=[(float(np.interp(q, PH[:int(END * FPS) + 1] + 1e-9 * np.arange(int(END * FPS) + 1), FT[:int(END * FPS) + 1])), bool(j % 2)) for j, q in enumerate(ph) if q < PH[int(END * FPS)]], name=n))
eye = lambda t: np.array([np.interp(t, FT, CAMP[:, k]) for k in range(3)])
near_end = sorted(clk, key=lambda c: np.linalg.norm(eye(29.8) - np.array(c['p'])))
rank = {id(c): k for k, c in enumerate(near_end)}
nt = 0; last = []; PC = np.array([c['p'] for c in clk]); ID = {id(c): k for k, c in enumerate(clk)}
def order(c, t): d = ((PC - eye(max(t, 26.5 if t > 26.5 else t)) - np.array([0, 0, -.25])) ** 2).sum(1); return int((d < d[ID[id(c)]]).sum())
for c in clk if PART == 'a' else []:
    k = c['kind']; L = ticks(k); S = L[r.integers(len(L))]; pitch = r.uniform(.84, 1.16); lv = LEVEL[k] + r.uniform(-3, 3); f, d, am = BODY[k]; f *= r.uniform(.85, 1.2); tone = r.uniform(-4, 4); lame = r.uniform(0.0, 0.012); pick = r.permutation(len(S)); j = r.integers(99)
    for t, side in c['x']:
        if not 20.6 < t < 29.96: continue
        dist = np.linalg.norm(eye(t) - np.array(c['p'])); most = np.interp(t, [22.5, 24.5, 26.5, 28.3, 29.6], [250, 110, 45, 14, 4])
        if dist > 5.5: continue
        g = np.interp(t, FT, RATE); far = min(1, max(0, order(c, t) - most) / (3 + .25 * most)) * 40 + 9 * np.log2(max(1, dist / 1.75))      # fewer and fewer are left; far ones sink into the room
        vis = curve([(20.6, -26), (21.6, -14), (22.4, -5), (23.0, 0), (40, 0)], np.array([t]))[0]; lvl = lv + vis - min(40, far) - 5 * (1 - g) + r.normal(0, 1.3)
        if lvl - 20 * np.log10(max(dist, .3)) < -42: continue
        j += 1; x = S[pick[(2 * j + side) % len(S)]]; rt = pitch * (1.035 if side else .965) * (0.86 + .14 * g) * (1 + r.normal(0, .006)); n = int(len(x) / rt); x = np.interp(np.arange(n) * rt, np.arange(len(x)), x)
        x = peak_eq(x, 2600 * rt, .7, tone + r.normal(0, 1.2) - 4 * (1 - g)); b = modal(r, [f * rt, f * 2.31 * rt, f * 3.9 * rt], [d, d * .6, d * .4], [1, .5, .3], .3, .0015, .01) * am * r.uniform(.6, 1.2)
        y = np.zeros(max(len(x), len(b))); y[:len(x)] += x; y[int(.003 * SR):][:len(b)] += b[:len(y) - int(.003 * SR)]
        B.at(y, t + (lame if side else 0), lvl, pos=c['p'], send=-13 + 5 * (1 - g), lead=0.003, tag='tick'); nt += 1; last.append((t, dist, k))
print('ticks', nt, 'clocks', len(clk), 'last', [(round(a, 2), round(b, 1), c) for a, b, c in sorted(last)[-6:]], flush=True)

if PART == 'a': B.save(); sys.exit()
# the last tick, 30.20: the nearest tall clock. a heavy, tired tick that is allowed to ring in the wood
lc = min((c for c in clk if c['kind'] in ('longcase', 'regulator')), key=lambda c: np.linalg.norm(eye(END) - np.array(c['p']))); x = pk(rec(722593, hits(722593, 60, 70)[2] - .003, .5, clean=.8, lo=60, fo=.2, fi=.0015, rate=.92), 0); y = pk(ticks('longcase')[0][4], 0)
z = np.zeros(int(1.2 * SR)); z[:len(y)] += y * .8; z[:len(x)] += .55 * x; z[int(.002 * SR):] += modal(r, [88, 203, 341, 517], [.5, .34, .22, .15], [.38, .30, .2, .1], 1.2, .002)[:len(z) - int(.002 * SR)]
B.at(z, END, -6.5, pos=lc['p'], send=-7, lead=.003, tag='last tick'); print('last tick', lc['name'], np.round(rel([END], np.array([lc['p']]))[0], 2))


# ---------------------------------------------------------------- bells
PITCH = 146.0   # D of the music
def bell(i, a, d, tune, tau=None, snap=True, clean=.5):
    """a real clock bell, retuned so its strongest tone falls on a note of the music"""
    x = rec(i, a, d, clean=clean, lo=70, snap=snap, fo=.3, fi=.001); n = min(len(x), SR); F = np.abs(np.fft.rfft(x[600:n] * np.hanning(n - 600), 4 * SR)); f = np.fft.rfftfreq(4 * SR, 1 / SR); f0 = f[np.argmax(F * (f > 150) * (f < 3000))]
    rt = tune / f0; rt = rt / 2 ** round(np.log2(rt)); m = int(len(x) / rt); x = np.interp(np.arange(m) * rt, np.arange(len(x)), x); x = pk(x, 0)
    if tau: x = x * np.exp(-np.arange(len(x)) / SR / tau)
    return fade(x, .0008, .2), .004 / rt
def pos_near(t, kinds, k=0, up=0.3):
    e = eye(t); c = sorted((c for c in clk if c['kind'] in kinds), key=lambda c: np.linalg.norm(e - np.array(c['p'])))[k]; return np.array(c['p']) + [0, 0, up]
BELLS = [(347139, .85, 6), (234268, 7.55, 1.6), (609763, 27.6, 2.4), (658589, 8.95, 1.5), (626162, 2.27, .85), (683106, 17.4, 1.5)]
# half-hearted chimes that never finish: the hammer train runs, one or two strokes, and no strength for the next
def train(t0, n, dt0, grow, pos, g):
    t = t0; S = ticks('carriage')[0]
    for k in range(n): B.at(S[k % len(S)] * .6 + .0 , t, g - 1.1 * k + r.normal(0, 1.5), pos=pos, send=-12, lead=.003); t += dt0 * grow ** k
CH = [(24.35, 0, [(0, 9 / 8 * 4, 0), (.62, 1 * 4, -2.5)], ('bracket', 'lantern'), 0, -15), (25.95, 1, [(0, 3 / 2 * 2, 0), (.93, 9 / 8 * 2, -4), (2.15, 4 / 3 * 2, -11)], ('longcase',), 1, -13), (27.55, 4, [(0, 5 / 4 * 4, 0)], ('lantern', 'bracket'), 1, -17), (28.72, 3, [(0, 1.0 * 2, 0)], ('longcase', 'regulator'), 0, -18)]
for t, b, notes, kinds, k, g in CH:
    p = pos_near(t, kinds, k); train(t - .42, 9, .03, 1.18, p, g - 9)
    for dt, q, dg in notes:
        i, a, d = BELLS[b]; x, l = bell(i, a, d, PITCH * q, tau=.8 if d > 2 else .6); x = bp(x, None, 6000 if dg > -5 else 2200, 1); B.at(x, t + dt, g + 3 + dg, pos=p, send=-9, lead=l, tag=f'chime')
x, l = bell(347139, .85, 3, PITCH * 6, tau=.10); B.at(bp(x, None, 1800, 1), 29.42, -22, pos=pos_near(29.4, ('bracket', 'lantern'), 0), send=-8, lead=l, tag='chime stops')     # a hammer that only touches

# 33.00: all of them at once, and she is already falling away from it
q = [1, 3 / 2, 2, 9 / 4, 3, 5 / 2, 4, 9 / 2, 5, 6, 8]; e = eye(33.0); C = sorted(clk, key=lambda c: np.linalg.norm(e - np.array(c['p'])))[:44]
for k, c in enumerate(C):
    i, a, d = BELLS[k % 6]; x, l = bell(i, a, d, PITCH * q[(k * 4 + k // 11) % 11] * (1 + r.normal(0, .0025)), tau=r.uniform(.28, .6)); off = 0 if k < 8 else abs(r.normal(0, .010))
    B.at(x, 33.0 + off, -9.5 + r.uniform(-4, 1.5) - (0 if k < 22 else 4), pos=c['p'], send=-8, lead=l, tag='strike' if k == 0 else None)
    S = ticks(c['kind'])[0]; B.at(S[k % len(S)], 33.0 + off * .5, -6 + r.uniform(-5, 1), pos=c['p'], send=-12, lead=.003)
for k in range(5): y = modal(r, [73 * u for u in (1, 2.02, 3.4, 5.1)], [.7, .5, .3, .2], [1, .7, .4, .2], 1.0, .002, .01); B.at(y, 33.0, -20, pos=C[k]['p'], send=-12)
# then they start again, wildly, above her and gone within a second
for c in C[:30]:
    S = ticks(c['kind'])[0]; t = 33.12 + r.uniform(0, .3)
    while t < 34.3: B.at(S[r.integers(len(S))], t, -13 + r.normal(0, 2) - 9 * (t - 33.1), pos=c['p'], send=-12, lead=.003); t += r.uniform(.22, .7)

# the watch: five ticks a second, bright and small. it drops past her in the first seconds, and lies in the leaves at the end
W = ticks('watch')[0]; W2 = ticks('watch')[1]
wp = next(p for n, p, _ in SCENE['static'] if n.startswith('CLK_pocketwatch_L')); H = np.array([(0.0, 0.33, 0.20, 1.6), (1.0, 0.30, 0.16, 0.62), (2.0, 0.27, 0.30, -0.2), (3.0, 0.3, 0.6, -2.0)])
def watch(t, k):
    a = W[(k * 5 + r.integers(3)) % len(W)]; b = W2[r.integers(len(W2))]; n = max(len(a), len(b)); y = np.zeros(n); rt = (1.0 if k % 2 else .955) * (1 + r.normal(0, .004)); a = np.interp(np.arange(int(len(a) / rt)) * rt, np.arange(len(a)), a)[:n]; y[:len(a)] += a; y[:len(b)] += .5 * b * r.uniform(.6, 1.2)
    y += .22 * np.pad(modal(r, [3150, 5230, 8100], [.05, .035, .02], [1, .7, .4], .1, .0003, .003), (0, n))[:n]; return bp(pk(y, 0), 350, 15000)
ctilt = np.radians(-tl.YAW[0][1])
for k in range(3, 14): t = k * .2; B.at(watch(t, k), t, -24 + r.normal(0, .8), path=(FT[:200], CAMP[:200] + np.c_[tuple(np.interp(FT[:200], H[:, 0], H[:, q]) for q in (1, 2, 3))]), send=-16, lead=.003)
for k in range(int(35.8 * 5), 200):
    t = k * .2; g = np.interp(t, [35.8, 36.6, 37.6, 40], [-20, -12.5, -8.0, -4.5]); B.at(watch(t, k), t, g + r.normal(0, .7) + (.8 if k % 2 else 0), pos=wp, send=-17, lead=.003, tag='watch', ref=.55)
B.save()
