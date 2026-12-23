"""Measure and draw. check.py [out prefix]"""
from mix import *
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from scipy.signal import spectrogram, coherence
def load(n): return np.load(f"{CACHE}/last_{'mix' if n == 'sound' else n[6:]}.npy") / 8388608.
def wav_ok():
    """the files themselves, read back"""
    for n in ('sound', 'sound_air', 'sound_foley', 'sound_clocks', 'sound_music', 'sound_room'):
        b = np.frombuffer(open(f'{OUT}/{n}.wav', 'rb').read(), np.uint8); i = bytes(b[:200]).index(b'data') + 8; q = np.zeros((len(b[i:]) // 3, 4), np.uint8); q[:, 1:] = b[i:i + len(q) * 3].reshape(-1, 3); q = q.view('<i4').reshape(-1, 2) >> 8
        print(n, q.shape, 'same as mixed:', bool(np.array_equal(q, np.load(f"{CACHE}/last_{'mix' if n == 'sound' else n[6:]}.npy"))), end='; ')
    print()
def spec(ax, x, title, a=0, b=40, nf=4096, vmin=-120, vmax=-35):
    s = x[int(a * SR):int(b * SR)].mean(1); hop = max(64, len(s) // 2600); f, t, S = spectrogram(s, SR, nperseg=nf, noverlap=max(0, nf - hop)); ax.pcolormesh(t + a, f[1:], 10 * np.log10(S[1:] + 1e-14), vmin=vmin, vmax=vmax, cmap='magma', shading='nearest', rasterized=True); ax.set_yscale('log'); ax.set_ylim(30, 20000); ax.set_xlim(a, b); ax.locator_params(axis='x', nbins=40); ax.set_title(title, fontsize=9, pad=2); ax.tick_params(labelsize=7)
def onset(x, t, w=.06):
    """moment of the steepest rise nearest to t, from the envelope above 300 Hz (whole band for the low ones)"""
    a = int((t - w) * SR); s = x[max(0, a):int((t + w) * SR)]; best = None
    for lo in (300, 2000, 60):
        e = envelope(bp(s, lo, None, 1), .0015); e = e[::24]; d = np.log(e + 1e-6); g = d[4:] - np.array([d[max(0, i - 6):i + 1].min() for i in range(len(d) - 4)]); pk_ = [i for i in range(2, len(g) - 2) if g[i] > .45 and g[i] >= g[i - 2:i + 3].max()]
        for i in pk_:
            j = i + 4; th = (e[max(0, j - 10):j].min() + e[j:j + 6].max()) / 2; q = max(0, j - 10) + int(np.argmax(e[max(0, j - 10):j + 6] > th)); c = (max(0, a) + q * 24) / SR - t
            if best is None or abs(c) < abs(best): best = c
        if best is not None and abs(best) < .010: break
    return best
def numbers():
    out = f'{ROOT}/out/sound'; names = ['sound', 'sound_air', 'sound_foley', 'sound_clocks', 'sound_music', 'sound_room']; X = {n: load(n) for n in names}; m = X['sound']
    print('length', {n: len(v) for n, v in X.items()}, 'sum error', np.abs(sum(X[n] for n in names[1:]) - m).max()); print(f'LUFS {integrated(m):.2f} true peak {truepeak(m):.2f} dBTP  DC {m.mean(0)}  first/last {np.abs(m[0]).max():.1e} {np.abs(m[-1]).max():.1e}')
    t, l, _ = loud(m); mo = m.mean(1); tm, lm, _ = loud(np.c_[mo, mo] ); seg = lambda a, b, l=l: -.691 + 10 * np.log10(np.mean(10 ** ((l[(t >= a) & (t < b)] + .691) / 10)))
    SG = [(0, 2.7, 'sky'), (2.7, 6.3, 'earth, shelves'), (6.3, 11.4, 'jar'), (11.6, 12.4, 'opening'), (12.6, 16.6, 'dress'), (17.4, 19.8, 'depth'), (19.8, 22.2, 'rush'), (22.4, 24.5, 'clocks dense'), (24.5, 27, 'slowing'), (27, 30, 'nearly still'), (30.9, 32.8, 'weightless'), (33.0, 33.6, 'strike'), (34, 35.3, 'drop'), (35.3, 36.0, 'landing'), (36.0, 38, 'leaves'), (38, 39.6, 'steps')]
    for a, b, n in SG: s = m[int(a * SR):int(b * SR)]; c = np.corrcoef(s.T)[0, 1]; print(f'{a:5.1f}-{b:4.1f} {n:15s} {seg(a, b):6.1f} LUFS  max mom. {l[(t >= a) & (t < b)].max():6.1f}  mono loss {seg(a, b) - seg(a, b, lm):5.1f}  corr {c:5.2f}  stems', ' '.join(f"{k[6:]} {(lambda q: -.691 + 10 * np.log10((kw(q) ** 2).mean(0).sum() + 1e-12))(X[k][int(a*SR):int(b*SR)]):.0f}" for k in names[1:]))
    # samples that jump: a click is a step the neighbourhood does not explain
    d2 = np.abs(np.diff(m, 2, axis=0)).max(1); loc = np.sqrt(np.convolve(d2 ** 2, np.ones(961) / 961, 'same')); z = d2 / (loc + 1e-5); q = np.nonzero(z > 19)[0]; q = q[np.r_[True, np.diff(q) > 480]] if len(q) else q; print('possible clicks', [(round(i / SR, 3), round(float(z[i]))) for i in q][:30])


def events():
    """every tagged sound measured alone, as it was laid into its bus (true position in the film, before anything covers it)"""
    E = [];
    for b in ('foleya', 'foleyb', 'foleyc', 'clocksa', 'clocksb'): E += [e for e in json.load(open(f'{BUS}/{b}_ev.json')) if len(e) == 4 and not e[0].startswith('creak')]
    E.sort(key=lambda e: e[1]); D = np.array([e[2] - e[1] for e in E]) * 1000; print('events measured alone: planned, measured, error ms'); print('; '.join(f'{e[0]} {e[1]:.3f} {e[2]:.3f} {d:+.1f}' for e, d in zip(E, D) if e[0] not in ('tick', 'watch', 'lamp out', 'step') or abs(d) > 10))
    for k in ('tick', 'watch', 'lamp out', 'step'): q = np.array([d for e, d in zip(E, D) if e[0] == k]); print(f'{k}: {len(q)}, median {np.median(q):+.1f} ms, worst {q[np.abs(q).argmax()]:+.1f}, within 10 ms {np.mean(np.abs(q) <= 10) * 100:.0f} %') if len(q) else None
    print(f'{len(E)} events alone, {int((np.abs(D) > 10).sum())} beyond 10 ms')


def pictures(w):
    out = f'{ROOT}/out/sound'; names = ['sound', 'sound_air', 'sound_foley', 'sound_clocks', 'sound_music', 'sound_room']; X = {n: load(n) for n in names}; m = X['sound']; t, l, _ = loud(m)
    if w == 'b': return second(X, m, out)
    fig, ax = plt.subplots(4, 1, figsize=(20, 14), dpi=80, gridspec_kw=dict(height_ratios=[1.1, 1.8, 1.8, 1.8])); ax[0].plot(t, l, 'k', lw=1.2, label='mix, momentary')
    for n in names[1:]: tq, lq, _ = loud(X[n]); ax[0].plot(tq, lq, lw=.8, label=n[6:])
    ax[0].set_ylim(-70, -5); ax[0].set_xlim(0, 40); ax[0].grid(alpha=.3); ax[0].legend(ncol=6, fontsize=8); ax[0].locator_params(axis='x', nbins=40)
    spec(ax[1], m, 'mix'); spec(ax[2], X['sound_foley'], 'foley'); spec(ax[3], X['sound_air'], 'air'); fig.tight_layout(pad=.4); fig.savefig(f'{out}/check_a.jpg', pil_kwargs=dict(quality=80)); plt.close(fig)


def second(X, m, out):
    fig, ax = plt.subplots(4, 1, figsize=(20, 14), dpi=80); spec(ax[0], X['sound_clocks'], 'clocks'); spec(ax[1], X['sound_music'], 'music'); spec(ax[2], X['sound_room'], 'room'); spec(ax[3], m, 'mix 34.5 to 40', 34.5, 40, 1024); fig.tight_layout(pad=.4); fig.savefig(f'{out}/check_b.jpg', pil_kwargs=dict(quality=80))


if __name__ == '__main__':
    if sys.argv[1] == 'n': wav_ok(); numbers()
    elif sys.argv[1] == 'e': events()
    else: pictures(sys.argv[1])
