"""Things: cloth, earth, wood, the jar, lamps, leather, paper, glass and brass, the landing, chains, a drop, somebody's feet."""
import sys
from core import *

PART = sys.argv[1] if len(sys.argv) > 1 else 'a'
B = Bus('foley' + PART); r = rng('foley', PART); S = SCENE['static']; P = GLOW['P'].astype(float); E = GLOW['E']; LT = FT
cat = lambda *a: np.concatenate(a)


def cloth(i, a, d, lo=140, hi=None, clean=0, rate=1.0): return rms(rec(i, a, d, lo=lo, hi=hi, clean=clean, rate=rate, fi=.05, fo=.08), -20)
def rub(r, d, lo=900, hi=5200, rough=.011, g=-20):
    """skin or cotton along something smooth: noise that catches and slips"""
    n = int(d * SR); e = np.sin(np.pi * np.clip(np.arange(n) / n, 0, 1)) ** .8 * np.exp(.55 * smnoise(r, n, rough) + .35 * smnoise(r, n, .05)); c = np.interp(np.arange(n), [0, n * .5, n], [.85, 1.2, .9]); return pk(tv(noise(r, n), lambda f, t: np.exp(-.5 * (np.log2((f[None] + 1) / (np.sqrt(lo * hi) * np.interp(t, np.arange(n) / SR, c)[:, None])) / (np.log2(hi / lo) / 2.6)) ** 2)) * e, g)


if PART == 'a':
    # ---- 0 to 6: sleeves in the wind, crumbs of earth, roots
    for x, i, a, rt, hd in ((-.30, 701647, .3, .92, -.30), (.30, 701647, 5.2, 1.0, .30)):
        y = cloth(i, a, 4.8, 170, 9000, rate=rt); t = np.arange(len(y)) / SR; y = peak_eq(y, 260, .8, -4) * np.clip((speed(t) / 1.9) ** 1.7, .1, 1.3) * curve([(0, .8), (2.4, 1), (3.4, .55), (4.8, 0)], t); B.at(y * curve([(0, .5), (1.6, 1), (5, 1)], t), 0, -3.5, head=(np.array([0, 2.7, 4.8]), np.array([[hd, .42, .15], [hd, .42, .1], [hd * 1.2, .3, -.35]])), send=-14, ref=.5)
    y = cloth(448975, 9.0, 4.4, 60, 1500); t = np.arange(len(y)) / SR; B.at(y * np.clip((speed(t) / 1.9) ** 2, .05, 1.2) * curve([(0, .6), (2.6, 1), (4.4, 0)], t), 0, -8, head=(0, -.1, -.6), send=-14, ref=.6)
    G = [h for h in hits(675728, .5, 27, .09, 3.5)]; g2 = hits(569745, .2, 3.2, .08, 3)
    for k in range(70):
        t = .15 + 5.2 * (k / 70) ** 1.25 + r.uniform(0, .12); a = r.uniform(0, 6.28); w = r.random() < .3; i, h = (569745, g2[r.integers(len(g2))]) if w else (675728, G[r.integers(len(G))]); y = pk(rec(i, h - .003, r.uniform(.07, .2), lo=250, clean=.6, rate=r.uniform(.8, 1.5), fi=.0015, fo=.05), 0)
        B.at(y, t, -23 - abs(r.normal(0, 5)) - (0 if t < 3.5 else 5), head=(.75 * np.cos(a), .75 * np.sin(a), r.uniform(-.5, .6)), send=-9, lead=.003, ref=.6)
    # a clod comes loose with the first movement; soil runs down the wall
    for t, a, d, g in ((.12, .7, 1.1, -19), (1.35, 2.3, 1.3, -23), (3.2, 6.0, 1.0, -26)): B.at(pk(rec(675728, a, d, lo=160, clean=.7, fi=.08, fo=.4), 0), t, g, head=(r.uniform(-.7, .7), .3, .3), send=-9)
    for n_, p, _ in S:
        if n_.startswith('ERT_root'):
            t = passes(p[2])
            if .5 < t < 5.5: y = pk(rec(734627, r.uniform(1, 7), .5, lo=500, clean=.8, rate=.8, fi=.12, fo=.25), 0); B.at(y, t, -29 + r.uniform(-4, 1), pos=[p[0] * .8, p[1] * .8, p[2]], send=-10, lead=.2)
    # ---- wood: crooked shelves give a little as she sinks past them
    CR = [(618085, .06, .55), (618084, .12, .8), (618083, .0, .55), (618085, 1.15, .5), (545551, 48.0, 1.1), (618084, .95, .7), (545551, 65.2, 1.2), (590171, .1, .6)]
    for k, (t, ps, g) in enumerate([(3.45, (-1.3, .9, .4), -21), (4.25, (1.2, .7, -.2), -20), (5.0, (-1.0, 1.1, .1), -23), (5.95, (1.25, .5, .3), -21), (6.75, (-1.2, .3, -.2), -26), (8.75, (1.1, -.8, .7), -29), (10.45, (-1.2, .8, .5), -28), (11.55, (.9, 1.0, .6), -21)]):
        i, a, d = CR[k]; B.at(pk(rec(i, a, d, lo=110, clean=.7, rate=r.uniform(.78, .95), fi=.03, fo=.15), 0), t, g, head=ps, send=-8, tag='creak', lead=.0)
    # the ring of the ceiling she sinks through: old timber takes up the load
    B.at(pk(rec(618085, 1.14, .6, lo=60, clean=.6, rate=.55, fi=.04, fo=.3), 0), passes(-14.25) - .25, -10, head=(1.2, .6, .1), send=0); B.at(pk(rec(618084, .95, .75, lo=60, clean=.6, rate=.5, fi=.04, fo=.4), 0), passes(-14.25) + .22, -13, head=(-1.3, .4, .6), send=2)
    # a cup trembles on its saucer, and settles
    q = hits(391497, 12.8, 15, .05, 2.5) + hits(391497, 4.2, 7.9, .05, 3); t = 5.12; k = 0
    while t < 6.2: y = pk(rec(391497, q[k % len(q)] - .002, .13, lo=500, rate=r.uniform(.97, 1.03), fi=.001, fo=.06), 0); B.at(y, t, -25 - 9 * (t - 5.12) + 5 * np.sin((t - 5.1) * 9) + r.normal(0, 2), pos=None, head=(.95, .75, -.1 + .5 * (t - 5.1)), send=-10, lead=.002, tag='cup' if k == 0 else None); t += .052 * (1 + .55 * (t - 5.12)) + r.uniform(0, .02); k += 1
    # ---- the lamp at her left ear, then the others
    BR = hits(516739, 2, 9.3, .1, 3); WK = hits(680476, 3, 60, .2, 4)
    def flame(j, t0, t1, g, seed):
        q = rng('flame', seed); n = int((t1 - t0) * SR); f = .22 + np.clip(.45 * smnoise(q, n, .045) + .5 * smnoise(q, n, .16) + .3, 0, 3) ** 1.5; y = bp(noise(q, n), 70, 420, 1) * f + .10 * bp(noise(q, n), 900, 4200, 1) * f ** 2; y = fade(rms(y, -20) * curve([(0, 1), (27.5, 1), (29.6, 0), (40, 0)], t0 + np.arange(n) / SR), .4, .4); B.at(y, t0, g, path=(LT, P[j]), send=-14, ref=.5)
        t = t0 + q.uniform(.2, .9)
        while t < min(t1 - .2, 29.0):       # soot in the wick, and the hot chimney ticking in its brass gallery
            if q.random() < .55 and WK: y = pk(rec(680476, WK[q.integers(len(WK))] - .002, .06, lo=700, fi=.001, fo=.03), 0); B.at(y, t, g - 13 + q.normal(0, 3), path=(LT, P[j]), send=-12, lead=.002, ref=.5)
            else: B.at(pk(rec(516739, BR[q.integers(len(BR))] - .003, q.uniform(.08, .22), lo=450, clean=.8, rate=q.uniform(.95, 1.3), fi=.0015, fo=.06), 0), t, g - 7 + q.normal(0, 3), path=(LT, P[j]), send=-10, lead=.003, ref=.5)
            t += q.exponential(.75) + .12
    flame(0, 3.6, 18.5, -22, 0); flame(1, 6.0, 17.0, -26, 1); flame(3, 22.4, 30.0, -20, 3); flame(4, 23.2, 30.0, -20, 4); flame(5, 23.0, 30.2, -19, 5)

    # ---- the jar. everything here is small, close and exact
    J = (.09, .46, -.16)
    B.at(rub(r, .5, 700, 3800, .02), 6.45, -11, head=(.2, .3, -.3), send=-16, ref=.5)                       # the sleeve as the arm goes out
    y = cat(puff(r, .07, 160, 900, .002, .014)); y = pk(y, 0); B.at(y, 7.10, -13, head=(J[0] + .05, .52, -.1), send=-12, lead=.001, tag='jar: fingers', ref=.5); B.at(pk(puff(r, .05, 200, 1300, .0015, .009), 0), 7.135, -17, head=(J[0] - .04, .52, -.1), send=-12, lead=.001, ref=.5)
    ringj = modal(r, [612, 1290, 2140, 3370, 4710], [.09, .07, .05, .035, .02], [1, .6, .5, .25, .12], .2, .0012); B.at(pk(ringj, 0), 7.102, -24, head=J, send=-12, ref=.5); B.at(rub(r, .16, 1500, 6500, .006), 7.115, -9, head=J, send=-14, ref=.5)
    y = rec(839346, 3.80, .36, lo=240, clean=.9, fi=.010, fo=.16, rate=1.15); y = peak_eq(peak_eq(y, 300, 1.2, -9), 2600, .8, 7); B.at(pk(y, 0), 7.30, -19, head=J, send=-10, lead=.030, tag='jar: off the shelf', ref=.5); B.at(pk(rec(874903, hit(874903, 6.35) - .003, .16, lo=150, clean=.8, fi=.0015, fo=.08), 0), 7.30, -18, head=J, send=-10, lead=.003, ref=.5)
    for t, d, g in ((7.62, .3, -13), (8.28, .42, -8), (8.62, .22, -12), (8.98, .36, -9), (9.42, .3, -12)): B.at(rub(r, d, 1300, 6000, .007), t, g, head=(J[0] + r.uniform(-.05, .05), .38, -.16), send=-18, ref=.42)      # the thumb over the label: paper on glaze
    B.at(pk(rec(320913, 40.2, .35, lo=1200, fi=.05, fo=.15), 0), 8.45, -31, head=J, send=-18, ref=.5); B.at(rub(r, .55, 600, 3300, .02), 9.62, -14, head=(.22, .3, -.25), send=-16, ref=.5)
    # tipped towards her: the inside of the jar opens to her face like a shell. air resonance falls as the mouth is covered by nothing but her
    n = int(1.3 * SR); t = np.arange(n) / SR; o = smooth01((t - .15) / .5) * (1 - smooth01((t - .80) / .42)); fr = 322 + 9 * o; y = np.zeros(n); w = noise(r, n)
    y = tv(w, lambda f, tt: sum(a / np.sqrt(1 + ((f[None] - m * np.interp(tt, t, fr)[:, None]) / (b)) ** 2) ** 1.6 for m, a, b in ((1, 1, 34), (3.15, .22, 120), (5.2, .10, 260), (7.4, .05, 420)))) * o * np.exp(.22 * smnoise(r, n, .07)); B.at(fade(rms(y, -20), .02, .05), 9.55, -23.0, head=(.03, .3, -.1), send=-20, tag=None, ref=.4); B.ev.append(('jar: hollow', 9.70))
    B.at(pk(modal(r, [330, 1010, 1660], [.16, .08, .05], [1, .4, .2], .3, .004), 0), 9.98, -31, head=(.03, .3, -.1), send=-18, ref=.4)       # a nail touches the empty side
    # set down in the cupboard: foot of the jar, its edge first, on dry boards in a box
    def box(y): y = np.pad(y, (0, 4000)); return y + 1.1 * peak_eq(bp(y, 90, 1800, 1), 182, 5, 9) * .5 + .35 * np.pad(y, (int(.0031 * SR), 0))[:len(y)] + .22 * np.pad(bp(y, None, 3000, 1), (int(.0052 * SR), 0))[:len(y)]
    C = (.12, .56, -.22); y = box(pk(rec(133893, hit(133893, 21.5) - .003, .3, lo=70, clean=.7, fi=.001, fo=.12), 0)); B.at(pk(y, 0), 10.80, -10.5, head=C, send=-13, lead=first(np.c_[y, y], .4) / SR, tag='jar: set down', ref=.55)
    y = box(pk(rec(839346, hit(839346, 6.45) - .003, .22, lo=70, clean=.7, fi=.001, fo=.1), 0)); B.at(pk(y, 0), 10.845, -16, head=C, send=-13, lead=.003, ref=.55); B.at(pk(modal(r, [598, 1262, 2105, 3340], [.12, .08, .05, .03], [1, .55, .4, .2], .25, .0008), 0), 10.80, -23, head=C, send=-13, ref=.55)
    B.at(pk(box(rec(264757, 53.0, .22, lo=120, clean=.9, fi=.02, fo=.1)), 0), 10.92, -23, head=C, send=-13, ref=.55)
    B.at(pk(puff(r, .06, 500, 3800, .002, .010), 0), 11.22, -21, head=C, send=-14, lead=.002, tag='jar: let go', ref=.5); B.at(rub(r, .2, 1500, 6000, .006), 11.13, -16, head=C, send=-14, ref=.5); B.at(pk(box(modal(r, [598, 1262, 190], [.06, .05, .05], [.6, .3, 1], .15, .001)), 0), 11.235, -27, head=C, send=-13, ref=.5)
    B.at(rub(r, .7, 500, 3000, .022), 11.28, -13, head=(.25, .3, -.35), send=-15, ref=.5)

if PART == 'b':
    # ---- the dress: heavy cotton filling and emptying over her boots
    for i, a, g, hd, rt in ((701647, 0.2, -8.5, (-.35, .15, -.75), .72), (448975, 14.6, -11.5, (.35, .2, -.85), .85), (448975, 1.0, -15, (0, -.2, -.9), .8), (701647, 7.4, -11, (.3, .35, -.7), .78)):
        d = min(9.2, {701647: 13.0, 448975: 22.5}[i] - a) ; y = cloth(i, a, d / rt * rt - .05, 55, 6500, rate=rt); t = np.arange(len(y)) / SR; T0 = 12.0 if a < 5 else 12.3; lev = np.clip((speed(T0 + t) / 2.1) ** 1.6, .05, 1.6) * curve([(0, 0), (.9, .7), (2, 1), (4.6, .9), (5.6, .45), (10.5, .28), (12, 0), (14, 0)], t); y = np.tanh(y * 3.2) / 3.2; B.at(fade(y * lev, .1, .5), T0, g - 2, head=hd, send=-19, ref=.75)
    for t, a, g in ((13.55, .95, -22), (14.9, 6.35, -24), (15.8, 7.4, -23), (16.5, 2.4, -26)): B.at(pk(rec(536187, a, .55, lo=140, clean=.6, rate=.85, fi=.03, fo=.15), 0), t, g, head=(r.uniform(-.15, .15), .25, -1.0), send=-10)      # boots
    # paper: pages turn in open books that nobody holds
    for t, a, d, g in ((13.1, 4.3, 1.3, -25), (14.35, 34.2, 1.2, -22), (15.35, 21.3, 1.7, -25), (16.7, 16.4, 1.4, -23), (17.9, 32.0, 1.0, -26), (19.0, 8.2, 1.5, -21), (20.0, 36.8, 1.2, -18), (20.75, 29.4, 1.1, -17), (21.4, 11.0, 1.0, -18)):
        a_ = r.uniform(0, 6.28); e = np.array([np.interp(t + .4, FT, CAMP[:, k]) for k in range(3)]); B.at(pk(rec(734547, a, d, lo=260, rate=r.uniform(.85, 1.1), fi=.1, fo=.35), 0), t, g, pos=e + [1.7 * np.cos(a_), 1.7 * np.sin(a_), -.2 if t > 18.5 else -1.2], send=-6)
    # far lamp chimneys: glass that has been warm for a hundred years, touched by the wind of the fall. each at its own lamp
    act = [j for j in range(7, len(P)) if (np.ptp(P[j, 720:1300], 0).max() > .5)]; F0 = {j: r.uniform(1450, 3900) for j in act}; WG = [(193823, 26.2), (193823, 28.1), (193823, 29.1), (193823, 30.7), (193823, 42.9), (193823, 47.0), (193823, 49.4)]
    t = 12.35; k = 0
    while t < 21.8 and act:
        i = int(t * FPS); c = np.array(act); d = np.linalg.norm(P[c, i] - CAMP[i], axis=1); c = c[(E[c, i] > 0) & (d < 11)]
        if len(c):
            j = c[r.integers(len(c))]
            if k % 4 == 3: w = WG[r.integers(len(WG))]; y = pk(rec(w[0], hit(*w) - .003, .9, lo=700, clean=.7, rate=r.uniform(.8, 1.5), fi=.001, fo=.5), 0)
            else: y = pk(glass(r, F0[j], r.uniform(.5, 1.3), r.uniform(.4, 1), .55), 0)
            B.at(y, t, -18 + r.normal(0, 2.4), path=(LT, P[j]), send=1, lead=.003, ref=1.6); k += 1
        t += r.exponential(np.interp(t, [12.3, 14, 17, 19, 21.8], [.42, .30, .24, .22, .4])) + .03

    # ---- 33.0: weight. lamps blown out one after another, brass and glass falling with her
    ALL = [j for j in range(len(P)) if E[j].max() > 0]; outs = []
    for j in ALL:
        l = np.nonzero(E[j] > E[j].max() * .05)[0][-1]
        if 33.03 * FPS < l < 35.3 * FPS: outs.append((l / FPS, j))
    cs = hits(204531, .3, 9.3, .25, 3)
    for k, (t, j) in enumerate(sorted(outs)):
        t = t - .05; d = float(np.linalg.norm(P[j, int(t * FPS)] - CAMP[int(t * FPS)])); q = rng('out', j); y = puff(q, .3, 85, q.uniform(300, 520), .007, q.uniform(.032, .055)); y = pk(y, 0); n = len(y); fl = np.clip(smnoise(q, n, .012), -.8, 2); y = y * (1 + .5 * fl); y += .11 * np.pad(pk(puff(q, .16, 1200, 5200, .012, .035), 0), (int(.012 * SR), n))[:n]     # the flame lets go, then the wick breathes
        B.at(pk(y, 0), t, -5.5 + q.normal(0, 1.2), path=(LT, P[j]), send=-8, lead=.006, tag='lamp out', ref=1.15)
        if k % 2 == 0: B.at(pk(rec(204531, cs[k % len(cs)] - .01, .22, lo=80, fi=.004, fo=.1), 0), t, -13, path=(LT, P[j]), send=-10, lead=.01, ref=1.1)
        if q.random() < .75: B.at(pk(glass(q, q.uniform(1700, 4200), .35, .3, .7), 0), t + q.uniform(.03, .12), -17 + q.normal(0, 3), path=(LT, P[j]), send=-7, ref=1.1)
    print('lamps out', len(outs), [round(t, 2) for t, j in sorted(outs)][:40])
    LN = hits(516740, 6.8, 12.5, .12, 4) + hits(516740, 17, 20.3, .12, 4); TC = hits(391497, .1, 11, .15, 4); MG = hits(874903, 5, 60, .3, 5); t = 33.04
    while t < 35.3:       # what hung in the air falls too, a little slower: it goes up past her
        q = r.random(); i, h, d = (516740, LN[r.integers(len(LN))], .28) if q < .55 else (391497, TC[r.integers(len(TC))], .3) if q < .8 else (874903, MG[r.integers(len(MG))], .18); a = r.uniform(0, 6.28); R_ = r.uniform(.5, 1.5); e = np.array([np.interp(t, FT, CAMP[:, k]) for k in range(3)]); tt = np.linspace(-.1, .6, 8); up = r.uniform(-.5, .6) + tt * r.uniform(.4, 1.4) * speed(t) * .4
        B.at(pk(rec(i, h - .003, d, lo=220, clean=.5, rate=r.uniform(.8, 1.15), fi=.001, fo=.1), 0), t, -16 + r.normal(0, 3), head=(t + tt, np.c_[np.full(8, R_ * np.cos(a)), np.full(8, R_ * np.sin(a)), up]), send=-7, lead=.003, ref=.9); t += r.exponential(.075) + .02
    for a, g in ((.3, .5), (5.4, -1.5)):      # dress and sleeves torn upwards
        y = cloth(701647, a, 2.44, 90, 9000, rate=1.25 if a < 1 else 1.1); y = y[:int(2.40 * SR)]; t = np.arange(len(y)) / SR; y = y * curve([(0, 1), (2.26, 1), (2.36, .3), (2.41, .2)], t); B.at(fade(y * np.clip((speed(33.0 + t) / 5) ** 1.5, 0, 1.6), .02, .02), 33.0, g - 4.5, head=(-.3 if a < 1 else .3, .15, -.35), send=-12, ref=.5)
    B.at(pk(fade(rec(320913, 7.0, 1.3, lo=500, ch='m', fi=.2, fo=.5), .2, .5), 0), 33.1, -17, head=(np.array([33, 34.4]), np.array([[-.5, .8, -.2], [-.8, .5, 1.6]])), send=-8, ref=.8)

if PART == 'c':
    L0 = tl.B['thump']; q = r
    # ---- 35.40: the landing. air pressed out of a deep heap, her body, twigs under it, then the leaves close over
    n = int(.55 * SR); t = np.arange(n) / SR; ph = 2 * np.pi * np.cumsum(43 + 52 * np.exp(-t / .030)) / SR; body = np.sin(ph) * np.exp(-t / .085) * (1 - np.exp(-t / .0012)); flesh = puff(q, .55, 70, 420, .0015, .038) ; flesh = pk(flesh, -4); B.add(pk(body + 1.3 * flesh, 0), L0, -3.5, -13); B.ev.append(('landing', L0, L0 - .003 + first(np.c_[pk(body + 1.3 * flesh, 0)] * [1, 1]) / SR + .003, 0.0))
    y = rec(504626, hit(504626, .43) - .003, .7, lo=45, hi=9000, ch='s', fi=.001, fo=.3); B.add(pk(y, 0), L0 - .003, 1, -12); y = rec(455536, hit(455536, 13.55) - .003, .6, lo=40, ch='s', fi=.001, fo=.3); B.add(pk(y, 0), L0 - .003, -1, -13)
    # leaves: real crunches in several layers, each at another place around her
    LV = [(398267, 16.25, .7), (398267, 8.2, .8), (861414, 11.2, .6), (861414, 1.3, .6), (398267, 21.35, .7), (447731, 2.6, 1.0), (861414, 10.4, .7)]
    for k, (i, a, d) in enumerate(LV): an = k * 2.4; B.at(pk(peak_eq(rec(i, a, d, lo=230, clean=.5, rate=q.uniform(.85, 1.05), fi=.002, fo=.35), 6000, .5, 5), 0), L0 + (.002 if k < 3 else q.uniform(.01, .10)), 1.5 - 1.0 * k, head=(.6 * np.cos(an), .6 * np.sin(an), -.45), send=-13, ref=.75)
    SN = [(552006, x) for x in (.48, 1.95, 3.1, 4.87, 6.1, 8.0, 9.88, 11.0, 13.0, 14.0)] + [(636855, x) for x in (13.25, 9.85, 28.9, 38.75, 40.1, 41.85)] + [(434555, x) for x in (10.5, 31.2, 45.7)]; q.shuffle(SN)
    for k, (i, a) in enumerate(SN): i = int(i); an = q.uniform(0, 6.28); dt = [.0, .013, .031][k] if k < 3 else .02 + .55 * q.beta(1.1, 3.2); B.at(pk(rec(i, hit(i, float(a), .08) - .002, .16, lo=120, clean=.5, rate=q.uniform(.8, 1.25), fi=.0008, fo=.08), 0), L0 + dt, -5 - 13 * dt / .5 + q.normal(0, 2), head=(.55 * np.cos(an), .55 * np.sin(an), -.5), send=-11, lead=.002, ref=.75)
    # the leaves in the picture come down where they come down
    LT_ = hits(344913, 1, 30, .10, 4); LH = hits(836390, 1.5, 18, .5, 3); nl = 0
    for m in SCENE['moving']:
        if not m['name'].startswith('ERT_leaf'): continue
        f = np.array(m['f']); z = np.array(m['z']); mv = np.nonzero(np.abs(np.diff(z)) > .0015)[0]
        if not len(mv) or mv[-1] < 3: continue
        t = f[min(len(f) - 1, mv[-1] + 1)] / FPS; p = [m['x'][-1], m['y'][-1], m['z'][-1]]; nl += 1
        for u in range(q.integers(2, 5)): B.at(pk(rec(344913, LT_[q.integers(len(LT_))] - .002, q.uniform(.03, .1), lo=900, clean=.8, rate=q.uniform(.75, 1.2), fi=.0008, fo=.03), 0), t + (0 if u == 0 else q.uniform(.015, .16)), -21 - 4 * u - 2.0 * max(0, t - 36.4) + q.normal(0, 2.5), pos=p, send=-14, lead=.002, ref=.7)
    for k in range(95):       # and the ones too small to see
        t = 35.62 + 2.5 * q.beta(.8, 2.4); an = q.uniform(0, 6.28); R_ = q.uniform(.35, 1.4); B.at(pk(rec(344913, LT_[q.integers(len(LT_))] - .002, q.uniform(.02, .07), lo=1200, clean=.8, rate=q.uniform(.8, 1.5), fi=.0008, fo=.02), 0), t, -27 - 5 * (t - 35.6) + q.normal(0, 4), head=(R_ * np.cos(an), R_ * np.sin(an), -.45), send=-14, lead=.002, ref=.7)
    print('leaves', nl)
    # ---- 35.50: the lamp. a dull brass weight into leaves, its glass, the flame drowned
    A = P[3, int(35.5 * FPS)]; y = pk(rec(637099, hit(637099, .19) - .003, .5, lo=70, clean=.6, fi=.001, fo=.25), 0); y = y + .5 * np.pad(pk(modal(q, [184, 431, 702, 1130, 1890], [.13, .10, .08, .05, .03], [1, .7, .5, .3, .2], .3, .001, .01), 0), (144, len(y)))[:len(y)]
    B.at(pk(y, 0), 35.50, -5.5, pos=A, send=-10, lead=.003, tag='lamp lands', ref=.75); B.at(pk(rec(861414, 4.0, .4, lo=300, clean=.5, fi=.002, fo=.2), 0), 35.50, -12, pos=A, send=-13, ref=.75); B.at(pk(rec(516740, hit(516740, 15.3) - .003, .4, lo=400, clean=.6, fi=.001, fo=.2), 0), 35.53, -13, pos=A, send=-9, lead=.003, ref=.75)
    for k, dt in enumerate((0.0, .11, .17)): B.at(pk(glass(q, 2350 * (1 + .01 * k), .35, .25, .8), 0), 35.512 + dt, -17 - 4 * k, pos=A, send=-8, ref=.75)
    # it goes on burning, low, leaning in the leaves: ducks at 35.56, steadies, sinks from 36.55, out at 37.8 (the same numbers as the flame in film/build.py)
    kt = [35.44, 35.56, 35.68, 35.88, 36.05, 36.55, 36.80, 36.94, 37.06, 37.24, 37.36, 37.60, 37.82]; kp = [1.5, .50, .62, 1.15, 1.3, 1.2, .90, .62, .74, .42, .46, .14, 0]; n = int(2.40 * SR); t = 35.45 + np.arange(n) / SR; pw = np.interp(t, kt, kp); mv = np.abs(np.gradient(pw, 1 / SR)); mv = gaussian_filter1d(mv, .012 * SR); f = (.35 * pw + .16 * mv) * np.exp(.5 * smnoise(q, n, .03) + .35 * smnoise(q, n, .09))
    y = bp(noise(q, n), 85, 520, 1) * f + .16 * bp(noise(q, n), 1200, 5200, 1) * f ** 1.5; B.at(fade(rms(y, -20), .02, .012), 35.45, -12.5, pos=A, send=-15, ref=.75)
    for t in (36.12, 36.41, 36.87, 37.00, 37.15, 37.30, 37.48): B.at(pk(puff(q, .03, 900, 7000, .0004, .0025), 0), t, -27 + q.normal(0, 2), pos=A, send=-12, ref=.75)
    y = pk(puff(q, .08, 380, 2600, .0006, .006), 0); y = y + .5 * pk(modal(q, [q.uniform(700, 800), 1480], [.02, .012], [1, .5], .08, .0005), 0); B.at(pk(y, 0), 37.62, -20.5, pos=A, send=-9, lead=.001, tag='lamp dies', ref=.75); y = puff(q, 1.1, 700, 5200, .05, .22) * (1 + .3 * smnoise(q, int(1.1 * SR), .03)); B.at(pk(y, 0), 37.60, -27, pos=A, send=-13, ref=.75)
    # ---- 35.52: palms
    for dt, x, a in ((0, -.24, 13.0), (.028, .24, 16.6)): y = rec(398267, a, .5, lo=200, clean=.5, rate=1.05, fi=.0015, fo=.2); k = max(0, first(np.c_[y, y], .5) - 144); B.at(pk(fade(y[k:], .0015, .1), 0), 35.52 + dt, -10, lead=.003, head=(x, .38, -.42), send=-14, ref=.55, tag='palms' if dt == 0 else None); B.at(pk(puff(q, .12, 90, 380, .002, .022), 0), 35.52 + dt, -13, head=(x, .38, -.42), send=-14, ref=.55)
    # weight shifts, then from 36.9 she gets up: leaves slide off her skirt, cotton, one breath
    for t, a, d, g, x, zz in ((36.3, 4.0, .6, -26, .3, -.5), (36.88, 6.6, 1.0, -17, -.3, -.55), (37.3, 9.8, .9, -16, .35, -.6), (37.75, 12.1, .8, -20, -.2, -.75), (38.1, 14.4, .9, -24, .1, -.9)): B.at(pk(rec(836390, a, d, lo=420, clean=.5, rate=q.uniform(.82, 1), fi=.12, fo=.3), 0), t, g - 6, head=(x, .2, zz), send=-15, ref=.6)
    for t, a, d, g in ((36.95, 1.6, .5, -21), (37.42, 7.6, .45, -20), (37.9, 13.2, .4, -25)): B.at(pk(rec(398267, a if a > 5 else 5.0, d, lo=350, clean=.5, fi=.02, fo=.25), 0), t, g, head=(q.uniform(-.4, .4), .1, -.7), send=-13, ref=.6)
    y = cloth(701647, 9.0, 2.9, 170, 7000, rate=.9); t = np.arange(len(y)) / SR; B.at(y * curve([(0, 0), (.35, 1), (.8, .5), (1.15, .9), (1.7, .3), (2.9, .12)], t), 36.9, -20, head=(.05, .1, -.6), send=-14, ref=.55)
    for t0, up, d, g in ((36.98, 1, .55, -29), (37.75, 0, .85, -31)):      # in through the nose as she rises, out again
        n = int(d * SR); u = np.arange(n) / SR / d; e = np.sin(np.pi * u ** (.8 if up else .55)) ** 1.4; y = tv(noise(q, n), lambda f, tt: sum(a / (1 + ((f[None] - (c * (1 + (.10 if up else -.12) * (np.clip(tt, 0, d) / d)))[:, None]) / w) ** 2) for a, c, w in ((1, np.full(len(tt), 900 if up else 620), 330), (.6, np.full(len(tt), 2300 if up else 1500), 500), (.3, np.full(len(tt), 5200 if up else 3300), 1200)))) * e; B.at(pk(y, 0), t0, g, head=(0, .12, -.08), send=-22, ref=.3)
    # two soft boot steps on stone, a few leaves still under them (the low points of her walk)
    def step(t, x, g, a, tag=None):
        y = np.zeros(int(.45 * SR)); y += pk(puff(q, .45, 60, 260, .003, .024), 0) + pk(puff(q, .45, 350, 1900, .002, .012), -11); t2 = np.pad(pk(puff(q, .3, 90, 520, .008, .03), -8) + pk(puff(q, .3, 900, 4500, .012, .04), -20), (int(.085 * SR), len(y)))[:len(y)]; y += t2
        B.at(y, t, g, head=(x, .15, -1.25), send=-6, lead=.003, tag=tag, ref=1.25); B.at(pk(rec(861414, a, .4, lo=500, clean=.6, fi=.004, fo=.25), 0), t + .005, g - 6, head=(x, .15, -1.25), send=-8, ref=1.25); B.at(pk(rec(536187, 6.4 + q.uniform(0, .5), .3, lo=250, clean=.7, rate=.9, fi=.03, fo=.15), 0), t + .05, g - 17, head=(x, .15, -1.2), send=-10, ref=1.25)
    step(38.363, .13, -13.5, 7.7, 'boot'); step(39.416, .12, -14.5, 9.2, 'boot'); B.at(pk(rec(836390, 17.0, .45, lo=600, clean=.5, rate=1.1, fi=.05, fo=.2), 0), 38.80, -25, head=(-.13, .1, -1.2), send=-10, ref=1.2)
    # ---- the hall. chains: each lamp creaks as it changes direction (periods and phases of the picture)
    lm = sorted([p for n_, p, _ in S if n_ == 'LAMPV_hanging'], key=lambda p: p[1]) + [p for n_, p, _ in S if n_ == 'LAMPV_iron']; CK = hits(862995, 1, 40, .8, 3); CH = hits(411530, .1, 6.4, .15, 3); nc = 0
    for i, p in enumerate(lm):
        T_ = 1.79 if i < 7 else 1.2; k = 0; t = 0
        while t < 39.7:
            t = 35.4 + (np.pi / 2 + np.pi * k - i * .8 - .9) / (2 * np.pi / T_); k += 1
            if t < 35.9 or t > 39.6 or q.random() < .38: continue
            h = CK[q.integers(len(CK))]; nc += 1; g = (-32 if i == 7 else -22) - 1.2 * (t - 36) + q.normal(0, 2.5); B.at(pk(rec(862995, h - .02, .34, lo=350, clean=2.0, rate=q.uniform(.55, .8) if i < 7 else q.uniform(.8, .95), fi=.05, fo=.15), 0), t, g, pos=[p[0], p[1], p[2] + .3], send=-9, lead=.1, ref=1.0)
            if q.random() < .35: B.at(pk(rec(411530, CH[q.integers(len(CH))] - .003, .12, lo=900, clean=.7, rate=q.uniform(.8, 1.1), fi=.001, fo=.06), 0), t + q.uniform(-.1, .1), g - 1, pos=[p[0], p[1], p[2] + .3], send=-8, lead=.003, ref=1.0)
    # one drop, far off. and once more
    for t, g, y0 in ((36.62, -13, 11.0), (39.12, -18, 14.5)):
        n = int(.12 * SR); u = np.arange(n) / SR; y = np.sin(2 * np.pi * np.cumsum(1480 + 170 * smooth01(u / .02)) / SR) * np.exp(-u / .006) * (1 - np.exp(-u / .0015)); y[int(.0 * SR):] += .8 * pk(puff(q, .12, 1200, 9000, .0005, .0025), 0); B.at(pk(y, 0), t, g, pos=[-.9, y0, tl.depth()[0][-1] - .6], send=0, tag='drop', ref=1.0)
    # ---- the White Rabbit: its footfalls and the bail of its lantern, one by one from the animation. quick, light, bare pads and claws on stone; duller once it is round the corner
    import json as _j
    RB = _j.load(open('/root/work/alice/assets/rabbit.json')); RB = RB[0] if isinstance(RB, list) else RB; zf = float(tl.depth()[0][int(35.52 * FPS)]) - 1.015; LP = np.array(RB['light']['position'], float); f0 = RB['light']['frames'][0]; tc = RB.get('passes_corner', 2359) / FPS; nst = 0
    for k, (t, x, y0, side) in enumerate(RB['steps']):
        if t > 39.92: continue
        n = int(.12 * SR); y = pk(puff(q, .12, 170, 720, .0012, .010), -2) + pk(puff(q, .12, 1400, 5200, .0006, .0035), -8 + q.normal(0, 1.2)); y += pk(modal(q, [q.uniform(2400, 3300), q.uniform(4200, 5600)], [.012, .008], [1, .6], .12, .0003), -14 + q.normal(0, 1.5)); w = pk(rec(675728, 20.0 + .3 * (k % 9), .1, lo=1500, clean=.7, fi=.002, fo=.05), -17)
        y[:min(n, len(w))] += w[:n]; past = t > tc
        if past: y = bp(y, None, 900, 1)
        B.at(pk(y, 0), t, 4.5 + (0 if side == 'left' else -.8) + q.normal(0, .7) - (7 if past else 0) - (3 if 37.98 < t < 38.45 else 0), pos=[x, y0, zf + .02], send=-6 if past else -8, lead=.0012, tag='step', ref=1.0); nst += 1
    SW = hits(411530, .1, 6.4, .15, 3)
    for k, t in enumerate(RB.get('lantern_swings', [])):
        if t > 39.8: continue
        A_ = LP[int(np.clip(round(t * FPS) - f0, 0, len(LP) - 1))]; past = t > tc; p_ = [float(A_[0]), float(A_[1]), zf + float(A_[2]) + .10]
        y = pk(modal(q, [q.uniform(2050, 2250), q.uniform(3300, 3600), q.uniform(5200, 5900)], [.030, .020, .012], [1, .55, .3], .16, .0006), 0); y = y + pk(np.pad(rec(411530, SW[q.integers(len(SW))] - .003, .10, lo=1200, clean=.7, rate=q.uniform(1.15, 1.4), fi=.001, fo=.05), (0, len(y)))[:len(y)], -6)
        B.at(pk(y, 0), t, -3.5 - 2.5 * (k % 2) + q.normal(0, 1.5) - (6 if past else 0), pos=p_, send=-7, lead=.001, tag='lantern', ref=1.0)
    print('rabbit: footfalls', nst, 'corner at %.2f' % tc)
B.save()
