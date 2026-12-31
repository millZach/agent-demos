"""The cuttlefish at rest: head with arm crown and eight straight arms (distance field), suckers, mantle with fins (grid), eyes.
   ./W -m 5 -t 6 -p src/reef/animal_build.py [head] [mantle] [far]     -> cache/reef/head.npz mantle.npz suckers.npz far_*.npz
Head frame: X forward to the arms, Y left, Z up, origin between the eyes. Metres. The pose is made later, in animal.py."""
import sys

import numpy as np

from lib import CACHE, J, cell, fbm, grid_faces, mesh_sdf, nb, normals, parts, save, smax, smin, smooth, ss, sst, noise1, fbm1

from anatomy import EYE, EYE_R, ML, OUT, RIDGE, S, X0, arms, taper


@nb.njit(inline="always", **J)
def ell(x, y, z, a, b, c):
    k0 = np.sqrt((x/a)**2 + (y/b)**2 + (z/c)**2)
    k1 = np.sqrt((x/a/a)**2 + (y/b/b)**2 + (z/c/c)**2)
    return k0 * (k0 - 1) / max(k1, 1e-9)


@nb.njit(inline="always", **J)
def cone(x, y, z, ax, ay, az, bx, by, bz, ra, rb):
    ux, uy, uz = bx-ax, by-ay, bz-az
    L2 = ux*ux + uy*uy + uz*uz
    h = min(max(((x-ax)*ux + (y-ay)*uy + (z-az)*uz) / L2, 0.0), 1.0)
    return np.sqrt((x-ax-ux*h)**2 + (y-ay-uy*h)**2 + (z-az-uz*h)**2) - (ra + (rb-ra)*h)


@nb.njit(parallel=True, **J)
def head(P, out, B, D, N, L, R, K, E, O, G):
    # eye frame: o outwards, f forward, u up
    fx, fy, fz = 1 - O[0]*O[0], -O[0]*O[1], -O[0]*O[2]
    fl = np.sqrt(fx*fx + fy*fy + fz*fz)
    fx /= fl; fy /= fl; fz /= fl
    ux, uy, uz = fy*O[2] - fz*O[1], fz*O[0] - fx*O[2], fx*O[1] - fy*O[0]
    if uz < 0:
        ux, uy, uz = -ux, -uy, -uz
    for i in nb.prange(len(P)):
        gx, gy, gz = P[i, 0], P[i, 1], P[i, 2]
        # the head is described at the size of a smaller animal and made larger by S; arms have true measures
        x, y, z = (gx - X0)/S + X0, gy/S, gz/S
        ay = abs(y)
        d = ell(x - .008, y, z + .002, .140, .118, .073)
        d = smin(d, ell(x + .18, y, z + .012, .17, .126, .053), .05)
        d = smin(d, ell(x - .115, y, z + .012, .085, .078, .064), .05)
        # cheeks under the eyes, brow between them slightly hollow
        d = smin(d, ell(x + .01, ay - .070, z + .030, .10, .062, .045), .04)
        ex, ey, ez = (gx - E[0])/S, (abs(gy) - E[1])/S, (gz - E[2])/S
        re = np.sqrt(ex*ex + ey*ey + ez*ez)
        d = smin(d, re - .0535, .034)
        # arms: each with its own root, a ridge that begins between the eyes. Between two of them a clear groove
        arm, n1, n2 = 9.0, 9.0, 9.0
        for k in range(4):
            c = min(cone(gx, ay*S, gz, G[k, 0, 0], G[k, 0, 1], G[k, 0, 2], G[k, 1, 0], G[k, 1, 1], G[k, 1, 2], G[k, 0, 3], G[k, 1, 3]),
                    cone(gx, ay*S, gz, G[k, 1, 0], G[k, 1, 1], G[k, 1, 2], G[k, 2, 0], G[k, 2, 1], G[k, 2, 2], G[k, 1, 3], G[k, 2, 3]))
            arm = smin(arm, c, .007)
            if c < n1:
                n2 = n1; n1 = c
            elif c < n2:
                n2 = c
            if k == 0:                                             # its twin on the other side
                c = c + 2*ay*S*.55
                n2 = min(n2, c)
        for k in range(8):
            qx, qy, qz = gx - B[k, 0], gy - B[k, 1], gz - B[k, 2]
            s = qx*D[k, 0] + qy*D[k, 1] + qz*D[k, 2]
            if s > L[k] + .03 or s < -.10:
                continue
            b = qx*N[k, 0] + qy*N[k, 1] + qz*N[k, 2]
            a2 = max(qx*qx + qy*qy + qz*qz - s*s - b*b, 0.0)
            a = np.sqrt(a2)
            t = min(max(s / L[k], 0.0), 1.0)
            r = R[k] * ((1 - t)**.92 * .95 * (1 + .10*np.sin(np.pi*t)) + .05)
            over = max(s - L[k], 0.0) + max(-s - .02, 0.0)
            bb = b / .92
            rr = np.sqrt((a/1.06)**2 + bb*bb + over*over)
            c = smax(rr - r, b - .60*r, .45*r)
            w = r * K[k]
            keel = smax(a - w, abs(b - .12*r) - (.34*r*(1 - min(a/w, 1.0)) + .0011 + .03*r), .15*r)
            if over > 0:
                keel = max(keel, over)
            c = smin(c, keel, .30*r)
            arm = smin(arm, c, .0065)
        # web between the arms at their roots: a thin skin that lies in folds
        rho = np.sqrt((gy/.078)**2 + ((gz + .012)/.062)**2)
        if gx > .17 and gx < .34:
            al = np.arctan2(abs(gy)/.078, (gz + .012)/.062)
            grow = 1 + (gx - .196)*.60/.070
            fold = np.cos(al*21.0)*.030 + np.cos(al*9.0 + gx*40)*.02
            web = (abs(rho - grow*(.96 + fold)))*.066 - .0024
            web = smax(web, gx - (.292 + .008*np.cos(al*14)), .006)
            arm = smin(arm, web*.8, .008)
        d = smin(d, arm/S, .010)
        groove = np.exp(-((n2 - n1)/.0060)**2)*np.exp(-(max(d, 0.0)/.02)**2)*sst(.020, .075, gx)*(1 - sst(.235, .30, gx))
        d += .0036*groove
        # funnel under the head
        fu = cone(x, y, z, -.12, 0.0, -.070, .055, 0.0, -.094, .042, .021)
        fi = cone(x, y, z, -.02, 0.0, -.085, .09, 0.0, -.100, .018, .016)
        d = smin(d, smax(fu, -fi, .006), .012)
        # eye: opening with thick lids, the upper lid hangs over
        eo = ex*O[0] + ey*O[1] + ez*O[2]
        ef = ex*fx + ey*fy + ez*fz
        eu = ex*ux + ey*uy + ez*uz
        ph, pv = np.arctan2(ef, max(eo, 1e-4)), np.arctan2(eu, max(eo, 1e-4))
        up = sst(-.25, .35, pv)
        hv = .72*(1-up) + .47*up
        g = np.sqrt((ph/.86)**2 + (pv/hv)**2) - 1 if eo > 0 else 3.0
        lid = re - (.0498 + .0035*sst(.1, .8, pv) - .0012*sst(.3, 1.2, abs(ph)))
        roll = .0022*np.exp(-((g-.16)/.13)**2) - .0019*np.exp(-((g-.50)/.10)**2) + .0012*np.exp(-((g-.78)/.13)**2) - .0009*np.exp(-((g-1.05)/.10)**2)
        d = smin(d, lid, .010)
        if re < .085:
            d -= roll * (1 - sst(.060, .082, re))
        hole = smax(g * .034, .0415 - re, .003)
        d = smax(d, -hole, .0065)
        # flaps over the eye
        for k in range(3):
            q = k - 1.0
            bx, by, bz = .002 - .004 + .030*q, .088 + .004*(1-q*q), .077 - .006*q*q
            h = .030 - .006*abs(q) - .004*(k == 0)
            px, py, pz = x - bx, (ay - by), z - bz
            # flat blade: thin along the head's length direction turned a little
            c = cone(px*.62, py, pz, 0.0, 0.0, -.006, -.010*.62, .010, h, .0088, .0016)
            d = smin(d, c, .010)
        out[i] = d*S


def papillae(V, N, seeds, back, V0=None):
    """soft pointed skin bumps: seeds (x,y,z,height,radius,stretch); returns displacement"""
    from scipy.spatial import cKDTree
    T = cKDTree(V)
    D = np.zeros_like(V)
    for x, y, z, h, r, st in seeds:
        c = np.array([x, y, z])
        idx = np.array(T.query_ball_point(c, r * st * 1.02))
        if len(idx) == 0:
            continue
        q = V[idx] - c
        n = N[T.query(c)[1]]
        along = q @ back
        q2 = q - np.outer(along, back)
        d = np.sqrt((along / (r * st))**2 + (np.linalg.norm(q2, axis=1) / r)**2)
        f = np.clip(1 - d, 0, 1)
        f = h * (.55 * f**1.6 + .45 * f*f*(3 - 2*f))
        D[idx] += f[:, None] * (n + .55 * back * (f[:, None] / max(h, 1e-6)))
    return D


def fields(P):
    """noise that stays on the skin: large to small lumps, spots, net"""
    P = np.asarray(P, float)
    c, e = cell(P, 1 / .020, 41), cell(P + .004 * fbm(P, 1 / .02, 47, 2)[:, None], 1 / .030, 43)
    return np.stack([fbm(P, 1 / .13, 31, 3), fbm(P, 1 / .045, 32, 4), fbm(P, 1 / .014, 33, 4), c[:, 0], e[:, 1] - e[:, 0], fbm(P, 1 / .005, 36, 3), c[:, 2], e[:, 2]], 1).astype(np.float32)


def build_head(h, name, detail=True):
    A = arms()
    V, F = mesh_sdf(head, (-.47, -.56, -.54), (.90, .56, .52), h, 40, args=(*A, EYE, OUT, RIDGE))
    V, F = parts(V, F)
    print("head", len(V), len(F), flush=True)
    V = smooth(V, F, 2, .5)
    B, D, Nn, L, R, K = A
    E1 = np.cross(D, Nn)
    q = V[:, None] - B[None]
    s, a, b = np.einsum("nki,ki->nk", q, D), np.einsum("nki,ki->nk", q, E1), np.einsum("nki,ki->nk", q, Nn)
    r = R * taper(s / L)
    d = np.sqrt(np.maximum(-s, 0)**2 * .2 + a*a / 1.2 + b*b) - r
    d = np.maximum(d, -.4 * r)
    soft = .004 + .022 * (1 - ss(0, .18, s.max(1)))
    w = np.exp(-(d - d.min(1, keepdims=True)) / soft[:, None])
    w[w < 1e-3] = 0
    w /= w.sum(1, keepdims=True)
    k = d.argmin(1)
    n = np.arange(len(V))
    aux = np.stack([k, s[n, k], a[n, k], b[n, k]], 1)
    N = normals(V, F)
    pap = np.zeros_like(V)
    if detail:
        rng = np.random.default_rng(5)
        seeds = []
        top = np.where((N[:, 2] > .25) & (V[:, 0] < .20) & (V[:, 0] > -.13) & (np.linalg.norm(np.abs(V) - EYE, axis=1) > .058 * S))[0]
        for i in rng.choice(top, 210, replace=False):
            hh = rng.choice([.0024, .0040, .0075], p=[.58, .30, .12]) * rng.uniform(.7, 1.3)
            seeds.append((*V[i], hh, hh * rng.uniform(.95, 1.4) + .0012, 1.0))
        on = np.where((aux[:, 3] < -.3 * r[n, k]) & (aux[:, 1] > .02) & (aux[:, 1] < .30))[0]
        for i in rng.choice(on, 260, replace=False):
            hh = .0022 * rng.uniform(.5, 1.6) * (1 - aux[i, 1] / .4)
            seeds.append((*V[i], hh, hh * 1.3 + .0012, 1.2))
        pap = papillae(V, N, seeds, np.array([-1., 0, 0]))
        # leathery grain: soft granules and folds across the arms
        g = cell(V, 1 / .0062, 3)
        gr = (.35 - np.minimum(g[:, 0], .7)) * .00075
        fo = fbm(V * [1, .55, .55], 1 / .011, 9, 3) * .00055
        armm = ss(.0, .05, aux[:, 1])
        ring = np.sin(aux[:, 1] / .0042 + 2.5 * fbm(V, 1 / .02, 4, 2)) * .00022 * armm * ss(.9, .5, aux[:, 1] / L[k])
        big = fbm(V, 1 / .035, 21, 3) * .0016 * (1 - .8 * armm)
        inn = ss(.45, .1, aux[:, 3] / r[n, k])                              # not on the sucker side
        lid = ss(.0475 * S, .052 * S, np.linalg.norm(np.abs(V) - EYE, axis=1) + 1 * (np.abs(V[:, 1]) < .05))
        V = V + N * ((gr + fo + ring) * inn * lid + big * lid)[:, None]
    save(name, V=V, F=F, W=w.astype(np.float32), aux=aux.astype(np.float32), pap=pap, nz=fields(V))


def build_suckers():
    B, D, Nn, L, R, K = arms()
    prof = np.array([(.20, -.55), (.34, -.40), (.44, -.12), (.50, .12), (.50, .22), (.44, .27), (.36, .22), (.27, .02), (.10, -.10)])   # radius, height in diameters
    ang = np.linspace(0, 2*np.pi, 12, endpoint=False)
    VV, FF, aux = [], [], []
    f = grid_faces(len(prof), 12, wrap_v=True)
    base = 0
    rng = np.random.default_rng(2)
    for k in range(8):
        s = .078                                   # further in they would stick out between the roots of the arms
        row = 0
        while s < L[k] * .985:
            r = R[k] * float(taper(s / L[k]))
            dia = .36 * r + .0003
            for j, u in enumerate((-.66, -.22, .22, .66)):
                ss_ = s + (.45 * dia if j % 2 else 0)
                c = dia * rng.uniform(.88, 1.08) * (1.0 if j in (1, 2) else .85)
                p = np.empty((len(prof), 12, 3))
                p[..., 0] = ss_ + prof[:, :1] * c * np.cos(ang)
                p[..., 1] = u * r * .98 + prof[:, :1] * c * np.sin(ang)
                p[..., 2] = (.60 if abs(u) < .5 else .50) * r + (prof[:, 1:] + .30) * c
                VV.append(p.reshape(-1, 3)); FF.append(f + base); base += p.shape[0] * 12
                aux.append(np.full((p.shape[0] * 12, 2), (k, 0.)) + np.outer(np.repeat(prof[:, 1], 12), (0, 1)))
            s += 1.04 * dia
            row += 1
    save("suckers", V=np.concatenate(VV), F=np.concatenate(FF)[:, ::-1], aux=np.concatenate(aux))


# ------------------------------------------------------------------------------------------------ mantle
WMAX, HD, HV, FIN = .205, .094, .082, .082


def outline(q):
    f = np.where(q < .36, .79 + .21 * np.sin(np.clip(q / .36, 0, 1) * np.pi / 2), (1 - np.clip((q - .36) / .64, 0, 1)**2.25)**.60)
    return q * ML, WMAX * f


def build_mantle(nu, nd, nf, nv, name, detail=True):
    """rows along the body, columns around: back nd, fin nf (upper and lower side), belly nv"""
    qq = 1 - (1 - np.linspace(0, 1, 6000))**1.0
    x, w = outline(qq)
    arc = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(w)))]
    q = np.interp(np.linspace(0, arc[-1], nu), arc, qq)
    q[-1] = 1 - 1e-6
    x, W = outline(q)
    W = np.maximum(W, 1e-5)
    dx, dw = np.gradient(x), np.gradient(W)
    l = np.hypot(dx, dw)
    nx, ny = -dw / l, dx / l                      # outwards in the plan view (left side), +x runs to the tail here
    prof = np.where(q < .4, .93 + .07 * np.sin(q / .4 * np.pi / 2), (1 - ((q - .4) / .6)**2.1)**.55)
    Hd, Hv = HD * prof, HV * np.maximum(prof - .06, prof * .3)
    fw = FIN * (.02 + .98 * ss(-.004, .150, q)**.75) * (1 - .55 * np.exp(-(1 - q) / .006)) * (.96 + .04 * np.sin(q * 9))
    th = .0042 * ss(-.03, .03, q) + .0004
    cols, side, ww, fac = [], [], [], []
    # around, seen from the tail... order: back from right (-) to left (+), left fin top out, left fin bottom in, belly left to right, right fin bottom out, right fin top in
    a = np.linspace(-1, 1, nd)
    for u in a:
        yy = np.sin(u * np.pi / 2 * .985)
        zz = (1 - np.abs(yy)**2.35)**.52
        cols.append(np.stack([x, W * yy, Hd * zz], 1)); ww.append(np.zeros(nu)); fac.append(np.full(nu, 1.)); side.append(np.full(nu, u))
    def fin(sg, face, ts):
        for t in ts:
            off = t * fw
            z = face * (th * (1 - t)**1.3 + .0009 * np.sqrt(max(1 - t**6, 0)))
            cols.append(np.stack([x + nx * off, sg * (W * .985 + ny * off), z], 1)); ww.append(np.full(nu, t)); fac.append(np.full(nu, face)); side.append(np.full(nu, sg * (1 + t)))
    tt = np.linspace(0, 1, nf + 1)[1:]
    fin(1, 1, tt)
    fin(1, -1, tt[::-1])
    for u in np.linspace(1, -1, nv):
        yy = np.sin(u * np.pi / 2 * .985)
        zz = (1 - np.abs(yy)**2.2)**.5
        cols.append(np.stack([x, W * yy, -Hv * zz], 1)); ww.append(np.zeros(nu)); fac.append(np.full(nu, -1.)); side.append(np.full(nu, u))
    fin(-1, -1, tt)
    fin(-1, 1, tt[::-1])
    P = np.stack(cols, 1)                         # nu, ncol, 3
    ww, fac, side = np.stack(ww, 1), np.stack(fac, 1), np.stack(side, 1)
    # soft fillet between body and fin: average along the columns near the root
    n = P.shape[1]
    root = np.exp(-(np.where(ww > 0, ww * fw[:, None], (1 - np.abs(np.clip(side, -1, 1))) * W[:, None] * 1.1) / .016)**2)
    step = max(1, int(round(980 / n)))
    for _ in range(int(60 / step**2) + 4):
        m = (np.roll(P, 1, 1) + np.roll(P, -1, 1)) / 2
        P += .5 * root[..., None] * (m - P)
    # front edge: a blunt lobe over the neck, the belly side is cut back
    u = np.clip(side, -1, 1)
    fade = (1 - ss(0, .16, q))[:, None]
    lobe = .058 * np.exp(-(u / .42)**2) * (fac > 0) - .050 * np.cos(u * np.pi / 2) * (fac < 0)
    P[..., 0] -= lobe * fade * (ww == 0)
    # the cuttlebone shows: flat middle, soft shoulders
    P[..., 2] += np.where((fac > 0) & (ww == 0), -.006 * np.exp(-(u / .30)**2) * np.sin(np.clip(q, 0, 1) * np.pi)[:, None], 0)
    # collar: rows that turn inwards
    inner = []
    c = P[0].copy()
    mid = np.array([c[:, 0].mean(), 0, 0])
    for k, (dd, sc) in enumerate([(.090, .80), (.060, .81), (.035, .82), (.018, .835), (.008, .855), (.001, .89), (-.0035, .93), (-.0035, .975)]):
        p = c.copy()
        p[:, 1:] *= sc
        p[:, 0] += dd
        inner.append(p)
    P = np.concatenate([np.stack(inner), P])
    k = len(inner)
    pad = lambda z, v=None: np.concatenate([np.repeat(z[:1], k, 0) if v is None else np.full((k,) + z.shape[1:], v), z])
    ww, fac, side = pad(ww), pad(fac), pad(side)
    q2 = np.r_[np.full(k, 0.), q]
    ins = np.r_[np.linspace(1, .1, k), np.zeros(nu)]
    V = P.reshape(-1, 3)
    F = grid_faces(nu + k, n, wrap_v=True)
    N = normals(V, F)
    if (N[(k + nu // 3) * n + nd // 2, 2]) < 0:
        F = F[:, ::-1]; N = -N
    aux = np.stack([np.repeat(q2[:, None], n, 1), side, ww, fac, np.repeat(ins[:, None], n, 1)], -1).reshape(-1, 5)
    pap = np.zeros_like(V)
    if detail:
        rng = np.random.default_rng(11)
        S = []
        back = (aux[:, 3] > 0) & (aux[:, 2] == 0) & (aux[:, 4] == 0) & (aux[:, 0] > .02)
        def at(qx, u):
            i = np.argmin(np.where(back, (aux[:, 0] - qx)**2 + ((aux[:, 1] - u) * .2)**2, 9))
            return V[i]
        for sg in (-1, 1):
            for qx in np.linspace(.10, .88, 7):                  # long flaps in a row above the fins
                S.append((*at(qx + rng.uniform(-.02, .02), sg * rng.uniform(.70, .78)), rng.uniform(.010, .017), rng.uniform(.0085, .011), rng.uniform(1.9, 2.8)))
            for qx in np.linspace(.06, .92, 9):
                S.append((*at(qx + rng.uniform(-.03, .03), sg * rng.uniform(.28, .50)), rng.uniform(.006, .013), rng.uniform(.008, .011), rng.uniform(1.1, 1.6)))
        big = np.where(back)[0]
        for i in rng.choice(big, 900, replace=False):
            hh = rng.choice([.0016, .0028, .0050], p=[.62, .30, .08]) * rng.uniform(.7, 1.3)
            S.append((*V[i], hh, hh * rng.uniform(1.0, 1.5) + .0016, rng.uniform(1, 1.3)))
        pap = papillae(V, N, S, np.array([1., 0, 0]))
        g = cell(V, 1 / .0072, 3)
        body = (1 - ss(0, .35, aux[:, 2]))
        gr = (.35 - np.minimum(g[:, 0], .7)) * .0009 * body
        fo = fbm(V * [.6, 1, 1], 1 / .013, 9, 3) * .0006 * (.35 + .65 * body)
        lump = fbm(V, 1 / .06, 8, 3) * .0035 * body
        ray = np.sin(V[:, 0] / .0021 + 1.4 * fbm(V, 1 / .02, 2, 2)) * .00016 * ss(.02, .25, aux[:, 2])      # muscle rays in the fin
        V = V + N * ((gr + fo + lump) * (aux[:, 4] == 0) + ray)[:, None]
    save(name, V=V, F=F, aux=aux.astype(np.float32), pap=pap, nz=fields(V + [-3, 0, 0]), shape=np.array([nu + k, n]))


if __name__ == "__main__":
    a = sys.argv[1:] or ["head", "suckers", "mantle", "far"]
    if "head" in a:
        build_head(.00150, "head")
    if "suckers" in a:
        build_suckers()
    if "mantle" in a:
        build_mantle(980, 400, 60, 260, "mantle")
    if "near" in a:                                                # for looks at the pose, not used in pictures
        build_head(.0030, "near_head", False)
    if "far" in a:
        build_head(.0052, "far_head", False)
        build_mantle(150, 60, 10, 36, "far_mantle", False)
