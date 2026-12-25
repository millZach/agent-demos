"""strings of glass bulbs: one that carries the light from world to world, and the net over the whole tree. Writes lights.blend, collection LIGHTS. Needs tips.npz"""
import sys; sys.path.insert(0, "/root/work/christmas/common"); from kit import *
from mathutils.kdtree import KDTree
rg = np.random.default_rng(3); s = clean(); C = coll("LIGHTS"); d = np.load("tips.npz"); tip = d["tip"]; hang = d["hang"]
rr = np.hypot(tip[:, 0], tip[:, 1]); outer = tip[rr > crown(tip[:, 2]) * .66 - .15]; kd = KDTree(len(outer)); [kd.insert(p, i) for i, p in enumerate(outer)]; kd.balance(); print("outer tips", len(outer))
def snap(p, reach, used=None):
    q, i, r = kd.find(p); return (np.array(q), r) if r < reach else (np.asarray(p), r)
zb = np.arange(0, 63, 1.0); ab = np.linspace(-np.pi, np.pi, 25); ta = np.arctan2(tip[:, 1], tip[:, 0]); OUT = np.zeros((len(zb), 24))
for i, z0 in enumerate(zb):                          # real outline of the twigs, by height and direction
    w = np.abs(tip[:, 2] - z0) < 1.0
    for j in range(24): v = w & (np.abs((ta - (ab[j] + ab[j + 1]) / 2 + np.pi) % (2 * np.pi) - np.pi) < .22); OUT[i, j] = np.quantile(rr[v], .90) if v.sum() > 6 else max(.2, float(crown(z0)) * .8)
OUT = (OUT + np.roll(OUT, 1, 1) + np.roll(OUT, -1, 1)) / 3
def outline(z, a): i = np.clip(z, 0, 61.9); i0 = int(i); j = ((a + np.pi) / (2 * np.pi) * 24 - .5) % 24; j0 = int(j); f, g = i - i0, j - j0; q = lambda x: OUT[x, j0] * (1 - g) + OUT[x, (j0 + 1) % 24] * g; return q(i0) * (1 - f) + q(min(i0 + 1, 62)) * f
# ---- the string between the worlds
SP = .42; way = []; stops = []
def cap(k): return GLOBES[k] + [0, 0, 1.03]
def leg(A, B, lift=0.0):
    n = 200; u = np.linspace(0, 1, n); P = A + (B - A) * u[:, None]; r = np.hypot(P[:, 0], P[:, 1]); a = np.arctan2(P[:, 1], P[:, 0]); w = np.sin(np.pi * u) ** .6
    a = a + w * .32 / np.maximum(r, 1.5) * np.sin(u * 9.0 + A[2]); ol = np.array([outline(zz, (aa + np.pi) % (2 * np.pi) - np.pi) for zz, aa in zip(P[:, 2], a)]); ol = np.convolve(np.pad(ol, 12, mode='edge'), np.ones(25) / 25, 'valid'); R_ = r * (1 - w) + w * (ol + .22 + .08 * np.sin(u * 14)); P = np.stack([R_ * np.cos(a), R_ * np.sin(a), P[:, 2] + .10 * w * np.sin(u * 21)], 1); return P
def round_globe(P, k):
    """keep the string out of the picture of globe k: it comes up on the left and lies round the glass at arm's length, then goes to the cap"""
    C = GLOBES[k]; sd_, ou = side(az(k)), out(az(k)); d = P - C; x, y, zr = d @ sd_, d @ ou, d[:, 2]; n = len(P); RR = 1.06
    for i in range(n):
        if -2.2 < zr[i] < 1.3 and i > n * .3:
            rho = np.hypot(x[i], zr[i])
            if rho < RR or x[i] > -.02: th = np.arctan2(zr[i], min(x[i], -.02)); th = th if th > 0 else th + 2 * np.pi; rho = max(rho, RR); x[i], zr[i] = rho * np.cos(th), rho * np.sin(th)
            y[i] = min(y[i], .25)
    # a string that comes from straight below has only a few points for the whole way round: go along the angle in small steps and share the points out evenly
    th = np.unwrap(np.arctan2(zr, x)); rh = np.hypot(x, zr); i0 = np.arange(n); fine = np.linspace(0, n - 1, n * 30); pt, pr, py = (np.interp(fine, i0, v) for v in (th, rh, y)); far_ = pr > 2.6
    D = np.stack([pr * np.cos(pt), py, pr * np.sin(pt)], 1); D[far_] = np.stack([np.interp(fine, i0, v) for v in (x, y, zr)], 1)[far_]; ln = np.r_[0, np.cumsum(np.linalg.norm(np.diff(D, axis=0), axis=1))]; g_ = np.linspace(0, ln[-1], n); x, y, zr = (np.interp(g_, ln, D[:, c]) for c in range(3))
    Q = np.stack([x, y, zr], 1); Q[-1] = [0, 0, 1.03]; w = np.hanning(19); w /= w.sum(); S = np.stack([np.convolve(np.pad(Q[:, c], 9, mode="edge"), w, "valid") for c in range(3)], 1); f = np.clip((n - 1 - np.arange(n)) / 9, 0, 1)[:, None]; g = np.clip(np.arange(n) / 9, 0, 1)[:, None]; S = S * f * g + Q * (1 - f * g)
    return C + S[:, :1] * sd_ + S[:, 1:2] * ou + S[:, 2:] * [0, 0, 1.0]
path = [leg(cap(0) - [0, 0, .02], cap(1))] + [leg(cap(k), cap(k + 1)) for k in range(1, NW - 1)] + [np.concatenate([leg(cap(NW - 1), STAR - [0, .46, 3.0]), STAR + np.stack([0 * np.linspace(0, 1, 40), np.interp(np.linspace(0, 1, 40), [0, .8, 1], [-.46, -.42, -.27]), np.linspace(-2.97, -1.22, 40)], 1)])]
path = [round_globe(P, i + 1) if i < NW - 1 else P for i, P in enumerate(path)]; S0 = 0.0; J = []; BP, BS = [], []
for i, P in enumerate(path):
    l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; n = int(round(l[-1] / SP)); g = np.linspace(0, l[-1], n, endpoint=False); J.append(len(BP)); BP += list(np.stack([np.interp(g, l, P[:, c]) for c in range(3)], 1)); 
J.append(len(BP)); BP += [path[-1][-1]]; BP = np.array(BP); BS = np.arange(len(BP), dtype=float)
wire = np.concatenate(path); print("bulbs in the leading string", len(BP), "joints", J)
# ---- the net: one long spiral that hangs from twig tip to twig tip
P = []; z = 60.2; a = 0.0; last = None
while z > 1.7:
    r = float(outline(z, (a + np.pi) % (2 * np.pi) - np.pi)); q, dist = snap([r * np.cos(a), r * np.sin(a), z], .9); q = q + [0, 0, -.03]
    if last is None or np.linalg.norm(q - last) > .32: P.append(q); last = q
    st = .74 * rg.uniform(.85, 1.15); a += st / max(r, .35); z -= st / (2 * np.pi * max(r, .35)) * (1.12 if r > 1.2 else .7)
P = np.array(P); far = np.linalg.norm(P[:, None] - GLOBES[None], axis=2).min(1) > .95; gapd = True; cam = np.min([np.linalg.norm(P - camera(f)[0], axis=1) for f in range(0, int(T_STAR * 60), 6)], 0) > 1.2; ok = far & gapd & cam; print("bulbs in the net", len(P), "used", ok.sum())
up = np.array([0, 0, 1.0]); seg = []                   # wire with a little sag
for A, B, u1, u2 in zip(P[:-1], P[1:], ok[:-1], ok[1:]):
    if u1 and u2: u = np.linspace(0, 1, 5); W = A + (B - A) * u[:, None]; W[:, 2] -= .32 * np.linalg.norm(B - A) * u * (1 - u); seg.append(W)
cable = pbr("cable", (.006, .018, .010), .5); VV, QQ, c0 = [], [], 0
for W in seg + [wire[::3]]:
    t = np.gradient(W, axis=0); t /= np.linalg.norm(t, axis=1)[:, None] + 1e-9; b = np.cross(t, [.1, .2, .97]); b /= np.linalg.norm(b, axis=1)[:, None]; w = np.cross(b, t); an = np.arange(5) * 2 * np.pi / 5; V = W[:, None] + .0065 * (np.cos(an)[None, :, None] * b[:, None] + np.sin(an)[None, :, None] * w[:, None]); i, j = np.meshgrid(np.arange(len(W) - 1), np.arange(5), indexing="ij"); x = i * 5 + j; y = i * 5 + (j + 1) % 5; VV.append(V.reshape(-1, 3)); QQ.append(np.stack([x, y, y + 5, x + 5], -1).reshape(-1, 4) + c0); c0 += V.shape[0] * 5
quads("cable", np.concatenate(VV), np.concatenate(QQ), C, cable)
for k in range(NW):                                    # wire hook of each globe, up to its bough
    G = GLOBES[k]; u = np.linspace(0, 1, 30); H = hang[k] + [0, 0, .04]; A = G + [0, 0, 1.035]; W = A + (H - A) * u[:, None]; th = u * np.pi * 1.0; W += side(az(k)) * (.045 * np.sin(2 * np.pi * u))[:, None]; tube(f"hook {k}", W, .008, C, pbr("hook wire", (.75, .6, .35), .3, 1.0) if k == 0 else bpy.data.materials["hook wire"], 8)
# ---- the bulb
def bulb_material():
    n = N("bulb glass"); at = lambda q: n("Attribute", dict(attribute_type="INSTANCER", attribute_name=q)).outputs["Fac"]; s_, on, co, amp, dc = at("s"), at("on"), at("col"), at("amp"), at("disc")
    H, NN, T_ = n("Value"), n("Value"), n("Value"); H.label = "head"; NN.label = "count"; T_.label = "time"; H.outputs[0].name; fc = T_.outputs[0].driver_add("default_value"); fc.driver.expression = "frame/60"
    J_ = J
    f = lambda t: t * FPS
    def onscreen(fr, P):                             # height in the picture, 0 = top
        p, q = camera(fr); v = q - p; v = v / np.linalg.norm(v); r_ = np.cross(v, [0, 0, 1.0]); r_ /= np.linalg.norm(r_); u_ = np.cross(r_, v); w_ = P - p; return .5 - (w_ @ u_) / np.maximum(w_ @ v, .1) * LENS / SENSOR * 16 / 9
    B_ = np.array(BP); lead_keys = [(-1.0, .92)]
    for k in range(NW):                               # between two worlds the first bulb always stays in the upper part of the picture and arrives just before the next light comes on
        t0, t1 = (4 * k + 1.95 if k else 1.15), (T_ON[k + 1] - .14 if k < NW - 1 else 40.7); ts = np.arange(t0, t1 + .001, .1); ii = np.arange(J_[k], J_[k + 1] + 1); mid_ = 4 * k + 3.5; want = np.interp(ts, [t0, t0 + .9, mid_, t1 - .55, t1], [.05, .16, .30, .16, .05] if k < NW - 1 else [.05, .16, .24, .22, .0]); h_ = []
        for t, wy in zip(ts, want): y_ = onscreen(int(t * FPS), B_[ii]); g_ = np.where(y_ >= wy)[0]; h_.append(ii[g_[-1]] if len(g_) else ii[0])
        h_ = np.maximum.accumulate(np.array(h_, float)); h_ = np.convolve(np.pad(h_, 4, mode="edge"), np.hanning(11)[1:-1] / np.hanning(11).sum(), "valid"); a_, b_ = J_[k] + .92, J_[k + 1] + .92; e_ = np.clip((ts - t0) / .5, 0, 1); z_ = np.clip((ts - (t1 - .6)) / .6, 0, 1); z_ = z_ * z_ * (3 - 2 * z_)
        h_ = a_ * (1 - e_) + np.maximum(h_, a_) * e_; h_ = np.maximum.accumulate(h_ * (1 - z_) + b_ * z_); lead_keys += list(zip(ts, h_)); print("leg", k, "head", np.round(h_[::4] - J_[k], 1))
    hk = lead_keys
    for t, v in hk: H.outputs[0].default_value = v; H.outputs[0].keyframe_insert("default_value", frame=f(t))
    for k in range(NW):
        for t, v in ((T_ON[k] + .12, [3, 4, 4, 5, 5, 6, 6, 7, 7, 8][k]), (T_ON[k] + .38, [4, 4, 5, 5, 6, 6, 7, 7, 8, 8][k])): NN.outputs[0].default_value = v; NN.outputs[0].keyframe_insert("default_value", frame=f(t))
    for t, v in ((38.4, 8), (39.8, 18)): NN.outputs[0].default_value = v; NN.outputs[0].keyframe_insert("default_value", frame=f(t))
    AR = n("Value"); AR.label = "area"; CI = n("Value"); CI.label = "world of the first bulb"; key(CI.outputs[0], "default_value", [(-1.0, 0)] + [(T_ON[k] + .12, k) for k in range(1, NW)], interp="CONSTANT")
    for t, v in ((38.0 + LATER, 1.0), (T_BOTTOM, .33)): AR.outputs[0].default_value = v; AR.outputs[0].keyframe_insert("default_value", frame=f(t))
    DS = n("Value"); DS.label = "disc strength"; key(DS.outputs[0], "default_value", [(0.0, 0.0), (1.0, 0.0)])
    M = n.math; sm = lambda v, a, b: n("MapRange", dict(interpolation_type="SMOOTHSTEP"), Value=v, i1=a, i2=b, i3=0.0, i4=1.0).outputs[0]
    u = M("SUBTRACT", H.outputs[0], s_); lead = M("MULTIPLY", sm(u, 0.0, .45), M("SUBTRACT", 1.0, sm(M("SUBTRACT", u, NN.outputs[0]), -.05, .55)))
    CIF = M("FLOOR", M("ADD", CI.outputs[0], .001)); pal = [COL[w] for w in WORLDS] + [WARM]; NC = float(NW + 1); r1 = n.ramp(M("DIVIDE", M("ADD", M("MODULO", M("ADD", M("SUBTRACT", CIF, M("FLOOR", u)), M("MULTIPLY", M("ADD", CIF, 1.0), 700.0)), M("ADD", CIF, 1.0)), .5), NC), [(i / NC, c) for i, c in enumerate(pal)], "CONSTANT"); r2 = n.ramp(M("DIVIDE", M("ADD", co, .5), NC), [(i / NC, c) for i, c in enumerate(pal)], "CONSTANT")
    late = M("MULTIPLY", sm(M("SUBTRACT", T_.outputs[0], on), 0.0, .28), amp); lead = M("MULTIPLY", lead, M("SUBTRACT", 1.0, sm(T_.outputs[0], T_STAR, T_STAR + .5)))
    colr = n("MixRGB", None, Fac=M("GREATER_THAN", lead, .001), Color1=n("HueSaturation", None, Color=r2, Saturation=1.35).outputs[0], Color2=r1).outputs[0]; warm = n("MixRGB", None, Fac=.12, Color1=colr, Color2=(1, .75, .45)).outputs[0]; seen = n("LightPath").outputs["Is Camera Ray"]; warm = n("MixRGB", None, Fac=M("MULTIPLY", M("SUBTRACT", 1.0, seen), .50), Color1=warm, Color2=(1, .90, .80)).outputs[0]
    lw = n("LayerWeight", None, Blend=.35).outputs["Facing"]; core = M("ADD", .45, M("MULTIPLY", M("POWER", M("SUBTRACT", 1.0, lw), 2.0), 1.6))
    seen = n("LightPath").outputs["Is Camera Ray"]; st = M("MULTIPLY", M("ADD", M("MULTIPLY", lead, 1.0), late), M("ADD", M("MULTIPLY", seen, M("MULTIPLY", core, M("ADD", M("ADD", 3.0, M("MULTIPLY", lead, 3.5)), M("MULTIPLY", dc, DS.outputs[0])))), M("MULTIPLY", M("SUBTRACT", 1.0, seen), M("MULTIPLY", M("MULTIPLY", AR.outputs[0], M("SUBTRACT", 1.0, M("MULTIPLY", dc, M("MULTIPLY", DS.outputs[0], .14)))), M("ADD", 105.0, M("MULTIPLY", lead, 85.0)))))); body = n("MixRGB", dict(blend_type="MULTIPLY"), Fac=1.0, Color1=r2, Color2=(.16, .16, .16)).outputs[0]
    sh = n("BsdfPrincipled", None, Base_Color=body, Roughness=.12, Coat_Weight=.6, Emission_Color=warm, Emission_Strength=st); m = n.out(sh); return m
bm = bulb_material(); prof = [(0, .112), (.010, .108), (.020, .098), (.0275, .080), (.0305, .060), (.0290, .040), (.0225, .022), (.0165, .012)]; a = np.linspace(0, 2 * np.pi, 14, endpoint=False)
def lathe(nm, pf, c, m): V = np.concatenate([np.stack([r * np.cos(a), r * np.sin(a), 0 * a + z], 1) for r, z in pf]); i, j = np.meshgrid(np.arange(len(pf) - 1), np.arange(14), indexing="ij"); x = i * 14 + j; y = i * 14 + (j + 1) % 14; return quads(nm, V, np.stack([x, x + 14, y + 14, y], -1).reshape(-1, 4), c, m)
L = coll("BULB LIB", C); b1 = lathe("bulb", prof, L, bm); b2 = lathe("bulb socket", [(0, .016), (.0185, .016), (.0195, .008), (.0195, -.026), (.013, -.032), (0, -.032)], L, cable); bpy.ops.object.select_all(action="DESELECT"); b2.select_set(True); b1.select_set(True); bpy.context.view_layer.objects.active = b1; bpy.ops.object.join(); L.hide_render = True; L.hide_viewport = True
Q = P[ok]; X = np.concatenate([BP, Q]); n1, n2 = len(BP), len(Q); o_ = X.copy(); o_[:, 2] = 0; o_ /= np.linalg.norm(o_, axis=1)[:, None] + 1e-9; Zd = o_ * rg.uniform(.3, 1.0, (n1 + n2, 1)) + up * rg.uniform(-.2, 1.0, (n1 + n2, 1)) + rg.normal(0, .3, (n1 + n2, 3)); Zd[:n1] = o_[:n1] * .9 + up * .5 + rg.normal(0, .12, (n1, 3))
t_on = T_STAR + .12 + 6.75 * np.clip((62 - X[:, 2]) / 60.5, 0, 1) ** .92 + rg.normal(0, .045, len(X)); col = np.where(rg.random(len(X)) < .36, NW, rg.integers(0, NW, len(X))).astype(float); amp = rg.uniform(.75, 1.2, len(X)); disc = (rg.random(len(X)) < .13).astype(float); col = np.where((disc > 0) & (rg.random(len(X)) < .8), rg.integers(0, NW, len(X)), col)   # disc: the few bulbs that become soft circles behind the Earth
sv = np.full(len(X), -1e4); sv[:n1] = BS; sv[n1:] = 1e4; instancer("bulbs", X, frames(Zd), rg.uniform(.92, 1.1, len(X)) * 1.25, np.zeros(len(X)), L, C, dict(s=sv, on=t_on, col=col, amp=amp, disc=disc))
g = bpy.data.objects["bulbs"].modifiers["i"].node_group; io = next(x for x in g.nodes if x.bl_idname == "GeometryNodeInstanceOnPoints"); src_ = io.inputs["Scale"].links[0].from_socket; mu = g.nodes.new("ShaderNodeVectorMath"); mu.operation = "SCALE"; big = g.nodes.new("ShaderNodeValue"); g.links.new(src_, mu.inputs[0]); dn = g.nodes.new("GeometryNodeInputNamedAttribute"); dn.data_type = "FLOAT"; dn.inputs["Name"].default_value = "disc"; gr = g.nodes.new("ShaderNodeValue"); m1 = g.nodes.new("ShaderNodeMath"); m1.operation = "MULTIPLY_ADD"; g.links.new(dn.outputs["Attribute"], m1.inputs[0]); g.links.new(gr.outputs[0], m1.inputs[1]); g.links.new(big.outputs[0], m1.inputs[2]); g.links.new(m1.outputs[0], mu.inputs[3])
for t, v in ((0.0, 0.0), (1.0, 0.0)): gr.outputs[0].default_value = v; gr.outputs[0].keyframe_insert("default_value", frame=t * FPS)
big.outputs[0].default_value = 1.75; g.links.new(mu.outputs[0], io.inputs["Scale"])
for t, v in ((38.0 + LATER, 1.0), (T_BOTTOM, 1.75)): big.outputs[0].default_value = v; big.outputs[0].keyframe_insert("default_value", frame=t * FPS)   # far away the bulbs may be a little larger than life, otherwise they vanish between pixels
np.savez("bulbs.npz", X=X, on=t_on, col=col, J=np.array(J)); bpy.ops.wm.save_as_mainfile(filepath="/root/work/christmas/tree/lights_new.blend"); os.replace("lights_new.blend", "lights.blend"); print("saved bulbs", len(X))
