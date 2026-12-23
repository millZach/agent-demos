"""The Last Minute: everything that is not music, 60 s, one stem shared by all versions of the score. Only recorded sounds, slowed down to the size of the machine.
python sound/effects.py -> sound/out/effects.wav"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from orch import *; import glob
JOBS = []
def low(m, *a, **k): JOBS.append(('_low', m, a, k))
def swellbed(m, *a, **k): JOBS.append(('_swellbed', m, a, k))
def sound(m, *a, **k): JOBS.append(('hit', m, a, k))
def run(j):
    f, bus, a, k = j; m = Mix(63); globals()[f](m, *a, **k); q = np.flatnonzero(np.abs(m.dry).max(1) + np.abs(m.wet).max(1) > 1e-7); i, n = (int(q[0]), int(q[-1]) + 1) if len(q) else (0, 1); return bus, i, m.dry[i:n].copy(), m.wet[i:n].copy()
P, R1, R2 = 'Percussion/', 'Miscellania Raw/Misc 1/', 'Miscellania Raw/Misc 2/'
X = HERE + '/extra/'                                              # free recordings that the library does not have (cork, crowd, fireworks, wind)
def has(n): return next(iter(sorted(glob.glob(X + n + '*.wav'))), None)
def _low(m, f, t, g, rate, lo=None, hi=None, **k):
    """a recording, slowed down and filtered"""
    a = Mix(m.n / SR); hit(a, f, t, g, rate, **k); q = np.flatnonzero(np.abs(a.dry).max(1) + np.abs(a.wet).max(1) > 1e-7)
    if len(q): i, j = q[0], q[-1] + 1; m.dry[i:j] += band(a.dry[i:j], lo, hi); m.wet[i:j] += band(a.wet[i:j], lo, hi)
def _swellbed(m, f, t0, t1, g, rate, up=.5, down=.5, lo=None, hi=None, start=0., curve=1.5, p=0., wet=.5, sweep=None):
    """a long texture that fades in and out; sweep = (rate at the start, rate at the end) makes it fall or rise"""
    x, sr = load(LIB + f if not f.startswith('/') else f); n = int((t1 - t0) * SR); k = np.linspace(0, 1, n); r = np.full(n, float(rate)) if sweep is None else sweep[0] * (sweep[1] / sweep[0]) ** k
    pos = (np.cumsum(r) * sr / SR + start * sr) % (2 * (len(x) - 4)); pos = np.where(pos > len(x) - 4, 2 * (len(x) - 4) - pos, pos); i = np.clip(pos.astype(int), 0, len(x) - 2); fr = (pos - i)[:, None]; y = (x[i] * (1 - fr) + x[i + 1] * fr) / (np.abs(x).max() + 1e-9)      # plays to and fro, so there is no seam
    e = np.minimum(1, np.arange(n) / (up * SR + 1)) ** curve * np.minimum(1, (n - np.arange(n)) / (down * SR + 1)) ** curve; y = band(y * e[:, None] * g, lo, hi); m.put(pan(y, p), t0, 1.0, wet)
def slam(m, t, g=1.0, size=1.0):
    """a bolt as big as a car: a deep blow, the ring of the steel, the hall answers"""
    low(m, P + 'BDrumNewhit_v7_rr1_Sum.wav', t, 1.0 * g, .52 / size, None, 900, wet=.7); low(m, R1 + 'metal_hit9.wav', t, .55 * g, .36 / size, 50, 3200, wet=.9); low(m, P + 'Anvil_Hit1_v3_Sum.wav', t + .004, .34 * g, .30 / size, 80, 4200, wet=1.0, p=.2); low(m, P + 'BrakeDrum1_Hammer_v3_Sum.wav', t + .008, .30 * g, .27 / size, 60, 3000, wet=.9, p=-.25)
    low(m, R1 + 'chain_loop.wav', t + .16, .10 * g, .55, 150, 5000, wet=.6, length=.7)
def tick(m, t, g=1.0, far=.6):
    """the tower clock: a dry tock with the weight of an old movement behind it"""
    if has('clockbig'): sound(m, has('clockbig'), t, .42 * g, .82, wet=far, start=.14, length=.62)
    low(m, P + 'Claves1_Hit_v2_rr1_Sum.wav', t, .12 * g, .42, 200, 5000, wet=far); low(m, R1 + 'metal_hit4.wav', t, .10 * g, .8, 300, 6000, wet=far); low(m, P + 'BDrumNewhit_v2_rr1_Sum.wav', t, .22 * g, 1.1, None, 400, wet=far)
def city(m):
    """above ground: 2 s of a living night, played by the clock of the world, so they die with it. The cork gives a little five times, then it pops at 1.0"""
    if has('crowd'): swellbed(m, has('crowd'), 0, 4.0, .55, 1.0, .10, .2, 120, 9000, wet=.4, curve=1.0)
    for i, (t, g, r) in enumerate(((.16, .10, 1.9), (.40, .13, 2.1), (.60, .16, 2.35), (.77, .20, 2.6), (.90, .26, 2.95))):      # the squeak of the cork: rubbed drum skin, played fast, dry and near
        swellbed(m, P + f'bassdrum_rub{(1, 3)[i % 2]}_v1.wav', t - .05, t + .085, g, r * 2.2, .03, .05, 420, 6500, wet=.12, start=.4 + .35 * i, sweep=(r * 1.9, r * 2.6)); low(m, P + 'Claves1_Hit_v2_rr1_Sum.wav', t + .01, .035 + .012 * i, .55, 300, 5000, wet=.15)
    if has('fizz'): swellbed(m, has('fizz'), .22, 1.02, .085, 1.0, .75, .02, 900, None, wet=.1, curve=1.6); swellbed(m, has('fizz'), .99, 4.0, .35, 1.0, .10, .3, 300, None, wet=.1, start=1.0)
    if has('pop'): sound(m, has('pop'), 1.0, .80, .94, wet=.45, attack=.004)
    else: low(m, P + 'Conga-HitN_v3_rr1_Sum.wav', 1.0, .7, 1.5, 150, 9000, wet=.4); low(m, P + 'Claves1_Hit_v3_rr1_Sum.wav', 1.0, .25, .8, wet=.4)
    if has('firework'): sound(m, has('firework'), 1.42, .4, .9, p=.3, wet=.5)
    else: low(m, P + 'BDrumNewhit_v5_rr1_Sum.wav', 1.42, .35, .8, None, 700, p=.3, wet=.9)
def world(t): return t if t <= 1.5 else (lambda k: 1.5 + k - k ** 3 + .5 * k ** 4)(min(t - 1.5, 1.0)) if t < 2.5 else 2.0
def build():
    m = 'm'; sh = hall(3.4, 1.6, .35, .03, 3, ((.26, .9), (.52, .6), (.79, .35))); air = hall(1.6, .8, .5, .02, 8)
    top = 'top'                                               # above ground: open air
    # 1.5: the clutch lets go of the world
    low(m, P + 'BDrumNewhit_v7_rr1_Sum.wav', 1.5, .9, .42, None, 500, wet=.5); low(m, R1 + 'metal_hit11.wav', 1.5, .30, .30, 40, 1400, wet=.6)
    tick(top, 2, .45); tick(top, 3, .9)
    swellbed(top, P + 'susCymb1-bow-1.wav', 2.1, 4.3, .05, .5, .8, .8, 300, 5000, wet=.6)      # frozen air: one bowed cymbal, almost nothing
    # 3.85: we fall. 4.35: the road opens
    swellbed(m, P + 'gongscrape_mf.wav', 3.8, 8.6, .50, 1, 2.4, .9, 90, 3800, curve=1.8, wet=.5, sweep=(.45, 1.5)); swellbed(m, R1 + 'ambience1.wav', 3.8, 8.6, .35, 1, 2.0, .9, 60, 2500, wet=.4, sweep=(.6, 1.6))
    if has('wind'): swellbed(m, has('wind'), 3.8, 9.6, .8, 1, 2.8, 2.0, 100, 7000, curve=1.6, wet=.3, sweep=(.8, 1.45))
    low(m, R1 + 'metal_hit7.wav', 4.35, .45, .28, 40, 1800, wet=.8); swellbed(m, R1 + 'brick_scrape2.wav', 4.4, 6.4, .55, .22, .3, .3, 40, 2600, wet=.8); swellbed(m, R1 + 'chaingrindLoop.wav', 4.4, 6.5, .22, .42, .3, .4, 80, 4200, wet=.7, p=-.3); slam(m, 6.35, .38, 1.3)
    # 8 to 12: the drum runs down. Its own rumble, then the brakes
    e = [(8.0, 12.0)]; swellbed(m, P + 'bassdrum_rub3_v1.wav', 7.8, 12.0, .85, 1, .5, .05, 28, 420, wet=.6, sweep=(1.0, .30)); swellbed(m, R1 + 'chaingrindLoop.wav', 7.9, 12.0, .20, 1, .5, .05, 90, 3200, wet=.7, sweep=(.8, .20))
    swellbed(m, P + 'susCymb1-bow-3.wav', 9.5, 12.0, .26, 1, .5, .04, 250, 5200, wet=.9, sweep=(1.0, .55), p=-.2); swellbed(m, P + 'gongscrape_pp.wav', 9.5, 12.0, .30, 1, .4, .04, 120, 3000, wet=.9, sweep=(1.2, .5), p=.25); low(m, R1 + 'metal_hit1.wav', 9.62, .40, .30, 40, 2200, wet=.9)
    slam(m, 12.0, 1.0, 1.25); [slam(m, 13.0 + i, .85, 1.0) for i in range(3)]
    for i in range(4): swellbed(m, R1 + 'brick_scrape.wav', 11.62 + i, 12.0 + i, .16, .5, .2, .02, 80, 3000, wet=.6)      # the bolt runs in its guide
    # 15.15: the axle draws back. 16.1: claws. 16.5: chains go tight, link by link
    swellbed(m, R1 + 'chaingrindLoop.wav', 15.1, 17.6, .16, .30, .3, .6, 60, 2600, wet=.8); low(m, R1 + 'metal_hit13.wav', 15.18, .30, .35, 50, 2500, wet=.9); low(m, R1 + 'metal_hit5.wav', 16.32, .34, .40, 60, 3500, wet=.9); low(m, R1 + 'metal_hit6.wav', 16.52, .30, .38, 60, 3500, wet=.9, p=.3)
    for i in range(9): low(m, R1 + f'metal_hit{(2, 3, 8, 10)[i % 4]}.wav', 16.5 + i * .052, .09 + .02 * i, .62 - .02 * i, 120, 6000, wet=.6, p=(-1) ** i * .4, length=.5)
    swellbed(m, P + 'bassdrum_rub1_v1.wav', 16.8, 21.9, .40, .45, .5, .6, 28, 300, wet=.7); swellbed(m, R1 + 'chain_loop.wav', 17.0, 21.9, .09, .5, .6, .6, 120, 4500, wet=.6, p=.2)
    for t, r in ((17.9, .30), (18.9, .26), (19.9, .33), (20.9, .24), (21.5, .28)): low(m, P + 'susCymb1-scrape1_v1.wav', t, .10, r, 90, 1500, wet=.9, length=1.4, align=False)      # the beam groans
    # 21.9: it rolls home. 24.0
    swellbed(m, P + 'bassdrum_rub3_v1.wav', 21.9, 24.0, .9, 1, 1.2, .03, 28, 500, wet=.6, sweep=(.35, 1.0)); swellbed(m, R1 + 'chaingrindLoop.wav', 22.4, 24.0, .26, 1, 1.0, .03, 90, 3500, wet=.7, sweep=(.3, .8)); slam(m, 24.0, 1.05, 1.4); low(m, P + 'Claves1_Hit_v3_rr1_Sum.wav', 24.42, .14, .7, wet=.8)
    # 24 to 32: one row a second. Lamps hum past, each row a soft breath
    for i in range(8): swellbed(m, P + 'susCymb1-cresc-Short_v1.wav', 24.25 + i, 25.15 + i, .055, .55, .45, .45, 150, 3800 - 280 * i, wet=.5, p=(-1) ** i * .25); low(m, R1 + 'metal_hit3.wav', 24.5 + i, .05, .45, 90, 2500, wet=.9, p=(-1) ** i * .5)
    # 32 to 35.5: the dive
    for f_, g_, h_, r_ in ((P + 'gongscrape_mf.wav', .60, 4500, (.5, 2.0, .6)), (R1 + 'ambience1.wav', .5, 3000, (.7, 2.2, .8))): swellbed(m, f_, 31.6, 34.45, g_, 1, 1.9, .5, 80, h_, curve=1.7, wet=.4, sweep=r_[:2]); swellbed(m, f_, 33.95, 35.65, g_, 1, .5, 1.25, 80, h_, curve=1.7, wet=.4, start=1.7, sweep=r_[1:])
    if has('wind'): [swellbed(m, has('wind'), a_, b_, .9, 1, u_, d_, 100, 8000, wet=.25, start=s_, sweep=w_) for a_, b_, u_, d_, s_, w_ in ((31.6, 34.45, 1.9, .5, 0., (.8, 1.8)), (33.95, 35.7, .5, 1.3, 1.9, (1.8, .7)))]
    if has('fire'): [swellbed(m, has('fire'), 34.3 + i * .4, 34.75 + i * .4, .12, 1.2, .2, .2, 200, 5000, wet=.3, p=(-1) ** i * .6) for i in range(3)]
    low(m, P + 'BDrumNewhit_v7_rr1_Sum.wav', 35.5, .15, .5, None, 260, wet=.8)
    # 35.5 to 37.5: stone on stone, in time with the clock
    cave = 'cave'
    if has('stonewrite'): [sound(cave, has('stonewrite'), 35.5 + i * .5, g, .86 + .05 * (i % 2), wet=.45, p=.12 * (-1) ** i, start=(.13, .55, .76, .55)[i], length=.36, fade=.1, align=False) for i, g in enumerate((.25, .17, .22, .155))]
    for i, g in enumerate((.45, .28, .4, .25)): t = 35.5 + i * .5; swellbed(cave, R1 + ('brick_scrape.wav' if i % 2 == 0 else 'brick_scrape2.wav'), t, t + .34, .26 * g, 1.15 + .1 * (i % 2), .02, .12, 250, 8000, wet=.5, p=.15 * (-1) ** i, start=.1)
    low(cave, R1 + 'bubbles2.wav', 36.25, .10, .8, 300, 5000, wet=1.0, length=.25, p=-.5); low(cave, R1 + 'bubbles2.wav', 37.15, .08, .9, 300, 5000, wet=1.0, length=.25, p=.5)
    if has('fire'): swellbed(cave, has('fire'), 35.4, 37.6, .075, 1.0, .3, .3, 200, 6000, wet=.3)
    # 37.5: the chain pulls tight and we ride
    for i in range(6): low(m, R1 + f'metal_hit{(2, 3, 8, 10)[i % 4]}.wav', 37.36 + i * .028, .12 + .03 * i, .6, 120, 6000, wet=.5, p=(-1) ** i * .3, length=.4)
    slam(m, 37.5, .6, 1.0); swellbed(m, R1 + 'chaingrindLoop.wav', 37.48, 40.0, .34, 1, .25, 1.0, 90, 6000, wet=.5, sweep=(.4, 1.9)); swellbed(m, P + 'gongscrape_mf.wav', 37.5, 40.3, .45, 1, 1.0, 1.2, 90, 5000, wet=.4, sweep=(.6, 1.9))
    if has('wind'): swellbed(m, has('wind'), 37.5, 40.5, .85, 1, 1.0, 1.4, 100, 8000, wet=.25, sweep=(.8, 1.7))
    # 40 to 43: 2027 comes down, clean and quiet; 43 it settles
    swellbed(m, R1 + 'chain_loop.wav', 40.0, 43.0, .07, .6, .5, .1, 200, 6000, wet=.6); swellbed(m, P + 'vibraring_v1_rr1_Sum.wav' if os.path.exists(LIB + P + 'vibraring_v1_rr1_Sum.wav') else R1 + 'vibraring1.wav', 40.2, 43.4, .06, .5, .8, .8, 300, 7000, wet=.9)
    low(m, P + 'BDrumNewhit_v6_rr1_Sum.wav', 43.0, .8, .5, None, 600, wet=.8); low(m, R1 + 'metal_hit14.wav', 43.0, .22, .5, 80, 5000, wet=1.0); swellbed(m, R1 + 'chaingrindLoop.wav', 42.75, 43.95, .13, .35, .45, .1, 80, 3000, wet=.7); slam(m, 43.9, .30, .9)
    for i in range(4): swellbed(m, R1 + 'brick_scrape2.wav', 44.0 + i, 44.5 + i, .22, .55, .02, .3, 70, 3600, wet=.7); slam(m, 44.0 + i, .42 + .05 * i, .85)
    # 48: it turns, and throws us up
    slam(m, 48.0, .8, 1.3); swellbed(m, P + 'bassdrum_rub3_v1.wav', 48.0, 51.2, .9, 1, .5, 1.2, 28, 500, wet=.5, sweep=(.3, 1.1)); swellbed(m, P + 'gongscrape_mf.wav', 48.2, 51.8, .50, 1, 1.0, .9, 90, 5000, wet=.4, sweep=(.6, 1.9))
    if has('wind'): swellbed(m, has('wind'), 48.3, 52.0, .9, 1, 1.0, .9, 100, 8000, wet=.25, sweep=(.8, 1.6))
    swellbed(m, R1 + 'brick_scrape2.wav', 49.45, 50.15, .5, .26, .2, .02, 40, 2600, wet=.7); slam(m, 50.15, .75, 1.2)
    # 52 to 55: four ticks, almost silent
    for i in range(4): tick(top, 52.0 + i, .85 + .05 * i)
    swellbed(top, P + 'susCymb1-bow-1.wav', 51.6, 55.9, .035, .5, 1.0, .8, 300, 5000, wet=.6)
    # 56: midnight
    low(m, P + 'BDrumNewhit_v7_rr1_Sum.wav', 56.0, 1.0, .42, None, 500, wet=.5); low(top, R1 + 'metal_hit11.wav', 56.0, .22, .30, 40, 1400, wet=.6)
    if has('pop'): sound(top, has('pop'), 56.02, .8, 1.0, wet=.35)
    if has('belltower'): [sound(top, has('belltower'), 56.0 + i, .62 - .05 * i, 2 ** (-3 / 12), p=-.35, wet=.7, start=0.0, length=4.2 - i, fade=.4) for i in range(4)]; sound(top, has('bellhit'), 56.5, .30, 2 ** (-4.01 / 12), p=.5, wet=.8, length=3.4, fade=.4); sound(top, has('bellhit'), 57.5, .26, 2 ** (2.99 / 12), p=.7, wet=.8, length=2.4, fade=.4); sound(top, has('bellhit'), 58.5, .28, 2 ** (-4.01 / 12), p=.4, wet=.8, length=1.5, fade=.3)
    if has('firework4'): sound(top, has('firework1'), 56.75, .5, .85, p=.4, wet=.6); sound(top, has('firework1'), 58.3, .5, .92, p=-.5, wet=.6)
    if has('clink'): sound(top, has('clink'), 57.05, .10, 1.0, p=-.6, wet=.3); sound(top, has('bottles'), 58.1, .08, 1.05, p=.6, wet=.3)
    if has('cheer1'): swellbed(top, has('cheer1'), 56.35, 60.0, .35, 1.0, .5, .05, 180, 9000, wet=.5, p=.4)
    r = np.random.default_rng(56)
    for i in range(26):
        t = 56.35 + 3.6 * (i / 26) ** .8 + .05 * r.random(); f = [x for x in (has(f'firework{k}') for k in ('', '1', '2', '3', '4')) if x]
        if f: sound(top, f[int(r.integers(len(f)))], t, (.16 + .20 * r.random()), .75 + .4 * r.random(), p=float(r.uniform(-.8, .8)), wet=.6)
        else: low(top, P + f'BDrumNewhit_v{int(r.integers(4, 8))}_rr1_Sum.wav', t, .14 + .22 * r.random(), .6 + .5 * r.random(), None, 1100, p=float(r.uniform(-.8, .8)), wet=1.0)
    if has('cheer'): swellbed(top, has('cheer'), 56.1, 60.0, .55, 1.0, .5, .05, 150, 9000, wet=.4)
    city('city'); B = {k: Mix(63) for k in ('m', 'top', 'cave', 'city')}
    from multiprocessing import Pool
    with Pool(14) as P_:
        for b, i, d, w in P_.imap_unordered(run, JOBS, 1): B[b].dry[i:i + len(d)] += d; B[b].wet[i:i + len(w)] += w
    y = finish(B['m'], sh, .9) + finish(B['top'], air, .8) + finish(B['cave'], hall(2.6, 1.0, .5, .02, 12, ((.11, .5), (.21, .3))), .8)
    a = finish(B['city'], air, .6)[:int(4.2 * SR)]; t = np.arange(int(4.0 * SR)) / SR; w = np.interp(t, t[::48], [world(x) for x in t[::48]]); pos = w * SR; i = np.clip(pos.astype(int), 0, len(a) - 2); f = (pos - i)[:, None]; z = (a[i] * (1 - f) + a[i + 1] * f) * np.clip(np.gradient(w, 1 / SR) * 1.4, 0, 1)[:, None]; y[:len(z)] += z
    return y[:60 * SR]
GAIN = [(0, -5), (1.0, -4), (2.5, -2), (3.8, 0), (7.9, -4), (8, -6), (9.4, -7), (9.6, -13), (11.9, -13), (12.0, -6), (15.9, -6), (16.5, -5), (21.9, -9), (23.9, -9), (24.0, -5), (24.7, 2), (31.5, 2), (32, -2), (35.4, -4), (35.5, 3), (37.4, 3), (37.5, -7), (40, -6), (43, -6), (48, -8), (51.7, -5), (52, 3), (55.9, 3), (56, -7), (60, -6)]      # loudness over the film, dB
if __name__ == '__main__':
    y = build(); tt = np.arange(len(y)) / SR; y = y * (10 ** (np.interp(tt, *zip(*GAIN)) / 20))[:, None].astype(np.float32); os.makedirs(HERE + '/out', exist_ok=True); sf.write(HERE + '/out/effects.wav', y, SR, subtype='FLOAT'); e = np.sqrt(np.convolve((y ** 2).mean(1), np.ones(SR // 2) / (SR // 2), 'same'))[SR // 4::SR // 2]; print('peak', np.abs(y).max().round(2)); print('level each half second, dB:', ' '.join(f'{20 * np.log10(v + 1e-6):.0f}' for v in e))
