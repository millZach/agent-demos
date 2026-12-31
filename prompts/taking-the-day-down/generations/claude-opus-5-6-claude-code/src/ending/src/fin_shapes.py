"""All cloth and all threads of the ending, picture by picture, with their speeds (for the blur).   python fin_shapes.py [from=559] [to=840] [pick=1,2,3] [every=1]
Writes data/fin/shape/<picture>_<part>.npz: x positions, v speeds, n calm normals; and data/fin/shape/net.npz with what never changes. Picture k is film second (k - 1) / 30. No card needed."""
import os, sys, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scipy.ndimage import gaussian_filter
from layout import *
from fin_time import *
import fin_move as M, fin_thread as H

kv = dict(a.split('=', 1) for a in sys.argv[1:]); g = lambda k, d: type(d)(kv.get(k, d)); D = f'{DATA}/fin/{os.environ.get("SHAPES", "shape")}'; os.makedirs(D, exist_ok=True); h = 1 / 240; GONE = 22.25


def calm(X, wrap, w):
    """Normals of a smoothed copy: how the cloth lies as a whole."""
    Y = np.dstack([gaussian_filter(X[..., k], w, mode=('nearest', 'wrap' if wrap else 'nearest')) for k in range(3)]); du = np.gradient(Y, axis=1) if not wrap else np.roll(Y, -1, 1) - np.roll(Y, 1, 1); n = np.cross(du, np.gradient(Y, axis=0)); return (n / np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-9) * 32767).astype(np.int16)


def one(k):
    t = (k - 1) / FPS; b = M.band(); t1 = time.time(); lo, hi = t - h, t + h          # nobody reads across the moment of the tear
    if t < T_TEAR <= hi: hi = t
    if lo < T_TEAR <= t: lo = t
    def save(part, f, n): x = f(t); v = (f(hi) - f(lo)) / (hi - lo); np.savez(f'{D}/{k:04d}_{part}.npz', x=x.reshape(-1, 3).astype(np.float32), v=np.clip(v, -6e4, 6e4).reshape(-1, 3).astype(np.float16), **({} if n is None else dict(n=n(x).reshape(-1, 3))))
    if t < T_TEAR: s = b['s'][:, None] * np.ones(300); q = b['q'][None] * np.ones((len(s), 1)); save('whole', lambda t: M.held(s, q, t), lambda x: calm(x, False, 18))
    else:
        if t < GONE: save('band', lambda t: M.loose(t, NET), lambda x: calm(x, False, (14, 12)))
        save('scrap', lambda t: M.scrap(t, SN), lambda x: calm(x, True, (9, 11)))
    save('threads', lambda t: H.tubes(*H.threads(t)), None); return k, time.time() - t1


if __name__ == '__main__':
    t0 = time.time(); NET, SN = M.loose_net(1500, 200), M.polar(2); at = M.scrap_attrs(SN); q = np.load(f'{DATA}/moon.npz', allow_pickle=True); w = lambda a: a.reshape(900, 1800)[::2, ::2]; L = M.loose_attrs(NET); C, G = H.cast(); b = M.band(); from horn import tear
    n0, n1 = SN['T'].shape; i, j = np.meshgrid(np.arange(n1), np.arange(n0 - 1)); a_, b_ = j * n1 + i, j * n1 + (i + 1) % n1; hole = tear(b['X'].astype(np.float64))[0]
    M.sim(); CL = np.arange(T_FREE + .06, LAST + .2, 1 / 60); FL = [M.flight_of_scrap(t) for t in CL]; FL = [(None, None, 1., aim(M.pose(T_FREE)[1] - cam(T_FREE)['pos']))] + FL; CL = np.r_[T_FREE - .1, CL]          # size and place of the scrap at every moment
    from fin_thread import Carrier; K = Carrier('scrap'); LAMP = [K.index(4.4, s_) * [6 / 2, 6 / 2] if s_ < 20 else [np.argmin(np.abs(NET[1][:, 0] + M.YT - s_)), 0] for s_ in (-3.6, 5., 14., 28., 50., 85.)]
    np.savez(f'{D}/net_part{os.getpid()}.npz', scrap_f=np.stack([a_, b_, b_ + n1, a_ + n1], -1).reshape(-1, 4).astype(np.int32), thread_f=H.tube_faces(len(G)), thread_e=np.repeat(1 - .45 * np.linspace(0, 1, H.NP)**.8, 5)[None].repeat(len(G), 0).ravel().astype(np.float32), thread_moon=np.repeat([g_['kind'] == 'moon' for g_ in G], H.NP * 5).astype(np.float32), whole_fade=hole, e=w(q['e']).ravel(), sea=w(q['sea']).ravel(), hole=SN['h'].ravel().astype(np.float32), lamp_at=LAMP, clock=CL, size=np.array([f_[2] for f_ in FL]), way=np.array([way(*f_[3]) for f_ in FL]), **{f'scrap_{k}': v.ravel() for k, v in at.items()}, **{f'band_{k}': v.ravel() for k, v in L.items()})
    os.replace(f'{D}/net_part{os.getpid()}.npz', f'{D}/net.npz')
    ks = [int(v) for v in kv['pick'].split(',')] if 'pick' in kv else range(g('from', K0), g('to', K1) + 1, g('every', 1)); M.sim(); M.moon(); print(f'{len(G)} threads, ready {time.time()-t0:.1f} s', flush=True)
    with ThreadPoolExecutor(g('many', 14)) as io: s = [v for _, v in io.map(one, ks)]
    print(f'{len(s)} pictures, {np.mean(s):.1f} s each, together {time.time()-t0:.1f} s, peak {[l.split()[1] for l in open("/proc/self/status") if l.startswith("VmHWM")][0]} kB\nfinished', flush=True)
