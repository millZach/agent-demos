"""Settles the clothes of everybody on their moving bodies, all people at once on the card (own solver: small steps, distances, folds, contact, rubbing).
    ./W -p -m 5 -t 2 src/people/drape.py [ids ...]        reads cache/people/cloth_in, writes cache/people/cloth
Lengths of the cloth stay (edges), it shears a little (diagonals), it resists bending (points two apart). Body = tapered capsules that follow the recording.
"""
import glob
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))        # a test copy of the folder uses its own files
import numpy as np
import torch

from common.card import card
from people.person import PRE, STEP

IN, OUT = "/root/worlds/cache/people/cloth_in", "/root/worlds/cache/people/cloth"
D = "cuda"
SUB = int(os.environ.get("SUB", 12))
LEAD, SETTLE = 40, 110                                      # frames from the rest pose into the first pose, frames of walking before we keep any
torch.manual_seed(1)


def pairs(V, Q):
    n = len(V)
    E = np.concatenate([Q[:, [i, (i + 1) % 4]] for i in range(4)])
    E = E[E[:, 0] != E[:, 1]]
    E = np.unique(np.sort(E, 1), axis=0)
    dg = np.concatenate([Q[:, [0, 2]], Q[:, [1, 3]]])
    dg = np.unique(np.sort(dg[dg[:, 0] != dg[:, 1]], 1), axis=0)
    # two apart: neighbours of a point that lie opposite each other
    a = np.concatenate([E, E[:, ::-1]])
    a = a[np.argsort(a[:, 0], kind="stable")]
    cnt = np.bincount(a[:, 0], minlength=n)
    st = np.concatenate([[0], np.cumsum(cnt)[:-1]])
    m = cnt.max()
    nb = -np.ones((n, m), int)
    pos = np.arange(len(a)) - st[a[:, 0]]
    nb[a[:, 0], pos] = a[:, 1]
    B = []
    for i in range(m):
        for j in range(i + 1, m):
            ok = (nb[:, i] >= 0) & (nb[:, j] >= 0)
            k = np.flatnonzero(ok)
            x, y = V[nb[k, i]] - V[k], V[nb[k, j]] - V[k]
            c = (x * y).sum(1) / (np.linalg.norm(x, axis=1) * np.linalg.norm(y, axis=1) + 1e-12)
            k = k[c < -.62]
            B.append(np.stack([nb[k, i], nb[k, j]], 1))
    B = np.unique(np.sort(np.concatenate(B), 1), axis=0)
    return E, dg, B


def colour(I, n):
    """groups of constraints that share no point"""
    I = torch.as_tensor(I, device=D)
    left = torch.arange(len(I), device=D)
    out = []
    while len(left):
        busy = torch.zeros(n, dtype=torch.bool, device=D)
        rest = left
        took = []
        for _ in range(5):
            if not len(rest):
                break
            pr = torch.rand(len(rest), device=D)
            mx = torch.full((n,), -1.0, device=D)
            a, b = I[rest, 0], I[rest, 1]
            mx.scatter_reduce_(0, a, pr, "amax"); mx.scatter_reduce_(0, b, pr, "amax")
            w = (mx[a] == pr) & (mx[b] == pr)
            took.append(rest[w])
            busy[a[w]] = True; busy[b[w]] = True
            rest = rest[~w]
            rest = rest[~(busy[I[rest, 0]] | busy[I[rest, 1]])]
        t = torch.cat(took)
        out.append(t)
        m = torch.ones(len(I), dtype=torch.bool, device=D)
        keep = torch.zeros(len(I), dtype=torch.bool, device=D)
        keep[left] = True; keep[t] = False
        left = torch.nonzero(keep)[:, 0]
        if len(out) > 90:
            break
    return out


def lbs(M, V, W):
    j = np.flatnonzero(W.any(0))
    X = np.concatenate([V, np.ones((len(V), 1), "f4")], 1)
    return np.einsum("fjab,nb,nj->fna", M[:, j], X, W[:, j], optimize=True).astype("f4")


def main(ids):
    t0 = time.time()
    Vs, Tg, C, L, A, meta, prim, press = [], [], [], [], [], [], [], []
    at = 0
    pid, g_, pin_, off_, eas_, sleeve, Al, lim, hipo = [], [], [], [], [], [], [], [], []
    T = 0
    data = []
    for i in ids:
        d = np.load(f"{IN}/{i}.npz")
        M = d["M"]
        F = len(M)
        loop = bool(d["looped"])
        if loop:
            n = SETTLE + ((F - SETTLE % F) % F)                      # settle a whole number of steps
            seq = np.arange(n + F + 12) % F
        else:
            n = 0
            seq = np.arange(F)
        data.append((i, d, M, F, loop, n, seq))
        T = max(T, len(seq))
    P = len(ids)
    K = max(len(d[1]["bone"]) for d in data)
    p0, p1, uu, ww = [np.zeros((T + LEAD, P, K, 3), "f4") for _ in range(4)]
    rr = np.full((P, K, 4), .01, "f4"); hb = np.zeros((P, K), "f4"); gg = np.full((P, K), -1); far = np.zeros((P, K), bool)
    vel = np.zeros((P, 1), "f4")
    for k, (i, d, M, F, loop, n, seq) in enumerate(data):
        b = d["bone"]; m = len(b)
        Mb = M[:, b]
        s = np.concatenate([seq, np.full(T - len(seq), seq[-1])])
        for arr, x, w in ((p0, d["p0"], 1), (p1, d["p1"], 1), (uu, d["u"], 0), (ww, d["w"], 0)):
            y = np.einsum("fkab,kb->fka", Mb[..., :3], x) + w * Mb[..., 3]
            arr[LEAD:, k, :m] = y[s]
            q = np.linspace(0, 1, LEAD, endpoint=False); q = (q * q * (3 - 2 * q))[:, None, None]
            arr[:LEAD, k, :m] = y[s[0]][None] if "new" in d.files else x[None] * (1 - q) + y[s[0]][None] * q
        rr[k, :m] = d["r"]; hb[k, :m] = (b <= 1) * .012; gg[k, :m] = d["g"]; far[k, m:] = True
        p0[:, k, m:] = p1[:, k, m:] = (0, 0, -50); uu[:, k, m:] = (1, 0, 0); ww[:, k, m:] = (0, 1, 0)
        vel[k] = float(d["v"]) if loop else 0
        for c in range(int(d["n"])):
            V, Q, W = d[f"V{c}"], d[f"Q{c}"], d[f"W{c}"]
            st, ease, base, _ = d[f"o{c}"]
            E, dg, B = pairs(V, Q)
            G0 = d[f"X{c}"] if f"X{c}" in d.files else V                    # lengths as sewn, not those of the rest pose
            for I, al in ((E, 2e-9), (dg, 4e-6 / st), (B, 2.6e-5 / st ** 1.7)):
                C.append(I + at)
                L.append(np.linalg.norm(G0[I[:, 0]] - G0[I[:, 1]], axis=1))
                A.append(np.full(len(I), al))
            Y = lbs(M, V, W)
            H_ = V
            if "new" in d.files:                                            # begins in the first picture, not in the rest pose
                V = Y[s[0]].copy()
            pin = d[f"pin{c}"]
            pk = np.flatnonzero(pin > .01)
            Tg.append((at + pk, V[pk], Y[:, pk], s, pin[pk]))
            H = float(d["H"])
            kk = int(d["kinds"][c])
            r_ = np.where(d[f"g{c}"] > 2, .085, np.where(d[f"g{c}"] > 0, .040, .075 + .55 * np.clip(.60 - H_[:, 2] / H, 0, 1)))
            Al.append((V, Y, s)); lim.append(r_)
            Vs.append(V)
            pid.append(np.full(len(V), k)); g_.append(d[f"g{c}"]); eas_.append(np.full(len(V), ease)); off_.append(d[f"off{c}"] if f"off{c}" in d.files else np.full(len(V), base))
            if len(d["press"]) and d["kinds"][c] == 2:
                ps = d["press"]
                from people.mocap import J
                j = J["Spine1"]
                X = Y[0]                                                  # nearness in the first pose
                pw = ps[:, :3] @ M[0, j, :, :3].T + M[0, j, :, 3]
                dd = np.linalg.norm(X[:, None] - pw[None], axis=2)
                a, b_ = np.nonzero(dd < ps[None, :, 6] + .055)
                ok = np.isin(d[f"g{c}"][a], (0,)) | (dd[a, b_] < ps[b_, 6] + .02)
                a, b_ = a[ok], b_[ok]
                press.append((a + at, np.full(len(a), k), ps[b_], M[:, j], s))
            meta.append((i, c, at, at + len(V), F, loop, n))
            at += len(V)
    N = at
    x = torch.tensor(np.concatenate(Vs), device=D)
    C = np.concatenate(C); L = torch.tensor(np.concatenate(L).astype("f4"), device=D); A = torch.tensor(np.concatenate(A).astype("f4"), device=D)
    cols = colour(C, N)
    CI = torch.tensor(C, device=D)
    dt = 1 / 60 / SUB
    sets = [(CI[c, 0], CI[c, 1], L[c], A[c] / dt ** 2) for c in cols if len(c) > 40]
    print(f"{P} people, {N} points, {len(C)} ties in {len(sets)} groups, {T + LEAD} frames, prepared in {time.time() - t0:.0f} s", flush=True)
    pid = torch.tensor(np.concatenate(pid), device=D); g = torch.tensor(np.concatenate(g_), device=D)
    off = torch.tensor(np.concatenate(off_).astype("f4"), device=D); eas = torch.tensor(np.concatenate(eas_).astype("f4"), device=D)
    p0, p1, uu, ww = [torch.tensor(a, device=D) for a in (p0, p1, uu, ww)]
    rr, gg, far = torch.tensor(rr, device=D), torch.tensor(gg, device=D), torch.tensor(far, device=D)
    vel = torch.tensor(vel, device=D)
    wind = torch.zeros(N, 3, device=D); wind[:, 1] = -vel[pid, 0]
    # pins
    pi = torch.tensor(np.concatenate([a[0] for a in Tg]), device=D)
    pk = torch.tensor(np.concatenate([a[4] for a in Tg]).astype("f4"), device=D)[:, None] ** 2
    q = np.linspace(0, 1, LEAD, endpoint=False); q = (q * q * (3 - 2 * q))[:, None, None]
    tg = torch.tensor(np.concatenate([np.concatenate([V[None] * (1 - q) + Y[s[0]][None] * q, Y[s]]) for _, V, Y, s, _ in Tg], 1).astype("f4"), device=D)
    AL = torch.tensor(np.concatenate([np.concatenate([V[None] * (1 - q) + Y[s[0]][None] * q, Y[s]]) for V, Y, s in Al], 1).astype("f4"), device=D)
    lim = torch.tensor(np.concatenate(lim).astype("f4"), device=D)
    hb = torch.tensor(hb, device=D)
    # straps
    if press:
        si = torch.tensor(np.concatenate([a[0] for a in press]), device=D)
        PP, OO, RW = [], [], []
        for a, _, ps, Mj, s in press:
            pw = np.einsum("fab,nb->fna", Mj[..., :3], ps[:, :3]) + Mj[:, None, :, 3]
            ow = np.einsum("fab,nb->fna", Mj[..., :3], ps[:, 3:6])
            PP.append(np.concatenate([np.repeat(pw[s[:1]], LEAD, 0), pw[s]]).astype("f4")); OO.append(np.concatenate([np.repeat(ow[s[:1]], LEAD, 0), ow[s]]).astype("f4")); RW.append(ps[:, 6])
        PP, OO, RW = torch.tensor(np.concatenate(PP, 1), device=D), torch.tensor(np.concatenate(OO, 1), device=D), torch.tensor(np.concatenate(RW).astype("f4"), device=D)
    keep = {}
    for i, c, a, b, F, loop, n in meta:
        keep[(i, c)] = np.zeros((F + 12 if loop else F, b - a, 3), "f4")
    v = torch.zeros_like(x)
    KN = 9
    grav = torch.tensor([0, 0, -9.81], device=D) * dt * dt
    t1 = time.time()

    def near(x, f):
        """the closest capsules of every point, refreshed each frame"""
        best = torch.empty(N, KN, dtype=torch.long, device=D)
        for a in range(0, N, 250000):
            s = slice(a, a + 250000)
            pp = pid[s]
            A0, A1 = p0[f][pp], p1[f][pp]
            d = A1 - A0
            t = ((x[s, None] - A0) * d).sum(-1) / (d * d).sum(-1).clamp_min(1e-9)
            t = t.clamp(0, 1)
            dist = (x[s, None] - A0 - t[..., None] * d).norm(dim=-1) - (rr[pp, :, 0] + rr[pp, :, 1] + rr[pp, :, 2] + rr[pp, :, 3]) / 4
            dist = dist + 9 * far[pp]
            best[s] = dist.topk(KN, dim=1, largest=False)[1]
        return best

    gi = g[:, None]
    for f in range(T + LEAD - 1):
        nb = near(x, f + 1)
        row = pid[:, None]
        R = rr[row, nb]
        G = gg[row, nb]
        legs = (G == 3) | (G == 4)
        arms = (G == 1) | (G == 2)
        o = off[:, None] + eas[:, None] * legs
        o = o + .010 * (((gi == 1) | (gi == 2)) & (G == 0)) + .012 * ((gi == 0) & arms & (eas[:, None] >= 0) & (G > 0))
        o = o + hb[row, nb] * (eas[:, None] > 0) + .006 * (((gi == 3) & (G == 4)) | ((gi == 4) & (G == 3)))
        a0, a1, b0, b1 = p0[f][row, nb], p0[f + 1][row, nb], p1[f][row, nb], p1[f + 1][row, nb]
        U, Wd = uu[f + 1][row, nb], ww[f + 1][row, nb]
        damp = 1 - 1.6 * dt if f > LEAD else 1 - 8 * dt
        for sb in range(SUB):
            h = (sb + 1) / SUB
            xo = x
            v = v * damp + wind * (1 - damp) * .6
            x = x + v * dt + grav
            for a, b, l, al in sets:
                d = x[a] - x[b]
                ln = d.norm(dim=1).clamp_min(1e-7)
                c = ((ln - l) / (2 + al) / ln)[:, None] * d
                x[a] -= c
                x[b] += c
            # body
            P0, P1 = a0 + (a1 - a0) * h, b0 + (b1 - b0) * h
            d = P1 - P0
            t = (((x[:, None] - P0) * d).sum(-1) / (d * d).sum(-1).clamp_min(1e-9)).clamp(0, 1)
            q = x[:, None] - P0 - t[..., None] * d
            ra, rb = R[..., 0] + (R[..., 2] - R[..., 0]) * t + o, R[..., 1] + (R[..., 3] - R[..., 1]) * t + o
            rc = (ra + rb) * .5
            qu, qv = (q * U).sum(-1), (q * Wd).sum(-1)
            qw = q - qu[..., None] * U - qv[..., None] * Wd
            nu, nv, nw = qu / ra ** 2, qv / rb ** 2, qw / (rc ** 2)[..., None]
            k = ((qu / ra) ** 2 + (qv / rb) ** 2 + (qw.norm(dim=-1) / rc) ** 2).sqrt().clamp_min(1e-6)
            gr = nu[..., None] * U + nv[..., None] * Wd + nw
            gl = gr.norm(dim=-1).clamp_min(1e-6)
            dist = k * (k - 1) / gl                                       # negative inside
            nrm = gr / gl[..., None]
            m, j = dist.min(1)
            J1 = torch.arange(N, device=D)
            hit = m < 0
            nn = nrm[J1, j]
            x = x - (m.clamp(max=0) * .9)[:, None] * nn
            # rubbing: cloth that touches goes along with the skin
            tt = t[J1, j][:, None]
            mv = ((a1 - a0)[J1, j] * (1 - tt) + (b1 - b0)[J1, j] * tt) / SUB
            rel = (x - xo) - mv
            rel = rel - (rel * nn).sum(1, keepdim=True) * nn
            rl = rel.norm(dim=1).clamp_min(1e-9)
            fr = torch.where(hit, ((-m) * .5 + 2e-5).clamp(max=1) / rl, torch.zeros_like(rl)).clamp(max=.85)
            x = x - rel * fr[:, None]
            if press:
                S0 = PP[f] + (PP[f + 1] - PP[f]) * h
                O = OO[f + 1]
                e = x[si] - S0
                ho = (e * O).sum(1)
                ld = (e - ho[:, None] * O).norm(dim=1)
                dz = torch.where((ld < RW) & (ho > -.003) & (ho < .11), ho + .003, torch.zeros_like(ho)) * (.12 if f < LEAD else .35)
                acc = torch.zeros_like(x)
                mx = torch.zeros(N, device=D)
                acc.index_add_(0, si, O * dz[:, None])
                mx.index_add_(0, si, (dz > 0).float())
                x = x - acc / mx.clamp_min(1)[:, None]
            al_ = AL[f] + (AL[f + 1] - AL[f]) * h                        # never farther from the body's own idea of the place than this
            e = x - al_
            ln = e.norm(dim=1).clamp_min(1e-6)
            x = x - e * (((ln - lim).clamp_min(0) / ln) * .5)[:, None]
            tgt = tg[f] + (tg[f + 1] - tg[f]) * h
            x[pi] += (tgt - x[pi]) * pk
            v = (x - xo) / dt
            sp = v.norm(dim=1, keepdim=True)
            v = v * (9.0 / sp.clamp_min(9.0))
        fr_ = f + 1 - LEAD
        xc = None
        for i, c, a, b, F, loop, n in meta:
            z = fr_ - (n if loop else 0)
            if 0 <= z < len(keep[(i, c)]):
                if xc is None:
                    xc = x.cpu().numpy()
                keep[(i, c)][z] = xc[a:b]
        if f == LEAD:
            for (i, c), k_ in keep.items():
                pass
    print(f"settled in {time.time() - t1:.0f} s", flush=True)
    os.makedirs(OUT, exist_ok=True)
    by = {}
    for i, c, a, b, F, loop, n in meta:
        X = keep[(i, c)]
        if loop:                                                         # close the ring
            w = np.linspace(0, 1, 13)[1:, None, None]
            w = w * w * (3 - 2 * w)
            Y = X[:F].copy()
            Y[:12] = X[F:F + 12] * (1 - w) + X[:12] * w
            X = Y
        else:
            X[0] = X[1]
            X = X[PRE::STEP]
        lo, hi = X.min((0, 1)), X.max((0, 1))
        s = (hi - lo).max() / 65000
        o = lo + 32500 * s
        by.setdefault(i, {}).update({f"c{c}": np.round((X - o) / s).astype("i2"), f"s{c}": s, f"o{c}": o})
        bad = ~np.isfinite(X).all()
        if bad or (hi - lo).max() > (4 if loop else 14):
            print("BAD", i, c, lo, hi)
    for i, r in by.items():
        np.savez(f"{OUT}/{i}.npz", **r)
    print(f"all {time.time() - t0:.0f} s, card memory {torch.cuda.max_memory_allocated() / 2**30:.1f} GB", flush=True)


if __name__ == "__main__":
    if os.environ.get("NOBIG"):                                          # leave the big lock to the others: we look at a lock of our own instead, which we hold ourselves, so only the small one is ever free
        import fcntl
        from common import card as lane
        lane.LOCK = f"/tmp/people_nobig_{os.getpid()}.lock"
        mine = open(lane.LOCK, "a"); fcntl.flock(mine, fcntl.LOCK_EX)
    ids = sys.argv[1:] or sorted(os.path.basename(f)[:-4] for f in glob.glob(IN + "/*.npz"))
    loops, long_ = [], []
    for i in ids:
        with np.load(f"{IN}/{i}.npz") as d:
            (loops if d["looped"] else long_).append(i)
    for L, n in ((loops, 14), (long_, 8)):                                # rings are short, the others run through the whole take
        for a in range(0, len(L), n):
            with card(small=True):                                       # a batch: 20-40 s and 3 GB
                main(L[a:a + n])
            torch.cuda.empty_cache()
