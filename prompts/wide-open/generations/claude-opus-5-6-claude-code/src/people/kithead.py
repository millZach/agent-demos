"""One head made with the face builder's kit (people/headkit = snapshot of face/): one edit of the landmark points and one set of numbers per person.
py/bin/python people/kithead.py seat [cell mm] [map size]   ->  people/cache/fullhead<seat>.npz, people/tex/face<seat>_{colour,relief,mask}.png
Two spaces: the kit's (mm, middle between the eyes) and mine (metres for a grown-up, between the ear holes): mine = kit / 1000 + O. Room rest place = mine * hs + hc.
npz: v f uv rest scalp  k (muscles, n, 3) keys  ev ef ea ec  tv tf tk dt  b_* (brows, lashes, beard as thin tubes with the same muscles)  hc hs"""
import os, sys, time
HERE = "/root/work/wideopen"; sys.path += [f"{HERE}/people/headkit"]
import numpy as np
import shape, muscles, inside, paint, kithair, core, cast
from body import IX
from skin import TONE, LIP
from shape import EX

O = np.array([0, .0692, .0175]); T = os.path.join(HERE, "people/tex"); G = lambda a, s: np.exp(-(a / s) ** 2)
KEYS = [k for k in muscles.NAMES if k not in ("wide", "down", "flare")]                 # what cast.mix uses


def edit(wide=0., jaw=0., cheek=0., hollow=0., chin=0., long=0., brow=0., fore=0., jowl=0., flat=0., temple=0., full=0., socket=0.):
    """mm at the strongest place. wide: whole face, jaw: corners of the jaw, cheek: cheekbones out and forward, hollow: under them, chin: forward, long: chin down,
    brow: ridge, fore: how much the forehead leans back, jowl: slack flesh beside the chin, flat: bridge and middle of the face back, temple: in, full: round soft cheeks"""
    def go(p):
        p = p.copy(); x, y, z = p.T.copy(); f = np.clip((y + 90) / 60, 0, 1)
        p[:, 0] += np.minimum(x / 45, 1.2) * (wide * f + jaw * G(z + 88, 24) * f + cheek * .75 * G(z + 14, 15) * f - temple * G(z - 34, 20) * f + jowl * .8 * G(z + 84, 15) * G(x - 40, 16) + full * .7 * G(z + 46, 22) * f)
        p[:, 1] += cheek * G(z + 17, 13) * G(x - 40, 15) - hollow * G(z + 48, 15) * G(x - 38, 14) + chin * G(z + 98, 13) * G(x, 20) + brow * G(z - 19, 9) * G(x - 14, 26) - fore * np.clip((z - 25) / 60, 0, 1.4) * f - flat * G(z + 4, 20) * G(x, 26) + jowl * G(z + 86, 13) * G(x - 30, 13) + full * G(z + 42, 20) * G(x - 30, 17) + socket * (G(z - 2, 13) * G(x - 16, 7) + .8 * G(z + 22, 14) * G(x - 21, 8))
        p[:, 2] -= long * np.clip((-z - 60) / 45, 0, 1) + jowl * .8 * G(z + 88, 16) * G(x - 32, 14); return p
    return go


# numbers of the features, see shape.head(). side: which way the face is uneven. old, sun, frk (freckles), chap: paint
WHO = {
    5: dict(edit=edit(wide=2.0, jaw=-2.4, cheek=3.8, hollow=-.6, chin=-.2, long=-6.0, brow=-2.6, fore=1.6, jowl=1.6, flat=1.8, temple=.8, full=2.4, socket=3.2), W=25.0, hu=5.6, hl=6.6, full=.66, eu=3.5, el=4.1, tilt=.7, nw=1.12, nl=.6, nb=-1.4, neck=41., adam=1., hood=2.0, lines=1.5, ear=1.12, side=0, old=1.5, sun=1.0, frk=.12, chap=.5, spots=.8),
    4: dict(edit=edit(wide=.5, jaw=3.0, cheek=1.6, hollow=.8, chin=2.0, long=2.0, brow=1.2, flat=.8, socket=1.2), W=27.5, hu=10.2, hl=12.0, full=1.22, eu=4.2, el=5.0, tilt=.8, nw=1.32, nl=.6, nb=-.6, neck=56., adam=2.8, hood=.6, lines=.35, ear=1.0, side=1, old=.15, sun=.1, frk=.0, chap=.3, shave=.35),
    6: dict(edit=edit(wide=2.0, jaw=1.6, cheek=1.0, hollow=-1.0, chin=-.6, jowl=1.8, full=2.6, fore=.6, socket=1.4), W=25.2, hu=6.8, hl=8.6, full=.86, eu=3.9, el=5.0, tilt=.2, nw=1.05, nl=2.0, nb=1.5, neck=49., adam=1., hood=1.3, lines=.85, ear=1.03, side=0, old=.6, sun=.5, frk=.35, chap=.4, spots=.25),
    3: dict(edit=edit(wide=1.2, jaw=-2.2, cheek=2.0, hollow=-1.2, chin=-1.0, long=-4.0, brow=-1.6, flat=1.8, full=2.4, socket=2.4), W=23.4, hu=8.0, hl=10.0, full=.98, eu=3.8, el=4.9, tilt=1.7, nw=1.0, nl=-1.8, nb=-1.9, neck=43., adam=1., hood=1.3, lines=.12, ear=.95, side=1, old=.05, sun=.1, frk=.15, chap=.2),
    7: dict(edit=edit(wide=4.0, jaw=4.5, cheek=1.0, hollow=-.6, chin=1.2, long=2.0, brow=2.8, fore=2.2, jowl=3.2, full=2.6), W=27.0, hu=4.8, hl=6.8, full=.64, eu=3.6, el=4.8, tilt=-.4, nw=1.24, nl=3.4, nb=1.8, neck=62., adam=1.6, hood=1.9, lines=1.2, ear=1.14, side=1, old=1.0, sun=.7, frk=.10, chap=.5, spots=.5),
    2: dict(edit=edit(wide=1.0, jaw=.8, cheek=3.0, hollow=.8, chin=.8, brow=-.6, flat=.8, full=1.4, socket=1.2), W=26.4, hu=10.2, hl=12.0, full=1.22, eu=4.4, el=5.2, tilt=1.4, nw=1.24, nl=.0, nb=-.8, neck=46., adam=1., hood=.5, lines=.4, ear=.98, side=0, old=.25, sun=.2, frk=.1, chap=.3),
    8: dict(edit=edit(wide=-2.0, jaw=1.0, cheek=.6, hollow=1.6, chin=1.6, long=3.0, brow=1.4), W=25.2, hu=6.8, hl=8.8, full=.88, eu=4.2, el=5.0, tilt=.2, nw=.95, nl=1.4, nb=1.8, neck=51., adam=3.2, hood=.8, lines=.15, ear=1.05, side=0, old=.05, sun=.5, frk=.7, chap=.5, shave=.12),
    9: dict(edit=edit(wide=-.6, jaw=-.4, cheek=2.0, hollow=1.8, chin=.4, long=1.0, jowl=1.4, temple=.8), W=25.0, hu=5.6, hl=7.6, full=.76, eu=3.9, el=4.9, tilt=.3, nw=1.02, nl=2.2, nb=1.0, neck=45., adam=1., hood=1.5, lines=1.1, ear=1.05, side=1, old=.9, sun=.8, frk=.5, chap=.4, spots=.45),
}
_h = {}


def head(k):
    if k not in _h:
        w = WHO[k]; h = shape.Head(); h.who = "stranger" if w["side"] else "us"; h.m = w["side"]; h.points = shape.points(shape.US, w["edit"]); d = dict(gap=4.4, lipz=-68.6, lipy=27.2); d.update({n: w[n] for n in shape.N if n in w}); h.p = d; h.a = np.array([float(d[n]) for n in shape.N]); h.table = shape.table(h.points); _h[k] = h
    return _h[k]


class Flesh:
    """Distance to the head on this person's body, in rest metres: the kit's head and upper neck, going over into my own neck and shoulders."""
    def __init__(s, k):
        s.k = k; s.p = cast.person(k); s.h = head(k); P, g = s.p.parts(head=False, fine=True, hands="simple"); b = P[:, 21].astype(int); s.P = P[(P[:, 19] == 0) & ~np.isin(b, [IX[x] for x in ("hips", "spine")])]; s.G = g; s.neck_low, s.neck_high = -150., -104.

    def kit(s, X):
        return ((np.asarray(X) - s.p.hc) / s.p.hs - O) * 1000

    def room(s, Q):
        return (np.asarray(Q) / 1000 + O) * s.p.hs + s.p.hc

    def dist(s, Q):
        """Q in kit mm, answer in kit mm"""
        Q = np.ascontiguousarray(Q, float); d = np.maximum(shape.at(Q, s.h.table, s.h.a, s.h.m), -400); w = np.clip((s.neck_high - .30 * np.clip(Q[:, 1] + 40, -60, 30) - Q[:, 2]) / (s.neck_high - s.neck_low), 0, 1); w = w * w * (3 - 2 * w); i = w > 0
        if i.any():
            e = core.grad(s.P, s.G, s.room(Q[i]), .0008)[:, 3] * 1000 / s.p.hs; d[i] = d[i] * (1 - w[i]) + e * w[i]
        return d

    def grad(s, X, e=.0008):
        """like core.grad: way out of the skin and distance, rest metres"""
        Q = s.kit(X); E = np.eye(3) * .5; d = s.dist(Q); g = np.stack([s.dist(Q + E[i]) - s.dist(Q - E[i]) for i in range(3)], 1); n = np.linalg.norm(g, axis=1, keepdims=True); return np.concatenate([g / (n + 1e-9), (d / np.maximum(n[:, 0], .5))[:, None] / 1000 * s.p.hs], 1)


def axis(lo, hi, a, b, fine, cap):
    """grid lines: fine between a and b, growing outside, never wider than cap(place)"""
    v = list(np.arange(a, b + fine, fine)); s = fine
    while v[-1] < hi:
        s = min(cap(v[-1]), s * 1.14); v.append(v[-1] + s)
    s = fine
    while v[0] > lo:
        s = min(cap(v[0]), s * 1.14); v.insert(0, v[0] - s)
    return np.array(v)


def mesh(F, fine=1.2, coarse=5.0, steps=3):
    h = F.h; X = axis(-104, 104, -46, 46, fine, lambda x: 1.9 if 60 < abs(x) < 92 else 3.0); Y = axis(-190, 48, 0, 44, fine, lambda y: 1.9 if -116 < y < -54 else 3.5 if y > -54 else coarse); Z = axis(-204, 128, -82, 17, fine, lambda z: 1.9 if 0 < z < 30 else 4.0);     # thin ears need small cells
    D = shape.fill(X, Y, Z, h.table, h.a, h.m); low = Z < F.neck_high + 30
    A = np.stack(np.meshgrid(X, Y, Z[low], indexing="ij"), -1).reshape(-1, 3); D[:, :, low] = F.dist(A).reshape(len(X), len(Y), -1); P, f = shape.nets(D, X, Y, Z); P, f = shape.biggest(P, f); A = shape.neighbours(len(P), f); w = np.asarray(A.sum(1)).ravel()[:, None]
    for it in range(steps):
        d = F.dist(P); g = np.stack([F.dist(P + np.eye(3)[i] * .1) - F.dist(P - np.eye(3)[i] * .1) for i in range(3)], 1) / .2; g2 = np.maximum((g ** 2).sum(1), .2); P = P - np.clip(d / g2, -.8, .8)[:, None] * g
        if it < steps - 1:
            L = A @ P / w - P; n = g / np.sqrt(g2)[:, None]; L -= (L * n).sum(1)[:, None] * n; P = P + .5 * L
    return P, f


def maps(k, S, f, scalp, brow, n):
    """colour, relief, mask as in the kit, with this person's numbers"""
    import cv2
    w = WHO[k]; h = head(k); q = paint.corners(S, f); tri = np.concatenate([f[:, [0, 1, 2]], f[:, [0, 2, 3]]]); UV = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]); P = np.full((n, n, 3), -999., np.float32); B = np.zeros((n, n, 2), np.float32); zb = np.zeros((n, n), np.float32); paint.raster(UV, tri, S.astype("f4"), np.stack([scalp, brow], 1).astype("f4"), n, P, B, zb)
    fr = paint.freckles(P, 5 + k, int(300 + 1400 * w["frk"]), .62 + .25 * min(1, w["old"]), .16 + .4 * w["sun"]) if w["frk"] > .05 else np.zeros((n, n), np.float32); t = TONE[k]; l = LIP[k]; pale = min(1., np.mean(t) / .30); num = (w["old"], w["sun"], *t, .85 * min(1, .3 + w["frk"]), w["chap"], *l, .30 + .70 * pale, w.get("shave", 0.), w.get("spots", 0.))
    R, C, M = (np.zeros((n, n, 3), np.float32) for _ in range(3)); paint.paint(P.astype("f8"), B, h.a, num, fr, R, C, M); hole = zb <= 0; C[hole] = t; M[hole] = (.5, 0, .3); C = np.clip(C, 0, 1); C = np.where(C < .0031308, C * 12.92, 1.055 * C ** (1 / 2.4) - .055)
    for a, i in (("relief", np.clip((np.clip(R / 2 + .5, 0, 1) * 255 + np.random.default_rng(3).uniform(0, 1, R.shape)), 0, 255).astype(np.uint8)), ("colour", (C * 255 + .5).astype(np.uint8)), ("mask", (M * 255 + .5).astype(np.uint8))):
        cv2.imwrite(f"{T}/face{k}_{a}.png", cv2.resize(i, (n // 2, n // 2), interpolation=cv2.INTER_AREA)[::-1, :, ::-1] if a == "mask" else i[::-1, :, ::-1], [cv2.IMWRITE_PNG_COMPRESSION, 2])


def tubes(P, r, sides=3):
    """thin three-sided hairs as one mesh; every point remembers its hair"""
    n, m = P.shape[:2]; t = np.gradient(P, axis=1); t /= np.linalg.norm(t, axis=2, keepdims=True) + 1e-9; u = np.cross(t, (.3, .2, .93)); u /= np.linalg.norm(u, axis=2, keepdims=True) + 1e-9; v = np.cross(t, u); a = np.arange(sides) * 2 * np.pi / sides; V = P[:, :, None] + r[:, :, None, None] * (np.cos(a)[None, None, :, None] * u[:, :, None] + np.sin(a)[None, None, :, None] * v[:, :, None]); i = np.arange(sides); f = np.concatenate([np.stack([j * sides + i, j * sides + (i + 1) % sides, (j + 1) * sides + (i + 1) % sides, (j + 1) * sides + i], 1) for j in range(m - 1)]); return V.reshape(-1, 3), (f[None] + (np.arange(n) * m * sides)[:, None, None]).reshape(-1, 4), np.repeat(np.arange(n), m * sides)


def thin(V, F, rows, cols, dr, dc, tail=0):
    """takes every dr-th row and dc-th point of a rows x cols closed grid"""
    i = np.unique(np.append(np.arange(0, rows, dr), rows - 1)); j = np.arange(0, cols, dc); return i, j


def teeth(k):
    """the kit's teeth, gums and tongue with fewer points. kind 0 tooth, 1 gum, 2 tongue; low = goes with the jaw"""
    h = head(k); V, F, K, L, n = [], [], [], [], 0
    def put(P, f, kind, low):
        nonlocal n
        V.append(P); F.append(f + n); K.append(np.full(len(P), kind)); L.append(np.full(len(P), float(low))); n += len(P)
    for up in (True, False):
        for name, P, f, val in inside.jaw(up, h.a):
            if name == "teeth":
                q = P.reshape(14, 22 * 36 + 1, 3); i, j = thin(None, None, 22, 36, 3, 2)
                for s, t in enumerate(q):
                    if s % 7 > 5:
                        continue
                    g = t[:22 * 36].reshape(22, 36, 3)[i][:, j]; ff = inside.grid(len(i), len(j), True); cap = len(i) * len(j); pts = np.vstack([g.reshape(-1, 3), t[-1:]]); c = np.array([[cap, (a + 1) % len(j), a, a] for a in range(len(j))]); ff = np.vstack([ff, c]); flip = (s < 7) == up; put(pts, ff[:, ::-1] if flip else ff, 0, not up)
            else:
                g = P.reshape(2, 26, 700, 3)[:, :, 30:-30:5]; r = [0, 1, 3, 6, 10, 16, 25]
                for b in (0, 1):
                    a = g[b][r]; put(a.reshape(-1, 3), inside.grid(len(r), a.shape[1]), 1, not up)
    P, f = inside.tongue(h.a); g = P.reshape(40, 48, 3)[::3, ::3]; put(g.reshape(-1, 3), inside.grid(g.shape[0], g.shape[1], True), 2, True); return np.concatenate(V), np.concatenate(F), np.concatenate(K), np.concatenate(L)


def beard(k, F, S, V, f, N, n=3600, length=21.):
    """short full beard and moustache for the old man; lies on the skin, moves with the muscles"""
    r = np.random.default_rng(90 + k); x, y, z = S.T; ax = np.abs(x); h = F.h; zc, gu, gl, ub, lb, yl = muscles._mouth(ax, h.a).T; w = (z < np.interp(y, [-75, -45, -22, 0, 20], [-14, -22, -38, -50, -46])) & (z > -118) & (y > -78); lips = (z < ub + 1.6) & (z > lb - 2.4) & (ax < h.a[0] + 2) & (y > 5); inn = (ax < h.a[0] + 1) & (np.abs(z - h.a[2]) < 9) & (y < yl - 3); mou = (z > ub) & (z < -52) & (ax < 34) & (y > 6); w = (w & ~lips & ~inn | (mou & ~lips)) & (N[:, 1] > -.6); w = w & ~((ax < 7) & (z > lb - 6) & (z < lb) & (y > 5) & (ax > 5)); R, ri = kithair.sample(S, f, w.astype(float), n, r); M = N[ri]; up = R[:, 2] > lb[ri]; up &= np.abs(R[:, 0]) < 34; d = np.stack([R[:, 0] * np.where(up, .055, .012), .25 * np.ones(n), -np.ones(n)], 1); d -= (d * M).sum(1)[:, None] * M; d /= np.linalg.norm(d, axis=1, keepdims=True); L = length * r.uniform(.6, 1.15, n) * np.where(up, .50, 1) * np.interp(R[:, 2], [-118, -80, -40], [1.1, 1, .55]); m = 5; P = np.zeros((n, m, 3)); q = R - M * .3; P[:, 0] = q; d = d + M * r.uniform(.35, .8, n)[:, None]; d /= np.linalg.norm(d, axis=1, keepdims=True)
    for i in range(1, m):
        d = d + np.array([0, 0, -.16]) + r.normal(0, .10, (n, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True); q = q + d * (L / (m - 1))[:, None]; P[:, i] = q
    return P, .115 * np.ones((n, 1)) * np.linspace(1, .35, m)[None], R


def build(k, fine=1.2, size=2048):
    t0 = time.time(); F = Flesh(k); h = F.h; w = WHO[k]; hs = F.p.hs; m = h.m; V, f = mesh(F, fine); S = shape.to_sym(V, m); K = muscles.fields(S, h.a); N = kithair.normals(V, f); mine = lambda Q: Q / 1000 + O; world = lambda P: shape.to_world(P.reshape(-1, 3), m).reshape(P.shape); neckless = 1 - np.clip((-100 - V[:, 2]) / 30, 0, 1)
    from hair import edge
    e = edge(mine(V)); scalp = np.clip((e + .004) / .010, 0, 1); scalp = scalp * scalp * (3 - 2 * scalp); bw = kithair.browmask(S, h.who)[0] * (1 - scalp); maps(k, S, f, scalp * ({7: .25, 9: .6}.get(k, 1.)), bw * {7: .3, 9: .5, 5: .6}.get(k, 1.), size); close = K["close"]
    out = dict(v=mine(V + close).astype("f4"), f=f, uv=paint.corners(S, f).astype("f4"), rest=(S / 1000).astype("f4"), scalp=scalp.astype("f4"), k=np.stack([K[n] * neckless[:, None] / 1000 for n in KEYS]).astype("f4"), keys=np.array(KEYS), hc=F.p.hc, hs=hs)
    P, ef = inside.ball(46, 48); ang = np.degrees(np.arccos(np.clip(P[:, 1] / np.linalg.norm(P, axis=1), -1, 1))); c = shape.to_world([[EX, 0, 0], [-EX, 0, 0]], m); out.update(ec=mine(c), ev=np.stack([mine(P + c[0]), mine(P + c[1])]), ef=ef, ea=ang)
    tv, tf, tk, tl = teeth(k); tv = tv - np.stack([0 * tl, 1.4 + (2.4 if k in (5, 9, 7) else 1.0) * tl + 1.2 * (tk == 1), (3.2 if k == 5 else 1.0) * tl], 1); dj = (muscles.swing(tv, 10) - tv) * tl[:, None]; tw = world(tv); out.update(tv=mine(tw).astype("f4"), tf=tf, tk=tk, tl=tl, dt=(dj / 1000).astype("f4"))
    sets = {}; b = kithair.brows(h, h.who, S, f, N, 5 + k); j = slice(None, None, 2 if k not in (5, 9) else 3); sets["brows"] = b["P"][j], b["r"][j] * 1.55, b["root"][j]; b = kithair.lashes(h, h.who, 6 + k); sets["lashes"] = b["P"][:, ::2] if b["P"].shape[1] % 2 else b["P"][:, [0, 2, 4, 7]], b["r"][:, [0, 2, 4, 7]] * 1.2, b["root"]
    if k == 7:
        sets["beard"] = beard(k, F, S, V, f, N)
    for n, (P, r, R) in sets.items():
        X, tf_, own = tubes(world(P), r); A = muscles.fields(R, h.a); out.update({f"b_{n}_v": mine(X + A["close"][own]).astype("f4"), f"b_{n}_f": tf_, f"b_{n}_k": np.stack([A[q][own] / 1000 for q in KEYS]).astype("f4"), f"b_{n}_o": own.astype("f4")})
    np.savez(f"{HERE}/people/cache/fullhead{k}.npz", **out); print(k, "kit head", len(V), "points,", {n: len(out[f"b_{n}_v"]) for n in sets}, "mouth", len(tv), "%.1f s" % (time.time() - t0), flush=True)


if __name__ == "__main__":
    build(int(sys.argv[1]), float(sys.argv[2]) if len(sys.argv) > 2 else {"3": 1.5, "5": 1.5}.get(sys.argv[1], 1.3), int(sys.argv[3]) if len(sys.argv) > 3 else 1024)        # the sizes of the film: eight people have to stay under 2 GB
