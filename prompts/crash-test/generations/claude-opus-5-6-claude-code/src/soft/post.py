"""gpu py/bin/python soft/post.py    joins the stages, smooths, plays the butter back with new timing and writes the finished caches cache/butter and cache/rubber (replaced in one step)"""
import numpy as np, os, sys, shutil, torch, time
sys.path.insert(0, '/work/crash/src'); import clock as ck
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from soft import Db, thin, DROP
C = '/work/crash/cache'; RAW = os.environ.get('SOFT', C + '/soft_raw'); TAG = os.environ.get('TAG', ''); g = os.environ.get('DEV', 'cuda'); XB, XR = ck.ZONE['butter'][1:3]; MARGIN = .20
S = {k: (np.load(f'{RAW}/{k}{TAG}_t.npy'), np.load(f'{RAW}/{k}{TAG}.npy', mmap_mode='r')) for k in ('butter', 'squash')}
nb = len(np.load(f'{RAW}/butter_mesh.npz')['rest'])
PAIR = {}
def tt(a): return torch.tensor(np.asarray(a), device=g)
class M:
    def __init__(s, z):
        q = dict(np.load(f'{RAW}/{z}_mesh.npz')); I, O, R = thin(q); PAIR[z] = (tt(I), tt(O), tt(R)[:, None]); s.q = q; s.rest = tt(q['rest']); s.n = len(s.rest); f = tt(q['tris'].astype(np.int64)); e = torch.cat([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); e = torch.unique(torch.sort(e, 1)[0], dim=0); s.e = e
        s.i = torch.cat([e[:, 0], e[:, 1]]); s.j = torch.cat([e[:, 1], e[:, 0]]); s.deg = torch.bincount(s.i, minlength=s.n).clamp(min=1).float()[:, None]; s.l0 = (s.rest[e[:, 0]] - s.rest[e[:, 1]]).norm(dim=1).clamp(min=1e-5)
        # neighbours weighed by the angles of the triangles at rest (mean value weights): with equal weights the smoothing itself pressed a dot pattern of up to 3 mm into the skin
        I, J, W = [], [], []
        for a in range(3):
            i, j, k = f[:, a], f[:, (a + 1) % 3], f[:, (a + 2) % 3]; u = s.rest[j] - s.rest[i]; v = s.rest[k] - s.rest[i]; lu = u.norm(dim=1).clamp(min=1e-5); lv = v.norm(dim=1).clamp(min=1e-5); c = ((u * v).sum(1) / (lu * lv)).clamp(-.999, 1); h = torch.sqrt((1 - c) / (1 + c)) + 1e-4; I += [i, i]; J += [j, k]; W += [h / lu, h / lv]
        s.wi, s.wj, w = torch.cat(I), torch.cat(J), torch.cat(W); s.w = (w / torch.zeros(s.n, device=g).index_add_(0, s.wi, w).clamp(min=1e-9)[s.wi])[:, None]
        inner = torch.zeros(s.n, dtype=torch.bool, device=g); inner[PAIR[z][0]] = True; k = inner[f].sum(1); sheet = torch.zeros(s.n, dtype=torch.bool, device=g); sheet[PAIR[z][0]] = sheet[PAIR[z][1]] = True; wall = f[(k > 0) & (k < 3) & sheet[f].all(1) & tt(np.array([str(n) == 'trunk' for n in q['parts']])[q['part']])]
        e = torch.cat([wall[:, [0, 1]], wall[:, [1, 2]], wall[:, [2, 0]]]); e = e[inner[e[:, 0]] == inner[e[:, 1]]]; e = torch.unique(torch.sort(e, 1)[0], dim=0)      # free edge of the trunk lid, the only one that gets jagged
        cutx = (s.rest[:, 0] - XR).abs() < 1e-4; e = e[~cutx[e].any(1)]; w = 1 / (s.rest[e[:, 0]] - s.rest[e[:, 1]]).norm(dim=1).clamp(min=1e-4)
        s.hi, s.hj, w = torch.cat([e[:, 0], e[:, 1]]), torch.cat([e[:, 1], e[:, 0]]), torch.cat([w, w]); two = torch.bincount(s.hi, minlength=s.n) == 2; k = two[s.hi]; s.hi, s.hj, w = s.hi[k], s.hj[k], w[k]; s.hw = (w / torch.zeros(s.n, device=g).index_add_(0, s.hi, w).clamp(min=1e-9)[s.hi])[:, None]; s.hm = two.float()[:, None]
    def hem(s, p, base, it=20):
        """smooths the free edge of the trunk lid along its own line where they have become jagged, then lets the skin next to them follow"""
        d = p - base; o = d; ring = lambda q: torch.zeros_like(q).index_add_(0, s.hi, q[s.hj] * s.hw)
        w = s.hm * (((ring(d) - d).norm(dim=1, keepdim=True) - .0008) / .0015).clamp(0, 1)
        for _ in range(5): w = torch.maximum(w, .9 * s.hm * ring(w))
        for _ in range(4): w = s.hm * (.5 * w + .5 * ring(w))
        for _ in range(it): d = d + .6 * w * (ring(d) - d)
        c = d - o
        for _ in range(4): c = torch.where(s.hm > 0, c, .8 * s.avg(c))
        return base + o + c
    def avg(s, d): return torch.zeros_like(d).index_add_(0, s.wi, d[s.wj] * s.w)
    def soft(s, p, base, it=3):
        d = p - base
        for _ in range(8):      # single points that the material lost come back to their neighbours
            u = torch.zeros_like(d).index_add_(0, s.i, d[s.j]) / s.deg; k = (((d - u).norm(dim=1, keepdim=True) - .010) / .015).clamp(0, 1); d = torch.lerp(d, u, k)
        for _ in range(it): d = d + .5 * (s.avg(d) - d); d = d - .52 * (s.avg(d) - d)
        return base + d
    def calm(s, p, base, it=14):
        """stronger smoothing only where the skin is stretched so far that the grid shows"""
        a = s.strain(p); [a := s.avg(a[:, None])[:, 0] for _ in range(4)]; w = ((a - .22) / .35).clamp(0, 1)[:, None]; d = p - base; e = d
        for _ in range(it): e = e + .6 * w * (s.avg(e) - e)
        return base + e
    def strain(s, p): r = ((p[s.e[:, 0]] - p[s.e[:, 1]]).norm(dim=1).clamp(min=1e-6) / s.l0).log().abs(); a = torch.zeros(s.n, device=g).index_add_(0, s.e[:, 0], r).index_add_(0, s.e[:, 1], r) / s.deg[:, 0]; return s.avg(s.avg(a[:, None]))[:, 0]
def raw(z, t):
    """position of zone z at film time t, straight from the stages"""
    t = min(t, 40.) if z == 'rubber' else t; k = 'butter' if t < 34.45 else 'squash'; T, P = S[k]; off = nb if z == 'rubber' and k != 'back' else 0; n = len(P[0]) - nb if off else (nb if z == 'butter' else P.shape[1])
    if t > T[-1]: n2 = dict(butter='squash', squash='back')[k] if not (z == 'butter' and k == 'squash') else None
    else: n2 = None
    i = int(np.clip(np.searchsorted(T, t + 1e-5) - 1, 0, len(T) - 1)); a = tt(P[i, off:off + n])
    if i + 1 < len(T) and t - T[i] > 1e-4: a = torch.lerp(a, tt(P[i + 1, off:off + n]), float((t - T[i]) / (T[i + 1] - T[i])))
    elif n2 and t - T[i] > 1e-4: T2, P2 = S[n2]; o2 = nb if z == 'rubber' and n2 != 'back' else 0; a = torch.lerp(a, tt(P2[0, o2:o2 + n]), float((t - T[i]) / (T2[0] - T[i])))
    I, O, R = PAIR[z]; a[I] = torch.lerp(a[O], a[I], R); return a
TB = np.arange(840, 1279) / 30.; TR = np.arange(1020, 1279) / 30.
def ease(P, T, sg=1.5):
    """way back only: evens the speed over about 0.1 s so that no part hesitates or jerks; the same for both zones, so their border stays closed"""
    i0 = int(np.searchsorted(T, 40.)); h = 5; n = len(T); a = max(i0 - h, 0)
    if n - i0 < 12: return
    Q = tt(P[a:]); k = torch.exp(-.5 * (torch.arange(-h, h + 1, device=g).float() / sg) ** 2); k = k / k.sum()
    for i in range(i0, n):
        w = float(ck.smooth((T[i] - 40.03) / .2) * (1 - ck.smooth((T[i] - 42.3) / .2)))
        if w > 0 and i + h < n: P[i] = torch.lerp(Q[i - a], (Q[i - a - h:i - a + h + 1] * k[:, None, None]).sum(0), w).cpu().numpy()
def write(z, T, fn):
    if os.environ.get('REST'): T = T[:2]
    m = M(z); d = f'/work/crash/cache_final/{z}_{int(time.time())}'; os.makedirs(d); q = {k: m.q[k] for k in m.q}; bad = np.array([str(n).startswith(DROP) if DROP else False for n in q['parts']]); keep = ~bad[q['part']]; new = np.full(len(q['src']), -1, np.int32); u2 = np.unique(q['tris2'][keep]); new[u2] = np.arange(len(u2)); use = q.pop('src')[u2]; q['tris'] = new[q.pop('tris2')[keep]]; q['nrm0'] = q['nrm0'][u2]; q['mat'] = q['mat'][keep]; q['part'] = q['part'][keep]; q['rest'] = q['rest'][use]; np.savez(d + '/mesh.npz', **q); U = tt(use); np.save(d + '/t.npy', T); P = np.empty((len(T), len(use), 3), np.float32); E = np.empty((len(T), len(use)), np.uint8); last = None; big = 0
    for i, t in enumerate(T):
        p = fn(m, float(t)); P[i] = p[U].cpu().numpy(); E[i] = (m.strain(p)[U] * 255).clamp(0, 255).byte().cpu().numpy()
        if last is not None: s = float((p - last).norm(dim=1).max()); big = max(big, s); (s > .035) and print(f'  {z} fast at {t:.2f}: {s * 30:.2f} m/s')
        last = p
    ease(P, T); np.save(d + '/pos.npy', P); np.save(d + '/strain.npy', E); del P, E;      # in one go: small mapped writes are 30 times slower on this disk
    ln = f'{C}/{z}'
    if os.path.isdir(ln) and not os.path.islink(ln): os.rename(ln, ln + '.old')
    was = os.path.realpath(ln); os.symlink(d, ln + '.tmp'); os.replace(ln + '.tmp', ln); os.environ.get('KEEP') or shutil.rmtree(was if was.startswith((f'/work/crash/cache_final/{z}_', f'/dev/shm/crash_soft/final/{z}_')) and was != d else ln + '.old', ignore_errors=True); print(z, len(use), 'vertices', len(T), 'frames, largest step', round(big, 4), 'm', flush=True)
_tau = np.arange(24, 34.5001, .002); _dt = ck.D(_tau)          # D falls with time
def butter(m, t):
    X = torch.tensor([1., 0, 0], device=g)
    def base(d): return m.rest + X * float(d)
    if t <= 40.3:
        p = raw('butter', t); mv = (p - base(ck.D(t))).norm(dim=1, keepdim=True); return torch.where(mv < 1e-5, p, m.soft(p, base(ck.D(t))))
    d = float(Db(t)); x = m.rest
    lag = (.5 + .5 * torch.sin(x[:, 1] * 4.1 + x[:, 2] * 5.3 + 1.) * torch.sin(x[:, 0] * 6. - x[:, 2] * 3.)) * .055 * torch.clamp((XR - x[:, 0]) / .25, 0, 1)      # metres of car travel a region stays behind
    up = float(ck.smooth((d - ck.D(34.5)) / .12)); di = d - lag * up; NB = 24; qs = np.linspace(d - .056, d, NB); taus = np.interp(-qs, -_dt, _tau); taus = np.where(qs <= _dt[-1], 34.5 + np.clip((_dt[-1] - qs) / .02, 0, 1) * 1.0, taus)
    pos = torch.zeros_like(x); k = ((di - qs[0]) / (qs[1] - qs[0])).clamp(0, NB - 1.0001); b = k.long(); fr = (k - b)[:, None]; prev = None
    for q in range(NB):
        P = raw('butter', float(taus[q])) if taus[q] >= 28. else base(ck.D(taus[q])); fd = float(ck.D(min(taus[q], 34.5))); c = float(ck.crush(min(taus[q], 34.5))); w = ((x[:, 0:1] - (c - .02)) / (MARGIN + .02)).clamp(0, 1); w = w * w * (3 - 2 * w); P = P + X * ((d - fd) * w)
        sel = b == q; pos[sel] += P[sel] * (1 - fr[sel]); s2 = b + 1 == q; pos[s2] += P[s2] * fr[s2]
    k = float(ck.smooth((t - 42.15) / .4)); r = base(ck.D(t)); pos = m.soft(pos, r); pos = torch.lerp(pos, r, k); return r if t >= 42.55 else pos
_E, _S = float(ck.D(34.5)), float(ck.DSTOP); _tr = np.arange(34.5, 40.0001, .002); _dr = .35 * ck.D(_tr) + .65 * (_E + (_S - _E) * (_tr - 34.5) / 5.5)      # even pace on the way back, also near the stop
def rubber(m, t):
    """squash as simulated; from 40 s the same path backwards on the car's new clock: fins and upper parts stay behind, swing over and settle"""
    X = torch.tensor([1., 0, 0], device=g); x = m.rest; dt = float(ck.D(t)); r = x + X * dt
    if t <= 40.0 + 1e-6: p = raw('rubber', t); return p if t < 34.46 else m.hem(m.calm(m.soft(p, r, 2), r), r)
    if t >= 42.59: return r
    fz = ((x[:, 2] - .55) / .45).clamp(0, 1); fx = ((x[:, 0] - XR) / .30).clamp(0, 1); fx = fx * fx * (3 - 2 * fx); u = ((x[:, 0] - XR) / 1.0).clamp(0, 1)
    lag = fx * (.02 + .10 * fz + .03 * torch.sin(x[:, 1] * 3.7 + x[:, 2] * 4. + .5)) * float(ck.smooth((dt - _S) / .15) * (1 - ck.smooth((t - 41.2) / .7)))
    di = dt - lag.clamp(min=0); lo = float(di.min()); NB = 20; qs = np.linspace(lo - 1e-4, dt + 1e-4, NB); pos = torch.zeros_like(x); k = ((di - qs[0]) / (qs[1] - qs[0])).clamp(0, NB - 1.0001); b = k.long(); fr = (k - b)[:, None]
    for q in range(NB):
        d = float(qs[q])
        if d >= _E: P = x + X * dt
        else: tau = max(float(np.interp(-d, -_dr, _tr)), 34.47); P = raw('rubber', tau); s1 = float(ck.smooth((d - _E + .08) / .08)); P = P + X * ((dt - (d + (float(ck.D(tau)) - d) * float(ck.smooth((_E - d) / .08)))) * (u + (1 - u) * s1))[:, None]
        sel = b == q; pos[sel] += P[sel] * (1 - fr[sel]); s2 = b + 1 == q; pos[s2] += P[s2] * fr[s2]
    pos = pos + X * ((float(Db(t)) - max(dt, _E)) * (1 - fx))[:, None]
    if t > 40.95:
        h = t - 40.95; mode = m.soft(raw('rubber', 36.9), x + X * float(ck.D(36.9)), 6) - x - X * float(ck.D(36.9)); a = -.95 * float(ck.smooth(h / .2)) * np.exp(-1.3 * h) * np.sin(2 * np.pi * 1.75 * h); pos = pos + mode * (fx * (.22 + .78 * fz) * a)[:, None]
    pos = m.hem(m.calm(m.soft(pos, r, 2), r), r); return torch.lerp(pos, r, float(ck.smooth((t - 42.05) / .53)))
if os.environ.get('TRY'):   # check single times without a card: DEV=cpu TRY="40.4 41" post.py -> SOFT/try.npz
    zt = os.environ.get('ZT', 'rubber'); m = M(zt); np.savez(f'{RAW}/try.npz' if zt == 'rubber' else f'{RAW}/try_{zt}.npz', **{k: dict(rubber=rubber, butter=butter)[zt](m, float(k)).cpu().numpy() for k in os.environ['TRY'].split()}); sys.exit()
if '--rubber' not in sys.argv: write('butter', TB, butter)
write('rubber', TR, rubber)
