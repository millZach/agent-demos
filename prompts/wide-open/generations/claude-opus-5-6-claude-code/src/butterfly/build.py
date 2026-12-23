"""Models the butterfly and saves assets/butterfly.blend. In Blender on the farm:  tools/b light butterfly/build.py
Collections: butterfly (the hero: butterfly_root and everything under it) and butterfly_light (LOD 1 and 2: body, wing_R, wing_L each; api.py makes the 24 phases from them)."""
import math, os, sys, time
ME = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [ME, os.path.join(os.path.dirname(ME), "src")]
import bpy, numpy as np
import look, wing as W, nodes

MM = .001; FRAME = {"F": (-1.0, -10.0, 68.5, 50.0), "H": (-5.5, -57.5, 57.5, 68.5)}      # same as in maps.py
ATLAS = {"F": (0, .5), "H": (0, 0)}
HEAD, WAIST, NECK = (0, 6.0, -.3), (0, -4.0, -.6), None
LEGS = {0: ((1.1, 3.6, -3.3), 5.2, 5.0, 4.6), 1: ((1.4, .7, -3.8), 7.4, 7.2, 6.6), 2: ((1.4, -2.2, -3.6), 7.8, 8.4, 7.4)}       # hip (right side), femur, tibia, foot, mm


def outward(v, f):
    """Turns every closed piece's faces outwards (pieces are told apart by the arrays they come in)."""
    v = np.asarray(v, float); q = np.vstack([np.c_[x[:, 0], x[:, 1], x[:, 2]] if x.shape[1] == 3 else np.vstack([x[:, [0, 1, 2]], x[:, [0, 2, 3]]]) for x in f]); vol = np.einsum("ij,ij->", v[q[:, 0]], np.cross(v[q[:, 1]], v[q[:, 2]])); return [x[:, ::-1] for x in f] if vol < 0 else f


def mesh(name, v, f, mats, uv=None, slot=None, smooth=True, col=None, parent=None, loc=(0, 0, 0), attr=None):
    """v in mm. f: list of arrays (n, 3) or (n, 4). uv per vertex."""
    f = [np.asarray(x, int) for x in (f if isinstance(f, list) else [f]) if len(x)]; m = bpy.data.meshes.new(name); v = np.asarray(v, float); m.vertices.add(len(v)); m.vertices.foreach_set("co", (v * MM).ravel())
    lv = np.concatenate([x.ravel() for x in f]); n = np.concatenate([np.full(len(x), x.shape[1]) for x in f]); m.loops.add(len(lv)); m.loops.foreach_set("vertex_index", lv); m.polygons.add(len(n)); m.polygons.foreach_set("loop_start", np.r_[0, np.cumsum(n)[:-1]])
    if smooth:
        m.polygons.foreach_set("use_smooth", np.ones(len(n), bool))
    if slot is not None:
        m.polygons.foreach_set("material_index", np.concatenate([np.full(len(x), k) for x, k in zip(f, slot)]) if isinstance(slot, list) else slot)
    if uv is not None:
        l = m.uv_layers.new(name="UVMap"); l.data.foreach_set("uv", np.asarray(uv, float)[lv].ravel())
    for k, (kind, val) in (attr or {}).items():
        a = m.attributes.new(k, kind, "POINT"); a.data.foreach_set("vector" if kind == "FLOAT_VECTOR" else "value", np.asarray(val, float).ravel())
    m.update(calc_edges=True); m.validate()
    for x in mats:
        m.materials.append(x)
    o = bpy.data.objects.new(name, m); (col or HERO).objects.link(o); o.rotation_mode = "QUATERNION"; o.parent = parent; o.location = np.array(loc) * MM; return o


def grid(nu, nv, close=False):
    i, j = np.meshgrid(np.arange(nu - 1), np.arange(nv if close else nv - 1), indexing="ij"); a = i * nv + j; b = i * nv + (j + 1) % nv; return np.stack([a, a + nv, b + nv, b], -1).reshape(-1, 4)


def tube(p, r, sides=7, up=(0, 0, 1), cap=True, flat=1.0):
    """A tube along the points p with half thickness r (one each)."""
    p = np.asarray(p, float); r = np.broadcast_to(np.asarray(r, float), len(p)); t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1)[:, None] + 1e-12; u = np.broadcast_to(np.asarray(up, float), p.shape); s = np.cross(t, u); s /= np.linalg.norm(s, axis=1)[:, None] + 1e-12; n = np.cross(s, t)
    a = np.linspace(0, 2 * math.pi, sides, endpoint=False); v = p[:, None] + r[:, None, None] * (np.cos(a)[None, :, None] * s[:, None] + flat * np.sin(a)[None, :, None] * n[:, None]); v = v.reshape(-1, 3); f = [grid(len(p), sides, True)]
    if cap:
        k = len(v); v = np.vstack([v, p[0] - t[0] * r[0] * .6, p[-1] + t[-1] * r[-1] * .6]); j = np.arange(sides); e = (len(p) - 1) * sides; f.append(np.vstack([np.c_[np.full(sides, k), j, (j + 1) % sides], np.c_[np.full(sides, k + 1), e + (j + 1) % sides, e + j]]))
    return v, f


def join(parts):
    """[(v, [faces], ...)] into one."""
    V, F, o = [], [], 0
    for v, f in parts:
        f = outward(np.asarray(v) - np.mean(v, 0), f); V.append(v); F += [x + o for x in f]; o += len(v)
    q = [x for x in F if x.shape[1] == 4]; t = [x for x in F if x.shape[1] == 3]; return np.vstack(V), ([np.vstack(q)] if q else []) + ([np.vstack(t)] if t else [])


def cross(w):
    """The bowed vein that closes the cell in the middle of the wing."""
    c = np.array(w.k["cross"], float); u = np.linspace(0, 1, 60); k = np.linspace(0, 1, len(c)); f = lambda y: np.convolve(np.pad(np.interp(u, k, y), 9, "reflect", reflect_type="odd"), np.ones(19) / 19, "valid"); return f(c[:, 1]), f(c[:, 0]), np.full(60, .075)


def hero_wing(name, root, mats):
    k, side = name; w = W.Wing(name); mir = side == "L"; na, ns = 170, 150; a = np.linspace(0, 1, na); a = a + .012 * np.sin(a * 2 * math.pi) * -1; s = np.linspace(0, 1, ns) ** .85
    A, S = np.meshgrid(a, s, indexing="ij"); S = S * (1 - (1 - w.rim(A)) * W.step(.72, 1, S)); v = [w.place(A, S).reshape(-1, 3)]; uvP = [w.P(A, S).reshape(-1, 2)]; aa, ss = [A.ravel()], [S.ravel()]; faces, slot, off = [grid(na, ns)], [0], na * ns
    # veins: real tubes, half sunk in the membrane, thinning towards the rim
    lines = [(w.vein(n)) for n in w.names()] + [cross(w)]
    g = np.linspace(0, .985, 150); lines.append((np.full(150, .0025), g, np.interp(g, [0, .4, 1], [.42, .27, .11])))                                               # the strong front edge
    g = np.linspace(.02, .98, 260); lines.append((g, w.rim(g) - .0008, np.full(260, .05)))                                                                      # a thin rim
    if k == "F":
        g = np.linspace(.0, .97, 110); lines.append((np.full(110, .997), g, np.interp(g, [0, .4, 1], [.18, .09, .06])))
    for va, vs, r in lines:
        vs = np.minimum(vs, w.rim(va)); p = w.place(va, vs); keep = np.r_[True, np.linalg.norm(np.diff(p, axis=0), axis=1) > 1e-3]; va, vs, r, p = va[keep], vs[keep], r[keep], p[keep]; q, f = tube(p, r, 6); f = outward(q - q.mean(0), f); v.append(q); m = len(p); ia = np.r_[np.repeat(np.arange(m), 6), 0, m - 1]
        aa.append(va[ia]); ss.append(vs[ia]); uvP.append(w.P(va[ia], vs[ia])); faces += [x + off for x in f]; slot += [1] * len(f); off += len(q)
    # the fringe: hair scales along the margin, two layers, dark with white in the middle of each cell
    fa, white, ln = w.fringe(5200 if k == "F" else 5600); r = np.random.default_rng(w.seed + 95); fs = w.rim(fa) - r.uniform(0, .004, len(fa)); p0 = w.place(fa, fs); d = p0 - w.place(fa, fs - .02); d /= np.linalg.norm(d, axis=1)[:, None]; side_ = np.cross(d, [0, 0, 1.0]); side_ /= np.linalg.norm(side_, axis=1)[:, None]
    sway = r.normal(0, .11, len(fa))[:, None] * side_ + r.normal(0, .10, len(fa))[:, None] * np.array([0, 0, 1.0]); d1 = d + sway; wd = r.uniform(.020, .040, len(fa))[:, None]; l = ln[:, None]
    q = np.stack([p0 - side_ * wd * .7, p0 + side_ * wd * .7, p0 + d1 * l * .55 + side_ * wd, p0 + d1 * l * .55 - side_ * wd, p0 + (d1 + sway * .5) * l], 1).reshape(-1, 3); i = np.arange(len(fa)) * 5
    v.append(q); aa.append(np.repeat(fa, 5)); ss.append(np.repeat(fs, 5)); uvP.append(np.repeat(w.P(fa, fs), 5, 0)); q4 = np.c_[i, i + 1, i + 2, i + 3] + off; t3 = np.c_[i + 3, i + 2, i + 4] + off
    faces += [q4[~white], q4[white], t3[~white], t3[white]]; slot += [2, 3, 2, 3]; off += len(q)
    v, aa, ss, uvP = np.vstack(v), np.concatenate(aa), np.concatenate(ss), np.vstack(uvP); x0, y0, bw, bh = FRAME[k]; uv = np.c_[(uvP[:, 0] - x0) / bw, (uvP[:, 1] - y0) / bh]
    dlo = w.place(aa, np.minimum(ss + .01, 1)) - w.place(aa, np.minimum(ss + .01, 1) - .02); dlo /= np.linalg.norm(dlo, axis=1)[:, None] + 1e-9
    if mir:
        v = v * [-1, 1, 1]; dlo = dlo * [-1, 1, 1]; faces = [f[:, ::-1] for f in faces]
    h = np.array(W.HINGE[k]) * ([-1, 1, 1] if mir else 1); o = mesh(f"butterfly_{k}_{side}", v, faces, [mats["wing_" + name], mats["vein"], mats["fringe"], mats["fringe_white"]], uv, slot, parent=root, loc=h, attr=dict(flow=("FLOAT_VECTOR", dlo)))
    o.shape_key_add(name="Basis")
    for n, dz in (("bend", 10 * ss**2.2 * (W.step(1.04, .66, aa) if k == "H" else 1)), ("twist", 9 * (aa - .35) * ss**1.4 * (W.step(1.02, .70, aa) if k == "H" else 1)), ("ripple", 1.6 * np.sin(aa * 7 + ss * 5) * W.step(.35, 1, ss))):
        key = o.shape_key_add(name=n); key.slider_min, key.slider_max = -3, 3; key.data.foreach_set("co", ((v + np.c_[0 * dz, 0 * dz, dz]) * MM).ravel())
    return o


def ball(c, r, nu=48, nv=64, f=None):
    """An ellipsoid with its poles along y. f(dir, p) may push points about."""
    a = np.linspace(0, math.pi, nu); b = np.linspace(0, 2 * math.pi, nv, endpoint=False); A, B = np.meshgrid(a, b, indexing="ij"); d = np.stack([np.sin(A) * np.cos(B), np.cos(A), np.sin(A) * np.sin(B)], -1).reshape(-1, 3); p = d * np.array(r)
    if f:
        p = f(d, p)
    return p + np.array(c), [grid(nu, nv, True)[:, ::-1]], d


def thorax_shape(d, p):
    p = p.copy(); p[:, 2] += .5 * np.exp(-((p[:, 1] - .8) / 2.6) ** 2) * (d[:, 2] > 0) * d[:, 2]; p[:, 0] *= 1 + .10 * np.exp(-((p[:, 1] - 1) / 2) ** 2); return p


def fur(name, roots, dirs, length, radius, parent, mat, seed, droop=.25, col=None, pts=5, spread=.22):
    r = np.random.default_rng(seed); n = len(roots); l = (np.broadcast_to(length, n) * r.uniform(.65, 1.2, n))[:, None]; d = dirs + r.normal(0, spread, (n, 3)); d /= np.linalg.norm(d, axis=1)[:, None]; b = r.normal(0, .25, (n, 3)) + [0, -droop, -.06]
    u = np.linspace(0, 1, pts)[None, :, None]; p = roots[:, None] + d[:, None] * l[:, None] * u + b[:, None] * l[:, None] * u**2 * .6; c = bpy.data.hair_curves.new(name); c.add_curves([pts] * n); c.attributes["position"].data.foreach_set("vector", (p * MM).astype(np.float32).ravel())
    q = c.attributes.get("radius") or c.attributes.new("radius", "FLOAT", "POINT"); q.data.foreach_set("value", (np.broadcast_to(radius * np.array([1, 1, .85, .6, .15])[:pts], (n, pts)) * r.uniform(.7, 1.25, (n, 1)) * MM).astype(np.float32).ravel()); c.materials.append(mat)
    o = bpy.data.objects.new(name, c); (col or HERO).objects.link(o); o.parent = parent; return o


def body(root, m):
    r = np.random.default_rng(5); v, f, d = ball((0, 0, -.9), (3.1, 5.6, 3.3), 60, 80, thorax_shape); f = outward(v, f); th = mesh("butterfly_thorax", v, f, [m["body"]], parent=root)
    # fur, combed backwards, longer on the shoulders
    n = 15000; g = r.normal(0, 1, (n, 3)); g /= np.linalg.norm(g, axis=1)[:, None]; p = thorax_shape(g, g * (3.1, 5.6, 3.3)) + (0, 0, -.9); nn = g / (3.1, 5.6, 3.3); nn /= np.linalg.norm(nn, axis=1)[:, None]
    fur("butterfly_fur", p, nn * .75 + np.array([0, -.75, 0]), 1.25 + .8 * np.clip(g[:, 2], 0, 1) * (np.abs(g[:, 0]) > .35), .016, root, m["fur"], 6)
    # abdomen: eight rings that overlap, a little higher than wide, thinning to a blunt tip
    nu, nv = 150, 56; t = np.linspace(0, 1, nu); R = np.interp(t, [0, .06, .2, .5, .75, .9, .97, 1], [1.0, 1.75, 2.15, 2.2, 1.65, 1.05, .62, .05]); R = np.convolve(np.pad(R, 4, "edge"), np.ones(9) / 9, "valid"); R[-1] = .02
    ph = (t * 8.3) % 1; R = R * (1 - .085 * np.exp(-(ph / .10) ** 2) - .02 * np.exp(-((1 - ph) / .05) ** 2) + .025 * ph); a = np.linspace(0, 2 * math.pi, nv, endpoint=False); y = -19.2 * t; z = -.9 * t - .9 * t**2; v = np.stack([R[:, None] * np.cos(a) * .92, np.broadcast_to(y[:, None], (nu, nv)), z[:, None] + R[:, None] * np.sin(a) * np.where(np.sin(a) > 0, 1.08, .95)], -1).reshape(-1, 3)
    ab = mesh("butterfly_abdomen", v, outward(v - v.mean(0), [grid(nu, nv, True)]), [m["body"]], parent=root, loc=WAIST); ab.shape_key_add(name="Basis"); tt = np.repeat(t, nv); key = ab.shape_key_add(name="curl"); key.slider_min, key.slider_max = -2, 2; key.data.foreach_set("co", ((v + np.c_[0 * tt, 1.0 * tt**2, -6 * tt**2]) * MM).ravel())
    i = r.integers(8 * nv, (nu - 10) * nv, 6500); fur("butterfly_fur_abdomen", v[i] + r.normal(0, .06, (6500, 3)), np.c_[v[i][:, 0] * .28, np.full(6500, -1.0), (v[i][:, 2] - z[i // nv]) * .28], .55, .011, ab, m["fur"], 7, .1, spread=.12)
    i = r.integers(0, 14 * nv, 2200); fur("butterfly_fur_waist", v[i], np.c_[v[i][:, 0] * .3, np.full(2200, -.8), v[i][:, 2] * .3], 1.5, .015, ab, m["fur"], 8, .2)
    # head: capsule, big eyes, palps, coiled tongue
    H = np.array(HEAD); v, f, d = ball((0, 1.1, 0), (1.45, 1.45, 1.5)); f = outward(v - v.mean(0), f); hd = mesh("butterfly_head", v, f, [m["body"]], parent=root, loc=H); n = 2600; g = r.normal(0, 1, (n, 3)); g /= np.linalg.norm(g, axis=1)[:, None]; g = g[np.abs(g[:, 0]) < .78]; fur("butterfly_fur_head", g * 1.45 + (0, 1.1, 0), g + [0, .15, .25], .75, .013, hd, m["fur"], 9, .0)
    ev = [ball((sx * 1.18, 1.55, .12), (.92, 1.12, 1.25), 40, 48)[:2] for sx in (1, -1)]; v, f = join(ev); mesh("butterfly_eyes", v, f, [m["eye"]], parent=hd)
    pal = []; pr, pd = [], []
    for sx in (1, -1):
        u = np.linspace(0, 1, 12); p = np.c_[sx * (.42 + .10 * u), 2.1 + 1.5 * u, -.75 + 1.7 * u**1.3]; pal.append(tube(p, np.interp(u, [0, .5, 1], [.30, .36, .10]), 10)); i = r.integers(0, 12, 500); an = r.uniform(0, 6.28, 500); nn = np.c_[np.cos(an), 0 * an, np.sin(an)]; pr.append(p[i] + nn * .28); pd.append(nn * .5 + [0, .9, .8])
    v, f = join(pal); mesh("butterfly_palps", v, f, [m["body"]], parent=hd); fur("butterfly_fur_palps", np.vstack(pr), np.vstack(pd), .55, .013, hd, m["fur"], 10, 0)
    u = np.linspace(0, 1, 160); an = u * 2 * math.pi * 2.7 + math.pi / 2; rr = 1.15 * (1 - u) ** .8 + .18; c = np.array([0, 2.05, -1.95]); p = c + np.c_[.10 * np.sin(u * 9), rr * np.cos(an), rr * np.sin(an)]; v, f = join([tube(p, np.interp(u, [0, 1], [.19, .07]), 8, (1, 0, 0))]); mesh("butterfly_tongue", v, f, [m["tongue"]], parent=hd)
    # antennae: thin, ringed, ending in a slim club
    for sx, nm in ((1, "R"), (-1, "L")):
        u = np.linspace(0, 1, 90); L = 29.0; p = np.c_[sx * (1.4 * u**2 + .25 * np.sin(u * 5)), L * u, 1.2 * u**2 - 1.0 * u**4]; rr = np.interp(u, [0, .03, .06, .72, .84, .94, 1], [.24, .20, .115, .095, .20, .27, .11]); v, f = join([tube(p, rr, 9)])
        o = mesh(f"butterfly_antenna_{nm}", v, f, [m["antenna"]], parent=hd, loc=(sx * .55, 1.9, 1.15)); o.shape_key_add(name="Basis"); q = np.r_[np.repeat(u, 9), 0, 1]
        for kn, dv in (("bend", np.c_[0 * q, -1.2 * q**2, 7 * q**2.2]), ("side", np.c_[sx * 6 * q**2.2, 0 * q, 0 * q])):
            key = o.shape_key_add(name=kn); key.slider_min, key.slider_max = -3, 3; key.data.foreach_set("co", ((v + dv) * MM).ravel())
    # legs: thigh, shin with spines, five-part foot with two claws. Each lies along its own +y, its outer side is +z
    for k, (hip, lf, lt, lg) in LEGS.items():
        def spines(n, l, rad, size):
            out = []
            for i in range(n):
                y, an = l * (.15 + .8 * i / n), r.uniform(0, 6.28); c = np.array([math.cos(an) * rad, y, math.sin(an) * rad]); d = np.array([math.cos(an) * .55, .85, math.sin(an) * .55]); out.append(tube(np.array([c, c + d * size * .5, c + d * size]), [.035, .025, .006], 4))
            return out
        u = np.linspace(0, 1, 26); parts = {}
        parts["femur"] = [tube(np.c_[0 * u, lf * u, .16 * np.sin(u * math.pi)], np.interp(u, [0, .04, .35, .8, .95, 1], [.20, .30, .40, .26, .27, .20]), 12, flat=.85)] + spines(9, lf, .3, .35)
        parts["tibia"] = [tube(np.c_[0 * u, lt * u, -.10 * np.sin(u * math.pi)], np.interp(u, [0, .04, .1, .6, .93, 1], [.17, .23, .18, .16, .22, .15]), 10)] + spines(22, lt, .15, .5) + spines(2, lt * .98, .2, .9)
        u = np.linspace(0, 1, 60); seg = np.interp(u, [0, .42, .60, .74, .86, 1], np.arange(6)); fr = seg % 1; rr = np.interp(u, [0, 1], [.15, .105]) * (.78 + .36 * np.sin(np.clip(fr, 0, 1) * math.pi) ** .5); foot = [tube(np.c_[0 * u, lg * u, 0 * u], rr, 9)] + spines(26, lg, .1, .28)
        for sx in (1, -1):
            c = np.linspace(0, 1, 9); foot.append(tube(np.c_[sx * (.05 + .20 * np.sin(c * 2.2)), lg - .05 + .42 * c - .12 * c**2, -.42 * c**1.8 + .05], .055 * (1 - c * .9), 6))
        foot.append(ball((0, lg + .06, -.03), (.10, .14, .07), 10, 12)[:2]); parts["foot"] = foot
        hips = {"R": np.array(hip, float), "L": np.array(hip, float) * [-1, 1, 1]}
        for part, ps in parts.items():
            v, f = join(ps); o = mesh(f"butterfly_leg{k}_{part}_R", v, f, [m["leg"]], parent=root, loc=hips["R"]); q = o.copy(); q.name = f"butterfly_leg{k}_{part}_L"; HERO.objects.link(q); q.location = hips["L"] * MM
    return th


def wing_fur(o, name, mat):
    """Long hair where the wings leave the body, so that no joint shows."""
    k, side = name; w = W.Wing(name); r = np.random.default_rng(w.seed + 300); n = 2600 if k == "F" else 3600; mir = np.array([-1, 1, 1]) if side == "L" else np.ones(3)
    a = r.uniform(.03, .99, n) if k == "F" else 1 - r.uniform(0, 1, n) ** 1.6 * .8; s = (r.uniform(0, 1, n) ** 1.7 * .15 + .004) if k == "F" else np.where(a > .84, r.uniform(0, .42, n), r.uniform(0, 1, n) ** 1.7 * .20 + .004)
    up = r.uniform(0, 1, n) < .62; p = w.place(a, s, np.where(up, .05, -.05)); d = w.place(a, s + .02) - w.place(a, s); d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9; fur(f"butterfly_fur_{name}", p * mir, (d + np.c_[0 * a, 0 * a, np.where(up, 1, -1) * np.where(s < .2, .26, .09)]) * mir, np.where(s < .2, 1.8, .95), .0105, o, mat, w.seed + 301, .05, spread=.11)


def lights(m):
    """LOD 1 (about 2000 points) and LOD 2 (about 150): body, wing_R, wing_L. The wings turn about their own y axis at (+-2.6, 0, 1.2) mm."""
    for lod, na, ns in ((1, 15, 17), (2, 5, 6)):
        for side in "RL":
            V, F, U, o = [], [], [], 0
            for k in "HF":
                w = W.Wing(k + "R"); a = np.linspace(0, 1, na); s = np.linspace(0, 1, ns) ** .8; A, S = np.meshgrid(a, s, indexing="ij"); p = w.place(A, S).reshape(-1, 3) + np.array(W.HINGE[k]) - [2.6, 0, 1.2] + [0, 0, .25 if k == "F" else -.25]; q = w.P(A, S).reshape(-1, 2); x0, y0, bw, bh = FRAME[k]; ax, ay = ATLAS[k]
                V.append(p); F.append(grid(na, ns) + o); U.append(np.c_[ax + (q[:, 0] - x0) / bw * .5, ay + (q[:, 1] - y0) / bh * .5]); o += len(p)
            v, f, u = np.vstack(V), np.vstack(F), np.vstack(U)
            if side == "L":
                v = v * [-1, 1, 1]; f = f[:, ::-1]
            mesh(f"butterfly_{lod}_wing_{side}", v, f, [m["light"]], u, col=LIGHT, attr=dict(body=("FLOAT", np.zeros(len(v)))))
        n1, n2 = (22, 14) if lod == 1 else (6, 4); t = np.linspace(0, 1, n1); y = 9.0 - 32 * t; R = np.interp(y, [-23, -21, -12, -6, -4.6, -1, 2, 4.8, 6, 7.4, 9], [.1, 1.0, 2.1, 1.9, 1.7, 3.7, 3.9, 2.4, 1.6, 2.1, .3]); zc = np.interp(y, [-23, -4, 9], [-2.6, -.9, -.6]); an = np.linspace(0, 2 * math.pi, n2, endpoint=False)
        v = np.stack([R[:, None] * np.cos(an), np.broadcast_to(y[:, None], (n1, n2)), zc[:, None] + R[:, None] * np.sin(an)], -1).reshape(-1, 3); parts = [(v, [grid(n1, n2, True)])]
        if lod == 1:
            for sx in (1, -1):
                u = np.linspace(0, 1, 14); parts.append(tube(np.c_[sx * (.6 + 11 * u + 1.4 * u**2), 8 + 26 * u, .6 + 7 * u - 2 * u**2], np.interp(u, [0, .7, .9, 1], [.14, .12, .3, .15]), 5))
                for hy in (3, .5, -2):
                    parts.append(tube(np.array([[sx * 1.4, hy, -3.5], [sx * 3.0, hy - 3, -5.0], [sx * 2.2, hy - 9, -4.6]]), [.35, .25, .12], 5))
        else:
            for sx in (1, -1):
                parts.append((np.array([[sx * .6, 8, .6], [sx * .9, 8, .6], [sx * 12.4, 34, 5.8]]), [np.array([[0, 1, 2]])]))
        v, f = join(parts); mesh(f"butterfly_{lod}_body", v, f, [m["light"]], np.full((len(v), 2), .01), col=LIGHT, attr=dict(body=("FLOAT", np.ones(len(v)))))
        print("LOD", lod, sum(len(bpy.data.objects[f"butterfly_{lod}_{x}"].data.vertices) for x in ("body", "wing_R", "wing_L")), "points")


if __name__ == "__main__":
    t0 = time.time(); look.empty(); HERO = bpy.data.collections.new("butterfly"); LIGHT = bpy.data.collections.new("butterfly_light")
    for c in (HERO, LIGHT):
        bpy.context.scene.collection.children.link(c)
    m = nodes.plain(); m["light"] = nodes.light()
    for n in ("FR", "FL", "HR", "HL"):
        m["wing_" + n] = nodes.wing(n, n[1] == "L")
    root = bpy.data.objects.new("butterfly_root", None); root.empty_display_size = .01; root.rotation_mode = "QUATERNION"; HERO.objects.link(root)
    for n in ("HR", "HL", "FR", "FL"):
        wing_fur(hero_wing(n, root, m), n, m["fur"])
    body(root, m); lights(m); print("built", f"{time.time() - t0:.1f} s; hero points", sum(len(o.data.vertices) for o in HERO.objects if o.type == "MESH"), "hair points", sum(len(o.data.points) for o in HERO.objects if o.type == "CURVES"))
    for i in bpy.data.images:
        if i.filepath:
            i.pack()
    for c in (HERO, LIGHT):
        c.use_fake_user = True
    p = f"{look.HERE}/assets/butterfly.blend"; bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=p + ".new.blend", compress=False); os.replace(p + ".new.blend", p); print("SAVED", p, f"{os.path.getsize(p) / 1e6:.0f} MB, {time.time() - t0:.0f} s, memory {look.memory():.1f} GB")
