"""events.json for the sound from the finished simulation: events.py <run> <sim run> <burst run> [out.json]
All times are film seconds; dist and pan come from the film camera."""
import sys, json, math, numpy as np
R = '/root/work/ball/'; sys.path.insert(0, R); import geo
run, A, B = sys.argv[1:4]; out = sys.argv[4] if len(sys.argv) > 4 else R + 'sound/events.json'; C = R + f'cache/{run}/'; Z = geo.Z0
rig = np.load(C + 'rigid.npz'); cam = np.load(C + 'cam.npz'); arm = rig['arm'][:, 1].astype(float); F = len(arm); FN = min(F, 3720); n = rig['n']; pos, rot = cam['pos'], cam['rot']; right = np.stack([1 - 2 * (rot[:, 2] ** 2 + rot[:, 3] ** 2), 2 * (rot[:, 1] * rot[:, 2] + rot[:, 0] * rot[:, 3]), 2 * (rot[:, 1] * rot[:, 3] - rot[:, 0] * rot[:, 2])], 1)
def ear(t, p):
    """distance and left/right (-1 .. 1) of world point p at film second t"""
    f = min(max(int(round(t * 60)), 0), FN - 1); d = np.asarray(p, float) - pos[f]; l = float(np.linalg.norm(d)); r = right[f]; return round(max(l, .02), 3), round(float(np.clip(d @ r / max(l, 1e-6) * 1.2, -1, 1)), 3)
E = []; nn = lambda v: float(round(float(v), 4))
def ev(t, kind, p=None, **k):
    e = dict(t=nn(t), kind=kind)
    if p is not None: e['dist'], e['pan'] = ear(t, p)
    e.update(k); E.append(e)
def ball(f): return np.load(C + f'balls/{f:05d}.npy', mmap_mode='r')
gate = np.array([*geo.pol(.183, 0), Z + .02]); count = np.array([0, -.215, Z + .03]); hub = np.array([0, 0, Z + .03]); lip = np.array([*geo.pol(.175, math.radians(45)), Z + .02])
# doublings: every ball's own moment = the first frame in which its twin exists, refined with the opening speed of the pair
def births(f0, f1):
    """film second in which every ball id appears between two frames"""
    b = {}; last = int(n[f0])
    prev = set(np.flatnonzero(ball(f0)[:, 29] > .5).tolist())
    for f in range(f0 + 1, f1 + 1):
        now = set(np.flatnonzero(ball(f)[:, 29] > .5).tolist())
        for i in now - prev: b[i] = f
        prev = now
    return b
ev0 = np.fromfile(R + f'cache/{A}/events.bin', np.float64) if False else None
first = [int(np.flatnonzero(n >= 2 ** k + 1)[0]) for k in range(13)]; first.append(None); rng = np.random.default_rng(5); T = []
for k in range(13):
    f0 = first[k] - 1; m = 2 ** k; hi = min(FN - 1, (first[k + 1] - 1) if k < 12 else 2384); q = int(np.flatnonzero(n[f0:hi + 1] >= min(2 * m, n[hi]))[0]) + f0 if k < 12 else hi; b = births(f0, q); ids = np.array(sorted(b)); tt = np.array([b[i] for i in ids]) / 60 - 1 / 60 + rng.uniform(0, 1 / 60, len(ids)); t0 = float(tt.min()); d = ball(q); P = d[ids, 8:11]; o = np.argsort(tt); at = [nn(a - t0) for a in tt[o]]; at[0] = 0.; xy = [ear(t0 + a, p) for a, p in zip(at, P[o])]; T.append(t0)
    if k < 12: ev(t0, 'crack', gate, n=m, spread=at[-1], at=at, x=[c[1] for c in xy], d=[c[0] for c in xy])
    else: ev(t0, 'crack', gate, n=m, spread=1.05, at=at, x=[c[1] for c in xy], d=[c[0] for c in xy])
g = rig['gate'][:, 1]; sl = rig['slats'][:, 1]; w = rig['wheels'][:, 1]; moving = np.abs(np.diff(w, axis=0)) > 1e-4; dg = np.diff(g)
for f in np.flatnonzero((dg < -.02) & (np.r_[0, dg[:-1]] >= -.02)): ev((f + .3) / 60, 'gate_drop', gate)
for f in np.flatnonzero((dg > .02) & (np.r_[0, dg[:-1]] <= .02)): ev((f + .3) / 60, 'gate_up', gate)
for k in range(13):
    f0 = first[k] - 1; m = moving[f0:f0 + 60]; h = np.flatnonzero(m.any(1))
    if len(h): ev((f0 + h[0] + .4) / 60, 'counter', count, wheels=int(m.any(0).sum()))
for k in range(12):
    dr = next((e['t'] for e in E if e['kind'] == 'gate_drop' and e['t'] > T[k] - .01), T[k] + .15); ev(dr + .06, 'roll_out', gate, n=2 ** (k + 1)); a = int(T[k] * 60); b = int(T[k + 1] * 60); drop = [np.flatnonzero((sl[a:b, i] < .97) & (sl[a - 1:b - 1, i] >= .97)) for i in range(geo.N_SLATS)]; up = [np.flatnonzero((sl[a:b + 40, i] > .1) & (sl[a - 1:b + 39, i] <= .1)) for i in range(geo.N_SLATS)]; up = [u[u > d[0]] if len(d) else u[:0] for u, d in zip(up, drop)]; i = [j for j in range(geo.N_SLATS) if len(drop[j])]
    if len(i) > 3: t = np.array([(a + drop[j][0]) / 60 for j in i]); o = np.sort(t); r = np.median([(up[j][0] - drop[j][0]) / 60 for j in i if len(up[j])]) if any(len(up[j]) for j in i) else .3; x0, x1 = (ear(o[0], [*geo.pol(.175, math.radians(3)), Z + .02])[1], ear(o[-1], [*geo.pol(.175, geo.PHI_ROOT), Z + .02])[1]); ev(o[0], 'slats', lip, dur=nn(o[-1] - o[0]), at=[nn(v - o[0]) for v in o], rise=nn(r), pan_from=x0, pan_to=x1)
for i, t in enumerate((35.1, 37.0, 38.35)): ev(t, 'glass_creak', hub, loud=[-6, -3, 0][i])
sp = np.gradient(arm) * 60; s2 = np.convolve(sp, np.ones(5) / 5, 'same'); a = np.gradient(s2) * 60; c = [f for f in range(int(36.3 * 60), int(38.9 * 60)) if a[f] == a[f - 9:f + 10].min() and a[f] < -1.2][:5]
for f in c or [2217, 2253, 2292, 2317]: ev(f / 60, 'arm_jerk', hub)
ev(37.35, 'bolt_groan', [.2 * math.cos(-1.1), .2 * math.sin(-1.1), Z + .07]); jumps = [(36.8, .055), (37.58, .050), (38.42, .070)]
for t, d in jumps: ev(t, 'hair_crack', [.03, -.08, Z + .07], dur=max(.12, d * 2.5), loud=[-4, -2, 0][jumps.index((t, d))])
# the burst: bolts, lid, wall from the first moves of the pieces
Q = np.load(C + 'pieces.npz'); X = Q['x']; nm = [str(a) for a in Q['names']]; ff = int(Q['first_frame']); S = {p['name']: p for p in json.load(open(R + 'breaking/shapes.json'))['pieces']}; c0 = np.array([S[a]['com'] for a in nm]) + [0, 0, Z]; g0 = np.array([a[0] for a in nm]); trig = None
for k in range(12):
    i = nm.index('B_%02dh' % k); d = np.linalg.norm(X[:, i] - c0[i], axis=1); f = np.flatnonzero(d > 2e-5)
    if len(f): t = (ff + f[0] - .5) / 60; ev(t, 'bolt', c0[i]); trig = min(trig or 99, t)
ref = int(trig * 60) + 1 - ff
def moves(sel, lim=3e-4): d = np.linalg.norm(X[:, sel] - X[ref, sel][None], axis=2).max(1); f = np.flatnonzero(d[ref:] > lim); return (ff + ref + f[0]) / 60 if len(f) else None
ev(T[12], 'burst', hub); ev(moves(np.flatnonzero(g0 == 'L')) or trig + .4, 'lid_breaks', [0, 0, Z + .07]); W = np.load(C + 'wall.npz')['w']; f = np.flatnonzero(np.abs(W[:, :, :2] - W[0, :, :2]).max((1, 2)) > 3e-4); ev((ff + f[0]) / 60 if len(f) else trig + .3, 'wall_tears', gate)
# passes: whatever comes closest to the camera in the slow motion
P3 = [];
for i, a in enumerate(nm):
    if a[0] not in 'LFRSPC' or S[a]['mass'] < .004: continue
    f = np.arange(2430, min(3160, ff + len(X))); d = np.linalg.norm(X[f - ff, i] - pos[f], axis=1); k = int(d.argmin())
    if 5 < k < len(f) - 5 and d[k] < .45: P3.append((d[k] / (S[a]['mass'] ** .33), f[k] / 60, 'glass' if a[0] in 'LF' else 'metal', i))
P3.sort(); used = []
for s, t, what, i in P3:
    if len(used) < 14 and all(abs(t - u) > .55 for u in used): used.append(t); f = int(t * 60); p0, p1 = X[max(0, f - 40 - ff), i], X[min(len(X) - 1, f + 40 - ff), i]; ev(t, 'pass', X[f - ff, i], what=what, pan_from=ear(t - .6, p0)[1], pan_to=ear(t + .6, p1)[1])
bb = births(2400, 3150); near = []
for i, f in bb.items():
    p = ball(f)[i, 8:11]; d = np.linalg.norm(p - pos[f])
    if d < .5: near.append((d, f / 60, i, p))
near.sort(key=lambda a: a[0]); u2 = []
for d, t, i, p in near:
    if len(u2) < 12 and all(abs(t - u) > .6 for u in u2): u2.append(t); ev(t, 'pass', p, what='ball', pan_from=ear(t, p)[1], pan_to=ear(t, p)[1])
# landing
H = np.fromfile(R + f'cache/{B}/hits.bin', np.float32); H = H[:len(H) // 8 * 8].reshape(-1, 8); H = H[H[:, 0] > 52.7]; bins = np.arange(53., 59.05, .1); cb = np.histogram(H[(H[:, 1] < 2) & (H[:, 2] > .8), 0], bins)[0]; cp = np.histogram(H[(H[:, 1] == 2) & (H[:, 2] > 1.6) & (H[:, 0] < 57), 0], bins)[0]; cnt = np.convolve(np.pad(cb + .5 * cp, 1, 'edge'), [.25, .5, .25], 'valid') * .33; land = [[nn(t + .05), nn(c / .1)] for t, c in zip(bins[:-1], cnt)]        # hits one can hear (balls over .8 m/s, splinters over 1.6), one in three as a sound of its own
st, bu = rig['stool'][:, 1], rig['bucket'][:, 1]
def up(q): return 1 - 2 * (q[:, 1] ** 2 + q[:, 2] ** 2)
dv = np.linalg.norm(np.diff(st[:, :3], axis=0), axis=1); f = np.flatnonzero((dv > 1.5e-3) & (np.arange(len(dv)) > 3170)); fs = int(f[0]) if len(f) else 3240; ev(fs / 60, 'stool', st[fs, :3], loud=-4, dur=.42); 
vz = np.diff(st[:, 2]) * 60; kick = np.r_[0, vz[1:] - vz[:-1]]; hit = [x for x in range(fs + 20, min(fs + 260, len(vz) - 3)) if vz[x - 1] < -.3 and kick[x] + kick[x + 1] > .5 and kick[x] + kick[x + 1] >= max(kick[y] + kick[y + 1] for y in range(x - 6, x + 7))]        # the seat strikes the floor, once and again: every bounce is heard at its own strength
for j, x in enumerate(hit): ev((x + .5) / 60, 'stool', st[x, :3], loud=nn(max(-16, 2 + 20 * math.log10((kick[x] + kick[x + 1]) / max(kick[y] + kick[y + 1] for y in hit)))), dur=.42)
print('stool strikes', [(round((x + .5) / 60, 3), round(float(kick[x] + kick[x + 1]), 2)) for x in hit])
dv = np.linalg.norm(np.diff(bu[:, :3], axis=0), axis=1); f = np.flatnonzero((dv > 3e-4) & (np.arange(len(dv)) > 3170)); nb = 0
for x in f:
    if nb < 4 and (nb == 0 or x / 60 - last > .28): last = x / 60; nb += 1; ev(last, 'bucket', bu[x, :3], loud=-3 * (nb - 1))
gl = [];
for i, a in enumerate(nm):
    if a[0] in 'LF' and S[a]['mass'] > .012: z = X[:, i, 2]; f = np.flatnonzero((z[:-1] < .07) & (np.arange(len(z) - 1) + ff > 3170)); gl.append((ff + f[0], S[a]['mass'], i)) if len(f) else None
gl.sort(); u3 = []
for f, m, i in sorted(gl, key=lambda a: -a[1]):
    t = f / 60
    if len(u3) < 22 and all(abs(t - v) > .035 for v in u3): u3.append(t); ev(t, 'glass_lands', X[f - ff, i], loud=nn(min(3, 8 * math.log10(m / .03))))
f1 = int(56.2 * 60); a, b = ball(f1), ball(min(FN - 1, f1 + 110)); m = min(len(a), len(b)); mv = np.linalg.norm(b[:m, 8:10] - a[:m, 8:10], axis=1); k = [i for i in np.argsort(-mv) if i and np.linalg.norm(a[i, 8:11] - pos[f1]) < 3][:5]
for j, i in enumerate(k): t = 55.4 + j * .45; ev(t, 'stray_ball', ball(int(t * 60))[i, 8:11], dur=nn(1.5 + .2 * j), pan_from=ear(t, ball(int(t * 60))[i, 8:11])[1], pan_to=ear(t + 1.5, ball(int(t * 60) + 90)[i, 8:11])[1])
tap = next((float(l.split()[2]) for l in open(R + f'cache/{B}/burst.txt') if l.startswith('TAP')), 61.0); r0, r1 = ball(int(57.6 * 60))[0, 8:11], ball(int(tap * 60))[0, 8:11]; a, b = ear(57.6, r0), ear(tap, r1); ev(57.6, 'last_roll', dur=nn(tap - 57.6), pan_from=a[1], pan_to=b[1], dist_from=a[0], dist_to=min(a[0], .12)); ev(tap, 'last_tap', r1, dist=.08); ev(tap + .05, 'last_crack', r1, dist=.08, n=1)
# tracks
t = np.arange(FN) / 60; pace = np.clip(gspeed := np.convolve(np.r_[np.diff(arm), 0] * 60, np.ones(5) / 5, 'same') / np.percentile(np.diff(arm[:200]) * 60, 60), 0, 1.4); TR = dict(balls=[], speed=[], load=[], dist=[], behind_glass=[], out=[], timescale=[[geo.RAMP_IN, 1], [geo.RAMP_IN + geo.RAMP_IN_S, geo.SLOW], [geo.RAMP_OUT, geo.SLOW], [geo.RAMP_OUT + geo.RAMP_OUT_S, 1]], landing=land)
for f in range(0, 2341, 6): TR['balls'].append([nn(f / 60), int(n[f])]); TR['speed'].append([nn(f / 60), nn(max(0, pace[f]))])
for f in range(2343, 2401, 3): TR['speed'].append([nn(f / 60), nn(max(0, pace[f]))])        # the arm stands still from the burst on, so does its motor
for f in range(0, 2341, 30):
    b = ball(f); b = b[b[:, 29] > .5, 8:11]; c = pos[f] - [0, 0, Z]; r = math.hypot(c[0], c[1]); inside = r < .2 and 0 < c[2] < .063; TR['dist'].append([nn(f / 60), nn(max(.02, np.sort(np.linalg.norm(b - pos[f], axis=1))[:8].mean()))]); TR['behind_glass'].append([nn(f / 60), 0. if inside or f / 60 < 8 else (.8 if c[2] < 0 else .4)]); TR['out'].append([nn(f / 60), 0. if inside else nn(min(1, .1 + np.linalg.norm(c) / 1.2))])
TR['load'] = [[0, .05], [14, .1], [25, .2], [30, .45], [33, .65], [36, .85], [39, 1]]
E.sort(key=lambda e: e['t']); json.dump(dict(fps=60, length=62.0, events=E, tracks=TR), open(out, 'w'), indent=0); from collections import Counter; print(Counter(e['kind'] for e in E)); print('doublings', [round(v, 3) for v in T], 'tap', tap); print('landing peak per second', max(a[1] for a in land), [(e['kind'], e['t'], e.get('dist')) for e in E if e['kind'] in ('stool', 'bucket', 'lid_breaks', 'wall_tears', 'last_tap')])
