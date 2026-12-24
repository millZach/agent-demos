"""tuck.py : where the hand or a leg presses the robe in, the under-robe behind it came through as a white leaf. Here every point of the under-robe that lies outside the robe skirt is laid back beneath it.
  python3 tuck.py [look]      (processor only, half a minute; after cloth.py. `look` only counts)
changes share/cloth_underrobe.pc2 and nothing else; running it twice does no harm"""
import os
for v_ in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS'):
    os.environ[v_] = '1'
import sys, struct, multiprocessing
import numpy as np
R = '/root/work/anime/'
GAP, REACH, SIDE = .010, .12, .035                      # stays this far beneath; how deep a point may have come out; how far aside the nearest robe point may be
NR, NC, UR, UC = 74, 118, 40, 96                        # robe skirt and under-robe are woven like this (cloth.py)
nb = NR * NC
Z = np.load(R + 'tmp/master/cloth_in.npz')


def pc(n):
    h = np.fromfile(f, 'u1', 32) if (f := R + f'share/cloth_{n}.pc2') else None
    n_, k = struct.unpack('<i', h[16:20].tobytes())[0], struct.unpack('<i', h[28:32].tobytes())[0]
    return np.memmap(f, '<f4', 'r', 32, (k, n_, 3)), h


A, _ = pc('robe')
B, head = pc('underrobe')
r0, u0 = Z['robe_v'][:nb].astype('f8'), Z['underrobe_v'].astype('f8')
d = ((u0[:, None] - r0[None]) ** 2).sum(-1)
CAND = np.argpartition(d, 70, 1)[:, :70]               # robe points that can ever lie over this one
rim = np.zeros((NR, NC), bool)
rim[:, :2] = rim[:, -2:] = rim[-1:] = True
rim = rim.ravel()
Q = Z['robe_f']
Q = Q[Q.max(1) < nb]


def normals(X):
    n = np.cross(X[Q[:, 2]] - X[Q[:, 0]], X[Q[:, 3]] - X[Q[:, 1]])
    out = np.zeros_like(X)
    for k in range(4):
        for c in range(3):
            out[:, c] += np.bincount(Q[:, k], n[:, c], len(X))
    return out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-12)


ax = r0.mean(0)
SIGN = np.sign(np.sum(normals(r0) * ((r0 - ax) * [1, 1, 0])))


def near(X, U):
    """the nearest robe point"""
    D = np.zeros(CAND.shape, 'f4')
    for c in range(3):
        D += (X[:, c].astype('f4')[CAND] - U[:, c].astype('f4')[:, None]) ** 2
    return CAND[np.arange(len(U)), D.argmin(1)]


def out(X, N, U, j):
    """how far each point of the under-robe stands out of the robe (+ GAP), and which way is out"""
    v = U - X[j]
    h = np.einsum('ij,ij->i', v, N[j])
    s = np.linalg.norm(v - h[:, None] * N[j], axis=1)
    ok = ~rim[j] & (s < SIDE) & (h < REACH)
    return np.where(ok, np.maximum(h + GAP, 0), 0), N[j], np.where(ok, h, -1)


def calm(D):
    G = D.reshape(UR, UC, 3)
    up, dn = np.concatenate([G[:1], G[:-1]]), np.concatenate([G[1:], G[-1:]])
    return ((G * 2 + np.roll(G, 1, 1) + np.roll(G, -1, 1) + up + dn) / 6).reshape(-1, 3)


def job(f):
    X, U = A[f].astype('f8'), B[f].astype('f8')
    N = normals(X) * SIGN
    j = near(X, U)
    a = out(X, N, U, j)[2]
    M = np.zeros_like(U)
    for k in range(5):
        h, n, _ = out(X, N, U + M, j)
        if not h.any() and k:
            break
        M = calm(M - h[:, None] * n) if k < 3 else M - h[:, None] * n
    b = out(X, N, U + M, near(X, U + M))[2]
    return (U + M).astype('<f4'), (a > .002).sum(), (b > .002).sum(), a.max(), b.max(), np.linalg.norm(M, axis=1).max()


if __name__ == '__main__':
    if 'time' in sys.argv:
        import time
        t = time.time()
        [job(f) for f in (380, 881, 888)]
        print('three pictures', round(time.time() - t, 2), 's')
        sys.exit()
    with multiprocessing.get_context('fork').Pool(24) as p:
        res = p.map(job, range(len(B)), chunksize=8)
    a, b, da, db, m = (np.array([r[k] for r in res]) for k in range(1, 6))
    print('points outside the robe, sum over the film:', a.sum(), '->', b.sum(), '| worst picture', a.max(), 'at', round(a.argmax() / 24, 2), '->', b.max(), 'at', round(b.argmax() / 24, 2), '| largest shift %.1f cm' % (m.max() * 100))
    for t in (5., 16., 25., 36.6, 37., 37.4):
        print(t, a[int(t * 24)], '->', b[int(t * 24)], 'out by %.1f cm -> %.1f' % (da[int(t * 24)] * 100, db[int(t * 24)] * 100))
    S = np.stack([r[0] for r in res]) - B
    for way in (range(1, len(S)), range(len(S) - 2, -1, -1)):     # when the hand lets go the shift fades over some pictures instead of stopping at once: the cloth lies hidden there, so nobody sees it move
        d = 1 if way.step > 0 else -1
        for f in way:
            o = S[f - d] * .72
            S[f] = np.where((np.linalg.norm(S[f], axis=1) < np.linalg.norm(o, axis=1))[:, None], o, S[f])
    jerk = lambda S: np.concatenate([np.zeros((1, S.shape[1])), np.linalg.norm(S[2:] - 2 * S[1:-1] + S[:-2], axis=2), np.zeros((1, S.shape[1]))])
    # in wild moments the nearest point jumps from fold to fold; a shift that jumps would be worse than the leaf, so such points stay as they were, with their neighbours, two pictures before and after
    wild = jerk(S) > .045
    for k in (1, 2):
        wild[k:] |= wild[:-k].copy()
        wild[:-k] |= wild[k:].copy()
    w = 1. - wild
    G = w.reshape(len(w), UR, UC)
    G = np.minimum(G, np.minimum(np.roll(G, 1, 2), np.roll(G, -1, 2)))
    for k in range(3):                                   # soft borders in time and across the cloth, never more than allowed
        H = (G + np.concatenate([G[:1], G[:-1]]) + np.concatenate([G[1:], G[-1:]])) / 3
        H = (H * 2 + np.roll(H, 1, 2) + np.roll(H, -1, 2)) / 4
        G = np.minimum(H, G) if k == 0 else H
    S *= G.reshape(w.shape)[..., None]
    S = np.concatenate([S[:1], (S[:-2] + 2 * S[1:-1] + S[2:]) / 4, S[-1:]])
    V = (B + S).astype('<f4')
    print('points left alone: %.1f %%' % (wild.mean() * 100), '| the shift jerks at most %.1f cm' % (jerk(S).max() * 100), '| largest shift %.1f cm' % (np.linalg.norm(S, axis=2).max() * 100))
    for t in (36.6, 36.8, 37., 37.2, 37.4, 37.6):
        f = int(t * 24)
        X = A[f].astype('f8')
        N = normals(X) * SIGN
        c = out(X, N, V[f].astype('f8'), near(X, V[f].astype('f8')))[2]
        print(t, 'outside', a[f], '->', (c > .002).sum(), '| out by %.1f -> %.1f cm' % (da[f] * 100, c.max() * 100))
    if 'look' not in sys.argv:
        f = R + 'share/cloth_underrobe.pc2'
        with open(f + '.t', 'wb') as h:
            h.write(head.tobytes())
            V.tofile(h)
        os.replace(f + '.t', f)
        print('written', os.path.getsize(f) >> 20, 'MB')
