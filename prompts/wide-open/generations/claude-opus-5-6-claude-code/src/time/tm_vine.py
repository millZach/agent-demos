"""39.8 to 42.0: every life there has ever been, twisted together into one flowering vine that climbs through the stars.
A dozen strands of overlapping bodies sweep in from all sides, wind round one another and climb. Lives branch off and end in blossoms. Golden light rises inside."""
import math
import numpy as np
import bpy
import look, tm_path, clock
from tm_nodes import *
from tm_ribbon import points
import tm_beasts, tm_us

Z0, Z1 = -34.0, 400.0                   # along the stem, metres (up to 60 that is also the height)
TURN = 2 * math.pi / 84                 # radians a metre
R0 = 7.4


def _table():
    """The stem's own line: straight up at first, then a long lazy curve over into the river of stars. s, points, two directions across."""
    s = np.arange(-60, 430, .5); th = np.radians(4 * np.sin(s * .05) + np.interp(s, [40, 85, 170, 290, 430], [0, 18, 64, 70, 40])); ph = np.radians(np.interp(s, [0, 80, 170, 300, 430], [70, 66, 40, 4, -40])); k = np.exp(-.5 * (np.arange(-60, 61) / 22) ** 2); k /= k.sum(); th, ph = [np.convolve(np.pad(x, 60, mode="edge"), k, "valid") for x in (th, ph)]
    D = np.stack([np.sin(th) * np.sin(ph), np.sin(th) * np.cos(ph), np.cos(th)], 1); P = np.cumsum(D, 0) * .5; P += np.array([tm_path.AXIS[0], tm_path.AXIS[1], 0.0]) - P[120]; U = np.zeros_like(D); u = np.array([1.0, 0, 0])
    for i, d in enumerate(D): u = u - d * (u @ d); u /= np.linalg.norm(u); U[i] = u
    return s, P, U, np.cross(D, U)


_T = _table()


def on(tab, s): return np.stack([np.interp(s, _T[0], tab[:, j]) for j in range(3)], 1)


def axis(s): return on(_T[1], np.atleast_1d(np.asarray(s, float)))


def nearest(P):
    """The point of the stem's line next to each point."""
    A = _T[1][::2]; return A[np.concatenate([np.argmin(((q[:, None] - A[None]) ** 2).sum(2), 1) for q in np.array_split(P, max(1, len(P) // 400))])]


# kind, angle at the bottom, scale of the bodies, step between them, half width of the woody core
KINDS = dict(people=(3.1, 5.4, .85), tendril=(2.6, 1.5, .75), macaw=(3.1, 4.4, .70), whale=(.62, 7.5, .85))        # far enough apart that each is one of its own
STRANDS = [(k, a, *KINDS[k]) for k, a in (("people", 262), ("tendril", 292), ("macaw", 322), ("people", 352), ("people", 22), ("macaw", 52), ("tendril", 82), ("people", 112), ("tendril", 142), ("macaw", 172), ("people", 202), ("tendril", 232))]


def strand(a0, n=4200, seed=0):
    """Centre line of a strand, from far out below up the stem, and the place along the stem of each point."""
    z = np.linspace(Z0, Z1, n); lo = np.clip((26 - z) / 60, 0, 1.2); rad = R0 * (1 - .25 * np.clip(z / Z1, 0, 1)) + 74 * lo ** 2.1 + .8 * np.sin(z * .11 + seed * 2.1); a = np.radians(a0) + TURN * np.maximum(z, -40) + 1.5 * lo ** 1.6 + .10 * np.sin(z * .07 + seed)
    return axis(z) + on(_T[2], z) * (rad * np.cos(a))[:, None] + on(_T[3], z) * (rad * np.sin(a))[:, None], z


def resample(P, step, s0=0.0, h=None):
    c = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); s = np.arange(s0, c[-1], step); return np.stack([np.interp(s, c, P[:, j]) for j in range(3)], 1), s if h is None else np.interp(s, c, h)


def dirs(P, centre):
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; O = P - centre; O -= T * (O * T).sum(1)[:, None]; O /= np.linalg.norm(O, axis=1)[:, None] + 1e-9; return T, O


def rope(P, R, name, mat, m=18, h=None, twist=5, early=0.0):
    """The living wood under the bodies: a thick ridged stem."""
    n = len(P); T, O = dirs(P, nearest(P)); B = np.cross(T, O); a = np.linspace(0, 2 * math.pi, m, endpoint=False); s = np.arange(n); rr = R[:, None] * (1 + .07 * np.sin(a * 5 + s[:, None] * .16) + .03 * np.sin(a * 9 - s[:, None] * .10)); v = (P[:, None] + (np.cos(a) * rr)[..., None] * O[:, None] + (np.sin(a) * rr)[..., None] * B[:, None]).reshape(-1, 3)
    return obj(name, mesh(name, v, grid_faces(n, m, close_v=True), mat, {"h": np.repeat(P[:, 2] if h is None else h, m), "hg": np.repeat((P[:, 2] if h is None else h) - early, m), "c": np.repeat(P, m, 0), "ridge": (np.cos(a * 5 + s[:, None] * .16)).ravel()}))


GROW = [(37.80, -60), (38.05, -34), (38.45, -14), (38.95, 6), (39.45, 28), (39.95, 54), (40.45, 88), (41.0, 135), (41.6, 215), (42.6, 380)]          # t, how far the vine has grown along its line: we see it coming behind the row from 38.5 s on
LIGHT = [(38.6, -60), (39.2, -26), (39.8, 4), (40.4, 20), (41.0, 32), (41.45, 40), (42.0, 60), (42.7, 95)]  # t, how far the light has risen


OPEN0 = 92 * clock.BEAT                 # 40.29 s: from this beat on, five beats long, the buds round us open


def wood(name="time_wood"):
    def b(g):
        co = g.out(g.node("ShaderNodeTexCoord"), "Object"); h, rd = g.attr("h"), g.attr("ridge"); li = g.attr("light", "OBJECT"); n = g.noise(g.vec("MULTIPLY", co, (1, 1, .35)), 2.2, 5, .65, .5); f = g.noise(g.vec("MULTIPLY", co, (1, 1, .25)), 11, 3, .7)
        c = g.ramp(n * .7 + f * .4 - .05, [(0, (.13, .085, .025)), (.4, (.22, .165, .045)), (.7, (.33, .27, .080)), (1, (.46, .40, .14))]); c = g.mix(g.step(.42, .66, g.noise(co, .7, 5)) * .7, c, (.13, .27, .035)); c = g.mix(g.attr("young") * .92, c, (.22, .44, .05)); groove = g.step(-.2, -.95, rd)
        d = h - li; w = g.math("EXPONENT", d * d * -.010) * 1.6 + g.step(2.0, -8.0, d) * .42; s = principled(g, Base_Color=c, Roughness=.55, Specular_IOR_Level=.4, Sheen_Weight=.15, Normal=g.bump(n + f * .4, .35, .10)); s = add(g, s, emit(g, g.mix(groove, (1.0, .34, .07), (1.0, .62, .20)), w * (groove * 3.2 + g.step(.55, .7, f) * .8 + .16) + .035))
        return s
    return material(name, b)


WAY = np.concatenate([np.array([tm_path.path(t, old=True)["pos"] for t in np.arange(38.6, 42.1, .05)])] + [np.array(tm_path.BUD) + np.linspace(0, 1, 12)[:, None] * (np.array(tm_path.path(t, old=True)["pos"]) - tm_path.BUD) for t in (40.2, 40.7, 41.2)] + [np.array([tm_path.row(u) for u in np.linspace(0, 1, 14)])])           # nothing of the vine grows here


LOOKERS = np.array(tm_path.path(41.0, old=True)["pos"])           # the people on the vine turn their faces here


def build(q="final"):
    store = col("time_lives", hidden=True); A = tm_beasts.animals(store); 
    A["people"] = dancers(store); A["tendril"] = [tendril(i, store) for i in range(3)]; crowd = len(A["people"]); pm = None
    import tm_tree; lm, fm = tm_tree.leafmat("time_vineleaf"), tm_beasts.wingflower_mat(); leaves = []
    for i in range(2): v, f, c, al, ac = tm_tree.sprig("leaf", 30 + i); leaves.append(obj(f"time_fl{i}", mesh(f"time_fl{i}", v, f, lm, {"tone": c, "al": al, "ac": ac}), store))
    flowers = [obj(f"time_wf{i}", tm_beasts.wingflower(fm, i), store) for i in range(3)]
    r = np.random.default_rng(11); wm = wood(); cloud = {k: [] for k in ("people", "tendril", "macaw", "whale", "leaf", "flower")}; ropes = []; lines = []
    def life(kind, P, sc, core, h, fan=1.0, seed=0, flip=1, out=None):
        """Bodies along a line P. h: the height that decides when they come and when the light reaches them."""
        T, O = dirs(P, nearest(P)); O = O if out is None else out; n = len(P); k = np.arange(n); B = np.cross(T, O)
        if kind == "tendril":
            m = 2 * n; i2 = np.repeat(k, 2); a = r.uniform(-1.7, 1.7, m); dr = O[i2] * np.cos(a)[:, None] + B[i2] * np.sin(a)[:, None]; cloud[kind].append(dict(p=P[i2] + dr * core * .9, t=dr * r.uniform(.5, 1.0, m)[:, None] + T[i2] * r.uniform(.3, 1.1, m)[:, None], o=T[i2] + B[i2] * r.uniform(-1, 1, m)[:, None], sc=sc * r.uniform(.5, 1.35, m), idx=r.integers(0, 3, m), h=h[i2], rnd=r.random(m))); return
        if kind == "people":
            if not crowd: return
            # they leap up beside the vine, arms wide, the face to where we fly (leaping straight at us they were only heads and hands)
            a = r.uniform(-1.5, 1.5, n); dr = O * np.cos(a)[:, None] + B * np.sin(a)[:, None]; tall = sc * r.uniform(.86, 1.12, n); dd = dr * r.uniform(.10, .45, n)[:, None] + T * r.uniform(.1, .45, n)[:, None] + [0, -.10, .75]; dd /= np.linalg.norm(dd, axis=1)[:, None]; pos = P + dr * (core + 1.5) + dd * (tall * .62)[:, None]; see = LOOKERS - pos; see /= np.linalg.norm(see, axis=1)[:, None]; see = see + np.cross(dd, see) * r.uniform(-.8, .8, n)[:, None]
            cloud[kind].append(dict(p=pos, t=dd, o=see - dd * (see * dd).sum(1)[:, None], sc=tall, idx=(np.arange(n) * 8 + seed * 5) % crowd, h=h, rnd=r.random(n))); return
        else: idx = k % 12; rows = 2; rnd = np.full(n, (seed * .618) % 1) + r.uniform(0, .04, n)
        for w in range(rows):
            q = (w - (rows - 1) / 2) * 1.25 + .16 * np.sin(k * .19 + w * 2); dr = O * np.cos(q)[:, None] + B * np.sin(q)[:, None]; pos = P + dr * (core * .8 + sc * .42); cloud[kind].append(dict(p=pos, t=T * flip, o=dr, sc=np.full(n, sc) * r.uniform(.92, 1.08, n), idx=(idx + w * 3) % 12, h=h, rnd=(rnd + w * .23) % 1))
    for i, (kind, a0, sc, step, core) in enumerate(STRANDS):
        L, hz = strand(a0, seed=i); P, h = resample(L, step, h=hz); life(kind, P, sc, core, h, seed=i); Q, h = resample(L, 1.2, h=hz); ropes.append(rope(Q, core * np.interp(h, [Z0, 0, 200, 400], [.75, 1.1, 1.0, .6]), f"time_rope{i}", wm, h=h, early=(i * 5 % 12) * .8)); lines.append((L, hz))
        # leaves and blossoms on the strand
        for kindq, every, lo, size in (("leaf", 2.3, Z0 - 1, 3.0), ("flower", 3.1, Z0 - 1, 2.5)):
            Q, h = resample(L, every, s0=r.uniform(0, every), h=hz); T, O = dirs(Q, nearest(Q)); B = np.cross(T, O); m = len(Q); a = r.uniform(-1.7, 1.7, m); dr = O * np.cos(a)[:, None] + B * np.sin(a)[:, None]; keep = h > lo; big = np.interp(h, [-12, 20, 90, 400], [.6, 1, 1.1, 1.3]) * r.uniform(.6, 1.35, m)
            cloud[kindq].append({k: v[keep] for k, v in dict(p=Q + dr * core * 1.25, t=(dr * 1.0 + T * r.uniform(-.1, .9, m)[:, None] + B * r.uniform(-.6, .6, m)[:, None]) if kindq == "leaf" else T + B * r.uniform(-.5, .5, m)[:, None], o=(T + dr * .5) if kindq == "leaf" else dr + T * .35, sc=size * big, idx=r.integers(0, 2 if kindq == "leaf" else 3, m), h=h, rnd=r.random(m)).items()})
    # lives that branch off, curl outwards and end in a blossom
    for j in range(64):
        i = r.integers(0, 12); z = 2 + 330 * ((j + r.random()) / 64) ** 1.25; L, hz = lines[i]; k0 = int(np.interp(z, hz, np.arange(len(L)))); T, O = dirs(L[k0 - 2:k0 + 3], nearest(L[k0 - 2:k0 + 3])); t0, o0 = T[2], O[2]; b0 = np.cross(t0, o0) * r.choice([-1, 1]); ln = r.uniform(14, 30); s = np.linspace(0, 1, 60)
        if tm_path.BUD[2] - 18 < z < tm_path.BUD[2] + 8 and (L[k0] - tm_path.BUD) @ (nearest(L[k0:k0 + 1])[0] - tm_path.BUD) < 260: continue        # keep the way to the bud free
        curl = r.uniform(1.6, 3.4); an = curl * s ** 1.5; f = t0 * .75 + o0 * .65; f /= np.linalg.norm(f); dv = f[None] * np.cos(an)[:, None] + (o0 * .75 + b0 * .75 - t0 * .1)[None] * np.sin(an)[:, None]; P = L[k0] + np.cumsum(dv, 0) * ln / 60 * (1 - .35 * s)[:, None]; kind = ("people", "macaw", "tendril", "people", "tendril", "people")[j % 6]
        if np.min(np.linalg.norm(P[:, None] - WAY[None], axis=2)) < 9.0: continue        # nothing grows between us and the bud
        R, _ = resample(P, 4.6 if kind == "people" else 2.9); life(kind, R, dict(people=2.5, macaw=2.3, tendril=2.0)[kind], .42, z + np.linspace(0, 16, len(R)), seed=20 + j); R, _ = resample(P, .6); hh = z + 3.5 + np.linspace(0, 16, len(R)); ropes.append(rope(R, np.linspace(.55, .16, len(R)), f"time_branch{j}", wm, m=9, h=hh)); e = P[-1]; te = dv[-1]
        cloud["flower"].append(dict(p=e[None], t=np.cross(te, [.3, .2, .9])[None], o=te[None], sc=np.array([r.uniform(2.8, 4.6)]), idx=np.array([j % 3]), h=np.array([z + 15]), rnd=r.random(1)))
        m = 11; ii = np.linspace(8, 58, m).astype(int); cloud["leaf"].append(dict(p=P[ii], t=dv[ii] * .5 + r.normal(0, .6, (m, 3)) + o0 * .4, o=np.tile([0, 0, 1.], (m, 1)) + r.normal(0, .3, (m, 3)), sc=r.uniform(1.8, 3.2, m), idx=r.integers(0, 2, m), h=z + np.linspace(1, 11, m), rnd=r.random(m)))
    fam = family(cloud, ropes, wm, lines[0][0]); H = dict(ropes=ropes, clouds=[], tot={})
    for kind, L in cloud.items():
        if not L: continue
        c = {k: np.concatenate([x[k] for x in L]) for k in L[0]}; src = dict(leaf=leaves, flower=flowers).get(kind) or A[kind]; t = c["t"] / np.linalg.norm(c["t"], axis=1)[:, None]; o = c["o"] / np.linalg.norm(c["o"], axis=1)[:, None]
        ob = points(f"time_{kind}_cloud", c["p"], dict(d=t, o=o, sc=c["sc"], idx=c["idx"].astype(float), h=c["h"], rnd=c["rnd"])); scatter(ob, src, kind); ob["light"] = ob["up"] = 0.0; H["clouds"].append(ob); H["tot"][kind] = len(t)
    grow = None
    for x in ropes:
        x["light"] = 0.0
        if grow is None: grow = modifier(x, "time_grow", growing).node_group
        else: x.modifiers.new("grow", "NODES").node_group = grow
    core = tm_core(grow); H["core"] = core; print("vine:", H["tot"], flush=True); return H


def family(cloud, ropes, wm, G):
    """A shoot of the great vine comes to meet the end of our row: our life has grown out of it."""
    e9, yaw = tm_us.place(1.0); u0 = np.array(e9); a = math.radians(yaw); fw, le = np.array([math.sin(a), math.cos(a), 0]), np.array([-math.cos(a), math.sin(a), 0])
    def bow(K, n=400):
        K = np.array(K, float); t = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(K, axis=0), axis=1) ** .7)]); t /= t[-1]; s = np.linspace(0, 1, n); out = []
        for j in range(3):
            m = np.gradient(K[:, j], t); i = np.clip(np.searchsorted(t, s, side="right") - 1, 0, len(t) - 2); h = t[i + 1] - t[i]; q = (s - t[i]) / h; out.append((2 * q**3 - 3 * q**2 + 1) * K[i, j] + (q**3 - 2 * q**2 + q) * h * m[i] + (3 * q**2 - 2 * q**3) * K[i + 1, j] + (q**3 - q**2) * h * m[i + 1])
        o = np.stack(out, 1); w = np.exp(-.5 * (np.arange(-60, 61) / 20) ** 2); w /= w.sum(); return np.stack([np.convolve(np.pad(o[:, j], 60, mode="reflect", reflect_type="odd"), w, "valid") for j in range(3)], 1)          # rounded: a shoot has no corners
    k = int(np.argmin(np.linalg.norm(G - (u0 + fw * 16 + le * 10 + [0, 0, -12]), axis=1))); g0 = G[k]
    M = bow([g0 + [0, 0, .5], g0 * .5 + (u0 + fw * 9 + le * 4 + [0, 0, -4]) * .5, u0 + fw * 4.5 + le * 1.5 + [0, 0, -1.6], u0 + fw * .6 + [0, 0, -.30], u0 - fw * 3.0 + le * 1.6 + [0, 0, -1.5], u0 - fw * 5.5 + le * 4.5 + [0, 0, .2]]); R, s = resample(M, .5); n = len(R); h = np.linspace(-8, 14, n); ropes.append(rope(R, np.interp(np.arange(n), [0, n * .5, n - 1], [.55, .30, .10]), "time_branch_us", wm, m=12, h=h)); T, O = dirs(R, nearest(R)); B = np.cross(T, O); r = np.random.default_rng(5)
    for kind, every, size in (("leaf", 1, 1.35), ("flower", 2, 1.15)):
        i = np.arange(3, n, every); m = len(i); a = r.uniform(0, 6.28, m); dr = O[i] * np.cos(a)[:, None] + B[i] * np.sin(a)[:, None]; cloud[kind].append(dict(p=R[i] + dr * .2, t=dr + T[i] * r.uniform(0, .8, m)[:, None], o=(T[i] + dr * .5) if kind == "leaf" else dr, sc=size * r.uniform(.6, 1.3, m), idx=r.integers(0, 2, m), h=h[i], rnd=r.random(m)))
    return M


def dancers(store):
    """The clothed people of folk/, small copies made by bake_folk.py: a list of [body and clothes, hair]. Without the files the vine has no people (never anybody undressed)."""
    import glob, os
    out = {}
    for f in sorted(glob.glob(f"{look.HERE}/assets/time/folk_*.blend")):
        with bpy.data.libraries.load(f, link=False) as (a, b): b.objects = list(a.objects)
        for o in b.objects: store.objects.link(o); out.setdefault(o.name.split("_hair")[0], []).append(o)
    names = sorted(out); names = names[::3] + names[1::3] + names[2::3]; return [sorted(out[k], key=lambda o: o.type != "MESH") for k in names]


def tendril(seed, store):
    """A golden tendril, 1 unit long: it reaches out along +y and rolls up at the end."""
    r = np.random.default_rng(seed); n, m = 90, 8; s = np.linspace(0, 1, n); a = 2 * math.pi * (2.2 + .5 * seed) * np.clip((s - .35) / .65, 0, 1) ** 1.35; R = .20 * (1 - .82 * np.clip((s - .35) / .65, 0, 1)); y = np.minimum(s, .35) * 1.9 + R * np.sin(a); z = .20 - R * np.cos(a) - .20 * (1 - np.clip(s / .35, 0, 1)) ** 2 * 0; x = .10 * np.sin(s * 5 + seed) + .16 * np.clip(s - .35, 0, 1) * (1 if seed % 2 else -1); P = np.stack([x, y, z], 1); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; U = np.cross(T, [1.0, .02, .01]); U /= np.linalg.norm(U, axis=1)[:, None]; W = np.cross(T, U); b = np.linspace(0, 2 * math.pi, m, endpoint=False); q = (.026 * (1 - .75 * s) + .003)[:, None]
    v = (P[:, None] + (np.cos(b) * q)[..., None] * U[:, None] + (np.sin(b) * q)[..., None] * W[:, None]).reshape(-1, 3)
    def gold(g): w = g.attr("wave", "INSTANCER"); al = g.attr("al"); c = g.mix(al, (.62, .36, .09), (.62, .66, .12)); s_ = principled(g, Base_Color=c, Roughness=.38, Specular_IOR_Level=.6, Coat_Weight=.3); return add(g, mixs(g, .25, s_, transl(g, (.9, .7, .2))), emit(g, (1.0, .60, .20), w * 2.2 + .03))
    return obj(f"time_tendril{seed}", mesh(f"time_tendril{seed}", v, grid_faces(n, m, close_v=True), bpy.data.materials.get("time_tendril") or material("time_tendril", gold), {"al": np.repeat(s, m)}), store)


def scatter(ob, src, kind):
    store = [s for s in src]
    def b(g, geo):
        t = g.time(); h, rn, sc, idx = g.named("h"), g.named("rnd"), g.named("sc"), g.named("idx"); js = g.t.nodes.new("GeometryNodeJoinGeometry"); gr = g.t.nodes.new("ShaderNodeFloatCurve"); up = piece(g, t, GROW); li = piece(g, t, LIGHT); soft = {"leaf": 8.0, "flower": 6.0}.get(kind, 9.0)
        late = {"leaf": .6, "flower": -3.4, "tendril": 1.0, "people": 9.0, "macaw": 9.0, "whale": 9.0}.get(kind, 0.0); behind = up - h - late - rn * (4.0 if kind not in ("leaf", "flower") else 1.5); cup = 1.0
        # when the tip of the vine passed here, and how long this one takes to unfold: everything grows for half a second and longer, nothing pops
        age = t - piece(g, h + late + rn * 2.0, [(x, a) for a, x in GROW]); q0 = 1.0 - g.clamp(age / {"leaf": .55, "flower": .75, "tendril": .7}.get(kind, .65)); e = (1.0 - q0 * q0 * g.math("SQRT", q0)) if kind in ("leaf", "flower") else g.step(1.0, 0.0, q0, kind="SMOOTHERSTEP"); o = g.named("o", "FLOAT_VECTOR"); d = g.named("d", "FLOAT_VECTOR"); pos = g.out(g.node("GeometryNodeInputPosition")); away = (1.0 - e) * (0.0 if kind in ("leaf", "flower", "tendril") else 5.0); geo = g.out(g.node("GeometryNodeSetPosition", Geometry=geo, Offset=g.vec("ADD", g.vec("SCALE", o, scale=away), g.vec("SCALE", d, scale=(g.abs(g.sin(t * (math.pi / 2 / clock.BEAT) + rn * 3.14)) - .5) * sc * .34 if kind == "people" else g.sin(t * 3.0 + h * .5) * (.0 if kind in ("leaf", "flower") else .05)))))
        rot = g.rotate(g.turn(d, o), g.euler(g.sin(t * 4.0 + rn * 40.0) * (.10 if kind == "leaf" else .03), 0.0, (1.0 - e) * 1.6)); s = sc * g.max(e, .0005)
        if kind == "flower":        # closed buds near the great bud's height, which open on the beats while we fly past; elsewhere they open as the end of the vine passes, big at first
            near = g.step(14.0, 20.0, h) * g.step(96.0, 80.0, h); r2 = g.frac(rn * 57.31); beat = g.math("FLOOR", r2 * 5.0); at0 = OPEN0 + beat * clock.BEAT + g.frac(rn * 911.7) * .05; o1 = g.step(0.0, .80, t - at0 + .15, kind="SMOOTHERSTEP"); swell = g.math("EXPONENT", (t - at0 - .45) * (t - at0 - .45) * -14.0) * .12; op = near * o1 + (1.0 - near) * g.step(.2, 1.2, age, kind="SMOOTHERSTEP"); cup = .26 + .74 * op; s = s * (.62 + .38 * op + near * swell) * (1.0 + .35 * g.math("EXPONENT", (behind - 4.0) * (behind - 4.0) * -.012))
        alive = g.math("GREATER_THAN", e, .002)
        for j, a in ((j, a) for j, q in enumerate(store) for a in (q if isinstance(q, list) else [q])):
            n = g.node("GeometryNodeInstanceOnPoints", Points=geo, Rotation=rot, Scale=g.xyz(s * cup, s * cup, s * (1.30 - cup * .30) if kind == "flower" else s)); g.put(n.inputs["Selection"], g.math("COMPARE", idx, float(j), .1) * alive); oi = g.node("GeometryNodeObjectInfo", Object=a); oi.inputs["As Instance"].default_value = True; g.put(n.inputs["Instance"], g.out(oi, "Geometry")); g.t.links.new(n.outputs[0], js.inputs[0])
        q = h - li; w = g.math("EXPONENT", q * q * -.008) * .16 + g.step(4.0, -12.0, q) * .035 + .012; out = g.store(S(g, js.outputs[0]), "wave", w); return g.store(out, "u", rn)
    modifier(ob, ob.name, b)


def piece(g, t, keys):
    """A smooth curve through a few (time, value) keys, as nodes."""
    v = g.math("ADD", keys[0][1], 0.0)
    for (a, x), (b, y) in zip(keys, keys[1:]): v = v + g.step(a, b, t, 0.0, float(y - x), "LINEAR")
    return v


def growing(g, geo):
    """Only what has grown so far is there; the last metres run to a point."""
    t = g.time(); over = piece(g, t, GROW) - g.named("hg"); e = g.math("POWER", g.clamp(over / 30.0), .62); c = g.named("c", "FLOAT_VECTOR"); p = g.out(g.node("GeometryNodeInputPosition")); q = g.vec("ADD", c, g.vec("SCALE", g.vec("SUBTRACT", p, c), scale=e)); geo = g.out(g.node("GeometryNodeSetPosition", Geometry=geo, Position=q)); geo = g.store(geo, "young", g.step(26.0, 2.0, over), domain="POINT"); n = g.node("GeometryNodeDeleteGeometry"); g.put(n.inputs["Geometry"], geo); g.put(n.inputs["Selection"], g.math("LESS_THAN", over, 0.0)); return g.out(n)


def tm_core(grow):
    """The light inside: a soft golden column behind the strands. It shows through every gap."""
    z = np.linspace(-4.0, Z1, 380); A = axis(z); UU, VV = on(_T[2], z), on(_T[3], z); a = np.linspace(0, 2 * math.pi, 24, endpoint=False); R = 5.7 * (1 - .25 * np.clip(z / Z1, 0, 1)) * np.sqrt(np.clip((z + 4) / 22, .0004, 1)); v = (A[:, None] + np.outer(R, np.cos(a))[..., None] * UU[:, None] + np.outer(R, np.sin(a))[..., None] * VV[:, None]).reshape(-1, 3)
    def b(g):
        h = g.attr("h"); li = g.attr("light", "OBJECT"); co = g.out(g.node("ShaderNodeTexCoord"), "Object"); n = g.noise(g.vec("MULTIPLY", co, (1, 1, .25)), .35, 5); d = h - li; w = g.math("EXPONENT", d * d * -.006) * 2.4 + g.step(4.0, -10.0, d) * .95 + .28; return emit(g, g.mix(g.step(.3, .7, n), (1.0, .26, .03), (1.0, .56, .15)), w * g.step(.2, .75, n, .3, 1.5))
    o = obj("time_core", mesh("time_core", v, grid_faces(380, 24, close_v=True), material("time_core", b), {"h": np.repeat(z, 24), "hg": np.repeat(z + 26.0, 24), "c": np.repeat(A, 24, 0)})); o["light"] = 0.0; o.modifiers.new("grow", "NODES").node_group = grow; o.visible_shadow = o.visible_diffuse = False; import tm_sky
    o_ = [tm_sky.lamp("POINT", f"time_core_lamp{i}", (0, 0, 0), (0, 0, 1), 0.0, (1, .50, .16), 3.0) for i in range(5)]; H_LAMPS[:] = o_; return o


H_LAMPS = []
DROP = (3, 13, 27, 48, 76)          # how far below the head of the light the five lamps hang


def at(keys, t): return float(np.interp(t, [k[0] for k in keys], [k[1] for k in keys]))


def animate(h, f0, f1):
    F = np.arange(f0 - 1, f1 + 2); up = [at(GROW, f / 60) for f in F]; li = [at(LIGHT, f / 60) for f in F]
    for o in h["ropes"] + [h["core"]]: look.keys(o, '["light"]', f0 - 1, li)
    for o, d in zip(H_LAMPS, DROP): L = np.array(li) - d; look.keys(o, "location", f0 - 1, axis(L)); look.keys(o.data, "energy", f0 - 1, np.where(L > -14, 9000 * math.exp(-d / 60), 0) * np.clip((np.array(up) - L) / 10, 0, 1))
