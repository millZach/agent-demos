"""moving.py: she moves. add(sc, t, q) builds her once, everything then follows functions of the second alone (common/move.py): joints from take.py, skin turned with the bones,
the hoodie read from the run over the whole movement (clothtake.py, takefinish.py), curls that lag behind the head.   q = "move": coarser meshes, every 6th hair, a quarter of the fuzz, thicker."""
import bpy, math, os
import numpy as np
from mathutils import Matrix
from common import move
from woman import pose, take, touch, mats, gear, jaw, wrist, down
CACHE = "/root/worlds/cache/woman"; D = f"{CACHE}/take"
# loose hairs and the ends of the knot's locks, drawn in to the head by loose.py: how much thicker they are at the root, and their colour (melanin, red, roughness). Pale ends without a visible root seemed to hover over her head in front of the dark wall (8.0 to 9.07)
LOOSE = (1.5, .48, .32, .24) if os.environ.get("WOMAN_LOOSE", "1") != "0" else None


WRIST = [int(os.environ.get("WOMAN_WRIST", "3"))]          # the soft wrist of the right hand until she lets go of the lid (wrist.share, wrist.side): 0 as before, 1 soft, 2 soft and smoothed, 3 first 2, then 1 (wadd); a list, so that a test can change it
def wadd(t, wr, we, n_, a, sm):
    """moves of the skin of the soft wrist: 1 folds, 2 smoothed, 3 smoothed while she pulls the lid (a dent stayed on the outside at 7.8 and 7.9 s), then over to the folds from 8.00 to 8.17 s"""
    p = {1: 1., 2: 0., 3: float(ss(8.00, 8.17, t))}[WRIST[0]]; o = 0.
    if p > 0: o = o + p * wrist.add2(wr, we[1], n_, a)
    if p < 1: o = o + (1 - p) * (wrist.add2(wr, we[2], n_, a) + sm(t))
    return np.asarray(o, np.float32)
def soft(t): return float(1 - ss(8.50, 8.90, t)) if WRIST[0] else 0.
EAR = os.environ.get("WOMAN_EAR", "1") == "1"                 # more hair behind the top of the ears (ear.py)
DOWN = os.environ.get("WOMAN_DOWN", "1") == "1"               # downy hair on face, neck and forearms (down.py)
TEMPLE = .40, .80, .85                                   # curls before the ears: part of the hairs that stays, part of their length, thickness
A0, A1 = 5.62, 12.2                                      # seconds the hoodie knows
_J, _B = {}, {}


def J(t):
    """joints at second t, with a memory for a whole job (all her parts ask for the same seconds, up to three for every picture)"""
    k = round(float(t) * 1e6)
    if k not in _J:
        if len(_J) > 5000: _J.pop(next(iter(_J)))
        n = take.numbers(float(t)); j = pose.joints(n); j["n"] = n; _J[k] = j
    return _J[k]


def fr(R, p): m = np.eye(4); m[:3, :3] = R; m[:3, 3] = p; return m
def ss(a, b, x): x = np.clip((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)
def flag(t):
    """how much of the net is there: nothing before 7.93, all of it from 8.09 to the end. Without it the gold in her hair is another one in every picture, a fresh viewer saw that first of all (lead, 30 December, 02:59)"""
    return float(ss(7.93, 8.09, t))


LAMP = np.array([-1.45, -1.05, 1.78])                    # HOOD_HAIR in kitchen/scene.py
def net(col):
    """as on a film set: a small dark net with a soft edge between the lamp at the stove and the back of her head. While she sits bent forward the light goes through all of the hair there and makes one yellow block.
    Neither camera nor mirrors see it; it goes with her head, 28 cm away from it; back, hood and sleeves keep their light"""
    me = bpy.data.meshes.new("W_net"); r = .19; me.from_pydata([(-r, -r, 0), (r, -r, 0), (r, r, 0), (-r, r, 0)], [], [(0, 1, 2, 3)]); o = bpy.data.objects.new("W_net", me); col.objects.link(o)
    g = mats.G("W_netm"); x, y, _ = g.split(g.node("ShaderNodeTexCoord").outputs["Object"])[:3]; k = g.value("part"); d = g.f("SQRT", g.add(g.mul(x, x), g.mul(y, y))); c = g.mix(g.mul(g.ramp(d, .185, .105), k), (1, 1, 1), (.10, .10, .10)); me.materials.append(g.done(g.node("ShaderNodeBsdfTransparent", {"Color": c}).outputs[0])); move.num(k.node.outputs[0], "default_value", flag)
    o.visible_camera = o.visible_glossy = False                      # the light in hair comes in through "transmission" rays that meet the lamp by themselves: they have to see the net too
    def f(t):
        j = J(t); c = j["head"] + j["Rh"] @ np.array([.004, -.115, .045]); z = LAMP - c; z /= np.linalg.norm(z); x = np.cross([0, 0, 1.], z); x /= np.linalg.norm(x); return fr(np.stack([x, np.cross(z, x), z], 1), c + z * .28)
    move.obj(o, f)


def headm(t): j = J(t); return fr(j["Rh"], j["head"])


class Skin:
    """points carried by several frames"""
    def __init__(s, V, W):
        s.n = len(V); s.p = []
        for w in W: i = np.flatnonzero(w > 1e-3); s.p.append((i, V[i].astype(np.float32), w[i, None].astype(np.float32)))
    def __call__(s, Ms, add=None):
        o = np.zeros((s.n, 3), np.float32)
        for (i, v, w), M in zip(s.p, Ms):
            if len(i): v = v if add is None else v + add[i]; o[i] += (v @ M[:3, :3].T.astype(np.float32) + M[:3, 3].astype(np.float32)) * w
        return o


def low(name, v, f, part):
    """a coarser net of a skin: numbers of the points of the fine one that stay, and new faces; made once"""
    p = f"{D}/low_{name}_{part:.3f}.npz"
    if not os.path.exists(p):
        from mathutils.kdtree import KDTree
        from woman.scene import mesh
        o = mesh("low", v, f); m = o.modifiers.new("d", "DECIMATE"); m.ratio = part; m.use_collapse_triangulate = True; me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); q = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", q); q = q.reshape(-1, 3); me.calc_loop_triangles(); g = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", g); g = g.reshape(-1, 3); k = KDTree(len(v)); [k.insert(x, i) for i, x in enumerate(v.tolist())]; k.balance(); i = np.array([k.find(x)[1] for x in q.tolist()]); u, r = np.unique(i, return_inverse=True); g = r.reshape(-1)[g]; g = g[(g[:, 0] != g[:, 1]) & (g[:, 1] != g[:, 2]) & (g[:, 0] != g[:, 2])]
        os.makedirs(D, exist_ok=True); np.savez(f"{p}.{os.getpid()}.npz", i=u, f=g); os.replace(f"{p}.{os.getpid()}.npz", p); d = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(d); print(f"  {name}: {len(v)} -> {len(u)} points")
    d = np.load(p); return d["i"], d["f"]


class Track:
    """points written down 60 times a second as whole numbers; straight on in between"""
    def __init__(s, tag): m = np.load(f"{D}/hoodie_{tag}.npz"); s.m = {k: m[k] for k in m.files}; s.q = np.load(f"{D}/hoodie_{tag}.npy", mmap_mode="r"); s.a = int(m["first"]); s.mem = {}
    def __call__(s, t):
        k = round(t * 1e6)
        if k not in s.mem:
            if len(s.mem) > 5: s.mem.pop(next(iter(s.mem)))
            x = min(max(t * 60 - s.a, 0), len(s.q) - 1.001); i = int(x); u = x - i; p = s.q[i] * np.float32(1 - u) + s.q[i + 1] * np.float32(u); s.mem[k] = p * np.float32(s.m["unit"]) + s.m["mid"].astype(np.float32)
        return s.mem[k]


class Tuck:
    """how far neck and shirt go in under the cloth in every picture (taketuck.py). Without that file: nothing, but it leaves what the file needs"""
    def __init__(s, name, v, W, inv, f, i, keep):
        p = f"{D}/skin_{name}.npz"; new = dict(v=np.asarray(v, "f4"), w=np.asarray(W, "f4"), inv=np.asarray(inv, float), f=np.asarray(f, "i4"), i=np.asarray(i, "i4"), keep=np.asarray(keep, "f4")); s.i = new["i"]; s.q = None
        try: old = np.load(p); same = all(old[k].shape == x.shape and np.allclose(old[k], x, atol=1e-5) for k, x in new.items())
        except (OSError, KeyError, ValueError): same = False
        if not same: np.savez(f"{p}.{os.getpid()}.npz", **new); os.replace(f"{p}.{os.getpid()}.npz", p); print(f"  {name}: skin is new, please run taketuck.py and collar.py"); return
        if os.path.exists(f"{D}/tuck_{name}.npy") and os.path.getmtime(f"{D}/tuck_{name}.npy") > os.path.getmtime(p): s.q = np.load(f"{D}/tuck_{name}.npy", mmap_mode="r"); s.a = int(np.load(f"{D}/hoodie_take.npz")["first"])
    def __call__(s, t, P):
        if s.q is None: return P
        x = min(max(t * 60 - s.a, 0), len(s.q) - 1.001); k = int(x); u = np.float32(x - k); P[s.i] += (s.q[k] * (1 - u) + s.q[k + 1] * u) * np.float32(2e-6); return P


def normals(v, f):
    q = v[f]; n = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); N = np.stack([np.bincount(f.ravel(), np.repeat(n[:, k], f.shape[1]), len(v)) for k in range(3)], 1); return (N / (np.linalg.norm(N, axis=1)[:, None] + 1e-20)).astype(np.float32)


_G = None
def lag(t):
    """where 'down' lies for what hangs from her head (head space), swinging behind the head: a pendulum of 2 swings a second that dies quickly. Worked out once from 5.0 s on"""
    global _G
    if _G is None:
        T = np.arange(4.9, 11.7, 1 / 60); js = [pose.joints(take.numbers(t)) for t in T]; P = np.array([j["C1"] + j["Rh"] @ [0, .02, .06] for j in js]); w = np.hanning(9); w /= w.sum(); a = np.gradient(np.gradient(P, 1 / 60, axis=0), 1 / 60, axis=0); a = np.stack([np.convolve(np.pad(a[:, k], 4, mode="edge"), w, "valid") for k in range(3)], 1); G = np.array([j["Rh"].T @ (np.array([0, 0, -9.81]) - .8 * q) / 9.81 for j, q in zip(js, a)]); fine = np.arange(4.9, 11.65, 1 / 480); H = np.stack([np.interp(fine, T, G[:, k]) for k in range(3)], 1); x, v = H[0].copy(), np.zeros(3); O = np.empty_like(H); w0, z = 12.5, .38
        for i in range(len(fine)): v += (w0 * w0 * (H[i] - x) - 2 * z * w0 * v) / 480; x = x + v / 480; O[i] = x
        _G = (fine, O)
    return np.array([np.interp(t, _G[0], _G[1][:, k]) for k in range(3)])


def add(sc, t, q="move"):
    from woman.scene import mesh, strands
    col = bpy.data.collections.new("WOMAN"); sc.collection.children.link(col); lo = q in ("move", "real"); fine = q == "real" or os.environ.get("WOMAN_HAIR") == "real"; skin, nail, face = mats.skin_hands(), mats.nails(), mats.skin_face(); _J.clear()
    # ---- hands
    B = pose.skel.BONES; rest = pose.HR.rest(); inv = {b: np.linalg.inv(rest[b]) for b in B}
    for s in "RL":
        d = np.load(f"{CACHE}/hand/W{s}.npz"); v, f = d["v"], d["f"]; i, g = low("hand" + s, v, f, .40) if lo else (np.arange(len(v)), f); el = (np.c_[v[i], np.ones(len(i))] @ np.linalg.inv(rest["fore"])[1]); g = g[(el[g] > .030).all(1)]; wi, wv = d["wi"][i], d["wv"][i]; W = [(wv * (wi == b)).sum(1) for b in range(len(B))]; sk = Skin(v[i], W); mir = np.diag([-1., 1, 1, 1]) if s == "L" else np.eye(4); n_ = normals(v, f); wr = [x[i] for x in wrist.form(v, n_)]; we = {q: [x[i] for x in wrist.side(v, n_, p_)] for q, p_ in wrist.FORM.items()} if s == "R" else None; n_ = n_[i]; sk2 = Skin(v[i], wrist.share(v[i], W, list(B))) if s == "R" else None; sm = wrist.Smooth(f"{CACHE}/wrist_soft.npz", i, len(v)) if s == "R" else None
        def f_hand(t, s=s, sk=sk, mir=mir, wr=wr, n_=n_, sk2=sk2, we=we, sm=sm):
            j = J(t); a = j["arm" + s]; Ms = [a[b] @ mir @ inv[b] if b in a else np.eye(4) for b in B]; o = sk(Ms, wrist.add(wr, n_, a)); k = soft(t) if s == "R" else 0.          # bone, cords and folds of a bent wrist
            if k > 0: o = o * (1 - k) + sk2(Ms, wadd(t, wr, we, n_, a, sm)) * k
            for fun in (lambda P: touch.lid(P, touch.shut(t)), touch.deck):                                  # the pad of a finger is flattened by what it presses
                near = np.flatnonzero((o[:, 1] > -.34) & (o[:, 1] < .12) & (o[:, 2] < 1.02) & (np.abs(o[:, 0]) < .19)) if fun is not touch.deck else np.flatnonzero((o[:, 2] < .77) & (o[:, 1] > -.29) & (o[:, 1] < -.03) & (np.abs(o[:, 0]) < .178))
                if not len(near): continue
                p = o[near].astype(float); dd = fun(p); m = dd < 0
                if m.any(): z = p[m]; e = 2e-4; gr = np.stack([fun(z + np.eye(3)[k] * e) - fun(z - np.eye(3)[k] * e) for k in range(3)], 1) / 2 / e; o[near[m]] = z - gr * np.maximum(dd[m], -.006)[:, None]
            return o
        o = mesh("W_hand" + s, v[i], g[:, ::-1] if s == "L" else g, [skin], col=col, attrs={a: d[a][i] for a in ("rest", "m1", "m2", "m3", "m4", "thin")}); move.pts(o, f_hand)
        if DOWN:
            F = np.concatenate([g[:, :3], g[:, [0, 2, 3]]]) if g.shape[1] == 4 else g; own = down.arm(v[i], d["m1"][i], -(np.c_[v[i], np.ones(len(i))] @ np.linalg.inv(rest["hand"])[1]), F, 9000, rest["hand"][:3, 1]); print(f"  down on arm {s}: {len(own['l'])} hairs on {own['area']:.0f} cm2, {own['l'].mean():.2f} mm"); R_ = v[i] * 1000.
            if s == "L": R_ = R_ * [-1, 1, 1]; F = F[:, ::-1]; own = dict(own, d=own["d"] * [-1, 1, 1], b=own["b"][:, ::-1])
            fd = down.ride(own, R_, F, f_hand); o = strands("W_down_arm" + s, fd(move.NOW[0]).reshape(-1, 4, 3), .000019, .000006, mats.down("W_down_arm", .32), col); move.pts(o, fd)
        for k in range(5):
            b = "dp%d" % (k + 1); x = d[f"nail{k}_v"]; M = mir @ inv[b]; y = np.c_[x, np.ones(len(x))] @ M[:3].T; F = d[f"nail{k}_f"]; o = mesh(f"W_nail{s}{k}", y, F[:, ::-1] if s == "L" else F, [nail], col=col, attrs=dict(m1=d[f"nail{k}_m"], rest=x)); move.obj(o, lambda t, s=s, b=b: J(t)["arm" + s][b])
    a = np.linspace(0, 2 * math.pi, 33)[:-1]; up = 1 + .075 * np.exp(-.5 * ((a - 2.50) / .36) ** 2); o = gear.curve("W_hairtie", [np.stack([np.cos(a) * .0268 * up, -.026 + .0035 * np.sin(a * 2 + 1), np.sin(a) * .0205 * up - .0012], 1)], .0016, mats.plain("W_tie", (.018, .016, .018), .8, bump=.0002), col, 3, True); move.obj(o, lambda t: fr(J(t)["armL"]["fore2"][:3, :3], J(t)["wrL"]))
    # ---- head and neck: the net with closed lips; while she yawns the head of the open-mouthed net sits on the neck of the closed one (neck2.py), before and after that it waits far below
    from woman.neck2 import Neck2
    nets = {}
    for key in ("click", "up"): d = np.load(f"{CACHE}/head_{key}.npz"); nets[key] = d, *(low("head_" + key, d["v"].astype(float), d["f"], .22) if lo else (np.arange(len(d["v"])), d["f"]))
    N2 = Neck2(len(nets["up"][1]), len(nets["click"][1]))
    SW = [take_switch(True), take_switch(False)]; smile = [((24.5, 8, -65), 13, (2.6, -1.2, 3.2)), ((40, -4, -46), 17, (1.2, .8, 1.6))]
    hairs = None
    for key in ("click", "up"):
        d, i, g = nets[key]; jk = pose.at(key); jaw0 = pose.numbers(key)["jaw"]; v = d["v"].astype(float)[i]; r = d["rest"][i].astype(float); u = (v - jk["C7"]) @ (jk["C1"] - jk["C7"]) / ((jk["C1"] - jk["C7"]) ** 2).sum()
        w3 = jaw.carry(r, v, jk, jaw0, key); wh = w3[0]; sk = Skin(np.zeros_like(v) + v, w3); inv3 = [np.linalg.inv(x) for x in (fr(jk["Rh"], jk["head"]), fr(jk["Rn"], jk["C7"]), fr(jk["Rc"], jk["T12"]))]
        sm = sum(np.exp(-(((np.abs(r[:, 0]) - c[0]) ** 2 + (r[:, 1] - c[1]) ** 2 + (r[:, 2] - c[2]) ** 2) / rad ** 2))[:, None] * np.stack([np.sign(r[:, 0]) * a[0], np.full(len(r), a[1]), np.full(len(r), a[2])], 1) for c, rad, a in smile) @ jk["Rh"].T * 1e-3
        wj = jaw.closing(r, jaw0, jk) if key == "up" else None; tk = None if key == "up" else Tuck("head_" + key, v, w3, inv3, g, np.flatnonzero(wh < .97), np.clip((.97 - wh) / .3, 0, 1))
        def f_head(t, key=key, sk=sk, inv3=inv3, sm=sm, wj=wj, r=r, jaw0=jaw0, Rk=jk["Rh"], tk=tk):
            j = J(t); on = SW[0] < t < SW[1]; o = sm * j["n"]["smile"]
            if key == "up": o = o + (jaw.jawed(r, float(j["n"]["jaw"]) - jaw0, wj) - r) @ Rk.T * 1e-3
            p = sk([m @ x for m, x in zip((fr(j["Rh"], j["head"]), fr(j["Rn"], j["C7"]), fr(j["Rc"], j["T12"])), inv3)], o.astype(np.float32))
            if key == "click": p = tk(t, p); return N2.click(p, j) if on else p
            if on: return N2.up(p, j)
            p[:, 2] -= 100; return p
        c = v[g].mean(1); a_, b_ = jk["C7"], jk["notch"]; x = np.clip((c - a_) @ (b_ - a_) / ((b_ - a_) @ (b_ - a_)), 0, 1); far = (np.linalg.norm(c - a_ - x[:, None] * (b_ - a_), axis=1) > .080) & (c[:, 2] < a_[2] + .02); mk = mask("head_" + key, len(v)) if key == "click" else None; far = ~N2.stay(g) if key == "up" else far if mk is None else ~mk[g].all(1); o = mesh("W_head_" + key, v, g[~far], [face], col=col, attrs=dict(rest=r, z1=d["z1"][i], z2=d["z2"][i])); move.pts(o, f_head)
        if DOWN:
            F = np.concatenate([g[~far][:, :3], g[~far][:, [0, 2, 3]]]) if g.shape[1] == 4 else g[~far]
            if key == "click": hairs = down.face(r, d["z1"][i], d["z2"][i], F, int(os.environ.get("WOMAN_DOWN_N", "110000"))); own = hairs; print(f"  down: {len(own['l'])} hairs on {own['area']:.0f} cm2, {own['l'].mean():.2f} mm")
            else: F = F[N2.g[:, 0][F].max(1) < .02]; own = down.move_to(hairs, jaw.jawed(r, -jaw0, wj), F)
            fd = down.ride(own, r, F, f_head); o = strands("W_down_" + key, fd(move.NOW[0]).reshape(-1, 4, 3), .000012, .000004, mats.down(), col); move.pts(o, fd)
    # ---- below the hoodie: collar and waist of the shirt, leggings, socks
    d = np.load(f"{CACHE}/body_click.npz"); jk = pose.at("click"); v = d["v"].astype(float); i, g = low("body", v, d["f"], .3) if lo else (np.arange(len(v)), d["f"]); part = d["part"] if len(d["part"]) == len(d["f"]) else None; v = v[i]; fp = nearpart(d, i, g); tee = pointpart(len(v), g, fp) == 0; up = ss(jk["hip"][2] + .06, jk["T12"][2] + .04, v[:, 2]); W = [np.where(tee, 1 - up, 0.), np.where(tee, up, 0.)]; Fk = [fr(jk["Rp"], jk["hip"]), fr(jk["Rc"], jk["T12"])]; left = np.ones(len(v)) * ~tee
    for s in "RL": a_, b_ = jk["thigh" + s], jk["knee" + s]; u = (v - a_) @ (b_ - a_) / ((b_ - a_) ** 2).sum(); side = (v[:, 0] > a_[0] * .5 + jk["thigh" + ("L" if s == "R" else "R")][0] * .5) == (s == "R"); w = ss(-.05, .30, u) * ss(1.05, .85, u) * side * ~tee; W.append(w); left = left - w; Fk.append(thigh(jk, s))
    st = left * ((v[:, 1] > -.40) | (v[:, 2] < .50)); W[0] = W[0] + left - st; W.append(st); Fk.append(np.eye(4)); sk = Skin(v, W); invb = [np.linalg.inv(x) for x in Fk]; tb = Tuck("body", v, W[:2], invb[:2], g, np.flatnonzero(tee), np.ones(len(v)))
    def f_body(t, sk=sk, invb=invb): j = J(t); return tb(t, sk([m @ x for m, x in zip([fr(j["Rp"], j["hip"]), fr(j["Rc"], j["T12"]), thigh(j, "R"), thigh(j, "L"), np.eye(4)], invb)]))
    c = v[g].mean(1); a_, b_ = jk["C7"], jk["notch"]; x = np.clip((c - a_) @ (b_ - a_) / ((b_ - a_) @ (b_ - a_)), 0, 1); keep = (fp != 0) | (c[:, 2] < jk["hip"][2] + .16)          # of the shirt only the waist: nothing of it shows at the neck
    o = mesh("W_body", v, g[keep], [mats.knit_dark("W_tee", (.42, .41, .39)), mats.knit_dark("W_leggings", (.0115, .0115, .0135), .8), mats.knit_dark("W_socks", (.235, .205, .165), 2.2)], col=col, attrs=dict(rest=v)); o.data.polygons.foreach_set("material_index", fp[keep].astype(np.int32)); move.pts(o, f_body)
    # ---- hoodie, pocket, cords
    hood(col, mesh, strands, q)
    # ---- hair: what is pinned up goes with the head, the loose curls swing
    h = np.load(f"{CACHE}/hair_up.npz"); hc = np.load(f"{CACHE}/hair_click.npz"); ju, jc = pose.at("up"), pose.at("click"); loc = lambda P, j: (P - j["head"]) @ j["Rh"]; H, H2, H3 = mats.hair("W_hair", *mats.BROWN), mats.hair("W_hair_fine", .30, .30, .24), mats.hair("W_hair_baby", .44, .34, .26); rng = np.random.default_rng(1); nth = 2 if fine else 6 if lo else 1; fat = 1.3 if fine else 2.1 if lo else 1.
    HL = mats.hair("W_hair_loose", *LOOSE[1:]) if LOOSE else H2; near = np.load(f"{CACHE}/hair_loose.npz") if LOOSE else h
    for n, a, b in (("scalp", 44e-6, 34e-6), ("knot", 44e-6, 30e-6), ("stray", 38e-6, 20e-6), ("wisp", 58e-6, 30e-6), ("fly", 52e-6, 28e-6), ("baby", 28e-6, 13e-6), ("brows", 42e-6, 12e-6), ("lashes", 50e-6, 10e-6)):
        st = 1 if n in ("brows", "lashes") else 1 if fine and n in ("wisp", "fly") else 2 if lo and n in ("wisp", "fly") else nth; k = 1. if st == 1 else fat; P = (near if LOOSE and n in near.files else h)[n][::st].astype(float); a *= LOOSE[0] if LOOSE and n in ("stray", "wisp", "fly") else 1.
        P = loc(P, ju); o = strands("W_hair_" + n, P, a * k, b * k, H3 if n == "baby" else HL if n in ("stray", "wisp", "fly") else H, col, rng.uniform(.75, 1.2, len(P))); move.obj(o, headm)
    if EAR and os.path.exists(f"{CACHE}/hair_ear.npz"): P = np.load(f"{CACHE}/hair_ear.npz")["ear"].astype(float); o = strands("W_hair_ear", P, 44e-6 * min(fat, 1.7), 34e-6 * min(fat, 1.7), H, col, np.random.default_rng(42).uniform(.75, 1.2, len(P))); move.obj(o, headm)          # behind the top of the ears (ear.py)
    # the curls in front of the ears cross the cheek when she looks down: at this distance a thick dark curl on the cheek reads as a crack in the skin. So these are few, thin, a bit shorter and of the finer hair, in every quality
    cu, cc = loc(h["curls"].astype(float), ju).astype(np.float32), loc(hc["curls"].astype(float), jc).astype(np.float32); r_ = cu[:, 0] * 1000; tm = (np.abs(r_[:, 0]) > 54) & (r_[:, 1] > -58) & (r_[:, 2] > -2) & (r_[:, 2] < 46); st = 2 if fine else 4 if lo else 1; gu, gc = ju["Rh"].T @ [0, 0, -1.], jc["Rh"].T @ [0, 0, -1.]; gd = gu - gc
    few = np.flatnonzero(tm)[np.random.default_rng(8).random(tm.sum()) < TEMPLE[0]]; many = np.flatnonzero(~tm)[::st]
    for name, i_, K, fat_, m_ in (("W_hair_curls", many, 120, fat, H), ("W_hair_temple", few, int(120 * TEMPLE[1]), TEMPLE[2], H2)):
        Pu, Pc = cu[i_, :K], cc[i_, :K]; ln = np.linalg.norm(Pu - Pu[:, :1], axis=2)[..., None]
        def f_curl(t, Pu=Pu, Pc=Pc, ln=ln):
            g_ = lag(t); u = float(np.clip((g_ - gc) @ gd / (gd @ gd), -.35, 1.35)); o = (g_ - gc - u * gd).astype(np.float32); o[2] = 0; P = Pc * (1 - u) + Pu * u + ln * o * .75; m = headm(t).astype(np.float32); return (P.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3])
        o = strands(name, Pu, 44e-6 * fat_, (24e-6 if name == "W_hair_curls" else 9e-6) * fat_, m_, col, rng.uniform(.75, 1.2, len(Pu))); move.pts(o, f_curl)
    # ---- small things in head space
    def local(make, m=None):
        old = set(col.objects); make(); [move.obj(o, lambda t, k=np.array(o.matrix_basis): headm(t) @ k) for o in set(col.objects) - old]
    I = dict(Rh=np.eye(3), head=np.zeros(3)); core = loc(h["core"].astype(float), ju); pen = loc(h["pencil"].astype(float), ju); metal = mats.plain("W_metal", (.62, .55, .44), .22, 1.0)
    local(lambda: gear.glasses(col, I, metal, mats.glass())); local(lambda: gear.pencil(col, *pen, dict(paint=mats.plain("W_paint", (.62, .36, .035), .34), wood=mats.plain("W_pw", (.46, .30, .17), .7), lead=mats.plain("W_lead", (.03, .03, .032), .35), metal=mats.plain("W_fer", (.55, .52, .42), .3, 1.0), rubber=mats.plain("W_rub", (.50, .21, .17), .8))))
    import bmesh; me = bpy.data.meshes.new("W_knotcore"); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1.0); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new("W_knotcore", me); col.objects.link(o); me.materials.append(mats.plain("W_core", (.010, .006, .004), .8, spec=.1)); K = fr(np.diag([.019, .017, .017]), core); move.obj(o, lambda t: headm(t) @ K)
    net(col)
    gear.chair(col, mats.wood_chair()); print("woman moves:", move.says(), flush=True); return col


def take_switch(first):
    """second (between two pictures) at which the jaw passes 2.6 degrees on the way down (first) or up"""
    k = "jaw%d" % first
    if k not in _B:
        T = np.arange(8.6, 11.0, 1 / 60) + 1 / 120; a = np.array([take.body(t)["jaw"] for t in T]); i = np.flatnonzero(a > 2.6); _B[k] = float(T[i[0]] if first else T[i[-1]]) if len(i) else 99.
    return _B[k]


def mask(name, n):
    """points of a coarse net that lie inside the opening of the collar in some picture, down to 3 cm (takemask.py); None before that file is there"""
    p = f"{D}/mask_{name}.npy"; m = np.load(p) if os.path.exists(p) else np.zeros(0)
    if len(m) != n: print(f"  {name}: please run takemask.py"); return None
    return m > -.030


def thigh(j, s):
    a, b = np.asarray(j["thigh" + s]), np.asarray(j["knee" + s]); y = (b - a) / np.linalg.norm(b - a); x = np.cross(y, [0, 0, 1.]); x /= np.linalg.norm(x); return fr(np.stack([x, y, np.cross(x, y)], 1), a)


def nearpart(d, i, g):
    """what a coarse face belongs to: shirt, leggings, sock"""
    p = d["part"]; n = len(d["v"])
    if len(p) != n: q = np.zeros(n, int); q[d["f"].ravel()] = np.repeat(p, d["f"].shape[1]); p = q
    else: q = np.zeros(n, int); q[d["f"].ravel()] = np.repeat(p[:len(d["f"])], d["f"].shape[1]); p = q
    return np.sort(p[i][g], 1)[:, g.shape[1] // 2]


def pointpart(n, g, fp): q = np.zeros(n, int); q[g.ravel()] = np.repeat(fp, g.shape[1]); return q


def hood(col, mesh, strands, q):
    if not os.path.exists(f"{D}/hoodie_take.npz"): print("no hoodie yet"); return
    X = Track("take"); m = X.m; T = m["f"]; c = m["c"].reshape(-1, 6); uv = c[:, :2]; pan = c[:, 5]; nm = list(m["names"]); front = pan == nm.index("F"); stain = np.exp(-(((uv[:, 0] - .055) / .012) ** 2 + ((uv[:, 1] - .30) / .016) ** 2) ** 2) * front; slv = np.isin(pan, [nm.index("SR"), nm.index("SL")]); worn = np.clip(slv * np.exp(-((uv[:, 1] - .16) / .09) ** 2) * .8 + (c[:, 3] < .012) * .5, 0, 1); jm = mats.jersey()
    o = mesh("W_hoodie", X(move.NOW[0]), T, [jm], col=col, uv=uv, corner=dict(seam=np.minimum(c[:, 2], c[:, 3] + .012 * (c[:, 4] < .5) - .010 * (c[:, 4] < .5)), rib=c[:, 4], stain=stain, worn=worn)); move.pts(o, X)
    mem = {}
    def N(t):
        k = round(t * 1e6)
        if k not in mem:
            if len(mem) > 5: mem.pop(next(iter(mem)))
            mem[k] = normals(X(t), T)
        return mem[k]
    # the raised side of brushed cotton: short loose fibres that ride on their triangle (thicker and fewer than in the stills: 1 picture point is about 1 mm)
    nf = int(os.environ.get("WOMAN_FUZZ", "60000")); rn = np.random.default_rng(8); q = X(9.45)[T]; ar = np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), axis=1); fi = rn.choice(len(T), nf, p=ar / ar.sum()); b = rn.random((nf, 2)); w = b.sum(1) > 1; b[w] = 1 - b[w]; b = np.c_[1 - b.sum(1), b][..., None].astype(np.float32); g = T[fi]
    fl = (rn.gamma(2.8, .00055, nf) + .0007)[:, None]; u = np.linspace(0, 1, 5)[None]; el, az, bn = rn.uniform(.25, 1.15, nf)[:, None], rn.uniform(0, 6.283, nf)[:, None], rn.normal(0, 1.3, nf)[:, None]; hn = fl * np.sin(el) * u * (1 - .45 * u) * 1.15 - .0001; ha = fl * np.cos(el) * np.sin(1.2 * u); hb = fl * bn * u ** 2 * .5; k1, k2, k0 = (np.cos(az) * ha - np.sin(az) * hb)[..., None].astype(np.float32), (np.sin(az) * ha + np.cos(az) * hb)[..., None].astype(np.float32), hn[..., None].astype(np.float32)
    def ff(t):
        x = X(t)[g]; nn = (N(t)[g] * b).sum(1); nn /= np.linalg.norm(nn, axis=1)[:, None] + 1e-20; e = x[:, 1] - x[:, 0]; e -= nn * (e * nn).sum(1)[:, None]; e /= np.linalg.norm(e, axis=1)[:, None] + 1e-20; return ((x * b).sum(1)[:, None] + nn[:, None] * k0 + e[:, None] * k1 + np.cross(nn, e)[:, None] * k2).reshape(-1, 3).astype(np.float32)
    if nf > 1: o = strands("W_fuzz", ff(move.NOW[0]).reshape(nf, 5, 3), .000030, .000012, mats.fuzz(), col); move.pts(o, ff)
    pj = m["pj"]; c = m["pc"].reshape(-1, 6); fp = lambda t: X(t)[pj] + N(t)[pj] * .0036; o = mesh("W_pocket", fp(move.NOW[0]), m["pf"], [jm], col=col, uv=c[:, :2] + .5, corner=dict(seam=c[:, 2], rib=c[:, 4] * 0, stain=c[:, 4] * 0, worn=np.exp(-(c[:, 2] / .008) ** 2) * .6)); move.pts(o, fp)
    cj, cw = m["cj"], m["cw"][..., None]; off = np.tile(.0045 + .003 * np.sin(np.linspace(0, 1, 34) * 7) ** 2, 2)[:, None]
    def fc(t):
        L = ((X(t)[cj] + N(t)[cj] * off[:, None]) * cw).sum(1).reshape(2, 34, 3)
        for _ in range(6): L[:, 1:-1] = .25 * L[:, :-2] + .5 * L[:, 1:-1] + .25 * L[:, 2:]
        return L.reshape(-1, 3).astype(np.float32)
    o = strands("W_cord", fc(move.NOW[0]).reshape(2, 34, 3), .0021, .0021, mats.plain("W_cord", (.40, .39, .37), .9, bump=.0002), col); move.pts(o, fc)
