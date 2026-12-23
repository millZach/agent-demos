"""Third-octave spectra of my synthetic sounds beside real recordings of the same kind"""
from check import *
F3 = 1000 * 2 ** (np.arange(-14, 13) / 3)
def third(x):
    x = x if x.ndim == 1 else x.mean(1); n = max(len(x), 8192); S = np.abs(np.fft.rfft(x, n)) ** 2; f = np.fft.rfftfreq(n, 1 / SR); p = np.array([S[(f >= c / 2 ** (1 / 6)) & (f < c * 2 ** (1 / 6))].sum() for c in F3]) + 1e-20; return 10 * np.log10(p / p.sum())
def env_mod(x): e = envelope(x, .02)[::480]; return float(np.std(20 * np.log10(e + 1e-7)))
air = load('sound_air'); r = rng('cmp'); q = puff(r, .3, 85, 400, .007, .042); q = pk(q, 0); q += .11 * np.pad(pk(puff(r, .16, 1200, 5200, .012, .035), 0), (int(.012 * SR), len(q)))[:len(q)]
P = {'wind at the ears': [('mine 20.2 to 22', air[int(20.2 * SR):22 * SR]), ('mine 34.3 to 35.2', air[int(34.3 * SR):int(35.2 * SR)]), ('real: howl 117611', rec(117611, 4, 5)), ('real: meadow wind 639459', rec(639459, 8, 5)), ('real: cold wind 546871', rec(546871, 20, 5))],
     'a flame blown out': [('mine', q), ('real 204531', rec(204531, .3, .5)), ('real 826338', rec(826338, 1.3, .4)), ('real 204531 b', rec(204531, 6.05, .5))],
     'glass': [('mine 2400', glass(r, 2400, 1, .6, .55)), ('real 193823', rec(193823, 42.85, 1)), ('real 119839', rec(119839, 4.55, .8))],
     'leaves, landing': [('mine 35.4 to 36', load('sound_foley')[int(35.4 * SR):36 * SR]), ('real steps in leaves 861414', rec(861414, 1, 3)), ('real 398267', rec(398267, 6, 5)), ('real fall on dirt 504626', rec(504626, .4, .8))]}
fig, ax = plt.subplots(1, 4, figsize=(20, 4.6), dpi=80)
for x, (n, L) in zip(ax, P.items()):
    for m, y in L: x.semilogx(F3, third(y), lw=2 if 'mine' in m else 1, ls='-' if 'mine' in m else '--', label=f'{m}  var {env_mod(y):.1f} dB')
    x.set_title(n, fontsize=10); x.set_ylim(-50, 0); x.legend(fontsize=7); x.grid(alpha=.3)
fig.tight_layout(); fig.savefig(f'{ROOT}/out/sound/compare_m.jpg', pil_kwargs=dict(quality=85))
