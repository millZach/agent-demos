"""A3: four small changes on top of A2, after Astra compared A2 with A. Everything else stays to the sample, so this only makes DIFFERENCES: each of the four sounds is taken out of design2.py's own code, changed, and the difference is added to the finished sounds of A2.
python design3.py  -> in/stems/sounds3_near.npy, sounds3_far.npy, in/used3.txt        then mix3.py"""
import json, numpy as np
import design2 as D2
from design2 import *
from scipy.signal import butter, sosfiltfilt
from scipy.interpolate import PchipInterpolator
G = lambda db: 10 ** (db / 20)
band = lambda x, a, b=None: sosfiltfilt(butter(2, a if b is None else [a, b], 'high' if b is None else 'band', fs=SR, output='sos'), x.astype(float), axis=0)          # both ways, so that nothing moves in time
def only(names, fn, direct=True, laid=True):
    """what design2 puts on the two buses for these sounds alone (a layer without a name belongs to the sound before it)"""
    lay0, into0 = D2.lay, D2.into; now = dict(on=False, last=''); NEAR[:] = 0; FAR[:] = 0
    def into1(x, t, far=0.):
        if now['on'] or (now['last'] in names and direct and not now['in']): into0(x, t, far)
    def lay1(x, t, db, far=0., name='', at=None, cap=None): now['last'] = name or now['last']; now['in'] = True; now['on'] = laid and now['last'] in names; lay0(x, t, db, far, name, at, cap); now['on'] = now['in'] = False
    now['in'] = False; D2.into, D2.lay = into1, lay1
    try: fn()
    finally: D2.into, D2.lay = into0, lay0
    return np.stack([NEAR, FAR]).copy()
def span(x): k = np.nonzero(np.abs(x).max((0, 2)) > 1e-9)[0]; return f'{k[0] / SR:.2f} .. {k[-1] / SR:.2f} s' if len(k) else 'nothing'
def buses(x, t, far): NEAR[:] = 0; FAR[:] = 0; into(x, t, far); return np.stack([NEAR, FAR]).copy()
def loudness(x): i = np.nonzero(np.abs(x).max((0, 2)) > 1e-9)[0]; y = (x[0] + .8 * x[1])[i[0]:i[-1] + 1]; return ear(y), ear(y, 'K')
if __name__ == '__main__':
    d = np.zeros((2, N, 2)); say = lambda n, a, b: print(f'{n:34s} {span(a):18s} to the ear {loudness(a)[0]:6.1f} -> {loudness(b)[0]:6.1f} dB   on the meter {loudness(a)[1]:6.1f} -> {loudness(b)[1]:6.1f} dB', flush=True)
    # 1. her breath: 1.5 dB softer in the middle, never quite even, brighter when it is stronger, and it runs out instead of stopping
    a = only({'she blows'}, D2.cabin); b = hp(rec(760345, .55, 2.85, 1.02), 150); b = lp(lp(b, 1500, 1), 5200, 2); b = pan(eq(b, (520, 3., .8)), .12, .4); n = len(b); t = E['bubble_free'] - .03 - n / SR + np.arange(n) / SR; u = np.linspace(0, 1, n); win = np.sin(np.pi * u ** .75) ** .7; e0 = fade((b * win[:, None]).astype('f4'), .35, .4); gain = G(BLOW - ear(e0)); old = buses(e0 * np.float32(gain), t[0], .12); print(f'   the breath of A2 found again: difference {20 * np.log10(np.abs(a - old).max() / np.abs(a).max() + 1e-12):.0f} dB')
    up = np.sin(np.clip((t - t[0]) / .35, 0, 1) * np.pi / 2) ** 2; soften = np.interp(t, [19.95, 20.45, 21.45, 21.9], [0, -1.5, -1.5, -1.])
    w = (1.05 * np.sin(2 * np.pi * 1.15 * t + .6) + .65 * np.sin(2 * np.pi * 2.3 * t + 2.1) + .4 * np.sin(2 * np.pi * 3.9 * t + 4.)) * np.interp(t, [19.8, 20.3, 21.9, 22.4], [0, 1, 1, .4]); lowp = lp(b, 1700, 1); c = lowp * G(w)[:, None] + (b - lowp) * G(1.5 * w - .5)[:, None]; own = 20 * np.log10(np.sqrt(uniform_filter1d((b.astype(float) ** 2).mean(1), int(.12 * SR), mode='nearest')) + 1e-9)
    # from 21.6 s on it follows a line down to nothing, whatever the recording does by itself there
    plain = 20 * np.log10(win + 1e-6) + soften; k = np.searchsorted(t, 21.6); goal = own[k] + plain[k] + PchipInterpolator([21.6, 21.8, 21.95, 22.1, 22.22, 22.32, 22.4, 22.45, 22.5], [0, -1.8, -4.2, -7.6, -11.5, -16.5, -23, -30, -44])(np.clip(t, 21.6, 22.5)); mixin = np.clip((t - 21.6) / .15, 0, 1); lift = np.where(t < 21.6, plain, plain * (1 - mixin) + np.minimum(goal - own, 6.) * mixin); print(f'   at the end the recording itself is raised by at most {(lift[k:] - plain[k]).max():.1f} dB')
    c = (c * (G(lift) * up)[:, None]).astype('f4'); c[-960:] *= np.linspace(1, 0, 960)[:, None].astype('f4'); new = buses(c * np.float32(gain), t[0], .12); d += new - a; say('she blows', a, new)
    for q, y in (('A2', old), ('A3', new)): r = np.sqrt(((y[0] + y[1]).astype(float) ** 2).mean(1)); print(f'   {q} every tenth of a second from 19.7:', ' '.join(f'{20 * np.log10(np.sqrt((r[int(s * SR):int((s + .1) * SR)] ** 2).mean()) + 1e-9):.0f}' for s in np.arange(19.7, 22.6, .1)))
    # 2. honey: 4 dB less of the brittle part, a thin wet film under it; the strand clicks 2 dB softer; the same wet film where the pair slips out
    a = only({'honey is drawn out'}, D2.proton); s = only({'the strand parts'}, D2.proton, laid=False); hit = only({'the strand parts'}, D2.proton, direct=False); dry = (G(-4.7) - 1) * np.stack([band(x, 2600) for x in a + s]); wet = lambda f, l, sp: hp(lp(lp(ast('02', f, l, sp), 2600, 2), 4000, 1), 260, 3)
    x = even(wet(2.62, .82, .84), .35); film = buses(fade(pan(x, -.1, 1.), .22, .34) * np.float32(G(HONEY - 6 - ear(x))), 5.32, .15)
    new = a + s + dry + film; d += dry + film; say('honey and the thin strand', a + s, new); print('   wet film', span(film), ' alone', ' '.join(f'{v:.1f}' for v in loudness(film))); hi = lambda y: 10 * np.log10((band(y[0] + y[1], 3000)[int(5.3 * SR):int(6.2 * SR)] ** 2).mean()); lo = lambda y: 10 * np.log10((band(y[0] + y[1], 260, 2600)[int(5.3 * SR):int(6.2 * SR)] ** 2).mean()); print(f'   above 3 kHz: {hi(a + s):.1f} -> {hi(new):.1f} dB, 260 to 2600 Hz: {lo(a + s):.1f} -> {lo(new):.1f} dB'); d += (G(-2.) - 1) * hit; say('the click of the strand', hit, hit * G(-2.))
    a = only({'the pair slips out'}, D2.proton); x = wet(7.14, .42, .7); film = buses(fade(pan(x, .25, .9), .05, .38) * np.float32(G(SLIP - 7 - ear(x))), E['pair_leaves'] - .06, .2); d += film; say('the pair slips out, wetter', a, a + film)
    # 3. the shaking planet: 2 dB more between 150 and 350 Hz.   4. the wall: 1 dB softer
    a = only({'the planet trembles', 'and shakes'}, D2.cabin, direct=False); v = np.stack([band(y, 125, 420) for y in a]); q = lambda y: band(y[0] + y[1], 150, 350)[int(19.1 * SR):int(21.6 * SR)]; mid = lambda y: 10 * np.log10((q(y) ** 2).mean()); g = next(z for z in np.arange(.2, .6, .005) if mid(a + z * v) - mid(a) >= 2.); x = g * v; d += x; say('the planet trembles and shakes', a, a + x); print(f'   150 to 350 Hz: {mid(a):.1f} -> {mid(a + x):.1f} dB')
    a = only({'the large wall snaps'}, D2.pops, direct=False); d += (G(-1.) - 1) * a; say('the large wall', a, a * G(-1.))
    for n, i in (('near', 0), ('far', 1)): y = np.load(H / f'in/stems/sounds2_{n}.npy'); assert np.abs(y).max() > 0; np.save(H / f'in/stems/sounds3_{n}.npy', (y + d[i]).astype('f4'))
    np.save(H / 'in/stems/changed3.npy', np.abs(d).max((0, 2)) > 1e-8); u2 = json.loads((H / 'in/used2.txt').read_text()); (H / 'in/used3.txt').write_text(json.dumps(dict(freesound=u2['freesound'], astra=sorted(set(u2['astra']) | MADE)))); assert np.isfinite(d).all()
