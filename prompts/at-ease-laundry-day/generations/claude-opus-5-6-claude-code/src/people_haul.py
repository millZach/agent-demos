"""The pull on the rope, taken out of a recording: CMU 79_02 (front crawl done standing: reach, pull to the hip, the other hand comes over the top).
Ten pulls, right hand first. The rope runs as fast as the pulling hand moves back in the recording, slowed to the film's seconds and rounded by the
weight of rope and washing.   people/py/bin/python src/people_haul.py  ->  people_travel.npz"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.dirname(os.path.abspath(__file__))
TAKE, T0, T1, LENGTH, HZ = '79_02', 6.5, 14.04, 8.45, 240
# second in the recording at which the hand takes hold; after the seventh pull it goes on at the third (same hand, same place)
HOLD = [(1.42, 'r'), (1.98, 'l'), (2.47, 'r'), (3.07, 'l'), (3.70, 'r'), (4.33, 'l'), (4.90, 'r'), (3.07, 'l'), (3.70, 'r'), (4.33, 'l')]
JUMP = 7                                                                # pull number 6 (0..) starts at 4.90 = 2.47
SLOW = [1.00, 1.00, 1.00, 1.03, 1.00, .98, 1.00, 1.02, 1.12, 1.16]      # the big wet sheet at the end is heavier


def spans():
    """[(rec from, rec to)] of the ten pulls"""
    a = [h[0] for h in HOLD]; a[6] = 2.47; b = a[1:] + [4.90]; b[5] = 4.90; return list(zip(a, b))


def catches():
    """film seconds at which each hand takes hold, and the end"""
    d = np.array([(b - a) * k for (a, b), k in zip(spans(), SLOW)]); return T0 + np.r_[0, np.cumsum(d)] * (T1 - T0) / d.sum()


def rec_time(t):
    """film second -> (pull number, second in the recording); runs on evenly before and after"""
    c, S = catches(), spans(); t = np.asarray(t, float); k = np.clip(np.searchsorted(c, t, 'right') - 1, 0, 9); a, b = np.array(S).T; return k, a[k] + (t - c[k]) / (c[k + 1] - c[k]) * (b[k] - a[k])


def make():
    from people_rec import Rec
    from scipy.ndimage import gaussian_filter1d as gf
    r = Rec(TAKE); q = slice(int(1.3 * r.fps), int(5.6 * r.fps)); x = (r['LeftUpLeg'] - r['RightUpLeg'])[q].mean(0) * [1, 1, 0]; x /= np.linalg.norm(x); f = -np.cross([0, 0, 1.], x)
    F = np.stack([gf(r[n] @ f, 2.) for n in ('LeftHand', 'RightHand')]); back = np.maximum(0, -np.gradient(F, axis=1) * r.fps); w = back.max(0)       # the hand that goes back pulls
    tt = np.arange(T0 - 1, T1 + 1, 1 / HZ); k, tr = rec_time(tt); v = np.interp(tr * r.fps, np.arange(r.n), w); v[(tt < T0) | (tt > T1)] = 0; c = catches()
    for i in range(10): m = (tt >= c[i]) & (tt < c[i + 1]); v[m] *= (.5 + .5 * 1 / max(v[m].mean(), .1) * v.max() * .4)                        # pulls differ, but no more than they did
    v = gf(v, .062 * HZ)                                                 # weight of the washing
    v *= np.clip((tt - T0) / .12, 0, 1) * np.clip((T1 - tt) / .10, 0, 1) ** .7; s = np.cumsum(v) / HZ; s = s / s[-1] * LENGTH; v = np.gradient(s) * HZ
    np.savez(f'{HERE}/people_travel.npz', t=tt.astype('f8'), s=s, catches=c, hands=np.array([h[1] for h in HOLD]))
    print('takes hold at', c.round(2), 'pulls a second %.2f' % (10 / (c[-1] - c[0]))); print('metres per pull', np.diff(np.interp(c, tt, s)).round(2))
    print('speed: mean %.2f, most %.2f m/s, least between pulls' % (LENGTH / (T1 - T0), v.max()), [round(float(v[(tt > a - .15) & (tt < a + .2)].min()), 2) for a in c[1:-1]], 'monotone', (np.diff(s) >= -1e-9).all(), 'most acceleration %.0f' % np.abs(np.gradient(v) * HZ).max())
    for q in (6.5, 8.7, 11., 11.9, 12.3, 14.04, 15.): print('travel(%.2f) = %.3f' % (q, np.interp(q, tt, s)), end='  ')
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    g, A = plt.subplots(2, 1, figsize=(11, 5), sharex=True); A[0].plot(tt, s); A[1].plot(tt, v); [A[1].axvline(q, c='#bbb') for q in c]; plt.savefig('/work/atease/people/tmp/travel.png', dpi=70)


if __name__ == '__main__': make()
