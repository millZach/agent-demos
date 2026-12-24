"""dyn.py - everything that hangs or blows: chains of bones dyn_<group>_<nn>_<k>, solved in numpy over the baked body.
A chain point is a small mass on a spring towards the shape of its parent segment, in air that moves; it cannot stretch, and it
stays out of capsules around the body and out of the water. Runs once for the whole film, result = basis quaternions per bone."""
import numpy as np
from motion import nz, q_from, m_from, rz, FPS

G = np.array([0, 0, -9.81])


def qmat(q):
    w, x, y, z = np.moveaxis(np.asarray(q, float), -1, 0)
    return np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], -1), np.stack([2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], -1),
                     np.stack([2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1)], -2)


def mquat(M):
    """rotation matrices [...,3,3] -> quaternions, all at once"""
    M = np.asarray(M)
    t = np.trace(M, axis1=-2, axis2=-1)
    a = np.stack([1 + t, 1 + 2 * M[..., 0, 0] - t, 1 + 2 * M[..., 1, 1] - t, 1 + 2 * M[..., 2, 2] - t], -1)
    i = a.argmax(-1)
    r = np.sqrt(np.maximum(np.take_along_axis(a, i[..., None], -1)[..., 0], 1e-12)) * 2
    d = lambda p, q: M[..., p, q]
    c0 = np.stack([r / 4, (d(2, 1) - d(1, 2)) / r, (d(0, 2) - d(2, 0)) / r, (d(1, 0) - d(0, 1)) / r], -1)
    c1 = np.stack([(d(2, 1) - d(1, 2)) / r, r / 4, (d(0, 1) + d(1, 0)) / r, (d(0, 2) + d(2, 0)) / r], -1)
    c2 = np.stack([(d(0, 2) - d(2, 0)) / r, (d(0, 1) + d(1, 0)) / r, r / 4, (d(1, 2) + d(2, 1)) / r], -1)
    c3 = np.stack([(d(1, 0) - d(0, 1)) / r, (d(0, 2) + d(2, 0)) / r, (d(1, 2) + d(2, 1)) / r, r / 4], -1)
    q = np.where((i == 0)[..., None], c0, np.where((i == 1)[..., None], c1, np.where((i == 2)[..., None], c2, c3)))
    return q / np.linalg.norm(q, axis=-1, keepdims=True)


def between(a, b):
    """rotation taking the direction of a to that of b, also when they point against each other"""
    a = a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)
    b = b / np.maximum(np.linalg.norm(b, axis=-1, keepdims=True), 1e-9)
    v = np.cross(a, b)
    c = np.clip((a * b).sum(-1), -1, 1)
    K = np.zeros(a.shape[:-1] + (3, 3))
    K[..., 0, 1], K[..., 0, 2], K[..., 1, 0], K[..., 1, 2], K[..., 2, 0], K[..., 2, 1] = -v[..., 2], v[..., 1], v[..., 2], -v[..., 0], -v[..., 1], v[..., 0]
    R = np.eye(3) + K + K @ K / np.maximum(1 + c, 1e-4)[..., None, None]
    back = c < -.9995
    if back.any():                                   # half a turn round any axis across
        o = np.where(np.abs(a[..., :1]) < .8, np.array([1., 0, 0]), np.array([0, 1., 0]))
        p = np.cross(a, o)
        p /= np.linalg.norm(p, axis=-1, keepdims=True)
        H = 2 * p[..., :, None] * p[..., None, :] - np.eye(3)
        R = np.where(back[..., None, None], H, R)
    return R


def clean(R):
    """a true rotation again"""
    x = R[..., :, 0] / np.maximum(np.linalg.norm(R[..., :, 0], axis=-1, keepdims=True), 1e-9)
    y = R[..., :, 1] - x * (x * R[..., :, 1]).sum(-1, keepdims=True)
    y /= np.maximum(np.linalg.norm(y, axis=-1, keepdims=True), 1e-9)
    return np.stack([x, y, np.cross(x, y)], -1)


# capsules (bone a, bone b, radius) in units of the figure's scale
BODY = [('pelvis', 'spine_02', .145), ('spine_02', 'neck_01', .150), ('neck_01', 'head', .065), ('upperarm_l', 'lowerarm_l', .055), ('upperarm_r', 'lowerarm_r', .055),
        ('lowerarm_l', 'hand_l', .055), ('lowerarm_r', 'hand_r', .055), ('thigh_l', 'calf_l', .095), ('thigh_r', 'calf_r', .095), ('calf_l', 'foot_l', .065), ('calf_r', 'foot_r', .065)]


def chain_root(bones, b):
    base = b.rsplit('_', 1)[0] + '_'
    return bones[min((x for x in bones if x.startswith(base) and x[len(base):].isdigit()), key=lambda x: int(x[len(base):]))]['parent']


def soften(X, L, S, m, passes, a=.12, b=.34, lo=10., hi=24.):
    """cloth bends in a round, never in one joint: where a chain folds sharper than lo..hi degrees from bone to bone its directions are evened out along it.
    X [F,n+1,3] points, L lengths, S way along the chain; near the body (less than a..b metres from the root) it stays as it lies"""
    d = (X[:, 1:m + 1] - X[:, :m]) / L[None, :m, None]
    k = np.clip((S[1:m + 1] - a) / (b - a), 0, 1)
    k = (k * k * (3 - 2 * k))[None, :, None]
    for _ in range(passes):
        bend = np.degrees(np.arccos(np.clip((d[:, 1:] * d[:, :-1]).sum(-1), -1, 1)))
        w = np.zeros(d.shape[:2])
        w[:, 1:], w[:, :-1] = bend, np.maximum(w[:, :-1], bend)
        w = np.clip((w - lo) / (hi - lo), 0, 1)[..., None] * k
        g = d.copy()
        g[:, 1:-1] = .25 * d[:, :-2] + .5 * d[:, 1:-1] + .25 * d[:, 2:]
        g[:, -1] = .3 * d[:, -2] + .7 * d[:, -1]
        d = d * (1 - w) + g * w
        d /= np.maximum(np.linalg.norm(d, axis=-1, keepdims=True), 1e-9)
    Y = X.copy()
    Y[:, 1:m + 1] = X[:, :1] + np.cumsum(d * L[None, :m, None], 1)
    Y[:, 1:m + 1, 2] = np.maximum(Y[:, 1:m + 1, 2], .012)
    return Y, d


def ahead_of(W):
    """where a chest faces over the ground, also when he bends or turns over: from its left side; a third of it is where the chest itself points"""
    s = W[..., :, 0]
    f = np.stack([s[..., 1], -s[..., 0], 0 * s[..., 0]], -1)
    f = f / np.maximum(np.linalg.norm(f, axis=-1, keepdims=True), .2) - .5 * W[..., :, 1]
    return f / np.maximum(np.linalg.norm(f, axis=-1, keepdims=True), 1e-6)


def roll_over(X, V, W0, W1, dt, share=.85, lo=3., hi=7.):
    """in a somersault the cloth turns over with him instead of staying behind and hitting his face: about the axis from his right to his left, only when he turns fast (rad/s)"""
    a = W1[:, 0]
    D = W1 @ W0.T
    w = .5 * np.array([D[2, 1] - D[1, 2], D[0, 2] - D[2, 0], D[1, 0] - D[0, 1]]) @ a
    k = np.clip((abs(w) / dt - lo) / (hi - lo), 0, 1)
    if k == 0:
        return X, V
    th = share * k * w
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    R = np.eye(3) + np.sin(th) * K + (1 - np.cos(th)) * K @ K
    return X[:, :1] + (X - X[:, :1]) @ R.T, V @ R.T


def push_back(x, neck, Wc, hc, Wh, scale, far=45.):
    """cloth that comes round to the front is led back over his left shoulder, away from chest and face: an acceleration, soft from zero on"""
    r = (x - neck) / scale
    fd = ahead_of(Wc)
    f, s = r @ fd, r @ (Wc @ [1., 0, 0])
    a = np.minimum(np.maximum(f - .04, 0) * 150, far)
    b = np.minimum(np.maximum(f + .02, 0) * 110, 16.) * np.clip((.30 - s) / .15, 0, 1)
    out = -a[:, None] * fd + b[:, None] * (Wc @ [1., 0, 0])
    h = (x - hc) / scale                           # before the face: out of a tube that runs forward from the middle of the head
    g = np.clip(h @ (Wh @ [0, -1., 0]), 0, .6)
    d = h - g[:, None] * (Wh @ [0, -1., 0]) + .10 * (Wh @ [1., 0, 0])
    n = np.linalg.norm(d, axis=-1)
    return out + (np.clip(.30 - n, 0, .2) * 260 / np.maximum(n, .02))[:, None] * d


def solve_rest(bones, rest, names, P, W, par, wind=None, sub=8, alt=None, altw=None, scale=1.0, head=.115, t0=0.0, caps=None, tie=None, cuts=(), thick=None, kick=9., carry=None, front=None):
    """bones: {name: dict(parent, head, tail, mat 3x3)} for the dyn bones; names/P/W: baked body: bone names, heads [F,B,3], rotations [F,B,3,3]
    par: rig['dyn'] ; alt: {bone: quaternion} other rest shape with weight altw[F]; wind(t, X)->air velocity. -> {bone: basis quaternions [F,4]}, world points for checks"""
    # par lean: a bone stays within so many degrees of where it stands on the resting head; par front=1 with front(t)->0..1: a soft push keeps the chain out of the space before face and chest
    # caps: (bone a, bone b, radius in metres, from, to) instead of BODY ; tie: {chain: body bone} the last joint stays where it rests on that bone
    ix = {b: i for i, b in enumerate(names)}
    F = len(P)
    bones = {b: v for b, v in bones.items() if chain_root(bones, b) in ix}      # a chain that hangs on another chain just goes along with it
    # chains
    ch = {}
    for b in bones:
        base, k = b.rsplit('_', 1)
        ch.setdefault(base, []).append((int(k), b))
    ch = [(base, [b for _, b in sorted(v)]) for base, v in sorted(ch.items())]
    n = max(len(v) for _, v in ch)
    C = len(ch)
    J = np.zeros((C, n + 1, 3))
    RB = np.tile(np.eye(3), (C, n, 1, 1))
    on = np.zeros((C, n), bool)
    root = np.zeros(C, int)
    A = np.tile(np.array([1., 0, 0, 0]), (C, n, 1))
    pr = np.zeros((C, 7))
    free, ahead, lean = np.zeros(C, bool), np.zeros(C, bool), np.full(C, 180.)
    for c, (base, v) in enumerate(ch):
        grp = base[4:]
        g = next((par[k] for k in (base, grp, base.rsplit('_', 1)[0], grp.rsplit('_', 1)[0]) if k in par), {})
        free[c], ahead[c], lean[c] = bool(g.get('free')), bool(g.get('front')), g.get('lean', 180.)
        st, da, gr, ra = (float(g.get(k, d)) for k, d in (('stiffness', .4), ('damping', .4), ('gravity', .5), ('radius', .02)))
        pr[c] = [2 * np.pi * (.35 + 5.6 * st ** 1.3), .18 + .75 * da, gr, ra, g.get('air', 1.6 + 5.0 * (1 - st)), g.get('flutter', .9 if 'scarf' in grp else .25), np.radians(g.get('bend', 180))]
        root[c] = ix[bones[v[0]]['parent']]
        for k, b in enumerate(v):
            J[c, k], J[c, k + 1] = bones[b]['head'], bones[b]['tail']
            RB[c, k] = bones[b]['mat']
            on[c, k] = True
            if alt and b in alt:
                A[c, k] = alt[b]
        for k in range(len(v), n):
            J[c, k + 1] = J[c, k] + [0, 0, -.001]
    E = J[:, 1:] - J[:, :-1]
    L = np.linalg.norm(E, axis=-1)
    E = E / L[..., None]
    S = np.concatenate([np.zeros((C, 1)), np.cumsum(L, 1)], 1)       # way along the chain
    RA = RB @ qmat(A) @ np.swapaxes(RB, -1, -2)                      # other rest shape as rotation of the parent frame
    qa = mquat(RA)
    qa[qa[..., 0] < 0] *= -1
    om, ze, gr, ra, air, flu, bend = pr.T
    cb, sb, stiff = np.cos(bend)[:, None], np.sin(bend)[:, None], bend < 3
    # rest body heads for the roots
    H0 = np.array([rest[b] for b in names])
    qW = mquat(W)
    for f in range(1, F):
        fl = (qW[f] * qW[f - 1]).sum(-1) < 0
        qW[f][fl] *= -1
    caps = [(ix[a], ix[b], r, p, q) for a, b, r, p, q in (caps or [(a, b, r * scale, 0., 1.) for a, b, r in BODY])]
    ties = [(c, len(v), ix[tie[base]], J[c, len(v)] - H0[ix[tie[base]]]) for c, (base, v) in enumerate(ch) if tie and base in tie]
    hair = np.array(['hair' in c[0] for c in ch])
    X = V = None
    ph = np.random.default_rng(3).uniform(0, 6.28, C)
    phi = ph.copy()
    dt = 1 / (FPS * sub)
    out = np.zeros((F, C, n, 3, 3))
    pts = np.zeros((F, C, n + 1, 3))
    lateral = np.array([.55, .0, .85])
    for f in range(F):
        warm = f == 0
        for s in range(sub * (24 if warm else 1)):
            u = 1.0 if warm or f in cuts else (s + 1) / sub
            f0 = max(f - 1, 0)
            q = qW[f0] * (1 - u) + qW[f] * u
            Wn = qmat(q / np.linalg.norm(q, axis=-1, keepdims=True))
            Pn = P[f0] * (1 - u) + P[f] * u
            jump = f in cuts and s == 0 and not warm
            t = t0 + (f - 1 + u) / FPS
            tk = 1.0 if thick is None else thick(t)          # when the film holds its breath the air is thick: nothing whips
            M = Wn[root]
            x0 = Pn[root] + np.einsum('cij,cj->ci', M, J[:, 0] - H0[root])
            aw = 0.0 if altw is None else float(altw[f0] * (1 - u) + altw[f] * u)
            if X is None or jump:
                shift = None if X is None else x0 - X[:, 0]
                if shift is None:
                    X = np.zeros((C, n + 1, 3))
                    X[:, 0] = x0
                    for k in range(n):
                        X[:, k + 1] = X[:, k] + np.einsum('cij,cj->ci', M, E[:, k]) * L[:, k, None]
                    V = np.zeros_like(X)
                else:                      # a cut: the whole chain is set over with its body, nothing whips
                    A_ = np.einsum('cij,ckj->cik', M, qmat(qW[f0] / np.linalg.norm(qW[f0], axis=-1, keepdims=True))[root])
                    X = x0[:, None] + np.einsum('cij,ckj->cki', A_, X - X[:, :1])
                    V = V * 0
            v0 = (x0 - X[:, 0]) / dt
            if warm or jump:
                v0 *= 0
            cf = 0.0 if carry is None or warm or jump else float(carry(t))      # this share of the body's way is taken along by the whole chain: less whipping
            X[:, 1:] += cf * (x0 - X[:, 0])[:, None]
            X[:, 0], V[:, 0] = x0, v0 * (1 - cf)
            ic = ix.get('spine_03')
            if ahead.any() and not (warm or jump):
                X[ahead], V[ahead] = roll_over(X[ahead], V[ahead], Wc, Wn[ic], dt)
            Wc = None if ic is None else Wn[ic].copy()
            blow = wind(t, X.reshape(-1, 3)).reshape(X.shape) if wind else np.zeros_like(X)
            blow = blow - cf * v0[:, None]
            vr = V - blow
            sp = np.linalg.norm(vr, axis=-1)
            phi = phi + 2 * np.pi * dt * (1.4 + .85 * np.minimum(sp.mean(1), 26) / .75)
            R = Rr = M
            li = np.radians(lean + (180 - lean) * aw)          # the awake hair stands as it likes
            cl, sl = np.cos(li)[:, None], np.sin(li)[:, None]
            fw = float(front(t)) if front is not None and ahead.any() else 0.
            ca = [(Pn[a] * (1 - p) + Pn[b] * p, Pn[a] * (1 - q) + Pn[b] * q, r) for a, b, r, p, q in caps]
            hc = Pn[ix['head']] + Wn[ix['head']] @ np.array([0, -.01, .10]) * scale
            for k in range(n):
                qk = qa[:, k] * aw
                qk[:, 0] += 1 - aw
                qk /= np.linalg.norm(qk, axis=-1, keepdims=True)
                e = np.einsum('cij,cj->ci', R @ qmat(qk), E[:, k])
                goal = X[:, k] + e * L[:, k, None]
                Rr = Rr @ qmat(qk)
                x, v = X[:, k + 1], V[:, k + 1]
                w = om * (1.0 if k else 1.35)
                acc = (w * w)[:, None] * (goal - x) - (2 * ze * w)[:, None] * (v - V[:, k]) - tk * air[:, None] * vr[:, k + 1] * (1 + .06 * sp[:, k + 1])[:, None] + gr[:, None] * G
                wave = np.sin(phi - 2 * np.pi * S[:, k + 1] / .72) + .5 * np.sin(1.7 * phi - 2 * np.pi * S[:, k + 1] / .41 + ph)
                acc += (flu * air * np.minimum(sp[:, k + 1], 24) * .55 * wave * np.minimum(1, S[:, k + 1] / .35))[:, None] * lateral
                if fw:
                    acc += (fw * ahead)[:, None] * push_back(x, Pn[ix['neck_01']], Wn[ix['spine_03']], hc, Wn[ix['head']], scale)
                v = np.clip(v + acc * dt, -80, 80)
                x2 = x + v * dt
                r = ra
                for _ in range(2):
                    for a, b, rc in ca:
                        ab = b - a
                        h = np.clip(((x2 - a) @ ab) / (ab @ ab), 0, 1)
                        c = a + h[:, None] * ab
                        dd = x2 - c
                        dl = np.linalg.norm(dd, axis=-1)
                        hit = (dl < rc + r) & ~free
                        if hit.any():
                            x2 = np.where(hit[:, None], c + dd / np.maximum(dl, 1e-6)[:, None] * (rc + r)[:, None], x2)
                    if head:
                        dd = x2 - hc
                        dl = np.linalg.norm(dd, axis=-1)
                        hit = (dl < head * scale) & (S[:, k + 1] > .02)
                        hit &= ~hair & ~free
                        x2 = np.where(hit[:, None], hc + dd / np.maximum(dl, 1e-6)[:, None] * head * scale, x2)
                    x2[:, 2] = np.maximum(x2[:, 2], r * .5)
                    dd = x2 - X[:, k]
                    x2 = X[:, k] + dd / np.maximum(np.linalg.norm(dd, axis=-1), 1e-9)[:, None] * L[:, k, None]
                xv = x2                            # the fold limit only sets the place, never the speed: counted as speed it whips the whole tail
                if k and stiff.any():              # cloth of a width does not fold sharper than this from one bone to the next: no lumps
                    d = (x2 - X[:, k]) / L[:, k, None]
                    co = (d * e).sum(-1)
                    pe = d - co[:, None] * e
                    pe /= np.maximum(np.linalg.norm(pe, axis=-1), 1e-6)[:, None]
                    x2 = np.where((stiff & (co < cb[:, 0]))[:, None], X[:, k] + (e * cb + pe * sb) * L[:, k, None], x2)
                if lean.min() < 180:               # a lock does not stand up like an ear
                    er = np.einsum('cij,cj->ci', Rr, E[:, k])
                    d = (x2 - X[:, k]) / L[:, k, None]
                    co = (d * er).sum(-1)
                    pe = d - co[:, None] * er
                    pe /= np.maximum(np.linalg.norm(pe, axis=-1), 1e-6)[:, None]
                    x2 = np.where((co < cl[:, 0])[:, None], X[:, k] + (er * cl + pe * sl) * L[:, k, None], x2)
                if jump:
                    V[:, k + 1] = np.clip(v, -60, 60)
                else:                      # being pushed out of a body must not throw it: no faster against the joint before it than it already was
                    rel = (xv - X[:, k + 1]) / dt - V[:, k]
                    lim = np.maximum(np.linalg.norm(v - V[:, k], axis=-1), kick)
                    V[:, k + 1] = np.clip(V[:, k] + rel * np.minimum(1, lim / np.maximum(np.linalg.norm(rel, axis=-1), 1e-6))[:, None], -60, 60)
                X[:, k + 1] = x2
                d = (x2 - X[:, k]) / L[:, k, None]
                R = clean(between(e, d) @ (R @ qmat(qk)))
                if s == (sub * (24 if warm else 1)) - 1:
                    out[f, :, k] = R
            for c, m, b, off in ties:              # a loop: pull the last joint home, lengths kept from both ends
                y = X[c, :m + 1].copy()
                end = Pn[b] + Wn[b] @ off
                last = s == (sub * (24 if warm else 1)) - 1
                for _ in range(5 if last else 1):
                    y[m] = end
                    for k in range(m - 1, -1, -1):
                        d = y[k] - y[k + 1]
                        y[k] = y[k + 1] + d / max(np.linalg.norm(d), 1e-9) * L[c, k]
                    y[0] = X[c, 0]
                    for k in range(m):
                        d = y[k + 1] - y[k]
                        y[k + 1] = y[k] + d / max(np.linalg.norm(d), 1e-9) * L[c, k]
                if not (warm or jump):
                    V[c, 1:m + 1] = np.clip(V[c, 1:m + 1] + (y[1:] - X[c, 1:m + 1]) / dt * .5, -25, 25)
                X[c, :m + 1] = y
                if s == (sub * (24 if warm else 1)) - 1:
                    Rc = M[c]
                    for k in range(m):
                        d = (y[k + 1] - y[k]) / L[c, k]
                        Rc = clean(between((Rc @ E[c, k])[None], d[None])[0] @ Rc)
                        out[f, c, k] = Rc
        pts[f] = X
    for c, (base, v) in enumerate(ch):
        g = next((par[k] for k in (base, base[4:], base.rsplit('_', 1)[0], base[4:].rsplit('_', 1)[0]) if k in par), {})
        if g.get('round'):
            pts[:, c], d = soften(pts[:, c], L[c], S[c], len(v), int(g['round']))
            Rc = W[:, root[c]]
            for k in range(len(v)):
                Rc = clean(between(np.einsum('fij,j->fi', Rc, E[c, k]), d[:, k]) @ Rc)
                out[:, c, k] = Rc
    # basis quaternions
    res = {}
    for c, (base, v) in enumerate(ch):
        for k, b in enumerate(v):
            Rb = RB[c, k]
            Mp = W[:, root[c]] if k == 0 else out[:, c, k - 1]
            Mb = out[:, c, k]
            q = mquat(np.einsum('ji,fjk,fkl,lm->fim', Rb, np.swapaxes(Mp, -1, -2), Mb, Rb))
            for f in range(1, F):
                if q[f] @ q[f - 1] < 0:
                    q[f] *= -1
            res[b] = q
    return res, pts, [b for b, _ in ch]
