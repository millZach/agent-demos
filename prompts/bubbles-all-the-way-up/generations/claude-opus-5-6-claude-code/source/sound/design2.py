"""The sounds, second version (23 December, evening). The director chose A; GPT-6.3 Astra listened to it and made new sounds (in/astra, orders/astra*.md). This puts the good ones at the moments of src/events.py.
python design2.py  -> in/stems/sounds2_near.npy, sounds2_far.npy, in/used2.txt        The first version stays as it is in design.py; the tools (rec, put, pan, even ...) come from there.
Every sound is set by its loudest edge (that edge lies on the moment) and by loudness as the ear hears quiet things, so a deep sound and a high one really are equally loud."""
import sys, subprocess, numpy as np
import design as D
from design import rec, hp, lp, fade, pan, curve, ride, even, breath, pane, rms, WHEN, SR, T, N, NEAR, FAR, LOG, USED, H
from scipy.signal import butter, sosfilt, sosfiltfilt
from scipy.ndimage import uniform_filter1d
E = WHEN; MADE = set()
def ast(n, a=0., d=None, speed=1.):
    """a piece of one of Astra's sounds, as rec() does it for the recordings; speed .5 = half as fast and an octave lower"""
    p = next((H / 'in/astra').glob(f'{n}_*.wav')); MADE.add(p.stem); r = int(round(SR / speed)); c = ['ffmpeg', '-v', 'error', '-ss', f'{a}'] + (['-t', f'{d}'] if d else []) + ['-i', str(p), '-ac', '2', '-af', f'aresample={r}:resampler=soxr:precision=28,asetrate={SR}', '-f', 'f32le', '-']
    x = np.frombuffer(subprocess.run(c, capture_output=True).stdout, 'f4').reshape(-1, 2).copy(); assert len(x) > 200 and rms(x) > 1e-6, (n, a, d, 'nothing there'); return x
def bell(f, db, q): A = 10 ** (db / 40); w = 2 * np.pi * f / SR; a = np.sin(w) / 2 / q; return np.array([[1 + a * A, -2 * np.cos(w), 1 - a * A, 1 + a / A, -2 * np.cos(w), 1 - a / A]]) / (1 + a / A)
def eq(x, *b): return sosfilt(np.vstack([bell(*q) for q in b]), x, axis=0).astype('f4')
def tilt(x, f, low, high):
    """below f `low` dB, above it `high` dB, softly"""
    y = lp(x, f, 1); return (y * 10 ** (low / 20) + (x - y) * 10 ** (high / 20)).astype('f4')
def ear(x, kind='A', sec=.05):
    """loudest 50 ms in dB, A = as the ear weighs quiet sounds (deep tones count little), K = as a level meter does"""
    from levels import weigh, loud; return float(loud(weigh(np.pad(x.astype(float), ((2400, 2400), (0, 0))), kind), sec).max())
def edge(x, part=.5):
    """where the loudest stroke begins, in seconds: the first moment of the steep rise that leads to the loudest 5 ms"""
    e = np.sqrt(np.maximum(uniform_filter1d((x.astype(float) ** 2).mean(1), 240), 0)); k = int(e.argmax()); q = np.nonzero(e[max(0, k - 4800):k + 1] < part * e[k])[0]; return (max(0, k - 4800) + (int(q[-1]) if len(q) else 0)) / SR
def tame(x, over=13.):
    """single ticks that stick out of a bed by more than `over` dB are taken back, within a thousandth of a second"""
    from scipy.ndimage import maximum_filter1d
    e = maximum_filter1d(np.abs(x).max(1).astype(float), 97); lim = np.median(np.sqrt(np.maximum(uniform_filter1d((x.astype(float) ** 2).mean(1), SR // 5), 1e-12))) * 10 ** (over / 20); g = np.minimum(1, lim / np.maximum(e, 1e-9)); return x * uniform_filter1d(g, 49)[:, None].astype('f4')
def soft(x, db):
    """the sharpest points of a single tick taken back by db, so that it is a tick and not a prick"""
    from scipy.ndimage import maximum_filter1d
    e = maximum_filter1d(np.abs(x).max(1).astype(float), 97); g = np.minimum(1, e.max() * 10 ** (-db / 20) / np.maximum(e, 1e-9)); return x * uniform_filter1d(g, 49)[:, None].astype('f4')
def into(x, t, far=0.):
    """adds x at film time t (a circle)"""
    a = int(round(t * SR)) % N
    for bus, g in ((NEAR, 1 - far), (FAR, far)):
        z = x * np.float32(g); b = a
        while len(z) and g > 0: n = min(len(z), N - b); bus[b:b + n] += z[:n]; z = z[n:]; b = 0
def lay(x, t, db, far=0., name='', at=None, cap=None):
    """puts x so that its loudest edge (or second `at` of it) lies at film time t, db loud to the ear, but never more than cap dB on the meter (deep tones are felt long before they are heard)"""
    at = edge(x) if at is None else at; g = db - ear(x); g = g if cap is None else min(g, cap - ear(x, 'K')); into(x * np.float32(10 ** (g / 20)), t - at, far)
    if name: LOG.append((t % T, name, ear(x) + g))
# --------------------------------------------------------------------------------------------- the foam, 52.9 .. 57.6 = 0 .. 4.9
FIZZ = [(52.8, -74), (53.2, -56), (54.0, -46.5), (54.6, -40.5), (55.6, -35.5), (57.6, -35.5), (59.6, -37), (61.0, -37.5), (61.9, -40), (62.5, -48), (63.1, -74)]
def foam():
    """one bed from beginning to end, never repeated: thousands of tiny ticks. It steps back while somebody huge is breathing"""
    t0 = 52.8; L = 10.4; x = ast('01', 1.34, L + .1)[:int(L * SR)]; x = eq(hp(x, 300), (1500, -2., .6)); x = lp(lp(x, 3600, 1), 12000, 1); q = tame(even(x, 1.2)); x = q * np.float32(1 / np.sqrt(np.median(uniform_filter1d((q.astype(float) ** 2).mean(1), SR // 2)))); s = t0 + np.arange(len(x)) / SR
    x = ride(x, t0, FIZZ) * (10 ** (-4.5 * breath(s) / 20))[:, None].astype('f4'); into(x, t0); LOG.append((t0, 'the bed of foam', -38))
def small(k, d=.62): x = hp(ast('03', .94 + k, d), 95, 2); return fade(soft(x, 3.), .003, .12)          # one of the seven clean bursts, each with its own few droplets
def pops():
    for m, k, d, p, db in (('pop_1', 5, .5, -.62, 0.), ('pop_3', 0, .45, -.3, 0.), ('pop_4', 2, .3, .28, 0.), ('pop_5', 3, .55, -.2, -1.)): lay(pan(small(k, d), p, .8), E[m], POP[m] + db, .1, f'a small bubble bursts ({m})')
    # the large wall in the middle: a low wet flap, fine droplets, and under it the dull push of the air
    t = E['pop_2']; x = fade(hp(ast('04', .02, .72), 60), .01, .15); lay(pan(tilt(x, 700, 0, -2), .02, .5), t, POP['pop_2'], .3, 'the large wall snaps', cap=CAP['large wall']); y = fade(hp(ast('25', .12, .6, .85), 45), .02, .3); lay(pan(lp(y, 900, 1), 0, .5), t + .01, POP['pop_2'] - 9, .4, cap=CAP['large wall'] - 5)
    # a narrow tunnel closes and throws a drop: one dry tick, and a much smaller one where it lands. Nothing that sings
    t = E['tunnel']; x = fade(soft(hp(ast('05', .875, .16), 260), 6.), .004, .05); lay(pan(x, .34, .8), t, POP['tunnel'], .1, 'the tunnel closes'); lay(pan(fade(hp(small(5, .5)[int(.2 * SR):int(.42 * SR)], 900), .003, .06), .55, .6), t + .3, POP['tunnel'] - 12, .15)
    # large and slow: two bubbles become one, then a dull pop in the froth and what is left fizzes
    t = E['nest_join']; x = fade(hp(ast('24', .12, 1.35), 42), .06, .5); lay(pan(tilt(x, 160, -3, 2), -.08, .5), t - .02, POP['nest_join'], .35, 'two become one', cap=CAP['two become one'])
    t = E['nest_pop']; x = fade(hp(ast('25', .1, .85), 45), .01, .3); lay(pan(tilt(x, 160, -8, 6), .2, .5), t, POP['nest_pop'], .3, 'a bubble in the froth bursts', cap=CAP['froth pop']); y = hp(ast('07', .40, 1.3), 700); lay(fade(pan(y, .2, .5), .10, .8), t + .04, POP['nest_pop'] - 8, .2, at=0.)
# --------------------------------------------------------------------------------------------- the proton
def proton():
    t = E['skin_over_lens']; x = even(hp(ast('22', .55, 1.36), 110), .16); n = len(x); u = np.linspace(0, 1, n); dark = lp(x, 1500, 1); x = dark + (x - dark) * (.25 + .75 * u ** 1.5)[:, None].astype('f4'); x *= (10 ** (-15 * (1 - u) ** 1.2 / 20))[:, None].astype('f4'); lay(fade(pan(x, 0, 1.), .25, .03), t - .10, SKIN - 3.5, .1, 'the skin is pulled', at=n / SR)
    y = fade(hp(ast('23', .10, .86), 60), .01, .3); lay(pan(tilt(y, 180, -2, 0), 0, 1.), t, SKIN, .2, 'and lets us go')
    # honey: drawn apart slowly, then one strand, thinner and thinner, until it parts
    x = hp(ast('26', 1.75, 1.1, .9), 160); lay(fade(pan(x, -.2, .8), .12, .3), 5.62, HONEY, .15, 'honey is drawn out'); s = hp(ast('27', .52, 1.62), 160); b = 1.85 - .52; k = np.arange(len(s)) / SR; hit = fade(s[int((b - .1) * SR):], .02, .12); thin = fade(s[:int((b - .06) * SR)], .15, .05); lay(pan(hit, .1, .7), E['strand_snaps'], STRAND, .15, 'the strand parts'); into(pan(thin, .08, .7) * np.float32(10 ** ((STRAND - ear(hit) - 1.5) / 20)), E['strand_snaps'] - edge(hit) - (b - .1), .12)
    x = fade(lp(hp(ast('11', .2, .42), 55), 3500, 1), .01, .2); lay(pan(tilt(x, 170, -3, 1), .25, .5), E['pair_leaves'], SLIP, .25, 'the pair slips out', cap=CAP['slips out']); x = fade(hp(ast('12', .22, 1.5), 50), .03, .6); lay(pan(tilt(x, 170, -3, 1), .42, .5), E['pair_swallowed'] - .01, GULP, .3, 'the neighbour swallows it', cap=CAP['swallowed'])
# --------------------------------------------------------------------------------------------- the field
def field():
    t0 = 11.3; L = 6.2; s = t0 + np.arange(int(L * SR)) / SR; g = np.zeros(len(s))
    for t, up, dn, h in ((E['gust_1'], .38, .5, .75), (E['gust_2'], .34, .55, .9), (E['gust_3'], .42, .7, 1.)): d = s - t - .05; g = np.maximum(g, h * np.where(d < 0, np.exp(-(d / up) ** 2), np.exp(-(d / dn) ** 2)))
    base = curve(s, [(11.3, 0), (12.4, .10), (13.2, .30), (15.8, .42), (16.4, .25), (17.3, 0)]); fade_ = curve(s, [(11.3, 0), (12.6, .7), (13.2, 1), (15.9, 1), (17.2, 0)]) ** 1.5; n = len(s)
    a = ast('28', 1.6, L + .2)[:n]; w = ast('28', 5.1, L + .1)[:n]; mid = (a.mean(1) + w.mean(1) * .6); q = ast('13', 2.2, L + .1)[:n]; m = np.stack([mid, mid], 1)                                    # straw in the middle from the even wind, straw at the sides from the other take (left and right of it are strangers)
    straw = even(hp(m, 850), .8); straw *= np.float32(1 / rms(straw)); side = even(hp(q, 1700), .8); side *= np.float32(1 / rms(side)); wind = even(lp(hp(np.stack([a[:, 0], w[:, 1]], 1), 130), 1100), .8); wind *= np.float32(1 / rms(wind)); straw = lp(straw * .50 + side * .37, 7500, 1); dark = lp(straw, 2600, 1)
    b = np.clip(g * 1.1, 0, 1)[:, None].astype('f4'); x = (dark * (1 - b) + straw * b) * (base * .62 + g * .85)[:, None].astype('f4') + wind * (base * .62 + g * .72)[:, None].astype('f4'); mv = np.interp(s, [12, 13.6, 14.2, 14.7, 15.2, 15.7, 16.6], [0, -.5, .4, .5, -.35, .2, 0]); x = np.stack([x[:, 0] * (1 - .45 * np.clip(mv, 0, 1)), x[:, 1] * (1 + .45 * np.clip(mv, -1, 0))], 1)
    x = (x * fade_[:, None]).astype('f4'); into(x * np.float32(10 ** ((WHEAT - ear(x)) / 20)), t0, .15); LOG.append((t0, 'wind over even straw, three gusts', WHEAT))
# --------------------------------------------------------------------------------------------- the planet that isn't, the cabin
def cabin():
    # a film as large as a house shakes: slow deep flaps, the first time only one
    y = fade(hp(ast('14', .5, .62), 42), .12, .3); lay(pan(tilt(y, 170, -6, 7), 0, 1.), E['wobble'], SHAKE - 5, .35, 'the planet trembles', cap=CAP['wobbles'] - 6); x = hp(ast('14', .98, 1.6), 42); u = np.arange(len(x)) / SR; x = x * np.exp(-np.clip(u - .25, 0, None) / 1.05)[:, None].astype('f4'); lay(fade(pan(tilt(x, 170, -6, 7), 0, 1.), .03, .7), E['wobble_big'], SHAKE, .4, 'and shakes', at=.06, cap=CAP['wobbles'])
    # the old ship: our hum, fan and air, and Astra's ship under them
    t0 = 18.6; L = 7.2; k = [(18.6, -74), (19.4, -60), (20.4, -45), (21.4, -38), (22.6, -34.5), (24.4, -32.5), (25.5, -32)]
    hum = even(lp(hp(D.loop(438734, 40, 24, L, cross=1.2), 38), 900), 1.); fan = even(hp(D.loop(219247, 3, 14, L, .9, cross=1.), 160), 1.); air = even(hp(D.loop(166014, 10, 20, L, cross=1.), 240), 1.); old = hum / rms(hum) + pan(fan / rms(fan), -.45, .7) * .32 + pan(air / rms(air), .35, .9) * .25; new = even(hp(ast('18', 1.3, L + .1)[:len(old)], 38), 2.); new = new / rms(new); x = old * .85 + new * .80; x = x - .55 * (lp(x, 900) - lp(x, 230)); into(ride(x, t0, k), t0, .2); LOG.append((t0, 'the ship hums', -31))
    # she blows: her own soft air, warm, no hiss. The bubble leaves the wire. She laughs
    b = hp(rec(760345, .55, 2.85, 1.02), 150); b = lp(lp(b, 1500, 1), 5200, 2); b = eq(b, (520, 3., .8)); u = np.linspace(0, 1, len(b)); b *= (np.sin(np.pi * np.clip(u, 0, 1) ** .75) ** .7)[:, None].astype('f4'); lay(fade(pan(b, .12, .4), .35, .4), E['bubble_free'] - .03, BLOW, .12, 'she blows', at=len(b) / SR)
    x = soft(hp(ast('16', .15, .75), 300), 5.); g = np.ones(len(x), 'f4'); g[int(.13 * SR):] = 10 ** (-5 / 20); g[int(.28 * SR):] = 10 ** (-8 / 20); x = x * uniform_filter1d(g, 480)[:, None]; lay(fade(pan(x, 0, .5), .01, .3), E['bubble_free'], WIRE, .12, 'the bubble leaves the wire', at=.08)
    a = hp(rec(218309, 13.35, .62, 1.12), 250); lay(fade(pan(a, .15, .4), .1, .15), E['grin'] - .02, BREATH_IN, .12, 'a small breath in', at=len(a) / SR)
    g = rec(754382, .66, .72, 1.0); lay(fade(pan(eq(hp(g, 160), (2600, 2., .8)), .14, .35), .015, .12), E['grin'], LAUGH, .10, 'she laughs', at=.02)
# --------------------------------------------------------------------------------------------- somebody is blowing
def giant():
    """deep and airy at once: Astra's great breath (deep, two warm resonances like a real mouth) and ours (air). The harder it blows, the brighter it gets"""
    a, b = WHEN['breath']; L = b - a + .6; n = int(L * SR); s = a + np.arange(n) / SR; k = np.clip(breath(s), 0, 1)
    c = even(hp(ast('21', .35, L + .1)[:n], 38, 2), .45); r = even(hp(ast('21', .62, L + .1, .94)[:n], 38, 2), .45); m = min(n, len(c), len(r)); mid = np.zeros((n, 2), 'f4'); mid[:m] = c[:m].mean(1)[:, None]; sd = np.zeros(n, 'f4'); sd[:m] = r[:m].mean(1); deep = mid + hp(np.stack([sd, -sd], 1), 140) * .6
    low = lp(deep, 130, 2); deep = deep - low * .6; deep = tilt(deep, 260, 0, 9.); deep /= rms(deep[SR:4 * SR])                                                        # less rumble, more of the warm middle that a phone can play
    x = np.zeros((n, 2), 'f4')
    for i, q, d, sp, g, p, f in ((760345, .5, 2.6, .5, 1., 0, 1500), (326047, .5, 1.95, .38, .9, -.35, 2600), (326047, 3.7, 1.8, .34, .9, .35, 2600), (760345, 5.4, 3.4, .72, .5, 0, 5500)): y = rec(i, q, d, sp); y = even(lp(hp(y, 95, 3), f), .5); y = y / rms(y) * g; m = min(len(y), n); o = (n - m) // 2; x[o:o + m] += fade(pan(y[:m], p, .9), .9, .9)
    air = x / rms(x[SR:4 * SR]); z = deep * .85 + air * .75; dark = lp(z, 750, 1); h = (.45 + .70 * k)[:, None].astype('f4'); z = dark + (z - dark) * h; z = eq(z, (1550, -4.5, .7), (720, -2., 1.2)); z = (z * (k ** .45)[:, None]).astype('f4'); from levels import weigh, loud; now = float(np.median(loud(weigh(z, 'A'))[int((56.5 - a) * SR):int((57.3 - a) * SR)])); into(z * np.float32(10 ** ((GIANT - now) / 20)), a, .55); LOG.append((a, 'the gigantic breath', GIANT))
# --------------------------------------------------------------------------------------------- how loud (to the ear, loudest 50 ms). First number = what was there before (levels.py), second = the change
import json
_o = json.loads((H / 'out/look/levels1.json').read_text()) if (H / 'out/look/levels1.json').exists() else {}; was = lambda n: _o[n][1] if n in _o else -40.; CAP = {n: v[0] + (4. if n in ('wobbles', 'two become one') else 3.) for n, v in _o.items()}
POP = dict(pop_1=was('pop 1') - 1, pop_3=was('pop 3') - 1, pop_4=was('pop 4') - 1.5, pop_5=was('pop 5') - 1.5, pop_2=was('large wall'), tunnel=was('droplet') - 1.5, nest_join=was('two become one'), nest_pop=was('froth pop') - 1)
SKIN = was('skin lets go') - 4; HONEY = was('honey'); STRAND = was('strand'); SLIP = was('slips out') - 1; GULP = was('swallowed') - 1; WHEAT = max(was('gust 1'), was('gust 2'), was('gust 3')); SHAKE = was('wobbles'); BLOW = was('she blows') - 3; WIRE = was('leaves the wire'); BREATH_IN = was('small breath in'); LAUGH = was('laughs') + 4; GIANT = was('breath bed 57') + 4.0            # .7 of it is what the split between the two rooms takes away
if __name__ == '__main__':
    foam(); pops(); proton(); field(); cabin(); giant(); np.save(H / 'in/stems/sounds2_near.npy', pane(NEAR)); np.save(H / 'in/stems/sounds2_far.npy', pane(FAR))
    for t, n, d in sorted(LOG): print(f'{t:6.2f} s  {n:38s} {d:6.1f} dB')
    (H / 'in/used2.txt').write_text(json.dumps(dict(freesound=sorted(USED), astra=sorted(MADE)))); print('recordings:', *sorted(USED)); print('made by Astra:', *sorted(MADE)); assert np.isfinite(NEAR).all() and np.isfinite(FAR).all()
