"""Geometry, soft-body and material helpers shared by the boats and the animals. Numpy only, seeded."""
from kit import *
TAU = 2 * math.pi
def unit(v): v = np.asarray(v, float); return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def ss(a, b, x): y = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return y * y * (3 - 2 * y)
def lerp(a, b, t): return a + (b - a) * t
def rot(rx=0, ry=0, rz=0):
    """Rotation matrix, x then y then z (the same order as Blender's XYZ euler)."""
    a, b, c, d, e, f = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz)
    return np.array([[e, -f, 0], [f, e, 0], [0, 0, 1]]) @ np.array([[c, 0, d], [0, 1, 0], [-d, 0, c]]) @ np.array([[1, 0, 0], [0, a, -b], [0, b, a]])
def frames(P, up=None):
    """Tangent, side and up along a polyline. up=None: turn as little as possible (ropes, tubes)."""
    P = np.asarray(P, float); T = unit(np.gradient(P, axis=0))
    if up is not None: S = unit(np.cross(np.broadcast_to(np.asarray(up, float), T.shape), T)); return T, S, np.cross(T, S)
    a = np.array([0, 0, 1.0]) if abs(T[0][2]) < .9 else np.array([1.0, 0, 0]); S = np.zeros_like(P); S[0] = unit(np.cross(a, T[0]))
    for i in range(1, len(P)): v = S[i - 1] - T[i] * (S[i - 1] @ T[i]); S[i] = unit(v)
    return T, S, np.cross(T, S)
def ring_faces(m, n, closed=True, off=0):
    i, j = np.meshgrid(np.arange(m - 1), np.arange(n if closed else n - 1), indexing='ij'); i, j = i.ravel(), j.ravel(); k = (j + 1) % n; return np.c_[i * n + j, i * n + k, (i + 1) * n + k, (i + 1) * n + j] + off

class G:
    """Pieces of one mesh. Every piece has its own wood coordinates (wc, metres, x along the grain), one random number (rn) and a colour (col)."""
    bare = False      # hull only: a boat the camera never sees, kept for its shadow
    lod = 0      # while building: 0 everything, 1 for boats some way off, 2 for far ones and those never in view
    def __init__(s, seed=0): s.p, s.rg = [], np.random.default_rng(seed)
    def add(s, V, Q=None, T=None, mi=0, wc=None, rn=None, col=None, smooth=False):
        V = np.asarray(V, 'f4').reshape(-1, 3); n = len(V); Q = np.zeros((0, 4), 'i4') if Q is None else np.asarray(Q, 'i4').reshape(-1, 4); T = np.zeros((0, 3), 'i4') if T is None else np.asarray(T, 'i4').reshape(-1, 3)
        rn = s.rg.random() if rn is None else rn; col = (1, 1, 1) if col is None else col
        s.p.append(dict(V=V, Q=Q, T=T, mi=np.broadcast_to(np.asarray(mi, 'i4'), len(Q) + len(T)).copy(), wc=(V if wc is None else np.asarray(wc, 'f4').reshape(-1, 3)), rn=np.broadcast_to(np.asarray(rn, 'f4'), n).copy(), col=np.broadcast_to(np.asarray(col, 'f4'), (n, 3)).copy(), sm=np.full(len(Q) + len(T), smooth))); return s
    def put(s, g, at=(0, 0, 0), R=None, scale=1.0, mi=None, col=None):
        """Add a copy of another G, turned by R (matrix or yaw), scaled, moved."""
        R = np.eye(3) if R is None else rot(0, 0, R) if np.isscalar(R) else R; sc = np.asarray(scale, float); d = s.rg.random()
        for q in g.p: q = dict(q); q['V'] = ((q['V'] * sc) @ R.T + np.asarray(at, float)).astype('f4'); q['rn'] = (q['rn'] + d) % 1; q['mi'] = q['mi'] if mi is None else np.full(len(q['mi']), mi); q['col'] = q['col'] if col is None else q['col'] * np.asarray(col, 'f4'); s.p.append(q)
        return s
    # ---- shapes
    def sweep(s, P, sec, up=(0, 0, 1), scale=1.0, caps=True, mi=0, smooth=False, col=None, rn=None, twist=0.0):
        """Section sec (k,2: side, up) carried along points P. scale number, (n,) or (n,2)."""
        P = np.asarray(P, float); sec = np.asarray(sec, float); n, k = len(P), len(sec); T, S, U = frames(P, up); sc = np.asarray(scale, float); sc = np.full((n, 2), sc) if sc.ndim == 0 else np.repeat(sc[:, None], 2, 1) if sc.ndim == 1 else sc
        a = np.asarray(twist) * np.ones(n); x = sec[None, :, 0] * sc[:, :1]; y = sec[None, :, 1] * sc[:, 1:]; x, y = x * np.cos(a)[:, None] - y * np.sin(a)[:, None], x * np.sin(a)[:, None] + y * np.cos(a)[:, None]
        V = P[:, None] + x[..., None] * S[:, None] + y[..., None] * U[:, None]; along = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; wc = np.stack([np.repeat(along[:, None], k, 1), x, y], -1); Q = ring_faces(n, k); T3 = None; V, wc = V.reshape(-1, 3), wc.reshape(-1, 3)
        if caps:
            V = np.vstack([V, V[:k], V[-k:], V[:k].mean(0), V[-k:].mean(0)]); wc = np.vstack([wc, wc[:k], wc[-k:], wc[:k].mean(0), wc[-k:].mean(0)]); j = np.arange(k); jj = (j + 1) % k; b = n * k; T3 = np.vstack([np.c_[b + jj, b + j, np.full(k, b + 2 * k)], np.c_[b + k + j, b + k + jj, np.full(k, b + 2 * k + 1)]])
        if col is not None and np.ndim(col) == 2: col = np.repeat(np.asarray(col), k, 0); col = np.vstack([col, col[:k], col[-k:], col[:1], col[-1:]]) if caps else col
        s.add(V, Q, T3, mi, wc, rn, col, smooth); return s
    def beam(s, a, b, w, h, up=(0, 0, 1), c=None, mi=0, col=None, rn=None):
        """Timber from a to b with softened edges. w side width, h height, c size of the edge cut."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        if G.lod: return s.sweep(np.array([a, b]), np.array([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]), up if abs(unit(b - a) @ unit(up)) <= .98 else (1, 0, 0), 1.0, True, mi, False, col, rn)
        L_ = np.linalg.norm(b - a); c = min(w, h) * .14 if c is None else c; d = (b - a) / L_; sec = np.array([(-w / 2, -h / 2 + c), (-w / 2 + c, -h / 2), (w / 2 - c, -h / 2), (w / 2, -h / 2 + c), (w / 2, h / 2 - c), (w / 2 - c, h / 2), (-w / 2 + c, h / 2), (-w / 2, h / 2 - c)])
        if abs(d @ unit(up)) > .98: up = (1, 0, 0)
        e = min(c, L_ * .2); k = np.array([1 - 2 * c / w, 1 - 2 * c / h]); return s.sweep(np.array([a, a + d * e, b - d * e, b]), sec, up, np.array([k, (1, 1), (1, 1), k]), True, mi, False, col, rn)
    def rail(s, R, mi=0, col=None, rn=None, caps=True):
        """Timber from rings R (n,k,3), section counter-clockwise seen from its far end: smooth along its length, hard along its edges."""
        R = np.asarray(R, float); n, k = R.shape[:2]; along = np.r_[0, np.cumsum(np.linalg.norm(np.diff(R.mean(1), axis=0), axis=1))]; rn = s.rg.random() if rn is None else rn; y0 = 0.0
        for j in range(k):
            A, B = R[:, j], R[:, (j + 1) % k]; w = np.linalg.norm(B - A, axis=1); wc = np.stack([np.stack([along, np.full(n, y0), np.full(n, j * .01)], 1), np.stack([along, y0 + w, np.full(n, j * .01)], 1)], 1); s.add(np.stack([A, B], 1), ring_faces(n, 2, False), None, mi, wc, rn, col, True); y0 += float(w.mean())
        if caps:
            for e, o in ((0, -1), (-1, 1)): V = np.vstack([R[e], R[e].mean(0)]); j = np.arange(k); T3 = np.c_[j, (j + 1) % k, np.full(k, k)][:, ::o]; s.add(V, None, T3, mi, V - V[0], rn, col)
        return s
    def tube(s, P, r, n=8, mi=0, caps=True, smooth=True, col=None, rn=None):
        r = np.asarray(r, float)
        if G.lod:
            n = max(5 - G.lod, (n + 1) // (1 + G.lod)); k = len(P); st = 1 + G.lod
            if k > 10: j = np.unique(np.r_[np.arange(0, k, st), k - 1]); P = np.asarray(P)[j]; r = r[j] if r.ndim else r; col = np.asarray(col)[j] if col is not None and np.ndim(col) == 2 else col
        t = np.arange(n) * TAU / n; return s.sweep(P, np.c_[np.cos(t), np.sin(t)], None, r, caps, mi, smooth, col, rn)
    def lathe(s, prof, n=24, at=(0, 0, 0), R=None, mi=0, smooth=True, col=None, rn=None, a0=0.0, a1=TAU):
        """prof (k,2): radius, height. Turned about z, then R, then moved."""
        n = n if not G.lod else max(8 if G.lod == 1 else 6, n // (1 + G.lod)); prof = np.asarray(prof, float); full = abs(a1 - a0 - TAU) < 1e-6; m = n if full else n + 1; t = a0 + (a1 - a0) * np.arange(m) / n; V = np.stack([prof[:, None, 0] * np.cos(t), prof[:, None, 0] * np.sin(t), np.repeat(prof[:, 1:2], m, 1)], -1).reshape(-1, 3)
        r = prof[:, 0].max(); wc = np.stack([np.repeat(prof[:, 1:2], m, 1), np.repeat((r * t)[None], len(prof), 0), np.zeros((len(prof), m))], -1).reshape(-1, 3); V = V if R is None else V @ R.T
        if col is not None and np.ndim(col) == 2: col = np.repeat(np.asarray(col), m, 0)
        return s.add(V + np.asarray(at, float), ring_faces(len(prof), m, full), None, mi, wc, rn, col, smooth)
    def slab(s, V4, t, mi=0, col=None, rn=None):
        """Flat board from 4 corners (counter-clockwise from above), thickness t downwards along its normal."""
        V4 = np.asarray(V4, float); n = unit(np.cross(V4[1] - V4[0], V4[3] - V4[0])); V = np.vstack([V4 - n * t, V4]); x = unit(V4[1] - V4[0]); y = np.cross(n, x); o = V4[0]; return s.add(V, BOX_F, None, mi, np.c_[(V - o) @ x, (V - o) @ y, (V - o) @ n], rn, col)
    def ball(s, at, r, n=10, mi=0, col=None, R=None):
        n = n if not G.lod else max(6, n // (1 + G.lod)); a = np.linspace(0, math.pi, n // 2 + 1); a[0], a[-1] = .02, math.pi - .02; g = G(); g.lathe(np.c_[np.sin(a), -np.cos(a)], n, mi=mi, smooth=True, col=col); q = g.p[0]; q['V'] = ((q['V'] * np.broadcast_to(np.asarray(r, float), 3)) @ (np.eye(3) if R is None else R).T + np.asarray(at, float)).astype('f4'); s.p.append(q); return s
    # ---- to Blender
    def arrays(s):
        o, V, Q, T, mq, mt, sq, st = 0, [], [], [], [], [], [], []
        for p in s.p: k = len(p['Q']); V.append(p['V']); Q.append(p['Q'] + o); T.append(p['T'] + o); mq.append(p['mi'][:k]); mt.append(p['mi'][k:]); sq.append(p['sm'][:k]); st.append(p['sm'][k:]); o += len(p['V'])
        return np.vstack(V), np.vstack(Q), np.vstack(T), np.concatenate(mq + mt), np.concatenate(sq + st), np.vstack([p['wc'] for p in s.p]), np.concatenate([p['rn'] for p in s.p]), np.vstack([p['col'] for p in s.p])
    def mesh(s, W, name, mats, proto=False):
        V, Q, T, mi, sm, wc, rn, col = s.arrays(); return raw_mesh(W, name, V, Q, T, mats, mi, sm, dict(wc=('FLOAT_VECTOR', wc), rn=('FLOAT', rn), col=('FLOAT_COLOR', np.c_[col, np.ones(len(col), 'f4')])), proto)
def raw_mesh(W, name, V, Q, T, mats, mi=None, smooth=True, attrs=None, proto=False):
    """Like W.mesh, but quick for large quad and triangle arrays, with smooth or flat shading per face."""
    me = bpy.data.meshes.new(f'{W.part}_{name}'); T = np.zeros((0, 3), 'i4') if T is None else T; ln = np.r_[np.full(len(Q), 4), np.full(len(T), 3)].astype('i4'); fl = np.r_[np.asarray(Q).ravel(), np.asarray(T).ravel()].astype('i4')
    me.vertices.add(len(V)); me.vertices.foreach_set('co', np.asarray(V, 'f4').ravel()); me.loops.add(len(fl)); me.loops.foreach_set('vertex_index', fl); me.polygons.add(len(ln)); me.polygons.foreach_set('loop_start', np.r_[0, np.cumsum(ln)[:-1]].astype('i4'))
    if mi is not None: me.polygons.foreach_set('material_index', np.asarray(mi, 'i4'))
    for an, (kind, v) in (attrs or {}).items(): me.attributes.new(an, kind, 'POINT').data.foreach_set('vector' if kind == 'FLOAT_VECTOR' else 'color' if kind == 'FLOAT_COLOR' else 'value', np.ascontiguousarray(np.asarray(v, 'f4')).ravel())
    me.update(calc_edges=True); me.polygons.foreach_set('use_smooth', np.broadcast_to(np.asarray(smooth, bool), len(ln)).copy())
    for m in mats: me.materials.append(m)
    ob = bpy.data.objects.new(me.name, me)
    if proto: W.lib.objects.link(ob); return ob
    return W.link(ob)

# ---------------------------------------------------------------- soft bodies: tapered capsules melted together, then skinned
class Blob:
    def __init__(s, k=.03): s.c, s.k = [], k
    def cap(s, a, b, r1, r2=None, col=(1, 1, 1), bone=0, k=None, flat=None):
        """Capsule a-b. flat=(axis, factor): squash (factor < 1) or widen the section along that axis."""
        s.c.append((np.asarray(a, float), np.asarray(b, float), r1, r1 if r2 is None else r2, np.asarray(col, float), bone, s.k if k is None else k, flat)); return s
    def dist(s, P):
        out = []
        for a, b, r1, r2, _, _, _, fl in s.c:
            d = (b - a).astype('f4'); q = P - a.astype('f4'); t = np.clip(q @ d / max(float(d @ d), 1e-9), 0, 1); q = q - t[..., None] * d; l2 = (q * q).sum(-1)
            if fl is not None: h = q @ unit(fl[0]).astype('f4'); l2 = np.maximum(l2 - h * h, 0) + (h / fl[1]) ** 2
            out.append(np.sqrt(l2) - (r1 + (r2 - r1) * t))
        return out
    def field(s, P):
        D = s.dist(P); d = D[0]
        for e, c in zip(D[1:], s.c[1:]): h = np.clip(.5 + .5 * (d - e) / c[6], 0, 1); d = d + (e - d) * h - c[6] * h * (1 - h)
        return d
    def mesh(s, h, smooth=2):
        """Surface at grid step h: V, Q, colours, bone weights (n, bones)."""
        rr = np.array([max(c[2], c[3]) * max(1, (c[7] or (0, 1))[1]) for c in s.c])[:, None]; lo = (np.array([np.minimum(c[0], c[1]) for c in s.c]) - rr).min(0) - 2.5 * h; hi = (np.array([np.maximum(c[0], c[1]) for c in s.c]) + rr).max(0) + 2.5 * h
        ax = [np.arange(lo[i], hi[i] + h, h, 'f4') for i in range(3)]; P = np.stack(np.meshgrid(*ax, indexing='ij'), -1).astype('f4'); V, Q = nets(s.field(P), lo, h); E = np.vstack([Q[:, [0, 1]], Q[:, [1, 2]], Q[:, [2, 3]], Q[:, [3, 0]]])
        for _ in range(smooth):
            S = np.zeros_like(V); nb = np.zeros(len(V)); np.add.at(S, E[:, 0], V[E[:, 1]]); np.add.at(S, E[:, 1], V[E[:, 0]]); np.add.at(nb, E[:, 0], 1); np.add.at(nb, E[:, 1], 1); V = V * .5 + .5 * S / np.maximum(nb, 1)[:, None]
        D = np.stack(s.dist(V.astype('f4')), 1); w = np.exp(-np.maximum(D, 0) / (h * 1.6)) ** 2 + 1e-9; col = (w / w.sum(1, keepdims=True)) @ np.array([c[4] for c in s.c]); bo = np.array([c[5] for c in s.c]); B = np.zeros((len(V), bo.max() + 1)); r = np.array([max(c[2], c[3]) for c in s.c]); wb = np.exp(-np.maximum(D, 0) / (r * .55)) + 1e-9
        for j in range(len(bo)): B[:, bo[j]] = np.maximum(B[:, bo[j]], wb[:, j])
        B = B ** 3; return V, Q, col, B / B.sum(1, keepdims=True)
def nets(D, lo, h):
    """Surface nets: smooth quads where the field D changes sign."""
    S = D < 0; a, b, d = S.shape; c = np.zeros((a - 1, b - 1, d - 1), 'i1')
    for i in (0, 1):
        for j in (0, 1):
            for k in (0, 1): c += S[i:a - 1 + i, j:b - 1 + j, k:d - 1 + k]
    I = np.argwhere((c > 0) & (c < 8)); idx = np.full(c.shape, -1, 'i4'); idx[tuple(I.T)] = np.arange(len(I)); acc, cnt = np.zeros((len(I), 3)), np.zeros(len(I))
    for ax in range(3):
        o = [q for q in range(3) if q != ax]
        for u in (0, 1):
            for v in (0, 1):
                A = I.copy(); A[:, o[0]] += u; A[:, o[1]] += v; B = A.copy(); B[:, ax] += 1; da, db = D[tuple(A.T)], D[tuple(B.T)]; m = (da < 0) != (db < 0); t = np.where(m, da / np.where(m, da - db, 1), 0); p = np.zeros((len(I), 3)); p[:, o[0]] = u; p[:, o[1]] = v; p[:, ax] = t; acc[m] += p[m]; cnt += m
    V = (I + acc / cnt[:, None]) * h + lo; Q = []
    for ax in range(3):
        o = [(ax + 1) % 3, (ax + 2) % 3]; s0, s1 = [slice(None)] * 3, [slice(None)] * 3; s0[ax], s1[ax] = slice(0, -1), slice(1, None); E = np.argwhere(S[tuple(s0)] != S[tuple(s1)]); E = E[(E[:, o[0]] > 0) & (E[:, o[1]] > 0) & (E[:, o[0]] < S.shape[o[0]] - 1) & (E[:, o[1]] < S.shape[o[1]] - 1)]; ins = S[tuple(E.T)]; q = []
        for u, v in ((0, 0), (-1, 0), (-1, -1), (0, -1)): e = E.copy(); e[:, o[0]] += u; e[:, o[1]] += v; q.append(idx[tuple(e.T)])
        q = np.stack(q, 1); Q.append(np.where(ins[:, None], q, q[:, ::-1]))
    return V, np.vstack(Q).astype('i4')
def vnormals(V, Q):
    n = np.cross(V[Q[:, 2]] - V[Q[:, 0]], V[Q[:, 3]] - V[Q[:, 1]]); N = np.zeros_like(V)
    for k in range(4): np.add.at(N, Q[:, k], n)
    return unit(N)
def fur(g, V, Q, col, n, ln, wid, lean, rg, mi=0, mask=None, up=.45):
    """Short hairs as thin triangles. lean(P) gives the direction the coat lies. Returns the root vertex of each hair corner (for skinned bodies)."""
    N = vnormals(V, Q); A = np.linalg.norm(np.cross(V[Q[:, 2]] - V[Q[:, 0]], V[Q[:, 3]] - V[Q[:, 1]]), axis=1)
    if mask is not None: A = A * mask[Q].mean(1)
    f = np.searchsorted(np.cumsum(A) / A.sum(), rg.random(n)).clip(0, len(Q) - 1); a, b = rg.random((2, n, 1)); q = Q[f]; P = (V[q[:, 0]] * (1 - a) + V[q[:, 1]] * a) * (1 - b) + (V[q[:, 3]] * (1 - a) + V[q[:, 2]] * a) * b; M = N[q[:, 0]]; d = lean(P); d = unit(d - M * (d * M).sum(1, keepdims=True)); d = unit(d * (1 - up) + M * up + rg.normal(0, .12, (n, 3)))
    s = unit(np.cross(d, M)) * wid * rg.uniform(.6, 1.3, (n, 1)); l = np.asarray(ln(P) if callable(ln) else np.full(n, ln)).reshape(-1, 1) * rg.uniform(.6, 1.25, (n, 1)); P = P - M * .001; H = np.stack([P - s, P + s, P + d * l], 1).reshape(-1, 3); c = col[q[:, 0]] * rg.uniform(.8, 1.2, (n, 1)); g.add(H, None, np.arange(3 * n).reshape(-1, 3), mi, None, .5, np.repeat(np.clip(c, 0, 1), 3, 0), True); return np.repeat(q[:, 0], 3)

class Rig:
    """Joints for a soft body: bones = [(parent, pivot)], bone 0 is the trunk. pose() moves vertices by weights."""
    def __init__(s, bones): s.b = bones
    def mats(s, ang):
        """ang: {bone: 3x3 rotation}. Returns (R, t) per bone."""
        R, t = [], []
        for i, (p, piv) in enumerate(s.b):
            r = ang.get(i, np.eye(3)); piv = np.asarray(piv, float); r0, t0 = (np.eye(3), np.zeros(3)) if p < 0 else (R[p], t[p]); R.append(r0 @ r); t.append(r0 @ (piv - r @ piv) + t0)
        return np.array(R), np.array(t)
    def pose(s, V, B, ang): B = B.astype('f4') if B.dtype != np.float32 else B; R, t = s.mats(ang); M = np.einsum('nb,bij->nij', B, R); return np.einsum('nij,nj->ni', M, V) + B @ t

# ---------------------------------------------------------------- moving things, with true motion blur
class Movers:
    """Objects placed every picture from a function of film time. With motion blur on, the place just before and after is given to Blender too."""
    def __init__(s, W): s.W, s.o, s.v = W, [], []; W.tick.append(s.tick)
    def add(s, ob, fn):
        """fn(t) -> (location, euler) or (location, euler, scale)"""
        ob.rotation_mode = 'XYZ'; s.o.append((ob, fn)); return ob
    def verts(s, ob, fn, blur=True):
        """fn(t) -> vertex positions (n,3) in the object's own space. blur=False where the change of shape is too slow or too far off to smear: a blurred shape is stored three times over."""
        s.v.append((ob, fn, blur)); return ob
    @staticmethod
    def span(fr):
        """Film time one frame before and after, held at the cuts exactly as the camera is."""
        i = (fr.get('cam') or {}).get('shot'); t = fr['t']
        if i is None: return t - 1 / L.FPS, t + 1 / L.FPS
        q = L.SHOTS[i]; f = fr['f']; return max(f - 1, q[1]) / L.FPS, min(f + 1, q[2] - 1) / L.FPS
    def tick(s, fr):
        sc = bpy.context.scene; blur = sc.render.use_motion_blur; f = sc.frame_current; t = fr['t']; a, b = s.span(fr)
        for ob, fn in s.o:
            if blur:
                ob.animation_data_clear()
                for k, u in ((f - 1, a), (f + 1, b), (f, t)):
                    p = fn(u); ob.location, ob.rotation_euler = p[0], p[1]; ob.keyframe_insert('location', frame=k); ob.keyframe_insert('rotation_euler', frame=k)
            p = fn(t); ob.location, ob.rotation_euler = p[0], p[1]
            if len(p) > 2: ob.scale = np.broadcast_to(p[2], 3)
        for ob, fn, smear in s.v:
            V = fn(t); me = ob.data; me.vertices.foreach_set('co', np.ascontiguousarray(V, 'f4').ravel())
            if blur and smear: vel = me.attributes.get('velocity') or me.attributes.new('velocity', 'FLOAT_VECTOR', 'POINT'); vel.data.foreach_set('vector', np.ascontiguousarray((fn(b) - fn(a)) / max(b - a, 1e-4), 'f4').ravel())
            me.update()
def set_pick(ob, pick): me = ob.data; me.attributes['i_pick'].data.foreach_set('value', np.asarray(pick, 'i4')); me.update()

# ---------------------------------------------------------------- materials
def vec(n, v, s=(1, 1, 1), o=None):
    """v * s + o"""
    return n('ShaderNodeVectorMath', {0: v, 1: s, 2: o if o is not None else (0, 0, 0)}, operation='MULTIPLY_ADD').outputs[0]
def noise(n, v, scale=1.0, detail=4.0, rough=.55, dist=0.0): return n('ShaderNodeTexNoise', {'Vector': v, 'Scale': scale, 'Detail': detail, 'Roughness': rough, 'Distortion': dist}).outputs[0]
def rmap(n, x, a, b, c=0.0, d=1.0): return n('ShaderNodeMapRange', {0: x, 1: a, 2: b, 3: c, 4: d}, clamp=True).outputs[0]
def offs(n): rn = n.attr('rn'); return n('ShaderNodeCombineXYZ', {0: n.math('MULTIPLY', rn, 91.0), 1: n.math('MULTIPLY', rn, 57.0), 2: n.math('MULTIPLY', rn, 23.0)}).outputs[0]
def bump(n, h, strength=.4, dist=.002): return n('ShaderNodeBump', {'Height': h, 'Strength': strength, 'Distance': dist}).outputs[0]
def gain(n, c, f):
    """Colour times a number or socket."""
    return n.mix(1.0, c, n('ShaderNodeCombineColor', {0: f, 1: f, 2: f}).outputs[0], 'MULTIPLY')
def fmix(n, f, a, b): return n('ShaderNodeMix', {0: f, 2: a, 3: b}).outputs[0]
def wood(W, name, stops, grey=.35, wet=None, rough=.62, bumps=.5):
    """Weathered timber from the grain coordinates. stops: dark to light hex colours. wet=(z0, z1): soaked and green below z0, dry above z1 (object space)."""
    def b(n):
        p = vec(n, n.attr('wc', out='Vector'), o=offs(n)); rn = n.attr('rn'); g1 = noise(n, vec(n, p, (1.1, 24, 24)), 1, 5, .62, .5); g2 = noise(n, vec(n, p, (4, 170, 170)), 1, 2, .6); blot = noise(n, vec(n, p, (1.6, 5, 5)), 1, 3)
        c = n.ramp(n.math('ADD', n.math('MULTIPLY', g1, .75), n.math('MULTIPLY', g2, .25)), [(.3, stops[0]), (.5, stops[1]), (.7, stops[2])]); nz = n('ShaderNodeSeparateXYZ', {0: n('ShaderNodeNewGeometry').outputs['Normal']}).outputs[2]
        wm = n.math('MULTIPLY', n.math('MULTIPLY', rmap(n, nz, -.3, .9, .25, 1), rmap(n, blot, .35, .7)), grey); c = n.mix(wm, c, n.ramp(g2, [(.3, '6f675c'), (.7, 'a59b8b')])); c = gain(n, c, n.math('MULTIPLY', rmap(n, rn, 0, 1, .66, 1.25), rmap(n, blot, .2, .8, .72, 1.2))); c = n.mix(1.0, c, n.attr('col', out='Color'), 'MULTIPLY'); r = rmap(n, g1, .3, .7, rough - .1, rough + .16); h = n.math('ADD', n.math('MULTIPLY', g1, .7), n.math('MULTIPLY', g2, .5))
        if wet:
            z = n('ShaderNodeSeparateXYZ', {0: n('ShaderNodeTexCoord').outputs['Object']}).outputs[2]; w = rmap(n, n.math('ADD', z, n.math('MULTIPLY', n.math('SUBTRACT', noise(n, vec(n, p, (3, 3, 3)), 1, 4), .5), .22)), wet[0], wet[1], 1, 0); al = n.math('MULTIPLY', rmap(n, z, wet[0] + .06, wet[0] - .03), rmap(n, noise(n, p, 9, 4), .4, .62))
            c = n.mix(n.math('MULTIPLY', w, .9), c, gain(n, c, .27)); c = n.mix(n.math('MULTIPLY', al, .55), c, srgb('3d4325')); r = fmix(n, w, r, .2)
        return n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': r, 'Normal': bump(n, h, bumps, .003)})
    return W.mat(name, b)
def fibre(W, name, stops, fine=140.0, along=5.0, rough=.8, bumps=.7, coat=0.0, trans=0.0):
    """Straw, rope, bamboo: fine strands along x of the piece, tinted by the piece colour."""
    def b(n):
        p = vec(n, n.attr('wc', out='Vector'), o=offs(n)); g1 = noise(n, vec(n, p, (along, fine, fine)), 1, 3, .6); g2 = noise(n, vec(n, p, (2, 7, 7)), 1, 3); c = n.ramp(n.math('ADD', n.math('MULTIPLY', g1, .7), n.math('MULTIPLY', g2, .3)), [(.3, stops[0]), (.5, stops[1]), (.7, stops[2])]); c = n.mix(1.0, c, n.attr('col', out='Color'), 'MULTIPLY'); c = gain(n, c, rmap(n, n.attr('rn'), 0, 1, .78, 1.18))
        sh = n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': rough, 'Coat Weight': coat, 'Coat Roughness': .25, 'Normal': bump(n, g1, bumps, .003)}); return sh if not trans else n('ShaderNodeMixShader', {0: trans, 1: sh, 2: n('ShaderNodeBsdfTranslucent', {0: c})})
    return W.mat(name, b)
def painted(W, name, rough=.7, trans=0.0, vary=.12, scale=60.0, bumps=.25, sheen=0.0, coat=0.0, spec=.5, metal=0.0):
    """Colour from the mesh, with a little mottling. trans: light shining through (feathers, cloth, paper)."""
    def b(n):
        c = n.attr('col', out='Color'); p = vec(n, n.attr('wc', out='Vector'), o=offs(n)); g = noise(n, p, scale, 4, .6); c = gain(n, c, rmap(n, g, .25, .75, 1 - vary, 1 + vary)); sh = n('ShaderNodeBsdfPrincipled', {'Base Color': c, 'Roughness': rough, 'Sheen Weight': sheen, 'Sheen Roughness': .4, 'Coat Weight': coat, 'Coat Roughness': .08, 'Specular IOR Level': spec, 'Metallic': metal, 'Normal': bump(n, g, bumps, .002)})
        return sh if not trans else n('ShaderNodeMixShader', {0: trans, 1: sh, 2: n('ShaderNodeBsdfTranslucent', {0: c})})
    return W.mat(name, b)
def lantern_mat(W, name, col, core, power=1.5):
    """Paper lit by a candle inside: brightest where you look straight into it."""
    def b(n):
        f = n('ShaderNodeLayerWeight', {0: .45}).outputs['Facing']; p = vec(n, n.attr('wc', out='Vector'), o=offs(n)); q = noise(n, p, 30, 3); k = n.math('MULTIPLY', n.math('POWER', n.math('SUBTRACT', 1.0, f), 1.3), rmap(n, q, .3, .7, .8, 1.15)); c = n.mix(1.0, n.mix(k, srgb(col), srgb(core)), n.attr('col', out='Color'), 'MULTIPLY')
        return n('ShaderNodeAddShader', {0: n('ShaderNodeBsdfPrincipled', {'Base Color': n.mix(1.0, srgb(col), n.attr('col', out='Color'), 'MULTIPLY'), 'Roughness': .6}), 1: n('ShaderNodeEmission', {0: c, 1: n.math('MULTIPLY', n.math('ADD', .25, k), power)})})
    return W.mat(name, b)
