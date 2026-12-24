"""measures the plucked and tremolo string samples again with a harmonic comb (fundamental and overtones 2-5) and corrects index.json where the first measure was more than 8 cents wrong"""
import json, numpy as np, orch
from multiprocessing import Pool
D = json.load(open('index.json'))
def one(a):
    k, i, s = a; x, sr = orch.load(orch.LIB + s['f']); y = x[s['i1'] + int(.03 * sr):s['i1'] + int(.03 * sr) + int((.7 if k.endswith('P') else 1.6) * sr)].mean(1); n = 1 << 18; S = np.abs(np.fft.rfft(y * np.hanning(len(y)), n)); S = np.sqrt(S); c = np.arange(-70, 71, 1); F = 440 * 2 ** ((s['g'] - 69) / 12) * 2 ** (c / 1200); q = np.zeros(len(c)); ax = np.arange(len(S))
    for h in (1, 2, 3, 4, 5): v = np.interp(F * h * n / sr, ax, S); q += v / (S[int(40 * n / sr):].max()) * (1 if h < 4 else .6)
    return k, i, s['g'] + c[int(np.argmax(q))] / 100, float(q.max() / (np.median(q) + 1e-9))
if __name__ == '__main__':
    J = [(k, i, s) for k in ('cbP', 'vcP', 'vlaP', 'vlnP', 'vlaT', 'vlnT', 'cb', 'vc', 'vla', 'vln') for i, s in enumerate(D[k])]; ch = {}
    with Pool(8) as P:
        for k, i, p, sure in P.imap(one, J, 8):
            o = D[k][i]; old = o['p'] if abs((o['p'] - o['g'] + 6) % 12 - 6) < .67 and abs(o['p'] - o['g']) < 1 else o['g']
            if abs(p - old) > .08 and sure > 1.25: ch.setdefault(k, []).append((o['f'].split('/')[-1][:-4], round(old - o['g'], 2), round(p - o['g'], 2), round(sure, 1))); 
            if sure > 1.25: o['p'] = p
    for k, v in ch.items(): print(k, len(v), v[:14])
    json.dump(D, open('index.json', 'w'))
