"""python check_music.py A : is every written note really there, and in tune? solo cello: pitch by autocorrelation in the middle of each note. Group and piano: strength and tuning of the partials of every written note"""
import sys, json, numpy as np, soundfile as sf
from scipy.signal import butter, sosfiltfilt
w = sys.argv[1]; SR = 48000; L = json.load(open(f'out/notes_{w}.json')); NN = 'C C# D D# E F F# G G# A A# B'.split(); nm = lambda m: NN[m % 12] + str(m // 12 - 1)
def spec(y, t, d, n=1 << 17): s = y[int(t * SR):int((t + d) * SR)]; return np.abs(np.fft.rfft(s * np.hanning(len(s)), n))
def cents(S, m, k, span=60, n=1 << 17):
    f = 440 * 2 ** ((m - 69) / 12) * k; c = np.arange(-span, span + 1, 2); v = np.interp(f * 2 ** (c / 1200), np.arange(len(S)) * SR / n, S); return int(c[np.argmax(v)]), float(v.max())
solo = sf.read(f'out/stems/{w}_solo.wav')[0].mean(1); out = []
for a, m, t, d in L:
    if a != 'cello' or d < .22 or t > 46.5: continue          # behind the end of the film
    q0, q1 = t + min(.12, d * .3), t + d - .03; F = 440 * 2 ** ((m - 69) / 12); s = solo[int(q0 * SR):int(q1 * SR)]; W = int(.09 * SR); R = []
    for i in range(0, max(1, len(s) - W), SR // 50):
        z = s[i:i + W] - s[i:i + W].mean(); r = np.fft.irfft(np.abs(np.fft.rfft(z, 1 << 14)) ** 2)[:W]; lo, hi = int(SR / F / 1.12), int(SR / F * 1.12) + 1; k = lo + int(np.argmax(r[lo:hi])); y0, y1, y2 = r[k - 1:k + 2]; R.append(1200 * np.log2(SR / (k + .5 * (y0 - y2) / (y0 - 2 * y1 + y2 - 1e-12)) / F))
    S = spec(solo, q0, q1 - q0); f1 = cents(S, m, 1)[1] + cents(S, m, 3)[1]; low = cents(S, m, .5)[1] + cents(S, m, 1.5)[1]; out.append((nm(m), round(t, 2), round(float(np.median(R))), round(float(np.std(R))), 'OCTAVE' if low > .8 * f1 else ''))
print(w, 'cello:', len(out), 'notes; off by more than 12 cents:', [o for o in out if abs(o[2]) > 12 or o[4]] or 'none', '| median', np.median([o[2] for o in out]), 'spread', round(float(np.std([o[2] for o in out])), 1), 'cents | vibrato (std, cents)', round(float(np.median([o[3] for o in out])), 1))
for st in ('grp', 'pno'):
    try: y = sf.read(f'out/stems/{w}_{st}.wav')[0].mean(1)
    except Exception: continue
    bad = []; al = []; n = 0
    for a, m, t, d in L:
        if (a == 'cello') or ((a == 'piano') != (st == 'pno')) or t > 46.4: continue
        n += 1; S = spec(y, t + .04, max(.3, min(d, .8))); ref = np.sort(S)[-200:].mean(); g = [cents(S, m, k) for k in (1, 2, 3)]; k = int(np.argmax([v for _, v in g])); lv = 20 * np.log10(g[k][1] / ref + 1e-9); al.append(g[k][0])
        if lv < -34: bad.append((a, nm(m), round(t, 2), 'weak', round(lv)))
        elif abs(g[k][0]) > 22: bad.append((a, nm(m), round(t, 2), g[k][0]))
    print(' ', st, n, 'notes | tuning median', np.median(al), 'spread', round(float(np.std(al)), 1), '| to look at:', len(bad), bad[:14])
