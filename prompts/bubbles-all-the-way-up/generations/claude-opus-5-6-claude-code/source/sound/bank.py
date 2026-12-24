"""The instruments: reads every recorded note once, measures its true pitch, where it begins, where it sings and where it ends. -> in/bank/*.npy + in/bank/index.json      python bank.py
Strings: VSCO 2 CE (violins, violas, cellos, solo violin, bass), Karoryfer x bigcat cello, D. Smolken's double bass. Glass: wine glasses struck and rubbed. Handpan: 12 notes of one pan. All CC0."""
import os
for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"): os.environ[k] = "1"
import json, re, subprocess, sys, pathlib, numpy as np, soundfile as sf
from concurrent.futures import ThreadPoolExecutor
from scipy.signal import resample_poly
from scipy.ndimage import uniform_filter1d
H = pathlib.Path(__file__).resolve().parent; B = H / 'in/bank'; SR = 48000
PC = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
def midi(s): m = re.fullmatch(r'([A-Ga-g])(#|b|s)?(-?\d)', s); return PC[m[1].upper()] + {'#': 1, 's': 1, 'b': -1, None: 0}[m[2]] + 12 * (int(m[3]) + 1)
def load(f, ss=None, t=None):
    if str(f).endswith('.wav'):
        x, sr = sf.read(f, dtype='float32', always_2d=True); x = x if x.shape[1] == 2 else np.repeat(x[:, :1], 2, 1)
        return resample_poly(x, 160, 147, axis=0).astype('f4') if sr == 44100 else x if sr == 48000 else resample_poly(x, SR, sr, axis=0).astype('f4')
    c = ['ffmpeg', '-v', 'error', *(['-ss', str(ss)] if ss is not None else []), *(['-t', str(t)] if t else []), '-i', str(f), '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-']
    return np.frombuffer(subprocess.run(c, capture_output=True, check=True).stdout, 'f4').reshape(-1, 2).copy()
def comb(x, g, span=1.6, step=.01, H_=6):
    """pitch (midi) near g: the fundamental whose overtones hold the most"""
    m = x.mean(1); n = 1 << 18; m = m[:n]; S = np.sqrt(np.abs(np.fft.rfft(m * np.hanning(len(m)), n))); c = np.arange(-span, span, step) + g; f = 440 * 2 ** ((c - 69) / 12); q = np.zeros(len(c)); ax = np.arange(len(S))
    for h in range(1, H_ + 1): q += np.interp(f * h * n / SR, ax, S) * (1 if h < 5 else .6)
    return float(c[int(np.argmax(q))])
def one(job):
    k, f, g, dyn, tag, ss, t = job; x = load(f, ss, t); m = x.mean(1); e = np.sqrt(uniform_filter1d(m.astype(float) ** 2, 1200, mode='nearest'))[::480]; plucked = k in ('glass', 'pan')
    pk = np.percentile(e, 98) if not plucked else e.max(); a = int(np.argmax(e > pk * .04)); s = int(np.argmax(e > pk * (.62 if not plucked else .8))); last = len(e) - 1 - int(np.argmax(e[::-1] > pk * (.33 if not plucked else .003)))
    if plucked:
        q = np.abs(x).max(1); i = int(np.argmax(q > q.max() * .12)); x = x[max(0, i - 96):]; w = x[int(.06 * SR):int(1.2 * SR)].mean(1); n = 1 << 19; S = np.abs(np.fft.rfft(w * np.hanning(len(w)), n)); lo, hi = [int(440 * 2 ** ((g + o - 69) / 12) * n / SR) for o in (-1.5, 1.5)]; j = lo + int(np.argmax(S[lo:hi])); p = 69 + 12 * np.log2(j * SR / n / 440); L = min(len(x), last * 480 - i + 96 + 4800); x = x[:max(L, 4000)]; f_ = min(len(x) // 3, int(.35 * SR)); x[-f_:] *= np.cos(np.linspace(0, np.pi / 2, f_))[:, None] ** 2; x[:48] *= np.linspace(0, 1, 48)[:, None]; r = float(np.sqrt((x[96:96 + int(.25 * SR)] ** 2).mean())); d = dict(a=0, s=96, e=len(x))
    else:
        y = x[(s + 12) * 480:min(last, s + 320) * 480]; p = comb(y, g, 1.3 if k != 'rub' else 1.6, H_=6 if k != 'rub' else 2); r = float(np.sqrt((y ** 2).mean())); d = dict(a=max(0, a - 1) * 480, s=s * 480, e=last * 480)
    name = f"{k}_{tag}"; np.save(B / f'{name}.npy', x.astype('f4')); return dict(k=k, n=name, p=round(p, 3), g=g, dyn=dyn, r=r, len=len(x), **d)
def jobs():
    J = []; S = H / 'in/strings'
    for f in sorted((S / 'violins').glob('*.wav')): m = re.search(r'_([A-G]#?\d)_v(\d)', f.name); J.append(('vln', f, midi(m[1]) + 12, int(m[2]) - 1, f'{m[1].replace("#", "s")}_{m[2]}', None, None))
    for f in sorted((S / 'violas').glob('*.wav')): m = re.search(r'_([A-G]#?\d)_v(\d)', f.name); J.append(('vla', f, midi(m[1]) + 12, int(m[2]) - 1, f'{m[1].replace("#", "s")}_{m[2]}', None, None))
    for f in sorted((S / 'cellos').glob('*.wav')): m = re.search(r'_([A-G]#?\d)_v(\d)_(\d)', f.name); J.append(('vc', f, midi(m[1]) + 12, 0 if m[2] == '1' else 1, f'{m[1].replace("#", "s")}_{m[2]}{m[3]}', None, None))
    for f in sorted((S / 'bass1').glob('*.wav')): m = re.search(r'_([A-G]#?\d)_v(\d)', f.name); J.append(('cb', f, midi(m[1]) + 12, 0 if m[2] == '1' else 1, f'v{m[1].replace("#", "s")}_{m[2]}', None, None))
    for f in sorted((S / 'cello').glob('*.wav')): m = re.match(r'([A-G]b?\d)_(\w+)_(\w)', f.name); J.append(('solovc', f, midi(m[1]) + 12, dict(p=0, mp=.35, mf=.7, f=1)[m[2]], f.stem, None, None))
    for f in sorted((H / 'in/violin').glob('*.wav')): m = re.search(r'_([A-G]\d)_(\w)', f.name); J.append(('solovn', f, midi(m[1]), dict(p=0, f=1)[m[2]], f'{m[1]}_{m[2]}', None, None))
    for f in sorted((H / 'in/bass').glob('arco_*_*_*.wav')): m = re.fullmatch(r'arco_([a-g]b?\d)_(pp|p|mf|f)_(up|down)', f.stem); m and J.append(('cb', f, midi(m[1]), dict(pp=0, p=.3, mf=.6, f=1)[m[2]], f'o{f.stem[5:]}', None, None))
    for f in sorted((H / 'in/glass').glob('Sustains*.wav')): m = re.search(r'glass\d_([A-G]s?\d)_(\w+?)_', f.name); J.append(('rub', f, midi(m[1]), dict(Slow=0, Fast=1)[m[2]], f'{m[1]}_{m[2]}', None, None))
    for i, hz, T in ((352063, 377, [.42]), (209581, 1140, [9.17, 13.93, 19.51, 25.2]), (716907, 657, [.71]), (530243, 958, [1.34, 4.48]), (193823, 560, [.58, 7.32, 14.55]), (193823, 816, [23.05, 31.74, 35.88]), (478038, 1880, [.07, 2.79, 5.22, 7.72]), (478038, 752, [9.89, 12.64, 15.24])):
        for j, t in enumerate(T): J.append(('glass', H / f'in/fs/{i}.mp3', 69 + 12 * np.log2(hz / 440), j, f'{i}_{hz}_{j}', max(0, t - .04), min(6.5, (T[j + 1] - t) if j + 1 < len(T) else 6.5) if i != 209581 else 4.4))
    for n, i in dict(C3=587412, D3=587418, E3=587413, F3=587414, G3=587415, A3=587411, C4=587417, D4=587407, E4=587410, F4=587408, G4=587409, A4=587416).items(): J.append(('pan', H / f'in/handpan/fs{i}.mp3', midi(n), 0, n, None, None))
    return J
if __name__ == '__main__':
    B.mkdir(parents=True, exist_ok=True); J = jobs()
    with ThreadPoolExecutor(6) as E: R = list(E.map(one, J, chunksize=4))
    (B / 'index.json').write_text(json.dumps(R)); K = {}
    for r in R: K.setdefault(r['k'], []).append(r)
    for k, L in K.items(): L.sort(key=lambda r: (r['p'], r['dyn'])); print(f"## {k} {len(L)}  off by (cents): " + ' '.join(f"{r['n'][len(k) + 1:]}:{(r['p'] - r['g']) * 100:+.0f}/{(r['s'] - r['a']) / 480:.0f}/{(r['e'] - r['s']) / SR:.1f}s/{20 * np.log10(r['r']):.0f}" for r in (L if len(L) < 40 else L[::4])))
