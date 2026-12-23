"""The reachers for a Blender scene. Everything is a pure function of the animal's own time te. Plain numpy, no numba, no scipy.

    import sys; sys.path.insert(0, "<project>"); from giant import api as G
    hero = G.load("hero")                              # one of G.cast.GIANTS: hero under left bank calf over1 over2 west; its place in the world is in its movement
    G.pose(hero, te)                                   # te: one number (all of it at one moment), or what moments() gives
    dark = G.load("hero", light=True)                  # 8,000 points, only meant to throw the shadow
    G.pose(dark, G.moments(dark, t, eye, "shadow"))    # every part at the moment its shadow left it; "seen": the animal we look at; "mirror": its image in the water

  or all of them at once, for film time t (c: anything with lists .seen and .late, as in take/film.py):
    herd = G.Giants(c); moments.link(seen=c.seen, late=c.late); herd.set(t)

hero.objects() lists its Blender objects.
Made of: giant/cache/body_*.npz (shape, weights: body.py), bind_*.npz (bind.py), hide_*.npz (skin: designc/hide.py), designb/moves/*.npz (movement: designb/moves.py)."""
import math, os, pathlib, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent
for p in (ROOT, ROOT / "src", ROOT / "take"):
    if str(p) not in sys.path: sys.path.append(str(p))
from giant import cast_new as cast
ground = cast.ground; CACHE, MOVES = HERE / "cache", ROOT / "designb" / "moves"; C = 4.0
def movement(name):
    """The movement of design B, or the calmer one that giant/calm.py made of it, if there is one. SL_OLD=1 in front of a command: always design B's."""
    f = CACHE / os.environ.get("SL_CALM", "calm") / f"{name}.npz"; return f if f.exists() and not os.environ.get("SL_OLD") else MOVES / f"{name}.npz"
LEVEL = dict(hero=("near", "hero"), under=("near", "under"), left=("mid", "a"), bank=("mid", "b"), calf=("mid", "c"), over1=("far", None), over2=("far", None), west=("far", None))          # body and look; the last three are 90 to 130 m away
_pool = None; _kept = {}
def _split(f, n, part=38000):
    """f(slice) for all pieces of n points, a few at a time."""
    global _pool
    q = [slice(i, min(i + part, n)) for i in range(0, n, part)]
    if len(q) < 2: return [f(s) for s in q]
    _pool = _pool or ThreadPoolExecutor(8); return list(_pool.map(f, q))
def _read(f):
    if not f.exists(): raise FileNotFoundError(f"{f.relative_to(ROOT)} is not there yet")
    with np.load(f, allow_pickle=True) as z: return {k: z[k] for k in z.files}
def _file(f):
    if f not in _kept: _kept[f] = _read(f)
    return _kept[f]
def normals(V, F): n = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]]); o = np.stack([np.bincount(F.ravel(), np.repeat(n[:, c], 4), len(V)) for c in range(3)], 1); return o / np.maximum(np.linalg.norm(o, axis=1, keepdims=True), 1e-12)
class Moves:
    """The baked movement: bone matrices from the standing pose to the world, 30 a second, and the numbers for what is not bone."""
    def __init__(s, name, bones, loop=False):
        z = _file(movement(name)); own = [str(b) for b in z["bones"]]; s.t0, s.fps = float(z["te"][0]), float((len(z["te"]) - 1) / (z["te"][-1] - z["te"][0])); M = z["M"][:, [own.index(str(b)) for b in bones]].astype(np.float32); names = [str(b) for b in bones]
        for q in "LR": M[:, names.index("lid" + q)] = M[:, names.index("head")]                 # lids never move
        s.place, s.size = z["place"], float(z["size"]); g = cast.GIANTS.get(name, {})
        if "at" in g and np.abs(np.subtract(g["at"], s.place[0, [0, 1, 3]])).max() > .02:                 # its place was changed after the movement was made: carried over there as it is, until designb/moves.py bake has run again
            x, y, h = g["at"]; x0, y0, z0, h0 = (float(v) for v in s.place[0]); a = math.radians(h - h0); c, n = math.cos(a), math.sin(a); R = np.array([[c, n, 0], [-n, c, 0], [0, 0, 1]]); print(f"giant {name}: movement was made for ({x0:.2f}, {y0:.2f}, {h0:.0f}), carried over to {g['at']}", flush=True)
            M = np.einsum("ij,tbjk->tbik", R, M.astype(float)); M[..., 3] += np.array([x, y, float(ground(x, y)) - cast.PRESS * s.size]) - R @ np.array([x0, y0, z0]); M = M.astype(np.float32); q = (s.place[:, :3] - (x0, y0, z0)) @ R.T + (x, y, float(ground(x, y)) - cast.PRESS * s.size); s.place = np.column_stack([q, s.place[:, 3] + h - h0]).astype(np.float32)
        s.M, s.n, s.loop = M.reshape(-1, 12), len(bones), loop; s.T = len(M); s.D = {str(k): z["drive"][:, i].astype(np.float32) for i, k in enumerate(z["drive_names"])}
        if int(os.environ.get("SL_FPS", 30)) > 30: s.finer()
    def finer(s):
        """For the film at 60 pictures a second: straight lines between rows 1/30 s apart would show as a tremble of up to one picture point, so one more row goes between every two, on a smooth curve through four."""
        def more(A): A = np.asarray(A, np.float32); B = np.concatenate([2 * A[:1] - A[1:2], A, 2 * A[-1:] - A[-2:-1]]); o = np.empty((2 * len(A) - 1, *A.shape[1:]), np.float32); o[::2], o[1::2] = A, (9 * (B[1:-2] + B[2:-1]) - B[:-3] - B[3:]) / 16; return o
        h = s.place = np.array(s.place); h[:, 3] = np.unwrap(h[:, 3].astype(float), period=360)          # the heading of `under` goes from -180 to 180: half way between them it would look backwards for one picture
        s.M = more(s.M.reshape(s.T, -1)).reshape(-1, 12); s.D = {k: more(v) for k, v in s.D.items()}; s.place = more(s.place); s.T = 2 * s.T - 1; s.fps *= 2
    def when(s, te):
        """Row before te and how far on to the next."""
        x = (np.asarray(te, np.float64) - s.t0) * s.fps; x = np.mod(x, s.T - 1) if s.loop else x; x = np.clip(x, 0, s.T - 1.0001); i = x.astype(np.int64); return i, (x - i).astype(np.float32)
    def drive(s, k, i, f): d = s.D.get(k); return np.float32(0) if d is None else d[i] * (1 - f) + d[np.minimum(i + 1, s.T - 1)] * f
    def even(s, strides=1):
        """The movement evened out over whole strides (3.1 s each), so that a walking body only glides: this is what an animal is timed by."""
        if not hasattr(s, "E"): s.E = {}
        if strides not in s.E:
            M = s.M.reshape(s.T, -1)
            for w in (3.1 * strides, .7): n = int(round(w * s.fps)) | 1; h = n // 2; c = np.cumsum(np.concatenate([np.zeros((1, M.shape[1])), np.repeat(M[:1], h, 0), M, np.repeat(M[-1:], h, 0)]), 0, dtype=np.float64); M = (c[n:] - c[:-n]) / n
            s.E[strides] = M.reshape(-1, 12).astype(np.float32)
        return s.E[strides]
    def skin(s, i, f, V, W, w, M=None):
        """Points V of the standing pose, bones W and weights w, moved. i, f: from when(), one per point."""
        o = np.zeros((len(V), 3), np.float32); x, y, h = V[:, 0], V[:, 1], V[:, 2]; M = s.M if M is None else M
        for k in range(W.shape[1]):
            r = np.flatnonzero(w[:, k] > 0) if k else slice(None); a = i[r] * s.n + W[r, k]
            if k and not len(r): break
            m = M[a]; m += (M[a + s.n] - m) * f[r, None]; m *= w[r, k, None]; v = np.stack([m[:, 4 * c] * x[r] + m[:, 4 * c + 1] * y[r] + m[:, 4 * c + 2] * h[r] + m[:, 4 * c + 3] for c in range(3)], 1)
            if k: o[r] += v
            else: o += v
        return o
class Times:
    """The own times of one animal for one picture. cage: one per point of the cage, or one number. at(P): own time of things that hardly move, from where they are."""
    def __init__(s, cage, t=None, way=None): s.cage, s.t, s.way, s.lips = cage, t, way, None
    def at(s, P): return np.full(len(P), s.cage, float) if s.way is None else s.t - s.way(np.asarray(P, float)) / C
    def spread(s, idx, wt): return np.full(len(idx), s.cage, float) if np.ndim(s.cage) == 0 else (s.cage[idx] * wt).sum(1)
def softer(body, W, w):
    """The skin of wrist and toes takes the bend over a longer stretch (giant/softfeet.py)."""
    q = _file(CACHE / "softfeet.npz"); r = q["rows_" + body]
    if int(q["n_" + body]) != len(W): raise RuntimeError("softfeet.npz belongs to another body: run giant/softfeet.py")
    W, w = W.copy(), w.copy(); W[r], w[r] = q["W_" + body], q["w_" + body]; return W, w
def feet_as_one(te):
    """Heel and toes of a foot that swings at 3 m/s are seen .3 s apart, and that tears it flat. For the eye a foot is one thing: all of it takes the moment of its ankle, up the shank this melts into the true time. Feet that stand look the same as before."""
    q = _file(CACHE / "softfeet.npz"); o = te.copy()
    for low, mid in zip(q["low"], q["mid"]): o = o + low * (float(mid @ te) - te)
    return o
class Giant:
    def __init__(s, name, light=False, body=None, look=None, moves=None, loop=False):
        s.name, s.light = name, light; s.body, s.look = ("far", None) if light else (body, look) if body else LEVEL[name]; z = _file(CACHE / f"body_{s.body}.npz"); b = _file(CACHE / f"bind_{s.body}.npz"); cg = _file(CACHE / "body_far.npz"); s.mv = Moves(moves or name, z["bones"], loop); s.bones = [str(n) for n in z["bones"]]; s.size = s.mv.size; s.z, s.b, s.q = z, b, None
        if int(b["points"]) != len(z["V"]): raise RuntimeError(f"bind_{s.body}.npz belongs to another body: run giant/bind.py")
        if not light:
            s.q = _read(CACHE / f"hide_{s.body}{'' if s.look in (None, s.body) else '_' + s.look}.npz")
            if len(s.q["h"]) != len(z["V"]): raise RuntimeError(f"hide_{s.body}_{s.look}.npz belongs to another body: run designc/hide.py")
        s.F, s.N, s.W = z["F"], z["N"], z["W"].astype(np.int64); s.w = np.where(z["w"] < .004, 0, z["w"]); s.w = (s.w / s.w.sum(1, keepdims=True)).astype(np.float32); s.W, s.w = softer(s.body, s.W, s.w); s.V0 = (z["V"] + (z["N"] * s.q["h"][:, None] if s.q else 0)).astype(np.float32); s.cage = [cg["V"], *softer("far", cg["W"].astype(np.int64), cg["w"])]; s.parts = {}
        s.r_rib, s.r_belly, s.r_gulp, s.r_foot = np.flatnonzero(b["rib"] > .01), np.flatnonzero(b["belly"] > .01), np.flatnonzero(b["front"] > .01), np.flatnonzero((b["foot"] >= 0) & (b["footw"] > .01)); s.ears = {}
        for q, sd in (("L", -1), ("R", 1)):
            E = z[f"ear{q}_V"].astype(float) + (s.q.get(f"ear{q}_d", 0) if s.q else 0); a = math.radians(30); X = np.array([1.0, 0, 0]); o = X * sd * math.cos(a) - b["fh"] * math.sin(a); u = b["uh"] - b["fh"] * .10; u = u / np.linalg.norm(u); r = E - b["ear"] * (sd, 1, 1); s.ears[q] = dict(V=E, W=z[f"ear{q}_W"].astype(np.int64), w=z[f"ear{q}_w"].astype(np.float32), o=o, u=u, an=np.arctan2(r @ u, r @ o), l=np.hypot(r @ o, r @ u))
        s.leaf = None
        if name == "hero":
            from giant.leaf import Leaf, FILE
            if FILE.exists(): z = _file(FILE); s.leaf = Leaf(s.mv, s.bones.index("head"), z["lip"], z["fore"], light, z)
        if s.q: s.eye_W = np.array([s.bones.index("eyeL"), s.bones.index("eyeR")])[s.q["eye_side"].astype(int)][:, None].astype(np.int64)
    # ------------------------------------------------------------ shape
    def soft(s, i, f):
        """The standing skin with what is not bone: breath, a lump that is swallowed, toes that spread under the weight."""
        V = s.V0.copy(); D = lambda k, r: s.mv.drive(k, i[r], f[r]); r = s.r_rib; V[r] += s.N[r] * (.030 * D("breath", r) * s.b["rib"][r])[:, None]; r = s.r_gulp; g = D("gulp_height", r)
        if np.any(g > 1e-4): V[r] += s.N[r] * (g * 1.3 * np.exp(-((s.b["along"][r] - (1 - D("gulp", r))) / .035) ** 2) * s.b["front"][r])[:, None]
        r = s.r_foot; n = s.b["foot"][r]; p = np.zeros(len(r), np.float32)
        for k, q in enumerate(("FL", "FR", "HL", "HR")): m = n == k; p[m] = D("spread" + q, r[m]) - .25
        c = s.b["footc"][n]; d = V[r, :2] - c; k = p * s.b["footw"][r]; V[r, 0] += d[:, 0] * k * (.055 + .06 * np.clip(d[:, 1] / .45, 0, 1)); V[r, 1] += d[:, 1] * k * .035; return V
    def shape(s, te):
        """The living skin in the world: (n, 3)."""
        T = te if isinstance(te, Times) else Times(float(te)); n = len(s.V0); own = np.concatenate(_split(lambda c: T.spread(s.b["idx"][c], s.b["wt"][c]), n)); i, f = s.mv.when(own); V = s.soft(i, f); V = np.concatenate(_split(lambda c: s.mv.skin(i[c], f[c], V[c], s.W[c], s.w[c]), n)); r = s.r_belly; k = s.b["belly"][r] * s.size
        j, g = s.mv.when(np.median(own)); h = math.radians(float(s.mv.place[j, 3])); x, y, u = (k * s.mv.drive("belly_" + a, i[r], f[r]) for a in "xyz"); V[r, 0] += x * math.cos(h) + y * math.sin(h); V[r, 1] += y * math.cos(h) - x * math.sin(h); V[r, 2] += u; return V
    def ear(s, q, T):
        e = s.ears[q]; i, f = s.mv.when(s.near(e["V"], T)); k = 1 - .62 * s.mv.drive("fan" + q, i, f); a0 = math.radians(24); a = a0 + (e["an"] - a0) * k; V = e["V"] + ((np.cos(a) - np.cos(e["an"])) * e["l"])[:, None] * e["o"] + ((np.sin(a) - np.sin(e["an"])) * e["l"])[:, None] * e["u"]; return s.mv.skin(i, f, V.astype(np.float32), e["W"], e["w"])
    def eyes(s, T): V = s.q["eye_V"].astype(np.float32); i, f = s.mv.when(s.near(V, T)); return s.mv.skin(i, f, V, s.eye_W, np.ones((len(V), 1), np.float32))
    def near(s, V, T):
        """Own times of the few points of ears and eyes: they ride on the head, whose times change evenly from place to place."""
        if np.ndim(T.cage) == 0: return np.full(len(V), T.cage, float)
        if not hasattr(s, "_head"): c = s.cage[0]; h = s.b["poll"] + s.b["fh"] * .35; s._head = np.flatnonzero(np.linalg.norm(c - h, axis=1) < .62); A = np.column_stack([np.ones(len(s._head)), c[s._head] - h]); s._fit = np.linalg.pinv(A); s._mid = h
        return np.column_stack([np.ones(len(V)), V - s._mid]) @ (s._fit @ T.cage[s._head])
    def lips(s, T): T.lips = float(s.near(s.leaf.lip[None], T)[0]); return T                 # the strip in its lips keeps the time of the lips
    def cage_at(s, te, even=False):
        """Points of the cage at their own times te. even: True or 1 as if the body only glided along; 3 the same for its shadow, the upper body evened out over three strides."""
        i, f = s.mv.when(te); V = s.mv.skin(i, f, *s.cage, s.mv.even() if even else None)
        if even != 3: return V
        h = np.clip((s.cage[0][:, 2:3] - 1.0) / 2.6, 0, 1); h = h * h * (3 - 2 * h); return V * (1 - h) + s.mv.skin(i, f, *s.cage, s.mv.even(3)) * h
    # ------------------------------------------------------------ in Blender
    def make(s, collection=None):
        import bpy
        from designc import hide_grow as grow
        s.grow = grow; tag = f"giant {s.name}{' shadow' if s.light else ''}"; T = Times(0.0 if s.mv.loop else 2.0); E = {q: s.ear(q, T) for q in "LR"}
        if s.light:
            m = bpy.data.materials.get("giant shadow") or bpy.data.materials.new("giant shadow"); s.parts = {}
            for k, V, F in (("skin", s.shape(T), s.F), *((f"ear{q}", E[q], s.z[f"ear{q}_F"]) for q in "LR")): me = grow.mesh(V, F, f"{tag} {k}"); me.materials.append(m); s.parts[k] = bpy.data.objects.new(f"{tag} {k}", me); bpy.context.collection.objects.link(s.parts[k])
        else:
            import world
            V = s.shape(T); N = normals(V, s.F); q = dict(s.q, h=np.zeros_like(s.q["h"])); eye = iter((s.eyes(T)[s.q["eye_side"] == j] for j in (0, 1))); rigid = lambda p, b: E[b[-1]] if b.startswith("ear") else next(eye); o = grow.dress(s.z, q, V, N, tag, s.size, rigid, grown=s.body == "near", sun=np.array(world.to_sun(), float)); s.parts = dict(skin=o, **{c.name[len(tag) + 1:].split(".")[0].replace(" ", ""): c for c in o.children}); keep = ("fringe", "locks", "mane", "manelocks", "whiskers", "crusts", "seedlings", "face", "eye_V", "eye_side", "h"); s.q = {k: v for k, v in s.q.items() if k in keep}; s.sun = np.array(world.to_sun(), float); s.stand = (s.z["V"].astype(float), s.N.astype(float))
        if s.leaf: s.parts.update(s.sail(tag))
        if collection:
            for o in s.parts.values(): [c.objects.unlink(o) for c in list(o.users_collection)]; collection.objects.link(o)
        return s
    def sail(s, tag):
        """Its own tall sail and the strip in its lips (giant/leaf.py), in the plants' materials. Their patterns hold on to the standing shape, so nothing swims when the plant bends."""
        import bpy
        from plants import geo, mats, api as P
        def held(n):
            m = bpy.data.materials.get("hero's " + n)
            if not m:
                m = P._finished(n, .22).copy(); m.name = "hero's " + n; t = m.node_tree
                for q in [q for q in t.nodes if q.type == "TEX_COORD"]: a = t.nodes.new("ShaderNodeAttribute"); a.attribute_name = "rest"; [t.links.new(a.outputs["Vector"], l.to_socket) for l in list(q.outputs["Object"].links)]
            return m
        out = {}
        for k, V, q in zip(("leaf", "strip"), s.leaf.seen(Times(2.0)), (s.leaf.leaf, s.leaf.strip)):
            mt = [bpy.data.materials["giant shadow"]] if s.light else [held(n) for n in mats.SETS["tall"][:int(q["mat"].max()) + 1]]; me = geo.to_blender(geo.M(V, q["t"], q["uv"], q["mat"] * (not s.light), {n: q[n] for n in ("up", "side", "vein", "whole")}), f"{tag} {k}", mt); me.attributes.new("rest", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.ascontiguousarray(q["v"], np.float32).ravel()); out[k] = bpy.data.objects.new(f"{tag} {k}", me); bpy.context.collection.objects.link(out[k])
        return out
    def pose(s, te):
        te = te(s) if callable(te) else te; T = te if isinstance(te, Times) else Times(float(te)); V = s.shape(T); s.te = te
        def put(k, P): m = s.parts[k].data; m.vertices.foreach_set("co", np.ascontiguousarray(P, np.float32).ravel()); m.update()
        def comb(k, P): m = s.parts[k].data; m.attributes["position"].data.foreach_set("vector", np.ascontiguousarray(P, np.float32).ravel()); m.update_tag()
        put("skin", V); [put("ear" + q, s.ear(q, T)) for q in "LR"]
        if "leaf" in s.parts: [put(k, P) for k, P in zip(("leaf", "strip"), s.leaf.seen(s.lips(T)))]
        if s.light: return s
        put("eyes", s.eyes(T))
        if set(s.parts) - {"skin", "earL", "earR", "eyes"}:
            N, q, k, g = normals(V, s.F), s.q, s.size, s.grow
            if "fringe" in s.parts: comb("fringe", g.hairs(V, N, q["fringe"], q["locks"], 0, k))
            if "mane" in s.parts: comb("mane", g.hairs(V, N, q["mane"], q["manelocks"], 1, k))
            if "whiskers" in s.parts: comb("whiskers", g.whiskers(V, N, *s.stand, q["whiskers"], q["face"], k)[0])
            if "limpets" in s.parts: put("limpets", g.limpets(V, N, q["crusts"], k)[0])
            if "leaves" in s.parts: put("leaves", g.leaves(V, N, q["seedlings"], k, s.sun)[0])
        return s
    def objects(s): return list(s.parts.values())
def clear_sail(at=(-5.97, 18.58), r=1.2):
    """The hero eats from a tall sail of its own (cast.LEAF). The scattered one that stands where its body is now goes under the ground, if the scene has it."""
    import bpy
    for o in bpy.data.objects:
        if o.type == "MESH" and o.get("plants") and o.name.startswith("tall") and "size" in o.data.attributes:
            me = o.data; P = np.empty(len(me.vertices) * 3, "f4"); me.vertices.foreach_get("co", P); P = P.reshape(-1, 3); k = np.flatnonzero(np.hypot(P[:, 0] - at[0], P[:, 1] - at[1]) < r)
            if len(k): P[k, 2] = -80; me.vertices.foreach_set("co", P.ravel()); [setattr(me.attributes["size"].data[int(i)], "value", .02) for i in k]; me.update(); print(f"giants: {len(k)} tall sail taken out of the hero's place", flush=True)
def load(name="hero", detail=None, light=False, collection=None, make=True):
    g = Giant(name, light)
    if make and name == "hero" and not light: clear_sail()
    return g.make(collection) if make else g
def pose(g, te): return g.pose(te)
def way_of_light(eye, kind, floor=None):
    """Function: how far light goes from points (their shadow on the floor, their image in the water) to the eye."""
    import plan
    from world import sun_travel, SUN_NOW
    eye = np.asarray(eye, float); T = np.asarray(sun_travel(SUN_NOW), float); floor = floor or ground
    def way(P):
        P = np.asarray(P, float)
        if kind == "seen": return np.linalg.norm(P - eye, axis=1)
        if kind == "mirror": return np.linalg.norm(P * (1, 1, -1) + (0, 0, 2 * plan.WATER) - eye, axis=1)
        h = floor(P[:, 0], P[:, 1])
        for _ in range(3): k = np.maximum(P[:, 2] - h, 0) / -T[2]; S = P + T * k[:, None]; h = .4 * h + .6 * floor(S[:, 0], S[:, 1])
        return np.linalg.norm(S - eye, axis=1) + k
    return way
def moments(g, t, eye, kind="seen", floor=None):
    """At film time t, the own times at which the light left the animal that now shows its parts themselves (seen), their shadow on the floor (shadow) or their image in the water (mirror).
    Every part is timed by where it would be if the body only glided along (even). A leg that swings towards us at 3 m/s has nearly the speed of the light: timed by where it really is, a quarter second of its swing would arrive within one picture and the leg would snap forward.
    The difference is 0.2 s at most, nobody can see it, and the walk stays a walk.
    A shadow is timed as if it fell on even ground at the level of the feet: a step in the land would tear it. When a head goes down, the light of its shadow gets a way that is up to 20 m shorter: the end would be seen before the beginning, and the shadow would hop. So the upper body's shadow is timed by three strides evened out. floor: not used, kept for old calls."""
    z = float(np.median(g.mv.place[:, 2])) if g.mv.loop else float(g.mv.place[g.mv.when(t - 6.0)[0], 2]); way = way_of_light(eye, kind, lambda x, y: np.full(np.shape(x), z)); e = 1 if kind == "seen" else 3; f = lambda te: te + way(g.cage_at(te, e)) / C - t
    a = np.full(len(g.cage[0]), t - 6.0); fa = f(a); b = a - fa; best, err = b, np.full(len(a), 9.0)
    for _ in range(16):                                     # nothing glides as fast as light, so this has one answer; the slope is kept between .25 and 1.8
        fb = f(b); m = np.abs(fb) < err; best, err = np.where(m, b, best), np.where(m, np.abs(fb), err)
        if err.max() < 2e-4: break
        d = b - a; k = np.clip(np.where(np.abs(d) > 1e-7, (fb - fa) / np.where(np.abs(d) > 1e-7, d, 1), 1), .25, 1.8); a, fa, b = b, fb, b - fb / k
    return Times(feet_as_one(best), t, way)
class Giants:
    """All of them, each seen at its own moment, with its shadow later still. names: some of cast.GIANTS."""
    def __init__(s, c, names=None, floor=None):
        s.seen, s.late, s.floor = {}, {}, floor
        for n in names or cast.GIANTS: s.seen[n] = load(n); c.seen.append(s.seen[n]); s.late[n] = load(n, light=True); c.late.append(s.late[n])
    def objects(s): return [o for d in (s.seen, s.late) for g in d.values() for o in g.objects()]
    def set(s, t, eye=None):
        import plan
        E = np.asarray(plan.eye(t)[0] if eye is None else eye, float)
        for n, g in s.seen.items(): g.pose(moments(g, t, E, "seen")); d = s.late[n]; d.pose(moments(d, t, E, "shadow", s.floor))
class Herd:
    """The far ones: comes with the next release."""
    def __init__(s, collection=None): pass
    def set(s, t, eye=None): pass
    def objects(s): return []
