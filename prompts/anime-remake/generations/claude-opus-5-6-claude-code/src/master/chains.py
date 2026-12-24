"""chains.py : lays the monk's beads and beard on the solved cloth. Runs after cloth.py, reads the raw chain points of the bake
(share/pts_master.npz), so it can be run again at any time. Changes only the bones dyn_beads_* and dyn_beard_* in share/anim_master.npz."""
import io, contextlib, sys, os, time
import numpy as np, multiprocessing
T0 = time.time()
with contextlib.redirect_stdout(io.StringIO()):
    import cloth as K
Z, R, P, W, n_ = K.Z, K.R, K.P, K.W, K.n_
FR = K.FR
A = dict(np.load(R + 'share/anim_master.npz'))
raw = np.load(R + 'share/pts_master.npz')
X0, CH = raw['pts'].astype('f8'), [str(c) for c in raw['chains']]
if len(X0) != FR or len(A['Q']) != FR:
    sys.exit('body, chains and cloth are not from the same bake')
dn = [str(x) for x in A['dnames']]
bi = {str(b): i for i, b in enumerate(Z['dn'])}
cache = {k: np.memmap(R + f'share/cloth_{k}.pc2', '<f4', 'r', 32, (FR, K.PART[k][1] - K.PART[k][0], 3)) for k in ('mantle', 'robe')}
LINK = {c: sorted((b for b in bi if b.rsplit('_', 1)[0] == c), key=lambda b: int(b.rsplit('_', 1)[1])) for c in CH}
USE = [c for c in CH if c.startswith(('dyn_beads_', 'dyn_beard_'))]
smooth = K.smooth


def sheet(g, rows, cols, closed, fur=0.):
    """fur: so far the fur of the collar stands off its lower edge; it hangs on nine centimetres below it"""
    g = g.reshape(rows, cols, 3).astype('f8')
    e = np.concatenate([g[:, -3:], g, g[:, :3]], 1) if closed else np.pad(g, ((0, 0), (3, 3), (0, 0)), 'edge')
    g = (e[:, 1:-5] + e[:, 5:-1] + 2 * e[:, 3:-3]) / 4                 # over the folds, not into them
    a = np.roll(g, -2, 1) - np.roll(g, 2, 1) if closed else np.gradient(g, axis=1)
    n = np.cross(a, np.gradient(g, axis=0))
    s = np.sign((n * (g - g.mean((0, 1)))).sum())
    n *= s / (np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9)
    row = np.repeat(np.arange(rows) / (rows - 1), cols).reshape(rows, cols)
    if fur:
        g = g + n * (fur * smooth(.66, .82, row))[..., None]
        d = g[-1] - g[-3]
        d = d / (np.linalg.norm(d, axis=-1, keepdims=True) + 1e-9) + [0, 0, -.6]
        d /= np.linalg.norm(d, axis=-1, keepdims=True)
        g = np.concatenate([g, g[-1:] + d[None] * np.array([.02, .04, .06, .08])[:, None, None]])
        n = np.concatenate([n, np.repeat(n[-1:], 4, 0)])
        row = np.concatenate([row, np.ones((4, cols))])
    k = 2 if closed else 3
    return g[::2, ::k].reshape(-1, 3), n[::2, ::k].reshape(-1, 3), row[::2, ::k].ravel()


def lift(x, S, r, gap, deep, neck, collar=(.12, .30)):
    """how far x has to go to lie on the sheet"""
    g, n, row = S
    d = ((x[:, None] - g[None]) ** 2).sum(-1)
    w = np.exp(-(d - d.min(1, keepdims=True)) / .04 ** 2)
    w /= w.sum(1, keepdims=True)
    q, m, h = w @ g, w @ n, w @ row
    m /= np.linalg.norm(m, axis=1, keepdims=True) + 1e-9
    e = ((x - q) * m).sum(1)
    side = np.linalg.norm(x - q - e[:, None] * m, axis=1)
    p = np.clip(r + gap - e, 0, None) * smooth(-deep, -deep + .03, e) * np.clip(2 - side / .05, 0, 1)
    if neck:
        p = p * smooth(collar[0], collar[1], h)
    return p[:, None] * m


# the beads as they lie at rest, carried along by the mantle's bones
bd = LINK['dyn_beads_00']
J = np.array([Z['dh'][bi[b]] for b in bd] + [Z['dt'][bi[bd[-1]]]])
mv, mg = Z['mantle_v'].astype('f8'), Z['mantle_g'] / Z['mantle_g'].sum(1, keepdims=True)
d = ((J[:, None] - mv[None]) ** 2).sum(-1)
w = np.exp(-(d - d.min(1, keepdims=True)) / .10 ** 2)
JG = (w / w.sum(1, keepdims=True)) @ mg
JG[-1] = JG[0]
for s_ in '_l', '_r':                       # they lie on his chest and do not go up with a raised arm
    for b_, k_ in (('upperarm', 1.), ('lowerarm', 1.), ('clavicle', .6)):
        for q_ in [i for x, i in n_.items() if x.startswith(b_) and x.endswith(s_)]:
            JG[:, n_['spine_03']] += k_ * JG[:, q_]
            JG[:, q_] *= 1 - k_
m_ = len(bd)
free = np.interp(np.abs(np.arange(m_ + 1) / m_ - .5) * 2, [0, .35, .7, 1], [.11, .06, .022, .004])       # how far they may swing: lowest bead .. nape
LB = np.linalg.norm(np.diff(J, axis=0), axis=1)
KIN = {}


def inward(x, f, r=.135, most=.12):
    """the string hangs inward of the sleeves: out of a tube round each upper arm, towards the middle of the chest"""
    side = W[f, n_['spine_03']] @ [1., 0, 0]
    out = np.zeros_like(x)
    for s, k in ('_l', -1), ('_r', 1):
        a, b, c = (P[f, n_[q + s]] for q in ('upperarm', 'lowerarm', 'hand'))
        for p, q in (a + .35 * (b - a), b), (b, b + .5 * (c - b)):
            h = np.clip(((x - p) @ (q - p)) / ((q - p) @ (q - p)), 0, 1)
            d = np.linalg.norm(x - p - h[:, None] * (q - p), axis=1)
            out += np.clip(r - d, 0, most)[:, None] * k * side * .5
        # and out of what hangs down from the forearm: seen along his spine, so far beside it
        R, o = W[f, n_['spine_03']], P[f, n_['spine_03']]
        y, p, q = (x - o) @ R, (b - o) @ R, (c - o) @ R
        e = (q - p)[:2]
        h = np.clip((y[:, :2] - p[:2]) @ e / max(e @ e, 1e-6), 0, 1)
        d = np.linalg.norm(y[:, :2] - p[:2] - h[:, None] * e, axis=1)
        low = p[2] + h * (q[2] - p[2]) - y[:, 2]
        out += (np.clip(.235 - d, 0, most + .02) * smooth(-.02, .06, low) * (1 - smooth(.35, .55, low)))[:, None] * k * side * .5
    return out


# what of the string is tucked into the robe stays in there (else the tassel comes out of his side and his back)
# in the slow bow at the end the loose hairs run down along the braid instead of tangling round his folded hands
BOW = (37.20, 37.70)
TUCK = np.array([0, 0, 0, 0, 0, 0, 0, .5] + [1.] * 7 + [.5, 0, 0, 0, 0, 0, 0, 0])[:, None]


def along(x, b, a, keep=.034):
    """a loose lock x that follows the braid b, a: how much"""
    c = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(b, axis=0), axis=1))])
    l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(x, axis=0), axis=1))])
    at = lambda q: np.stack([np.interp(q, c, b[:, i]) for i in range(3)], 1)
    q = np.linspace(0, c[-1], 200)
    s0 = q[np.linalg.norm(at(q) - x[0], axis=1).argmin()]
    o = x[0] - at(np.array([s0]))[0]
    n = np.linalg.norm(o)
    k = smooth(0, .16, l)[:, None]                                          # comes in to the braid's own surface within 16 cm
    g = at(np.minimum(s0 + l, c[-1])) + o * (1 - k) + o / max(n, 1e-6) * min(n, keep) * k
    return x * (1 - a) + g * a


def beads(f, S):
    s = K.skin(J, JG, f)
    dv = X0[f, CH.index('dyn_beads_00'), :m_ + 1] - s
    l = np.linalg.norm(dv, axis=1)
    x = s + dv * (np.tanh(l / free) * free / np.maximum(l, 1e-9))[:, None]
    for it in range(40):
        if it % 5 == 0 and it < 36:
            x = x + inward(x, f)
            x = x + .8 * sum(lift(x, q, .036, .012, .20, False) for q in S)
        x[0] = x[-1] = s[0]
        x = x * (1 - TUCK) + s * TUCK
        for o in (0, 1):
            i = np.arange(o, m_, 2)
            e = x[i + 1] - x[i]
            ln = np.linalg.norm(e, axis=1)
            c = (e * ((ln - LB[i]) / np.maximum(ln, 1e-9))[:, None]) / 2
            x[i] += c
            x[i + 1] -= c
        e = x[2:] - x[:-2]                       # no zigzag: over two links nearly straight
        ln = np.linalg.norm(e, axis=1)
        c = e * (np.clip(1.86 * LB[1:] - ln, 0, None) / np.maximum(ln, 1e-9))[:, None] * .25
        x[2:] += c
        x[:-2] -= c
        x += (W[f, n_['spine_03']] @ [0, 0, -1.]) * (.0025 * (free / free.max()) ** 2)[:, None]
    return x


# the smile: the camera looks up from below his chin, so the braid lies to his right side and leaves the mouth free
SMILE = (33.12, 33.55, 35.29)
JB = np.array([Z['dh'][bi[b]] for b in LINK['dyn_beard_00']] + [Z['dt'][bi[LINK['dyn_beard_00'][-1]]]])


def smile(f):
    t = f / K.FPS
    return float(smooth(SMILE[0], SMILE[1], t)) if f < int(np.ceil(SMILE[2] * K.FPS - 1e-6)) else 0.


def aside(x, f, S, a):
    c, k = n_['spine_03'], np.arange(len(JB))
    g = JB + np.stack([-.125 * smooth(0, 1.9, k), .065 * smooth(0, 1.4, k) * (1 - .6 * smooth(2, 5, k)), -.045 * smooth(0, 1.4, k)], 1)
    g = P[f, c] + (g - K.Hd[c]) @ W[f, c].T
    g += (x[0] - g[0]) * (1 - smooth(0, 1.6, k))[:, None]
    for _ in range(3):
        g = g + sum(lift(g, q, .030, .0, .12, True, (.38, .60)) for q in S)
    b = a * np.interp(k, [0, 1, 7, 11], [1, 1, .85, .5])[:, None]
    return x * (1 - b) + g * b


# he beckons: the raised sleeve comes up in front of his chest and takes the braid with it, so the braid lies over the sleeve and does not run through it
OVER = (4.95, 5.12, 6.90, 7.20)


def over(x, f, r=.046, wide=.055, most=.20):
    """forward, out of his chest, until every link lies before the foremost cloth of the sleeves at its place"""
    t = f / K.FPS
    a = float(smooth(OVER[0], OVER[1], t) * (1 - smooth(OVER[2], OVER[3], t)))
    if a <= 0:
        return x
    w = W[f, n_['spine_03']] @ [0, -1., 0]
    w[2] = 0
    w /= np.linalg.norm(w)
    g = np.asarray(cache['robe'][f][74 * 118:], 'f8')
    u = np.linspace(0, len(x) - 1, 4 * (len(x) - 1) + 1)                 # between the joints too
    k = np.minimum(u.astype(int), len(x) - 2)
    y = x[k] + (u - k)[:, None] * (x[k + 1] - x[k])
    d = g[None] - y[:, None]
    s = d @ w
    l = np.linalg.norm(d - s[..., None] * w, axis=2)
    s = np.where((l < wide) & (s > -r - .02), s + r + .006, 0).max(1).clip(0, most)
    p = np.zeros(len(x))
    for i, v in zip(u, s):                                              # each joint takes what the places beside it need, the next ones follow softly
        p = np.maximum(p, v * np.clip(1.35 - np.abs(np.arange(len(x)) - i) * .35, 0, 1))
    p[0] = 0
    return x + (a * p)[:, None] * w


def one(f):
    S = [sheet(cache['mantle'][f], 20, 120, True), sheet(cache['robe'][f][:26 * 118], 26, 118, False)]
    out = {'dyn_beads_00': beads(f, S)}
    SF = [sheet(cache['mantle'][f], 20, 120, True, .045), S[1]]          # the braid lies on the fur of the collar, not in it
    for c in USE:
        if 'beard' in c:
            k = len(LINK[c])
            x = X0[f, CH.index(c), :k + 1]
            r = .046 if c.endswith('_00') else .016
            y, a = x.copy(), smile(f)
            for _ in range(3):
                y = y + sum(lift(y, q, r, .006, .17 if c.endswith('_00') else .12, True, (.12 - .10 * a, .30 - .16 * a) if not c.endswith('_00') else (.12 + .24 * a, .30 + .28 * a)) for q in (SF if c.endswith('_00') else S))
            if a and c.endswith('_00'):
                y = aside(y, f, S, a)
            if c.endswith('_00'):
                y = over(y, f)
                braid = y
            elif f / K.FPS > BOW[0]:
                y = along(y, braid, float(smooth(BOW[0], BOW[1], f / K.FPS)))
            out[c] = y - x                       # only the push, it is evened out over time
    return out


def between(a, b):
    v, c = np.cross(a, b), (a * b).sum(-1)
    k = 1 / np.maximum(1 + c, 1e-6)
    x, y, z = v.T
    o = np.zeros_like(x)
    M = np.stack([o, -z, y, z, o, -x, -y, x, o], -1).reshape(-1, 3, 3)
    return np.eye(3) + M + (M @ M) * k[:, None, None]


def qm(q):
    q = q / np.linalg.norm(q, axis=-1, keepdims=True)
    w, x, y, z = q.T
    return np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y), 2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x), 2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)], -1).reshape(-1, 3, 3)


def mq(M):
    m = M
    q = np.stack([1 + m[:, 0, 0] + m[:, 1, 1] + m[:, 2, 2], 1 + m[:, 0, 0] - m[:, 1, 1] - m[:, 2, 2], 1 - m[:, 0, 0] + m[:, 1, 1] - m[:, 2, 2], 1 - m[:, 0, 0] - m[:, 1, 1] + m[:, 2, 2]], 1)
    a = np.sqrt(np.maximum(q, 0)) / 2
    i = a.argmax(1)
    s = np.stack([m[:, 2, 1] - m[:, 1, 2], m[:, 0, 2] - m[:, 2, 0], m[:, 1, 0] - m[:, 0, 1]], 1)
    p = np.stack([m[:, 1, 0] + m[:, 0, 1], m[:, 0, 2] + m[:, 2, 0], m[:, 2, 1] + m[:, 1, 2]], 1)
    b = np.maximum(a[np.arange(len(a)), i], 1e-9) * 4
    T = np.empty((4, len(a), 4))
    T[0] = np.stack([b * b / 4, s[:, 0], s[:, 1], s[:, 2]], 1)
    T[1] = np.stack([s[:, 0], b * b / 4, p[:, 0], p[:, 1]], 1)
    T[2] = np.stack([s[:, 1], p[:, 0], b * b / 4, p[:, 2]], 1)
    T[3] = np.stack([s[:, 2], p[:, 1], p[:, 2], b * b / 4], 1)
    q = T[i, np.arange(len(a))]
    return q / np.linalg.norm(q, axis=1, keepdims=True)


def even(y, k):
    """evened over time, never across a cut"""
    y = y.copy()
    for a, b in zip([0] + K.cutf, K.cutf + [FR]):
        for _ in range(k):
            z = np.concatenate([y[a:a + 1], y[a:b], y[b - 1:b]])
            y[a:b] = (z[:-2] + 2 * z[1:-1] + z[2:]) / 4
    return y


if __name__ == '__main__':
    with multiprocessing.get_context('fork').Pool(48) as p:
        O = p.map(one, range(FR), chunksize=6)
    D = A['D'].astype('f8')
    say, WR, ERR = [], {}, 0.
    for c in USE:
        B = LINK[c]
        k = len(B)
        x = X0[:, CH.index(c), :k + 1]
        if 'beads' in c:
            s = np.stack([K.skin(J, JG, f) for f in range(FR)])
            y = s + even(np.stack([o[c] for o in O]) - s, 1)
        else:
            y = x + even(np.stack([o[c] for o in O]), 3)
        L = np.linalg.norm(Z['dt'][[bi[b] for b in B]] - Z['dh'][[bi[b] for b in B]], axis=1)
        old = new = W[:, n_[str(Z['dp'][bi[B[0]]])]]
        at = (y if 'beads' in c else x)[:, 0]
        last = at.copy()
        for j, b in enumerate(B):
            Rb = Z['dm'][bi[b]].astype('f8')
            i = dn.index(b)
            old = old @ Rb @ qm(A['Draw'][:, i] if 'Draw' in A else D[:, i]) @ Rb.T          # how the bake turned this link
            u0 = np.einsum('fij,j->fi', old, (Z['dt'][bi[b]] - Z['dh'][bi[b]]) / L[j])
            u1 = y[:, j + 1] - last
            u1 = u1 / np.maximum(np.linalg.norm(u1, axis=1, keepdims=True), 1e-9)
            M = between(u0, u1) @ old
            bad = (u0 * u1).sum(1) < -.98                    # nearly opposite: turn over a side axis instead
            if bad.any():
                s_ = np.cross(u0[bad], [.31, .22, .92])
                s_ /= np.linalg.norm(s_, axis=1, keepdims=True)
                M[bad] = between(s_, u1[bad]) @ between(u0[bad], s_) @ old[bad]
            q = mq(np.einsum('ji,fjk->fik', Rb, np.swapaxes(new, -1, -2)) @ M @ Rb)
            for f in range(1, FR):
                if q[f] @ q[f - 1] < 0:
                    q[f] *= -1
            D[:, i] = q
            new = new @ Rb @ qm(q) @ Rb.T
            ERR = max(ERR, float(np.linalg.norm(np.einsum('fij,j->fi', new, (Z['dt'][bi[b]] - Z['dh'][bi[b]]) / L[j]) - u1, axis=1).max()))
            WR[b] = (new, last.copy())
            last = last + u1 * L[j]
        say.append(f'{c[4:]}: moved {np.linalg.norm(y - x, axis=2).max():.2f}' + (f', loop open by at most {np.linalg.norm(last - y[:, 0], axis=1).max() * 1000:.0f} mm' if 'beads' in c else ''))
    # the red tassel hangs from the lowest bead like a little weight (bones are added to the file if the bake left them out)
    B = sorted((b for b in bi if b.startswith('dyn_beadtassel_00_')), key=lambda b: int(b.rsplit('_', 1)[1]))
    top = str(Z['dp'][bi[B[0]]])
    h0 = Z['dh'][bi[B[0]]]
    M, a = WR[top]
    at = a + np.einsum('fij,j->fi', M, h0 - Z['dh'][bi[top]])
    lg = .13
    chest = W[:, n_['spine_01']]
    p, v, u1 = at[0] + chest[0] @ [0, -.02, -lg], np.zeros(3), np.empty((FR, 3))
    for f in range(FR):
        g = max(f - 1, 0) if f not in K.cutf else f
        if g == f:
            p, v = at[f] + chest[f] @ [0, -.02, -lg], np.zeros(3)
        S = [sheet(cache['robe'][f][:26 * 118], 26, 118, False)]
        for s in range(8):
            w = (s + 1) / 8
            q = at[g] * (1 - w) + at[f] * w
            dt = 1 / 24 / 8
            home = q + chest[f] @ [0, -.03, -lg]
            v = (v + dt * (np.array([0, 0, -9.8]) + 60 * (home - p))) * np.exp(-3.5 * dt)
            n = p + v * dt
            if s % 4 == 3:
                n = n + lift(n[None], S[0], .022, .004, .12, False)[0]
            n = q + (n - q) * lg / max(np.linalg.norm(n - q), 1e-6)
            v, p = np.clip((n - p) / dt, -9, 9), n
        u1[f] = (p - at[f]) / lg
    u1 = .12 * u1 + .88 * np.einsum('fij,j->fi', chest, np.array([0, -.03, -lg]) / lg)          # inside the robe there is no room to swing
    u1 = even(u1, 1)
    par, names2, add = M, dn[:], []
    r0 = np.array([0, 0, -1.])
    tw = chest @ np.eye(3)
    M2 = between(np.einsum('fij,j->fi', tw, r0), u1 / np.linalg.norm(u1, axis=1, keepdims=True)) @ tw
    for b in B:
        Rb = Z['dm'][bi[b]].astype('f8')
        q = mq(np.einsum('ji,fjk->fik', Rb, np.swapaxes(par, -1, -2)) @ M2 @ Rb)
        for f in range(1, FR):
            if q[f] @ q[f - 1] < 0:
                q[f] *= -1
        par = M2
        if b in names2:
            D[:, names2.index(b)] = q
        else:
            names2.append(b), add.append(q)
    if 'Draw' not in A:
        A['Draw'] = A['D'].copy()
    if add:
        D = np.concatenate([D, np.stack(add, 1)], 1)
        A['Draw'] = np.concatenate([A['Draw'], np.tile(np.array([1, 0, 0, 0], 'f4'), (FR, len(add), 1))], 1)
        A['dnames'] = np.array(names2)
    A['D'] = D.astype('f4')
    t = R + 'share/anim_master.t.npz'
    np.savez_compressed(t, **A)
    os.replace(t, R + 'share/anim_master.npz')
    print('; '.join(say))
    print('turning error of the worst link', round(ERR, 5))
    print('chains laid', round(time.time() - T0, 1), 's')
