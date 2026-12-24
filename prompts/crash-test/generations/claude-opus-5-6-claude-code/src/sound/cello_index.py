"""measures every note of the solo cello (Karoryfer x bigcat cello, CC0): real pitch, attack, length, loudness -> cello.json"""
import glob, re, json, numpy as np, soundfile as sf, os
from multiprocessing import Pool
N = dict(c=0, d=2, e=4, f=5, g=7, a=9, b=11)
def f0(s, sr, m):
    """median pitch in midi near m, from many short autocorrelations"""
    F = 440 * 2 ** ((m - 69) / 12); w = int(sr / F * 6); out = []
    for i in range(0, max(1, len(s) - 2 * w), sr // 20):
        a = s[i:i + 2 * w] - s[i:i + 2 * w].mean(); n = 1 << int(np.ceil(np.log2(4 * w))); r = np.fft.irfft(np.abs(np.fft.rfft(a, n)) ** 2)[:w]; lo, hi = int(sr / F / 1.07), int(sr / F * 1.07) + 2; k = lo + int(np.argmax(r[lo:hi]))
        if 0 < k < w - 1: y0, y1, y2 = r[k - 1:k + 2]; q = k + .5 * (y0 - y2) / (y0 - 2 * y1 + y2 - 1e-12); out.append(69 + 12 * np.log2(sr / q / 440))
    return (float(np.median(out)), float(np.percentile(out, 90) - np.percentile(out, 10))) if out else (m, 0)
def one(f):
    x, sr = sf.read(f, dtype='float32', always_2d=True); b = os.path.basename(f)[:-4]; m = re.match(r'([a-g])([b#]?)(\d)', b.lower()); g = N[m[1]] + dict(b=-1).get(m[2], 1 if m[2] else 0) + 12 * (int(m[3]) + 1); s = x.mean(1); h = sr // 200; e = np.sqrt((s[:len(s) // h * h].reshape(-1, h) ** 2).mean(1)); pk = np.percentile(e, 98)
    i0 = int(np.argmax(e > pk * .04)) * h; i1 = int(np.argmax(e > pk * .6)) * h; last = (len(e) - int(np.argmax(e[::-1] > pk * .35))) * h
    if 'sus' in f: p, vib = f0(s[i1 + sr // 8:min(last, i1 + 3 * sr)], sr, g)
    else: p, vib = f0(s[i1 + sr // 50:i1 + sr // 3], sr, g)
    return f, b, g, round(p, 3), round(vib, 2), i0, i1, last, sr, len(x), float(np.sqrt((s[i1:max(i1 + 100, last)] ** 2).mean()) if 'sus' in f else pk), x.shape[1]
if __name__ == '__main__':
    out = {}
    with Pool(8) as P:
        for k in ('sus', 'staccato', 'pizzcato'):
            R = P.map(one, sorted(glob.glob(f'lib/cello/Samples/{k}/*.wav'))); out[k] = [dict(zip('f b g p vib i0 i1 last sr n rms ch'.split(), r)) for r in R]
            print(k, len(R), 'range', min(r[2] for r in R), max(r[2] for r in R), 'names', R[0][1], R[-1][1], 'ch', {r[11] for r in R}, 'sr', {r[8] for r in R}); print('   offs', np.round(np.percentile([r[3] - r[2] for r in R], [0, 5, 25, 50, 75, 95, 100]), 2), 'attack ms', np.round(np.percentile([(r[6] - r[5]) / r[8] * 1000 for r in R], [5, 50, 95])), 'length', np.round(np.percentile([(r[7] - r[6]) / r[8] for r in R], [5, 50, 95]), 2), 'vib', np.round(np.percentile([r[4] for r in R], [5, 50, 95]), 2))
            if k == 'sus': print(' '.join(f"{r[1]}:{r[3] - r[2]:+.2f}/{r[4]:.2f}/{(r[7] - r[6]) / r[8]:.1f}s/{(r[6] - r[5]) / r[8] * 1000:.0f}ms/{20 * np.log10(r[10]):.0f}" for r in R))
    json.dump(out, open('cello.json', 'w'))
