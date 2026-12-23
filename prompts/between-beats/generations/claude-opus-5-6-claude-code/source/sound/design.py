"""The sound of every place, from real recordings only (CREDITS.md). py/bin/python sound/design.py  -> work/{room,places,heart,tone_X,land}.wav (one file for each layer, 50 s)"""
from util import *
HEART, STETH, LAND = 428874, 730291, 46.3
rng = np.random.default_rng(11)


def save(n, x): sf.write(WORK / f"{n}.wav", x.astype("float32"), SR, subtype="FLOAT"); print(flush=True, end="\n", *[f"{n:9s} rms {rms(x):6.1f}  peak {20 * np.log10(np.abs(x).max() + 1e-9):6.1f}"])


def at_peak(x, th=.35): return int(np.argmax(np.abs(x).max(1) > th * np.abs(x).max()))


def onset(x, th=.12): return int(np.argmax(np.abs(x).max(1) > th * np.abs(x).max()))


def beat(which, lo=1.0, k=0):
    """One heart sound: the deep push of one recording under the body of another. Its first sample over the threshold is sample 0 of the returned `lead`."""
    a, b = {"lub": ((5.66, .36), [4.19, 2.93, 5.38][k % 3]), "dub": ((5.98, .30), [4.555, 3.30, 5.735][k % 3])}[which]
    x = rec(HEART, a[0], a[1]).mean(1, keepdims=True); y = rec(STETH, b, .30 if which == "lub" else .24).mean(1, keepdims=True); x, y = filt(x, 22, 220), filt(y, 40, 420)
    out = np.zeros((int(.6 * SR), 1)); pre = int(.05 * SR)
    for z, g in ((x / np.abs(x).max(), .75 * lo), (y / np.abs(y).max(), .6)):
        o = onset(z); z = ease(np.pad(z, ((0, 0), (0, 0))), .012, .08); s = pre - o; z = z[max(0, -s):]; s = max(0, s); out[s:s + len(z)] += z * g
    return np.repeat(out, 2, 1), pre


def tone(root):
    """The lub, stretched to 42 seconds: its own spectrum with the phases let loose (extreme time stretch), leaning on the notes of the piece."""
    x, _ = beat("lub"); n = 4 * SR; m = np.zeros(n // 2 + 1)
    for k in range(3): x, _ = beat("lub", 1, k); m += np.abs(np.fft.rfft(x[:, 0] * np.hanning(len(x)), n))
    f = np.fft.rfftfreq(n, 1 / SR); pk = f[np.argmax(m * (f > 24))]; f0 = 440 * 2 ** ((root - 69) / 12); m = np.interp(f * pk / f0 if pk < f0 * 1.6 else f, f, m); lean = .10 + sum(a * np.exp(-((f - f0 * h) / (f0 * h * .012)) ** 2) for h, a in ((1, 1), (2, 2.6), (3, 2.0), (4, 1.6), (6, .7)))
    m = m * lean * (f > 26) * np.exp(-(f / 330) ** 2); L = int(43.5 * SR); out = np.zeros((L + n, 2)); w = np.sin(np.pi * np.arange(n) / n) ** 2; r = np.random.default_rng(root)
    ph = r.uniform(0, 2 * np.pi, len(f))
    for a in range(0, L, n // 4):
        p = r.uniform(0, 2 * np.pi, len(f))
        for c in (0, 1): out[a:a + n, c] += np.fft.irfft(m * np.exp(1j * (p + (c * .5) * r.normal(0, 1, len(f)))), n) * w
    out = norm(out[n // 2:][:N], 0); z = np.zeros((N, 2)); a = int(3.0 * SR); z[a:a + len(out)] = out[:N - a]; return z * curve((2.98, -90), (3.05, -36), (3.45, -25), (4.8, -33), (9, -40), (13, -39), (23, -39), (28, -42), (32.3, -41), (36, -39), (40, -38), (42.6, -41), (44.3, -50), (44.95, -64), (45.4, -90))[:, None]


def bed(i, a, speed, lo, hi, w=1.0, at=0.0, dur=50.0, split=None):
    """A stretch of a recording, laid from film second `at`; left and right from two different moments when it is mono."""
    x = rec(i, a, dur, speed)
    if split: x = np.stack([x[:, 0], rec(i, a + split, dur, speed)[:, 1]], 1)
    x = wide(filt(x, lo, hi), w); z = np.zeros((N, 2)); x = ease(x, .3, .3); put(z, x, at); return z


def tame(x, top):
    """Holds back single loud moments of a bed, slowly and smoothly."""
    from scipy.ndimage import maximum_filter1d, gaussian_filter1d
    q = 48; n = len(x) // q; e = np.sqrt(gaussian_filter1d((x[:n * q] ** 2).mean(1).reshape(n, q).mean(1), 30)); e = gaussian_filter1d(maximum_filter1d(e, 120), 60)
    e = np.interp(np.arange(len(x)), (np.arange(n) + .5) * q, e); return x / np.maximum(1, e / db(top))[:, None] ** .8

if __name__ == "__main__":
    bath = ir(816193, .0, 1.4)
    # ---- the room: a quiet stone bathroom, an overcast day outside; it sinks away when time stops, and is simply there again at 46.3
    r1 = bed(164799, 20.8, 1, 45, 7000, at=0, dur=18, split=22) + bed(164799, 52, 1, 45, 7000, at=44, dur=6, split=30); r1 = norm(r1[:4 * SR], -47)[:1] * 0 + r1 * db(-47 - rms(r1[:4 * SR]))
    r2 = bed(414104, 34.9, 1, 160, 9000, at=0, dur=12, split=None) + bed(414104, 22.0, 1, 160, 9000, at=44, dur=6); r2 *= db(-51 - rms(r2[int(3 * SR):int(4 * SR)])); r2 = tame(r2, -46)
    drips = np.zeros((N, 2)); d = rec(628046, 0, 51); e = np.abs(d).max(1); t = 0; hits = []
    while t < len(e) - SR:
        j = int(np.argmax(e[t:] > .045)) + t
        if e[j] <= .045: break
        hits.append(j); t = j + int(.5 * SR)
    pan = lambda x, p: x * np.array([[np.cos((p + 1) * np.pi / 4), np.sin((p + 1) * np.pi / 4)]]) * 1.414
    for k, (ts, g, p) in enumerate(((.62, -12, -.5), (1.78, -17, .55), (2.62, -13, .15), (47.62, -18, .5), (48.75, -21, -.45), (49.45, -24, .3))):
        j = hits[(3 * k + 2) % len(hits)]; x = ease(d[j - 480:j + int(.42 * SR)], .008, .2); x = x / np.abs(x).max(); put(drips, pan(x, p), ts - .01, g - 8)
    drips = filt(drips, 180, None); drips = drips * .8 + conv(drips, bath) * .55
    breath = np.zeros((N, 2)); b1 = ease(rec(218311, 14.45, 3.2), .15, .5); put(breath, filt(b1, 170, 9000), .12, 17); b2 = ease(rec(218311, 25.05, 1.75), .10, .5); put(breath, filt(b2, 170, 9000), 46.78, 19); breath = wide(breath, .4); breath = breath * .9 + conv(breath, bath) * .25
    gate = curve((0, -2), (2.4, -2), (3.0, -4), (3.7, -13), (4.6, -28), (6, -60), (7, -90)) * (TT < 20) + (TT > LAND) * np.clip((TT - LAND) / .12, 0, 1)
    save("room", (r1 + r2) * gate[:, None] + drips * np.where(TT < 20, curve((2.8, 0), (3.6, -10), (4.6, -60)), 1)[:, None] + breath)
    # ---- the heart
    h = np.zeros((N, 2))
    def pair(t, g, k=0, only=None, gap=.31):
        for w, dt, dg in (("lub", 0, 0), ("dub", gap, -3)):
            if only in (None, w): x, pre = beat(w, 1, k); put(h, x, t + dt - pre / SR, g + dg)
    for k, t in enumerate(zoom.BEATS): pair(t, -17.5 + k * .8, k)
    pair(3.0, -9.5, 0, "lub")
    for k in range(4): pair(46.9 + .9 * k, -17 - 2.5 * k, k)
    save("heart", h + conv(h, bath) * .05)
    for k, root in dict(A=26, B=27, C=30, X=26, D=26, E=29, F=25).items(): save(f"tone_{k}", tone(root))
    # ---- the places. One line each: recording, its level, its curve through the film
    P = np.zeros((N, 2)); st = {}
    def place(name, x, level, *pts):
        if name in ('cell ticks', 'dna'): d = .15 if name == 'dna' else .5; x = x * d + conv(filt(x, 150, None), ir(648945, .03, 2.0)) * (1.2 - d)      # single bubbles melt into one another
        a, b = [t for t, v in pts if v > -12][0], [t for t, v in pts if v > -12][-1]; x = x * db(level - rms(x[int(a * SR):int(b * SR)])); x = tame(x, level + (4 if name == 'nucleus' else 7)) * curve(*pts)[:, None]; st[name] = x; P[:] += x
    place("skin water", bed(783806, 11.5, .75, 200, 6500, at=3, dur=8, split=22.5), -41, (3.4, -40), (4.4, -4), (6, 0), (8.2, 0), (9.0, -9), (9.6, -40), (10, -90))
    place("skin touch", bed(521007, 1.2, .7, 90, 5000, at=3, dur=8, split=7), -43, (3.4, -40), (4.6, -3), (6.5, 0), (8.4, -1), (9.2, -12), (9.8, -50), (10, -90))
    place("blood low", bed(511018, 6, .9, 38, 600, at=6.5, dur=14), -33, (7, -60), (8.2, -22), (9.2, -7), (10.2, 0), (12.8, 0), (14.2, -7), (17, -14), (18.3, -30), (19.5, -80))
    swell = 1 + .28 * np.sin(2 * np.pi * (TT - 9) / 1.7) + .16 * np.sin(2 * np.pi * (TT - 9) / .97 + 1)
    place("blood rush", bed(726218, 8, .55, 90, 750, 1.2, at=6.5, dur=12) * swell[:, None], -36, (7, -60), (8.4, -20), (9.3, -6), (10.4, 0), (12.6, 0), (14, -8), (16, -20), (18, -60))
    place("white cell", bed(760849, 1.6, .5, 60, 1100, at=12, dur=9, split=9) + .8 * bed(583285, 6.0, .55, 60, 1500, at=12, dur=9, split=3), -38, (12.4, -60), (13.6, -9), (14.8, 0), (17.0, 0), (18.0, -5), (19.2, -22), (20.5, -60))
    place("cell ticks", bed(718565, 6, .5, 350, 5200, at=16.5, dur=12.5, split=17) + .9 * bed(718565, 27, .37, 300, 4600, at=16.5, dur=12.5, split=9) + .8 * bed(718565, 14, .66, 400, 5600, at=16.5, dur=12.5, split=13), -40, (16.6, -60), (17.8, -12), (18.8, 0), (22, 0), (23.3, -5), (24.8, -13), (28, -20), (28.9, -60))
    place("cell move", bed(583285, .8, .5, 70, 1600, at=17, dur=8.5, split=8) + .7 * bed(523824, 1, .55, 60, 1400, at=17, dur=8.5, split=7), -35, (17, -60), (18, -10), (19, 0), (22, -1), (23.2, -9), (24.4, -30), (25.4, -80))
    place("dna", bed(718565, 24, .28, 220, 2600, at=22, dur=11.5, split=9) + bed(718565, 8, .21, 200, 2400, at=22, dur=11.5, split=14), -44, (22.2, -60), (23.6, -8), (24.8, 0), (27.2, -1), (29.5, -5), (31.6, -11), (33, -30), (33.4, -80))
    place("air", bed(706430, 10, .6, 60, 2500, at=22, dur=22, split=40), -47, (22.4, -60), (24, -4), (28, 0), (32, -2), (34, -8), (37, -10), (42, -13), (44, -30), (44.8, -70))
    place("nucleus", bed(870749, 5, .42, 48, 330, 1.2, at=35.5, dur=8.5, split=21) + .55 * bed(436905, 8, .38, 45, 480, at=35.5, dur=8.5, split=33), -34, (35.8, -60), (36.8, -14), (37.8, -2), (39, 0), (40.8, 0), (42, -9), (43, -28), (43.9, -70))
    ring = rec(174718, .0, 1.7, .26); ring = filt(ease(ring, .01, .5), 40, 700); z = np.zeros((N, 2)); put(z, ring / np.abs(ring).max(), 43.35, -37); z += conv(z, ir(648945, .02)) * .9; P += z
    # passing an opening: the space closes a little before it and opens behind it. No sound of its own
    for t, w in ((9.2, .5), (17.9, .5), (23.3, .45), (32.3, .5)): P *= (1 - .38 * np.exp(-((TT - t) / w) ** 2))[:, None]
    P[int(45.1 * SR):] = 0; save("places", P)
    for k, v in st.items(): print("   ", k, round(rms(v[np.abs(v).max(1) > 1e-5]), 1))
    # ---- the landing: the drop meets the water in the stone basin, first sample at 46.300
    L = np.zeros((N, 2)); x = rec(174718, 0, .46); o = onset(x, .2); x = ease(x[max(0, o - 40):], .0008, .12); x /= np.abs(x).max(); put(L, wide(x, .8), LAND - 40 / SR if o >= 40 else LAND, -4.0)
    y = rec(628046, hits[5] / SR, .3); y = ease(y, .0008, .15); put(L, filt(y / np.abs(y).max(), 700, None), LAND + .001, -11); q = rec(414104, 22.9, 1.0); j = onset(q, .5); q = ease(q[max(0, j - 60):j + int(.2 * SR)], .0008, .12); put(L, filt(q / np.abs(q).max(), 500, None), LAND, -12)
    L = L + conv(L, bath) * .42; hh, pre = beat("dub", 1, 1); put(L, hh, LAND - pre / SR, -4.5); a = int((LAND - .004) * SR); L[:a] = 0; save("land", L)
