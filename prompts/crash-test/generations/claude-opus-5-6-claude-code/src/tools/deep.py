"""How deep do the pieces of glass, wood and ice sit in each other and in solid parts, and what of it does the film camera see? Exact, on the real meshes (no balls).
  cd /work/crash && WHO=crash-now tools/gate gpu py/bin/python tools/deep.py --t0 8 --t1 40 --step .5 --tag new [--frac frac_old --src tmp/deep_src] [--at 12.5,17,24] [--pics out/look/film:30]
Writes logs/deep_<tag>.json (everything), notes/deep_<tag>.txt (table), out/look/deep_<tag>.jpg (the 9 worst moments with circles: red = nothing in front of it, yellow = seen through glass or ice; the crops below show four places, the two deepest and the two longest on the screen, in the picture and in a clay drawing of the measured geometry, first piece orange, the other one blue).
How: every real edge of every piece is cut with the triangles of every other piece whose box it touches; the parts of the edge inside (winding number of that piece) are measured every 6 mm, at their middle and at the corners: depth = way to the nearest surface of the other piece.
A thin sheet that is pierced can never be deeper than half its thickness, so there is a second number, through = how far the edge sticks out on the shorter side after going in at one face and out at the opposite one.
What the undamaged car already has (parts built into each other) is taken off. Not counted: pairs that both still sit on the car, pieces of one part of the dummy, the eaten strips.
Steel is a thin skin: depth = how far the edge reaches past it, on the shorter side. Cut faces that move.py still folds away are put back for the depth, but not for what the camera sees."""
import sys, os, json, time, argparse, multiprocessing as mp
for k in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ[k] = '1'
import numpy as np
ROOT = '/work/crash'; ZN = ('glass', 'wood', 'ice'); CREW = dict(glass=5, wood=7, ice=2); OUT = ('butter', 'rubber', 'steel', 'wall', 'floor'); W, H = 2560, 1440; STEPS = (1, 2, 5, 10)
ap = argparse.ArgumentParser(); A = ap.add_argument
A('--t0', type=float, default=8); A('--t1', type=float, default=40); A('--step', type=float, default=.5); A('--at', default=''); A('--frac', default='frac'); A('--src', default='src', help='folder with the clock.py and cam.py that belong to this move.py'); A('--tag', default='x'); A('--pics', default='out/lead/v3film:30'); A('--check', type=int, default=0, help='test so many overlaps and near misses of every moment again on the processor, in another way')
a = ap.parse_args(); TS = [float(k) for k in a.at.split(',')] if a.at else [round(float(k), 4) for k in np.arange(a.t0, a.t1 + 1e-6, a.step)]
sys.path[:0] = [os.path.join(ROOT, a.src), os.path.join(ROOT, a.frac), f'{ROOT}/src']; os.chdir(ROOT); TMP = f'/dev/shm/deep_{os.getpid()}'
import clock as ck, cam
say = lambda *k: print(*k, flush=True)

# ---- the pieces, prepared by a crew of processes while the card works
def topo(z):
    """same points of one piece joined (w); real edges only: no diagonals of flat faces"""
    f, V, T = z.frag.astype(np.int64), z.V, z.T.astype(np.int64); n = len(V); q = np.round(V * 1e5).astype(np.int64) + (1 << 20); h = (q[:, 0] * 0x9E3779B1 + q[:, 1]) * 0x85EBCA77 + q[:, 2]; h = h * 0x27D4EB2F + f; w = np.unique(h, return_inverse=True)[1].ravel()
    rep = np.empty(w.max() + 1, np.int64); rep[w] = np.arange(n); o = V[T].astype(float); N = np.cross(o[:, 1] - o[:, 0], o[:, 2] - o[:, 0]); l = np.linalg.norm(N, axis=1); N /= np.maximum(l, 1e-14)[:, None]
    e = np.sort(w[np.concatenate([T[:, :2], T[:, 1:], T[:, [2, 0]]])], 1); t = np.tile(np.arange(len(T)), 3); ok = (e[:, 0] != e[:, 1]) & (l[t] > 1e-13); e, t = e[ok], t[ok]; k = e[:, 0] * (len(rep) + 1) + e[:, 1]; i = np.argsort(k, kind='stable'); k, e, t = k[i], e[i], t[i]
    s = np.r_[0, np.nonzero(np.diff(k))[0] + 1]; c = np.diff(np.r_[s, len(k)]); flat = (c == 2) & ((N[t[s]] * N[t[np.minimum(s + 1, len(t) - 1)]]).sum(1) > np.cos(np.radians(3))); return w, rep[e[s[~flat]]].astype(np.int32), l > 1e-13
def unfold(z, w, real, P, t):
    """puts the cut faces back that at() has folded into the middle of the piece. Returns the points that change, their places, and pieces that cannot be put back"""
    p = P[z.T]; m = real & (p[:, 0] == p[:, 1]).all(1) & (p[:, 0] == p[:, 2]).all(1); fo = np.zeros(len(P), bool); fo[z.T[m]] = True; i = np.nonzero(fo)[0]
    if not len(i): return i, P[i], np.zeros(0, int)
    rep = np.full(w.max() + 1, -1, np.int64); g = np.nonzero(~fo)[0]; rep[w[g]] = g; r = rep[w[i]]; X = P[np.maximum(r, 0)].copy(); bad = r < 0; lost = np.zeros(0, int)
    if bad.any():                                                                   # no twin on the skin: the turn of the whole piece from its other points
        f = z.frag; hit = np.zeros(z.n, bool); hit[f[i[bad]]] = True; j = g[hit[f[g]]]; k = f[j]; c = np.maximum(np.bincount(k, minlength=z.n), 1)[:, None]; mean = lambda Y: np.stack([np.bincount(k, Y[:, q], z.n) for q in range(3)], 1) / c
        v, p = z.V[j].astype(float), P[j].astype(float); cv, cp = mean(v), mean(p); v -= cv[k]; p -= cp[k]; M = np.stack([np.bincount(k, v[:, x] * p[:, y], z.n) for x in range(3) for y in range(3)], 1).reshape(-1, 3, 3); u = np.nonzero(hit)[0]; U, S, Vt = np.linalg.svd(M[u]); s = np.ones((len(u), 3)); s[:, 2] = np.sign(np.linalg.det(U) * np.linalg.det(Vt)); R = np.tile(np.eye(3), (z.n, 1, 1)); R[u] = np.einsum('nji,nj,nkj->nik', Vt, s, U)
        weak = np.zeros(z.n, bool); weak[u] = S[:, 1] < 1e-12; home = weak & (t < z.tr); R[weak] = np.eye(3); cv[home] = 0; cp[home] = [float(ck.D(t)), 0, 0]; q = i[bad]; X[bad] = np.einsum('nij,nj->ni', R[f[q]], z.V[q] - cv[f[q]]) + cp[f[q]]; lost = np.nonzero(weak & ~home)[0]
    return i, X.astype(np.float32), lost
def zone_boss(n, room):
    import move; z = move.Zone(n); w, E, real = topo(z); part = np.full(z.n, -1, np.int32)
    if z.dummy.any():
        part[z.dummy] = z.obj[z.dummy]
        for j, g in enumerate(getattr(z, 'dg', [])): part[z.di[g[0]]] = 1000 + j
        for j, (_, ks, _) in enumerate(getattr(z, 'parts', [])): part[z.di[ks]] = 1000 + j
    np.savez(f'{TMP}/{n}_.npz', V=z.V.astype(np.float32), T=z.T.astype(np.int32), frag=z.frag.astype(np.int32), E=E, tr=z.tr, dummy=z.dummy, eaten=z.eaten, part=part, obj=z.obj, names=np.array([o['name'] for o in z.J['objects']])); os.rename(f'{TMP}/{n}_.npz', f'{TMP}/{n}.npz')
    def work(j):
        for i in range(j, len(TS), CREW[n]):
            while i > room.value + 7: time.sleep(.05)
            u = float(ck.W(TS[i])); P = z.at(u)[0]; k, X, lost = unfold(z, w, real, P, u); np.savez(f'{TMP}/{n}{i}_.npz', P=P, k=k.astype(np.int32), X=X, lost=lost); os.rename(f'{TMP}/{n}{i}_.npz', f'{TMP}/{n}{i}.npz')
    c = [mp.get_context('fork').Process(target=work, args=(j,)) for j in range(min(CREW[n], len(TS)))]; [p.start() for p in c]; [p.join() for p in c]; sys.exit(max(abs(p.exitcode) for p in c))
def fetch(name, boss):
    p = f'{TMP}/{name}.npz'
    while not os.path.exists(p):
        if any(b.exitcode for b in boss): raise SystemExit('a helper process died, see above')
        time.sleep(.02)
    d = dict(np.load(p)); os.remove(p); return d
def soft(n):
    c = os.path.realpath(f'{ROOT}/cache/{n}'); d = np.load(f'{c}/mesh.npz', allow_pickle=True); T, P = np.load(f'{c}/t.npy'), np.load(f'{c}/pos.npy', mmap_mode='r'); rest = d['rest'].astype(np.float32)
    def at(t):
        if t < T[0]: return rest + np.float32([float(ck.D(t)), 0, 0])
        i = int(np.clip(np.searchsorted(T, t, side='right') - 1, 0, len(T) - 2)); k = np.float32(np.clip((t - T[i]) / max(T[i + 1] - T[i], 1e-6), 0, 1)); return np.asarray(P[i], np.float32) * (1 - k) + np.asarray(P[i + 1], np.float32) * k
    return rest, d['tris'].astype(np.int32), at

def main():
    os.makedirs(TMP); room = mp.Value('i', 0); boss = [mp.Process(target=zone_boss, args=(n, room)) for n in ZN]; [b.start() for b in boss]          # before the card is touched
    try: run(room, boss)
    finally:
        import shutil; [b.terminate() for b in boss if b.is_alive()]; os.system(f'pkill -P {",".join(str(b.pid) for b in boss)} 2>/dev/null'); shutil.rmtree(TMP, ignore_errors=True)

def run(room, boss):
    import warp as wp; wp.config.quiet = True; wp.config.enable_backward = False; wp.init(); dev = 'cuda:0'; v3, F = wp.vec3, wp.float32; SV = wp.types.vector(length=12, dtype=wp.float32)
    @wp.struct
    class Rec: n: wp.array(dtype=int); i: wp.array(dtype=wp.vec2i); f: wp.array(dtype=wp.vec4); th: wp.array(dtype=float)
    @wp.struct
    class Pc: Q: wp.array(dtype=wp.vec3); T: wp.array(dtype=wp.vec3i); ts: wp.array(dtype=int); lo: wp.array(dtype=wp.vec3); hi: wp.array(dtype=wp.vec3)
    @wp.func
    def put(r: Rec, e: int, b: int, s0: float, s1: float, d: float, sd: float, th: float):
        k = wp.atomic_add(r.n, 0, 1)
        if k < r.i.shape[0]: r.i[k] = wp.vec2i(e, b); r.f[k] = wp.vec4(s0, s1, d, sd); r.th[k] = th
    @wp.func
    def tri_dist2(p: wp.vec3, a: wp.vec3, b: wp.vec3, c: wp.vec3):
        ab = b - a; ac = c - a; ap = p - a; d1 = wp.dot(ab, ap); d2 = wp.dot(ac, ap)
        if d1 <= 0.0 and d2 <= 0.0: return wp.dot(ap, ap)
        bp = p - b; d3 = wp.dot(ab, bp); d4 = wp.dot(ac, bp)
        if d3 >= 0.0 and d4 <= d3: return wp.dot(bp, bp)
        vc = d1 * d4 - d3 * d2
        if vc <= 0.0 and d1 >= 0.0 and d3 <= 0.0: return wp.length_sq(ap - ab * (d1 / wp.max(d1 - d3, 1e-20)))
        cp = p - c; d5 = wp.dot(ab, cp); d6 = wp.dot(ac, cp)
        if d6 >= 0.0 and d5 <= d6: return wp.dot(cp, cp)
        vb = d5 * d2 - d1 * d6
        if vb <= 0.0 and d2 >= 0.0 and d6 <= 0.0: return wp.length_sq(ap - ac * (d2 / wp.max(d2 - d6, 1e-20)))
        va = d3 * d6 - d5 * d4
        if va <= 0.0 and (d4 - d3) >= 0.0 and (d5 - d6) >= 0.0: return wp.length_sq(bp - (c - b) * ((d4 - d3) / wp.max((d4 - d3) + (d5 - d6), 1e-20)))
        n = wp.cross(ab, ac); h = wp.dot(n, ap); return h * h / wp.max(wp.dot(n, n), 1e-30)
    @wp.func
    def wind(m: Pc, b: int, p: wp.vec3):
        w = float(0.0)
        for k in range(m.ts[b], m.ts[b + 1]):
            t = m.T[k]; x = m.Q[t[0]] - p; y = m.Q[t[1]] - p; z = m.Q[t[2]] - p; lx = wp.length(x); ly = wp.length(y); lz = wp.length(z)
            w += wp.atan2(wp.dot(x, wp.cross(y, z)), lx * ly * lz + wp.dot(x, y) * lz + wp.dot(y, z) * lx + wp.dot(z, x) * ly)
        return wp.abs(w) / 6.2831853
    @wp.func
    def dist(m: Pc, b: int, p: wp.vec3):
        d = float(1e9)
        for k in range(m.ts[b], m.ts[b + 1]): t = m.T[k]; d = wp.min(d, tri_dist2(p, m.Q[t[0]], m.Q[t[1]], m.Q[t[2]]))
        return wp.sqrt(d)
    @wp.func
    def within(p: wp.vec3, lo: wp.vec3, hi: wp.vec3): return p[0] >= lo[0] and p[1] >= lo[1] and p[2] >= lo[2] and p[0] <= hi[0] and p[1] <= hi[1] and p[2] <= hi[2]
    @wp.kernel(module='unique')
    def pairs(E: wp.array(dtype=wp.vec2i), eo: wp.array(dtype=int), m: Pc, bvh: wp.uint64, att: wp.array(dtype=int), part: wp.array(dtype=int), skip: wp.array(dtype=int), r: Rec):
        e = wp.tid(); a = eo[e]
        if skip[a] == 1: return
        p = m.Q[E[e][0]]; d = m.Q[E[e][1]] - p; L = wp.length(d)
        if L < 1e-5: return
        q = wp.bvh_query_aabb(bvh, wp.min(p, p + d), wp.max(p, p + d)); b = int(0)
        while wp.bvh_query_next(q, b):
            if b == a or skip[b] == 1 or (att[a] == 1 and att[b] == 1) or (part[a] >= 0 and part[a] == part[b]): continue
            lo = m.lo[b]; hi = m.hi[b]; u0 = float(0.0); u1 = float(1.0)                     # the part of the edge in the other piece's box
            for i in range(3):
                if wp.abs(d[i]) < 1e-9:
                    if p[i] < lo[i] or p[i] > hi[i]: u1 = -1.0
                else: x0 = (lo[i] - p[i]) / d[i]; x1 = (hi[i] - p[i]) / d[i]; u0 = wp.max(u0, wp.min(x0, x1)); u1 = wp.min(u1, wp.max(x0, x1))
            if u1 < u0: continue
            s = SV(); g = SV(); n = int(0); N0 = wp.vec3(); N1 = wp.vec3()
            for k in range(m.ts[b], m.ts[b + 1]):
                t = m.T[k]; v0 = m.Q[t[0]] - p; e1 = m.Q[t[1]] - p - v0; e2 = m.Q[t[2]] - p - v0; h = wp.cross(d, e2); det = wp.dot(e1, h)
                if wp.abs(det) < 1e-20: continue
                f = 1.0 / det; u = -f * wp.dot(v0, h)
                if u < 0.0 or u > 1.0: continue
                c = wp.cross(-v0, e1); v = f * wp.dot(d, c)
                if v < 0.0 or u + v > 1.0: continue
                x = f * wp.dot(e2, c)
                if x <= 0.0 or x >= 1.0 or n >= 12: continue
                j = int(n)
                while j > 0 and s[j - 1] > x: s[j] = s[j - 1]; g[j] = g[j - 1]; j = j - 1
                s[j] = x; g[j] = float(k - m.ts[b]); n = n + 1
            if n == 0 and not (within(p, lo, hi) and within(p + d, lo, hi)): continue
            for i in range(n + 1):
                s0 = 0.0; s1 = 1.0
                if i > 0: s0 = s[i - 1]
                if i < n: s1 = s[i]
                l = (s1 - s0) * L
                if l < 5e-5 or not within(p + d * (.5 * (s0 + s1)), lo, hi): continue
                if wind(m, b, p + d * (.5 * (s0 + s1))) < .5: continue
                nc = wp.min(int(l / .006) + 1, 40); nc = nc + 1 - nc % 2; best = float(0.0); at = float(0.0)
                for j in range(-1, nc + 1):
                    sx = s0 + (s1 - s0) * wp.clamp((float(j) + .5) / float(nc), 0.0, 1.0)
                    if (j == -1 and i > 0) or (j == nc and i < n): continue
                    dy = dist(m, b, p + d * sx)
                    if dy > best: best = dy; at = sx
                th = 0.0
                if i > 0 and i < n:
                    t = m.T[m.ts[b] + int(g[i - 1])]; N0 = wp.normalize(wp.cross(m.Q[t[1]] - m.Q[t[0]], m.Q[t[2]] - m.Q[t[0]])); t = m.T[m.ts[b] + int(g[i])]; N1 = wp.normalize(wp.cross(m.Q[t[1]] - m.Q[t[0]], m.Q[t[2]] - m.Q[t[0]]))
                    if wp.dot(N0, N1) < -.7: th = wp.min(s0, 1.0 - s1) * L
                if best > 2e-4: put(r, e, b, s0, s1, best, at, th)
    @wp.func
    def turns(mesh: wp.uint64, p: wp.vec3, w: wp.vec3):
        """1 when p is inside: faces left minus faces entered on the way out (the winding number, also right where parts of the solid overlap)"""
        s = float(0.0); c = int(0); n = int(0)
        while n < 200:
            n = n + 1; h = wp.mesh_query_ray(mesh, p + w * s, w, 10.0)
            if not h.result: break
            s = s + h.t + 1e-6; c = c + wp.where(wp.dot(h.normal, w) > 0.0, 1, -1)
        return wp.where(c > 0, 1, 0)
    @wp.kernel(module='unique')
    def in_soft(E: wp.array(dtype=wp.vec2i), eo: wp.array(dtype=int), Q: wp.array(dtype=wp.vec3), mesh: wp.uint64, lo: wp.vec3, hi: wp.vec3, code: int, together: int, att: wp.array(dtype=int), skip: wp.array(dtype=int), r: Rec):
        e = wp.tid(); a = eo[e]; p = Q[E[e][0]]; d = Q[E[e][1]] - p; L = wp.length(d)
        if skip[a] == 1 or (together == 1 and att[a] == 1) or L < 1e-5: return
        x = wp.min(p, p + d); y = wp.max(p, p + d)
        if x[0] > hi[0] or x[1] > hi[1] or x[2] > hi[2] or y[0] < lo[0] or y[1] < lo[1] or y[2] < lo[2]: return
        s = float(0.0); w = d / L; go = int(1); n = int(0)
        while go == 1 and n < 40:
            n = n + 1; o = s
            if n > 1: o = s + 2e-6 / L
            h = wp.mesh_query_ray(mesh, p + d * o, w, (1.0 - o) * L); s1 = 1.0
            if h.result: s1 = o + h.t / L
            else: go = 0
            l = (s1 - s) * L
            if l > 5e-5: put(r, e, code, s, s1, 0.0, 0.0, 0.0)                                # whether this part is inside comes next
            s = s1
    @wp.kernel(module='unique')
    def soft_depth(E: wp.array(dtype=wp.vec2i), Q: wp.array(dtype=wp.vec3), mesh: wp.uint64, r: Rec, first: int):
        k = first + wp.tid(); e = r.i[k][0]; p = Q[E[e][0]]; d = Q[E[e][1]] - p; s = r.f[k][0]; s1 = r.f[k][1]; vote = int(0); v = wp.vec3(.3612, .4797, .7997); two = int(2)
        for j in range(two + 1): vote = vote + turns(mesh, p + d * (.5 * (s + s1)), v); v = wp.vec3(-v[1], v[2], -v[0])
        if vote < 2: return
        c = wp.min(int((s1 - s) * wp.length(d) / .006) + 1, 40); c = c + 1 - c % 2; best = float(0.0); at = float(0.0)
        for j in range(-1, c + 1):
            u = s + (s1 - s) * wp.clamp((float(j) + .5) / float(c), 0.0, 1.0); h = wp.mesh_query_point_no_sign(mesh, p + d * u, 1.0)
            if h.result:
                f = wp.length(wp.mesh_eval_position(mesh, h.face, h.u, h.v) - p - d * u)
                if f > best: best = f; at = u
        r.f[k] = wp.vec4(s, s1, best, at)
    @wp.kernel(module='unique')
    def in_steel(E: wp.array(dtype=wp.vec2i), eo: wp.array(dtype=int), Q: wp.array(dtype=wp.vec3), mesh: wp.uint64, code: int, skip: wp.array(dtype=int), r: Rec):
        e = wp.tid(); a = eo[e]; p = Q[E[e][0]]; d = Q[E[e][1]] - p; L = wp.length(d)
        if skip[a] == 1 or L < 1e-5: return
        s = float(0.0); w = d / L; n = int(0)
        while n < 24:
            n = n + 1; h = wp.mesh_query_ray(mesh, p + d * s, w, (1.0 - s) * L)
            if not h.result: break
            x = s + h.t / L; c = wp.abs(wp.dot(h.normal, d)); k = wp.min(x, 1.0 - x) * c
            if k > 5e-5:
                if x < .5: put(r, e, code, 0.0, x, k, x, 0.0)
                else: put(r, e, code, x, 1.0, k, x, 0.0)
            s = x + 2e-6 / L
    @wp.kernel(module='unique')
    def in_plane(E: wp.array(dtype=wp.vec2i), eo: wp.array(dtype=int), Q: wp.array(dtype=wp.vec3), ax: int, code: int, skip: wp.array(dtype=int), r: Rec):
        e = wp.tid(); p = Q[E[e][0]][ax]; q = Q[E[e][1]][ax]; m = wp.min(p, q)
        if m > -5e-5 or skip[eo[e]] == 1: return
        s0 = 0.0; s1 = 1.0; sd = 0.0
        if p > 0.0: s0 = p / (p - q)
        if q > 0.0: s1 = p / (p - q)
        if q < p: sd = 1.0
        put(r, e, code, s0, s1, -m, sd, 0.0)
    @wp.kernel(module='unique')
    def keys(eo: wp.array(dtype=int), r: Rec, n: int, k: wp.array(dtype=wp.int64), o: wp.array(dtype=int)):
        i = wp.tid(); a = eo[r.i[i][0]]; b = r.i[i][1]; o[i] = i; k[i] = wp.int64(wp.min(a, b)) * wp.int64(n + 8) + wp.int64(wp.max(a, b))
        if r.f[i][2] <= 2e-4: k[i] = wp.int64(1) << wp.int64(60)
    @wp.kernel(module='unique')
    def gather(o: wp.array(dtype=int), r: Rec, i: wp.array(dtype=wp.vec2i), f: wp.array(dtype=wp.vec4), th: wp.array(dtype=float)): k = wp.tid(); i[k] = r.i[o[k]]; f[k] = r.f[o[k]]; th[k] = r.th[o[k]]
    @wp.func
    def ray(o: wp.vec3, x: wp.vec3, mesh: wp.uint64, clear: wp.array(dtype=int)):
        """2 nothing in between, 1 only glass or ice, 0 hidden. The last .3 mm before the point do not count"""
        d = x - o; L = wp.length(d); w = d / L; s = float(0.0); v = int(2); n = int(0)
        while n < 200:
            n = n + 1; h = wp.mesh_query_ray(mesh, o + w * s, w, L - 3e-4 - s)
            if not h.result: break
            v = 1
            if clear[h.face] == 0 or n == 200: v = 0; break
            s = s + h.t + 2e-6
            if s >= L - 3.1e-4: break
        return v
    @wp.kernel(module='unique')
    def see(pick: wp.array(dtype=int), I: wp.array(dtype=wp.vec2i), f: wp.array(dtype=wp.vec4), E: wp.array(dtype=wp.vec2i), Q: wp.array(dtype=wp.vec3), o: wp.vec3, fw: wp.vec3, rt: wp.vec3, up: wp.vec3, foc: float, size: wp.vec2, mesh: wp.uint64, clear: wp.array(dtype=int), out: wp.array(dtype=wp.vec2i), px: wp.array(dtype=wp.vec4), X: wp.array2d(dtype=wp.vec3), Lp: wp.array(dtype=float)):
        """both ends of every edge part: seen or not, pixel, place, length on the screen. An end that is a corner of the piece is no crossing; behind the wall and under the floor nothing is seen"""
        i = wp.tid(); k = pick[i]; p = Q[E[I[k][0]][0]]; d = Q[E[I[k][0]][1]] - p; vis = wp.vec2i(0, 0); q = wp.vec4(); front = int(0)
        for j in range(2):
            s = f[k][j]; x = p + d * s; X[i, j] = x; e = x - o; z = wp.dot(e, fw)
            if z < .02: continue
            front = front + 1; u = .5 * size[0] + wp.dot(e, rt) * foc / z; v = .5 * size[1] - wp.dot(e, up) * foc / z; q[2 * j] = u; q[2 * j + 1] = v
            if s > 0.0 and s < 1.0 and x[0] > -3e-4 and x[2] > -3e-4 and u >= 0.0 and v >= 0.0 and u < size[0] and v < size[1]: vis[j] = ray(o, x, mesh, clear)
        out[i] = vis; px[i] = q
        if front == 2: Lp[i] = wp.min(wp.length(wp.vec2(q[0] - q[2], q[1] - q[3])), size[0])
    @wp.kernel(module='unique')
    def clay(o: wp.vec3, fw: wp.vec3, rt: wp.vec3, up: wp.vec3, k: float, mesh: wp.uint64, col: wp.array(dtype=wp.vec3), out: wp.array2d(dtype=wp.vec3)):
        i, j = wp.tid(); d = wp.normalize(fw + rt * ((float(j) + .5 - .5 * float(out.shape[1])) * k) - up * ((float(i) + .5 - .5 * float(out.shape[0])) * k)); far = float(50.0)
        if d[0] < 0.0: far = wp.min(far, -o[0] / d[0])
        if d[2] < 0.0: far = wp.min(far, -o[2] / d[2])
        h = wp.mesh_query_ray(mesh, o, d, far + 1e-4); c = wp.vec3(70.0, 66.0, 62.0)
        if h.result: c = col[h.face] * (.35 + .5 * wp.abs(wp.dot(h.normal, d)) + .15 * wp.abs(h.normal[2]))
        out[i, j] = c
    from concurrent.futures import ThreadPoolExecutor
    def ready(k): t = time.time(); k.module.load(wp.get_device(dev)); say(f'  {k.key} translated in {time.time() - t:.0f} s')
    with ThreadPoolExecutor(9) as ex: list(ex.map(ready, (pairs, in_soft, soft_depth, in_steel, in_plane, keys, gather, see, clay)))                    # the first time takes a while, then it is kept
    if os.environ.get('ONLY'): return
    # ---- everything in one numbering
    t00 = time.time(); Z = [fetch(n, boss) for n in ZN]; nv = np.cumsum([0] + [len(z['V']) for z in Z]); np_ = np.cumsum([0] + [len(z['tr']) for z in Z]); cat = lambda k, off=None: np.concatenate([z[k] + (off[i] if off is not None else 0) for i, z in enumerate(Z)])
    V, T, frag, E = cat('V'), cat('T', nv).astype(np.int32), cat('frag', np_).astype(np.int32), cat('E', nv).astype(np.int32); N = len(frag) and int(np_[-1]); tr, dummy, eaten, part = cat('tr'), cat('dummy'), cat('eaten'), cat('part'); zone = np.repeat(np.arange(3), np.diff(np_)); name = np.concatenate([z['names'][z['obj']] for z in Z]); ft = frag[T[:, 0]]; assert (np.diff(ft) >= 0).all(), 'triangles must be sorted by piece'
    S = {n: soft(n) for n in OUT[:3]}; arr = lambda x, d: wp.array(x, dtype=d, device=dev); eo_ = frag[E[:, 0]]; Ew, eo, Tw, ts, partw = arr(E, wp.vec2i), arr(eo_, int), arr(T, wp.vec3i), arr(np.searchsorted(ft, np.arange(N + 1)).astype(np.int32), int), arr(part.astype(np.int32), int)
    CAP = 14_000_000; rec = Rec(); rec.n = wp.zeros(1, dtype=int, device=dev); rec.i = wp.zeros(CAP, dtype=wp.vec2i, device=dev); rec.f = wp.zeros(CAP, dtype=wp.vec4, device=dev); rec.th = wp.zeros(CAP, dtype=float, device=dev); kw, ow = wp.zeros(2 * CAP, dtype=wp.int64, device=dev), wp.zeros(2 * CAP, dtype=int, device=dev)
    base = np.cumsum([len(V)] + [len(S[n][0]) for n in OUT[:3]]); allT = np.concatenate([T] + [S[n][1] + base[i] for i, n in enumerate(OUT[:3])]); allTw = arr(allT.ravel(), int); clear = arr(np.concatenate([np.isin(zone[ft], (0, 2)), np.zeros(len(allT) - len(T), bool)]).astype(np.int32), int)
    mesh = {n: wp.Mesh(points=arr(S[n][0], v3), indices=arr(S[n][1].ravel(), int)) for n in OUT[:3]}; view = None; split = np.r_[0, np.searchsorted(ft, np.arange(N + 1))][1:-1]; vsort = bool((np.diff(frag) >= 0).all()); vs = np.searchsorted(frag, np.arange(N)); assert vsort
    say(f'{N} pieces, {len(T)} triangles, {len(E)} real edges; ready after {time.time() - t00:.0f} s')
    def cut(Q, G, att, skip, t):
        """all edge parts inside something: edge, other body (N and up = butter, rubber, steel, wall, floor), from, to, depth, deepest place, through"""
        lo, hi = np.minimum.reduceat(Q, vs), np.maximum.reduceat(Q, vs); m = Pc(); m.Q, m.T, m.ts, m.lo, m.hi = arr(Q, v3), Tw, ts, arr(lo, v3), arr(hi, v3); bvh = wp.Bvh(m.lo, m.hi, constructor='lbvh'); rec.n.zero_(); at, sk = arr(att.astype(np.int32), int), arr(skip.astype(np.int32), int)
        L = lambda k, i: wp.launch(k, len(E), i, device=dev); L(pairs, [Ew, eo, m, bvh.id, at, partw, sk, rec])
        for i, n in enumerate(OUT[:2]):
            k0 = min(int(rec.n.numpy()[0]), CAP); L(in_soft, [Ew, eo, m.Q, mesh[n].id, v3(*map(float, G[n].min(0))), v3(*map(float, G[n].max(0))), N + i, int(t is not None and t < ck.ZONE[n][3]), at, sk, rec]); k1 = min(int(rec.n.numpy()[0]), CAP)
            if k1 > k0: wp.launch(soft_depth, k1 - k0, [Ew, m.Q, mesh[n].id, rec, k0], device=dev)
        L(in_steel, [Ew, eo, m.Q, mesh['steel'].id, N + 2, sk, rec])
        if t is not None: L(in_plane, [Ew, eo, m.Q, 0, N + 3, sk, rec]); L(in_plane, [Ew, eo, m.Q, 2, N + 4, sk, rec])
        n = int(rec.n.numpy()[0]); full = n > CAP; n = min(n, CAP)
        if n: wp.launch(keys, n, [eo, rec, N, kw, ow], device=dev); wp.utils.radix_sort_pairs(kw, ow, n)
        k = kw[:n].numpy() if n else np.zeros(0, np.int64); n = int(np.searchsorted(k, 1 << 60)); k = k[:n]; r = [wp.zeros(max(n, 1), dtype=q, device=dev) for q in (wp.vec2i, wp.vec4, float)]
        if n: wp.launch(gather, n, [ow, rec, *r], device=dev)
        return k, r, m.Q
    def best(k, r):
        """per pair: key, depth, through, and the pair number of every edge part"""
        n = len(k)
        if not n: return k, np.zeros(0), np.zeros(0), k
        d, th = r[1].numpy()[:n, 2], r[2].numpy()[:n]; s = np.r_[0, np.nonzero(np.diff(k))[0] + 1]; return k[s], np.maximum.reduceat(d, s).astype(float), np.maximum.reduceat(th * (d > 3e-4), s).astype(float), np.repeat(np.arange(len(s)), np.diff(np.r_[s, n]))
    body = np.concatenate([ft] + [np.full(len(S[n][1]), N + i) for i, n in enumerate(OUT[:3])]); key_of = lambda s: N + min(OUT.index(s['zone']), 3) if 'piece' not in s else int(np_[ZN.index(s['zone'])]) + s['piece']
    def check(Q, I, f, r, t):
        """the same in double precision without the card: rays instead of angles, a cloud of points on the surface instead of the exact distance; and corners in boxes of other pieces that the card has not reported"""
        g = np.random.default_rng(1); tri = lambda b: Q[T[np.searchsorted(ft, b):np.searchsorted(ft, b + 1)]].astype(float)
        def inside(p, X, w=np.array([.271, .653, .707])):
            e1, e2 = X[:, 1] - X[:, 0], X[:, 2] - X[:, 0]; h = np.cross(w, e2); det = (e1 * h).sum(1); det = np.where(abs(det) < 1e-18, np.inf, det); s = p - X[:, 0]; u = (s * h).sum(1) / det; q = np.cross(s, e1); v = q @ w / det; z = (e2 * q).sum(1) / det; return int(((u > 0) & (v > 0) & (u + v < 1) & (z > 0)).sum() % 2)
        def far(p, X): k = np.array([(i / 24, j / 24) for i in range(25) for j in range(25 - i)]); c = X[:, None, 0] + k[None, :, :1] * (X[:, 1] - X[:, 0])[:, None] + k[None, :, 1:] * (X[:, 2] - X[:, 0])[:, None]; return float(np.sqrt(((c - p) ** 2).sum(-1).min()))
        k = np.nonzero((I[:, 1] < N) & (f[:, 2] > .001))[0]; k = g.choice(k, min(a.check, len(k)), replace=False); err, out = [], 0
        for j in k: p, q = Q[E[I[j, 0]]].astype(float); X = tri(I[j, 1]); x = p + (q - p) * f[j, 3]; out += 1 - inside(x, X); err.append(far(x, X) - f[j, 2])
        rk = np.unique(np.minimum(eo_[I[:, 0]].astype(np.int64), I[:, 1]) * (N + 8) + np.maximum(eo_[I[:, 0]], I[:, 1])); lo, hi = np.minimum.reduceat(Q, vs), np.maximum.reduceat(Q, vs); seen = miss = 0; u = float(ck.W(t)); worst = 0.
        for b in g.permutation(np.nonzero((u >= tr) & ~eaten & (hi - lo > .01).any(1))[0])[:a.check // 3 + 1]:
            c = np.nonzero(((Q[E[:, 0]] > lo[b]) & (Q[E[:, 0]] < hi[b])).all(1) & (eo_ != b))[0]
            for j in g.permutation(c)[:6]:
                o = eo_[j]; X = tri(b); x = Q[E[j, 0]].astype(float); seen += 1
                if eaten[o] or (part[o] >= 0 and part[o] == part[b]) or not inside(x, X): continue
                d = far(x, X); q = int(min(b, o)) * (N + 8) + int(max(b, o)); i = np.searchsorted(rk, q)
                if d > .0015 and not (i < len(rk) and rk[i] == q) and not (K0[np.minimum(np.searchsorted(K0, q), len(K0) - 1)] == q): miss += 1; worst = max(worst, d)
        say(f'  check: {len(k)} reported places, {out} not inside, depth differs by {np.percentile(err, 1) * 1000:.2f} to {np.percentile(err, 99) * 1000:.2f} mm; {seen} corners in the boxes of others, {miss} overlaps not reported (deepest {worst * 1000:.1f} mm)')
    G = {n: S[n][0] for n in OUT[:3]}; t1 = time.time(); R = cut(V, G, np.zeros(N, bool), eaten, None); K0, D0, H0, _ = best(*R[:2]); say(f'undamaged car: {(D0 > .001).sum()} pairs already overlap more than 1 mm, deepest {D0.max() * 1000:.0f} mm ({time.time() - t1:.1f} s)')
    res = []; kinds = ('piece', 'dummy') + OUT
    for i, t in enumerate(TS):
        t1 = time.time(); u = float(ck.W(t)); room.value = i; d = [fetch(f'{n}{i}', boss) for n in ZN]; P = np.concatenate([q['P'] for q in d]); Q = P.copy(); skip = eaten.copy()
        for j, q in enumerate(d): Q[q['k'] + nv[j]] = q['X']; skip[q['lost'] + np_[j]] = True
        t2 = time.time(); G = {n: S[n][2](u) for n in OUT[:3]}
        for n in OUT[:3]: mesh[n].points.assign(G[n]); mesh[n].refit()
        key, rr, Qw = cut(Q, G, u < tr, skip, u); t3 = time.time(); K, D, Hh, r = best(key, rr); j = np.minimum(np.searchsorted(K0, K), len(K0) - 1); old = K0[j] == K; D = D - np.where(old, D0[j], 0); Hh = Hh - np.where(old, H0[j], 0); ok = (D > .001) | ((Hh > .002) & (Hh > 0)); new = np.cumsum(ok) - 1; pick = np.nonzero(ok[r])[0]; r = new[r[pick]]; K, D, Hh = K[ok], D[ok], Hh[ok]; A_, B_ = K // (N + 8), K % (N + 8)
        kind = np.where(B_ >= N, B_ - N + 2, np.where(dummy[A_] | dummy[np.minimum(B_, N - 1)], 1, 0))
        t4 = time.time()
        # the places where an edge goes through a face, and what the camera sees of them
        c, g, lens, _, _ = cam.state(t); fw = (g - c) / np.linalg.norm(g - c); rt = np.cross(fw, [0, 0, 1]); rt /= np.linalg.norm(rt); up = np.cross(rt, fw)
        allP = arr(np.concatenate([P] + [G[n] for n in OUT[:3]]), v3)
        if view is None: view = wp.Mesh(points=allP, indices=allTw, bvh_constructor='lbvh')
        else: view.points = allP                                                     # new points: warp builds the tree again
        wp.synchronize(); ta = time.time(); n = len(pick); out, xy, X, Lw = wp.zeros(max(n, 1), dtype=wp.vec2i, device=dev), wp.zeros(max(n, 1), dtype=wp.vec4, device=dev), wp.zeros((max(n, 1), 2), dtype=v3, device=dev), wp.zeros(max(n, 1), dtype=float, device=dev)
        if n: wp.launch(see, n, [arr(pick.astype(np.int32), int), rr[0], rr[1], Ew, Qw, v3(*map(float, c)), v3(*map(float, fw)), v3(*map(float, rt)), v3(*map(float, up)), float(lens / 36 * W), wp.vec2(float(W), float(H)), view.id, clear, out, xy, X, Lw], device=dev)
        tb = time.time(); vis = out.numpy()[:n]; tc = time.time(); Lp = Lw.numpy()[:n]; h = np.nonzero(vis.max(1) > 0)[0]; I, f = rr[0].numpy()[pick], rr[1].numpy()[pick]; xy, X = xy.numpy()[:n].reshape(-1, 2, 2), X.numpy()[:n]
        t5 = time.time(); os.environ.get('TIMES') and say(f'   tree {ta - t4:.2f} s, start {tb - ta:.2f}, rays {tc - tb:.2f}, fetch {t5 - tc:.2f}'); vr = vis.max(1); pv = np.zeros(len(K), int); np.maximum.at(pv, r[h], vr[h]); plen = [np.bincount(r[h], Lp[h] * (vr[h] >= m), len(K)) for m in (2, 1)]
        def count(m):
            row = {}
            for s in STEPS: h = m & (D > s / 1000); w = np.unique(np.r_[A_[h], B_[h][B_[h] < N]]); row[str(s)] = len(w)
            h = m & (Hh > .005); row['through5'] = len(np.unique(np.r_[A_[h], B_[h][B_[h] < N]])); row['pairs'] = int((m & (D > .001)).sum()); row['deepest'] = round(float(D[m].max() * 1000), 1) if m.any() else 0.; return row
        M = dict(t=t, scene=round(u, 3), loose_pieces=int((u >= tr).sum()), skipped=int(skip.sum()), kinds={}); M['px'] = [round(float(x.sum())) for x in plen]
        for k, nme in [(None, 'all')] + list(enumerate(kinds)): m = np.ones(len(K), bool) if k is None else kind == k; M['kinds'][nme] = dict(all=count(m), strict=count(m & (pv == 2)), loose=count(m & (pv >= 1)))
        def side(b): return dict(zone=OUT[b - N]) if b >= N else dict(zone=ZN[zone[b]], piece=int(b - np_[zone[b]]), object=str(name[b]), on_car=bool(u < tr[b]))
        def tell(k):
            j = h[(r[h] == k) & (vr[h] == pv[k])]; j = j[np.argmax(f[j, 2])]; e = int(vis[j, 0] != pv[k])
            return dict(t=t, kind=kinds[kind[k]], a=side(int(A_[k])), b=side(int(B_[k])), depth=round(float(D[k] * 1000), 2), through=round(float(max(Hh[k], 0) * 1000), 1), seen='strict' if pv[k] == 2 else 'loose', px_len=round(float(plen[0 if pv[k] == 2 else 1][k])), world=[round(float(q), 4) for q in X[j, e]], pixel=[round(float(q)) for q in xy[j, e]])
        s = np.nonzero(pv == 2)[0]; l = np.nonzero(pv == 1)[0]; M['worst'] = [tell(k) for k in s[np.argsort(-D[s])][:12]]; M['worst_loose'] = [tell(k) for k in l[np.argsort(-D[l])][:12]]; M['worst_through'] = [tell(k) for k in s[np.argsort(-Hh[s])][:12] if Hh[k] > .005]; M['worst_px'] = [tell(k) for k in s[np.argsort(-plen[0][s])] if D[k] > .002][:12]; M['secs'] = [round(q, 1) for q in (t2 - t1, t3 - t2, t4 - t3, t5 - t4, time.time() - t5)]; res.append(M); x = M['kinds']['all']
        say(f"{t:6.2f} s: {x['all']['1']} pieces deeper than 1 mm, {x['all']['5']} than 5; seen {x['strict']['1']} / {x['strict']['5']}; waited {M['secs'][0]} s, card {M['secs'][1]} s, sorting {M['secs'][2]} s, camera {M['secs'][3]} s, counting {M['secs'][4]} s, {len(key)} edge parts")
        # a clay drawing of exactly this geometry, for the picture sheet: first piece of every bad pair orange, the other one blue
        cp = np.concatenate([np.float32([(205, 190, 150), (120, 170, 205), (235, 215, 190)])[zone], np.float32([(120, 225, 250), (75, 70, 70), (150, 150, 150), (0, 0, 0)])]); cp[:N][dummy] = (90, 140, 190)
        for w in M['worst'][:2] + M['worst_px'][:2]: cp[key_of(w['a'])] = (30, 110, 255); cp[key_of(w['b'])] = (255, 120, 40)
        o = wp.zeros((H, W), dtype=v3, device=dev); wp.launch(clay, (H, W), [v3(*map(float, c)), v3(*map(float, fw)), v3(*map(float, rt)), v3(*map(float, up)), float(36 / lens / W), view.id, arr(cp[body].astype(np.float32), v3), o], device=dev); np.save(f'{TMP}/clay{i}.npy', np.clip(o.numpy(), 0, 255).astype(np.uint8))
        if a.check: check(Q, I, f, r, t)
    json.dump(dict(tag=a.tag, frac=a.frac, moments=res), open(f'logs/deep_{a.tag}.json', 'w')); table(res); sheet(res)

def table(res):
    o = [f'Pieces inside each other, {a.tag} ({a.frac}/move.py). How many pieces are part of an overlap deeper than 1, 2, 5, 10 mm (both pieces of a pair count); thr = pierced right through by more than 5 mm.', 'seen = the crossing is in the picture with nothing in front of it; seen* = or only glass and ice in front of it. px = visible crossing edges, pixels at 2560 wide.', '',
         '     t |   all: >1    >2    >5   >10   thr |  seen: >1    >2    >5   >10   thr deepest      px |  seen*: >1    >2    >5   >10      px*']
    f = lambda q, th=True: ' '.join(f'{q[k]:5d}' for k in ('1', '2', '5', '10') + (('through5',) if th else ()))
    for m in res: k = m['kinds']['all']; o.append(f"{m['t']:6.2f} |     {f(k['all'])} |      {f(k['strict'])} {k['strict']['deepest']:7.1f} {m['px'][0]:7d} |       {f(k['loose'], False)} {m['px'][1]:8d}")
    o += ['', 'By kind: all >1 / >5 mm, seen >1 / >5 mm', '     t ' + ''.join(f'{n:>26}' for n in res[0]['kinds'] if n != 'all')]
    for m in res: o.append(f"{m['t']:6.2f} " + ''.join(f"{'%d / %d, %d / %d' % (k['all']['1'], k['all']['5'], k['strict']['1'], k['strict']['5']):>26}" for n, k in m['kinds'].items() if n != 'all'))
    s = lambda q: q['zone'] + (f" {q['piece']} {q['object']}{' (on the car)' if q['on_car'] else ''}" if 'piece' in q else ''); line = lambda w: f"{w['t']:6.2f} s {w['depth']:6.1f} mm, through {w['through']:5.1f} mm, {w['px_len']:5d} px at {str(w['pixel']):>12}  {w['world']}  {w['kind']}: {s(w['a'])}  IN  {s(w['b'])}"
    for head, k, by in (('The 40 worst visible overlaps by depth', 'worst', 'depth'), ('The 20 longest visible overlaps deeper than 2 mm', 'worst_px', 'px_len'), ('The 20 worst visible overlaps by through', 'worst_through', 'through')): o += ['', head] + [line(w) for w in sorted((w for m in res for w in m[k]), key=lambda w: -w[by])[:40 if by == 'depth' else 20]]
    open(f'notes/deep_{a.tag}.txt', 'w').write('\n'.join(o) + '\n'); say('\n'.join(o[:5 + len(res)]))

def sheet(res):
    import cv2; d, fps = a.pics.rsplit(':', 1); top = sorted(sorted(res, key=lambda m: -(m['kinds']['all']['strict']['2'] + .001 * m['px'][0]))[:9], key=lambda m: m['t']); cells = []
    for m in top:
        p = f"{d}/{round(m['t'] * float(fps)):05d}.jpg"; im = cv2.imread(p); miss = im is None; cl = np.load(f"{TMP}/clay{res.index(m)}.npy"); im = cl.copy() if miss else cv2.resize(im, (W, H), interpolation=cv2.INTER_CUBIC); raw = im.copy(); crops = []
        for w in m['worst_loose'][:6]: cv2.circle(im, tuple(w['pixel']), 34, (0, 220, 255), 4, cv2.LINE_AA)
        for k, w in enumerate(m['worst'][:2] + m['worst_px'][:2] + m['worst'][2:]):
            x, y = w['pixel']; cv2.circle(im, (x, y), 34, (40, 40, 255), 5, cv2.LINE_AA); cv2.putText(im, f"{k + 1}", (x + 38, y + 10), 0, 1.3, (40, 40, 255), 4, cv2.LINE_AA)
            if k < 4:
                x, y = int(np.clip(x, 90, W - 90)), int(np.clip(y, 90, H - 90)); two = []
                for g in (raw, cl): q = cv2.resize(g[y - 90:y + 90, x - 90:x + 90], (640, 640), interpolation=cv2.INTER_CUBIC); cv2.circle(q, (int((w['pixel'][0] - x + 90) * 640 / 180), int((w['pixel'][1] - y + 90) * 640 / 180)), 60, (40, 40, 255), 2, cv2.LINE_AA); two.append(q)
                cv2.putText(two[0], f"{k + 1}: {w['depth']:.0f} mm {w['kind']}", (14, 44), 0, 1.3, (40, 40, 255), 4, cv2.LINE_AA); crops.append(np.vstack(two))
        while len(crops) < 4: crops.append(np.zeros((1280, 640, 3), np.uint8))
        k = m['kinds']['all']['strict']; cv2.putText(im, f"{m['t']:.2f} s: seen {k['1']} pieces > 1 mm, {k['5']} > 5 mm" + (' (clay, no picture)' if miss else ''), (30, 70), 0, 2, (255, 255, 255), 5, cv2.LINE_AA); cells.append(cv2.resize(np.vstack([im, np.hstack(crops)]), (1280, 1360), interpolation=cv2.INTER_AREA))
    while len(cells) % 3: cells.append(np.zeros_like(cells[0]))
    os.makedirs('out/look', exist_ok=True); cv2.imwrite(f'out/look/deep_{a.tag}.jpg', np.vstack([np.hstack(cells[i:i + 3]) for i in range(0, len(cells), 3)]), [cv2.IMWRITE_JPEG_QUALITY, 88])
if __name__ == '__main__': t = time.time(); main(); say(f'done in {time.time() - t:.0f} s')
