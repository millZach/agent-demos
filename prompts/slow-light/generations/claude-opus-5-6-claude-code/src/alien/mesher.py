"""The mesher of kit.py, quicker for big shapes: where a neighbouring cell is missing it adds it, and then looks only at what it has added, not at everything again."""
from kit import *
from kit import _C8, _pk, _find
PAIRS = [(a, b) for a in range(8) for b in range(8) if b > a and np.abs(_C8[a] - _C8[b]).sum() == 1]; ROUND = ((0, 0), (-1, 0), (-1, -1), (0, -1))
def _corners(I, L): return _pk(((I[:, None] + _C8[None]) << L).reshape(-1, 3))
def _around(p, ax, db, dc): g = p.copy(); r = np.arange(len(p)); g[r, (ax + 1) % 3] += db; g[r, (ax + 2) % 3] += dc; bad = (g < 0).any(1); g[bad] = 0; return g, bad
def _close(f, lo, h, leaf, inner, rounds):
    """Adds cells until every edge the surface crosses has its four cells. Returns the values at all corners."""
    Ls = sorted(leaf); KU, KV = np.zeros(0, np.int64), np.zeros(0); fresh = {L: leaf[L][0] for L in Ls}; turn = 0
    for turn in range(rounds):
        use = [L for L in Ls if len(fresh.get(L, ()))]
        if not use: break
        ks = {L: _corners(fresh[L], L) for L in use}; U = np.unique(np.concatenate(list(ks.values()))); miss = U[_find(KU, U) < 0]
        if len(miss): X = np.stack([miss & 0xFFFFF, (miss >> 20) & 0xFFFFF, miss >> 40], 1); val = np.array(ev(f, lo + X * h), float); val[val == 0] = 1e-9; at = np.searchsorted(KU, miss); KU, KV = np.insert(KU, at, miss), np.insert(KV, at, val)
        new = {}
        for L in use:
            v = KV[np.searchsorted(KU, ks[L])].reshape(-1, 8) < 0; p, ax = [], []
            for a, b in PAIRS: m = v[:, a] != v[:, b]; p.append(fresh[L][m] + _C8[a]); ax.append(np.full(m.sum(), np.argmax(_C8[b] - _C8[a])))
            p, ax = np.concatenate(p), np.concatenate(ax); _, q = np.unique(_pk(p) * 4 + ax, return_index=True); p, ax = p[q], ax[q]; ok = np.ones(len(p), bool); lost = []
            for db, dc in ROUND:
                g, bad = _around(p, ax, db, dc); split = _find(inner[L][1], _pk(g)) >= 0; ok[split] = False; there = bad | split
                for M in Ls:
                    if M >= L: there |= _find(leaf[M][1], _pk(g >> (M - L))) >= 0
                lost.append((g, ~there))
            G = np.concatenate([g[m & ok] for g, m in lost])
            if len(G): k, o = np.unique(_pk(G), return_index=True); new[L] = (G[o], k)
        for L, (G, k) in new.items(): at = np.searchsorted(leaf[L][1], k); leaf[L] = (np.insert(leaf[L][0], at, G, axis=0), np.insert(leaf[L][1], at, k))
        fresh = {L: G for L, (G, k) in new.items()}
    return KU, KV, turn
def mesh(f, lo, hi, h, size=None, lmax=5, slack=1.7, relax=4, say="", rounds=200):
    """The surface f = 0 as quads. h = finest cell. size(P) = wanted cell size at P (None: h everywhere)."""
    t0 = time.time(); lo = np.asarray(lo, float); top = h * 2 ** lmax; n = np.ceil((np.asarray(hi, float) - lo) / top).astype(int); I = np.stack(np.meshgrid(*[np.arange(k) for k in n], indexing="ij"), -1).reshape(-1, 3); leaf, inner = {}, {}
    for L in range(lmax, -1, -1):
        s = h * 2 ** L; c = lo + (I + .5) * s; keep = np.abs(ev(f, c)) < slack * .87 * s + (.15 if L else 0); I, c = I[keep], c[keep]; sp = np.broadcast_to(s > (size(c) if size else h) * 1.01, len(I)).copy() if L else np.zeros(len(I), bool)
        for D, m in ((leaf, ~sp), (inner, sp)): J_ = I[m]; k = _pk(J_); o = np.argsort(k); D[L] = (J_[o], k[o])
        I = (I[sp][:, None] * 2 + _C8[None]).reshape(-1, 3)
        if len(I) == 0: break
    t1 = time.time(); Ls = sorted(leaf); KU, KV, turn = _close(f, lo, h, leaf, inner, rounds); t2 = time.time(); off = {}; tot = 0; EA, EB, EX, EL = [], [], [], []
    for L in Ls: off[L] = tot; tot += len(leaf[L][1])
    ks = [_corners(leaf[L][0], L) for L in Ls]; U = np.unique(np.concatenate(ks)); X = np.stack([U & 0xFFFFF, (U >> 20) & 0xFFFFF, U >> 40], 1); j = _find(KU, U); val = np.where(j >= 0, KV[np.maximum(j, 0)], 0.)
    if (j < 0).any(): val[j < 0] = ev(f, lo + X[j < 0] * h)
    val[val == 0] = 1e-9
    for L, k in zip(Ls, ks):
        v = np.searchsorted(U, k).reshape(-1, 8)
        for a, b in PAIRS: m = (val[v[:, a]] < 0) != (val[v[:, b]] < 0); EA.append(v[m, a]); EB.append(v[m, b]); EX.append(np.full(m.sum(), np.argmax(_C8[b] - _C8[a]))); EL.append(np.full(m.sum(), L))
    EA, EB, EX, EL = map(np.concatenate, (EA, EB, EX, EL)); _, q = np.unique(EA.astype(np.int64) * 256 + EX * 32 + EL, return_index=True); EA, EB, EX, EL = EA[q], EB[q], EX[q], EL[q]; ids = np.full((len(EA), 4), -1); ok = np.ones(len(EA), bool)
    for L in Ls:
        sel = np.where(EL == L)[0]; p = X[EA[sel]] >> L; ax = EX[sel]
        for q, (db, dc) in enumerate(ROUND):
            g, bad = _around(p, ax, db, dc); ok[sel[_find(inner[L][1], _pk(g)) >= 0]] = False; found = np.full(len(sel), -1)
            for M in Ls:
                if M >= L: w = _find(leaf[M][1], _pk(g >> (M - L))); found = np.where((found < 0) & (w >= 0), w + off[M], found)
            ids[sel, q] = np.where(bad, -1, found)
    hole = ok & (ids < 0).any(1); ok &= ~hole; EA, EB, ids = EA[ok], EB[ok], ids[ok]; va, vb = val[EA], val[EB]; x = lo + h * (X[EA] + (va / (va - vb))[:, None] * (X[EB] - X[EA]))
    flat = ids.ravel(); cnt = np.bincount(flat, minlength=tot); V = np.stack([np.bincount(flat, np.repeat(x[:, i], 4), tot) for i in range(3)], 1) / np.maximum(cnt, 1)[:, None]
    Q = np.where((va < 0)[:, None], ids, ids[:, ::-1]); used = np.where(cnt > 0)[0]; re = np.full(tot, -1); re[used] = np.arange(len(used)); V, Q = V[used], re[Q]; Q = clean(Q); t3 = time.time()
    if relax: V = settle(V, Q, f, relax)
    if say: print(f"{say}: {len(V)} points, {len(Q)} quads, {hole.sum()} holes, {turn} rounds, cells {t1 - t0:.0f} + closing {t2 - t1:.0f} + faces {t3 - t2:.0f} + settling {time.time() - t3:.0f} s", flush=True)
    return V, Q
if __name__ == "__main__":          # the same shape through both: same points and faces
    import kit; f = lambda P: np.minimum(ellip(P, (0, 0, 0), (5, 3, 4)), ellip(P, (5, 1, 0), (2, 6, 2))); z = lambda P: np.where(P[:, 0] > 2, .1, .4)
    for slack in (1.7, .55, .35):          # below 1 cells are missing at first and must be found again
        for m in (kit.mesh, mesh): V, Q = m(f, (-7, -7, -7), (9, 9, 7), .1, size=z, slack=slack, say=f"{m.__module__} {slack}"); print(V.sum(0), len(V), len(Q))
