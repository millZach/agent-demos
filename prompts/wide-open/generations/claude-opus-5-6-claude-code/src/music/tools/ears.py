"""Facts about a piece of music. python tools/ears.py [--shot] file ...   (numbers per section and per beat; --shot also draws a spectrogram with the beat grid)"""
import subprocess, sys, os, numpy as np
from scipy.ndimage import gaussian_filter1d, median_filter
SR = 48000; BPM = float(os.environ.get('BPM', 137)); BEAT = 60 / BPM; BAR = 4 * BEAT; H = 240; N = 2048
NOTE = 'C C# D D# E F F# G G# A A# B'.split()
def load(f, ch=2): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', str(ch), '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, 'f4').reshape(-1, ch).astype(float)
def db(v): return 10 * np.log10(np.mean(np.square(v)) + 1e-12)
def spec(m, n=N, h=H):
    m = np.pad(m, (n // 2, n)); k = (len(m) - n) // h; w = np.lib.stride_tricks.sliding_window_view(m, n)[::h][:k]; return np.concatenate([np.abs(np.fft.rfft(w[i:i + 4000] * np.hanning(n), axis=1)).astype('f4') for i in range(0, k, 4000)])      # in pieces: little memory
def onset(S, lo, hi, n=N):
    f = np.fft.rfftfreq(n, 1 / SR); L = np.log1p(S[:, (f >= lo) & (f < hi)]); o = np.r_[0, 0, np.maximum(L[2:] - L[:-2], 0).mean(1)]; return o     # peak sits near the attack
def grid(o, a, b, bpms=None, wide=False):
    """best tempo and beat phase between a and b seconds"""
    t = np.arange(len(o)) * H / SR; k = (t >= a) & (t < b); oo = o[k] - o[k].mean(); tt = t[k]; bpms = np.arange(BPM - 5, BPM + 5, .05) if bpms is None else bpms
    z = [abs((oo * np.exp(-2j * np.pi * q / 60 * tt)).sum()) + .7 * abs((oo * np.exp(-2j * np.pi * q / 30 * tt)).sum()) for q in bpms]; q = bpms[int(np.argmax(z))]
    P = np.arange(0, 60 / q, .002); s = gaussian_filter1d(o, 1); c = [np.interp(np.arange(a, b, 60 / q) + p, t, s).mean() for p in P]; p = P[int(np.argmax(c))]
    return q, p, max(c) / (np.mean(c) + 1e-9)
def key(S, a, b):
    f = np.fft.rfftfreq(N, 1 / SR); s = S[int(a * SR / H):int(b * SR / H)].mean(0) ** 1; m = (f > 110) & (f < 2200); c = np.zeros(12); np.add.at(c, np.round(12 * np.log2(f[m] / 261.626)).astype(int) % 12, s[m]); return c / c.max()
MAJ = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88]); MIN = np.array([6.33, 2.68, 3.52, 5.38, 2.6, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
def keyname(c): r = [(np.corrcoef(c, np.roll(P, k))[0, 1], NOTE[k] + m) for P, m in ((MAJ, ''), (MIN, 'm')) for k in range(12)]; r.sort(reverse=True); return f'{r[0][1]} {r[0][0]:.2f} / {r[1][1]} {r[1][0]:.2f}'
def report(f, shot=False):
    x = load(f); m = x.mean(1); S = spec(m); low = onset(S, 30, 130); hi = onset(S, 200, 12000); D = len(m) / SR; out = [f'==== {f}  {D:.3f} s, whole {db(x):.1f} dB rms, peak {20 * np.log10(np.abs(x).max()):.1f}']
    for name, a, b in (('16-28', 16, 28), ('32-36', 32, 36), ('4-12', 4, 12)):
        q, p, s = grid(low, a * BAR, b * BAR); q2, p2, s2 = grid(hi, a * BAR, b * BAR); out.append(f'  bars {name}: low {q:.2f} BPM strength {s:.1f}, all {q2:.2f} strength {s2:.1f}')
    for sec in range(10):
        a, b = sec * 4 * BAR, (sec + 1) * 4 * BAR; _, p, s = grid(low, a, b, [137.]); _, p2, s2 = grid(hi, a, b, [137.]); w = lambda v: ((v + BEAT / 2) % BEAT - BEAT / 2) * 1000
        # phase relative to the film grid
        p = w(p); p2 = w(p2); out.append(f'  bars {sec * 4:2d}-{sec * 4 + 4:2d}: level {db(x[int(a * SR):int(b * SR)]):6.1f}  kick {p:+4.0f} ms x{s:.1f}  attacks {p2:+4.0f} ms x{s2:.1f}  key {keyname(key(S, a, b))}')
    fr = np.fft.rfftfreq(N, 1 / SR); L = (S[:, (fr > 30) & (fr < 130)] ** 2).sum(1); M = (S[:, (fr > 200) & (fr < 4000)] ** 2).sum(1)
    for lab, a, b in (('beats 48-72', 48, 72), ('beats 108-136', 108, 136), ('beats 140-160', 140, 160)):
        g = lambda E, k: 10 * np.log10(E[int(k * BEAT * SR / H):int((k + 1) * BEAT * SR / H)].mean() + 1e-9)
        out.append(f'  {lab} low ' + ' '.join(f'{g(L, k):.0f}' for k in range(a, b))); out.append(f'  {" " * len(lab)} mid ' + ' '.join(f'{g(M, k):.0f}' for k in range(a, b)))
    # biggest jumps of low energy
    e = 10 * np.log10(np.convolve(L, np.ones(12) / 12, 'same') + 1e-3); 
    for nm, T in (('drop 1', 16 * BAR), ('drop 2', 32 * BAR)):
        i0, i1 = int((T - 2.2) * SR / H), int((T + 2.2) * SR / H); r = e[i0 + 40:i1 + 40] - e[i0:i1]; i = int(np.argmax(r)); a = i0 + i; j = a + int(np.argmax(low[a:a + 60])); out.append(f'  {nm}: low end returns at {j * H / SR:.3f} s ({(j * H / SR - T) / BEAT:+.2f} beats from {T:.3f}), +{r[i]:.0f} dB')
    print('\n'.join(out), flush=True)
    if shot: draw(f, S, m)
def draw(f, S, m, rows=4, T=70.4, out=None, fmax=9000):
    from PIL import Image, ImageDraw
    fr = np.fft.rfftfreq(N, 1 / SR); W = 1800; Hh = 230; fy = np.geomspace(45, fmax, Hh)[::-1]; ix = np.clip(np.searchsorted(fr, fy), 1, len(fr) - 1); im = Image.new('RGB', (W, rows * (Hh + 22))); d = ImageDraw.Draw(im); A = 20 * np.log10(S + 1e-3); top = np.percentile(A, 99.7)
    for r in range(rows):
        a = r * T / rows; tt = a + np.arange(W) / W * T / rows; it = np.clip((tt * SR / H).astype(int), 0, len(S) - 1); v = np.clip((A[it][:, ix].T - top + 62) / 62, 0, 1); rgb = np.stack([np.clip(v * 2.2 - .5, 0, 1), np.clip(v * 1.7 - .75, 0, 1) + .12 * v, np.clip(np.sin(v * np.pi) * .75, 0, 1) + .25 * (v > .85)], 2); y = r * (Hh + 22); im.paste(Image.fromarray((np.clip(rgb, 0, 1) * 255).astype('u1')), (0, y))
        for k in range(int(a / BEAT), int((a + T / rows) / BEAT) + 2):
            X = int((k * BEAT - a) / (T / rows) * W); bar = k % 4 == 0
            if 0 <= X < W: d.line([(X, y + (0 if bar else Hh - 8)), (X, y + Hh)], fill=(255, 255, 255) if k % (16 if BPM == 137 else 12) == 0 else (120, 140, 160) if bar else (90, 200, 120)); bar and d.text((X + 2, y + Hh + 4), str(k // 4), fill=(255, 255, 255))
    p = out or os.path.splitext(f)[0] + '.png'; im.save(p); print('  drawn', p)
if __name__ == '__main__':
    a = [q for q in sys.argv[1:] if not q.startswith('--')]
    for f in a: report(f, '--shot' in sys.argv)
