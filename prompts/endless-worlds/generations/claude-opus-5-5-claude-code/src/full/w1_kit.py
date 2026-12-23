"""World 1 helper: buildings in metres (houses, towers, churches, palaces, mills, bridges)."""
from w1_props import *

# ---------------------------------------------------------------- roofs
def tile_plane(g, Lx, S, vmax=None, vmin=None, sp=.36, course=.55, mat='tile', M=None, t=None, old=None):
    """Barrel tiles on a slope: x along the eave 0..Lx, y up the slope 0..S, z out of it."""
    nc = max(3, int(round(Lx / sp))); sp = Lx / nc; nr = max(2, int(round(S / course))); course = S / nr
    u = np.r_[(np.arange(nc)[:, None] + np.array([0, .18, .5, .82])).ravel() * sp, Lx]; hx = np.r_[np.tile([0, .07, .115, .07], nc), 0]; v, dz = [], []
    for k in range(nr): v += [k * course - .05, (k + 1) * course - .06]; dz += [.055, .0]
    U, Vv = np.meshgrid(u, np.array(v)); Z = hx[None] + np.array(dz)[:, None] + .02
    if old is not None: Vv, Z, gone, new = worn_rows(U, Vv, Z, Lx, S, nc, nr, old)
    if vmax is not None: Vv = np.minimum(Vv, np.maximum(vmax(u), 0)[None])
    if vmin is not None: Vv = np.maximum(Vv, np.maximum(vmin(u), -.05)[None])
    V, F = grid(np.stack([U, Vv, Z], -1)); F = F[0]; a, b = U.shape
    row = np.repeat(np.arange(a - 1) // 2, b - 1); col = np.tile(np.arange(b - 1) // 4, a - 1); r = g.rng.random((nr + 1, nc + 1))[row, col]
    if old is not None: r = np.where(new[np.minimum(row, nr - 1), np.minimum(col, nc - 1)], .84 + .13 * r, r)
    p = V[F]; keep = np.abs(p[:, 0, 1] - p[:, 3, 1]) + np.abs(p[:, 1, 1] - p[:, 2, 1]) + (np.arange(len(F)) // (b - 1) % 2) * .01 > 1e-4
    if old is not None:      # under the missing tiles: boards and battens
        keep &= ~gone[np.minimum(row, nr - 1), np.minimum(col, nc - 1)]; i, j = np.nonzero(gone); lim = (lambda q: S + 0 * q) if vmax is None else vmax
        for a_, b_ in zip(i, j):
            x0, x1, y0, y1 = b_ * sp, (b_ + 1) * sp, a_ * course - .04, (a_ + 1) * course - .04
            if y1 < lim(np.array([x0, x1])).min(): g.add(box(x0, x1, y0, y1, -.03, .0), 'dark' if (a_ + b_) % 3 else 'wood', M, t); g.add(box(x0, x1, y0 + .2, y0 + .27, .0, .05), 'wood', M, t)
    g.add((V, [F[keep]]), mat, M, t, rnd=r[keep])
def worn_rows(U, Vv, Z, Lx, S, nc, nr, seed):
    """What a century does to a tiled slope: rows that wander, a sag, tiles gone in a few places and patches of newer ones."""
    rng = np.random.default_rng(seed); row = (np.arange(U.shape[0]) // 2)[:, None]; k = np.clip(Vv / S, 0, 1); Vv = Vv + .16 * (vnoise(U * .55, row * .31 + 5, seed) - .5) + .07 * (vnoise(U / Lx * nc * .9, row * 1.7, seed + 1) - .5); Z = Z - .16 * np.sin(math.pi * np.clip(U / Lx, 0, 1)) * np.sin(math.pi * k) + .10 * (vnoise(U * .4, Vv * .4, seed + 2) - .5) + .05 * (vnoise(U / Lx * nc * .9, row * 1.3, seed + 3) - .5)
    J, I = np.meshgrid(np.arange(nc), np.arange(nr)); gone = rng.random((nr, nc)) < .006; new = np.zeros((nr, nc), bool); e = vnoise(J * .9, I * .9, seed + 4) * .8
    for _ in range(int(rng.integers(0, 3))): a, b = rng.uniform(.2, .8) * nc, rng.uniform(.15, .75) * nr; gone |= np.hypot((J - a) / rng.uniform(1.6, 3.2), (I - b) / rng.uniform(1.0, 2.0)) + e < 1.0
    for _ in range(int(rng.integers(1, 4))): a, b = rng.uniform(.1, .9) * nc, rng.uniform(.1, .9) * nr; new |= (np.abs(J - a) < rng.uniform(2, 5)) & (np.abs(I - b) < rng.uniform(1.0, 2.6)) & (e < .62)
    return Vv, Z, gone, new
def ridge_line(g, a, b, r=.15, mat='tile'):
    a, b = np.asarray(a, float), np.asarray(b, float); n = max(3, int(np.linalg.norm(b - a) / .5) * 2 + 1); k = np.linspace(0, 1, n)[:, None]
    g.add(tube(a + (b - a) * k, np.where(np.arange(n) % 2, r * .84, r), 6, caps=True), mat, rnd='each')
def slope(D, H): S = math.hypot(D, H); c, s = D / S, H / S; return S, np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def roof_hip(g, w, d, z, rise, over=.45, hip=None, mat='tile', wall='lime', old=None):
    """Hipped roof on a w x d plan (ridge along the longer side). hip = run of the end slopes (0 = gable)."""
    turn = d > w; M0 = rotz(math.pi / 2) if turn else np.eye(3); w, d = (d, w) if turn else (w, d); W2, D2 = w / 2 + over, d / 2 + over; hip = D2 if hip is None else hip; hip = min(hip, W2 - .05)
    zz = z - over * rise / (d / 2); H = rise + z - zz; S, Ms = slope(D2, H); f = (lambda u: S * np.minimum(1, np.minimum(u, 2 * W2 - u) / hip)) if hip > .1 else None
    for sg in (0, 1): A = M0 @ rotz(math.pi * sg); tile_plane(g, 2 * W2, S, f, M=A @ Ms, t=A @ [-W2, -D2, 0] + [0, 0, zz], mat=mat, old=None if old is None else old * 10 + sg)
    r = W2 - hip
    if hip > .1:
        S2, M2 = slope(hip, H)
        for sg in (1, -1):
            A = M0 @ rotz(math.pi / 2 * sg); tile_plane(g, 2 * D2, S2, lambda u: S2 * np.minimum(1, np.minimum(u, 2 * D2 - u) / D2), M=A @ M2, t=A @ [-D2, -W2, 0] + [0, 0, zz], mat=mat, old=None if old is None else old * 10 + 5 + sg)
            for q in (1, -1): ridge_line(g, M0 @ [sg * r, 0, 0] + [0, 0, zz + H + .08], M0 @ [sg * W2, q * D2, 0] + [0, 0, zz + .1], mat=mat)
    else:
        for sg in (1, -1):      # gable ends
            V = np.array([[sg * w / 2, -d / 2, z - .02], [sg * w / 2, d / 2, z - .02], [sg * w / 2, 0, z + rise - .02]]); g.add((V, [np.array([[0, 1, 2]] if sg > 0 else [[0, 2, 1]])]), wall, M0, rnd=.5)
            g.add(ball(.28, 8, 4, (.3, 1, 1)), 'dark', M0, M0 @ [sg * w / 2, 0, z + rise * .55])
            for q in (1, -1): g.add(tube([[sg * (W2 - .06), q * D2, zz - .06], [sg * (W2 - .06), 0, zz + H - .06]], .09, 4), 'wood', M0)
    if r > .05: ridge_line(g, M0 @ [-r, 0, 0] + [0, 0, zz + H + .08], M0 @ [r, 0, 0] + [0, 0, zz + H + .08], mat=mat)
    V = np.array([[-W2, -D2, zz - .05], [W2, -D2, zz - .05], [W2, D2, zz - .05], [-W2, D2, zz - .05]]); g.add((V, [np.array([[0, 3, 2, 1]])]), 'wood', M0)
    for x in np.arange(-w / 2 + .3, w / 2, .7):
        for q in (1, -1): g.add(box(x - .05, x + .05, min(q * d / 2, q * D2), max(q * d / 2, q * D2), zz - .16, zz - .04), 'wood', M0)
    return zz + H
def chimney(g, x, y, z, h, rng):
    s = rng.uniform(.55, .8); g.add(cbox(x - s / 2, x + s / 2, y - s / 2, y + s / 2, z - 1.5, z + h, .04), 'lime'); g.add(cbox(x - s * .62, x + s * .62, y - s * .62, y + s * .62, z + h, z + h + .14, .03), 'trim')
    for k in (-.15, .15): g.add(cyl(.12, z + h + .1, z + h + .55, 7, .1), 'tile', t=[x + k, y, 0])
    return np.array([x, y, z + h + .6])

# ---------------------------------------------------------------- wall parts, on a wall whose front is y=0, facing -y
def flat(x0, x1, z0, z1, y=0.0): return np.array([[x0, y, z0], [x1, y, z0], [x1, y, z1], [x0, y, z1]], float), [np.array([[0, 1, 2, 3]])]
def window(g, x, z, w, h, rng, st, shutters=True, sill=True):
    """Everything in and round one opening; the wall itself has the hole."""
    L, Rr = outline(st['win'], w, h, 5); L, Rr = L + [x, z], Rr + [x, z]; D = .28
    g.add(reveal(L, Rr, 0, D), st['mat'], rnd=.5); g.add(pane(L, Rr, D), 'glass'); g.add(trim(L, Rr, [(-.07, D), (-.07, D - .07), (0, D - .07)]), 'paintw', rnd=st['r1'])
    g.add(bar(x, D - .03, z + h / 2, .05, .05, h), 'paintw', rnd=st['r1']); g.add(bar(x, D - .03, z + h * .62, w, .05, .05), 'paintw', rnd=st['r1'])
    if st['trim']: g.add(trim(L, Rr, [(0, 0), (0, -.05), (.05, -.08), (.16, -.07), (.18, 0)]), 'trim')
    if sill: g.add(cbox(x - w / 2 - .18, x + w / 2 + .18, -.14, .06, z - .12, z, .02), 'trim')
    if shutters and st['shut']:
        for sg in (-1, 1):
            a = rng.choice([0, 0, .25, .8]); sw = w / 2; M = rotz(-sg * a); hh = h * (1 if st['win'] == 'rect' else .8); p = [x + sg * (w / 2 + .02), 0, z]; x0, x1 = (0, sw) if sg > 0 else (-sw, 0)
            g.add(box(x0, x1, -.07, -.03, 0, hh), 'paint', M, p, rnd=st['r1'])
            for zz in np.linspace(.08, hh - .12, 7): g.add(box(x0 + .06, x1 - .06, -.095, -.07, zz, zz + .07 * hh), 'paint', M, p, rnd=st['r1'])
    if rng.random() < st['flower']:
        g.add(box(x - w / 2, x + w / 2, -.34, -.1, z - .02, z + .18), 'wood'); leaves(g, [x, -.22, z + .24], (w * .5, .16, .16), 40, .1, 'leaf', rng); leaves(g, [x, -.26, z + .3], (w * .45, .14, .12), 14, .08, 'bloom', rng)
def door(g, x, w, h, rng, st):
    L, Rr = outline('round' if st['win'] != 'rect' else 'rect', w, h, 7); L, Rr = L + [x, 0], Rr + [x, 0]
    g.add(reveal(L, Rr, 0, .35), st['mat'], rnd=.5); g.add(pane(L, Rr, .35), 'paint', rnd=st['r2']); g.add(trim(L, Rr, [(0, .02), (0, -.1), (.08, -.13), (.24, -.1), (.26, 0)]), 'trim')
    for k in np.linspace(-.36, .36, 4): g.add(box(x + k * w - .02, x + k * w + .02, .31, .35, .1, h * .8), 'dark')
    g.add(cbox(x - w / 2 - .3, x + w / 2 + .3, -.5, .3, -.5, .15, .03), 'trim')
def rail(g, P, h=1.0, mat='iron', step=.16, r=.018):
    P = np.asarray(P, float); g.add(tube(P + [0, 0, h], .035, 4), mat); g.add(tube(P + [0, 0, .1], .02, 4), mat); q = []
    for a, b in zip(P[:-1], P[1:]): n = max(1, int(np.linalg.norm(b - a) / step)); q.append(a + (b - a) * (np.arange(n) / n)[:, None])
    g.many(Geo().add(box(-r, r, -r, r, 0, h), mat), np.concatenate(q))
def balustrade(g, a, b, h=1.0, mat='trim', step=.42, big=3.4):
    """Stone balustrade with turned posts."""
    a, b = np.asarray(a, float), np.asarray(b, float); L = np.linalg.norm((b - a)[:2]); ang = math.atan2(b[1] - a[1], b[0] - a[0]); n = max(2, int(L / step)); k = h / 1.0
    for z in (h, .06 * k): g.add(tube([a + [0, 0, z], b + [0, 0, z]], .12 * k, 4), mat)
    g.many(Geo().add(lathe([(.05 * k, .1 * k), (.1 * k, .3 * k), (.045 * k, .6 * k), (.08 * k, h - .08 * k)], 6), mat), a + (b - a) * ((np.arange(n) + .5) / n)[:, None])
    m = max(1, int(L / big)); g.many(Geo().add(cbox(-.16 * k, .16 * k, -.16 * k, .16 * k, 0, h + .16 * k, .03 * k), mat), a + (b - a) * (np.arange(m + 1) / m)[:, None], np.full(m + 1, ang))
def balcony(g, x, z, w, dp=1.1, mat='iron'):
    g.add(cbox(x - w / 2, x + w / 2, -dp, .05, z - .14, z, .03), 'trim')
    for sx in (-1, 1): g.add(prism(np.array([[0, 0], [dp * .8, 0], [dp * .7, .16], [0, .6]]), -.09, .09), 'trim', np.array([[0, 0, 1], [-1, 0, 0], [0, -1, 0]], float), [x + sx * w * .36, 0, z - .14])
    rail(g, [[x - w / 2 + .05, 0, z], [x - w / 2 + .05, -dp + .06, z], [x + w / 2 - .05, -dp + .06, z], [x + w / 2 - .05, 0, z]], 1.0, mat)

def facade(g, L, levels, st, rng, M, t, main=False):
    """One outside wall, L long, with levels [(z0, z1)...]."""
    f = Geo(int(rng.integers(1 << 30))); nc = max(1, int(round(L / rng.uniform(2.3, 2.9)))); cw = L / nc; dcol = rng.integers(nc) if main else -1
    for k, (z0, z1) in enumerate(levels):
        H = z1 - z0; w0, h0 = min(cw * .48, st['ww'] * (1 if k else 1.1)), min(H * .62, st['wh'] * (1 - .08 * max(k - 1, 0)))
        for c in range(nc):
            x = -L / 2 + (c + .5) * cw; a, b = x - cw / 2, x + cw / 2; p = rng.random()
            if k == 0 and c == dcol:
                w, h = min(1.5, cw * .6), 2.5; LL, RR = outline('round' if st['win'] != 'rect' else 'rect', w, h, 7); f.add(hole_wall(a, b, z0, z1, LL + [x, 0], RR + [x, 0]), st['mat'], rnd=.5); door(f, x, w, h, rng, st); continue
            if k == 0 and main and st['shop'] and p < .75:
                w, h = cw * .78, min(H * .82, 2.8); LL, RR = outline(st['arch'], w, h, 8); LL, RR = LL + [x, 0], RR + [x, 0]; f.add(hole_wall(a, b, z0, z1, LL, RR), st['mat'], rnd=.5); f.add(reveal(LL, RR, 0, .9), st['mat'], rnd=.5); f.add(pane(LL, RR, .9), 'glass', rnd=.93)
                f.add(trim(LL, RR, [(0, 0), (0, -.07), (.2, -.09), (.22, 0)]), 'trim'); f.add(box(x - w * .38, x + w * .38, -.5, .3, .6, .85), 'wood')
                for q in range(7): f.add(ball(.13, 6, 4), 'goods', t=[x + rng.uniform(-.35, .35) * w, rng.uniform(-.42, .2), .95])
                if rng.random() < .65: awning(f, x, z0 + h + .28, cw * .96, rng.uniform(1.3, 2.0), rng)
                continue
            if p > (st['dens'] if k else .62): f.add(flat(a, b, z0, z1), st['mat'], rnd=.5); continue
            balc = k > 0 and main and rng.random() < st['balc']; h = min(H * .78, 2.3) if balc else h0; zb = z0 + .02 if balc else z0 + max(.85, (H - h) * .5) + (.3 if k == 0 else 0); h = min(h, z1 - zb - .25)
            LL, RR = outline(st['win'], w0, h, 5); f.add(hole_wall(a, b, z0, z1, LL + [x, zb], RR + [x, zb]), st['mat'], rnd=.5); window(f, x, zb, w0, h, rng, st, shutters=cw > w0 * 2.02 + .1, sill=not balc)
            if balc: balcony(f, x, z0, min(cw * .95, w0 + 1.3))
            elif k and rng.random() < .10: awning(f, x, zb + h + .2, w0 + .5, .9, rng)
        if k and st['belt']: f.add(box(-L / 2, L / 2, -.07, .02, z0 - .09, z0 + .09), 'trim')
    if st['quoin']:
        for sx in (-1, 1):
            for j, z in enumerate(np.arange(0, levels[-1][1] - .4, .42)): q = .55 if j % 2 else .34; e = sorted((sx * (L / 2 + .035), sx * (L / 2 - q))); f.add(cbox(e[0], e[1], -.035, .1, z, z + .4, .02), 'trim')
    f.add(flat(-L / 2, L / 2, -3, 0), st['mat'], rnd=.5)
    if rng.random() < .5: x = rng.choice([-1, 1]) * (L / 2 - .2); f.add(tube([[x, -.08, levels[-1][1]], [x, -.08, 0]], .05, 5), 'iron')
    g.put(f, M, t)
def walls(g, w, d, lv, st, rng, t=(0, 0, 0), main=(0,)):
    for k, (a, D, Lw) in enumerate(((0, d, w), (math.pi / 2, w, d), (math.pi, d, w), (-math.pi / 2, w, d))): M = rotz(a); facade(g, Lw, lv, st, rng, M, M @ [0, -D / 2, 0] + np.asarray(t, float), main=k in main)

def house(seed, w, d, ns, roof='hip', mat='lime', shop=False, win=None, old=None):
    """A complete house on a w x d plan, ns storeys, front to -y."""
    rng = np.random.default_rng(seed); g = Geo(seed + 1)
    st = dict(mat=mat, win=win or str(rng.choice(['rect', 'rect', 'round', 'point'])), arch=str(rng.choice(['round', 'point'])), trim=rng.random() < .65, shut=rng.random() < .6, belt=rng.random() < .5, quoin=mat == 'lime' and rng.random() < .55, flower=rng.choice([0, .1, .3]),
              dens=rng.uniform(.66, .92), balc=rng.choice([0, .12, .3]), shop=shop, ww=rng.uniform(.95, 1.25), wh=rng.uniform(1.4, 1.75), r1=rng.random(), r2=rng.random())
    z, lv = 0.0, []
    for k in range(ns): h = (3.5 if shop else 3.2) if k == 0 else rng.uniform(2.8, 3.1); lv.append((z, z + h)); z += h
    walls(g, w, d, lv, st, rng, main=(0, 2) if shop else (0,)); tops = []
    if roof in ('hip', 'gable'):
        g.add(mould(rect(w, d), [(0, z - .45), (.06, z - .42), (.1, z - .25), (.28, z - .08), (.3, z), (0, z + .02)]), 'trim'); s = min(w, d); rise = s * rng.uniform(.24, .34); roof_hip(g, w, d, z, rise, hip=None if roof == 'hip' else 0, wall=mat, old=old); g.rise = rise
        tops.append(chimney(g, w * rng.uniform(-.3, .3), d * rng.uniform(.12, .25), z + rise * .6, rise * .4 + 1.2, rng))
        if rng.random() < .5: chimney(g, w * rng.uniform(-.3, .3), -d * rng.uniform(.12, .25), z + rise * .6, rise * .4 + 1.0, rng)
        if rng.random() < .45 and s > 7 and w >= d:      # dormer
            dz = z + rise * .25; y = -d / 2 * .72; g.add(box(-.7, .7, y - .6, y + 2, dz - .4, dz + 1.3), mat, rnd=.5); g.add(bar(0, y - .61, dz + .55, .7, .06, .9), 'glass'); g.add(trim(*outline('rect', .7, .9), [(0, 0), (0, -.08), (.1, -.08), (.1, 0)]), 'paintw', t=[0, y - .6, dz + .1])
            for q in (1, -1): V = np.array([[0, y - .85, dz + 1.9], [0, y + 2.4, dz + 1.9], [q * 1.0, y + 2.4, dz + 1.2], [q * 1.0, y - .85, dz + 1.2]]); g.add((V, [np.array([[0, 1, 2, 3]])]), 'tile'); g.add((V + [0, 0, .1], [np.array([[0, 1, 2, 3]])]), 'tile')
            g.add((np.array([[-.7, y - .6, dz + 1.3], [.7, y - .6, dz + 1.3], [0, y - .6, dz + 1.85]]), [np.array([[0, 1, 2]])]), mat, rnd=.5)
    else:      # flat roof terrace with a parapet and the things people keep up there
        p = .95; g.add(mould(rect(w, d), [(0, z - .05), (.1, z), (.1, z + .14), (0, z + .16), (0, z + p), (.07, z + p), (.07, z + p + .12), (-.3, z + p + .12), (-.3, z + p), (-.25, z + p), (-.25, z)]), mat, rnd=.5); g.add(prism(rect(w - .4, d - .4), z - .1, z + .02), 'terrace')
        for _ in range(2): a = rng.uniform(-.2, .2); rw, rl = rng.uniform(1.0, 1.5), rng.uniform(1.8, 2.8); c = [rng.uniform(-.2, .15) * w, rng.uniform(-.28, .05) * d, z + .03]; k = 8; u, v = np.meshgrid(np.linspace(-rw / 2, rw / 2, 4), np.linspace(-rl / 2, rl / 2, k + 1)); g.add(grid(np.stack([u, v, .03 + .015 * np.sin(v * 5)], -1)), 'cloth', rotz(a), c, rnd=np.where(np.repeat(np.arange(k), 3) % 3 == 0, .02, rng.random()))
        s0 = np.array([-w * .02, -d * .30, z]); q = np.array([[-1.5, -1.0, 2.3], [1.5, -1.1, 2.0], [1.4, 1.1, 2.4], [-1.4, 1.0, 1.9]]); [g.add(rod([*(s0 + e * [1, 1, 0])], [*(s0 + e)], .045, 4), 'wood') for e in q]; t = np.linspace(0, 1, 6); u, v = np.meshgrid(t, t); cv = (q[0][None, None] * ((1 - u) * (1 - v))[..., None] + q[1][None, None] * (u * (1 - v))[..., None] + q[2][None, None] * (u * v)[..., None] + q[3][None, None] * ((1 - u) * v)[..., None]) - (.35 * 16 * u * (1 - u) * v * (1 - v))[..., None] * [0, 0, 1]; g.add(grid(cv), 'cloth', t=s0)
        g.add(cyl(.5, z + .45, z + .52, 12), 'wood', t=[s0[0], s0[1], 0]); g.add(cyl(.05, z, z + .46, 5), 'wood', t=[s0[0], s0[1], 0]); [g.add(cyl(.2, z, z + .34, 8), 'straw', t=[s0[0] + .85 * math.cos(b), s0[1] + .85 * math.sin(b), 0]) for b in (.4, 2.2, 4.1)]
        for e in np.arange(-w / 2 + 1.2, w / 2 - 1.0, 1.7): g.add(cbox(e - .55, e + .55, -d / 2 + .42, -d / 2 + .82, z, z + .42, .03), 'tile', rnd=rng.random()); leaves(g, [e, -d / 2 + .62, z + .68], (.6, .28, .34), 40, .17, str(rng.choice(['leaf', 'leafd', 'bloom', 'olive'])), rng)
        x, y = w / 2 - 1.5, d / 2 - 1.5; g.add(cbox(x - 1.2, x + 1.2, y - 1.2, y + 1.2, z, z + 2.4, .05), mat, rnd=.5); g.add(bar(x, y - 1.22, z + 1.0, .9, .05, 1.9), 'paint', rnd=st['r2'])
        if roof == 'dome':
            r = min(w, d) * .3; c = [-w * .1, -d * .05, 0]; g.add(cyl(r * 1.08, z, z + .9, 20), mat, rnd=.5, t=c); q = np.linspace(0, math.pi / 2, 9); g.add(lathe(np.c_[np.maximum(np.cos(q), 1e-4) * r, z + .9 + np.sin(q) * r * .92], 24), 'lime', rnd=.2, t=c); g.add(lathe([(.08, 0), (.16, .3), (.02, .9)], 6), 'brass', t=[c[0], c[1], z + .85 + r * .92])
        else:
            for q in range(2):
                a = np.array([-w / 2 + .6, -d / 2 + 1.2 + q * 1.6, z]); b = a + [w * .6, 0, 0]; laundry(g, a + [0, 0, 1.9], b + [0, 0, 1.9], rng); [g.add(rod(e, e + [0, 0, 1.95], .05, 4), 'wood') for e in (a, b)]
            px, py = -w / 2 + 1.6, d / 2 - 1.6      # pergola
            for i in (-1.1, 1.1):
                for j in (-1.1, 1.1): g.add(box(px + i - .06, px + i + .06, py + j - .06, py + j + .06, z, z + 2.2), 'wood')
            for i in np.linspace(-1.3, 1.3, 8): g.add(box(px + i - .04, px + i + .04, py - 1.4, py + 1.4, z + 2.2, z + 2.3), 'wood')
            leaves(g, [px, py, z + 2.35], (1.3, 1.3, .16), 130, .17, 'leaf', rng)
        for _ in range(5): q = np.array([rng.uniform(-.4, .4) * w, rng.uniform(-.42, -.2) * d, z]); g.add(lathe([(.16, 0), (.24, .4), (.2, .42)], 7), 'tile', t=q); leaves(g, q + [0, 0, .7], (.3, .3, .35), 26, .15, 'leaf', rng)
        g.add(cyl(.5, z, z + 1.3, 9), 'wood', t=[-w / 2 + 1.0, 0, 0]); tops.append(np.array([x, y, z + 2.6]))
    g.height, g.smoke, g.size = z, tops[0], (w, d); return g

# ---------------------------------------------------------------- tall and public buildings
def arcade_ring(g, r, z, h, n, mat='trim'):
    """Open ring of columns and arches (lantern)."""
    k = h / 3.6; col = Geo().add(lathe([(.2 * k, 0), (.2 * k, .12 * k), (.12 * k, .2 * k), (.11 * k, h * .6), (.19 * k, h * .66), (.2 * k, h * .7)], 8), mat); a = np.arange(n) * TAU / n; g.many(col, np.c_[r * np.cos(a), r * np.sin(a), np.full(n, z)]); w = 2 * r * math.sin(math.pi / n); hh = min(h * .3, w * .37 + .01)
    L, Rr = outline('round', w * .74, hh, 6); ww = Geo(); L, Rr = L + [0, h * .34 - hh - .04 * h], Rr + [0, h * .34 - hh - .04 * h]; [ww.add(hole_wall(-w / 2, w / 2, L[0, 1], h * .34, L, Rr, y), mat) for y in (-.12 * k, .12 * k)]; ww.add(reveal(L, Rr, -.12 * k, .12 * k, False), mat)
    rr = r * math.cos(math.pi / n); g.many(ww, np.c_[rr * np.cos(a + math.pi / n), rr * np.sin(a + math.pi / n), np.full(n, z + h * .66)], a + math.pi / n + math.pi / 2)
def brass_cap(g, r, z, kind, n=24, mat='brass'):
    if kind == 'cone': pr = [(r * 1.18, z - .1), (r * 1.2, z + .1), (r * 1.02, z + .35), (r * .8, z + r * .9), (r * .46, z + r * 2.1), (r * .2, z + r * 3.2), (.06, z + r * 3.9)]
    elif kind == 'onion': pr = [(r * 1.05, z - .1), (r * 1.1, z + .1), (r * .95, z + .3), (r * 1.12, z + r * .55), (r * 1.16, z + r * .9), (r * .98, z + r * 1.4), (r * .56, z + r * 1.95), (r * .22, z + r * 2.4), (.06, z + r * 3.0)]
    else: pr = [(r * 1.14, z - .1), (r * 1.16, z + .15)] + [(r * 1.04 * math.cos(q), z + .2 + r * 1.05 * math.sin(q)) for q in np.linspace(0, math.pi / 2 * .96, 9)]
    g.add(lathe(pr, n), mat); P = np.array(pr)[2:]
    for a in np.arange(0, n, 2) * TAU / n: g.add(tube(np.c_[P[:, 0] * 1.01 * math.cos(a), P[:, 0] * 1.01 * math.sin(a), P[:, 1]], .05, 4), mat)
    k = max(1.0, r / 3); g.add(lathe(np.array([(.06, 0), (.07, .3), (.26, .62), (.06, .95), (.14, 1.15), (.04, 1.4), (.015, 2.6)]) * k, 8), 'brass', t=[0, 0, pr[-1][1] - .1]); return pr[-1][1] + 2.5 * k
def gallery(g, p, r, n, z, out):
    g.add(mould(p, [(0, z - 1.3), (out * .25, z - 1.1), (out * .35, z - .8), (out * .7, z - .5), (out * .8, z - .2), (out, z - .15), (out, z), (-.3, z + .01)]), 'trim'); a = np.arange(n * 2) * TAU / n / 2
    g.many(Geo().add(prism(np.array([[0, 0], [0, -1.3], [out * .75, -.3], [out * .8, 0]]), -.1, .1), 'trim', np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)), np.c_[r * .97 * np.cos(a), r * .97 * np.sin(a), np.full(len(a), z - .16)], a)
    q = ngon(n, r + out - .12, math.pi / n); q = np.r_[q, q[:1]]; [balustrade(g, [*q[i], z], [*q[i + 1], z], .95) for i in range(n)]
def slim_tower(seed, H, r, kind='cone', n=12):
    rng = np.random.default_rng(seed); g = Geo(seed); p = ngon(n, r, math.pi / n); mat = str(rng.choice(['stone', 'lime'])); g.add(prism(ngon(n, r * 1.35, math.pi / n), -4, 2.2, caps=False), 'stone'); g.add(mould(ngon(n, r * 1.35, math.pi / n), [(0, 2.2), (.12, 2.25), (.12, 2.5), (-.35 * r, 2.8)]), 'trim')
    zs = [2.6]
    while zs[-1] < H - 9: zs.append(zs[-1] + rng.uniform(6, 9))
    zs.append(H); side = 2 * r * math.sin(math.pi / n); rr = r * math.cos(math.pi / n)
    for z0, z1 in zip(zs[:-1], zs[1:]):
        hh = min(2.6, (z1 - z0) * .5); L, Rr = outline('point', side * .4, hh, 5); zz = (z1 - z0) * .35; L, Rr = L + [0, zz], Rr + [0, zz]; wn = Geo(int(z0)); wn.add(hole_wall(-side / 2, side / 2, 0, z1 - z0, L, Rr), mat, rnd=.5); wn.add(reveal(L, Rr, 0, .4), 'trim'); wn.add(pane(L, Rr, .35), 'glass'); wn.add(trim(L, Rr, [(0, 0), (0, -.06), (.1, -.06), (.12, 0)]), 'trim')
        pl = Geo().add(flat(-side / 2, side / 2, 0, z1 - z0), mat, rnd=.5)
        for k in range(n): a = (k + 1) * TAU / n; g.put(wn if (k + int(z0)) % 3 == 0 else pl, rotz(a + math.pi / 2), [rr * math.cos(a), rr * math.sin(a), z0])
        g.add(mould(p, [(0, z1 - .3), (.1, z1 - .25), (.2, z1 - .05), (.2, z1 + .1), (0, z1 + .18)]), 'trim')
    gallery(g, p, r, n, H * rng.uniform(.5, .62), 1.0); gallery(g, p, r, n, H, 1.25); arcade_ring(g, r * .82, H, 3.6, 8); g.add(cyl(r * .5, H, H + 3.4, 10), mat, rnd=.5); g.add(mould(ngon(n, r * .9, 0), [(0, H + 3.5), (.15, H + 3.6), (.3, H + 3.8), (.3, H + 4.0), (-.6, H + 4.05)]), 'trim'); g.height = brass_cap(g, r * .95, H + 4.0, kind, mat='verdi' if seed % 3 == 1 else 'brass'); g.size = (2.7 * r, 2.7 * r); return g
def column(h, r, mat='trim', n=12): return Geo().add(lathe([(r * 1.5, 0), (r * 1.5, r * .5), (r * 1.2, r * .7), (r * 1.25, r * .95), (r, r * 1.2), (r * .86, h - r * 2.4), (r * 1.0, h - r * 2.2), (r * 1.15, h - r * 1.6), (r * 1.6, h - r * .5), (r * 1.7, h - r * .45), (r * 1.7, h)], n), mat)
def basilica(seed):
    """Domed church, front to -y. About 22 x 34 m."""
    rng = np.random.default_rng(seed); g = Geo(seed); st = dict(mat='stone', win='round', trim=True, shut=False, belt=True, quoin=False, flower=0, dens=1, balc=0, shop=False, ww=1.5, wh=3.4, r1=.2, r2=.4, arch='round')
    def wing(w, d, h, t, k=.3):
        walls(g, w, d, [(0, h)], st, rng, t, main=()); q = Geo(); q.add(mould(rect(w, d), [(0, h - .6), (.1, h - .5), (.15, h - .3), (.45, h - .1), (.5, h + .05), (0, h + .08)]), 'trim'); roof_hip(q, w, d, h, min(w, d) * k, hip=0, wall='stone'); g.put(q, None, t)
        for y in np.arange(-d / 2 + 1.5, d / 2, 4.4):
            for sx in (-1, 1): g.add(cbox(sx * w / 2 - .45, sx * w / 2 + .45, y - .45, y + .45, -3, h * .8, .05), 'trim', t=t); g.add(prism(rect(.9, .9), h * .8, h * .8 + .8, rect(.2, .2)), 'trim', t=np.array(t) + [sx * w / 2, y, 0])
    wing(9, 30, 12, [0, 0, 0]); wing(17, 30, 6.5, [0, 0, 0], .13); wing(22, 9, 12, [0, 5, 0]); c = np.array([0, 5, 0.]); D = 4.6; p8 = ngon(8, D + .6, math.pi / 8); g.add(prism(p8, 11, 15.5), 'stone', t=c); g.add(mould(p8, [(0, 15.2), (.3, 15.5), (.3, 15.8), (-.5, 15.9)]), 'trim', t=c); g.add(cyl(D * .9, 15.5, 20, 24), 'lime', t=c)
    q = Geo(5); arcade_ring(q, D, 15.8, 4.4, 16); q.add(lathe([(D, 20), (D + .5, 20.3), (D + .5, 20.6), (D, 20.7)], 32), 'trim'); t = np.linspace(0, math.pi / 2 * .94, 12); pr = np.c_[np.cos(t) * D, 20.7 + np.sin(t) * D * 1.15]; q.add(lathe(pr, 32), 'verdi', rnd='each')
    for a in np.arange(16) * TAU / 16: q.add(tube(np.c_[pr[:, 0] * 1.01 * math.cos(a), pr[:, 0] * 1.01 * math.sin(a), pr[:, 1]], .12, 4), 'trim')
    z = 20.7 + D * 1.15; arcade_ring(q, 1.0, z - .1, 2.6, 8); q.add(cyl(.7, z - .2, z + 2.4, 8), 'lime'); brass_cap(q, 1.1, z + 2.4, 'dome', 16, 'verdi'); g.put(q, None, c)
    for sx in (-1, 1): g.put(slim_tower(seed + 5 + sx, 19, 1.9, 'onion', 8), None, [sx * 7.2, -16, 0])
    y = -16.4; g.add(cbox(-5, 5, y - 4, y + 2, -2, .9, .05), 'trim')
    for k in range(6): g.add(cbox(-5.6, 5.6, y - 4 - .45 * (k + 1), y - 4 - .45 * k + .05, -2, .9 - .15 * (k + 1), .02), 'trim')
    g.many(column(6.5, .42), [[x, y - 3.2, .9] for x in (-4.2, -1.6, 1.6, 4.2)]); g.add(cbox(-5, 5, y - 4, y + 1, 7.4, 8.5, .05), 'trim'); g.add((np.array([[-5.2, y - 4.1, 8.5], [5.2, y - 4.1, 8.5], [0, y - 4.1, 10.7], [-5.2, y + 3, 8.5], [5.2, y + 3, 8.5], [0, y + 3, 10.7]]), [np.array([[0, 1, 2]]), np.array([[1, 4, 5, 2], [3, 0, 2, 5]])]), 'trim')
    L, Rr = outline('round', 2.4, 4.6, 8); g.add(pane(L, Rr, y + .94), 'paint', rnd=.35, t=[0, 0, .9]); g.add(trim(L, Rr, [(0, .1), (0, -.1), (.3, -.14), (.32, .1)]), 'trim', t=[0, y + 1.0, .9]); g.height = z + 6; g.size = (24, 42); return g
def palace(seed):
    """Courtyard palace with an arcaded front, 26 x 24 m."""
    rng = np.random.default_rng(seed); g = Geo(seed); st = dict(mat='lime', win='point', trim=True, shut=False, belt=True, quoin=True, flower=0, dens=1, balc=.35, shop=True, arch='point', ww=1.2, wh=2.2, r1=rng.random(), r2=.4); W2, D2, w = 26, 24, 7; lv = [(0, 4.2), (4.2, 8.0), (8.0, 11.4)]; hw = w / 2 + .5; S, Ms = slope(hw, 2.2)
    for a, D, Lw in ((0, D2, W2), (math.pi / 2, W2, D2), (math.pi, D2, W2), (-math.pi / 2, W2, D2)):
        M = rotz(a); facade(g, Lw, lv, st, rng, M, M @ [0, -D / 2, 0], main=True); Li = Lw - 2 * w; facade(g, Li, lv, dict(st, shop=False, balc=0), rng, rotz(a + math.pi), M @ [0, -D / 2 + w, 0]); n = int(Li / 2.4)
        g.many(column(3.6, .22, n=8), np.array([M @ [-Li / 2 + 1.2 + i * (Li - 2.4) / max(n - 1, 1), -D / 2 + w + 1.5, 0] for i in range(n)])); g.add(box(-Li / 2, Li / 2, 0, 1.8, 3.6, 3.9), 'trim', M, M @ [0, -D / 2 + w, 0])
        Le = Lw + 1.0; tile_plane(g, Le, S, lambda u: np.minimum(1, np.minimum(u, Le - u) / hw) * S, M=M @ Ms, t=M @ [-Le / 2, -D / 2 - .5, 11.5]); Lr = Lw - w; A = M @ rotz(math.pi); tile_plane(g, Lr, S, None, lambda u: S * (1 - np.minimum(u, Lr - u) / hw), M=A @ Ms, t=A @ [-Lr / 2, 0, 0] + M @ [0, -D / 2 + w + .5, 11.5])
        ridge_line(g, M @ [-Lr / 2, -D / 2 + w / 2, 13.8], M @ [Lr / 2, -D / 2 + w / 2, 13.8]); ridge_line(g, M @ [-Lr / 2, -D / 2 + w / 2, 13.8], M @ [-Le / 2, -D / 2 - .5, 11.6])
    g.add(mould(rect(W2, D2), [(0, 10.9), (.1, 11), (.15, 11.2), (.5, 11.4), (.5, 11.5), (0, 11.52)]), 'trim'); g.add(box(-6, 6, -5, 5, -.5, .05), 'pave'); g.add(lathe([(1.7, 0), (1.8, .6), (1.6, .62), (1.5, .4), (1e-4, .4)], 20), 'trim'); g.add(lathe([(.2, .4), (.15, 1.3), (.8, 1.6), (.75, 1.7), (1e-4, 1.6)], 14), 'trim')
    for sx in (-1, 1):
        for sy in (-1, 1): g.put(tree('olive', seed + 5 + sx + 3 * sy), None, [sx * 4, sy * 3, 0])
    for a, D, Lw in ((0, D2, W2), (math.pi / 2, W2, D2), (math.pi, D2, W2), (-math.pi / 2, W2, D2)):      # chimneys and dormers on the roofs
        M = rotz(a); q = Geo(int(a * 10) + 40); n = 4
        for i in range(n): chimney(q, (i + .5 - n / 2) * (Lw - 8) / n + rng.uniform(-.5, .5), w / 2 + rng.choice([-1.0, 1.1]), 12.9, 2.0, rng)
        for i in range(3):
            x, y, z = (i - 1) * (Lw - 10) / 2.6, 1.0, 12.1; q.add(box(x - .75, x + .75, y, y + 2, z, z + 1.5), 'lime', rnd=.5); q.add(bar(x, y - .02, z + .8, .8, .06, 1.1), 'glass', rnd=rng.random()); q.add(prism(np.array([[x - 1.0, y - .25], [x + 1.0, y - .25], [x + 1.0, y + 2.5], [x - 1.0, y + 2.5]]), z + 1.5, z + 2.2, np.array([[x - .05, y - .25], [x + .05, y - .25], [x + .05, y + 2.5], [x - .05, y + 2.5]])), 'tile', rnd='each')
        g.put(q, M, M @ [0, -D / 2, 0])
    g.put(slim_tower(seed + 9, 24, 2.3, 'dome', 8), None, [W2 / 2 - 3, D2 / 2 - 3, 0]); g.height = 34; g.size = (27, 25); return g
def plaza(w, d):
    """Patterned floor of a square, two steps up, with a kerb."""
    g = Geo(6); p = ngon(48, 1.0) * [w / 2, d / 2]; p = np.sign(p) * np.abs(p / [w / 2, d / 2]) ** .55 * [w / 2, d / 2]
    for k in range(2): q = p * (1 - .03 * k); g.add(prism(q, -2, .16 * (k + 1)), 'mosaic'); g.add(mould(q, [(0, .16 * k), (.06, .16 * k + .02), (.06, .16 * (k + 1)), (-.5, .16 * (k + 1) + .012)]), 'trim')
    return g
def campanile(seed, H, w):
    """Square bell tower with a tiled cap."""
    rng = np.random.default_rng(seed); g = Geo(seed); st = dict(mat=str(rng.choice(['lime', 'stone'])), win='round', arch='round', trim=True, shut=False, belt=True, quoin=True, flower=0, dens=.55, balc=0, shop=False, ww=.8, wh=1.5, r1=.3, r2=.5); n = int(H / 4.2); lv = [(H * k / n, H * (k + 1) / n) for k in range(n)]; walls(g, w, w, lv, st, rng); g.add(mould(rect(w, w), [(0, H - .5), (.2, H - .3), (.45, H), (.45, H + .2), (-w, H + .22)]), 'trim')
    for a in np.arange(4) * TAU / 4:
        M = rotz(a); e = w / 2; [g.add(hole_wall(x - e / 2, x + e / 2, 0, 4, *[o + [x, .9] for o in outline('round', e * .62, 2.5, 7)]), st['mat'], M, M @ [0, -w / 2, 0] + [0, 0, H + .2], rnd=.5) for x in (-e / 2, e / 2)]; g.add(reveal(*[o + [0, .9] for o in outline('round', e * .62, 2.5, 7)], 0, .5), 'trim', M, M @ [-e / 2, -w / 2, 0] + [0, 0, H + .2]); g.add(reveal(*[o + [0, .9] for o in outline('round', e * .62, 2.5, 7)], 0, .5), 'trim', M, M @ [e / 2, -w / 2, 0] + [0, 0, H + .2])
    g.add(lathe(np.array([(1.0, 0), (.95, .08), (.72, .5), (.6, 1.1), (.5, 1.35), (1e-4, 1.5)]) * .9, 14), 'brass', t=[0, 0, H + 1.6]); g.add(mould(rect(w, w), [(0, H + 4), (.3, H + 4.1), (.3, H + 4.3), (0, H + 4.35)]), 'trim'); z = roof_hip(g, w, w, H + 4.3, w * (.5 if seed % 2 else .85), over=.3); g.add(lathe([(.06, 0), (.22, .4), (.05, .8), (.02, 2.0)], 6), 'brass', t=[0, 0, z - .1]); g.height = H + 10; return g
def wheel(r=3.6, w=1.5, n=18):
    """Water wheel, axis along y."""
    g = Geo(3); M = rotx(math.pi / 2)
    for s in (-1, 1): g.add(lathe([(r * .86, -.06), (r * .97, -.06), (r * .97, .06), (r * .86, .06), (r * .86, -.06)], 36), 'wood', M, [0, s * w / 2, 0]); [g.add(rod([0, 0, 0], [r * .9 * math.cos(a), r * .9 * math.sin(a), 0], .09, 4), 'wood', M, [0, s * w / 2, 0]) for a in np.arange(8) * TAU / 8]
    for a in np.arange(n) * TAU / n: g.add(box(r * .78, r * 1.06, -.04, .04, -w / 2, w / 2), 'wood', M @ rotz(a))
    g.add(cyl(.22, -w, w, 10), 'iron', M); return g
def bridge(span, w, seed, rise=.16):
    """Humped stone bridge along x, deck ends at z=0."""
    g = Geo(seed); n = 24; x = np.linspace(-span / 2, span / 2, n + 1); top = span * rise * .62; zt = top * np.maximum(np.cos(x / span * math.pi), 0) ** 1.2; ra = span * .43; zb = np.where(np.abs(x) < ra, -3.5 + np.sqrt(np.maximum(1 - (x / ra) ** 2, 0)) * (3.5 + top - .9), -5)
    for s in (-1, 1):
        y = np.full(n + 1, s * w / 2); P = np.stack([np.c_[x, y, zb], np.c_[x, y, zt]]); g.add(grid(P if s < 0 else P[::-1]), 'stone', rnd=.5); Q = np.c_[x, y, zt]; g.add(grid(np.stack([Q + [0, -.16, 0], Q + [0, -.16, .95], Q + [0, .16, .95], Q + [0, .16, 0]])), 'trim'); g.add(tube(Q + [0, 0, .98], .2, 4), 'trim'); g.add(tube((np.c_[x, y + s * .06, zb] + [0, 0, .25])[np.abs(x) < ra], .28, 4), 'trim')
        for q in (-.5, .5): g.put(lamp(), None, [q * span * .8, s * w / 2, top * .33 + .6])
    g.add(grid(np.stack([np.c_[x, np.full(n + 1, -w / 2), zt], np.c_[x, np.full(n + 1, w / 2), zt]])), 'pave'); g.add(grid(np.stack([np.c_[x, np.full(n + 1, w / 2), zb], np.c_[x, np.full(n + 1, -w / 2), zb]])), 'stone'); return g
