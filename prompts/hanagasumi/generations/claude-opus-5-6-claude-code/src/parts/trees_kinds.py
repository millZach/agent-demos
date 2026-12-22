"""The trees themselves: eight cherries, the old weeping cherry, pines, maples, bamboo, azaleas. Pure numpy; trees.py turns them into Blender objects.
A tree is dict(sk=skeleton, tw=dict(p, R, s, pick) twigs in bloom, ch=dict(...) hanging chains or None)."""
from trees_geo import *

def lobes(rg, H, Rc, rings, off=(0, 0), flat=.42, jit=.12):
    """Blossom clouds: rings = [(count, height share, radius share, size share)]. Returns [(centre, half sizes)]."""
    out = []; a0 = rg.uniform(0, 6.28)
    for n, hz, hr, sz in rings:
        a0 += 1.1
        for k in range(n): a = a0 + 2 * np.pi * (k + rg.uniform(-.22, .22)) / n; r = Rc * hr * rg.uniform(1 - jit, 1 + jit); s = Rc * sz * rg.uniform(.8, 1.2); out.append((np.array([off[0] + r * math.cos(a), off[1] + r * math.sin(a), H * hz * rg.uniform(1 - jit * .5, 1 + jit * .5)]), np.array([s, s * rg.uniform(.75, 1.1), s * flat * rg.uniform(.85, 1.25)])))
    return out
def cloud(rg, lb, dens):
    """Free points in the clouds, more of them near the top skin."""
    out = []
    for c, h in lb: n = max(8, int(dens * h[0] * h[1])); u = unit(rg.normal(0, 1, (n, 3)) + [0, 0, .35]) * rg.random((n, 1)) ** .38; out.append(c + u * h)
    return np.concatenate(out)
def grow(rg, trunk, lb, nlimb, Rt, dens=38, step=.155, kill=.23, tip=.0052, up=.55, warp=(.14, .55), limb_up=.7, stems=None):
    """Trunk points, clouds, number of main limbs -> finished skeleton."""
    sk = Skel(trunk[0]); tops = [sk.path(0, trunk[1:])] if stems is None else [sk.path(0, s) for s in stems]; far = sorted(range(len(lb)), key=lambda i: -np.linalg.norm(lb[i][0][:2] - trunk[-1][:2])); used = []; az = lambda c: math.atan2(c[1] - trunk[-1][1], c[0] - trunk[-1][0])
    for i in far:      # main limbs: outer clouds in different directions
        if len(used) >= nlimb: break
        if all(abs((az(lb[i][0]) - az(lb[j][0]) + np.pi) % (2 * np.pi) - np.pi) > 4.2 / nlimb for j in used):
            used.append(i); c = lb[i][0]; top = min(tops, key=lambda k: np.linalg.norm(sk.P[k][:2] - c[:2])); k0 = top - (rg.integers(0, 3) if len(used) > 1 else 0); d = c - sk.P[k0]; sk.reach(max(k0, 1), c - [0, 0, lb[i][1][2] * .5], step * 1.5, up=limb_up * rg.uniform(.6, 1.3), bend=np.array([-d[1], d[0], 0]) * rg.uniform(-.16, .16))
    for i in sorted([i for i in range(len(lb)) if i not in used], key=lambda i: np.linalg.norm(lb[i][0] - trunk[-1])): c = lb[i][0] - [0, 0, lb[i][1][2] * .5]; sk.reach(sk.nearest(c - [0, 0, .5], 2), c, step * 1.5, up=up * rg.uniform(.2, .8), bend=rg.normal(0, .18, 3))
    sk.fill(cloud(rg, lb, dens), step, kill, 1.5, rg); sk.finish(Rt, tip); return sk.warp(*warp, int(rg.integers(1, 90)))
def twigs(rg, sk, lb, thin=.02, share=.42, size=(.8, 1.2), npick=8, lift=.18, out=.55, ends=True, zmin=1.0):
    """Where the blooming twigs go: on the thin outer branches, reaching out and a little up."""
    i = np.nonzero((sk.r < thin) & (sk.P[:, 2] > zmin) & ((rg.random(len(sk.P)) < share) | (ends & (sk.kids == 0))))[0]; C = np.array([c for c, _ in lb]); H = np.array([h for _, h in lb]); q = (np.linalg.norm((sk.P[i][:, None] - C[None]) / H[None], axis=2)).argmin(1); o = unit((sk.P[i] - C[q]) / H[q]); d = unit(sk.dir[i] * .6 + o * out + rg.normal(0, .38, (len(i), 3)) + [0, 0, lift]); d[:, 2] = np.clip(d[:, 2], -.45, .8)
    return dict(p=sk.P[i], R=frame(d, rg.normal(0, .5, len(i))), s=rg.uniform(*size, len(i)), pick=rg.integers(0, npick, len(i)), node=i)

# name: height, crown radius, trunk height, trunk radius, limbs, lean x, clouds
CHERRY = [
    dict(H=7.6, Rc=4.7, ht=1.75, Rt=.23, n=5, lean=(.25, .1), rings=[(6, .55, .80, .33), (5, .74, .52, .33), (3, .92, .20, .32)]),                 # broad Somei-yoshino
    dict(H=6.3, Rc=5.6, ht=1.5, Rt=.27, n=6, lean=(-.2, .2), rings=[(8, .56, .82, .29), (6, .78, .50, .30), (3, .94, .18, .28)], flat=.34),          # low wide umbrella
    dict(H=8.9, Rc=3.6, ht=2.5, Rt=.20, n=4, lean=(.1, -.2), rings=[(4, .42, .74, .34), (5, .60, .62, .36), (4, .78, .42, .36), (2, .95, .12, .34)], flat=.55, leafy=1),      # upright mountain cherry with bronze leaves
    dict(H=6.9, Rc=4.6, ht=2.0, Rt=.25, n=4, lean=(1.7, .15), rings=[(6, .52, .78, .33), (5, .74, .46, .34), (2, .93, .16, .32)], off=(2.3, 0)),      # leaning out over water
    dict(H=7.3, Rc=4.5, ht=1.9, Rt=.26, n=5, lean=(.0, .0), rings=[(7, .54, .78, .31), (5, .77, .48, .32), (3, .94, .2, .30)], stems=3),            # three stems from one foot
    dict(H=7.0, Rc=3.3, ht=2.6, Rt=.21, n=5, lean=(.3, .2), rings=[(5, .80, .62, .34), (4, .94, .30, .34)], flat=.4, weep=1),                       # small weeping cherry
    dict(H=7.1, Rc=5.0, ht=1.9, Rt=.36, n=4, lean=(-.7, .5), rings=[(5, .50, .84, .30), (5, .72, .55, .30), (2, .95, .2, .30)], warp=(.26, .8), old=1),  # gnarled veteran with gaps
    dict(H=6.6, Rc=3.7, ht=1.6, Rt=.19, n=6, lean=(.0, .2), rings=[(5, .50, .72, .38), (6, .70, .62, .38), (3, .92, .24, .38)], flat=.6, double=1)]      # vase-shaped double cherry, deep pink
def cherry(i):
    q = CHERRY[i]; rg = np.random.default_rng(100 + i); lb = lobes(rg, q['H'], q['Rc'], q['rings'], q.get('off', (0, 0)), q.get('flat', .42)); lx, ly = q['lean']; t = np.linspace(0, 1, 9)[:, None]; w = q.get('warp', (.14, .55)); s = rg.uniform(.08, .2) * (2 if q.get('old') else 1)
    trunk = np.c_[lx * t ** 1.4 + s * np.sin(t * 5), ly * t ** 1.2 + s * np.sin(t * 4 + 1) - s * .84, -.3 + (q['ht'] + .3) * t]; stems = None
    if q.get('stems'): stems = [np.c_[trunk[1:, 0] * 0 + math.cos(a) * (.1 + .75 * t[1:, 0] ** 1.2), math.sin(a) * (.1 + .75 * t[1:, 0] ** 1.2), trunk[1:, 2] * rg.uniform(.85, 1.1)] for a in np.arange(3) * 2.1 + rg.uniform(0, 1)]
    sk = grow(rg, trunk, lb, q['n'], q['Rt'], warp=w, stems=stems, dens=36 if q.get('weep') else 38, limb_up=1.0 if q.get('weep') else .7); T = dict(sk=sk, q=q, tw=None, ch=None, lb=lb)
    if q.get('weep'): T['ch'] = weep(rg, sk, np.nonzero((sk.r < .016) & (sk.P[:, 2] > 3.4))[0], lambda x, y: .5 + 1.3 * rg.random(len(x)), .95, seg=.42, keep=.45); T['tw'] = twigs(rg, sk, lb, share=.50, lift=.05, size=(.6, .85))
    else: T['tw'] = twigs(rg, sk, lb, share=.60)
    return T

def weep(rg, sk, idx, hem, share, seg=.5, keep=.8, kmax=18, centre=(0, 0), out=.5):
    """Hanging twigs: chains of straight pieces that leave the branch outward and bend over to hang. hem(x, y) = lowest height allowed there."""
    idx = idx[rg.random(len(idx)) < share]; n = len(idx); P = sk.P[idx]; r = unit(np.c_[P[:, 0] - centre[0], P[:, 1] - centre[1], np.zeros(n)]); d0 = unit(sk.dir[idx] * .6 + r * out + rg.normal(0, .25, (n, 3))); d0[:, 2] = np.clip(d0[:, 2], -.9, .35); k = np.arange(kmax); b = rg.uniform(.4, 1.1, n)[:, None]; w = 1 - np.exp(-(k[None] + .25) / b); D = unit(d0[:, None] * (1 - w[..., None]) + np.array([0, 0, -1.0]) * w[..., None] + rg.normal(0, .06, (n, kmax, 3)) + np.array([1.0, .1, 0]) * (rg.uniform(-.02, .13, (n, 1, 1)) * w[..., None]))
    J = P[:, None] + np.concatenate([np.zeros((n, 1, 3)), np.cumsum(D * seg, 1)], 1); low = hem(J[:, -1, 0], J[:, -1, 1]); m = np.minimum((J[:, 1:, 2] > low[:, None]).cumprod(1).sum(1), kmax); u = rg.random(n); m = np.round(m * np.where(u < keep, rg.uniform(.82, 1.0, n), rg.uniform(.3, .8, n))).astype(int); ok = (m >= 2) & (D[np.arange(n), np.maximum(m, 1) - 1, 2] < -.72); P, D, m, n = P[ok], D[ok], m[ok], int(ok.sum())      # a twig too short to hang is left out
    R = [frame(D[:, 0], rg.uniform(0, 6.28, n))]
    for j in range(1, kmax): ax = np.cross(D[:, j - 1], D[:, j]); s = np.linalg.norm(ax, axis=1); R.append(rod(ax / np.maximum(s, 1e-9)[:, None], np.arcsin(np.clip(s, 0, 1))) @ R[-1])
    return dict(p=P, D=D, R=np.stack(R, 1), n=m, seg=seg, ph=rg.uniform(0, 6.28, n), pick=rg.integers(0, 6, (n, kmax)))
def chain_static(ch):
    """Rest pose of all chain pieces: positions, rotations, chain number, place along the chain, last-piece flag."""
    n, K = ch['pick'].shape; J = ch['p'][:, None] + np.concatenate([np.zeros((n, 1, 3)), np.cumsum(ch['D'] * ch['seg'], 1)], 1)[:, :-1]; k = np.arange(K)[None]; m = k < ch['n'][:, None]; c, j = np.nonzero(m); return J[m], ch['R'][m], c, j, (j >= ch['n'][c] - 1), ch['pick'][m]

# ---------------------------------------------------------------- the old weeping cherry
def hero(keepout, ground=18.0):
    """Centre (0,0), ground at 0. keepout: [(x, y, radius, lowest height)] for picnic cloths and the camera. Its long limb reaches south over the path."""
    rg = np.random.default_rng(77); lb = []; add = lambda x, y, z, s, f=.42: lb.append((np.array([x, y, z], float), np.array([s, s * rg.uniform(.8, 1.05), s * f])))
    for k, (a, r, z, s) in enumerate([(-68, 13.6, 7.4, 2.5), (-97, 10.4, 8.0, 2.4), (-35, 10.8, 8.4, 2.5), (-128, 11.0, 7.4, 2.6), (-160, 11.6, 7.9, 2.6), (172, 9.4, 9.4, 2.5), (148, 11.4, 7.6, 2.6), (112, 10.8, 8.6, 2.6), (78, 10.2, 7.8, 2.6), (44, 11.2, 8.5, 2.7), (12, 11.6, 7.7, 2.6), (-8, 9.0, 9.9, 2.4), (-63, 18.0, 7.9, 2.2), (-79, 17.2, 7.7, 2.2)]): a = math.radians(a); add(r * math.cos(a), r * math.sin(a), z, s, .36)
    for k in range(9): a = k * 2 * np.pi / 9 + .3; r = rg.uniform(5.6, 7.4); add(r * math.cos(a), r * math.sin(a), rg.uniform(10.6, 12.2), 2.3, .4)
    for x, y, z, s in ((-2.6, 1.0, 14.0, 2.5), (2.4, 2.2, 14.6, 2.4), (.6, -2.6, 13.6, 2.5), (-.2, .3, 15.2, 2.1), (4.2, -2.0, 12.9, 2.2), (-4.4, -2.6, 12.6, 2.2)): add(x, y, z, s, .4)
    t = np.linspace(0, 1, 11)[:, None]; trunk = np.c_[.55 * np.sin(t * 3.6) + .2 * t, .45 * np.sin(t * 2.8 + .6) - .254, -.5 + 4.6 * t]; sk = grow(rg, trunk, lb, 9, 1.02, dens=17, step=.32, kill=.5, tip=.008, up=1.1, warp=(.42, .30), limb_up=1.5)
    def hem(x, y):
        h = 2.1 + 3.4 * rg.random(len(x)) ** 1.6 + 1.2 * L.noise(x / 2.3, y / 2.3, 4)
        extra = .9 * rg.random(len(x)) ** 2
        for kx, ky, kr, kz in keepout: h = np.maximum(h, np.where(np.hypot(x - kx, y - ky) < kr, kz + extra, 0))
        return h
    ch = weep(rg, sk, np.nonzero((sk.r < .032) & (sk.P[:, 2] > 5.2))[0], hem, .72 + .28 * (sk.P[(sk.r < .032) & (sk.P[:, 2] > 5.2), 2] > 10.5), seg=.5, keep=.72, kmax=20, out=.45); tw = twigs(rg, sk, lb, thin=.03, share=.30, lift=.02, size=(.8, 1.15), zmin=5.5)
    return dict(sk=sk, ch=ch, tw=tw, lb=lb, q=dict(H=16, Rc=13))
def hero_trunk(sk):
    """The first metres of the trunk again, fluted and twisted with spreading roots, much finer than the tubes. Returns piece and bark coordinates."""
    ids = [0]; i = 1
    while sk.P[i][2] < 4.6 and sk.main[i] >= 0: ids.append(i); i = sk.main[i]
    P, r = sk.P[ids], sk.r[ids]; n, S = 90, 160; q = np.linspace(0, len(ids) - 1, n); C = np.stack([np.interp(q, np.arange(len(ids)), P[:, c]) for c in range(3)], 1); C[:, 0] = np.convolve(np.pad(C[:, 0], 6, 'edge'), np.ones(13) / 13, 'valid'); C[:, 1] = np.convolve(np.pad(C[:, 1], 6, 'edge'), np.ones(13) / 13, 'valid'); R0 = np.interp(q, np.arange(len(ids)), r); h = (C[:, 2])[:, None]; th = np.linspace(0, 2 * np.pi, S + 1)[:-1][None]; tw = th + .42 * h + .25 * np.sin(h * .9); ct, st = np.cos(tw), np.sin(tw)
    f = 1 + .13 * np.sin(3 * tw + .6) + .09 * np.sin(5 * tw + 2 + .3 * h) + .05 * np.sin(9 * tw + h) + .16 * L.fbm(ct * 1.4 + 5, st * 1.4 + h * .55, 41, 4) + .045 * L.ridged(ct * 5 + 3, st * 5 + h * .9, 47, 3) - .10 * np.exp(-((h - 2.3) / .5) ** 2) * np.maximum(0, np.cos(tw - 4.2)) ** 6 * 3      # an old hollow
    root = np.exp(-np.maximum(h, 0) / .55) * (.55 + .85 * np.maximum(0, np.sin(5 * th + .8 + .3 * np.sin(2 * th))) ** 2 + .3 * np.maximum(0, np.sin(8 * th + 2)) ** 3); R = R0[:, None] * 1.02 * (f + root); R *= np.where(h < 0, 1 + .25 * h, 1); V = np.stack([C[:, :1] + R * np.cos(th), C[:, 1:2] + R * np.sin(th), np.repeat(C[:, 2:], S, 1)], -1); i = np.arange((n - 1) * S).reshape(-1, S); j = np.roll(i, -1, 1); F = np.r_[np.stack([i, j, j + S], -1).reshape(-1, 3), np.stack([i, j + S, i + S], -1).reshape(-1, 3)]
    return piece(V, F, WOOD), np.stack([R * np.cos(th), R * np.sin(th), np.repeat(h, S, 1)], -1).reshape(-1, 3)
def crutches(sk, keepout, line, most=7):
    """Timber props under the heavy limbs: (foot, head) pairs. line = camera path to stay clear of."""
    rg = np.random.default_rng(5); out = []; r = np.hypot(sk.P[:, 0], sk.P[:, 1]); c = np.nonzero((sk.r > .10) & (sk.r < .42) & (r > 4.2) & (r < 11) & (np.abs(sk.dir[:, 2]) < .7) & (sk.P[:, 2] < 9))[0]
    for i in c[np.argsort(-sk.r[c] * (1 + .3 * rg.random(len(c))))]:
        p = sk.P[i]; foot = np.array([p[0] * 1.03 + rg.normal(0, .15), p[1] * 1.03 + rg.normal(0, .15), 0])
        if len(out) >= most or any(np.hypot(*(foot - q[0])[:2]) < 3.4 for q in out) or any(np.hypot(foot[0] - k[0], foot[1] - k[1]) < 2.9 for k in keepout if k[3] < 4) or np.min(np.hypot(line[:, 0] - foot[0], line[:, 1] - foot[1])) < 3 or np.min(np.abs(unit(line[:, :2])[:, 0] * foot[1] - unit(line[:, :2])[:, 1] * foot[0]) + 9 * (line[:, :2] @ foot[:2] < 0)) < 1.6: continue      # not in front of the trunk
        out.append((foot, p - [0, 0, sk.r[i] * .85], sk.dir[i], sk.r[i]))
    return out

# ---------------------------------------------------------------- pines
def tuft(lod, seed):
    """Pine shoots: a twig with brushes of paired needles and a few pale spring candles. Local +X runs outward, +Z up."""
    rg = np.random.default_rng(seed); out = []; mid = []; face = []; ends = [(np.array([.20, 0, .03]), (.55, 0, 1)), (np.array([.13, .09, .03]), (.35, .5, 1)), (np.array([.11, -.09, .02]), (.35, -.5, 1)), (np.array([.05, .05, .02]), (0, .2, 1)), (np.array([.24, .05, .0]), (.9, .3, .7)), (np.array([.22, -.07, .0]), (.9, -.4, .7))]
    for e, d in ends:
        e = e * rg.uniform(.85, 1.2) + rg.normal(0, .01, 3); d = unit(np.array(d, float) + rg.normal(0, .15, 3)); out.append(tube([(0, 0, 0), e * .6 - [0, 0, .01], e], [.005, .004, .003], 3)) if lod < 2 else None; n = (62, 30, 7)[lod]; w = (.0016, .0034, .017)[lod]; R = frame(d)[0]
        a = rg.uniform(0, 6.28, n); b = rg.uniform(.15, 1.25, n); u = np.c_[np.cos(b), np.sin(b) * np.cos(a), np.sin(b) * np.sin(a)] @ R.T; l = rg.uniform(.075, .11, n) * (1.15 if lod == 2 else 1); p = e + d * (rg.uniform(-.045, .012, n))[:, None]; s = unit(np.cross(u, rg.normal(0, 1, (n, 3)))) * w / 2; q = p + u * l[:, None]; V = np.stack([p - s, p + s, q], 1).reshape(-1, 3); g = piece(V, np.arange(3 * n).reshape(-1, 3), LEAF, np.tile([0, 0, 1.0], n)); g[4][:] = np.repeat(rg.random(n), 3); out.append(g); mid.append(e); face.append(d)
        if lod < 2 and rg.random() < .35: out.append(tube([e, e + d * .03, e + (d + [0, 0, .3]) * .055], [.0035, .003, .001], 4, CALYX))
    return dict(piece=join(out), mid=np.array(mid), face=np.array(face))
PINE = [dict(H=9.5, Rc=3.4, Rt=.24, lean=(1.0, .4), lv=6, s=.5), dict(H=7.2, Rc=3.6, Rt=.27, lean=(-1.2, .6), lv=5, s=.9), dict(H=11.5, Rc=2.9, Rt=.22, lean=(.5, -.4), lv=7, s=.35), dict(H=6.0, Rc=4.0, Rt=.28, lean=(3.6, .2), lv=4, s=.8, off=1.0), dict(H=7.8, Rc=3.6, Rt=.25, lean=(2.8, -.3), lv=5, s=.7, off=.7)]
def pine(i):
    """Layered flat pads on a winding trunk; 3 and 4 lean far out along +X."""
    q = PINE[i]; rg = np.random.default_rng(300 + i); t = np.linspace(0, 1, 26)[:, None]; H = q['H']; w = q['s'] * .55; trunk = np.c_[q['lean'][0] * t ** 1.3 + w * np.sin(t * 7.5 + i) * t ** .5, q['lean'][1] * t + w * .8 * np.sin(t * 6 + 2 + i) * t ** .5, -.25 + H * .96 * t]; lb = []
    for k in range(q['lv']):
        f = k / (q['lv'] - 1); z = H * (.36 + .60 * f); c = np.array([np.interp(z, trunk[:, 2], trunk[:, 0]), np.interp(z, trunk[:, 2], trunk[:, 1])]); m = 1 if k == q['lv'] - 1 else (4 if k < 2 else 3); a0 = k * 2.0 + i
        for j in range(m): a = a0 + 2 * np.pi * (j + rg.uniform(-.2, .2)) / m; r = q['Rc'] * (1 - .62 * f) * rg.uniform(.62, 1.0) * (0 if m == 1 else 1); s = q['Rc'] * (.40 - .12 * f) * rg.uniform(.8, 1.2); lb.append((np.array([c[0] + r * math.cos(a) + q.get('off', 0) * (1 - f) * .6, c[1] + r * math.sin(a), z - .10 * r + rg.uniform(-.2, .2)]), np.array([s, s * rg.uniform(.7, 1), s * .20])))
    sk = Skel(trunk[0]); sk.path(0, trunk[1:])
    for c, h in lb: b = c - [0, 0, h[2]]; k = sk.nearest(b - [0, 0, .35], 4); d = b - sk.P[min(k, 25)]; sk.reach(k, b, .2, up=rg.uniform(-.1, .35), bend=rg.normal(0, .16, 3))
    sk.fill(cloud(rg, lb, 74), .14, .18, 1.4, rg, lift=.02); sk.finish(q['Rt'], .006, relax=1); sk.warp(.12, .7, 30 + i); tw = twigs(rg, sk, lb, thin=.022, share=.74, size=(1.15, 1.65), npick=6, lift=.45, out=.35, zmin=1.5); return dict(sk=sk, tw=tw, ch=None, lb=lb, q=q)

# ---------------------------------------------------------------- maples
def palm(l, lod):
    """A maple leaf: seven (or five) pointed fingers."""
    k = (7, 5, 3)[lod]; a = np.linspace(-2.1, 2.1, k) if k > 3 else np.array([-1.1, 0, 1.1]); r = l * np.interp(np.abs(a), [0, 1.1, 2.1], [1, .86, .5]); v = (a[1:] + a[:-1]) / 2; rv = l * .36; T = np.c_[r * np.cos(a), r * np.sin(a), -.22 * r ** 2 / l]; W = np.c_[rv * np.cos(v), rv * np.sin(v), 0 * v + .02 * l]; V = np.r_[[(0, 0, 0)], T, W]; F = []
    for i in range(k):
        if i > 0: F.append((0, 1 + k + i - 1, 1 + i))
        if i < k - 1: F.append((0, 1 + i, 1 + k + i))
    return piece(V, F, LEAF, np.r_[0, np.ones(k), np.full(k - 1, .4)])
def leaf_spray(lod, seed, length=.5):
    rg = np.random.default_rng(seed); out, P, D = [], [], []; t = np.linspace(0, 1, 6)[:, None]; main = np.c_[t * length, .05 * np.sin(t * 3) * rg.choice([-1, 1]), -.10 * t ** 2 * length]; tw = [main]
    for j in range(5): f = .12 + .16 * j; p = main[int(f * 5)] * (1 - (f * 5) % 1) + main[min(int(f * 5) + 1, 5)] * ((f * 5) % 1); a = (-1) ** j * rg.uniform(.6, 1.0); l = length * rg.uniform(.35, .55) * (1.15 - .6 * f); tw.append(p + np.array([math.cos(a), math.sin(a), rg.uniform(-.1, .12)]) * l * np.linspace(0, 1, 4)[:, None])
    for q in tw:
        if lod < 2: out.append(tube(q, np.linspace(.003, .001, len(q)), 3))
        ln = np.linspace(0, 1, len(q)); m = max(2, int(np.linalg.norm(q[-1] - q[0]) / .052))
        for f in np.linspace(.18, 1, m):
            p = np.array([np.interp(f, ln, q[:, c]) for c in range(3)]); d = unit(q[-1] - q[0]); y = np.array([-d[1], d[0], 0])
            for sd in ((-1, 1) if f < 1 else (0,)): u = unit(d * (.55 if sd else 1) + y * sd + rg.normal(0, .25, 3) + [0, 0, -.22]); P.append(p + u * .02); D.append(u)
    P, D = np.array(P), np.array(D); n = len(P); R = frame(D, rg.normal(0, .42, n)); out.append(bake(palm(.041, lod), R, P, rg.uniform(.75, 1.25, n), rg.random(n))); return dict(piece=join(out), mid=P + D * .02, face=R[:, :, 2])
MAPLE = [dict(H=6.4, Rc=3.7, ht=1.3, Rt=.17, n=5, lean=(.3, .2), rings=[(6, .46, .78, .34), (5, .68, .56, .34), (3, .90, .22, .32)]), dict(H=5.4, Rc=4.2, ht=1.0, Rt=.18, n=5, lean=(-.4, .3), rings=[(6, .44, .80, .33), (5, .70, .50, .34), (2, .92, .18, .32)]), dict(H=7.6, Rc=3.4, ht=1.7, Rt=.18, n=4, lean=(.2, -.3), rings=[(5, .42, .76, .35), (5, .60, .62, .35), (4, .78, .42, .34), (2, .94, .12, .32)])]
def maple(i):
    q = MAPLE[i]; rg = np.random.default_rng(400 + i); lb = lobes(rg, q['H'], q['Rc'], q['rings'], flat=.24); t = np.linspace(0, 1, 7)[:, None]; trunk = np.c_[q['lean'][0] * t + .1 * np.sin(5 * t), q['lean'][1] * t, -.25 + (q['ht'] + .25) * t]; sk = grow(rg, trunk, lb, q['n'], q['Rt'], dens=42, limb_up=.9, warp=(.16, .6)); return dict(sk=sk, tw=twigs(rg, sk, lb, share=.92, npick=6, lift=.02, out=.7, size=(1.05, 1.55)), ch=None, lb=lb, q=q)

# ---------------------------------------------------------------- bamboo and azaleas, baked whole
def bamboo(i, lod):
    """A clump of tall canes that bow at the top, with drooping leaf sprays. Returns piece and bark coordinates."""
    rg = np.random.default_rng(500 + i); out, bk = [], []; n = (22, 17, 26)[i]; sp = (3, 2, 1)[lod]; L0 = leaf(1.0, .22, .2, .35, n=1); P, D = [], []
    for k in range(n):
        a, r = rg.uniform(0, 6.28), 1.15 * math.sqrt(rg.random()); b = np.array([r * math.cos(a), r * math.sin(a), -.2]); h = rg.uniform(7.0, 11.0) * (1 - .12 * r); o = a + rg.normal(0, .5); bow = rg.uniform(.9, 2.6); t = np.linspace(0, 1, (25, 14, 8)[lod])[:, None]; C = b + np.c_[np.c_[np.cos(o) * bow * t ** 2.6, np.sin(o) * bow * t ** 2.6], h * (t - .10 * bow / 2 * t ** 4)]; rad = rg.uniform(.028, .045); q = tube(C, rad * (1 - .82 * t[:, 0] ** 1.6), (9, 6, 3)[lod], WOOD, t[:, 0].repeat((9, 6, 3)[lod])); q[4][:] = rg.random(); out.append(q); bk.append(np.c_[np.zeros((len(q[0]), 2)), (t * h).repeat((9, 6, 3)[lod], 0)])
        for f in np.arange(.34, 1.0, (.022, .026, .05)[lod]):
            p = np.array([np.interp(f, t[:, 0], C[:, c]) for c in range(3)]); a = rg.uniform(0, 6.28); l = rg.uniform(.45, 1.15) * (1.2 - .5 * f); tip = p + np.array([math.cos(a) * l, math.sin(a) * l, .22 * l]); m = (54, 36, 15)[lod]; u = rg.random(m) ** .6; q = p + (tip - p) * u[:, None] - np.array([0, 0, .35]) * (u ** 2 * l)[:, None]; P.append(q); D.append(np.tile([math.cos(a), math.sin(a), -.35], (m, 1)) + rg.normal(0, .6, (m, 3)))
            if lod == 0: out.append(tube([p, (p + tip) / 2 - [0, 0, .04 * l], tip - [0, 0, .35 * l]], [.005, .003, .0015], 3)); out[-1][4][:] = .5; bk.append(np.zeros((9, 3)))
    P, D = np.concatenate(P), np.concatenate(D); m = len(P); q = bake(L0, frame(D, rg.normal(0, .6, m)), P, rg.uniform(.13, .23, m) * (1, 1.35, 2.2)[lod], rg.random(m)); bk.append(np.zeros((len(q[0]), 3))); return join(out + [q]), np.concatenate(bk)
def azalea(i, lod, bloom):
    """A clipped mound of small leaves; bloom = share of its skin in flower."""
    rg = np.random.default_rng(600 + i); n = (15000, 4200, 900)[lod]; h = (.86, .70, 1.0)[i]; rx, ry = ((1.0, .86), (1.25, 1.0), (.9, .85))[i]; a = rg.uniform(0, 6.28, n); c = rg.random(n) ** .9; u = np.c_[np.sqrt(1 - c ** 2) * np.cos(a), np.sqrt(1 - c ** 2) * np.sin(a), c]; f = lambda u: (1 + .085 * L.fbm(u[:, 0] * 2.2 + i * 7, u[:, 1] * 2.2 + u[:, 2], 61, 3))[:, None]; e = lambda u: np.sign(u) * np.abs(u) ** .82; P = e(u) * [rx, ry, h] * f(u) * (1 - .10 * rg.random((n, 1)) ** 2.5) + [0, 0, .02]; N = unit(u / [rx, ry, h])
    q = [bake(leaf(1.0, .46, .22, .2, n=(2, 1, 1)[lod]), frame(unit(N * .75 + rg.normal(0, .6, (n, 3))), rg.uniform(0, 6.28, n)), P, rg.uniform(.022, .034, n) * (1, 1.75, 3.6)[lod], rg.random(n))]; t = np.linspace(0, np.pi / 2, 8); g = np.linspace(0, 2 * np.pi, 21)[:-1]; U = np.stack([np.cos(t)[:, None] * np.cos(g), np.cos(t)[:, None] * np.sin(g), np.repeat(np.sin(t)[:, None], 20, 1)], -1).reshape(-1, 3); k = np.arange(7 * 20).reshape(-1, 20); j = np.roll(k, -1, 1); q.append(piece(e(U) * [rx, ry, h] * .90 * f(U), np.r_[np.stack([k, j, j + 20], -1).reshape(-1, 3), np.stack([k, j + 20, k + 20], -1).reshape(-1, 3)], CALYX, 0))      # dark twiggy heart
    if bloom:
        m = int((2600, 1500, 420)[lod] * bloom); w = rg.random(n); w = np.argsort(L.fbm(P[:, 0] * 2.4 + 9 * i, P[:, 1] * 2.4 + P[:, 2] * 2, 71, 3) + .8 * rg.random(n))[-m:] if m < n else np.arange(n); FL = [flower(min(lod + 1, 2), np.random.default_rng(9 + j), size=.021, stalk=.01, wide=1.6)[0] for j in range(3)]; pk = rg.integers(0, 3, len(w)); Q = frame(unit(N[w] + rg.normal(0, .35, (len(w), 3))), rg.uniform(0, 6.28, len(w)))[:, :, [1, 2, 0]]
        for j in range(3): q.append(bake(FL[j], Q[pk == j], P[w][pk == j] + N[w][pk == j] * .022, rg.uniform(.85, 1.2, (pk == j).sum()) * (1, 1.25, 2.2)[lod], rg.random((pk == j).sum())))
    return join(q)
