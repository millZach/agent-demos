"""Small geometry kit for the body: natural spline nets, grids with turned-in edges, sweeps, lathes. Numpy only."""
import numpy as np
A = lambda *a: np.array(a, float)
def ncs(t, Y, q):
    """natural cubic spline through Y (n,...) at t, evaluated at q; straight on outside"""
    t = np.asarray(t, float); Y = np.asarray(Y, float); n = len(t); h = np.diff(t); M = np.eye(n); R = np.zeros_like(Y)
    for i in range(1, n - 1): M[i, i-1], M[i, i], M[i, i+1] = h[i-1], 2*(h[i-1]+h[i]), h[i]; R[i] = 6*((Y[i+1]-Y[i])/h[i]-(Y[i]-Y[i-1])/h[i-1])
    m = np.linalg.solve(M, R.reshape(n, -1)).reshape(Y.shape); q = np.asarray(q, float); i = np.clip(np.searchsorted(t, q, side='right')-1, 0, n-2); s = (-1,)+(1,)*(Y.ndim-1)
    H = h[i].reshape(s); a = ((t[i+1]-q)/h[i]).reshape(s); b = 1-a; ac = a.clip(0, 1); bc = b.clip(0, 1)
    return a*Y[i]+b*Y[i+1]+((ac**3-ac)*m[i]+(bc**3-bc)*m[i+1])*H*H/6
class Net:
    """tensor surface through a small control net C[k,g,3] at stations U and guides V"""
    def __init__(s, U, V, C): s.U, s.V, s.C = np.asarray(U, float), np.asarray(V, float), np.asarray(C, float); s.IU, s.IV = np.eye(len(U)), np.eye(len(V)); s.post = None
    def __call__(s, u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float)); sh = u.shape; bu, bv = ncs(s.U, s.IU, u.ravel()), ncs(s.V, s.IV, v.ravel()); P = np.einsum('qk,qg,kgc->qc', bu, bv, s.C)
        if s.post: P = s.post(P, u.ravel(), v.ravel())
        return P.reshape(*sh, 3)
    def u_at(s, v, x, ax=0, n=700, lo=None, hi=None):
        """u where coordinate ax equals x, for every v"""
        v = np.atleast_1d(np.asarray(v, float)); x = np.broadcast_to(np.asarray(x, float), v.shape); us = np.linspace(s.U[0] if lo is None else lo, s.U[-1] if hi is None else hi, n); P = s(us[:, None], v[None, :])[..., ax]
        return np.array([np.interp(x[j], np.maximum.accumulate(P[:, j]), us) for j in range(len(v))])
def mirror_net(U, V, C):
    """half net (v from 0 at the centre line) to a full one"""
    C = np.asarray(C, float); M = C[:, :0:-1].copy(); M[..., 1] *= -1; return Net(U, np.concatenate([-np.asarray(V)[:0:-1], V]), np.concatenate([M, C], 1))
def unit(a): return a/np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-12)
def normals(P):
    n = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)); return unit(n)
def quads(nu, nv, cu=False, cv=False, keep=None):
    i = np.arange(nu if cu else nu-1); j = np.arange(nv if cv else nv-1); I, J = np.meshgrid(i, j, indexing='ij'); I2, J2 = (I+1) % nu, (J+1) % nv
    F = np.stack([I*nv+J, I2*nv+J, I2*nv+J2, I*nv+J2], -1)
    if keep is not None: F = F[keep]
    return F.reshape(-1, 4)
LIP = ((.0006, .0012), (.0008, .0045), (.0008, .0150))            # (outwards, down) of a turned-in edge
def sheet(P, out, turn='uUvV', keep=None, lip=LIP):
    """grid P[nu,nv,3] to a skin with turned-in edges. out: direction (or point function) the normal must face. turn: which edges (u first, U last, v first, V last)"""
    N = normals(P); c = P.shape[0]//2, P.shape[1]//2; o = np.asarray(out(P[c]) if callable(out) else out, float); flip = (N[c]@o) < 0
    if flip: N = -N
    K = np.ones((P.shape[0]-1, P.shape[1]-1), bool) if keep is None else keep
    def add(P, N, K, axis, end):
        P, N, K = (np.moveaxis(a, axis, 0) for a in (P, N, K)); e, e2 = (0, 1) if end == 0 else (-1, -2); t = P[e]-P[e2]; n = N[e]; t = unit(t-(t*n).sum(-1, keepdims=True)*n); R = [P[e]+t*a-n*b for a, b in lip]; kk = K[e]
        for r in R: P = np.concatenate([r[None], P] if end == 0 else [P, r[None]]); N = np.concatenate([n[None], N] if end == 0 else [N, n[None]]); K = np.concatenate([kk[None], K] if end == 0 else [K, kk[None]])
        return tuple(np.moveaxis(a, 0, axis) for a in (P, N, K))
    for c in turn: P, N, K = add(P, N, K, 0 if c in 'uU' else 1, 0 if c in 'uv' else 1)
    F = quads(*P.shape[:2], keep=K); V = P.reshape(-1, 3)
    if flip: F = F[:, ::-1]
    return clean(V, F)
def clean(V, F):
    use = np.zeros(len(V), bool); use[np.asarray(F).ravel()] = True; m = np.cumsum(use)-1; return V[use], m[np.asarray(F)]
def mir(vf):
    v, f = vf; v = v.copy(); v[:, 1] *= -1; return v, [tuple(q)[::-1] for q in f]
def join(L):
    V, F, n = [], [], 0
    for v, f in L: V.append(v); F += [tuple(int(i)+n for i in q) for q in f]; n += len(v)
    return np.concatenate(V), F
def vol(v, f):
    s = 0
    for q in f:
        for k in range(1, len(q)-1): s += np.dot(v[q[0]], np.cross(v[q[k]], v[q[k+1]]))
    return s
def closed(v, f):
    """fix the direction of one closed piece"""
    c = v.mean(0); return (v, f) if vol(v-c, f) > 0 else (v, [tuple(q)[::-1] for q in f])
def frames(P, up):
    """tangent, side, up along a path; up: vector or (n,3)"""
    T = unit(np.gradient(P, axis=0)); up = np.broadcast_to(np.asarray(up, float), P.shape); S = unit(np.cross(T, up)); return T, S, np.cross(S, T)
def sweep(P, prof, up=(0, 0, 1), scale=1., cap=True):
    """closed profile [(side, up)] along P: a closed solid. scale: number, (n,) or (n,2)"""
    P = np.asarray(P, float); n = len(P); pr = np.asarray(prof, float); m = len(pr); sc = np.asarray(scale, float); sc = np.broadcast_to(sc[:, None] if sc.ndim == 1 else sc, (n, 2)); T, S, U = frames(P, up)
    V = P[:, None]+S[:, None]*(pr[None, :, :1]*sc[:, None, :1])+U[:, None]*(pr[None, :, 1:]*sc[:, None, 1:]); return tube(V)
def tube(V, dome=0):
    """rings V[n,m,3] to a closed solid with fan caps"""
    n, m = V.shape[:2]; F = [tuple(q) for q in quads(n, m, cv=True)]; v = V.reshape(-1, 3); a, b = V[0].mean(0), V[-1].mean(0); v = np.concatenate([v, a[None], b[None]]); i0 = n*m
    F += [(i0, j, (j+1) % m) for j in range(m)]+[(i0+1, (n-1)*m+(j+1) % m, (n-1)*m+j) for j in range(m)]; return closed(v, F)
def circ(r, n=12, ry=None): a = np.linspace(0, 2*np.pi, n, endpoint=False); return np.stack([np.cos(a)*r, np.sin(a)*(r if ry is None else ry)], 1)
def half(w, h, n=9, base=.004):
    """half-round moulding: width w, height h above the skin, sunk by base"""
    a = np.linspace(0, np.pi, n); return np.concatenate([np.stack([np.cos(a)*w/2, np.sin(a)**.8*h], 1), A((-w/2, -base), (w/2, -base))])
def rbox(w, h, r=.3, n=4):
    """rounded rectangle, r as part of the smaller side"""
    r = r*min(w, h); o = []
    for cx, cy, a0 in ((w/2-r, h/2-r, 0), (-w/2+r, h/2-r, 90), (-w/2+r, -h/2+r, 180), (w/2-r, -h/2+r, 270)):
        for a in np.radians(np.linspace(a0, a0+90, n)): o.append((cx+r*np.cos(a), cy+r*np.sin(a)))
    return np.array(o)
def lathe(prof, at, axis, n=32, sy=1., sz=1.):
    """closed solid of revolution. prof: [(along, radius)] open list; first and last are closed with caps unless radius 0. axis: direction of 'along'"""
    ax = unit(np.asarray(axis, float)); up = A(0, 0, 1) if abs(ax[2]) < .9 else A(1, 0, 0); s = unit(np.cross(up, ax)); w = np.cross(ax, s); a = np.linspace(0, 2*np.pi, n, endpoint=False); at = np.asarray(at, float); V, F = [], []; rings = []
    for d, r in prof:
        if r < 1e-6: rings.append((len(V), 1)); V.append(at+ax*d)
        else: rings.append((len(V), n)); V += list(at+ax*d+np.outer(np.cos(a)*r*sy, s)+np.outer(np.sin(a)*r*sz, w))
    for (i, p), (j, q) in zip(rings[:-1], rings[1:]):
        for k in range(n):
            l = (k+1) % n
            if p == n and q == n: F.append((i+k, i+l, j+l, j+k))
            elif p == 1 and q == n: F.append((i, j+l, j+k))
            elif p == n: F.append((i+k, i+l, j))
    for e, rv in ((rings[0], 1), (rings[-1], 0)):
        if e[1] == n: c = len(V); V.append(np.mean(V[e[0]:e[0]+n], 0)); F += [((c, e[0]+k, e[0]+(k+1) % n) if not rv else (c, e[0]+(k+1) % n, e[0]+k)) for k in range(n)]
    return closed(np.array(V), F)
def torus_lathe(prof, at, axis, n=32, sy=1., sz=1.):
    """ring: closed profile [(along, radius)] all radii > 0"""
    ax = unit(np.asarray(axis, float)); up = A(0, 0, 1) if abs(ax[2]) < .9 else A(1, 0, 0); s = unit(np.cross(up, ax)); w = np.cross(ax, s); a = np.linspace(0, 2*np.pi, n, endpoint=False); p = np.asarray(prof, float); m = len(p)
    D = np.outer(np.cos(a)*sy, s)+np.outer(np.sin(a)*sz, w); V = np.asarray(at, float)+p[None, :, :1]*ax+D[:, None]*p[None, :, 1:]; return closed(V.reshape(-1, 3), [tuple(q) for q in quads(n, m, True, True)])
def box(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float); v = np.array([[(a, b)[i][0], (a, b)[j][1], (a, b)[k][2]] for i in (0, 1) for j in (0, 1) for k in (0, 1)]); return closed(v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
def path(pts, n, t=None):
    """smooth curve through a few points, n samples at even spacing"""
    p = np.asarray(pts, float); t = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]) if t is None else t; q = ncs(t, p, np.linspace(t[0], t[-1], 400)); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]); s = np.linspace(0, d[-1], n)
    return np.stack([np.interp(s, d, q[:, i]) for i in range(p.shape[1])], 1)
def even(q, n):
    """the same polyline with n evenly spaced points"""
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]); s = np.linspace(0, d[-1], n); return np.stack([np.interp(s, d, q[:, i]) for i in range(q.shape[1])], 1)
def steps(*bn):
    """steps((0,.3,5),(.3,1,9)): breakpoints with counts, joined"""
    o = [np.linspace(a, b, n+1)[(1 if i else 0):] for i, (a, b, n) in enumerate(bn)]; return np.concatenate(o)
def disc(at, axis, R, front, back, nr=22, n=72, sy=1., sz=1.):
    """round glass plate: front(r, side, up) and back(r, side, up) give the height along the axis"""
    ax = unit(np.asarray(axis, float)); s = unit(np.cross(A(0, 0, 1), ax)); w = np.cross(ax, s); a = np.linspace(0, 2*np.pi, n, endpoint=False); r = np.linspace(0, R, nr+1)[1:]; rr, aa = np.meshgrid(r, a, indexing='ij'); X, Y = rr*np.cos(aa), rr*np.sin(aa); V = []
    for fn in (front, back): h = fn(rr, X, Y); V.append((np.asarray(at, float)+X[..., None]*sy*s+Y[..., None]*sz*w+h[..., None]*ax).reshape(-1, 3)); V.append((np.asarray(at, float)+ax*float(fn(np.zeros(1), np.zeros(1), np.zeros(1))[0]))[None])
    m = nr*n; q = quads(nr, n, cv=True); F = [tuple(i) for i in q]+[(m, k, (k+1) % n) for k in range(n)]; o = m+1; F += [tuple(i+o)[::-1] for i in q]+[(o+m, o+(k+1) % n, o+k) for k in range(n)]; e = (nr-1)*n
    F += [(e+(k+1) % n, e+k, o+e+k, o+e+(k+1) % n) for k in range(n)]; v = np.concatenate(V); F = [f[::-1] for f in F]; return closed(v, F)
def frame(c, w, h, ax, prof, r=.18, n=6):
    """closed moulding round a rounded rectangle that lies in the y-z plane. prof: closed [(outwards, along ax)]"""
    p = rbox(w, h, r, n); t = unit(np.roll(p, -1, 0)-np.roll(p, 1, 0)); o = np.stack([t[:, 1], -t[:, 0]], 1); pr = np.asarray(prof, float); q = p[:, None]+o[:, None]*pr[None, :, :1]; V = np.stack([np.broadcast_to(pr[None, :, 1]*ax, q.shape[:2]), q[..., 0], q[..., 1]], -1)+np.asarray(c, float)
    return closed(V.reshape(-1, 3), [tuple(i) for i in quads(len(p), len(pr), True, True)])
