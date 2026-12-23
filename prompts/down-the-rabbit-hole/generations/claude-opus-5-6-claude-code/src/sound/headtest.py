"""Is right right, is ahead ahead: a click placed round the head, and the hero lamp in the picture's own frame"""
from core import *
for n, p in (('right', (1, 0, 0)), ('left', (-1, 0, 0)), ('ahead', (0, 1, 0)), ('behind', (0, -1, 0))):
    B = Bus('t'); B.at(bp(np.r_[1., np.zeros(2000)], 200, 9000), 1.0, head=p, send=None); y = B.dry[SR - 10:SR + 300]; print(f'{n:7s} L-R {10*np.log10((y[:,0]**2).sum()/(y[:,1]**2).sum()):6.1f} dB   first ear L {np.argmax(abs(y[:,0])>abs(y[:,0]).max()*.3)-10} R {np.argmax(abs(y[:,1])>abs(y[:,1]).max()*.3)-10} samples')
P = GLOW['P']; [print(t, 'lamp H1 right/ahead/up', np.round(rel([t], P[0, int(t * 60)][None].astype(float))[0], 2)) for t in (5, 7, 9, 11, 15)]; w = next(p for n, p, _ in SCENE['static'] if n.startswith('CLK_pocketwatch_L')); [print(t, 'watch', np.round(rel([t], np.array([w]))[0], 2)) for t in (36, 37, 38, 39, 39.9)]
print('watch, side to side at 38.6 to 39.6:', end=' '); c = np.load(f'{CACHE}/last_clocks.npy')[int(38.6 * SR):int(39.6 * SR)].astype(float); print(np.round(20 * np.log10(c.std(0) / 8388608), 1))
