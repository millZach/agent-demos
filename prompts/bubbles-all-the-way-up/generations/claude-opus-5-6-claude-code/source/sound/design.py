"""All sounds that are not music, from real recordings (in/fs, licences in CREDITS.md), at the moments of src/events.py.  python design.py -> out/sounds_dry.npy (two rooms: near, large)
Small half: heard from very near. At 25.2 s the lens passes the pane and everything closes within a third of a second. From 53 s the foam comes back."""
import sys, subprocess, pathlib, numpy as np
from scipy.signal import butter, sosfilt, sosfiltfilt
from scipy.ndimage import uniform_filter1d
H = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(H.parent / 'src')); from events import WHEN
SR = 48000; T = 57.6; N = 2764800; NEAR = np.zeros((N, 2), 'f4'); FAR = np.zeros((N, 2), 'f4'); LOG = []; USED = set(); rng = np.random.default_rng(5)
def rec(i, a=0., d=None, speed=1.):
    """a piece of a recording; speed .5 = half as fast and an octave lower, as with a tape"""
    USED.add(str(i)); r = int(round(SR / speed)); c = ['ffmpeg', '-v', 'error', '-ss', f'{a}'] + (['-t', f'{d}'] if d else []) + ['-i', str(H / f'in/fs/{i}.mp3'), '-ac', '2', '-af', f'aresample={r}:resampler=soxr:precision=28,asetrate={SR}', '-f', 'f32le', '-']
    p = subprocess.run(c, capture_output=True)
    if not p.stdout: c[c.index('-af') + 1] = f'aresample={r},asetrate={SR}'; p = subprocess.run(c, capture_output=True)
    x = np.frombuffer(p.stdout, 'f4').reshape(-1, 2).copy(); assert len(x) > 200, (i, a, d, 'nothing there'); return x
def hp(x, f, o=2): return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x, axis=0).astype('f4')
def lp(x, f, o=2): return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x, axis=0).astype('f4')
rms = lambda x: float(np.sqrt((x.astype(float) ** 2).mean()) + 1e-12)
def fade(x, a=.004, b=.03): x = x.copy(); n = min(len(x) // 2, max(2, int(a * SR))); m = min(len(x) // 2, max(2, int(b * SR))); x[:n] *= (np.sin(np.linspace(0, np.pi / 2, n)) ** 2)[:, None].astype('f4'); x[-m:] *= (np.cos(np.linspace(0, np.pi / 2, m)) ** 2)[:, None].astype('f4'); return x
def pan(x, p, w=.5): m = x.mean(1); s = (x[:, 0] - x[:, 1]) / 2 * w; a = (np.clip(p, -1, 1) + 1) * np.pi / 4; return np.stack([m * np.cos(a) * 1.414 + s, m * np.sin(a) * 1.414 - s], 1).astype('f4')
def put(x, t, db, far=0., name=''):
    """t = when the piece starts. db = loudness of its loudest 50 ms (peak rms). far = how much goes into the large room"""
    k = max(1, len(x) // 2400); e = np.sqrt((x[:k * 2400].astype(float) ** 2).mean(1).reshape(k, -1).mean(1)) if len(x) >= 2400 else np.array([rms(x)]); y = x * np.float32(10 ** (db / 20) / (e.max() + 1e-9)); a = int(round(t * SR)) % N
    for bus, g in ((NEAR, 1 - far), (FAR, far)):
        if g <= 0: continue
        z = y * np.float32(g); b = a
        while len(z): n = min(len(z), N - b); bus[b:b + n] += z[:n]; z = z[n:]; b = 0
    LOG.append((t % T, name, db))
def snap(i, a, d, speed=1., lead=.006):
    """a short sound cut so that its loudest edge lies at `lead` seconds"""
    x = rec(i, max(0, a - .05), d + .05, speed); e = np.abs(x).max(1); w = np.convolve(e, np.ones(48) / 48, 'same'); k = int(np.argmax(w > w.max() * .45)); return fade(x[max(0, k - int(lead * SR)):], .002, .04)
def loop(i, a, d, sec, speed=1., cross=.6):
    """a long even bed from a piece of a recording, joined to itself with soft crossings, never twice from the same point"""
    x = rec(i, a, d, speed); c = int(cross * SR); L = len(x); out = np.zeros((int(sec * SR) + L, 2), 'f4'); p = 0
    while p < sec * SR:
        s = int(rng.uniform(0, max(1, L * .35))); y = x[s:s + int(L * rng.uniform(.55, .65))]; out[p:p + len(y)] += fade(y, cross, cross); p += len(y) - c
    return out[:int(sec * SR)]
def curve(t, k): t = np.asarray(t); q = np.array(k, float); return np.interp(t, q[:, 0], q[:, 1])
def ride(x, t, k):
    """loudness over film time, in dB, on a bed that starts at t"""
    s = t + np.arange(len(x)) / SR; return x * (10 ** (curve(s, k) / 20))[:, None].astype('f4')
def even(x, sec=.4):
    """takes out slow changes of loudness of a bed"""
    e = np.sqrt(uniform_filter1d((x.astype(float) ** 2).mean(1), int(sec * SR), mode='reflect')) + 1e-6; g = np.median(e) / np.maximum(e, np.median(e) * .3); return x * g[:, None].astype('f4')
E = {k: v for k, v in WHEN.items()}; late = lambda t: t if t > 30 else t + T
def breath(t): a, b = WHEN['breath']; u = np.clip((np.asarray(t, float) - a) / (b - a), 0, 1); return np.sin(np.pi * u ** .8) ** 2      # the same curve as in foam/plan.py
# --------------------------------------------------------------------------------------------- the foam, 52.9 .. 57.6 = 0 .. 4.9
def foam():
    t0 = 52.8; L = 10.4; F = [(52.8, -72), (53.2, -55), (54.0, -47), (54.6, -41.5), (55.6, -38), (57.6, -36.5), (59.8, -36.5), (61.0, -37), (61.9, -39), (62.5, -48), (63.1, -72)]
    fizz = np.stack([even(hp(loop(817048, 8, 30, L), 1400))[:, 0], even(hp(loop(817048, 40, 30, L), 1500))[:, 1]], 1); fizz = lp(fizz, 11000, 1); fizz *= np.float32(1 / rms(fizz)); s = t0 + np.arange(len(fizz)) / SR; swell = (1 + .55 * breath(s))[:, None].astype('f4')
    small = even(hp(loop(240574, 6, 20, L), 500)); small *= np.float32(1 / rms(small)); tiny = even(hp(loop(434636, 0, 16, L), 350)); tiny *= np.float32(1 / rms(tiny))
    x = ride(fizz * .75 * swell + small * .55 + pan(tiny, .15, 1.) * .45, t0, F); a = int(t0 * SR); i = (a + np.arange(len(x))) % N; NEAR[i] += x; LOG.append((t0, 'foam: soda, tablet, tiny bubbles', -31))
    # wet films that move against each other: small, near, left and right
    W = [(520926, .8, 1.1, 54.75, -.5, -41), (578460, .65, .7, 55.5, .45, -40), (825812, 1.2, 1.2, 55.95, -.15, -42), (578463, .7, .7, 56.62, .1, -38), (586061, .1, .55, 57.4, -.4, -41), (578461, .3, 1.3, 58.45, .5, -41), (520926, 4.2, 1.3, 59.35, -.3, -40), (578460, 5.4, .6, 60.2, .25, -40), (586061, .72, .6, 61.0, -.45, -40)]
    for i, a, d, t, p, db in W: x = hp(rec(i, a, d, .82), 260); put(fade(pan(x, p, .8), .12, .3), t, db, .1, 'wet film moves')
def pop(t, sp, p, db, wet=.6, size=1., take=0):
    """a bubble bursts: the snap of the film (a real pop, no singing tone), then droplets"""
    src = [(325584, 5.022), (325584, 11.004), (325584, 7.718), (776443, .146), (325584, 23.43), (768890, 2.876), (325584, 16.474)][take % 7]; x = snap(*src, .12, sp); body = hp(lp(x, 2600 * sp ** .5, 1), 260, 3); put(pan(body, p, .4), t - .006, db, .1, 'pop')
    y = snap(546279, .06, .08, .9 * sp ** .3); put(pan(hp(y, 1800), p, .4), t - .004, db - 9, .05)                              # the hiss of the film itself
    z = snap(817048, 3 + take * 1.7, .28, 1.05); put(pan(fade(hp(z, 2200), .004, .24), p, .9), t + .006, db - 13 + 6 * (wet - .6), .1)
def pops():
    pop(E['pop_1'], 1.35, -.62, -28, take=0); pop(E['pop_3'], 1.7, -.3, -29, take=1); pop(E['pop_4'], 1.15, .28, -25, take=2); pop(E['pop_5'], 1.45, -.2, -28, take=4)
    # the large wall in the middle: slack film slaps together, then the neighbours settle
    t = E['pop_2']; x = snap(431592, .012, .25, .52); put(pan(lp(x, 1500, 1), .02, .5), t - .008, -22.5, .25, 'the large wall snaps'); y = snap(391962, .042, .26, .62); put(pan(lp(hp(y, 300), 6000), .05, .8), t, -30, .2); z = rec(593990, 1.0, .8, .6); put(fade(pan(z, -.05, .8), .05, .6), t + .06, -36, .2)
    # a narrow tunnel closes and throws a drop
    t = E['tunnel']; x = snap(533146, .236, .3, 1.25); put(pan(hp(x, 300), .34, .4), t - .006, -25, .15, 'the tunnel\'s drop'); y = snap(546279, .06, .1, 1.3); put(pan(y, .4, .4), t + .09, -37, .1); put(pan(snap(533146, .236, .3, 1.9), .52, .4), t + .31, -38, .2)
    # large and slow: two bubbles become one, then a deep pop in the froth
    t = E['nest_join']; x = rec(593990, 4.2, 1.3, .5); put(fade(pan(lp(x, 2200), -.1, .8), .25, .8), t - .25, -30, .3, 'two become one'); y = snap(691907, .062, .3, .42); put(pan(lp(y, 900, 1), -.08, .5), t, -27, .35)
    t = E['nest_pop']; x = snap(431592, .012, .25, .66); put(pan(lp(x, 1700, 1), .22, .5), t - .008, -25.5, .3, 'a bubble in the froth bursts'); y = snap(817048, 6, .5, .7); put(fade(pan(hp(y, 900), .2, .9), .004, .4), t + .01, -38, .3)
# --------------------------------------------------------------------------------------------- the proton
def proton():
    t = E['skin_over_lens']                                                                 # stretch 3.95 .. 4.5, it lets go, and slides off
    x = rec(569533, 5.02, .62, .8); x = lp(hp(x, 120), 7000); n = len(x); x *= (np.linspace(.12, 1, n) ** 1.6)[:, None].astype('f4'); put(fade(pan(x, 0, 1.), .12, .02), t - n / SR + .02, -25, .1, 'the skin stretches')
    y = rec(794270, 20.5, 1.1, .7); put(fade(pan(lp(hp(y, 90), 5000), 0, 1.), .5, .25), t - .85, -28, .1); z = snap(391962, .042, .28, .72); put(pan(lp(z, 7500), 0, .9), t - .005, -23, .2, 'and lets us go'); k = snap(691907, .062, .3, .5); put(pan(lp(k, 600, 1), 0, .5), t - .01, -27, .2)
    w = rec(593990, 7.0, .7, .62); put(fade(pan(lp(w, 5000), .05, .9), .02, .7), t + .05, -29, .2)
    # beads whirl on honey: thick, small, near nothing
    for a, tt, p, db in ((12.0, 5.05, -.35, -39), (31.0, 5.5, .3, -38), (55.7, 5.92, -.1, -38)): put(fade(pan(lp(hp(rec(794270, a, .55, .85), 150), 5200), p, .8), .12, .25), tt, db, .15, 'honey')
    t = E['strand_snaps']; x = rec(794270, 65.7, .55, 1.1); put(fade(pan(hp(x, 250), .08, .7), .3, .02), t - .45, -33, .1); put(pan(hp(snap(371540, 1.092, .1, 1.25), 500), .1, .6), t - .005, -28, .15, 'the strand snaps'); put(pan(hp(snap(391962, .042, .2, 1.4), 900), .14, .6), t + .01, -34, .2)
    t = E['pair_leaves']; put(pan(hp(snap(533146, .236, .3, .95), 230, 4), .25, .5), t - .006, -31, .25, 'the pair slips out'); put(fade(pan(hp(rec(593990, 2.4, .3, .95), 240, 3), .22, .7), .03, .2), t - .12, -36, .15)
    t = E['pair_swallowed']; put(pan(hp(snap(533146, .236, .32, .6), 150, 4), .42, .5), t - .008, -29, .3, 'the neighbour swallows it'); put(fade(pan(hp(lp(rec(593990, 5.8, .2, .6), 1800), 150, 3), .4, .7), .02, .22), t + .02, -31, .25)
# --------------------------------------------------------------------------------------------- the field
def field():
    t0 = 11.3; L = 6.2; s = t0 + np.arange(int(L * SR)) / SR; g = np.zeros(len(s))
    for t, up, dn, h in ((E['gust_1'], .38, .5, .75), (E['gust_2'], .34, .55, .9), (E['gust_3'], .42, .7, 1.)): d = s - t - .05; g = np.maximum(g, h * np.where(d < 0, np.exp(-(d / up) ** 2), np.exp(-(d / dn) ** 2)))
    base = curve(s, [(11.3, 0), (12.4, .10), (13.2, .30), (15.8, .42), (16.4, .25), (17.3, 0)]); fade_ = curve(s, [(11.3, 0), (12.6, .7), (13.2, 1), (15.9, 1), (17.2, 0)]) ** 1.5
    straw = even(hp(loop(240914, 4, 24, L, cross=.8), 700), .8); low = even(lp(hp(loop(38976, 6, 24, L, .9, cross=.8), 120), 1400), .8); straw *= np.float32(1 / rms(straw)); low *= np.float32(1 / rms(low)); dark = lp(straw, 2600, 1)
    a = (base * .5 + g * .85)[:, None].astype('f4'); b = np.clip(g * 1.1, 0, 1)[:, None].astype('f4'); x = (dark * (1 - b) + straw * b) * a * .85 + low * (base * .6 + g * .65)[:, None].astype('f4'); mv = np.interp(s, [12, 13.6, 14.2, 14.7, 15.2, 15.7, 16.6], [0, -.5, .4, .5, -.35, .2, 0]); x = np.stack([x[:, 0] * (1 - .45 * np.clip(mv, 0, 1)), x[:, 1] * (1 + .45 * np.clip(mv, -1, 0))], 1)
    x = x * fade_[:, None] * 10 ** (-30 / 20); i = (int(t0 * SR) + np.arange(len(x))) % N; NEAR[i] += (x * .85).astype('f4'); FAR[i] += (x * .15).astype('f4'); LOG.append((t0, 'wind over wheat, three gusts', -27))
# --------------------------------------------------------------------------------------------- the planet that isn't, the cabin
def cabin():
    t = E['wobble']; x = rec(148991, .2, .42, .6); put(fade(pan(lp(x, 1500), .0, .9), .05, .35), t - .05, -33, .3, 'the planet trembles'); y = rec(181918, 2.0, .3, .5); put(fade(pan(lp(y, 1200), .1, .8), .04, .3), t - .02, -36, .3)
    t = E['wobble_big']; x = rec(251699, 9.2, 1.3, .6); put(fade(pan(lp(hp(x, 75, 3), 1900), 0, 1.), .02, 1.1), t - .03, -27.5, .3, 'and wobbles'); y = rec(148991, .56, 1.3, .5); put(fade(pan(lp(hp(y, 75, 3), 1500), -.1, .9), .02, 1.2), t - .06, -27.5, .3); z = rec(181918, 2.4, 1.1, .6); put(fade(pan(lp(z, 1500), .15, .9), .03, .7), t + .05, -28, .3)
    # the old ship: hum, a fan, air in ducts
    t0 = 18.6; L = 7.2; k = [(18.6, -74), (19.4, -60), (20.4, -45), (21.4, -38), (22.6, -34.5), (24.4, -32.5), (25.5, -32)]
    hum = even(lp(hp(loop(438734, 40, 24, L, cross=1.2), 38), 900), 1.); fan = even(hp(loop(219247, 3, 14, L, .9, cross=1.), 160), 1.); air = even(hp(loop(166014, 10, 20, L, cross=1.), 240), 1.); x = hum / rms(hum) + pan(fan / rms(fan), -.45, .7) * .32 + pan(air / rms(air), .35, .9) * .25; x = x - .55 * (lp(x, 900) - lp(x, 230)); x = ride(x, t0, k); i = (int(t0 * SR) + np.arange(len(x))) % N; NEAR[i] += (.8 * x).astype('f4'); FAR[i] += (.2 * x).astype('f4'); LOG.append((t0, 'the ship hums', -31))
    # she breathes in, blows, the bubble leaves the wire, she laughs
    b = hp(rec(760345, .55, 2.85, 1.06), 180); n = len(b); u = np.linspace(0, 1, n); b *= (np.sin(np.pi * np.clip(u, 0, 1) ** .75) ** .7)[:, None].astype('f4'); put(fade(pan(lp(b, 7500), .12, .4), .3, .3), E['bubble_free'] - .02 - n / SR, -28.5, .12, 'she blows')
    t = E['bubble_free']; x = snap(325584, 16.474, .1, 1.9); put(pan(hp(x, 500), .0, .4), t - .004, -26.5, .12, 'the bubble leaves the wire'); put(pan(hp(snap(546279, .06, .08, 1.5), 2500), .0, .4), t, -39, .1)
    x = rec(148991, .58, 1.2, .95); put(fade(pan(lp(x, 2600), .0, .6), .02, .6), t + .03, -38, .2)                                # it shivers
    a = hp(rec(218309, 13.35, .62, 1.12), 250); put(fade(pan(a, .15, .4), .1, .15), 23.4 - .58, -42, .12, 'a small breath in')
    g = rec(754382, .66, .72, 1.0); put(fade(pan(hp(g, 160), .14, .35), .015, .12), E['grin'] - .02, -25, .16, 'she laughs')
# --------------------------------------------------------------------------------------------- somebody is blowing
def giant():
    a, b = WHEN['breath']; L = b - a + .6
    x = np.zeros((int(L * SR), 2), 'f4')
    for i, s, d, sp, g, p, f in ((760345, .5, 2.6, .5, 1., 0, 1500), (326047, .5, 1.95, .38, .9, -.3, 2600), (326047, 3.7, 1.8, .34, .9, .3, 2600), (760345, 5.4, 3.4, .72, .42, 0, 5500)):
        y = rec(i, s, d, sp); y = even(lp(hp(y, 95, 3), f), .5); y = y / rms(y) * g; m = min(len(y), len(x)); q = int((len(x) - m) / 2); x[q:q + m] += fade(pan(y[:m], p, .9), .9, .9)
    s = a + np.arange(len(x)) / SR; k = breath(s) ** .72; x = x * k[:, None].astype('f4') / rms(x[SR:3 * SR]) * 10 ** (-29 / 20); i = (int(a * SR) + np.arange(len(x))) % N; NEAR[i] += (.45 * x).astype('f4'); FAR[i] += (.55 * x).astype('f4'); LOG.append((a, 'the gigantic breath', -27))
def pane(x):
    """25.2 s: the lens has passed the glass: the highs go first, after a third of a second nothing is left"""
    a = int((WHEN['pane'] - .05) * SR); b = int((WHEN['pane'] + .33) * SR); y = x.copy(); seg = x[a - SR:b].copy(); L = [lp(seg, f, 2)[SR:] for f in (18000, 5000, 1400, 380, 130)]; n = b - a; u = np.linspace(0, 1, n); q = np.clip(u * 1.25, 0, 1) * 4; o = np.zeros((n, 2), 'f4')
    for k in range(5): o += L[k] * np.clip(1 - np.abs(q - k), 0, 1)[:, None].astype('f4')
    y[a:b] = o * (np.cos(u * np.pi / 2) ** 1.3)[:, None].astype('f4'); y[b:int(52.7 * SR)] = 0; return y
if __name__ == '__main__':
    foam(); pops(); proton(); field(); cabin(); giant(); np.save(H / 'in/stems/sounds_near.npy', NEAR); np.save(H / 'in/stems/sounds_far.npy', FAR)
    for t, n, d in sorted(LOG): print(f'{t:6.2f} s  {n:38s} {d:5.0f} dB')
    (H / 'in/used.txt').write_text(' '.join(sorted(USED))); r = np.sqrt(((NEAR + FAR).astype(float) ** 2).mean(1).reshape(576, -1).mean(1)); print('loudness every half second:', ' '.join(f'{20 * np.log10(v + 1e-6):.0f}' for v in r.reshape(-1, 6).max(1)))
