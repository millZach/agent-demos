"""World 2: a city grown out of coral. Towers, bridges and terraces of living coral and mother-of-pearl over jade water, small sails between them."""
import math
import numpy as np
import bpy
from mathutils import Matrix, Vector
import look, clock, way, wkit, parts, hello
folk = parts.get("folk")                                    # the happy people (folk/api.py); worlds/folk.py is only kept for the fawns
from shapes import M, mesh, grid, tube, join, curve, sphere, swarm, fbm

SEA = -3.4                                                  # height of the water
PATH = [(0, 0, 0), (-.3, 5.5, .3), (.25, 11.5, .75), (0, 16.6, 1.1)]
EXIT = (-2, 3, 0)
PEARL = [(0, (.98, .74, .74)), (.25, (.99, .92, .78)), (.5, (.66, .94, .84)), (.75, (.72, .78, .98)), (1, (.98, .74, .74))]


def haze(m, s, near=35., far=330., col=(.86, .86, .80)):
    p = m.v("SUBTRACT", m.pos(), tuple(float(v) for v in Vector(wkit.PLACE[2]) + Vector((0, 8, 0)))); return m.blend(m.mul(m.step(m.v("LENGTH", p), near, far), .74), s, m.glow(col, .92))


def coral_mat(name, palette, tip=(1, .90, .80), cell=26.0, big=True):
    """Living stone coral: little cups with raised rims, crowded and uneven; lumps and grooves; pale growing edges; algae, sand and a wet dark band at the water."""
    m = M(name); q = m.obj(); rnd = m.rand(); n1 = m.noise(q, .35, 6, .62); base = m.ramp(m.f("FRACT", m.add(m.mul(rnd, 1.0), m.mul(m.sub(n1, .5), .30))), [(i / len(palette), c) for i, c in enumerate(palette)] + [(1, palette[0])])
    w = m.v("ADD", q, m.v("SCALE", m.noise(q, cell * .22, 2, color=True), scale=1.1 / cell)); c = m.cells(w, cell); c2 = m.cells(w, cell * .37); lump = m.noise(q, cell * .10, 7, .68); rim = m.mul(m.step(c, .16, .34), m.step(c, .62, .42)); pit = m.step(c, .26, .06); fine = m.noise(q, cell * 3.2, 4, .7)
    col = m.mix(m.mul(m.step(lump, .35, .68), .55), m.mix(.38, base, (.42, .07, .06), "MULTIPLY"), base); col = m.mix(m.mul(rim, .42), col, m.mix(.5, base, (1.0, .92, .84))); col = m.mix(m.mul(pit, .62), col, m.mix(.7, base, (.16, .015, .03))); col = m.mix(m.mul(m.step(m.attr("tip"), .15, 1.0), .80), col, tip)
    if big:
        z = m.xyz(m.pos())[2]; h = m.sub(z, wkit.PLACE[2][2] + SEA); al = m.mul(m.step(m.add(h, m.mul(lump, 2.2)), 3.4, .6), m.step(m.noise(q, 1.7, 7, .72), .40, .62)); col = m.mix(m.mul(al, .80), col, (.16, .24, .05)); wet = m.step(m.add(h, m.mul(m.noise(q, .8, 3), .5)), .75, .45); col = m.mix(m.mul(wet, .72), col, (.05, .045, .025)); nz = m.xyz(m.n("NewGeometry", out="Normal"))[2]; sand = m.mul(m.step(nz, .55, .95), m.step(m.noise(q, 1.1, 6, .7), .50, .66)); col = m.mix(m.mul(sand, .60), col, (.93, .82, .66)); rough = m.sub(.72, m.mul(wet, .55))
    else:
        rough = .5
    H_ = m.add(m.mul(rim, .55), m.add(m.mul(pit, -.75), m.add(m.mul(fine, .22), m.mul(m.f("SQRT", m.f("MINIMUM", c2, .5)), .9)))); nrm = m.bump(H_, .32 / cell, 1.0, m.bump(lump, 1.6 / cell, .9)); s = m.skin(col, rough, Subsurface_Weight=.08, Subsurface_Radius=(.05, .02, .012), Subsurface_Scale=.4, Normal=nrm, Specular_IOR_Level=.4); return m.out(haze(m, s))


def pearl_mat(name, base=(.96, .91, .86), k=.5, scale=1.0):
    m = M(name); q = m.obj(); lw = m.n("LayerWeight", .5, out="Facing"); f = m.add(m.mul(lw, 1.2), m.add(m.mul(m.noise(q, .9 * scale, 4), 1.6), m.mul(m.rand(), 1.0))); s = m.skin(m.mix(k, base, m.ramp(m.f("FRACT", f), PEARL)), .2, Metallic=.25, Coat_Weight=.7, Coat_Roughness=.08, Normal=m.bump(m.noise(q, 5 * scale, 3), .012)); return m.out(haze(m, s))


def branch(name, col, mat, seed, h=1.6, fan=False, thick=.075, deep=4):
    """A branching coral, root at the origin."""
    r = np.random.default_rng(seed); parts, tips = [], []

    def grow(p, d, L, R, k):
        q, dd, P = p, d, [p]
        for _ in range(3):
            dd = dd + r.normal(0, .16, 3) * ([1, .15, 1] if fan else 1) + [0, 0, .10]; dd /= np.linalg.norm(dd); q = q + dd * L / 3; P.append(q)
        C = curve(P, 6); rr = np.linspace(R, R * .78, 6) * (1 + .10 * np.sin(np.arange(6) * 2.1 + seed)); v, f, (al, _) = tube(C, rr, 8, .5, seed + k); e = k >= deep
        if e:
            v2, f2 = sphere(8, 6); v = np.concatenate([v, v2 * R * .80 + C[-1]]); f = np.concatenate([f, f2 + 48]); al = np.concatenate([al, np.ones(len(v2))])
        parts.append((v, f)); tips.append(np.clip((k + al) / (deep + 1), 0, 1) ** 3)
        if e:
            return
        for j in range(r.integers(2, 4)):
            s = r.uniform(.35, .75) * (1 if j else -1); a = 0 if fan else r.uniform(0, 6.28); e1 = np.cross(dd, [.2, 1, .1]); e1 /= np.linalg.norm(e1); e2 = np.cross(dd, e1); nd = dd * math.cos(s) + (e1 * math.cos(a) + e2 * math.sin(a)) * math.sin(s); grow(q, nd, L * r.uniform(.72, .92), R * .80, k + 1)
    for j in range(1 if fan else 3):
        grow(np.array([r.normal(0, .06), r.normal(0, .06), 0]) * h, np.array([r.normal(0, .35), 0 if fan else r.normal(0, .35), 1.0]), h * .30, h * thick, 1)
    V, F, _ = join(parts); return mesh(name, V, F, col, mat, attrs=dict(tip=np.concatenate(tips)))


def window_parts(p, out, w, h):
    """A pearl arch with a warm room behind it: p = middle of the sill, out = direction it looks."""
    side = np.array([-out[1], out[0], 0]); up = np.array([0, 0, 1.0]); a = np.linspace(0, np.pi, 11); L = np.concatenate([[[-w / 2, 0], [-w / 2, h * .5]], np.stack([-np.cos(a) * w / 2, h * .62 + np.sin(a) * h * .38], 1)[1:-1], [[w / 2, h * .5], [w / 2, 0], [-w / 2, 0]]]); P = p + L[:, :1] * side + L[:, 1:] * up + out * .05; fr = tube(P, w * .085, 6)[:2]; c = P[:-1].mean(0); n = len(P) - 1
    V = np.concatenate([P[:-1] - out * .06, [c - out * .06]]); F = np.array([[i, (i + 1) % n, n, n] for i in range(n)]); return fr, (V, F)


def tower(name, col, mats, seed, H=26, R=3.0):
    """One living tower: ribbed trunk that swells and narrows, plate-coral balconies, arched windows, pearl dome with a crown of branches."""
    r = np.random.default_rng(seed); nz, na = 150, 132; z = np.linspace(0, 1, nz); k = r.integers(3, 6); knots = np.linspace(0, 1, k + 2); prof = np.interp(z, knots, np.concatenate([[1.25], r.uniform(.72, 1.12, k) * np.linspace(1, .72, k), [.62]])); ker = np.hanning(25); ker /= ker.sum(); prof = np.convolve(np.pad(prof, 12, "edge"), ker, "valid")
    th = np.linspace(0, 2 * np.pi, na + 1)[:-1]; m = r.integers(5, 9); tw = r.uniform(-1.2, 1.2); Zg, Tg = np.meshgrid(z, th, indexing="ij"); rib = np.abs(np.sin(m * (Tg + tw * Zg) / 2)) ** .6; lean = np.stack([np.interp(z, [0, .5, 1], [0, r.normal(0, .5), r.normal(0, .9)]), np.interp(z, [0, .5, 1], [0, r.normal(0, .5), r.normal(0, .9)])], 1)
    P = np.stack([np.cos(Tg), np.sin(Tg), Zg * H / R], -1).reshape(-1, 3); n = fbm(P * 1.3 + seed * 5, 5, seed).reshape(nz, na); rad = R * prof[:, None] * (.86 + .20 * rib + .13 * n); X = rad * np.cos(Tg) + lean[:, :1]; Y = rad * np.sin(Tg) + lean[:, 1:]; V = [np.stack([X, Y, Zg * H], -1).reshape(-1, 3)]; F = [grid(na, nz, True)]; tip = [np.clip(n * .8 + .2 * rib, 0, 1).ravel() * .35]; mid = [np.zeros(len(F[0]))]

    def add(v, f, t, mt):
        V.append(v); F.append(f); tip.append(np.full(len(v), t) if np.isscalar(t) else t); mid.append(np.full(len(f), mt))
    at = lambda zz: (np.interp(zz, z, prof) * R, np.array([np.interp(zz, z, lean[:, 0]), np.interp(zz, z, lean[:, 1])]))
    zt = .10
    while zt < .93:                                         # storeys
        rr, c = at(zt); nw = max(5, int(rr * 2 * np.pi / 1.35)); off = r.uniform(0, 6.28)
        for i in range(nw):
            if r.random() < .16:
                continue
            a = off + i * 2 * np.pi / nw; o = np.array([math.cos(a), math.sin(a), 0]); loc = R * np.interp(zt, z, prof) * (.86 + .20 * abs(math.sin(m * (a + tw * zt) / 2)) ** .6 + .13 * n[int(zt * (nz - 1)), int((a % 6.2831) / 6.2832 * na) % na]); fr, pa = window_parts(np.array([c[0], c[1], zt * H]) + o * (loc - .02), o, .62 * r.uniform(.85, 1.1), 1.15); add(*fr, 1.0, 1); add(*pa, 0.0, 2)
        if r.random() < .55:                                # a balcony of plate coral under this storey
            nb, nr = 90, 9; b = np.linspace(0, 2 * np.pi, nb + 1)[:-1]; wid = r.uniform(.7, 1.7); s = np.concatenate([np.linspace(0, 1, nr), np.linspace(1, 0, nr)]); under = np.concatenate([np.zeros(nr), np.ones(nr)]); edge = 1 + .16 * np.sin(b * r.integers(3, 6) + r.uniform(0, 6)) + .06 * np.sin(b * 13 + 1) + .03 * np.sin(b * 29); rad_ = rr * .85 + s[:, None] * (wid + rr * .15) * edge; zz = zt * H - .16 + .16 * s[:, None] ** 2 + .05 * np.sin(b * 7) * s[:, None] - under[:, None] * (.10 + .26 * (1 - s[:, None])) + .03 * np.sin(b * 40) * under[:, None] * s[:, None]
            v = np.stack([rad_ * np.cos(b) + c[0], rad_ * np.sin(b) + c[1], zz], -1).reshape(-1, 3); add(v, grid(nb, 2 * nr, True)[:, ::-1], np.repeat(s ** 4, nb), 0)
        zt += 1.9 / H * r.uniform(.95, 1.35)
    rr, c = at(1.0); nb, nr = 60, 30; s = np.linspace(0, 1, nr); b = np.linspace(0, 2 * np.pi, nb + 1)[:-1]; pr = np.interp(s, [0, .12, .30, .5, .7, .85, .94, 1], [.92, 1.10, 1.20, 1.02, .55, .18, .06, .0]) * rr; pr = np.convolve(np.pad(pr, 2, "edge"), np.ones(5) / 5, "valid"); pr[-1] = 0; v = np.stack([np.outer(pr * 1, np.cos(b)) * (1 + .05 * np.abs(np.sin(b * 6))), np.outer(pr, np.sin(b)) * (1 + .05 * np.abs(np.sin(b * 6))), np.repeat((s * rr * 2.6)[:, None], nb, 1)], -1).reshape(-1, 3) + [c[0], c[1], H - .1]; add(v, grid(nb, nr, True), 0.0, 1)
    V, F, _ = join(list(zip(V, F))); return mesh(name, V, F, col, mats, attrs=dict(tip=np.concatenate(tip)), matid=np.concatenate(mid))


def bridge(name, col, mats, a, b, rise=2.0, w=1.5, seed=0):
    """An arch that grew from one tower to the other, with ribs, a railing and holes in its flanks."""
    r = np.random.default_rng(seed); a, b = np.asarray(a, float), np.asarray(b, float); n = 90; u = np.linspace(0, 1, n); C = a + (b - a) * u[:, None]; C[:, 2] += rise * np.sin(np.pi * u); d = (b - a) * [1, 1, 0]; d /= np.linalg.norm(d); s = np.array([-d[1], d[0], 0]); th = np.linspace(0, 2 * np.pi, 41)[:-1]; deep = .55 + 1.5 * np.abs(2 * u - 1) ** 2.2
    prof = np.stack([np.sign(np.cos(th)) * np.abs(np.cos(th)) ** .5, np.sin(th)], 1); X = prof[None, :, 0] * w / 2 * (1 + .06 * np.sin(u * 60))[:, None]; Z = np.where(prof[None, :, 1] > 0, prof[None, :, 1] * .10, prof[None, :, 1] * deep[:, None]); V = C[:, None] + X[..., None] * s + Z[..., None] * [0, 0, 1]; V = V.reshape(-1, 3); V += .10 * fbm(V * 1.1, 4, seed)[:, None] * np.array([1, 1, 1]); parts = [(V, grid(40, n, True))]; mid = [0]; tip = [0.0]
    for sd in (-1, 1):
        rail = C + s * sd * w * .46 + [0, 0, .82]; parts.append(tube(rail, .055, 8)[:2]); mid.append(1); tip.append(0.0)
        for i in range(3, n - 3, 3):
            p = C[i] + s * sd * w * .46; parts.append(tube(np.array([p, p + [0, 0, .28], p + [0, 0, .55], p + [0, 0, .82]]), np.array([.05, .03, .045, .03]), 6)[:2]); mid.append(1); tip.append(0.0)
    V, F, pt = join(parts); return mesh(name, V, F, col, mats, attrs=dict(tip=np.asarray(tip)[pt]), matid=np.asarray(mid)[np.repeat(np.arange(len(parts)), [len(f) for _, f in parts])])


def boat(name, col, seed, sail):
    r = np.random.default_rng(seed); n, k = 26, 15; u = np.linspace(-1, 1, n); a = np.linspace(-1, 1, k); w = .72 * (1 - np.abs(u) ** 2.6) + .015; sh = .20 * u ** 2 + .28 * np.clip(u, 0, 1) ** 3; H = .62; X = w[:, None] * np.sin(a * 1.45) / math.sin(1.45); Z = -H * np.cos(a * 1.45) * (1 - .35 * u[:, None] ** 2) + H * .12 + sh[:, None] + .30; Y = np.repeat(u[:, None] * 2.1, k, 1); hull = np.stack([X, Y, Z], -1).reshape(-1, 3); inn = hull * [.92, .97, 1] + [0, 0, .06]; g = grid(k, n); parts = [(np.concatenate([hull, inn]), np.concatenate([g, g[:, ::-1] + n * k]))]; mt = [0]
    for sd in (0, k - 1):
        parts.append(tube(hull.reshape(n, k, 3)[:, sd] + [0, 0, .02], .035, 6)[:2]); mt.append(1)
    for e_ in (0, n - 1):                                    # stem and stern post: they close the hull
        parts.append(tube(hull.reshape(n, k, 3)[e_, k // 2:] * [0, 1, 1] + [0, .012 * np.sign(e_ - 1), .02], .038, 8)[:2]); mt.append(1)
    parts.append(tube(np.array([[0, .35, 0], [0, .32, 1.9], [0, .30, 3.7]]), [.05, .042, .025], 8)[:2]); mt.append(1); parts.append(tube(np.array([[0, 1.35, .75], [0, -.2, 2.6], [0, -1.55, 4.1]]), [.03, .03, .018], 6)[:2]); mt.append(1)
    for j in range(3):
        parts.append((np.array([[-.55, -.9 + .8 * j, .30], [.55, -.9 + .8 * j, .30], [.55, -.65 + .8 * j, .30], [-.55, -.65 + .8 * j, .30]]), np.array([[0, 1, 2, 3]]))); mt.append(1)
    for z_, L_ in ((.085, 1), (.115, 6)):                    # floor boards over the keel (without them the canal stood inside the boat): one dark floor, six boards a little above it
        co = np.clip((H * .12 + sh + .36 - z_) / (H * (1 - .35 * u ** 2)), -1, 1); fw = np.maximum(w * .93 * np.sin(np.arccos(co)) / math.sin(1.45), .002)
        for j in range(L_):
            e = np.array([-1 + 2 * j / L_ + (.03 if L_ > 1 else 0), -1 + 2 * (j + 1) / L_ - (.03 if L_ > 1 else 0)]); parts.append((np.stack([fw[:, None] * e, np.repeat(u[:, None] * 2.1, 2, 1), np.full((n, 2), z_)], -1).reshape(-1, 3), grid(2, n))); mt.append(0)
    p, q = np.meshgrid(np.linspace(0, 1, 22), np.linspace(0, 1, 18), indexing="ij"); A, B, C = np.array([0, 1.35, .75]), np.array([0, -1.55, 4.1]), np.array([.5, -1.65, .95]); S = A + (B - A) * p[..., None] + (C - A - (B - A) * .0) * 0; S = (1 - p)[..., None] * A + p[..., None] * ((1 - q)[..., None] * B + q[..., None] * C); belly = .75 * np.sin(np.pi * np.clip(p, 0, 1) ** 1.2) * np.sin(np.pi * np.clip(q * .9 + .05, 0, 1)); S[..., 0] += belly + .02 * np.sin(p * 30); parts.append((S.reshape(-1, 3), grid(18, 22))); mt.append(2)
    V, F, pt = join([(v, f if f.shape[1] == 4 else f) for v, f in parts]); stripe = np.zeros(len(V)); stripe[-22 * 18:] = q.ravel(); wd = M(name + "_wood"); o_ = wd.obj(); ws = wd.out(wd.skin(wd.mix(wd.noise(wd.v("MULTIPLY", o_, (9, 1, 9)), 2.0, 5), (.42, .17, .08), (.78, .42, .22)), .45, Coat_Weight=.3)); tr = wkit.surface(name + "_trim", (.95, .88, .78), .35)[0]; sl = M(name + "_sail"); b_ = sl.step(sl.f("SINE", sl.mul(sl.attr("stripe"), 25.0)), -.1, .1); cc = sl.mix(b_, sail[0], sail[1]); ss_ = sl.out(sl.leaf(cc, cc, .7, .55, normal=sl.bump(sl.noise(sl.obj(), 2.0, 4), .05)))
    return mesh(name, V, F, col, [ws, tr, ss_], attrs=dict(stripe=stripe), matid=np.asarray(mt)[np.repeat(np.arange(len(parts)), [len(f) for _, f in parts])])


def polyp(col, gates, mat):
    """The way out: a flower-animal of the reef as big as a gate. Its arms unfold and its mouth is the next world."""
    piv = bpy.data.objects.new("worlds2_gate", None); col.objects.link(piv); piv.matrix_world = wkit.pose(PATH[-1], *EXIT); K = []; rows = ((30, 2.05, 1.5, 0), (30, 2.18, 1.9, .5), (24, 2.3, 2.3, .25)); m_, n_ = 16, 8

    def shape(o):
        V = []
        for (N, R0, L, off) in rows:
            for i in range(N):
                a = 2 * np.pi * (i + off) / N; rad = np.array([math.sin(a), 0, math.cos(a)]); u = np.linspace(0, 1, m_); r = np.random.default_rng(i + int(R0 * 100)); st = clock.lerp(2.75, .75 + .35 * (R0 - 2.05) * -2, o) + r.normal(0, .08); cu = clock.lerp(.9, -1.5, o) + r.normal(0, .15); ang = st + cu * u ** 1.4; st_ = L * (.75 + .25 * o) / (m_ - 1); c = np.cumsum(np.concatenate([[0], np.cos(ang[:-1]) * st_])); d = np.cumsum(np.concatenate([[0], np.sin(ang[:-1]) * st_])); wob = .10 * np.sin(u * 5 + i) * u
                P = rad[None] * (R0 + c)[:, None] + np.array([0, -1, 0]) * d[:, None] + np.cross(rad, [0, 1, 0])[None] * wob[:, None]; w = .145 * (1 - .72 * u) * (R0 / 2.05); w[-2:] *= [1.25, .75]; V.append(tube(P, w, n_)[0])
        return np.concatenate(V)
    st = [shape(o) for o in (0, .33, .66, 1)]; tot = sum(r[0] for r in rows); F = np.concatenate([grid(n_, m_, True) + i * m_ * n_ for i in range(tot)]); al = np.tile(np.repeat(np.linspace(0, 1, m_), n_), tot); t = M("worlds2_arms"); a_ = t.attr("along"); cc = t.ramp(a_, [(0, (.98, .42, .30)), (.45, (1, .66, .38)), (.80, (.72, .96, .74)), (.93, (.98, .95, .80)), (1, (1, .55, .62))]); s_ = t.leaf(cc, t.mix(.3, cc, (1, .9, .6)), .28, .45, normal=t.bump(t.add(t.noise(t.obj(), 30, 4), t.mul(t.f("SINE", t.mul(a_, 150.0)), .15)), .012)); o = mesh("worlds2_arms", st[-1], F, col, t.out(s_), attrs=dict(along=al)); o.parent = piv; o.shape_key_add(name="Basis")
    for i in range(3):
        o.shape_key_add(name=f"s{i}").data.foreach_set("co", st[i].ravel())
    kk, nr = 96, 16; rr = np.linspace(0, 1, nr); th = np.linspace(0, 2 * np.pi, kk + 1)[:-1]; rad = 2.15; G = np.stack([np.outer(rr, np.sin(th)) * rad, .25 * np.outer(rr ** 3, np.ones(kk)) - .25, np.outer(rr, np.cos(th)) * rad], -1).reshape(-1, 3); w = M("worlds2_window"); r_ = w.attr("r"); ang = w.attr("a"); op = w.attr("open", "OBJECT"); wav = w.noise(w.obj(), 1.6, 3); fold = w.f("SINE", w.mul(ang, 24.0)); skin_ = w.leaf(w.mix(w.step(fold, -.6, .9), (.98, .45, .36), (1, .80, .60)), None, .3, .4, normal=w.bump(fold, .05)); hole = w.step(w.sub(w.add(op, w.add(w.mul(fold, .035), w.mul(w.sub(wav, .5), .12))), r_), 0, .07); win = mesh("worlds2_window", G, grid(kk, nr, True), col, w.out(w.blend(hole, skin_, wkit.portal(w.nt))), attrs=dict(r=np.repeat(rr, kk), a=np.tile(th, nr))); win.parent = piv; win["open"] = 0.0; gates.append(win)
    # the lip and the thick ribbed body it sits on, grown onto the last bridge
    v, f, _ = tube(np.stack([np.sin(np.append(th, 0)) * 2.22, 0 * np.append(th, 0) + .05, np.cos(np.append(th, 0)) * 2.22], 1), .20 + .035 * np.sin(np.append(th, 0) * 30), 12, .3, 3); lip = mesh("worlds2_lip", v, f, col, mat, attrs=dict(tip=np.full(len(v), .5))); lip.parent = piv
    return dict(arms=o, window=win)


def build(q="final"):
    c = wkit.collection("worlds2"); r = np.random.default_rng(2); H = dict(col=c, path=PATH, exit=EXIT, gates=[])
    o, m, nt, colr, em = wkit.sky(2, c, [(-1, (.10, .42, .36)), (-.02, (1.0, .78, .60)), (.03, (1.0, .84, .68)), (.13, (.62, .86, .88)), (.32, (.22, .68, .86)), (.65, (.08, .48, .80)), (1, (.05, .36, .72))], 1.0)
    s_ = M.__new__(M); s_.m, s_.nt = m, nt; d = nt.nodes["dir"].outputs[0]; x, y, z = s_.xyz(d); pl = s_.v("SCALE", d, scale=s_.f("DIVIDE", 1.0, s_.f("MAXIMUM", s_.add(z, .10), .05))); cl = s_.step(s_.noise(s_.v("MULTIPLY", pl, (.8, 1.6, 0)), 1.0, 8, .62), .50, .74); nt.links.new(s_.mix(s_.mul(cl, s_.step(z, .0, .16)), colr, (1.30, 1.16, 1.04)), em.inputs[0])
    wkit.sun(2, c, -128, 40, 8.6, (1, .91, .77), .6)          # behind our left shoulder: the fronts of the houses are lit
    pal = [(.95, .22, .18), (1.0, .50, .28), (.98, .70, .56), (.92, .30, .42), (1.0, .62, .36)]; cm = coral_mat("worlds2_coral", pal, cell=17.0); cs = coral_mat("worlds2_sprig", [(.98, .20, .24), (1, .56, .12), (.95, .82, .62), (.55, .20, .55), (.12, .62, .50), (.98, .45, .55)], cell=52.0, big=False); pm = pearl_mat("worlds2_pearl"); gl = M("worlds2_rooms"); q_ = gl.obj(); hz = gl.xyz(q_)[2]; cur = gl.f("SINE", gl.mul(gl.add(gl.xyz(q_)[0], gl.xyz(q_)[1]), 34.0)); roomc = gl.mix(gl.noise(q_, .9, 2), (1, .34, .07), (1, .70, .30)); gm = gl.out(haze(gl, gl.blend(gl.add(.12, gl.mul(gl.n("Fresnel", 1.5), .8)), gl.blend(.35, gl.glow(roomc, gl.mul(gl.step(gl.noise(q_, .6, 2), .30, .70, .15, 1.5), gl.step(cur, -1.0, .4, .55, 1.0))), gl.skin((.16, .06, .035), .7)), gl.n("BsdfGlossy", (1, 1, 1), .04))))
    # water
    wm = M("worlds2_water"); p = wm.pos(); tv = nt_clock(wm); fl = wm.v("ADD", p, wm.vec(wm.mul(tv, .5), wm.mul(tv, -.4), wm.mul(tv, .3))); h = wm.add(wm.noise(fl, 1.3, 4, .55), wm.mul(wm.noise(wm.v("ADD", p, wm.vec(wm.mul(tv, -.8), 0.0, wm.mul(tv, .5))), 4.5, 3), .22)); dep = wm.mix(wm.noise(p, .10, 3), (.01, .24, .20), (.05, .46, .36)); ws = wm.out(haze(wm, wm.skin(dep, .03, IOR=1.33, Normal=wm.bump(h, .06), Subsurface_Weight=0.0), 60, 400)); bpy.ops.mesh.primitive_circle_add(vertices=96, radius=400, fill_type="NGON", location=(0, 0, SEA)); w = bpy.context.object; w.name = "worlds2_water"
    for x_ in w.users_collection:
        x_.objects.unlink(w)
    c.objects.link(w); w.data.materials.append(ws)
    # towers: four beside the way, the rest repeats
    T = [tower(f"worlds2_t{i}", c, [cm, pm, gm], 20 + i, H=h_, R=R_) for i, (h_, R_) in enumerate(((22, 2.7), (30, 3.3), (17, 2.4), (26, 3.0), (36, 3.8)))]
    P = [(-7.2, 9.0), (7.6, 13.5), (-7.8, 21.5), (8.2, 25.5), (-14, 14), (14.5, 7), (6.8, 3.2)]; K = [0, 1, 3, 2, 4, 4, 2]; Y = list(r.uniform(0, 6, len(P))); S = [1, 1, 1, 1, 1.05, 1.1, .8]
    while len(P) < 96:
        a, d_ = r.uniform(-1.9, 1.9), 26 * (r.random() ** .7 * 12 + 1) ** .92; p_ = (d_ * math.sin(a), 12 + d_ * math.cos(a)); cw = 5.5 + .07 * abs(p_[1])
        if abs(p_[0]) < cw or min(math.hypot(p_[0] - u, p_[1] - v) for u, v in P) < 8 + .02 * d_ or math.hypot(*p_) > 380:
            continue
        P.append(p_); K.append(int(r.integers(0, 5))); Y.append(r.uniform(0, 6)); S.append(r.uniform(.8, 1.35) * (1 + d_ / 420))
    P = np.array([(a, b, SEA - 1.2) for a, b in P]); swarm("worlds2_towers", c, T, P, yaw=np.array(Y), scale=np.array(S), which=np.array(K), seed=1)
    # reefs and gardens at the feet, on the terraces and along the canal
    sp = [branch(f"worlds2_b{i}", c, cs, 40 + i, h=1.7, thick=t_, deep=d_) for i, (t_, d_) in enumerate(((.060, 4), (.085, 4), (.045, 5)))] + [branch(f"worlds2_fan{i}", c, cs, 60 + i, h=2.3, fan=True, thick=.030, deep=6) for i in range(2)]
    V_, F_ = sphere(36, 24); W = V_ * (1 + .06 * fbm(V_ * 2, 3, 3))[:, None]; bm_ = M("worlds2_brain"); q_ = bm_.obj(); lab = bm_.f("SINE", bm_.mul(bm_.noise(q_, 3.4, 3, .45), 46.0)); sp.append(mesh("worlds2_brain", W * [1, 1, .72], F_, c, bm_.out(haze(bm_, bm_.skin(bm_.mix(bm_.step(lab, -.4, .6), (.35, .55, .22), (.96, .86, .52)), .6, Normal=bm_.bump(lab, .03))))))
    G, GS, GK = [], [], []

    def terrace(x, y, z_, R, seed, sup=True):
        rr = np.random.default_rng(seed); nb, nr = 120, 12; b = np.linspace(0, 2 * np.pi, nb + 1)[:-1]; s = np.concatenate([np.linspace(0, 1, nr), np.linspace(1, 0, nr)]); un = np.concatenate([np.zeros(nr), np.ones(nr)]); e = 1 + .13 * np.sin(3 * b + rr.uniform(0, 6)) + .07 * np.sin(7 * b + 2) + .025 * np.sin(23 * b); rad = R * s[:, None] * e; zz = .10 * s[:, None] ** 3 + .03 * np.sin(5 * b + rad) - un[:, None] * (.12 + .55 * (1 - s[:, None]) ** 1.5) + .02 * np.sin(44 * b) * un[:, None] * s[:, None]; v = np.stack([rad * np.cos(b), rad * np.sin(b), zz], -1).reshape(-1, 3); o = mesh(f"worlds2_terrace{seed}", v, grid(nb, 2 * nr, True)[:, ::-1], c, cm, attrs=dict(tip=np.repeat(np.where(un > 0, .1, s ** 5), nb))); o.location = (x, y, z_)
        if sup:
            v, f, _ = tube(curve([(x, y, SEA - 1), (x + .3, y - .2, (SEA + z_) / 2), (x, y, z_ - .3)], 24), np.linspace(.75, .42, 24) * R * .42, 28, .5, seed); mesh(f"worlds2_foot{seed}", v, f, c, cm, attrs=dict(tip=np.zeros(len(v))))
        for _ in range(int(9 * R)):
            a, d_ = rr.uniform(0, 6.28), R * rr.uniform(.62, .95); G.append((x + d_ * math.cos(a), y + d_ * math.sin(a), z_ + .02)); GS.append(rr.uniform(.18, .55)); GK.append(rr.integers(0, 6))
    terrace(3.7, 11.8, -.85, 1.75, 1); terrace(-3.9, 5.6, -1.5, 1.5, 2); terrace(4.4, 6.0, -2.0, 1.7, 3); terrace(-4.3, 14.8, -.3, 1.9, 4); terrace(4.6, 18.8, .4, 2.0, 5); terrace(-3.6, 1.8, -2.4, 1.2, 6)
    G = [g for g in G]; keep = [i for i, g in enumerate(G) if not (math.hypot(g[0] - 3.35, g[1] - 11.6) < .95)]; G = [G[i] for i in keep]; GS = [GS[i] for i in keep]; GK = [GK[i] for i in keep]
    for p_ in P[:60]:                                       # reef round every foot, just above the water
        for _ in range(9):
            a, d_ = r.uniform(0, 6.28), r.uniform(2.6, 4.6); G.append((p_[0] + d_ * math.cos(a), p_[1] + d_ * math.sin(a), SEA - .25)); GS.append(r.uniform(.6, 1.5)); GK.append(r.integers(0, 6))
    G = np.array(G); ok = ~((np.abs(G[:, 0]) < 1.9) & (G[:, 1] < 16)); G, GS, GK = G[ok], np.array(GS)[ok], np.array(GK)[ok]; swarm("worlds2_gardens", c, sp, G, yaw=r.uniform(0, 6, len(G)), scale=GS, which=GK, sway_rot=.0, seed=2)
    for i, (a, b, ri) in enumerate((((-6.2, 9.5, 1.7), (6.6, 12.4, 2.3), 2.4), ((-7, 21.5, 2.4), (7.6, 24.5, 3.0), 2.6), ((-13, 34, 5), (12, 38, 6), 3.0), ((6.2, 4.0, 3.6), (13.5, 7.0, 5.0), 1.0), ((-13, 15, 6), (-7, 20.5, 7), 1.0))):
        bridge(f"worlds2_bridge{i}", c, [cm, pm], a, b, ri, 1.5, i)
    # boats, lanterns, birds
    B = [boat(f"worlds2_boat{i}", c, i, s) for i, s in enumerate((((.98, .92, .82), (.95, .32, .26)), ((.96, .90, .78), (.10, .56, .48)), ((1, .74, .40), (.98, .94, .84))))]; bp = np.array([(-2.4, 9.5), (2.2, 15.5), (-1.6, 21), (2.8, 27), (-3.5, 34), (1, 42), (5, 52), (-6, 60), (12, 33), (-13, 44), (3, 74), (-9, 86), (16, 66), (-22, 70)], float); swarm("worlds2_boats", c, B, np.c_[bp, np.full(len(bp), SEA + .02)], yaw=r.uniform(-.7, .7, len(bp)) + np.where(np.arange(len(bp)) % 2, math.pi, 0), vel=np.stack([0 * bp[:, 0], np.where(np.arange(len(bp)) % 2, -.9, .9), 0 * bp[:, 0]], 1), sway=(0, 0, .04), sway_hz=.4, sway_rot=.03, t0=46, seed=3)
    V_, F_ = sphere(20, 14); ln = M("worlds2_lantern"); lz = ln.xyz(ln.obj())[2]; lx, ly, _z = ln.xyz(ln.obj()); rib = ln.step(ln.f("COSINE", ln.mul(ln.f("ARCTAN2", ly, lx), 8.0)), .90, .99); lit = ln.mul(ln.step(lz, .19, -.10), ln.sub(1.0, ln.mul(rib, .7))); lc = ln.mix(rib, (1, .60, .26), (.55, .16, .04)); lan = mesh("worlds2_lantern", np.concatenate([V_ * [.13, .13, .17] * (1 + .06 * np.sin(np.arctan2(V_[:, 1], V_[:, 0]) * 8))[:, None], V_ * [.035, .035, .03] + [0, 0, .18]]), np.concatenate([F_, F_ + len(V_)]), c, ln.out(ln.n("AddShader", ln.leaf(lc, lc, .4, .6), ln.glow((1, .36, .05), ln.add(.06, ln.mul(lit, .50)))))); L, parts = [], []
    for i, (a, b, sag) in enumerate((((-5.6, 8.0, 2.6), (4.2, 10.6, 3.0), 1.0), ((-5.8, 11.5, 4.6), (6.0, 13.5, 4.4), 1.4), ((5.4, 4.4, 1.7), (3.8, 11.0, 2.0), .7), ((-5.6, 9.5, .9), (-4.6, 14.0, 1.7), .5), ((-6, 20, 3.4), (6.6, 25, 3.8), 1.3), ((-6, 18, 6), (7, 14, 6.5), 1.5))):
        u = np.linspace(0, 1, 40); C = np.asarray(a) + (np.asarray(b) - a) * u[:, None]; C[:, 2] -= sag * 4 * u * (1 - u); parts.append(tube(C, .010, 5)[:2]); L += [tuple(C[j] - [0, 0, .20]) for j in range(3, 38, 4)]
    V, F, _ = join(parts); mesh("worlds2_strings", V, F, c, wkit.surface("worlds2_string", (.35, .2, .12), .8)[0]); swarm("worlds2_lanterns", c, [lan], np.array(L), scale=r.uniform(.8, 1.35, len(L)), sway=(.02, .02, 0), sway_hz=.6, seed=5)
    # the people who were waiting for us
    H["folk"] = []
    for i, (p_, yaw, kind, size, tone, cloth, sk, ph) in enumerate((((3.05, 11.7, -.80), 155, "jump", 1.0, (.34, .18, .10), ((.04, .50, .46), (.98, .90, .74)), 1, 0), ((2.42, 12.05, -.80), 165, "jump", .70, (.42, .24, .15), ((1, .80, .22), (.95, .30, .25)), .3, .30), ((-3.7, 14.6, -.24), -165, "wave", 1.0, (.16, .078, .045), ((.98, .94, .88), (.92, .26, .22)), 1, .5), ((-3.7, 5.7, -1.44), -140, "hug", .96, (.50, .30, .20), ((.96, .36, .28), (1, .84, .60)), .8, .2), ((.35, 11.05, 4.15), 180, "wave", .95, (.40, .22, .13), ((.10, .46, .60), (.98, .88, .70)), .7, .7))):
        o = folk.person(f"worlds2_p{i}", c, 30 + i, tone, cloth=cloth, kind=kind, size=size, skirt=sk, curly=(1.2, .8, 1.6, .2, .6)[i]); o.location = p_; folk.face(o, (.1 * p_[0], p_[1] - 3.6)); H["folk"].append((o, ph))
    H["gate"] = polyp(c, H["gates"], cm); H["clock"] = wm.nt
    P_ = wkit.pose; H["views"] = [P_((0, 0, .3), 0, 3), P_((-1, 3, 0), 22, 2), P_((1, 2, 1.5), -28, 6), P_((0, 6, 5), 3, -8), P_((2, -2, 2), 40, 8), P_((-2, 8, 0), 12, 5), P_((0, -6, 3), -8, 4), P_((1.6, 7.5, -.2), 22, -2), P_((-3, 17, 3), 15, 5), P_((4, 20, 7), -20, -2)]
    return H


def nt_clock(m):
    n = m.nt.nodes.new("ShaderNodeValue"); n.name = "t"; return n.outputs[0]


def animate(H, f0, f1):
    fr = np.arange(f0 - 1, f1 + 2); T = fr / 60; wkit.keys(H["clock"], 'nodes["t"].outputs[0].default_value', fr, T)
    for i, (o, ph) in enumerate(H["folk"]):
        hello.greet(o, fr, T, ph, folk, way.ENTER[2] / 60 + .05 + .02 * (o.location[1] - 5), aside=-70 if o.location[0] > 0 else 70, air=(.48, .52, None, None, None)[i])
    op = np.array([clock.smoother(way.ENTER[2] / 60 - .20, way.ENTER[3] / 60 - .40, t) for t in T]); w = np.interp
    for i in range(3):
        wkit.keys(H["gate"]["arms"].data.shape_keys, f'key_blocks["s{i}"].value', fr, w(op * 3, np.arange(4), np.eye(4)[i]))
    wkit.keys(H["gate"]["window"], '["open"]', fr, np.array([[.06 + 1.08 * clock.smoother(way.ENTER[2] / 60 - .12, way.ENTER[3] / 60 - .46, t)] for t in T]))
