"""rd30_build.py -- woman : all meshes of one rider with materials -> lib/rd30_<who>.blend, weights and bindings -> lib/rd30_<who>.npz  (Blender, no card)"""
import bpy, bmesh, sys, os, math; sys.path.insert(0, "/root/collie/work"); import numpy as np, rd30_kin as K, rd30_mat as MT; from mathutils import Vector; from mathutils.bvhtree import BVHTree
LIB, D = "/root/collie/lib/", "/root/collie/cache/rd30/"; who = sys.argv[sys.argv.index("--") + 1]; w = who == "woman"; B = K.Body(who); J, ix = B.J, B.ix; rng = np.random.default_rng(5 if w else 6)
bpy.ops.wm.open_mainfile(filepath=LIB + "hd30_person_%s.blend" % who); hb = bpy.data.objects["hd30_%s_body" % who].data; g = bpy.data.objects["hd30_%s_body" % who].vertex_groups["body"].index
new = np.full(len(hb.vertices), -1); isb = np.array([any(q.group == g and q.weight > .5 for q in v.groups) for v in hb.vertices]); new[isb] = np.arange(isb.sum()); uvl = np.empty(len(hb.loops) * 2, np.float32); hb.uv_layers[0].data.foreach_get("uv", uvl); uvl = uvl.reshape(-1, 2); BF, BU = [], []
for p in hb.polygons:
    f = new[list(p.vertices)]
    if len(f) == 4 and (f >= 0).all(): BF.append(f); BU.append(uvl[list(p.loop_indices)])
BF, BU = np.array(BF), np.array(BU); assert (BF == B.f4).all(); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
S = lambda *q: B.W[:, [i for b, i in ix.items() if b.startswith(q)]].sum(1)
def normals(v, f):
    n = np.zeros_like(v); f = np.asarray(f); fn = np.cross(v[f[:, 2]] - v[f[:, 0]], v[f[:, -1]] - v[f[:, 1]]); [np.add.at(n, f[:, i], fn) for i in range(f.shape[1])]; return n / (np.linalg.norm(n, axis=1)[:, None] + 1e-12)
BN = normals(B.v, B.f4); fc = B.v[B.f4].mean(1); BN = BN if (((fc - B.v.mean(0)) * normals(B.v, B.f4)[B.f4].mean(1)).sum() > 0) else -BN; BDIR = 1 if np.einsum("ij,ij->i", np.cross(B.v[B.f4[:, 2]] - B.v[B.f4[:, 0]], B.v[B.f4[:, 3]] - B.v[B.f4[:, 1]]), BN[B.f4].mean(1)).mean() > 0 else -1; print("body faces turn", BDIR)
def top6(W): o = np.argsort(-W, 1)[:, :6]; t = np.take_along_axis(W, o, 1); return o.astype(np.int32), (t / t.sum(1)[:, None]).astype(np.float32)
OB, WI, WW, RV, KIND = [], [], [], [], []
def mk(name, v, f, wi, ww, mat, at={}, uv=None, sub=0, kind="skin", vat={}, solid=None, col4={}):
    me = bpy.data.meshes.new("rd30_" + name); me.from_pydata(np.asarray(v, float).tolist(), [], [list(map(int, q)) for q in f]); o = bpy.data.objects.new("rd30_%s_%s" % (who, name), me); sc.collection.objects.link(o); me.materials.append(mat); me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    for a, x in at.items(): q = me.attributes.new(a, "FLOAT", "POINT"); q.data.foreach_set("value", np.asarray(x, np.float32))
    for a, x in col4.items(): q = me.attributes.new(a, "FLOAT_COLOR", "POINT"); q.data.foreach_set("color", np.asarray(x, np.float32).ravel())
    for a, x in {**{"rst": v}, **vat}.items(): q = me.attributes.new(a, "FLOAT_VECTOR", "POINT"); q.data.foreach_set("vector", np.asarray(x, np.float32).ravel())
    if uv is not None: u = me.uv_layers.new(name="UVMap"); u.data.foreach_set("uv", np.asarray(uv, np.float32).ravel())
    o.shape_key_add(name="Basis"); [o.shape_key_add(name="t%d" % i) for i in range(3)]; me.shape_keys.name = "rd30_%s_%s" % (who, name)
    if sub: m = o.modifiers.new("Subdivision", "SUBSURF"); m.levels = m.render_levels = sub; m.boundary_smooth = "PRESERVE_CORNERS"
    if solid:
        m = o.modifiers.new("Thick", "SOLIDIFY"); m.thickness = solid[0]; m.offset = -1; m.use_even_offset = False
        if len(solid) > 1: vg = o.vertex_groups.new(name="hem"); [vg.add([i], float(x), "REPLACE") for i, x in enumerate(solid[1])]; m.vertex_group = "hem"; m.thickness_vertex_group = .30
    OB.append(o.name); WI.append(wi); WW.append(ww); RV.append(np.asarray(v, float)); KIND.append(kind); return o
def part(mask, off=0.0, smooth=0, shrink=None):
    """piece of the body: faces whose four points are all in the mask"""
    k = mask[B.f4].all(1); F = B.f4[k]; use = np.unique(F); m = np.full(len(B.v), -1); m[use] = np.arange(len(use)); F = m[F]; F = F if BDIR > 0 else F[:, ::-1]; v = B.v[use].copy(); uv = BU[k] if BDIR > 0 else BU[k][:, ::-1]; nb = [[] for _ in use]; [(nb[a].append(b), nb[b].append(a)) for q in F.tolist() for a, b in zip(q, q[1:] + q[:1])]
    for _ in range(smooth): v = np.stack([.5 * v[i] + .5 * v[nb[i]].mean(0) for i in range(len(v))])
    return v + BN[use] * (off if shrink is None else off - shrink[use])[..., None] if shrink is not None else v + BN[use] * off, F, uv, use
def edge_of(F, n):
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]); e.sort(1); u, c = np.unique(e, axis=0, return_counts=True); b = np.zeros(n, bool); b[u[c == 1]] = True; return b
ss = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1)); V = B.v; an, kn = J("foot.R"), J("lowerleg01.R"); legw = S("upperleg", "lowerleg", "foot"); stop = .185 if w else .165                       # top of the socks
# ---- bare legs, socks
def divide(v, f, uv):
    """Catmull-Clark once without scipy: rows of (index, weight), new faces, uv per corner"""
    n, m = len(v), len(f); e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 3]], f[:, [3, 0]]]); u, inv, cnt = np.unique(np.sort(e, 1), axis=0, return_inverse=True, return_counts=True); inv = inv.ravel(); ne = len(u); fe = np.tile(np.arange(m), 4); bd = cnt == 1; vb = np.zeros(n, bool); vb[u[bd]] = True
    def go(x):
        fp = x[f].mean(1); em = x[u].mean(1); sf = np.zeros((ne,) + x.shape[1:]); np.add.at(sf, inv, fp[fe]); ep = np.where(bd[:, None], em, .5 * em + .25 * sf); k = np.bincount(f.ravel(), minlength=n)[:, None]; Fv = np.zeros_like(x); np.add.at(Fv, f.ravel(), np.repeat(fp, 4, 0)); ke = np.bincount(u.ravel(), minlength=n)[:, None]; Ev = np.zeros_like(x); np.add.at(Ev, u[:, 0], em); np.add.at(Ev, u[:, 1], em); vi = Fv / k ** 2 + 2 * Ev / (ke * k) + (k - 3) / k * x; Eb = np.zeros_like(x); np.add.at(Eb, u[bd, 0], em[bd]); np.add.at(Eb, u[bd, 1], em[bd]); return np.concatenate([np.where(vb[:, None], .5 * x + .25 * Eb, vi), ep, fp])
    q = inv.reshape(4, m).T; a, b, c, d = f.T; ab, bc, cd, da = (n + q).T; g_ = n + ne + np.arange(m); A_, B_, C_, D_ = [uv[:, i] for i in range(4)]; ab_, bc_, cd_, da_, mm = (A_ + B_) / 2, (B_ + C_) / 2, (C_ + D_) / 2, (D_ + A_) / 2, uv.mean(1); S2 = lambda *t: np.stack(t, 1)
    return go, np.concatenate([S2(a, ab, g_, da), S2(ab, b, bc, g_), S2(g_, bc, c, cd), S2(da, g_, cd, d)]), np.concatenate([S2(A_, ab_, mm, da_), S2(ab_, B_, bc_, mm), S2(mm, bc_, C_, cd_), S2(da_, mm, cd_, D_)])
KNEE = {}
def knees(v, F, uv, W):
    """kneecap, tendon below it, bony knob and front edge of the shin; dv: what comes on top when the knee is bent"""
    hem_ = hemz + (.0 if w else -.004)
    for _ in range(2): go, F, uv = divide(v, F, uv); v, W = go(v), go(W)
    n = normals(v, F); n = n if (n * (v - np.c_[np.sign(v[:, 0]) * np.interp(v[:, 2], [an[2], kn[2]], [an[0], kn[0]]), np.interp(v[:, 2], [an[2], kn[2]], [an[1], kn[1]]), v[:, 2]])).sum() > 0 else -n; sg = np.sign(v[:, 0]); x = v[:, 0] * sg - np.interp(v[:, 2], [an[2], kn[2], kn[2] + .3], [an[0], kn[0], kn[0] + .012]); z = v[:, 2] - kn[2]; fr = ss(n[:, 1], -.05, .45); G = lambda q, c, s_: np.exp(-((q - c) / s_) ** 2)      # x: + = outer side of the leg
    k_ = .92 if w else 1.05; box = lambda q, h, e_: ss(h - np.abs(q), -e_, e_); pat = lambda zc, hx, hz: box(np.sqrt((x / hx) ** 2 + ((z - zc) / hz) ** 2 + 1e-9), 1.0, .30)      # rounded plate
    tz = -.066 * k_; shin = G(x, -.004 - .10 * np.clip(-z - .07, 0, .3) * .2, .0065) * ss(-z, .060, .085) * (1 - ss(-z, .26, .33)); flat = G(x, -.026, .013) * ss(-z, .075, .12) * (1 - ss(-z, .24, .32)); tend = lambda a: G(x, 0, .0085) * ss(-z, a, a + .010) * (1 - ss(-z, .056 * k_, .070 * k_))
    rest = .0036 * pat(.012, .023 * k_, .025 * k_) - .0032 * (G(x, .037 * k_, .011) + G(x, -.037 * k_, .011)) * G(z, .010, .026) + .0022 * tend(.016) - .0020 * (G(x, .020, .008) + G(x, -.020, .008)) * G(z, -.030, .014) + .0042 * G(x, 0, .012) * G(z, tz, .011) + .0026 * shin - .0024 * flat + .0040 * G(x, -.040 * k_, .024) * G(z, .070, .030) + .0022 * G(x, .036, .022) * G(z, .095, .035) - .0016 * G(x, 0, .022) * G(z, .052, .012)
    more = .0050 * pat(-.004, .024 * k_, .019 * k_) - .0050 * (G(x, .035 * k_, .010) + G(x, -.036 * k_, .010)) * G(z, -.006, .020) + .0036 * tend(.026) - .0036 * (G(x, .019, .008) + G(x, -.019, .008)) * G(z, -.036, .012) + .0045 * (G(x, .034 * k_, .013) + G(x, -.036 * k_, .013)) * G(z, .026, .014) - .0030 * G(x, 0, .020) * G(z, .027, .010) + .0015 * G(x, 0, .011) * G(z, tz, .010)
    fr = fr * ss(-(v[:, 2] - hem_), -.022, .004); v = v + n * (rest * fr)[:, None]; KNEE["kn_dv"] = (n * (more * fr)[:, None]).astype(np.float32); red = fr * (.9 * pat(.004, .034, .034) + .5 * G(x, 0, .016) * G(z, tz, .016) + .35 * shin); print("LEGS points", len(v), "shape mm", (rest * fr).min() * 1000, (rest * fr).max() * 1000); wi, ww = top6(W); return wi, ww, F, uv, v, (KNEE, red)
def legmud(v): lo = ss(-v[:, 2], -(kn[2] + .02), -(stop + .02)); fr = ss(v[:, 1], -.03, .06); return np.clip(.42 + .66 * lo + .16 * fr, 0, 1.2)
hemz = kn[2] + (.105 if w else -.045); up_ = kn[2] + (.24 if w else .30); msk = (legw > .5) & (V[:, 2] > stop - .035) & (V[:, 2] < up_) & (S("pelvis") < .4); v, F, uv, use = part(msk, 0.0, 0, (.0045 * ss(V[:, 2], hemz + .0, hemz + .06) + (0 if w else .010) * ss(V[:, 2], hemz + .05, hemz + .11)) + .003 * ss(-V[:, 2], -stop + .002, -stop + .02)); 
wi, ww, F, uv, v, KD = knees(v, F, uv, B.W[use]); mk("legs", v, F, wi, ww, MT.skin("rd30_%s_skin" % who, LIB + "hd30_%s_skin.png" % who), dict(mud=legmud(v), knee=KD[1]), uv, 0)
msk = (S("lowerleg", "foot") > .5) & (V[:, 2] > .035) & (V[:, 2] < stop + .012); v, F, uv, use = part(msk, .0022, 1); b = edge_of(F, len(v)); t = b & (v[:, 2] > .1); v[t, 2] = stop; a_ = np.where(v[:, 0] > 0, an[0], -an[0]); ax_ = np.stack([np.interp(v[:, 2], [an[2], kn[2]], [an[0], kn[0]]) * np.sign(v[:, 0]), np.interp(v[:, 2], [an[2], kn[2]], [an[1], kn[1]])], 1); ang = np.arctan2(np.abs(v[:, 0]) - np.abs(ax_[:, 0]), v[:, 1] - ax_[:, 1]); wi, ww = top6(B.W[use]); mk("socks", v, F, wi, ww, MT.sock("rd30_%s_sock" % who), dict(mud=np.clip(.85 + .4 * ss(-v[:, 2], -stop, -.09), 0, 1.25), ang=ang), None, 1, solid=(.0022,))
SOCK = np.array([p for o in bpy.data.objects if o.name.startswith('rd30_%s_socks' % who) for p in [q.co[:] for q in o.data.vertices] if p[0] > 0])
# ---- gloves
hw = S("wrist", "meta", "finger"); parts = []
for q in "RL":
    d = B.side[q]; fa = K.nz(J("wrist." + q) - J("lowerarm02." + q)); al = (V - J("wrist." + q)) @ fa; msk = (V[:, 0] * d["sg"] > 0) & ((hw > .35) | ((S("lowerarm") > .4) & (al > -.055)) ) & (al > -.055) & (V[:, 2] < J("lowerarm01." + q)[2]); v, F, uv, use = part(msk, 0.0, 0); v0 = v.copy(); nb = [[] for _ in use]; [(nb[a].append(b), nb[b].append(a)) for r_ in F.tolist() for a, b in zip(r_, r_[1:] + r_[:1])]; nail = B.marks["m_fingernails"][use]; near = np.array([nail[i] or nail[nb[i]].any() for i in range(len(use))]); bd = edge_of(F, len(v))
    for it in range(14): v = np.stack([v[i] if bd[i] else (.45 * v[i] + .55 * v[nb[i]].mean(0)) if (near[i] or it < 1) else v[i] for i in range(len(v))])
    n_ = normals(v, F); n_ = n_ if (n_ * BN[use]).sum() > 0 else -n_; v = v + n_ * (.0024 + .0010 * near[:, None] + (.0008 * ss((v - J("wrist." + q)) @ fa, .010, .018) * ss(-((v - J("wrist." + q)) @ fa), -.036, -.030) - .0062 * ss(-((v - J("wrist." + q)) @ fa), -.012, .012))[:, None]); Wg = B.W[use]; jn = np.zeros(len(use))
    for i in range(1, 6):
        for a, b in ((1, 2), (2, 3)): jn += 4 * Wg[:, ix["finger%d-%d.%s" % (i, a, q)]] * Wg[:, ix["finger%d-%d.%s" % (i, b, q)]]
        if i > 1: jn += 3 * Wg[:, ix["metacarpal%d.%s" % (i - 1, q)]] * Wg[:, ix["finger%d-1.%s" % (i, q)]]
    for i in range(2, 6):
        P_ = [J("finger%d-%d.%s" % (i, a, q)) for a in (1, 2, 3)] + [B.t[ix["finger%d-3.%s" % (i, q)]]]; sg_ = [P_[a + 1] - P_[a] for a in range(3)]; Ls = np.array([np.linalg.norm(g_) for g_ in sg_]); L0 = np.r_[0, np.cumsum(Ls)]; wf = Wg[:, [ix["finger%d-%d.%s" % (i, a, q)] for a in (1, 2, 3)]].sum(1); m_ = np.where(wf > .30)[0]; pv = v[m_]; dd_ = np.stack([np.linalg.norm(pv - P_[a] - np.clip((pv - P_[a]) @ sg_[a] / Ls[a] ** 2, 0, 1)[:, None] * sg_[a], axis=1) for a in range(3)], 1); s_ = dd_.argmin(1); u_ = np.array([L0[a] + (p_ - P_[a]) @ sg_[a] / Ls[a] for p_, a in zip(pv, s_)]); axd = np.stack([K.nz(sg_[a]) for a in s_])
        gu = np.linspace(0, L0[3], 26); wt_ = np.exp(-((u_[None] - gu[:, None]) / .0045) ** 2) * wf[m_][None]; wt_ /= wt_.sum(1)[:, None] + 1e-9; cen_ = wt_ @ pv; Cn = np.stack([np.interp(u_, gu, cen_[:, c]) for c in range(3)], 1); rr_ = pv - Cn; rr_ -= (rr_ * axd).sum(1)[:, None] * axd; ra = np.linalg.norm(rr_, axis=1); mr = wt_ @ ra; f_ = (.88 if w else 1.0) * (1.0 if i < 5 else .87); tgt = np.interp(gu, [0, .5 * L0[1], L0[1], .5 * (L0[1] + L0[2]), L0[2], .5 * (L0[2] + L0[3]), L0[3]], np.array([.0102, .0092, .0098, .0084, .0088, .0080, .0074]) * f_); sc_ = np.clip(np.interp(u_, gu, tgt / (mr + 1e-6)), .66 if i == 2 else .80, 1.0); b_ = ss(u_, .002, .016) * ss(wf[m_], .35, .85); v[m_] = pv + rr_ * ((sc_ - 1) * b_)[:, None]
        if q == "R" and i == 2: print("index finger half width mm before", (mr[::4] * 1000).round(1), "wanted", (tgt[::4] * 1000).round(1))
    wr = np.exp(-(((v - J("wrist." + q)) @ fa + .005) / .016) ** 2); wi, ww = top6(Wg); dors = n_ @ d["hand0"][:, 2]
    mk("glove" + q, v, F, wi, ww, bpy.data.materials.get("rd30_%s_glove" % who) or MT.glove("rd30_%s_glove" % who, (.022, .180, .190) if w else (.013, .013, .0145), (.020, .021, .022) if w else (.026, .0255, .0255)), dict(mud=np.full(len(v), .30 if w else .34), dors=dors, joint=np.clip(jn + .8 * wr, 0, 1), along=(v - J("wrist." + q)) @ fa, lat=(v - J("wrist." + q)) @ d["hand0"][:, 0], tip=Wg[:, [ix["finger%d-3.%s" % (i, q)] for i in range(1, 6)]].sum(1), kx=(v - d["mcp0"]) @ d["hand0"][:, 1], fing=Wg[:, [ix["finger%d-%d.%s" % (i, j_, q)] for i in range(2, 6) for j_ in (1, 2, 3)]].sum(1), thumb=Wg[:, [ix["finger1-%d.%s" % (j_, q)] for j_ in (1, 2, 3)]].sum(1)), None, 2, solid=(.0016,))
# ---- shoes
z = np.load(D + "quad_%s_shoe.npz" % who); raw = np.load(D + "raw_%s_shoe.npz" % who); u0, f0 = z["v"].astype(float), z["f4"]; O = raw["outline"]; d = B.side["R"]; toe, heel, yb = O[:, 1].max(), O[:, 1].min(), d["ball0"][1]; spring = lambda y: .010 * np.clip((y - yb) / (toe - yb), 0, 1) ** 2; n0 = normals(u0, f0); cen = u0.mean(0); 
if ((u0 - cen) * n0).sum() < 0: f0 = f0[:, ::-1]; n0 = -n0
tree = BVHTree.FromPolygons([tuple(q) for q in u0], [tuple(q) for q in f0]); xc = lambda y: np.interp(y, *(lambda ys: (ys, [O[np.abs(O[:, 1] - q) < .008][:, 0].mean() for q in ys]))(np.linspace(heel + .01, toe - .01, 24)))
ys, yt = an[1] + .058, an[1] + (.125 if w else .140); c0 = an[0]; lx = lambda y: np.interp(y, [ys, yt], [c0, .55 * c0 + .45 * xc(yt)])           # the lacing
def topz(x, y): h = tree.ray_cast(Vector((x, y, .25)), Vector((0, 0, -1))); return (h[0].z, np.array(h[1])) if h[0] else (.05, np.array([0, 0, 1.0]))
dx_ = u0[:, 0] - xc(u0[:, 1]); al_ = np.abs(u0[:, 0] - lx(u0[:, 1])); side_ = np.abs(dx_) - .018
P_cap = u0[:, 1] - (toe - .054) - 9 * dx_ ** 2; P_heel = np.minimum(heel + .060 + .30 * (u0[:, 2] - .03) - u0[:, 1], .080 - u0[:, 2]); P_eye = np.minimum(np.minimum(.0125 - np.abs(al_ - .0245), u0[:, 1] - (ys - .030)), yt + .012 - u0[:, 1]); st_ = lambda c: np.minimum(np.minimum(.0075 - np.abs(u0[:, 1] - c + .85 * (u0[:, 2] - .055)) * .76, side_), .085 - u0[:, 2]); P_low = .0215 + .004 * np.sin(u0[:, 1] * 38 + 1) - u0[:, 2]
over = np.clip(np.maximum.reduce([P_cap, P_heel, P_eye, st_(ys + .010), st_(ys + .042), P_low]), -.02, .02); flexl = np.exp(-((u0[:, 1] - (.5 * (yt + toe - .054) - .004)) / .022) ** 2) * ss(u0[:, 2], .022, .036); rims = edge_of(f0, len(u0)); u1 = u0.copy(); u1[:, 2] += spring(u0[:, 1])
D_ = np.sqrt(((u1[:, None] - SOCK[None]) ** 2).sum(2)); near_ = SOCK[D_.argmin(1)]; dd = D_.min(1); pull = np.maximum(dd - .007, 0) * ss(u1[:, 2], .030, .076) * np.where(u0[:, 1] > ys - .03, ss(np.abs(u0[:, 0] - lx(u0[:, 1])), .016, .034), 1.0) * ss(-u0[:, 1], -(an[1] + .115), -(an[1] + .060)); dv = (near_ - u1) / (dd[:, None] + 1e-9) * [1, 1, .15] * pull[:, None]      # the opening lies against the sock
nb_ = [[] for _ in u1]; [(nb_[a].append(b), nb_[b].append(a)) for r_ in np.asarray(f0).tolist() for a, b in zip(r_, r_[1:] + r_[:1])]
for it in range(6): dv = np.stack([.5 * dv[i] + .5 * dv[nb_[i]].mean(0) for i in range(len(dv))])
u1 = u1 + dv; print("SHOE pulled in, most mm %.1f" % (np.linalg.norm(dv, axis=1).max() * 1000), "rim off the sock now, max %.1f min %.1f" % tuple(q(np.sqrt(((u1[rims & (u1[:, 2] > .06)][:, None] - SOCK[None]) ** 2).sum(2)).min(1)) * 1000 for q in (np.max, np.min)))
def tube(P, r, m=8, flat=1.0, up=None):
    P = np.asarray(P, float); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; up = np.array([0, 0, 1.0]) if up is None else up; A = np.cross(T, up); A /= np.linalg.norm(A, axis=1)[:, None] + 1e-9; C = np.cross(A, T); a = np.linspace(0, 2 * np.pi, m, endpoint=False); v = (P[:, None] + r * (np.cos(a)[None, :, None] * A[:, None] + flat * np.sin(a)[None, :, None] * C[:, None])).reshape(-1, 3); k = len(P); f = [[i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j] for i in range(k - 1) for j in range(m)]; f += [list(range(m))[::-1], [(k - 1) * m + j for j in range(m)]]; return v, f
def join(L):
    v, f, k = [], [], 0
    for a, b in L: v.append(np.asarray(a)); f += [[i + k for i in q] for q in b]; k += len(a)
    return np.concatenate(v), f
def lift(P, h): return np.array([[x, y, topz(x, y)[0] + spring(np.array([y]))[0] + hh] for (x, y), hh in zip(P, np.broadcast_to(h, len(P)))])
L = []; EY = []; rows = np.linspace(ys + .002, yt, 6); eyx = lambda y, sg: lx(y) + sg * .0205
for i in range(6):
    for sg in (1, -1):                                                     # eyelets
        e0 = lift([[eyx(rows[i], sg), rows[i]]], .0006)[0]; en = topz(eyx(rows[i], sg), rows[i])[1]; en = en / np.linalg.norm(en) * (1 if en[2] > 0 else -1); e1_ = K.nz(np.cross(en, [0, 1.0, 0])); e2_ = np.cross(en, e1_); a_ = np.linspace(0, 2 * np.pi, 17); EY.append(tube(e0 + .0034 * (np.cos(a_)[:, None] * e1_ + np.sin(a_)[:, None] * e2_), .0009, 6, 1.0, en))
def band(P, h=.0024, wd=.0031): L.append(tube(lift(P, h), wd, 8, .30))
t = np.linspace(-1, 1, 11); band(np.stack([lx(yt) + .0205 * t, yt + 0 * t], 1), .0014 + .0016 * (1 - t ** 2))
for i in range(5):                                                         # over and over, flat bands from eyelet to eyelet
    a, b = rows[5 - i], rows[4 - i]
    for sg in (1, -1): t = np.linspace(0, 1, 12); band(np.stack([(1 - t) * eyx(a, sg) + t * eyx(b, -sg), a + (b - a) * t], 1), .0012 + (.0036 if sg > 0 else .0022) * np.sin(np.pi * t) ** .6)
# tongue: under the laces, then up along the sock, softly padded
S0 = SOCK[np.abs(SOCK[:, 0] - an[0]) < .016]; front_ = lambda z: S0[np.abs(S0[:, 2] - z) < .010][:, 1].max(); y_ = np.linspace(yt - .004, ys - .004, 9); zt_ = np.array([topz(lx(y), y)[0] for y in np.maximum(y_, ys)]); p0 = np.c_[y_, zt_ - .0015]; z1 = zt_[-1]; up1 = [[max(front_(min(z, SOCK[:, 2].max() - .012)) + .0075, 0), z] for z in np.linspace(z1 + .012, z1 + .052, 6)]; path_ = np.array(p0.tolist() + up1)
for _ in range(5): path_[1:-1] = .5 * path_[1:-1] + .25 * (path_[2:] + path_[:-2])
Tn = []; nr = len(path_); tq = np.linspace(-1, 1, 9)
for i, (y, z) in enumerate(path_):
    dT = path_[min(i + 1, nr - 1)] - path_[max(i - 1, 0)]; nT = K.nz(np.array([dT[1], -dT[0]])); nT = nT if nT @ [.6, .8] > 0 else -nT; wd = (.0185 + .006 * ss(np.array(float(i)), 6, 10)) * (1 if i < nr - 2 else (.93 if i == nr - 2 else .72)); cv_ = (wd * tq) ** 2 / (2 * (.060 - .022 * ss(np.array(float(i)), 6, 10))); dn_ = .0062 - .0030 * float(ss(np.array(float(i)), 6, 9)); Tn += [[lx(max(y, ys)) + wd * a, y - (c + dn_) * nT[0], z - (c + dn_) * nT[1]] for a, c in zip(tq, cv_)]
Tn = np.array(Tn); Tn[:, 2] += spring(Tn[:, 1]); Tf = [[i * 9 + j, i * 9 + j + 1, (i + 1) * 9 + j + 1, (i + 1) * 9 + j] for i in range(nr - 1) for j in range(8)]
kq = 8; kb = np.array([lx(ys), path_[kq][0], path_[kq][1]]); dT = K.nz(path_[kq - 2] - path_[kq]); dn = np.array([0, dT[0], dT[1]]); nn_ = np.cross([1.0, 0, 0], dn); nn_ = nn_ if nn_ @ [0, .6, .8] > 0 else -nn_; kb = kb + nn_ * .0042; X_ = np.array([1.0, 0, 0])      # the bow sits where the tongue leaves the shoe
band_ = lambda P, wd=.0031: L.append(tube(np.array(P), wd, 8, .32, nn_)); L.append(tube([kb - X_ * .0052, kb - X_ * .002 + nn_ * .0014, kb + X_ * .002 + nn_ * .0014, kb + X_ * .0052], .0042, 8, .75))
for sg in (1, -1):
    band_([kb - X_ * 0 + X_ * sg * .0205 * t + dn * (-.001) - nn_ * (.0030 + .004 * t * t) for t in np.linspace(.1, 1, 6)])
    t = np.linspace(.03, .97, 20); q = kb + np.outer(sg * .037 * np.sin(np.pi * t) ** .85, X_) + np.outer(.011 * np.sin(2 * np.pi * t) + .013 * np.sin(np.pi * t), dn) + np.outer(.0045 * np.sin(np.pi * t) * (1 + .8 * np.cos(np.pi * t)), nn_); q[:, 2] -= .024 * np.sin(np.pi * t) ** 2; band_(q)
    t = np.linspace(0, 1, 14); q = kb + np.outer(sg * (.030 * t + .004 * np.sin(5 * t)), X_) + np.outer(.034 * t + .004 * np.sin(7 * t + sg), dn) + np.outer(.003 + .001 * t, nn_); q[:, 2] -= .010 * t * t; band_(q); L.append(tube([q[-1], q[-1] + (q[-1] - q[-2]) * .9], .0017, 7, 1.0))
def free(p, h):                                                            # nothing of the bow lies inside the shoe
    for i in range(len(p)):
        z_ = topz(p[i, 0], p[i, 1]); g_ = z_[0] + spring(np.array([p[i, 1]]))[0] + h
        if z_[0] > .051: p[i, 2] = max(p[i, 2], g_)
    return p
L = [(free(np.asarray(a, float), .0012), b) for a, b in L]
rl = np.where(rims & (u1[:, 2] > .060))[0]; o_ = [int(rl[0])]; e_ = np.concatenate([f0[:, [0, 1]], f0[:, [1, 2]], f0[:, [2, 3]], f0[:, [3, 0]]]); e_ = e_[rims[e_].all(1)]; nx = {}; [(nx.setdefault(int(a), set()).add(int(b)), nx.setdefault(int(b), set()).add(int(a))) for a, b in e_]; cnt_ = {}; [cnt_.__setitem__(tuple(sorted(map(int, q))), cnt_.get(tuple(sorted(map(int, q))), 0) + 1) for q in np.concatenate([f0[:, [0, 1]], f0[:, [1, 2]], f0[:, [2, 3]], f0[:, [3, 0]]])]
while True:
    c_ = [b for b in nx.get(o_[-1], ()) if cnt_.get(tuple(sorted((o_[-1], b)))) == 1 and b not in o_]
    if not c_: break
    o_.append(c_[0])
rp = u1[o_]; cc = rp.mean(0)
for _ in range(3): rp = .5 * rp + .25 * (np.roll(rp, 1, 0) + np.roll(rp, -1, 0))
in_ = (cc - rp) * [1, 1, 0]; in_ /= np.linalg.norm(in_, axis=1)[:, None] + 1e-9; rp = rp + in_ * .0018; rp = np.concatenate([rp, rp[:2]]); print("RIM of the shoe", len(o_), "points, z %.3f..%.3f" % (rp[:, 2].min(), rp[:, 2].max())); RIM = tube(rp, .0042, 8, 1.0)
# sole: rings round the outline, lugs below
c2 = O.mean(0); inn = lambda k: O + (lambda n: n * k)((lambda T: np.stack([T[:, 1], -T[:, 0]], 1) / np.linalg.norm(T, axis=1)[:, None])(np.roll(O, -1, 0) - np.roll(O, 1, 0))); sgn = 1 if np.linalg.norm(inn(.01) - c2, axis=1).mean() > np.linalg.norm(O - c2, axis=1).mean() else -1; out = lambda k: inn(sgn * k); H = K.SOLE; per = np.r_[0, np.cumsum(np.linalg.norm(np.diff(O, axis=0), axis=1))]; rib = .0007 * np.sign(np.sin(per * 2 * np.pi / .0085)) * ss(np.abs(O[:, 1] - (heel + toe) / 2), .05, .075); R = []
wall = lambda y: .0065 + .0075 * ss(y, toe - .055, toe - .015) + .004 * ss(-y, -heel - .05, -heel - .015)
for k, zz in ((-.030, None), (-.0075, -H + .0010), (-.0015, -H + .0012), (.0012, -H + .0035), (.0016 + rib, -H + .008), (.0012 + rib, -H + .014), (.0024, -H + .0155), (.0026, "w-"), (.0010, "w"), (-.0035, "w"), (-.0085, "w-")):
    k = k - .0042; q = out(k) if np.isscalar(k) else out(1.0) * 0 + O + (out(1.0) - O) * np.asarray(k)[:, None]; zz_ = np.full(len(O), -H + .001) if zz is None else (wall(O[:, 1]) - (.0015 if zz == "w-" else 0)) if isinstance(zz, str) else np.full(len(O), zz); R.append(np.c_[q, zz_])
m = len(O); sv = np.concatenate(R); sf = [[i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j] for i in range(len(R) - 1) for j in range(m)]; ctr = np.c_[np.linspace(heel + .034, toe - .034, 24), np.zeros(24)]; k0 = len(sv); sf.append(list(range(m))[::-1])
fn = np.cross(sv[sf[m * 4][1]] - sv[sf[m * 4][0]], sv[sf[m * 4][3]] - sv[sf[m * 4][0]]); 
if fn @ np.r_[sv[sf[m * 4][0]][:2] - c2, 0] < 0: sf = [q[::-1] for q in sf]
lug = []
def inside(p, poly): x, y = p; a, b = poly, np.roll(poly, -1, 0); c = ((a[:, 1] > y) != (b[:, 1] > y)) & (x < (b[:, 0] - a[:, 0]) * (y - a[:, 1]) / (b[:, 1] - a[:, 1] + 1e-12) + a[:, 0]); return c.sum() % 2 == 1
po = out(-.0085)
for i, y in enumerate(np.arange(heel, toe, .0125)):
    for x in np.arange(O[:, 0].min(), O[:, 0].max(), .0145) + (.00725 if i % 2 else 0):
        if inside((x, y), po): a = np.linspace(0, 2 * np.pi, 7)[:-1] + .52; p0 = np.c_[x + .0056 * np.cos(a), y + .0052 * np.sin(a), np.full(6, -H + .0014)]; p1 = np.c_[x + .0050 * np.cos(a), y + .0046 * np.sin(a), np.full(6, -H - .0022)]; lug.append((np.r_[p0, p1], [[j, 6 + j, 6 + (j + 1) % 6, (j + 1) % 6] for j in range(6)] + [[6, 7, 8, 9, 10, 11][::-1]]))
lv, lf = join(lug); sole_v = np.r_[sv, lv]; sole_f = sf + [[i + len(sv) for i in q] for q in lf]; sole_v[:, 2] += spring(sole_v[:, 1])
uppm = MT.upper("rd30_%s_upper" % who, *((( .050, .062, .072), (.070, .080, .087)) if w else ((.0135, .014, .016), (.036, .0355, .035)))); solm = MT.rubber("rd30_%s_sole" % who, (.30, .29, .27) if w else (.21, .205, .195), (.040, .038, .036)); lacm = MT.lace("rd30_%s_lace" % who, (.42, .41, .38) if w else (.24, .235, .225)); eym = MT.plain("rd30_%s_eye" % who, (.10, .10, .10), .35); lnm = MT.lace("rd30_%s_lining" % who, (.045, .046, .050) if w else (.016, .016, .018)); mudm = MT.clod("rd30_%s_clod" % who); EY = join(EY); lace = join(L)
def along(p):                                                              # laces and tongue move with the wall of the shoe
    e_ = ((p[:, None] - (u1 - dv)[None]) ** 2).sum(2); i_ = np.argsort(e_, 1)[:, :6]; w_ = 1 / (np.take_along_axis(e_, i_, 1) + 4e-6); return p + (dv[i_] * w_[:, :, None]).sum(1) / w_.sum(1)[:, None]
near_l = lambda p: np.where((p[:, 2] < .098)[:, None], along(p), p); lace = (along(np.asarray(lace[0], float)), lace[1]); EY = (along(np.asarray(EY[0], float)), EY[1]); Tn = along(Tn); print("TONGUE z %.3f..%.3f, biggest step between rows mm %.1f" % (Tn[:, 2].min(), Tn[:, 2].max(), np.linalg.norm(np.diff(Tn.reshape(nr, 9, 3), axis=0), axis=2).max() * 1000))
def clods(seed):                                                           # lumps of mud: in the corner between sole and upper, under the arch, on the edge of the sole
    rg = np.random.default_rng(seed); out_ = []; ph = (1 + 5 ** .5) / 2; ico = np.array([[-1, ph, 0], [1, ph, 0], [-1, -ph, 0], [1, -ph, 0], [0, -1, ph], [0, 1, ph], [0, -1, -ph], [0, 1, -ph], [ph, 0, -1], [ph, 0, 1], [-ph, 0, -1], [-ph, 0, 1]]) / 1.902; iF = [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8], [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]]
    TN = K.nz; m_ = len(O); cl_ = rg.choice(m_, 7)
    for i in range(64):
        a = int(rg.choice(cl_) + rg.normal() * 4) % m_ if rg.random() < .75 else int(rg.integers(m_)); o0 = O[a]; dr_ = TN(np.r_[o0 - c2, 0]); y = o0[1]; lay = rg.random(); rr = .0016 + .0042 * rg.random() ** 2.2
        if lay < .62: p = np.r_[o0, wall(np.array([y]))[0] + .0005] - dr_ * .0052; sc_ = [1.5, 1.5, .8]
        elif lay < .85: p = np.r_[o0, -rg.uniform(.004, .020)] - dr_ * .0030; sc_ = [1.0, 1.2, .8]
        else: p = np.r_[c2 + (o0 - c2) * rg.uniform(.2, .8), -H - .001]; sc_ = [1.8, 1.8, .7]; rr *= 1.5
        p[2] += spring(np.array([p[1]]))[0]; out_.append((p + ico * rr * sc_ * (1 + .30 * rg.normal(size=(12, 1))), iF))
    return join(out_)
for q, sg in (("R", 1), ("L", -1)):
    flip = lambda v, f: (v * [sg, 1, 1], [list(r) if sg > 0 else list(r)[::-1] for r in f]); fi = ix["foot." + q]; li = ix["lowerleg02." + q]
    def rig(v, up=None): W_ = np.zeros((len(v), 2)); t = np.zeros(len(v)) if up is None else up; return np.tile(np.array([[fi, li, fi, fi, fi, fi]], np.int32), (len(v), 1)), np.c_[1 - t, t, np.zeros((len(v), 4))].astype(np.float32)
    ank_ = lambda p: .30 * ss(p[:, 2], .060, .105) * ss(-p[:, 1], -(an[1] + .06), -(an[1] + .02)); low = lambda p: dict(lowz=p[:, 2] - spring(p[:, 1]) + H)
    v, f = flip(u1, f0); mk("shoe" + q, v, f, *rig(v, ank_(u1)), uppm, dict(over=over, flex=flexl, **low(u1)), None, 2, solid=(.0035,))
    v, f = flip(sole_v, sole_f); mk("sole" + q, v, f, *rig(v), solm, low(sole_v), None, 0)
    v, f = flip(*lace); mk("lace" + q, v, f, *rig(v), lacm, low(lace[0]), None, 1); v, f = flip(*EY); mk("eye" + q, v, f, *rig(v), eym, {}, None, 0); v, f = flip(Tn, Tf); mk("tongue" + q, v, f, *rig(v, .5 * ank_(Tn)), lnm, low(Tn), None, 2, solid=(.0062,)); v, f = flip(*RIM); mk("rim" + q, v, f, *rig(v, ank_(RIM[0])), lnm, low(RIM[0]), None, 1); cl_v, cl_f = clods(3 if sg > 0 else 8); v, f = flip(cl_v, cl_f); mk("clod" + q, v, f, *rig(v), mudm, {}, None, 2)
for o in ("soleR", "soleL"):                                               # hard edges on the rubber
    me = bpy.data.objects["rd30_%s_%s" % (who, o)].data; bm = bmesh.new(); bm.from_mesh(me); [setattr(e, "smooth", e.calc_face_angle(0) < .7) for e in bm.edges]; bm.to_mesh(me); bm.free()
# ---- dark shirt under the jacket, so that nobody is hollow
msk = (S("upperarm02", "lowerarm", "wrist", "meta", "finger") < .3) & (S("upperleg", "lowerleg") < .75) & (V[:, 2] > J("pelvis")[2] - .12) & (V[:, 2] < J("neck01")[2] + (.036 if w else .040)); nz_ = V[:, 2] - J("neck01")[2]; rn_ = np.linalg.norm(V[:, :2] - J("neck01")[:2], axis=1); v, F, uv, use = part(msk, 0.0, 0, .012 + .010 * ss(np.abs(V[:, 0]), .095, .135) + .013 * ss(rn_, .064, .098) * ss(V[:, 2], J("upperarm01.R")[2] - .22, J("upperarm01.R")[2] - .10) - .0155 * ss(nz_, -.075, -.030) * (1 - ss(rn_, .064, .095))); wi, ww = top6(B.W[use]); mk("shirt", v, F, wi, ww, MT.base("rd30_%s_shirt" % who), {}, None, 1, solid=(.0016,))
# ---- jacket and shorts (simulated)
def loops(Z): return [np.where(Z["border"] == i)[0] for i in range(len(Z["lc"]))]
from mathutils.kdtree import KDTree
class Near:
    def __init__(s, v): s.t = KDTree(len(v)); [s.t.insert(q, i) for i, q in enumerate(v)]; s.t.balance()
    def query(s, q): r = [s.t.find(p) for p in q]; return np.array([a[2] for a in r]), np.array([a[1] for a in r])
def dist(v, ids):
    t = KDTree(len(ids)); [t.insert(v[i], i) for i in ids]; t.balance(); return np.array([t.find(p)[2] for p in v])

def pairs(what, v, n, e1, e2, part_, e):
    """for every point and four directions the two points 34 mm to either side on the same piece"""
    PR = np.zeros((4, 2, len(v)), np.int32); np_ = part_.max() + 1; ids = [np.where(part_ == p_)[0] for p_ in range(np_)]; tr = [Near(v[m_]) for m_ in ids]
    for i_, d_ in enumerate((e1, e2, (e1 + e2) * .7071, (e1 - e2) * .7071)):
        for j_, g_ in enumerate((-.034, .034)):
            for m_, t_ in zip(ids, tr): PR[i_, j_, m_] = m_[t_.query(v[m_] + d_[m_] * g_)[1]]
    return {"cr_pair_" + what: PR, "cr_len_" + what: np.linalg.norm(v[PR[:, 0]] - v[PR[:, 1]], axis=2).astype(np.float32), "cr_edge_" + what: e.astype(np.int32)}
CR = {}
for what in ("jacket", "shorts"):
    Z = dict(np.load(D + "bind_%s_%s.npz" % (who, what))); v, F = Z["v"].copy(), Z["f4"]
    if what == "jacket":                                                   # collar lower in front (his chin strap needs the room)
        UP = dict(np.load(D + "up_%s.npz" % who)); vc = Z["v"].astype(float); Wc = np.zeros((len(vc), B.nb)); [np.add.at(Wc, (np.arange(len(vc)), Z["wi"][:, c]), Z["ww"][:, c]) for c in range(6)]; idx, wt = UP["idx"], UP["wt"]; v, F = UP["v"].astype(float), UP["f4"]; Wf = sum(wt[:, c:c + 1] * Wc[idx[:, c]] for c in range(idx.shape[1])); wi_, ww_ = top6(np.maximum(Wf, 0)); kc = int((wt != 0).any(0).sum()); JK = dict(jk_v=vc.astype(np.float32), jk_wi=Z["wi"], jk_ww=Z["ww"], jk_idx=idx[:, :kc], jk_wt=wt[:, :kc], jk_f4=F, jk_sg=UP["sg"])
        cb = np.where(Z["border"] >= 0)[0]; fb_ = np.where(UP["border"])[0]; nb_ = Near(vc[cb]).query(v[fb_])[1]; bo_ = np.full(len(v), -1); bo_[fb_] = Z["border"][cb][nb_]; Z.update(border=bo_, wi=wi_, ww=ww_); print("fine jacket", len(vc), "->", len(v), "columns", kc)
    n = normals(v, F); lp = [(l, c) for l, c in zip(loops(Z), Z["lc"]) if len(l) > 12]; edge = np.min([dist(v, l) for l, c in lp], 0); x, y, zz = v.T; sg = np.sign(x) + (x == 0)
    if what == "jacket":
        Sh, E, Wr = J("upperarm01.R"), J("lowerarm01.R"), J("wrist.R"); p = v * np.c_[sg, np.ones(len(v)), np.ones(len(v))]; l1 = np.linalg.norm(E - Sh); t1 = np.clip((p - Sh) @ (E - Sh) / l1 ** 2, 0, 1); d1 = np.linalg.norm(p - Sh - t1[:, None] * (E - Sh), axis=1); l2 = np.linalg.norm(Wr - E); t2 = np.maximum((p - E) @ (Wr - E) / l2 ** 2, 0); d2 = np.linalg.norm(p - E - t2[:, None] * (Wr - E), axis=1); arm = np.where(d1 < d2, t1 * l1, l1 + t2 * l2); near = np.exp(-(np.minimum(d1, d2) - .05).clip(0) / .02); k = 1 / (1 + np.exp((d1 - d2) / .006)); arm = t1 * l1 * k + (l1 + t2 * l2) * (1 - k)
        nn = K.nz([.985, 0, -.17]); gs = (p - (Sh + np.array([.004 if w else .006, 0, 0]))) @ nn; aw_ = Wf[:, [i for b, i in ix.items() if b.startswith(("upperarm", "lowerarm", "wrist"))]].sum(1); wrong = (gs > 0) & (np.minimum(d1, d2) > .085) & (aw_ < .55); print("trunk taken for sleeve", wrong.sum(), "z %.2f..%.2f of shoulder %.2f" % (zz[wrong].min(), zz[wrong].max(), Sh[2])); gs = np.where(wrong, -np.maximum(gs, .012), gs); hem = zz[lp[[abs(c[0]) < .1 and c[2] < Sh[2] for l, c in lp].index(True)][0]].max(); zb = [hem + .060, hem + .150, hem + .240, hem + .335] if w else [0, 0, 0, 0]
        und = np.where(gs < -.01, np.where(np.abs(y - .012) < .06, np.abs(y - .012), .05), np.abs(np.arctan2(y - np.interp(arm, [0, l1, l1 + l2], [Sh[1], E[1], Wr[1]]), .0 - (zz - np.interp(arm, [0, l1, l1 + l2], [Sh[2], E[2], Wr[2]])))) * .045); und = np.minimum(und, .05)
        back = ss(-n[:, 1], -.1, .5); up_ = np.clip((zz - hem) / (Sh[2] - .02 - hem), 0, 1); mud = .85 * back * np.exp(-(x / (.060 - .034 * up_)) ** 2) * (1 - up_) ** .8 + .20 * back * (1 - .6 * up_) + .17 + .34 * ss(arm, l1 - .12, l1 + l2) * (gs > 0) + ss(n[:, 1], .0, .5) * (gs < 0) * (.22 + .34 * ss(-zz, -(Sh[2] - .06), -(hem + .04))); wet = ss(n[:, 2], .0, .8) + .5 * back + .55 * ss(n[:, 1], .0, .5) * ss(-zz, -(hem + .22), -(hem + .02)) + .5 * ss(arm, l1, l1 + l2) * (gs > 0); mat = MT.nylon("rd30_%s_jacket" % who, w, dict(z=zb, s=(.168, .315), yoke=Sh[2] - .075)); 
        slv = gs > 0; yc, zc = np.interp(arm, [0, l1, l1 + l2], [Sh[1], E[1], Wr[1]]), np.interp(arm, [0, l1, l1 + l2], [Sh[2], E[2], Wr[2]]); cu = np.where(slv, np.arctan2(-(y - yc), zz - zc) / (2 * np.pi) * .36, np.arctan2(y - .012, x) / (2 * np.pi) * 1.08); cv = np.where(slv, arm, zz)      # metres across and along
        e2 = np.where(slv[:, None], np.c_[sg, np.ones(len(v)), np.ones(len(v))] * np.where((d1 < d2)[:, None], K.nz(E - Sh), K.nz(Wr - E)), np.array([[0, 0, 1.0]])); e2 = e2 - n * np.einsum("ij,ij->i", e2, n)[:, None]; e2 /= np.linalg.norm(e2, axis=1)[:, None] + 1e-9; e1 = np.cross(n, e2); 
        dl_ = [(dist(v, l), c) for l, c in lp]; dh = [q for q, c in dl_ if abs(c[0]) < .1 and c[2] < Sh[2]][0]; dc = [q for q, c in dl_ if abs(c[0]) < .1 and c[2] > Sh[2]][0]; dw_ = np.min([q for q, c in dl_ if abs(c[0]) >= .1], 0); G = lambda q, s_: np.exp(-(q / s_) ** 2); pit = np.linalg.norm(p - (Sh + np.array([-.01, 0, -.10])), axis=1); csn = np.linalg.norm(p - np.array([.07, 0, Sh[2] + .06]), axis=1)
        cs = np.stack([.95 * G(dh, .050) + .8 * G(dw_, .030) + .05, .50 * slv * G(arm - l1, .075) + .42 * slv * ss(arm, l1 + .10, l1 + l2) + .22 * ~slv * G(zz - hem - .13, .06) + .45 * ~slv * G(zz - Sh[2] - .035, .03) + .04, .42 * G(pit, .10) + .30 * slv * G(arm - l1, .09) + .05, .42 * G(pit, .10) + .30 * slv * G(arm - l1, .09) + .05], 1).astype(np.float32); up2 = np.clip((zz - hem) / (Sh[2] - .10 - hem), 0, 1); s_t = np.abs(y - .006) - (.040 + .016 * np.sin(np.pi * up2) + .010 * up2); s_t = np.maximum(s_t, np.maximum((zz - (Sh[2] - .075)) * .8, (.62 * np.interp(zz, [hem, Sh[2]], [.150, .165]) - np.abs(x)) * .8)); ua = np.abs(np.arctan2(y - yc, zc - zz)) * np.minimum(d1, d2); s_a = ua - (.036 - .030 * ss(arm, l1 * .55, l1 * 1.25)); side = np.clip(np.where(slv, s_a, s_t), -.03, .03); at = dict(cu=cu, cv=cv, arm=arm, gseam=gs, under=und, side=side, mud=np.clip(mud, 0, 1.3), wet=wet, edge=edge)
    else:
        sd = np.where(np.abs(x) > .09, np.abs(y - .012), .05); mid = np.where((y < .02) & (zz > J("pelvis")[2] - .14), np.abs(x), .05); yok = np.where(n[:, 1] < -.2, np.abs(zz - (J("pelvis")[2] + .055 + .25 * np.abs(x) * (0 if w else 1))), .05); und = np.minimum(np.minimum(sd, mid), yok if not w else .05)
        wa = zz.max(); pa, pb = np.array([.105, wa - .035]), np.array([.020, wa - .185]); g_ = np.c_[y, zz] - pa; u_ = np.clip(g_ @ (pb - pa) / ((pb - pa) @ (pb - pa)), 0, 1); pock = np.linalg.norm(g_ - u_[:, None] * (pb - pa), axis=1); und = und if w else np.where((np.abs(x) > .06) & (y > 0), np.minimum(und, pock), und)      # edge of the pocket
        hp = J("upperleg01.R"); kn_ = J("lowerleg01.R"); lg = zz < J("pelvis")[2] - .07; xc = np.interp(zz, [kn_[2], hp[2]], [kn_[0], hp[0]]); yc = np.interp(zz, [kn_[2], hp[2]], [kn_[1], hp[1]]); cu = np.where(lg, np.arctan2((y - yc) * sg, np.abs(x) - xc) / (2 * np.pi) * .60, np.arctan2(y - .012, x) / (2 * np.pi) * 1.05); cv = zz; e2 = np.tile([0, 0, 1.0], (len(v), 1)); e2 = e2 - n * np.einsum("ij,ij->i", e2, n)[:, None]; e2 /= np.linalg.norm(e2, axis=1)[:, None] + 1e-9; e1 = np.cross(n, e2); G = lambda q, s_: np.exp(-(q / s_) ** 2)
        hipf = np.linalg.norm(np.c_[np.abs(x) - hp[0], y - (hp[1] + .10), zz - hp[2]], axis=1); hipb = np.linalg.norm(np.c_[np.abs(x) - hp[0] * .8, y - (hp[1] - .12), zz - hp[2] + .07], axis=1); hem_ = zz.min(); cs = np.stack([.45 * G(zz - wa, .05) + (.10 if w else .24), .55 * G(hipf, .10) + .45 * G(hipb, .08) + .55 * G(zz - hem_ - .07, .05) + (.12 if w else .26), .45 * G(hipf, .19) + .30 * G(zz - hem_ - .12, .09) + (.12 if w else .28), .45 * G(hipf, .19) + .30 * G(zz - hem_ - .12, .09) + (.12 if w else .28)], 1).astype(np.float32)
        if not w: CR.update(pairs(what, v, n, e1, e2, np.where(lg, np.where(x > 0, 0, 1), 2), Z["e"]))
        back = ss(-n[:, 1], .0, .6); pz_ = J("pelvis")[2]; low_ = ss(-zz, -(pz_ + .10), -(pz_ - .10)); mud = back * np.exp(-(x / (.026 + .012 * low_)) ** 2) * (.42 + .50 * low_) + .19 * back * np.exp(-(x / .11) ** 2) + .13 + .18 * ss(-zz, -(kn[2] + .16), -(kn[2])) + (0 if w else .42 * np.exp(-(zz - zz.min()) / .035)); wet = back + .3
        mat = MT.cloth("rd30_%s_shorts" % who, (.0085, .0085, .0095) if w else (.0125, .013, .0145), (.016, .016, .018) if w else (.024, .024, .027), .86 if w else .90, .10, w); at = dict(cu=cu, cv=cv, under=np.minimum(und, .05), mud=np.clip(mud, 0, 1.3), wet=wet, edge=edge)
    hv = ss(-edge, -.020, -.012); mk(what, v, F, Z["wi"], Z["ww"], mat, at, None, 1, "cloth", col4=dict(cs=cs, cr=0 * cs), solid=(.0009 if what == "jacket" else .0018, .35 + .65 * hv)); print(what, len(v), {a: (float(np.min(q)).__round__(2), float(np.max(q)).__round__(2)) for a, q in at.items()})
    if what == "jacket":                                                   # the zip: tape, coil, slider with its tab
        T3 = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]]); bv = BVHTree.FromPolygons([tuple(q) for q in v], [tuple(q) for q in T3.tolist()]); Zv, Zf = [], []
        def front(z_): h_ = bv.ray_cast(Vector((0.0, .6, z_)), Vector((0, -1, 0)), 1.0); return h_[0]
        path = [q for q in (front(z_) for z_ in np.arange(zz[np.abs(x) < .03].min() - .01, zz.max(), .0024)) if q is not None and q.y > .0]; path = np.array(path); path = path[: len(path) - 3]; tg = np.gradient(path, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None]; fw = np.cross(np.array([1.0, 0, 0]), tg); fw = fw * np.sign(fw[:, 1:2])
        def boxes(c_, ax_, ay_, az_): k_ = len(Zv); Zv.extend([c_ + a_ * ax_ + b_ * ay_ + d_ * az_ for d_ in (-1, 1) for a_, b_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))]); Zf.extend([[k_ + i for i in q] for q in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))])
        X1 = np.array([1.0, 0, 0]); k0_ = len(Zv)
        for p_, f__ in zip(path, fw): Zv.extend([p_ - .0034 * X1 + .0002 * f__, p_ - .0026 * X1 + .0009 * f__, p_ + .0026 * X1 + .0009 * f__, p_ + .0034 * X1 + .0002 * f__])
        Zf.extend([[k0_ + 4 * i + j, k0_ + 4 * i + j + 1, k0_ + 4 * i + j + 5, k0_ + 4 * i + j + 4] for i in range(len(path) - 1) for j in range(3)])
        for i, (p_, t_, f__) in enumerate(zip(path, tg, fw)): boxes(p_ + f__ * .0016 + X1 * (.0008 if i % 2 else -.0008), X1 * .0013, t_ * .00085, f__ * .0009)
        i_ = len(path) - 5; p_, t_, f__ = path[i_], tg[i_], fw[i_]; n1 = len(Zv); boxes(p_ + f__ * .0034, X1 * .0042, t_ * .0058, f__ * .0020); boxes(p_ + f__ * .0060, X1 * .0016, t_ * .0040, f__ * .0009); boxes(p_ + f__ * .0062 - t_ * .0190, X1 * .0034, t_ * .0150, f__ * .0009); boxes(p_ + f__ * .0062 - t_ * .0400, X1 * .0044, t_ * .0080, f__ * .0014); Zv = np.array(Zv); zt, zu, zl = [], [], []; anchor = bv.find_nearest(Vector(p_))
        for i, q in enumerate(Zv):
            co_, _, fi_, _ = anchor if i >= n1 else bv.find_nearest(Vector(q)); a_, b_, c_ = v[T3[fi_]]; e1_, e2_ = b_ - a_, c_ - a_; m_ = np.array([[e1_ @ e1_, e1_ @ e2_], [e1_ @ e2_, e2_ @ e2_]]); uv_ = np.linalg.solve(m_, [(np.array(co_) - a_) @ e1_, (np.array(co_) - a_) @ e2_]); nn_ = K.nz(np.cross(e1_, e2_)); t1_ = K.nz(e1_); t2_ = np.cross(nn_, t1_); d_ = q - np.array(co_); zt.append(T3[fi_]); zu.append(uv_); zl.append([d_ @ t1_, d_ @ t2_, d_ @ nn_])
        dw = np.zeros((len(Zv), 6), np.int32); mk("zip", Zv, Zf, dw, dw.astype(np.float32), MT.plain("rd30_%s_zip" % who, (.070, .066, .058) if not w else (.055, .070, .085), .50), {}, None, 0, "zip"); me_ = bpy.data.objects[OB[-1]].data; me_.materials.append(MT.plain("rd30_%s_tape" % who, (.30, .185, .020) if not w else (.085, .17, .24), .78)); nt_ = 3 * (len(path) - 1); me_.polygons.foreach_set("material_index", (np.arange(len(Zf)) < nt_).astype(np.int32)); bpy.data.objects[OB[-1]].data.polygons.foreach_set("use_smooth", np.zeros(len(Zf), bool)); ZP = dict(zp_tri=np.array(zt, np.int32), zp_uv=np.array(zu, np.float32), zp_loc=np.array(zl, np.float32)); print("zip", len(Zv))
    if what == "jacket":                                                   # drops of water that stay on the cloth
        tri = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]]); a, b, c = v[tri[:, 0]], v[tri[:, 1]], v[tri[:, 2]]; ar = np.linalg.norm(np.cross(b - a, c - a), axis=1); tn = n[tri].mean(1); pr = ar * (.35 + ss(tn[:, 2], -.3, .7) + .4 * ss(-tn[:, 1], 0, .7)); nd = 3400 if w else 4000; ti = rng.choice(len(tri), nd, p=pr / pr.sum()); u, q_ = rng.random((2, nd)); fl = u + q_ > 1; u, q_ = np.where(fl, 1 - u, u), np.where(fl, 1 - q_, q_); rr = np.clip(np.exp(rng.normal(math.log(.00095), .50, nd)), .0004, .0034); el = 1 + .7 * rng.random(nd) ** 3; th = rng.uniform(0, 6.28, nd); ph = np.linspace(0, 2 * np.pi, 9)[:-1]; ring = np.concatenate([[[0, 0, .62]], np.c_[.58 * np.cos(ph), .58 * np.sin(ph), np.full(8, .50)], np.c_[np.cos(ph), np.sin(ph), np.full(8, -.12)]]); wob = 1 + .16 * rng.normal(size=(nd, 17)); wob[:, 0] = 1; lx_ = ring[None, :, 0] * wob * (rr * el)[:, None]; ly = ring[None, :, 1] * wob * rr[:, None]; loc = np.stack([lx_ * np.cos(th)[:, None] - ly * np.sin(th)[:, None], lx_ * np.sin(th)[:, None] + ly * np.cos(th)[:, None], ring[None, :, 2] * rr[:, None] - .0003], -1)
        df = [[0, 1 + j, 1 + (j + 1) % 8] for j in range(8)] + [[1 + j, 9 + j, 9 + (j + 1) % 8, 1 + (j + 1) % 8] for j in range(8)]; dF = [[i * 17 + r for r in q] for i in range(nd) for q in df]; dw = np.zeros((nd * 17, 6), np.int32); mk("drops", np.repeat(v[tri[ti, 0]], 17, 0) + loc.reshape(-1, 3), dF, dw, dw.astype(np.float32), MT.water("rd30_%s_water" % who), {}, None, 0, "drops"); DR = dict(dr_tri=tri[ti].astype(np.int32), dr_uv=np.c_[u, q_].astype(np.float32), dr_loc=loc.astype(np.float32))
n = np.r_[0, np.cumsum([len(q) for q in RV])]; OUTL = os.environ.get("OUTL", LIB); np.savez(OUTL + "rd30_%s.npz" % who, names=np.array(OB), kind=np.array(KIND), start=n, v=np.concatenate(RV).astype(np.float32), wi=np.concatenate(WI), ww=np.concatenate(WW), **DR, **ZP, **CR, **JK, **KNEE); bpy.ops.wm.save_as_mainfile(filepath=OUTL + "rd30_%s.blend" % who, compress=True, relative_remap=False); print(who, "BUILT", len(OB), "parts", n[-1], "points")
