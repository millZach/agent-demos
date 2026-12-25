"""the 60 m fir: sprays with separate needles, snow on them, boughs, trunk, hangers for the globes. Writes tree.blend with collection TREE and tips.npz (outer twig tips for the light strings)."""
import sys; sys.path.insert(0, "/root/work/christmas/common"); from kit import *
rg = np.random.default_rng(7); s = clean(); T = coll("TREE"); lib = coll("SPRAYS", T)
TEX = "/root/work/christmas/tex/"
def unit(v): return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)
def blur2(a, sig):
    k = np.exp(-.5 * (np.arange(-int(3 * sig) - 1, int(3 * sig) + 2) / sig) ** 2); k /= k.sum()
    a = np.apply_along_axis(lambda v: np.convolve(v, k, "same"), 0, a); return np.apply_along_axis(lambda v: np.convolve(v, k, "same"), 1, a)
def fbm(shape, sigs, amps): return sum(a * (lambda b: (b - b.mean()) / b.std())(blur2(rg.standard_normal(shape), g)) for g, a in zip(sigs, amps))
# ---- materials
def m_needle():
    n = N("needles"); g = n("NewGeometry"); r = g.outputs["Random Per Island"]; o = n("ObjectInfo").outputs["Random"]
    c = n("MixRGB", None, Fac=r, Color1=(.018, .060, .024), Color2=(.050, .120, .042)).outputs[0]; c = n("MixRGB", None, Fac=n.math("MULTIPLY", o, .45), Color1=c, Color2=(.022, .060, .040)).outputs[0]
    c = n("MixRGB", None, Fac=n.math("MULTIPLY", g.outputs["Backfacing"], .55), Color1=c, Color2=(.10, .16, .13)).outputs[0]
    frost = n.math("MULTIPLY", n.ramp(n("TexNoise", None, Vector=g.outputs["Position"], Scale=1.7, Detail=5).outputs[0], [(.48, 0.0), (.68, 1.0)]), .5)
    c = n("MixRGB", None, Fac=frost, Color1=c, Color2=(.34, .38, .42)).outputs[0]
    return n.out(n("BsdfPrincipled", None, Base_Color=c, Roughness=.42, Specular_IOR_Level=.45))
def m_wood():
    n = N("twig wood"); ob = n("TexCoord").outputs["Object"]; a = n("TexNoise", None, Vector=ob, Scale=30, Detail=6).outputs[0]
    return n.out(n("BsdfPrincipled", None, Base_Color=n.ramp(a, [(.3, (.030, .018, .011)), (.7, (.115, .072, .045))]), Roughness=.85, Normal=n("Bump", None, Height=a, Strength=.6, Distance=.004).outputs[0]))
def m_bark():
    n = N("trunk bark"); u = n("UVMap").outputs[0]; v = n("Mapping", None, Vector=u, Scale=(1, 1, 1)).outputs[0]
    c = n.image(TEX + "pine_bark_diffuse.jpg", vec=v); h = n.image(TEX + "pine_bark_displacement.jpg", "Non-Color", v); r = n.image(TEX + "pine_bark_rough.jpg", "Non-Color", v)
    dk = n("MixRGB", dict(blend_type="MULTIPLY"), Fac=1.0, Color1=c.outputs[0], Color2=(.55, .50, .48)).outputs[0]
    p = n("NewGeometry"); wind = n("VectorMath", dict(operation="DOT_PRODUCT"), i0=p.outputs["Normal"], i1=(-.8, -.35, .45)).outputs["Value"]
    sn = n.ramp(n.math("ADD", wind, n.math("MULTIPLY", n("TexNoise", None, Vector=p.outputs["Position"], Scale=2.2, Detail=8, Roughness=.7).outputs[0], .9)), [(1.02, 0.0), (1.16 if False else 1.0, 1.0)])
    return n.out(n("BsdfPrincipled", None, Base_Color=n("MixRGB", None, Fac=sn, Color1=dk, Color2=(.72, .77, .84)).outputs[0], Roughness=r.outputs[0], Normal=n("Bump", None, Height=h.outputs[0], Strength=.9, Distance=.05).outputs[0]))
def m_snow(name="tree snow"):
    n = N(name); p = n("NewGeometry").outputs["Position"]; ob = n("TexCoord").outputs["Object"]
    a = n("TexNoise", None, Vector=ob, Scale=55, Detail=6, Roughness=.65).outputs[0]; b = n("TexNoise", None, Vector=ob, Scale=420, Detail=2).outputs[0]
    h = n.math("ADD", n.math("MULTIPLY", a, .8), n.math("MULTIPLY", b, .2))
    spark = n.ramp(n("TexVoronoi", None, Vector=p, Scale=330).outputs["Color"], [(.93, 0.0), (.96, 1.0)])
    return n.out(n("BsdfPrincipled", None, Base_Color=(.80, .84, .90), Roughness=n.math("SUBTRACT", .62, n.math("MULTIPLY", spark, .5)), Specular_IOR_Level=.4, Subsurface_Weight=.0, Normal=n("Bump", None, Height=h, Strength=.55, Distance=.006).outputs[0]))
MN, MW, MB, MS = m_needle(), m_wood(), m_bark(), m_snow()
# ---- one spray, axis +x, flat in xy, top is +z
def spray(i, snow):
    L = .95 * rg.uniform(.9, 1.08); zs = lambda x, y: -.10 * x * x - .22 * y * y + .012 * np.sin(9 * x + i)
    A = []                                         # shoots: list of (n,3) points
    x = np.linspace(0, L, 26); A.append(np.stack([x, .02 * np.sin(5 * x + i), 0 * x], 1)); sgn = 1
    for x0 in np.arange(.05, L * .95, .046):
        for sg in (1, -1):
            q = x0 + rg.uniform(-.012, .012); l = (.44 * (1 - q / L) ** .8 + .05) * rg.uniform(.8, 1.12) * (1 if q > .12 else .55 + q * 3.5); an = np.radians(rg.uniform(44, 56)); u = np.linspace(0, 1, max(5, int(l / .035)))
            an2 = an - .30 * u; d = np.stack([np.cos(an2), sg * np.sin(an2)], 1); p = np.concatenate([[[q, .02 * np.sin(5 * q + i)]], [q, .02 * np.sin(5 * q + i)] + np.cumsum(d[1:] * l / (len(u) - 1), 0)]); A.append(np.c_[p, 0 * u + rg.uniform(-.012, .012) * u])
            if l > .15:
                for w in np.arange(.045, l * .93, .044):
                    for s2 in (1, -1):
                        j = np.interp(w / l, u, np.arange(len(u))); b = np.array([np.interp(j, np.arange(len(u)), p[:, c]) for c in (0, 1)]); l2 = (.15 * (1 - w / l) + .025) * rg.uniform(.75, 1.15); a3 = np.arctan2(*(d[int(j)][::-1])) + s2 * np.radians(46); t = np.linspace(0, 1, 4)
                        A.append(np.c_[b[0] + l2 * t * np.cos(a3), b[1] + l2 * t * np.sin(a3), rg.uniform(-.01, .01) * t])
    for a in A: a[:, 2] += zs(a[:, 0], a[:, 1])
    P, D, U = [], [], []
    for a in A:
        seg = np.diff(a, axis=0); ln = np.linalg.norm(seg, axis=1); tot = ln.sum(); m = max(6, int(tot * 640)); w = np.sort(rg.uniform(0, tot, m)); c = np.r_[0, np.cumsum(ln)]
        P.append(np.stack([np.interp(w, c, a[:, k]) for k in range(3)], 1)); D.append(unit(seg)[np.clip(np.searchsorted(c, w) - 1, 0, len(seg) - 1)]); U.append(w / tot)
    P, D, U = np.concatenate(P), np.concatenate(D), np.concatenate(U); n = len(P)
    B = unit(np.cross([0, 0, 1.0], D)); W = np.cross(D, B); ph = np.where(rg.random(n) < .5, 1, -1) * np.abs(rg.normal(0, .5, n)); up = np.radians(rg.uniform(-12, 62, n)); sg = np.sign(ph + 1e-9)[:, None]
    rad = unit(B * sg * np.cos(up)[:, None] + W * np.sin(up)[:, None]); lean = np.where(U > .9, .95, .55)[:, None]; dr = unit(D * lean + rad); ln = (.028 * rg.uniform(.75, 1.15, n) * np.where(U > .93, .8, 1))[:, None]
    wd = unit(np.cross(dr, np.cross(rad, D) + .2 * rg.standard_normal((n, 3)))) * .00125; mid = P + dr * ln * .5; tip = P + dr * ln + W * .0016
    V = np.stack([P, mid + wd, tip, mid - wd], 1).reshape(-1, 3); Q = np.arange(4 * n).reshape(-1, 4); nm = f"S{i:02d}"; hold = coll(nm, lib)
    o = quads(nm + " needles", V, Q, hold, MN, False)
    for j, a in enumerate(A[:1] + [a for a in A[1:] if len(a) > 5]): tube(f"{nm} t{j}", a, np.linspace(.0055 if j == 0 else .0028, .0014, len(a)), hold, MW, 5 if j == 0 else 3)
    if snow > 0:                                    # pillows of snow that lie along every shoot, needles stick out on both sides
        VV, QQ, c0, sd = [], [], 0, 12; an = np.linspace(0, 2 * np.pi, sd, endpoint=False); ph = rg.uniform(0, 6.28, (6, 3)); fr = rg.normal(0, 1, (6, 3)); fr = fr / np.linalg.norm(fr, axis=1)[:, None] * np.array([28, 45, 70, 110, 160, 230])[:, None]
        lump = lambda P_: sum(np.sin(P_ @ fr[q] + ph[q, 0]) * w for q, w in enumerate((.34, .28, .20, .13, .09, .06)))
        for j, sh_ in enumerate(A):
            seg = np.linalg.norm(np.diff(sh_, axis=0), axis=1); l = seg.sum(); main = j == 0; small = l < .17 and not main
            if small and rg.random() > snow * .85 - .05: continue
            c = np.r_[0, np.cumsum(seg)]; t0 = 0.0
            while t0 < l:
                run = rg.uniform(.35, 1.0) * (.05 if small else .10 + .30 * snow) + .015; t1 = min(l - .006, t0 + run)
                if t1 - t0 > .018 and rg.random() < .45 + .6 * snow:
                    m_ = max(5, int((t1 - t0) / .0065)); q = np.linspace(t0, t1, m_); C_ = np.stack([np.interp(q, c, sh_[:, k]) for k in range(3)], 1); tt = unit(np.gradient(C_, axis=0)); bb = unit(np.cross([0, 0, 1.0], tt)); ww = np.cross(tt, bb); v = np.linspace(0, 1, m_); end = np.clip(np.sin(np.pi * np.clip(v, .0, 1)), 0, 1) ** .42
                    big = (.0085 + .0095 * snow) * (1.35 if main else .72 if small else 1.0) * (1 - .35 * (q / l)) * rg.uniform(.8, 1.2) * end * (1 + .30 * lump(C_ * 1.0)); hi = big * (.75 + .55 * snow)
                    up_ = np.maximum(np.sin(an), -.30); V_ = C_[:, None] + (big[:, None] * np.cos(an))[:, :, None] * bb[:, None] + ((hi[:, None] * up_)[:, :, None] + (.0065 + .25 * hi)[:, None, None]) * ww[:, None]
                    V_ = V_ + (ww[:, None] * (lump(V_.reshape(-1, 3) * 1.7).reshape(m_, sd) * np.clip(np.sin(an) + .3, 0, 1) * hi[:, None] * .22)[:, :, None]); i_, j_ = np.meshgrid(np.arange(m_ - 1), np.arange(sd), indexing="ij"); x_ = i_ * sd + j_; y_ = i_ * sd + (j_ + 1) % sd
                    VV.append(V_.reshape(-1, 3)); QQ.append(np.stack([x_, y_, y_ + sd, x_ + sd], -1).reshape(-1, 4) + c0); c0 += m_ * sd
                t0 = t1 + rg.uniform(0, .06) * (1.15 - snow)
        if VV: quads(nm + " snow", np.concatenate(VV), np.concatenate(QQ), hold, MS)
    for q in list(hold.objects)[1:]: pass
    bpy.context.view_layer.update(); return n
NV = 10; SNOW = [0.0, .12, .28, .40, .50, .58, .66, .76, .88, 1.0]; cnt = [spray(i, SNOW[i]) for i in range(NV)]
# join every spray into one object so that an instance is one thing
for i in range(NV):
    h = bpy.data.collections[f"S{i:02d}"]; bpy.ops.object.select_all(action="DESELECT"); ob = list(h.objects)
    for o in ob: o.select_set(True)
    bpy.context.view_layer.objects.active = ob[0]; bpy.ops.object.join(); ob[0].name = f"spray{i:02d}"
print("needles per spray", cnt, flush=True)
# ---- boughs
POS, FWD, UPV, SC, VAR, TIP = [], [], [], [], [], []; WOODV, WOODQ = [], []; nw = 0
WOODP = []
def wood(P, r0, r1, sides):
    global nw
    P = np.asarray(P); t = unit(np.gradient(P, axis=0)); b = unit(np.cross(t, [0, 0, 1.0]) + 1e-6); w = np.cross(b, t); r = np.linspace(r0, r1, len(P)); a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    V = P[:, None] + r[:, None, None] * (np.cos(a)[None, :, None] * b[:, None] + np.sin(a)[None, :, None] * w[:, None]); i, j = np.meshgrid(np.arange(len(P) - 1), np.arange(sides), indexing="ij"); x = i * sides + j; y = i * sides + (j + 1) % sides
    WOODP.append((P.copy(), sides)); WOODV.append(V.reshape(-1, 3)); WOODQ.append(np.stack([x, y, y + sides, x + sides], -1).reshape(-1, 4) + nw); nw += V.shape[0] * sides
def add(p, f, u, sc, tip=False):
    POS.append(p); FWD.append(f); UPV.append(u); SC.append(sc); z = rg.random(); VAR.append(int(np.clip(rg.normal(5.6, 2.2), 0, NV - 1))); TIP.append(tip)
def bough(a, zb, L, tipz=None, droop=None):
    n = max(6, int(L / .3)); u = np.linspace(0, 1, n); dr = droop if droop is not None else rg.uniform(.16, .30) * (1.15 - .5 * zb / 62)
    z = zb + L * (.22 * u - (.22 + dr) * u ** 2 * 1.25 + .16 * u ** 4) if tipz is None else zb + (tipz - zb) * u + .10 * L * np.sin(np.pi * u)
    bend = rg.uniform(-.06, .06) * u ** 2; P = np.stack([L * u * np.cos(a + bend), L * u * np.sin(a + bend), z], 1); wood(P, .018 + .0072 * L, .008, 8); T_ = unit(np.gradient(P, axis=0)); add(P[-1] - T_[-1] * .25, T_[-1], np.array([0, 0, 1.0]), rg.uniform(.9, 1.15), True)
    st = max(.22, .30); q = max(.25 * L, .5) if L > 2 else .12 * L; sg = 1
    while q < L * .97:
        w = q / L; i = min(int(w * (n - 1)), n - 2); fr = w * (n - 1) - i; p = P[i] * (1 - fr) + P[i + 1] * fr; t = T_[i]; sd = unit(np.cross([0, 0, 1.0], t)) * sg; l2 = min(2.7, (.36 * L * (1 - w) ** .62 + .35)) * rg.uniform(.75, 1.15)
        if l2 < .55: add(p, unit(t * .75 + sd * .8 + [0, 0, rg.uniform(-.12, .10)]), unit(np.array([0, 0, 1.0]) + rg.normal(0, .12, 3)), rg.uniform(.62, .95) * (.6 + l2 * .7), True)
        else:
            m = max(4, int(l2 / .3)); v = np.linspace(0, 1, m); d0 = unit(t * rg.uniform(.55, .85) + sd); S = p + d0 * (l2 * v)[:, None] + t * (.18 * l2 * v ** 2)[:, None]; S[:, 2] -= .13 * l2 * v ** 2 * rg.uniform(.5, 1.7); wood(S, .0055 + .0045 * l2, .004, 5); D2 = unit(np.gradient(S, axis=0)); add(S[-1] - D2[-1] * .2, D2[-1], unit(np.array([0, 0, 1.0]) + rg.normal(0, .1, 3)), rg.uniform(.85, 1.1), True); s3 = 1; e = .30 * rg.uniform(.6, 1.2)
            while e < l2 * .92:
                j = min(int(e / l2 * (m - 1)), m - 2); f3 = e / l2 * (m - 1) - j; pp = S[j] * (1 - f3) + S[j + 1] * f3; s4 = unit(np.cross([0, 0, 1.0], D2[j])) * s3; add(pp, unit(D2[j] * .8 + s4 * .8 + [0, 0, rg.uniform(-.14, .08)]), unit(np.array([0, 0, 1.0]) + rg.normal(0, .14, 3)), rg.uniform(.55, .95) * (1 - .35 * e / l2), e > l2 * .6); s3 = -s3; e += .21 * rg.uniform(.8, 1.25)
        sg = -sg; q += st * .5 * rg.uniform(.75, 1.3)
z, ga = 1.6, 0.0
while z < 60.6:
    Lc = float(crown(z - .16 * crown(z))); ga += 2.399963 + rg.normal(0, .12); bough(ga, z, max(.25, Lc * rg.uniform(.80, 1.05))); z += .112 if z < 50 else .085
HANG = []
for k in range(NW):                                  # a bough of its own for every globe: its tip is just above the hook
    G = GLOBES[k]; tp = G + [0, 0, 1.33]; r = np.hypot(tp[0], tp[1]); bough(az(k), tp[2] + .10 * r, r + .12, tipz=tp[2]); HANG.append(tp)
G = GAP; r = np.hypot(G[0], G[1]); bough(np.arctan2(G[1], G[0]), G[2] + .1 * r, r + .1, tipz=G[2] + .55)
for a in np.linspace(0, 2 * np.pi, 7)[:-1]: bough(a + .3, 60.7, .75, droop=.0)
N_OLD = len(POS); r2 = np.random.default_rng(61)          # the crown: young shoots that stand up round the foot of the star, so that the fir ends in a point
for z_, r_, up_, sc_, m_ in ((60.55, .30, .55, .92, 9), (60.80, .24, .95, .84, 8), (61.02, .19, 1.5, .74, 8), (61.22, .17, 2.4, .62, 7)):
    for j_ in range(m_):
        a_ = 2 * np.pi * (j_ + r2.uniform(-.25, .25)) / m_ + z_ * 7; o_ = np.array([np.cos(a_), np.sin(a_), 0.0])
        if np.cos(a_ + np.pi / 2) > .955: continue               # the string goes up in front
        f_ = unit(o_ + [0, 0, up_ * r2.uniform(.85, 1.15)]); POS.append(o_ * r_ + [0, 0, z_]); FWD.append(f_); UPV.append(unit(np.array([0, 0, 1.0]) - o_ * .8)); SC.append(sc_ * r2.uniform(.9, 1.1)); VAR.append(int(r2.integers(2, 8))); TIP.append(False)
POS, FWD, UPV, SC, VAR, TIP = np.array(POS), np.array(FWD), np.array(UPV), np.array(SC), np.array(VAR), np.array(TIP)
# ---- keep the way of the camera and the view on every globe free
mid = POS + FWD * (.45 * SC)[:, None]; keep = np.ones(len(POS), bool)
for f in range(0, int(T_STAR * 60) + 60, 5): keep &= np.linalg.norm(mid - camera(f)[0], axis=1) > 1.5
for k in range(NW):
    keep &= np.linalg.norm(mid - GLOBES[k], axis=1) > 1.22
    for t in np.arange(4 * k - .9 if k else 0, 4 * k + 3.0, .15):
        p, G = camera(int(t * 60))[0], GLOBES[k]; d = G - p; l = np.linalg.norm(d); d /= l; w = (mid - p) @ d; dist = np.linalg.norm(mid - p - np.outer(w, d), axis=1); keep &= ~((w > 0) & (w < l) & (dist < .42 + .80 * w / l))
for t in np.arange(39, T_STAR, .25):
    p = camera(int(t * 60))[0]; d = STAR - p; l = np.linalg.norm(d); d /= l; w = (mid - p) @ d; dist = np.linalg.norm(mid - p - np.outer(w, d), axis=1); keep &= ~((w > 0) & (w < l + 2) & (dist < .5 + 1.9 * w / l))
keep[N_OLD:] = True; print("crown shoots", len(POS) - N_OLD); print("sprays", len(POS), "kept", keep.sum(), flush=True); POS, FWD, UPV, SC, VAR, TIP = [a[keep] for a in (POS, FWD, UPV, SC, VAR, TIP)]
# ---- instances
flat = coll("SPRAY LIB", T)
for i in range(NV): o = bpy.data.objects[f"spray{i:02d}"]; [h.objects.unlink(o) for h in list(o.users_collection)]; flat.objects.link(o)
lib_parent = bpy.data.collections["SPRAYS"]; T.children.unlink(lib_parent); bpy.data.collections.remove(lib_parent); flat.hide_render = True; flat.hide_viewport = True
X = unit(FWD); Y = unit(np.cross(UPV, X)); Z = np.cross(X, Y); instancer("tree sprays", POS, np.stack([X, Y, Z], 2), SC, VAR, flat, T)
cut = 0; first_v = 0                                  # a bough or twig that would cross a globe ends in a point before it
for i_, (P_, sd_) in enumerate(WOODP):
    m_ = len(P_); A_, B_ = P_[:-1], P_[1:]; stop = m_
    for G_ in GLOBES:
        if np.abs(P_ - G_).max(1).min() > 2.2 and np.linalg.norm(P_[0] - G_) > 16: continue
        e_ = B_ - A_; u_ = np.clip(((G_ - A_) * e_).sum(1) / ((e_ ** 2).sum(1) + 1e-12), 0, 1); d_ = np.linalg.norm(A_ + e_ * u_[:, None] - G_, axis=1)
        if d_.min() < .96: stop = min(stop, int(np.argmax(d_ < 1.10)))
    if stop < m_:
        cut += 1; V_ = WOODV[i_].reshape(m_, sd_, 3); V_[stop] = P_[stop]; q_ = (WOODQ[i_] - first_v) // sd_; WOODQ[i_] = WOODQ[i_][q_.max(1) <= stop]; WOODV[i_] = V_.reshape(-1, 3)
    first_v += m_ * sd_
print("boughs and twigs that end before a globe:", cut)
WV = np.concatenate(WOODV)
for k in range(NW):                                    # no bough reaches into a globe: it bends round it
    d = WV - GLOBES[k]; l = np.linalg.norm(d, axis=1); i = l < 1.02; WV[i] = GLOBES[k] + d[i] / l[i][:, None] * (1.0 + .06 * l[i] / 1.02)[:, None]; print("bent round globe", k, int(i.sum()))
quads("tree boughs", WV, np.concatenate(WOODQ), T, MW)
# ---- upright cones on the upper boughs
def cone_mesh(c):
    V, F = [], []; n0 = 0
    for i in range(150):
        h = i / 150; r = .030 * np.sin(np.pi * min(1, h * .92 + .10)) ** .7; a = i * 2.39996; d = np.array([np.cos(a), np.sin(a), 0]); q = np.array([-d[1], d[0], 0]); b = d * r * .55 + [0, 0, h * .15]; w = .011 * (1.1 - .5 * h)
        V += [b - q * w * .6, b + q * w * .6, b + d * r * .62 + q * w * .75 + [0, 0, .010], b + d * r * .78 + [0, 0, .015], b + d * r * .62 - q * w * .75 + [0, 0, .010]]; F.append([n0, n0 + 1, n0 + 2, n0 + 3, n0 + 4]); n0 += 5
    return mesh("cone", V, F, c, pbr("cone scales", (.095, .058, .034), .75), False)
CL = coll("CONE LIB", T); cone_mesh(CL); CL.hide_render = True; CL.hide_viewport = True
u_ = np.where(TIP & (mid[keep][:, 2] > 30) & (rg.random(len(POS)) < .02))[0]; cp = POS[u_] + FWD[u_] * .25 + [0, 0, .01]; instancer("cones", cp, frames(np.array([0, 0, 1.0]) + rg.normal(0, .10, (len(u_), 3))), rg.uniform(.9, 1.35, len(u_)), np.zeros(len(u_)), CL, T); print("cones", len(u_))
# ---- trunk with uv
zz = np.r_[np.linspace(-1, 3, 30), np.linspace(3.2, 61.4, 200)]; rr = .80 * np.clip(1 - zz / 62.5, 0, 1) ** .9 + .025 + .55 * np.exp(-np.maximum(zz + .6, 0) * 1.1); sd = 96; a = np.linspace(0, 2 * np.pi, sd + 1); lump = 1 + .05 * np.sin(5 * a + 1) * np.exp(-np.maximum(zz, 0) / 2)[:, None] * 2
V = np.stack([rr[:, None] * lump * np.cos(a), rr[:, None] * lump * np.sin(a), np.repeat(zz[:, None], sd + 1, 1)], -1).reshape(-1, 3); i, j = np.meshgrid(np.arange(len(zz) - 1), np.arange(sd), indexing="ij"); x = i * (sd + 1) + j; Q = np.stack([x, x + 1, x + sd + 2, x + sd + 1], -1).reshape(-1, 4)
o = quads("tree trunk", V, Q, T, MB); uv = o.data.uv_layers.new(name="UVMap"); co = np.stack([np.tile(a / (2 * np.pi) * 3, len(zz)), np.repeat(zz / 1.6, sd + 1)], 1); uv.data.foreach_set("uv", co[Q.ravel()].astype(np.float32).ravel())
np.savez("tips.npz", tip=(POS + FWD * (SC * .8)[:, None])[TIP], up=UPV[TIP], hang=np.array(HANG))
bpy.ops.wm.save_as_mainfile(filepath="/root/work/christmas/tree/tree_new.blend"); os.replace("tree_new.blend", "tree.blend"); print("saved", len(POS), "sprays", TIP.sum(), "tips")
