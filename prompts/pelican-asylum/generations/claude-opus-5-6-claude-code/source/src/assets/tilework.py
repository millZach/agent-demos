"""Tiled walls and floors that have had a hundred years of damp: whole clusters off, their mortar beds and grout
fins showing, snapped tiles with the clay bare along the break, the rest a little out of true, and what came off
lying underneath.

wall() and floor() build one surface each and return what they lost, so that fallen() can put it on the ground."""

import math

import numpy as np

from . import geo, mats, ruin
from .geo import Builder, V, norm, smoothstep

CLAY = V(0.215, 0.150, 0.092)
BASE = V(0.045, 0.028, 0.018)
TILE_W, TILE_H, FOOT_W, FOOT_H, CAP_H = 0.152, 0.0777, 0.30, 0.152, 0.052


def _shape(s, lift, skirt):
    """A 5 x 5 top with rolled shoulders and a skirt going down into the bed: (unit uv, height, is skirt, quads)."""
    uv = np.stack(np.meshgrid(s, s), axis=-1).reshape(-1, 2)
    crown = np.outer(lift, lift).ravel()
    grid = np.arange(25).reshape(5, 5)
    rim = np.r_[grid[0, :-1], grid[:-1, -1], grid[-1, :0:-1], grid[:0:-1, 0]]
    back = 25 + np.arange(len(rim))
    quads = np.vstack([geo.grid_faces(5, 5), np.column_stack([back, np.roll(back, -1), np.roll(rim, -1), rim])])
    return np.vstack([uv, uv[rim]]), np.r_[crown, np.zeros(16)], np.r_[np.zeros(25), np.full(16, -skirt)], quads


PRESSED = _shape((-1.0, -0.84, 0.0, 0.84, 1.0), (0.0, 0.82, 1.0, 0.82, 0.0), 0.0142)
SLAB = _shape((-1.0, -0.965, 0.0, 0.965, 1.0), (0.0, 0.90, 1.0, 0.90, 0.0), 0.0120)


def lay(B, shape, c, u, v, n, half, rise, col, shade=0.30):
    """Many tiles in one go: centres, axes (k x 3), half sizes (k x 2), crown heights and colours."""
    uv, crown, down, quads = shape
    k = len(c)
    if not k:
        return
    p = (c[:, None] + u[:, None] * (uv[None, :, :1] * half[:, None, :1]) + v[:, None] * (uv[None, :, 1:] * half[:, None, 1:])
         + n[:, None] * (crown[None] * np.reshape(rise, (-1, 1)) + down[None])[..., None])
    if np.dot(np.cross(u[0], v[0]), n[0]) < 0:
        quads = quads[:, ::-1]
    faces = (quads[None] + (np.arange(k) * len(uv))[:, None, None]).reshape(-1, 4)
    tone = (1 - shade) + shade * crown
    B.add(p.reshape(-1, 3), faces, color=(col[:, None] * tone[None, :, None]).reshape(-1, 3))


def tilted(u, v, n, tu, tv, spin):
    """Axes turned by small angles: tu, tv lean the face, spin turns it in its plane. All k long."""
    a = norm(u + n * tu[:, None] + v * spin[:, None])
    b = norm(v + n * tv[:, None] - u * spin[:, None])
    b = norm(b - a * np.sum(a * b, axis=1, keepdims=True))
    m = np.cross(a, b)
    return a, b, m * np.sign(np.sum(m * n, axis=1, keepdims=True))


def snap(rng, half, keep=0.6, angle=None):
    """What is left of a rectangle after it broke across: (polygon, is each edge a break)."""
    hu, hv = half
    rect = [V(-hu, -hv), V(hu, -hv), V(hu, hv), V(-hu, hv)]
    a = rng.uniform(0, math.tau) if angle is None else angle
    nr = V(math.cos(a), math.sin(a))
    reach = abs(nr[0]) * hu + abs(nr[1]) * hv
    p = nr * reach * (1 - 2 * keep)
    out, cut = [], []
    for i in range(4):
        q, w = rect[i], rect[(i + 1) % 4]
        dq, dw = np.dot(q - p, nr), np.dot(w - p, nr)
        if dq >= 0:
            out.append(q)
            cut.append(False)
        if (dq >= 0) != (dw >= 0):
            out.append(q + (w - q) * dq / (dq - dw))
            cut.append(dq >= 0)                          # leaving the kept side: the next edge is the break
    poly, flags = [], []
    for i in range(len(out)):
        poly.append(out[i])
        flags.append(cut[i])
        if cut[i]:                                       # a jagged run to the next corner
            q, w = out[i], out[(i + 1) % len(out)]
            m = max(3, int(np.linalg.norm(w - q) / 0.009))
            for s in np.sort(rng.uniform(0.06, 0.94, m)):
                poly.append(q + (w - q) * s + nr * rng.normal(0, 0.0032))
                flags.append(True)
    return np.array(poly), np.array(flags)


def piece(B, C, rng, c, u, v, n, poly, broken, col, thick=0.0105, clay=CLAY, under=False):
    """One broken tile: glazed face into B, clay body with its ragged chamfer into C."""
    m = len(poly)
    if m < 3:
        return
    mid = poly.mean(0)
    inset = np.where(broken | np.roll(broken, 1), rng.uniform(0.0004, 0.0044, m), 0.0008)
    face = poly + norm(mid - poly) * inset[:, None]
    at = lambda p, d: c + u * p[:, :1] + v * p[:, 1:] + n * np.reshape(d, (-1, 1))
    top = at(face, np.zeros(m))
    fan = np.array([(m, i, (i + 1) % m) for i in range(m)])
    turn = np.dot(np.cross(u, v), n) > 0
    B.add(np.vstack([top, at(mid[None], [0.0006])]), tris=fan if turn else fan[:, ::-1], color=col)
    rows = np.vstack([top, at(poly, -rng.uniform(0.0004, 0.0030, m)), at(poly, np.full(m, -thick))])
    q = np.vstack([np.array([(r * m + i, (r + 1) * m + i, (r + 1) * m + (i + 1) % m, r * m + (i + 1) % m)
                             for i in range(m)]) for r in (0, 1)])
    tris = None
    if under:
        tris = np.array([(2 * m, 2 * m + i + 1, 2 * m + i) for i in range(1, m - 1)])
        tris = tris if turn else tris[:, ::-1]
    C.add(rows, q if turn else q[:, ::-1], tris, color=clay * rng.uniform(0.55, 1.15))


def _loss(p, spots, seed):
    """Below 1 where the tiles have come off, 0 in the middle of a spot (u, v, ru, rv)."""
    d = np.full(p.shape[:-1], 9.0)
    for a, b, ra, rb in spots:
        d = np.minimum(d, np.hypot((p[..., 0] - a) / ra, (p[..., 1] - b) / rb))
    return d + (geo.fbm(p, 4.2, 3, seed) - 0.5) * 1.25


def tag(ob, frame, **fns):
    """Write attributes that are functions of (along, up) of the wall onto a finished mesh."""
    co = np.empty(len(ob.data.vertices) * 3, np.float32)
    ob.data.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3).astype(float) - frame[0]
    a, b = co @ frame[1], co @ frame[2]
    for name, fn in fns.items():
        if fn is not None:
            geo.set_attr(ob.data, name, np.asarray(fn(a, b), float), 'FLOAT')


def wall(root, name, rng, frame, a, b, height, green, seed, spots=(), weep=None, rub=None, cap=True, phase=0.0):
    """Glazed tile from the floor to `height` between u = a and b of frame (origin, u, v, n).
    spots: (u, v, ru, rv) where it has come away. Returns the lost tiles as (u, v, colour)."""
    o, u, v, n = (np.asarray(k, float) for k in frame)
    rows = [(0.0, FOOT_H, FOOT_W, 0.0)]
    top = height - CAP_H if cap else height
    count = int(round((top - FOOT_H) / TILE_H))
    rows += [(FOOT_H + j * TILE_H, FOOT_H + (j + 1) * TILE_H, TILE_W, 0.5 * (j % 2)) for j in range(count)]
    if cap:
        rows.append((top, height, TILE_W, 0.0))
    mids, halves, kind = [], [], []
    for j, (lo, hi, w, off) in enumerate(rows):
        i0, i1 = int(math.floor((a - phase) / w)) - 1, int(math.ceil((b - phase) / w)) + 1
        left = np.maximum(phase + (np.arange(i0, i1) + off) * w, a)
        right = np.minimum(phase + (np.arange(i0, i1) + off + 1) * w, b)
        ok = right - left > 0.012
        left, right = left[ok], right[ok]
        mids.append(np.stack([(left + right) / 2, np.full(len(left), (lo + hi) / 2)], axis=1))
        halves.append(np.stack([(right - left) / 2, np.full(len(left), (hi - lo) / 2)], axis=1))
        kind.append(np.full(len(left), 0 if j == 0 else 2 if cap and j == len(rows) - 1 else 1))
    mid, half, kind = np.vstack(mids), np.vstack(halves), np.concatenate(kind)
    k = len(mid)
    gap = 0.0017 + 0.0006 * rng.random(k)
    face = half - gap[:, None]
    d = _loss(mid, spots, seed)
    d = np.where(rng.random(k) < 0.006, 0.9, d)
    lost = d < 1.0
    hurt = ~lost & ((d < 1.42) & (rng.random(k) < 0.62) | (rng.random(k) < 0.030))
    whole = ~lost & ~hurt
    col = np.where((kind == 0)[:, None], BASE, green) * rng.uniform(0.80, 1.16, (k, 1))
    odd = rng.random(k) < 0.022                          # replaced once, from another batch
    col = np.where((odd & (kind == 1))[:, None], green * V(1.5, 1.05, 0.72), col)
    # out of true: a little everywhere, more round the holes, and in broad patches where the wall has moved
    loose = smoothstep(2.3, 1.0, d)
    blown = geo.fbm(mid, 1.3, 3, seed + 3) - 0.5
    lean = 0.0042 + 0.020 * loose
    tu, tv = rng.normal(0, 1, k) * lean + blown * 0.020, rng.normal(0, 1, k) * lean - loose * 0.012
    spin = rng.normal(0, 0.0035, k) + rng.normal(0, 0.016, k) * loose
    out = rng.normal(0, 0.0006, k) + loose * rng.uniform(0, 0.0045, k) + np.maximum(blown, 0) * 0.010
    uu, vv, nn = (np.tile(x, (k, 1)) for x in (u, v, n))
    ua, va, na = tilted(uu, vv, nn, tu, tv, spin)
    c = o + u * mid[:, :1] + v * mid[:, 1:] + n * (out - 0.0018)[:, None]
    P, W, C = Builder(), Builder(), Builder()
    lay(P, PRESSED, c[whole], ua[whole], va[whole], na[whole], face[whole],
        np.where(kind[whole] == 0, 0.0030, 0.0054) + rng.normal(0, 0.0006, whole.sum()), col[whole])
    for i in np.nonzero(hurt)[0]:
        ring = d[i] < 1.42
        poly, br = snap(rng, face[i], rng.uniform(0.35, 0.92))
        piece(W, C, rng, c[i] + n * 0.0040, ua[i], va[i], na[i], poly, br, col[i] * 0.92)
        if not ring or rng.random() < 0.35:              # the rest of it still holds, a crack's width away
            a0 = rng.uniform(0, math.tau)
            poly, br = snap(rng, face[i], rng.uniform(0.25, 0.45), a0)
            lean2 = tilted(ua[i:i + 1], va[i:i + 1], na[i:i + 1], *(rng.normal(0, 0.014, 1) for _ in range(3)))
            piece(W, C, rng, c[i] + n * 0.0022, *(x[0] for x in lean2), poly, br, col[i] * 0.92)
    for builder, suffix, mat, smooth in ((P, '', ruin.glaze(), True), (W, '_worn', ruin.glaze(), False),
                                         (C, '_clay', ruin.rubbish(), False)):
        if builder.n:
            ob = builder.object(name + suffix, mat, root, smooth=smooth)
            if mat is not None and suffix != '_clay':
                tag(ob, (o, u, v, n), weep=weep, rub=rub)
    # grout, nearly flush, in a cell behind every tile that is still there
    keep = whole
    q = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)], float)
    g = mid[keep][:, None] + half[keep][:, None] * q
    depth = -0.0042 + (geo.noise(g, 31.0, seed + 4) - 0.5) * 0.0030
    pts = o + u * g[..., :1] + v * g[..., 1:] + n * depth[..., None]
    f = np.arange(len(g) * 4).reshape(-1, 4)
    f = f if np.dot(np.cross(u, v), n) > 0 else f[:, ::-1]
    tone = V(0.105, 0.088, 0.058) * (0.35 + 1.1 * geo.fbm(g, 3.0, 3, seed + 5))[..., None]
    geo.mesh_obj(name + '_grout', pts.reshape(-1, 3), f, color=tone.reshape(-1, 3), mat=ruin.rubbish('grout'),
                 parent=root, smooth=False)
    _bed(root, name, (o, u, v, n), a, b, height, rows, phase, mid, whole, spots, seed, weep)
    return [(mid[i, 0], mid[i, 1], col[i], kind[i]) for i in np.nonzero(lost | (hurt & (d < 1.42)))[0]]


def _bed(root, name, frame, a, b, height, rows, phase, mid, whole, spots, seed, weep, step=0.0046):
    """Mortar with the print of the tiles in it, fins of grout still standing between, brick where that went too."""
    o, u, v, n = frame
    have = {}
    for m, w in zip(np.round(mid, 4), whole):
        have[(round(float(m[1]), 3), round(float(m[0]), 3))] = w
    for s, (cu, cv, ru, rv) in enumerate(spots):
        u0, u1, v0, v1 = max(a, cu - 1.9 * ru), min(b, cu + 1.9 * ru), max(0.0, cv - 1.9 * rv), min(height, cv + 1.9 * rv)
        if u1 - u0 < 0.03 or v1 - v0 < 0.03:
            continue
        nu, nv = int((u1 - u0) / step) + 1, int((v1 - v0) / step) + 1
        U, W = np.meshgrid(np.linspace(u0, u1, nu), np.linspace(v0, v1, nv), indexing='ij')
        p2 = np.stack([U, W], axis=-1)
        near, comb, gone = np.full(U.shape, 1.0), np.zeros(U.shape), np.zeros(U.shape, bool)
        for lo, hi, w, off in rows:                      # which tile is this over, and how far from its edge
            band = (W >= lo) & (W <= hi)
            if not band.any():
                continue
            x = (U[band] - phase) / w - off
            i = np.floor(x)
            left, right = np.maximum(phase + (i + off) * w, a), np.minimum(phase + (i + off + 1) * w, b)
            near[band] = np.minimum(np.minimum(U[band] - left, right - U[band]), np.minimum(W[band] - lo, hi - W[band]))
            keys, back = np.unique(np.round((left + right) / 2, 3), return_inverse=True)
            row = round(round((lo + hi) / 2, 4), 3)
            free = np.array([not have.get((row, float(q)), False) for q in keys])
            gone[band] = free[back.ravel()]
            way = (np.floor(i * 7.13 + lo * 91.7) % 2)
            comb[band] = np.sin(np.where(way > 0, U[band], W[band]) * math.tau / 0.0135 + i * 2.1)
        if not gone.any():
            continue
        d = _loss(p2, spots, seed)
        rough = geo.fbm(p2, 26.0, 4, seed + 6) - 0.5
        fin = smoothstep(0.0036, 0.0008, near) * smoothstep(0.40, 0.56, geo.noise(p2, 17.0, seed + 7))
        pad = smoothstep(0.42, 0.55, geo.fbm(p2, 8.0, 3, seed + 8))
        deep = smoothstep(0.62, 0.44, d + (geo.fbm(p2, 9.0, 4, seed + 9) - 0.5) * 0.9)
        h = -0.0128 + rough * 0.0070 + comb * 0.0013 * pad - (1 - pad) * 0.0030
        h = np.maximum(h, -0.0118 + 0.0085 * fin)
        h = h * (1 - deep) + (-0.0225 + rough * 0.004) * deep
        P = o + u * U[..., None] + v * W[..., None] + n * h[..., None]
        peel = 0.074 + rough * 0.05 + 0.13 * deep - 0.02 * fin
        faces = geo.grid_faces(nu, nv)
        if np.dot(np.cross(u, v), n) < 0:
            faces = faces[:, ::-1]
        use = gone.ravel()[faces].any(1)
        faces = faces[use]
        used, back = np.unique(faces, return_inverse=True)
        pick = lambda x: x.reshape(-1, *x.shape[2:])[used]
        attrs = {'peel': (pick(peel), 'FLOAT'), 'damp': (np.clip(0.35 + pick(rough) * 2, 0, 1), 'FLOAT'),
                 'wuv': (pick(np.stack([U, W, 0 * U], axis=-1)), 'FLOAT_VECTOR')}
        if weep is not None:
            attrs['weep'] = (np.asarray(weep(pick(U), pick(W)), float) * 0.8, 'FLOAT')
        geo.mesh_obj('%s_bed%d' % (name, s), pick(P), back.reshape(-1, 4), color=np.tile((0.15, 0.13, 0.09), (len(used), 1)),
                     mat=ruin.paintwork('brick'), parent=root, attrs=attrs)


def fallen(root, name, rng, lost, place, ground, limit=0.42, whole=0.30):
    """The tiles of lost [(along, up, colour, kind)] on the floor at the foot of their wall.
    place(along, out) -> (x, y); ground(x, y) -> z; limit: how far out they may lie."""
    P, W, C = Builder(), Builder(), Builder()
    stack = {}
    for along, up, col, kind in lost:
        if rng.random() < 0.30:                          # swept up, or carried off
            continue
        out = min(abs(rng.normal(0, 0.10 + 0.05 * up)) + 0.045, limit)
        a = along + rng.normal(0, 0.10 + 0.06 * up)
        half = V(FOOT_W / 2, FOOT_H / 2) if kind == 0 else V(TILE_W / 2, TILE_H / 2) * 0.98
        parts = [None] if rng.random() < whole else [rng.uniform(0.3, 0.75) for _ in range(rng.integers(1, 4))]
        for keep in parts:
            x, y = place(a + rng.normal(0, 0.05), min(out + abs(rng.normal(0, 0.05)), limit))
            cell = (round(x / 0.09), round(y / 0.09))
            level = stack.get(cell, 0)
            stack[cell] = level + 1
            z = ground(x, y) + 0.0105 + 0.0085 * min(level, 4)
            t = rng.uniform(0, math.tau)
            lean = rng.normal(0, 0.05 + 0.10 * min(level, 3), 2)
            u = norm(V(math.cos(t), math.sin(t), lean[0]))
            v = norm(np.cross(V(lean[1], 0, 1), u))
            n = np.cross(u, v)
            dirty = np.asarray(col) * rng.uniform(0.35, 0.8)
            face_down = rng.random() < 0.33
            if face_down:
                n, v = -n, -v
            c = V(x, y, z + (0.0 if not face_down else -0.004))
            if keep is None and not face_down:
                lay(P, PRESSED, c[None], u[None], v[None], n[None], half[None], np.array([0.0052]), dirty[None])
            else:
                poly, br = snap(rng, half, keep or 0.97)
                piece(W, C, rng, c, u, v, n, poly, br, dirty, under=True, clay=CLAY * rng.uniform(0.5, 1.0))
    for builder, suffix, mat, smooth in ((P, '_whole', ruin.glaze(), True), (W, '_bits', ruin.glaze(), False),
                                         (C, '_bits_clay', ruin.rubbish(), False)):
        if builder.n:
            builder.object(name + suffix, mat, root, smooth=smooth)


def floor(root, name, rng, xlim, ylim, zfn, colour, water, track, spots=(), cracks=(), size=0.156, gap=0.0042, seed=70):
    """Encaustic squares following zfn(x, y). cracks: functions y = f(x) across the hall; a tile one runs through is
    in two pieces, the far side sunk. track(x, y) -> the three numbers of ruin.floor_tile's 'path'."""
    nx, ny = int(math.ceil((xlim[1] - xlim[0]) / size)), int(math.ceil((ylim[1] - ylim[0]) / size))
    I, J = np.meshgrid(np.arange(nx), np.arange(ny), indexing='ij')
    I, J = I.ravel(), J.ravel()
    lo = np.stack([xlim[0] + I * size, ylim[0] + J * size], axis=1)
    hi = np.minimum(lo + size, (xlim[1], ylim[1]))
    ok = ((hi - lo) > 0.02).all(1)
    I, J, lo, hi = I[ok], J[ok], lo[ok], hi[ok]
    mid, half = (lo + hi) / 2, (hi - lo) / 2 - gap / 2
    k = len(mid)
    e = 0.05
    z = zfn(mid[:, 0], mid[:, 1])
    sx = (zfn(mid[:, 0] + e, mid[:, 1]) - zfn(mid[:, 0] - e, mid[:, 1])) / (2 * e)
    sy = (zfn(mid[:, 0], mid[:, 1] + e) - zfn(mid[:, 0], mid[:, 1] - e)) / (2 * e)
    d = _loss(mid, spots, seed)
    lost = d < 1.0
    rocked = smoothstep(2.0, 1.0, d) + (rng.random(k) < 0.035)
    X, Y, Z = (np.tile(V(*q), (k, 1)) for q in ((1, 0, 0), (0, 1, 0), (0, 0, 1)))
    lean = 0.0036 + 0.016 * rocked
    ua, va, na = tilted(X, Y, Z, sx + rng.normal(0, 1, k) * lean, sy + rng.normal(0, 1, k) * lean, rng.normal(0, 0.004, k))
    c = np.column_stack([mid, z + rng.normal(0, 0.0006, k) - 0.0011 * rng.random(k) * rocked])
    col = colour(I, J, mid)
    cut = np.full(k, -1)
    for q, f in enumerate(cracks):
        y = f(mid[:, 0])
        cut = np.where(np.abs(y - mid[:, 1]) < size * 0.55, q, cut)
    lone = rng.random(k) < 0.055 + 0.30 * smoothstep(1.7, 1.0, d)
    split = ~lost & ((cut >= 0) | lone)
    for q, f in enumerate(cracks):                       # the far side of a crack has settled
        y = f(mid[:, 0])
        past = mid[:, 1] - y
        c[:, 2] -= 0.0042 * smoothstep(0.0, 0.10, past) * smoothstep(0.75, 0.15, past)
    keep = ~lost & ~split
    S, W, C = Builder(), Builder(), Builder()
    lay(S, SLAB, c[keep] - Z[keep] * 0.0016, ua[keep], va[keep], na[keep], half[keep],
        0.0016 - 0.0008 * rng.random(keep.sum()), col[keep], shade=0.10)
    for i in np.nonzero(split)[0]:
        if cut[i] >= 0:
            f = cracks[cut[i]]
            slope = (f(mid[i, 0] + 0.05) - f(mid[i, 0] - 0.05)) / 0.1
            a0 = math.atan2(1.0, -slope)
            keepf = np.clip(0.5 + (f(mid[i, 0]) - mid[i, 1]) / size * 0.9, 0.12, 0.88)
            sides = ((a0 + math.pi, keepf, 0.0), (a0, 1 - keepf, -0.0026))
        else:
            a0, keepf = rng.uniform(0, math.tau), rng.uniform(0.35, 0.7)
            sides = ((a0, keepf, 0.0), (a0 + math.pi, 1 - keepf, -rng.uniform(0, 0.0025)))
        for ang, share, drop in sides:
            if share < 0.06 or rng.random() < 0.05 * (1 + 4 * rocked[i]):
                continue
            poly, br = snap(rng, half[i] - 0.0004, share - 0.006, ang)
            ax = tilted(ua[i:i + 1], va[i:i + 1], na[i:i + 1], *(rng.normal(0, s, 1) for s in (0.008, 0.008, 0.004)))
            piece(W, C, rng, c[i] + V(0, 0, drop), *(x[0] for x in ax), poly, br, col[i], clay=CLAY * 0.45)
    for builder, suffix, mat in ((S, '', ruin.floor_tile(True)), (W, '_cracked', ruin.floor_tile(True)),
                                 (C, '_clay', ruin.rubbish())):
        if not builder.n:
            continue
        ob = builder.object(name + suffix, mat, root, smooth=False)
        if suffix != '_clay':
            co = np.empty(len(ob.data.vertices) * 3, np.float32)
            ob.data.vertices.foreach_get('co', co)
            co = co.reshape(-1, 3).astype(float)
            deep = co[:, 2] < -0.0105 + zfn(co[:, 0], co[:, 1])
            geo.set_attr(ob.data, 'pool', np.where(deep, 0.0, water - co[:, 2]), 'FLOAT')
            geo.set_attr(ob.data, 'path', track(co[:, 0], co[:, 1]), 'FLOAT_VECTOR')
    return mid[lost], d
