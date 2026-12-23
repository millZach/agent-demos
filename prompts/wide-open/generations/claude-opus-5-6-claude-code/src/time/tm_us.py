"""38.0 to 39.8: every age of us at once, like a long exposure with ten flashes. Ten clear, real people, from the first steps to a laughing old age, on a wide bow round tm_path.US;
between them our movement goes on as long sheets of lit silk (bake_veil.py), which thin out before the next one stands there."""
import math, os
import numpy as np
import bpy
import look, tm_path, clock
from tm_nodes import *
from bake_us_plan import GAP, KEY, AGE, N

# colours of the shirts and the trousers of the ten
SHIRT = [(.90, .56, .14)] * 3 + [(.84, .28, .17)] * 2 + [(.88, .74, .56)] * 2 + [(.12, .42, .40)] * 3          # as folk/ dresses us: saffron, coral, cream, teal; the silk between takes these colours
PANTS = [(.78, .66, .46)] * 3 + [(.80, .62, .48)] * 2 + [(.80, .66, .48)] * 2 + [(.62, .66, .56)] * 3


def place(u):
    """u 0 (small child) to 1 (old age), also a little beyond. Feet, and the way the row runs there (yaw in degrees, 0 = +y). The line itself is tm_path.row: it runs beside our flight."""
    d = tm_path.row(u + .01) - tm_path.row(u - .01); return tm_path.row(u), math.degrees(math.atan2(d[0], d[1]))


def _seen():
    """When each of the ten stands about six metres in front of us, and where our eyes are then: that is where they look and laugh."""
    T = np.arange(37.8, 40.1, 1 / 60); E = [tm_path.path(t) for t in T]; out = []
    for k in KEY:
        P = place(k / (N - 1))[0] + [0, 0, 1.2]; i = int(np.argmin([abs(-np.array(e["m"])[:3, 2] @ (P - e["pos"]) - 6.0) for e in E])); out.append((T[i], np.array(E[i]["pos"])))
    return out


SEEN = _seen()


def _turns():
    """How far each of the ten turns from the way the row runs towards us; in the middle of the row there is a whole twirl."""
    r = []
    for k, (t, c), q in zip(KEY, SEEN, (.98, .90, 1.0, .92, 1.02, .90, .97, .92, 1.0, .95)):
        p, yaw = place(k / (N - 1)); to = math.degrees(math.atan2(c[0] - p[0], c[1] - p[1])); d = (to - yaw) % 360; r.append(d * q)
    return np.array(r) - np.array([0] * 4 + [360] * 6)


TURNS = _turns()


def yaw_of(i):
    """The way the figure at place i of the row faces, in degrees from +y to +x."""
    s = np.asarray(i, float) / GAP; k = np.clip(s.astype(int) if s.ndim else int(s), 0, len(KEY) - 2); f = s - k; f = f * f * (3 - 2 * f); w = np.array([place(x / (N - 1))[1] for x in np.atleast_1d(i)]); r = w + (TURNS[k] * (1 - f) + TURNS[np.asarray(k) + 1] * f); return r if s.ndim else float(r[0])


def regions(v, c):
    """people's numbers (0 skin 1 hair 2 shirt 3 trousers 4 eyeballs) to ours: 5 = dark of the eye, 8 = white of the eye."""
    r = c.astype(np.float32).copy(); r[c == 9] = 4; e = c == 4
    if e.any():
        P = v[e]; k = len(P) // 2; o = np.full(len(P), 8.0, np.float32)
        for a, b in ((0, k), (k, len(P))): q = P[a:b]; m = q.mean(0); o[a:b] = np.where((q - m)[:, 1] / (np.linalg.norm(q - m, axis=1) + 1e-9) > .80, 5, 8)
        r[e] = o
    return r


def person(name="time_person", key="OBJECT", trail=True):
    """Skin, hair and cloth by region. Light comes through from behind; the running light glows from inside, deep red where the body is thick, gold where it is thin."""
    def b(g):
        co = g.out(g.node("ShaderNodeTexCoord"), "Object"); reg = g.attr("reg"); u = g.attr("u", key); wave = g.attr("wave", key); rnd = g.attr("rnd", key); n = g.noise(co, 34, 5, .6); n2 = g.noise(co, 5, 3); face = g.out(g.node("ShaderNodeLayerWeight", .5), "Facing")
        on = lambda k: g.math("COMPARE", reg, float(k), .5)
        skin = g.mix(n2, (.42, .20, .115), (.56, .30, .18)); skin = g.mix(g.step(.35, .75, n) * .35, skin, (.50, .18, .11)); hair = g.mix(g.step(.66, .95, u + n * .06), g.mix(n, (.012, .007, .005), (.05, .025, .014)) if trail else g.mix(g.frac(rnd * 3.7), (.16, .070, .028), (.42, .22, .085)), (.62, .58, .54))
        if trail:
            shirt = g.ramp(u, [(0, (.88, .80, .55)), (.10, (.90, .52, .16)), (.20, (.78, .20, .10)), (.30, (.10, .36, .32)), (.42, (.80, .73, .58)), (.62, (.80, .72, .57)), (.78, (.70, .30, .28)), (.92, (.62, .52, .72)), (1, (.86, .80, .74))]); pants = g.ramp(u, [(0, (.84, .78, .66)), (.12, (.18, .30, .46)), (.28, (.10, .14, .26)), (.42, (.30, .22, .14)), (.65, (.26, .22, .18)), (1, (.46, .38, .32))])
        else:
            shirt = g.ramp(rnd, [(0, (.86, .78, .60)), (.18, (.80, .22, .12)), (.34, (.90, .55, .12)), (.5, (.12, .38, .42)), (.66, (.84, .76, .66)), (.8, (.52, .14, .30)), (1, (.26, .42, .16))], "CONSTANT"); pants = g.ramp(g.frac(rnd * 7.3), [(0, (.30, .22, .14)), (.3, (.12, .16, .30)), (.55, (.60, .50, .38)), (.8, (.44, .12, .10))], "CONSTANT")
        shirt = g.mix(1.0, shirt, g.mix(rnd, (.74, .72, .70), (1.10, 1.08, 1.04)), "MULTIPLY") if trail else shirt; w = g.math("ABSOLUTE", g.sin(g.sep(co)[2] * 900.0)) * .3; c = g.mix(on(1), skin, hair); c = g.mix(on(2), c, shirt); c = g.mix(on(3), c, pants); c = g.mix(on(4), c, (.62, .02, .02)); c = g.mix(on(5), c, (.03, .016, .012)); c = g.mix(on(8), c, (.84, .80, .74))
        cloth = g.clamp(on(2) + on(3)); fold = g.noise(g.vec("MULTIPLY", co, (1, 1, .45)), 15, 4, .55, .8); bm = g.bump(fold * cloth * 1.6 + n * .16 + w * cloth * .02 + g.noise(co, 70, 2) * on(1), .55, .02)
        s = principled(g, Base_Color=c, Roughness=g.mix(cloth, (.46, .46, .46), (.88, .88, .88)), Specular_IOR_Level=.38, Sheen_Weight=cloth * .3, Normal=bm)
        warm = g.mix(g.step(.15, .85, face), (1.0, .26, .06), (1.0, .66, .24)); s = mixs(g, cloth * .34 + .06, s, transl(g, g.mix(1.0, c, (1.5, 1.25, .95), "MULTIPLY"), bm)); return add(g, s, emit(g, g.mix(.55, warm, g.mix(1.0, c, (2.2, 1.7, 1.0), "MULTIPLY")), wave * (g.step(.0, .9, face) * .6 + .15)))
    return material(name, b)


# ------------------------------------------------------------------ materials of the ten
def skin_mat():
    def b(g):
        co = g.out(g.node("ShaderNodeTexCoord"), "Object"); c = g.attr("col", out="Color"); n = g.noise(co, 55, 4, .6); n2 = g.noise(co, 9, 3); c = g.mix(1.0, c, g.mix(n * .5 + n2 * .5, (.88, .84, .82), (1.08, 1.07, 1.06)), "MULTIPLY"); return principled(g, Base_Color=c, Roughness=g.attr("rough"), Subsurface_Weight=.28, Subsurface_Radius=(1.0, .36, .18), Subsurface_Scale=.010, Specular_IOR_Level=.45, Normal=g.bump(g.noise(co, 420, 2), .10, .002))
    return material("time_skin", b)


def linen_mat():
    def b(g):
        co = g.out(g.node("ShaderNodeTexCoord"), "Object"); c = g.attr("dye", "OBJECT", "Color"); n = g.noise(co, 6, 5); slub = g.noise(g.vec("MULTIPLY", co, (260, 260, 30)), 1.0, 2) + g.noise(g.vec("MULTIPLY", co, (30, 30, 260)), 1.0, 2); c = g.mix(1.0, c, g.mix(g.clamp(n * .7 + slub * .25 - .05), (.74, .72, .70), (1.12, 1.10, 1.08)), "MULTIPLY"); crease = g.bump(slub * .12 + g.noise(co, 38, 4, .6, .6) * .5, .35, .006)
        s = principled(g, Base_Color=c, Roughness=.9, Sheen_Weight=.25, Sheen_Roughness=.5, Specular_IOR_Level=.2, Normal=crease); return mixs(g, .40, s, transl(g, g.mix(1.0, c, (1.35, 1.22, 1.05), "MULTIPLY"), crease))
    return material("time_linen", b)


def strands_mat():
    def b(g):
        t, w = g.attr("tone"), g.attr("grey"); dark = g.ramp(t, [(0, (.016, .008, .004)), (.55, (.050, .024, .012)), (1, (.16, .075, .032))]); c = g.mix(w, dark, (.80, .77, .72)); n = g.t.nodes.new("ShaderNodeBsdfHairPrincipled"); n.model = "CHIANG"; n.parametrization = "COLOR"; g.put(n.inputs["Color"], c); n.inputs["Roughness"].default_value = .34; n.inputs["Radial Roughness"].default_value = .4; n.inputs["Random Roughness"].default_value = .2; return S(g, n.outputs[0])
    return material("time_strands", b)


def mouth_mat():
    def b(g): k = g.attr("kind"); c = g.mix(g.step(.4, .6, k), (.70, .64, .54), (.40, .11, .09)); return principled(g, Base_Color=c, Roughness=.24, Coat_Weight=.5, Subsurface_Weight=.1, Subsurface_Scale=.003)
    return material("time_mouth", b)


def eye_mat():
    def b(g):
        a = g.attr("ang"); co = g.out(g.node("ShaderNodeTexCoord"), "Object"); iris = g.mix(g.noise(co, 900, 3), (.050, .022, .010), (.21, .105, .042)); c = g.mix(g.step(.50, .545, a), iris, (.80, .755, .71)); c = g.mix(g.step(.45, .53, a) * g.step(.60, .54, a) * .7, c, (.03, .015, .01)); c = g.mix(g.step(.20, .165, a), c, (.004, .003, .003)); return principled(g, Base_Color=c, Roughness=.28, Coat_Weight=1.0, Coat_Roughness=.03, Specular_IOR_Level=.4)
    return material("time_eye", b)


def eye_mesh():
    """A ball that looks along +y."""
    a = np.r_[np.linspace(.001, .7, 22), np.linspace(.78, math.pi - .001, 14)]; b = np.linspace(0, 2 * math.pi, 30, endpoint=False); A, B = np.meshgrid(a, b, indexing="ij"); r = 1 + .07 * np.exp(-(A / .42) ** 4); return (np.stack([np.sin(A) * np.cos(B), np.cos(A), np.sin(A) * np.sin(B)], -1) * r[..., None]).reshape(-1, 3), grid_faces(len(a), 30, close_v=True)[:, ::-1], A.ravel()


def fine_cloth(V, F, thick=.0016):
    """One step of Catmull-Clark and a thickness, in numpy. As modifiers on the twenty garments the same took 9 GB."""
    V, F = np.asarray(V, float), np.asarray(F, np.int64); n = len(V); a, b = F, np.roll(F, -1, 1); e = np.stack([np.minimum(a, b), np.maximum(a, b)], -1).reshape(-1, 2); key = e[:, 0] * n + e[:, 1]; u, first, inv, cnt = np.unique(key, return_index=True, return_inverse=True, return_counts=True); inv = inv.reshape(-1); E = e[first]; fp = V[F].mean(1); fs = np.zeros((len(E), 3)); np.add.at(fs, inv, np.repeat(fp, 4, 0)); mid = (V[E[:, 0]] + V[E[:, 1]]) / 2; edge = cnt != 2; ep = np.where(edge[:, None], mid, (mid * 2 + fs) / 4)
    val = np.bincount(E.ravel(), minlength=n).astype(float); R = np.zeros((n, 3)); np.add.at(R, E[:, 0], mid); np.add.at(R, E[:, 1], mid); nf = np.bincount(F.ravel(), minlength=n).astype(float); Q = np.zeros((n, 3)); np.add.at(Q, F.ravel(), np.repeat(fp, 4, 0)); m = np.maximum(val, 1)[:, None]; vp = (Q / np.maximum(nf, 1)[:, None] + 2 * R / m + (m - 3) * V) / m
    B = E[edge]; bn = np.bincount(B.ravel(), minlength=n); bs = np.zeros((n, 3)); np.add.at(bs, B[:, 0], V[B[:, 1]]); np.add.at(bs, B[:, 1], V[B[:, 0]]); vp = np.where((bn == 2)[:, None], V * .75 + bs / 8, np.where((bn > 0)[:, None], V, vp)); ie = inv.reshape(-1, 4) + n; ic = np.arange(len(F)) + n + len(E); W = np.concatenate([vp, ep, fp]); q = np.stack([np.stack([F[:, k], ie[:, k], ic, ie[:, k - 1]], 1) for k in range(4)], 1).reshape(-1, 4)
    N_ = np.cross(W[q[:, 2]] - W[q[:, 0]], W[q[:, 3]] - W[q[:, 1]]); nn = np.zeros_like(W); np.add.at(nn, q.ravel(), np.repeat(N_, 4, 0)); nn /= np.linalg.norm(nn, axis=1)[:, None] + 1e-12; h = np.stack([q, np.roll(q, -1, 1)], -1).reshape(-1, 2); k2 = np.sort(h, 1); _, i2, c2 = np.unique(k2[:, 0] * len(W) + k2[:, 1], return_index=True, return_counts=True); r = h[i2[c2 == 1]]; w = len(W); return np.concatenate([W + nn * thick / 2, W - nn * thick / 2]), np.concatenate([q, q[:, ::-1] + w, np.stack([r[:, 1], r[:, 0], r[:, 0] + w, r[:, 1] + w], 1)])


def coarser(V, F, K, size):
    """Points closer together than size become one. For teeth and tongue, which nobody sees from nearer than three metres."""
    q = np.round(np.asarray(V) / size).astype(np.int64); q -= q.min(0); m = q.max(0) + 1; _, first, inv = np.unique((q[:, 0] * m[1] + q[:, 1]) * m[2] + q[:, 2], return_index=True, return_inverse=True); inv = inv.reshape(-1); n = np.bincount(inv); W = np.stack([np.bincount(inv, V[:, j]) / n for j in range(3)], 1); G = inv[np.asarray(F)]; ok = (G[:, 0] != G[:, 2]) & (G[:, 1] != G[:, 3]); k = np.sort(G[ok], 1); _, keep = np.unique(k, axis=0, return_index=True); G = G[ok][keep]; same = G == np.roll(G, 1, 1); c = same.sum(1); T = G[c == 1]; return W, [G[c == 0], T[~same[c == 1]].reshape(-1, 3)], np.asarray(K)[first]


def strands(name, P, r, tone, grey, mat):
    n, k = P.shape[:2]; c = bpy.data.hair_curves.new(name); c.add_curves([k] * n); c.points.foreach_set("position", P.astype(np.float32).ravel()); c.points.foreach_set("radius", r.astype(np.float32).ravel()); c.materials.append(mat)
    for nm, v in (("tone", tone), ("grey", grey)): c.attributes.new(nm, "FLOAT", "CURVE").data.foreach_set("value", np.asarray(v, np.float32))
    return obj(name, c)


# who stands where in our row, from folk/: number -> age, kind of jump, size (1 = 1.66 m). It is always us, so it may be the same face; always another jump
FOLK = {0: ("us6", "open", .56), 1: ("us6", "jump", .70), 2: ("us6", "wave", .84), 3: ("us14", "jump", .96), 4: ("us14", "open", 1.0), 5: ("us30", "jump", 1.0), 6: ("us30", "wave", 1.0), 7: ("us75", "jump", 1.0), 8: ("us75", "open", .98), 9: ("us75", "wave", .96)}


def stand(n, mats, root):
    """Puts person n of the row in their place: from folk/ if made there, else our own. The one place where people come in. Returns their objects."""
    if n in FOLK:
        try:
            import parts; folk = parts.get("folk"); age, kind, size = FOLK[n]; name = f"time_f{n}_{age}"; is_ = folk.who(name, kind, size, 0)
            if is_.startswith("us") and folk.have(is_):
                e = spot(n, root); o = folk.person(name, bpy.context.scene.collection, kind=kind, size=size); o.parent = e; o.location = (0, 0, 0); o.rotation_euler = (0, 0, 0); o["time_folk"] = n; return [o]
        except Exception as x: print("folk not used for", n, x)
    return someone(n, mats, root)


def spot(n, root):
    """An empty where person n stands (feet, facing +y of the empty)."""
    e = bpy.data.objects.new(f"time_us{n}_place", None); bpy.context.scene.collection.objects.link(e); e.parent = root; e.location = place(KEY[n] / (N - 1))[0] - tm_path.US; e.rotation_euler = (0, 0, -math.radians(yaw_of(KEY[n]))); return e


def someone(n, mats, root):
    """One of our own ten."""
    f = f"{look.HERE}/assets/time/person_{n}.npz"
    if not os.path.exists(f): print("not there yet:", f); return None
    d = np.load(f); k, linen, hair, mouth, eye = mats; T = f"time_us{n}_"; out = []; e = spot(n, root); p = place(KEY[n] / (N - 1))[0]; yaw = yaw_of(KEY[n]); sv, hv = d["skin_v"], d["head_v"]; import bake_us_plan as plan; c, o = plan.child(AGE[n]), plan.old(AGE[n]); tone = np.array([.475 + .03 * c + .02 * o, (.245 + .02 * c) * (1 - .10 * c), (.142 + .012 * c) * (1 - .08 * c)])
    out.append(obj(T + "skin", mesh(T + "skin", np.concatenate([sv, hv]), [d["skin_f"], d["head_f"] + len(sv)], k, {"col": np.concatenate([np.concatenate([np.tile(tone, (len(sv), 1)), d["head_col"]]), np.ones((len(sv) + len(hv), 1))], 1), "rough": np.concatenate([np.full(len(sv), .52), d["head_rough"]])})))
    for nm, dye in (("shirt", SHIRT[n]), ("trousers", PANTS[n])):
        q = obj(T + nm, mesh(T + nm, *fine_cloth(d[nm + "_v"], d[nm + "_f"]), linen)); q["dye"] = [float(x) for x in dye]; out.append(q)
    mv, mf, mk = coarser(d["mouth_v"], d["mouth_f"], d["mouth_k"], .0014)
    out += [strands(T + "hair", d["hp"], d["hr"] * 1.0, d["ht"], d["hg"], hair), strands(T + "brows", d["bp"], d["br"], np.full(len(d["bp"]), .3), d["bg"], hair), strands(T + "lashes", d["lp"], d["lr"], np.zeros(len(d["lp"])), np.zeros(len(d["lp"])), hair), obj(T + "mouth", mesh(T + "mouth", mv, [f for f in mf if len(f)], mouth, {"kind": mk.astype(float)}))]
    V, F, A = eye_mesh(); R = np.array([[math.cos(math.radians(yaw)), math.sin(math.radians(yaw)), 0], [-math.sin(math.radians(yaw)), math.cos(math.radians(yaw)), 0], [0, 0, 1]]); cam = R.T @ (SEEN[n][1] - p)
    for j, E in enumerate(d["eye"]):
        t = cam - E; t /= np.linalg.norm(t); w = d["look"]; an = math.acos(np.clip(t @ w, -1, 1)); lim = math.radians(26); t = t if an < lim else (w * math.sin(an - lim) + t * math.sin(lim)) / math.sin(an); x = np.cross(t, d["up"]); x /= np.linalg.norm(x); out.append(obj(T + f"eye{j}", mesh(T + f"eye{j}", E + (V * float(d["eye_r"])) @ np.stack([x, t, np.cross(x, t)]), F, eye, {"ang": A})))
    if "thread_v" in d:
        def red(g): return principled(g, Base_Color=(.62, .015, .012), Roughness=.8, Sheen_Weight=.5)
        out.append(obj(T + "thread", mesh(T + "thread", d["thread_v"], d["thread_f"], bpy.data.materials.get("time_thread") or material("time_thread", red))))
    for q in out: q.parent = e
    return out


# ------------------------------------------------------------------ the silk between them
KIND = dict(arm=1, sleeve=0, leg=2, calf=2, side=0, front=0, back=0, hair=3, face=1)


def veil(root):
    d = np.load(f"{look.HERE}/assets/time/veil.npz"); I, L, names = d["i"].astype(float), d["lines"].astype(float), [str(x) for x in d["names"]]; yaw = np.radians(yaw_of(I)); P0 = np.array([place(i / (N - 1))[0] for i in I]) - tm_path.US; c, s = np.cos(yaw), np.sin(yaw); X = np.stack([L[..., 0] * c[:, None, None] + L[..., 1] * s[:, None, None], -L[..., 0] * s[:, None, None] + L[..., 1] * c[:, None, None], L[..., 2]], -1) + P0[:, None, None]; m = X.shape[2]; 
    w_ = np.exp(-.5 * (np.arange(-12, 13) / 3.6) ** 2); w_ /= w_.sum(); X = np.apply_along_axis(lambda q: np.convolve(np.pad(q, 12, mode="edge"), w_, mode="valid"), 0, X)      # silk has no kinks
    dist = np.abs(I / GAP - np.round(I / GAP)); fade = np.clip((dist - .07) / .27, 0, 1); fade = fade * fade * (3 - 2 * fade)
    V, F, at, base = [], [], {k: [] for k in ("u", "v", "kind", "fade", "line")}, 0; u = I / (N - 1)
    for j, nm in enumerate(names):
        k = KIND[nm.rstrip("RL") if nm not in KIND else nm]; Q = X[:, j]; V.append(Q.reshape(-1, 3)); F.append(grid_faces(len(I), m, base=base)); base += len(I) * m; vv = np.linspace(0, 1, m); kk = np.where(vv > .74, 1.0, 0.0) if nm.startswith("arm") else np.full(m, float(k))
        for q, x in (("u", np.repeat(u, m)), ("v", np.tile(vv, len(I))), ("kind", np.tile(kk, len(I))), ("fade", np.repeat(np.clip((dist - .20) / .24, 0, 1) ** 1.5 if nm.startswith(("arm", "sleeve", "face", "hair")) else fade, m)), ("line", np.full(len(I) * m, float(j)))): at[q].append(x)
    def b(g):
        u, v, k, fd, ln = (g.attr(q) for q in ("u", "v", "kind", "fade", "line")); w = g.attr("light", "OBJECT"); run = g.attr("run", "OBJECT"); on = lambda q: g.math("COMPARE", k, float(q), .5); sh = g.ramp(u, [(i / 9, SHIRT[i]) for i in range(10)]); tr = g.ramp(u, [(i / 9, PANTS[i]) for i in range(10)]); hr = g.ramp(u, [(0, (.10, .05, .025)), (.60, (.10, .05, .025)), (.80, (.45, .42, .40)), (1, (.85, .82, .78))]); c = g.mix(on(1), sh, (.86, .44, .24)); c = g.mix(on(2), c, tr); c = g.mix(on(3), c, hr); c = g.mix(g.attr("bloom"), c, (1.0, .34, .44))
        silk = g.noise(g.xyz(u * 26.0 - run * 1.3, v * 13.0 + ln * 7.7, ln * 3.1), 1.0, 5, .62, .35); fine = g.noise(g.xyz(u * 40.0 - run * 2.0, v * 60.0, ln * 5.0), 1.0, 2); st = g.step(.36, .80, silk * .72 + fine * .28); edge = g.step(0.0, .16, v) * g.step(1.0, .80, v); face = g.out(g.node("ShaderNodeLayerWeight", .35), "Facing"); al = fd * edge * (.035 + st * .50) * g.mix(face, (.85, .85, .85), (1.35, 1.35, 1.35)) * (1.0 - on(3) * .45); d = u - w; pulse = g.math("EXPONENT", d * d * -260.0) + g.step(.02, -.30, d) * .22
        s = mixs(g, .62, g.out(g.node("ShaderNodeBsdfDiffuse", c)), transl(g, g.mix(1.0, c, (1.5, 1.25, .95), "MULTIPLY"))); s = add(g, s, emit(g, g.mix(.55, c, (1.0, .56, .18)), pulse * (st * 1.5 + .15) + st * .10)); return mixs(g, g.clamp(al * (1.0 - g.attr("gone", "OBJECT"))), transp(g), s)
    o = obj("time_us_veil", mesh("time_us_veil", np.concatenate(V), np.concatenate(F), material("time_silk", b), {q: np.concatenate(x) for q, x in at.items()})); o.parent = root; o.visible_shadow = False; o["light"] = o["run"] = o["gone"] = 0.0; return o


CROWN = np.array([-1.5, -15.5, 11.5])         # inside the giant's crown: the row comes out of its blossoms


def stretch(t):
    """The row grows out of the blossoms of the giant like the wings out of the first butterfly: at first all stand at its beginning, then it draws out along its line towards the great vine. How long it is (0 to 1), how big the people are."""
    return .02 + .98 * clock.smoother(37.32, 38.62, t), .001 + .999 * clock.smooth(37.32, 37.80, t)


def line_():
    a, b = place(0.0)[0], place(1.0)[0]; return a, (b - a) / np.linalg.norm(b - a)


def birth(root):
    """What carries them: ribbons of rose silk from the crown to the first steps, and a stream of blossoms and petals that overtakes them and flies past us."""
    import tm_tree
    from tm_ribbon import points
    r = np.random.default_rng(8); e = bpy.data.objects.new("time_birth_to", None); bpy.context.scene.collection.objects.link(e); e.parent = root; e.location = place(0.0)[0] + [0, 0, .45] - tm_path.US; to = e
    def ends(g): oi = g.node("GeometryNodeObjectInfo", Object=to); oi.transform_space = "RELATIVE"; return tuple(float(x) for x in CROWN), g.out(oi, "Location")
    n, m, K = 64, 5, 11; at = {k: [] for k in ("s", "v", "a", "b", "u", "kind", "fade", "line", "bloom")}; F = []
    for k in range(K):
        s, v = [x.ravel() for x in np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, m), indexing="ij")]; o1, o2 = r.normal(0, 2.6, 3), r.normal(0, .34, 3) + [0, 0, .1]; F.append(grid_faces(n, m, base=k * n * m))
        for q, x in dict(s=s, v=v, a=np.tile(o1, (n * m, 1)), b=np.tile(o2, (n * m, 1)), u=0 * s, kind=0 * s, fade=np.clip(s * 5, 0, 1) * np.clip((1 - s) * 7, 0, 1), line=0 * s + 30 + k, bloom=1 - s * .75).items(): at[q].append(x)
    rib = obj("time_birth_silk", mesh("time_birth_silk", np.zeros((K * n * m, 3)), np.concatenate(F), bpy.data.materials["time_silk"], {q: np.concatenate(x) for q, x in at.items()})); rib["light"] = -9.0; rib["run"] = rib["gone"] = 0.0; rib.visible_shadow = False
    def flow(g, geo):
        t = g.time(); A, B = ends(g); s, v, ln = g.named("s"), g.named("v"), g.named("line"); a, b = g.vec("ADD", A, g.named("a", "FLOAT_VECTOR")), g.vec("ADD", B, g.named("b", "FLOAT_VECTOR")); M = g.vec("ADD", g.vec("SCALE", g.vec("ADD", a, b), scale=.5), g.xyz(0.0, 0.0, 1.6)); i = 1.0 - s; p = g.vec("ADD", g.vec("ADD", g.vec("SCALE", a, scale=i * i), g.vec("SCALE", M, scale=i * s * 2.0)), g.vec("SCALE", b, scale=s * s)); w = i * s * 4.0 + .15
        p = g.vec("ADD", p, g.xyz(g.sin(s * 7.0 - t * 9.0 + ln * 2.1) * w * .35 + (v - .5) * g.sin(s * 5.0 + ln - t * 3.0) * .5, g.sin(s * 9.0 - t * 8.0 + ln) * w * .3, g.sin(s * 8.0 - t * 10.0 + ln * 1.3) * w * .4 + (v - .5) * (.25 + w * .6))); return g.out(g.node("GeometryNodeSetPosition", Geometry=geo, Position=p))
    modifier(rib, "time_birth_flow", flow); store = col("time_birth_parts", hidden=True); bm = tm_tree.leafmat("time_birthbloom", True); src = []
    for i in range(4):
        v, f, c, al, ac = tm_tree.blossom(60 + i, (.25, .5, .8, .5)[i]); 
        if i == 3: v, f, c, al, ac = v[:70], f[:54], c[:70], al[:70], ac[:70]            # a single petal
        src.append(obj(f"time_birth{i}", mesh(f"time_birth{i}", v, f, bm, {"tone": c, "al": al, "ac": ac}), store))
    lens = np.full(640, -9.0); lens[245], lens[67] = 38.22478, 38.32353      # s: these two fly right through our eye and would tint a single picture pink (film 2589 and 2596, found with lead/near_petals.py): in that one they are not there, they have passed between two pictures
    N_ = 640; z = r.normal(0, 1, (N_, 3)); z /= np.linalg.norm(z, axis=1)[:, None]; pt = points("time_birth_stream", np.zeros((N_, 3)), dict(tau=r.uniform(37.00, 38.30, N_), a=r.normal(0, 3.2, (N_, 3)), b=z * (.75 + r.random((N_, 1)) ** 1.4 * 2.3), rnd=r.random(N_), sz=.055 + .13 * r.random(N_) ** 2.5, idx=r.choice(4, N_, p=[.24, .26, .2, .3]).astype(float), ax=r.normal(0, 1, (N_, 3)), lens=lens))
    def stream(g, geo):
        t = g.time(); A, B = ends(g); rn = g.named("rnd"); e = (t - g.named("tau")) / .62; k = g.max(e, 0.0); a, b = g.vec("ADD", A, g.named("a", "FLOAT_VECTOR")), g.vec("ADD", B, g.named("b", "FLOAT_VECTOR")); p = g.vec("ADD", g.vec("ADD", a, g.vec("SCALE", g.vec("SUBTRACT", b, a), scale=k)), g.xyz(g.sin(t * 5.0 + rn * 40.0) * .15, g.sin(t * 4.0 + rn * 71.0) * .15, g.sin(k * 3.1416) * 1.3)); geo = g.out(g.node("GeometryNodeSetPosition", Geometry=geo, Position=p)); s = g.named("sz") * g.step(.02, .25, e) * g.step(2.3, 1.7, e) * g.math("GREATER_THAN", g.abs(t - g.named("lens")), .007); js = g.t.nodes.new("GeometryNodeJoinGeometry"); rot = g.euler(t * 3.0 + rn * 30.0, t * 2.0 * rn + rn * 50.0, rn * 90.0)
        for j, o in enumerate(src): q = g.node("GeometryNodeInstanceOnPoints", Points=geo, Rotation=rot, Scale=g.xyz(s, s, s)); g.put(q.inputs["Selection"], g.math("COMPARE", g.named("idx"), float(j), .1) * g.math("GREATER_THAN", s, .001)); oi = g.node("GeometryNodeObjectInfo", Object=o); oi.inputs["As Instance"].default_value = True; g.put(q.inputs["Instance"], g.out(oi, "Geometry")); g.t.links.new(q.outputs[0], js.inputs[0])
        return S(g, js.outputs[0])
    modifier(pt, "time_birth_stream", stream); return rib


def build(q="final"):
    from mathutils import Matrix, Vector
    root = bpy.data.objects.new("time_us_root", None); bpy.context.scene.collection.objects.link(root); root.location = tm_path.US; mats = skin_mat(), linen_mat(), strands_mat(), mouth_mat(), eye_mat(); who = [stand(n, mats, root) for n in range(10)]; v = veil(root); a, ax = line_(); q = Vector((1, 0, 0)).rotation_difference(Vector(tuple(ax))); rail = bpy.data.objects.new("time_us_rail", None); bpy.context.scene.collection.objects.link(rail); rail.parent = root; rail.rotation_mode = "QUATERNION"; rail.location = a - tm_path.US; rail.rotation_quaternion = q; v.parent = rail; v.matrix_parent_inverse = (Matrix.Translation(Vector(tuple(a - tm_path.US))) @ q.to_matrix().to_4x4()).inverted(); L = lamps(); b = birth(root); print("us:", sum(len(x.data.vertices) for w in who if w for x in w if x.type == "MESH"), "points; seen at", [round(t, 2) for t, _ in SEEN], flush=True); return dict(root=root, rail=rail, lamps=[(x.data, x.data.energy) for x in L], spots=[bpy.data.objects.get(f"time_us{n}_place") for n in range(10)], veil=v, birth=b, folk=[x for w in who if w for x in w if "time_folk" in x])


def lamps():
    """Warm light from behind the row for a bright edge on hair and silk, soft light from our side for the faces."""
    import tm_sky
    a, ax = line_(); m = place(.5)[0]; left = np.array([-ax[1], ax[0], 0]); left /= np.linalg.norm(left); L = [tm_sky.lamp("AREA", "time_us_back", m + left * 11 + ax * 5 + [0, 0, 8], m + [0, 0, 1.0], 3600, (1, .64, .32), 6.0), tm_sky.lamp("AREA", "time_us_soft", m - left * 10 - ax * 5 + [0, 0, 5.0], m + [0, 0, 1.0], 2300, (1, .82, .66), 7.0)]
    for o in L: o.visible_camera = False
    return L


def animate(h, f0, f1):
    F = np.arange(f0 - 1, f1 + 2); T = F / 60; S = np.array([stretch(t) for t in T]); a, ax = line_(); one = np.ones(len(T)); look.keys(h["rail"], "scale", f0 - 1, np.stack([S[:, 0], S[:, 1], S[:, 1]], 1))
    for n, o in enumerate(h["spots"]):
        if o: p = place(KEY[n] / (N - 1))[0]; along = float((p - a) @ ax); look.keys(o, "location", f0 - 1, p[None] - tm_path.US + ax[None] * (along * (S[:, 0] - 1))[:, None]); look.keys(o, "scale", f0 - 1, np.stack([S[:, 1]] * 3, 1))
    come = np.array([clock.smoother(36.95, 37.85, t) for t in T])          # their lamps come with them: before that the tree stands in the light of our suns alone
    for d, e in h["lamps"]: look.keys(d, "energy", f0 - 1, e * come)
    if h["birth"]: look.keys(h["birth"], '["run"]', f0 - 1, (T - 38) * 9); look.keys(h["birth"], '["gone"]', f0 - 1, np.array([1 - clock.smooth(37.42, 37.7, t) * (1 - clock.smooth(38.45, 38.8, t)) for t in T]))
    look.keys(h["veil"], '["light"]', f0 - 1, (T - 38.15) / 1.45); look.keys(h["veil"], '["run"]', f0 - 1, T - 38); look.keys(h["veil"], '["gone"]', f0 - 1, np.array([1 - clock.smooth(37.45, 38.0, t) for t in T]))
    if h["folk"]:
        import parts; folk = parts.get("folk"); A = h.setdefault("frames", set()); A.update(int(f) for f in F); A = sorted(A)          # folk writes its keys anew at every call: so give it all frames of this run each time, else only the last group of frames would move
        for o in h["folk"]: folk.person_keys(o, A, np.array(A) / 60, phase=o["time_folk"] * .37 % 1, beats=4)
