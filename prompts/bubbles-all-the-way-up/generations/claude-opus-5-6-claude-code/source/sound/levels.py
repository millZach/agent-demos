"""How loud is every sound at its moment?  python levels.py        the old sounds, group by group (design.py)      python levels.py 2     the new ones (design2.py)
Two numbers: loudest 50 ms as a level meter hears it (K) and as the ear hears quiet things (A curve: deep tones count little)."""
import sys, numpy as np, design as D
from scipy.ndimage import uniform_filter1d
SR = 48000; N = D.N
def weigh(x, kind):
    f = np.fft.rfftfreq(len(x), 1 / SR); f2 = f * f
    if kind == 'A': g = 1.2589 * 12194 ** 2 * f2 * f2 / ((f2 + 20.6 ** 2) * np.sqrt((f2 + 107.7 ** 2) * (f2 + 737.9 ** 2)) * (f2 + 12194 ** 2))
    else: g = (f2 / (f2 + 38. ** 2)) * np.sqrt((1 + 2.512 * (f / 1500) ** 4) / (1 + (f / 1500) ** 4))
    return np.fft.irfft(np.fft.rfft(x, axis=0) * g[:, None], len(x), axis=0)
def loud(x, sec=.05): return 10 * np.log10(np.maximum(uniform_filter1d((x.astype(float) ** 2).mean(1), int(sec * SR), mode='nearest'), 1e-12))
W = [('pops', 'pop 1', 54.8, 55.1), ('pops', 'large wall', 56.3, 57.0), ('pops', 'pop 3', 57.2, 57.55), ('pops', 'pop 4', .5, .9), ('pops', 'droplet', 1.1, 1.65), ('pops', 'pop 5', 1.7, 2.1), ('pops', 'two become one', 2.7, 3.55), ('pops', 'froth pop', 3.56, 4.2),
     ('proton', 'skin is pulled', 3.7, 4.42), ('proton', 'skin lets go', 4.45, 4.95), ('proton', 'honey', 5.05, 5.8), ('proton', 'strand', 6.25, 6.5), ('proton', 'slips out', 6.8, 7.1), ('proton', 'swallowed', 7.45, 7.9), ('field', 'gust 1', 13.6, 14.1), ('field', 'gust 2', 14.5, 15.0), ('field', 'gust 3', 15.4, 16.0), ('field', 'between', 13.15, 13.35),
     ('cabin', 'trembles', 19.25, 19.7), ('cabin', 'wobbles', 19.78, 20.6), ('cabin', 'she blows', 20.9, 21.9), ('cabin', 'leaves the wire', 22.45, 22.7), ('cabin', 'small breath in', 22.9, 23.3), ('cabin', 'laughs', 23.38, 24.0), ('cabin', 'ship', 24.3, 25.0), ('foam', 'foam 54', 53.8, 54.2), ('foam', 'foam 55.5', 55.3, 55.7), ('foam', 'foam 57', 56.7, 57.1), ('foam', 'foam 0', 0., .5), ('foam', 'foam 2.4', 2.2, 2.6), ('giant', 'breath 55.6', 55.5, 55.7), ('giant', 'breath 56.9', 56.6, 57.2), ('giant', 'breath 58.4', 58.2, 58.6)]
def groups(M):
    G = {}
    for g in ('foam', 'pops', 'proton', 'field', 'cabin', 'giant'): M.NEAR[:] = 0; M.FAR[:] = 0; getattr(M, g)(); G[g] = (M.NEAR + M.FAR * .8).copy()
    return G
BED = [('foam', 'bed 54.3', 54.1, 54.5), ('foam', 'bed 55.4', 55.2, 55.45), ('foam', 'bed 57', 56.75, 57.2), ('foam', 'bed 0', 0., .55), ('foam', 'bed 2.4', 2.05, 2.9), ('field', 'wheat 13.2', 13.0, 13.4), ('cabin', 'ship 24.6', 24.2, 25.), ('giant', 'breath bed 57', 56.5, 57.3)]          # beds: the middle value, not the loudest tick
if __name__ == '__main__':
    import json, pathlib
    new = '2' in sys.argv[1:]
    if new: import design2 as M
    else: M = D
    G = groups(M); L = {g: (loud(weigh(x, 'K')), loud(weigh(x, 'A'))) for g, x in G.items()}; R = {}
    for g, n, a, b in W: i, j = int(a % 57.6 * SR), int(b % 57.6 * SR); assert L[g][0].shape == (N,) and j > i, (g, n, a, b, L[g][0].shape); R[n] = [round(float(L[g][q][i:j].max()), 1) for q in (0, 1)]
    for g, n, a, b in BED: i, j = int(a % 57.6 * SR), int(b % 57.6 * SR); R[n] = [round(float(np.median(L[g][q][i:j])), 1) for q in (0, 1)]
    P = pathlib.Path(__file__).resolve().parent / 'out/look'; f = P / ('levels2.json' if new else 'levels1.json'); f.write_text(json.dumps(R)); old = json.loads((P / 'levels1.json').read_text())
    for n, v in R.items(): print(f'{n:18s} K {v[0]:6.1f}  A {v[1]:6.1f}' + (f'     before K {old[n][0]:6.1f}  A {old[n][1]:6.1f}     change K {v[0] - old[n][0]:+5.1f}  A {v[1] - old[n][1]:+5.1f}' if new else ''))
