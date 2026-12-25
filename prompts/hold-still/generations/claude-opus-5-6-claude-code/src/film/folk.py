"""People and animals of the moving film.
    import folk; folk.film(t)          # every picture, t = film second: loads what is needed once, puts everybody in place and pose, hides the rest
Blur: people and horses move with keys at frames 0, 1, 2 (= t - H, t, t + H), legs carry a `velocity`. Call it before S.frame_set(1). H = one picture of the film in seconds.
Loaded files: share/folk_1913.blend, folk_2021.blend, folk_today.blend (without fence: the rail of things.py stands there; folk.FENCE = True brings the split-rail fences and the sign)."""
import bpy, math, os, sys, time
import numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import film as FM, ground
SHARE = os.environ.get("FOLK_SHARE", "/root/work/holdstill/share/"); H = 1 / 30.; FENCE = False; TIMES = {}
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
_c = {}


def load(name):
    """a file of share/ once -> its collection, linked to the scene"""
    if name not in _c:
        a = time.time(); f = SHARE + name + ".blend"
        if not os.path.exists(f): _c[name] = None; print("folk: not there yet:", f); return None
        with bpy.data.libraries.load(f) as (x, y): y.collections = [name]
        c = _c[name] = y.collections[0]; bpy.context.scene.collection.children.link(c); print("folk: loaded", name, round(time.time() - a, 1), "s", flush=True)
    return _c[name]


def show(name, on):
    if not on and name not in _c: return None
    c = load(name)
    if c is not None and c.hide_render == bool(on): c.hide_render = c.hide_viewport = not on
    return c


class Mover:
    """one person or rider: an empty that carries all objects of a collection; the objects stay where they were built when the empty rests"""
    def __init__(s, col, at):
        s.col, s.at = col, np.array(at[:2], float); s.g0 = float(ground.height(*s.at)); s.e = bpy.data.objects.new(col.name + "_move", None); bpy.context.scene.collection.objects.link(s.e); s.e.hide_render = True; s.still = None
        for o in col.all_objects: o.parent = s.e; o.matrix_parent_inverse = Matrix()
    def matrix(s, q):
        """q = (x, y, turn in radians, lift): where the body stands now against where it was built"""
        if q is None: return Matrix()
        x, y, a, up = q; return Matrix.Translation((x, y, float(ground.height(x, y)) + up)) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Translation((-s.at[0], -s.at[1], -s.g0))
    def put(s, qs):
        """three places: before, now, after"""
        if qs[1] is None and qs[0] is None and qs[2] is None:
            if s.still is not True: s.e.animation_data_clear(); s.e.matrix_world = Matrix(); s.still = True
            return
        s.put_m([s.matrix(q) for q in qs])
    def put_m(s, ms):
        """the same with three finished matrices"""
        s.still = False; s.e.rotation_mode = "XYZ"; s.e.animation_data_clear(); r = ms[1].to_euler("XYZ")
        for f, m in enumerate(ms):
            s.e.location = m.to_translation(); s.e.rotation_euler = m.to_euler("XYZ", r); s.e.keyframe_insert("location", frame=f); s.e.keyframe_insert("rotation_euler", frame=f)
        for c in curves_of(s.e):
            for k in c.keyframe_points: k.interpolation = "LINEAR"


def curves_of(o):
    a = o.animation_data.action
    try: return list(a.fcurves)
    except AttributeError: return [c for l in a.layers for st in l.strips for b in st.channelbags for c in b.fcurves]


def set_points(o, v, vel=None):
    me = o.data; me.vertices.foreach_set("co", np.asarray(v, np.float32).ravel())
    if vel is not None: a = me.attributes.get("velocity") or me.attributes.new("velocity", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", np.asarray(vel, np.float32).ravel())
    elif me.attributes.get("velocity"): me.attributes.remove(me.attributes["velocity"])
    me.update()


def points(o): v = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", v); return v.reshape(-1, 3)


# --- 1913: the nine come trotting along the wagon road from the right, stand, and ride off past us, four on our left, five on our right --------------------------------------
IN, OUT, SPEED, OFF = (30.28, .088), 31.27, 25., (18., 3.6)      # when the first man stands (the car of 1911 has just cleared his place) and how much later each next one; when the row lets go; metres a (quickly running) second
GO = 31.24, (.01, .01, .01, .01, .01, 0., 0., 0., 0.), -12., (0., 4.), (2.5, 9.), (-50., -40., -30., -20., 25., 32., 39., 46., 52.)      # the row of 1913: second it lets go, delay of each man, heading of the first step (degrees, + = to our right), metres over which the path bends, metres over which the bodies turn, last heading of each man (four pass us on the left, five on the right, nobody nearer than 4 m). From src/folk_fan.py: no face of a man or a horse goes through his neighbour's
IN_Y = {6: .06}                                       # a man who passes his place a little nearer to us (metres) while he pulls up, so that his boot clears the stirrup of the man beside him
STEP, NPH = 2.5, 24                             # metres of ground from one step of a foot to its next, pictures of the leg cycle


def ride(k, t):
    """rider k at second t: (metres to our right of his place, metres towards us, heading in degrees (0 = looks at us, 90 = to our right), how much of the turn is done, metres ridden) or None when he stands"""
    if t < 30.99:
        u = IN[0] + IN[1] * (k - 1) - t
        if u <= 0: return None
        e = SPEED * u * u / (u + .07); return e, IN_Y.get(k, 0.) * float(ss(0, .05, e) * (1 - ss(.3, 1.2, e))), -86., float(ss(.05, 2.7, e)), e
    import folk_1913 as F
    if F.NEW:                                                           # all at once, side by side, parting in the middle; each body turns as soon as it has room
        t0, D, c0, p, b, last = GO; u = t - t0 - D[k - 1]; st = .02; full = math.radians(last[k - 1])
        if u <= 0: return None
        if ("way", k) not in _c: d = np.arange(2400) * st; q = np.array([[float(ss(*w, z)) for z in d] for w in (p, b)]); h = math.radians(c0) + (full - math.radians(c0)) * q[0]; _c["way", k] = d, np.r_[0, np.cumsum(np.sin(h[:-1]) * st)], np.r_[0, np.cumsum(np.cos(h[:-1]) * st)], q[1]
        e = SPEED * u * u / (u + .10); d, *w = _c["way", k]; x, y, q = (float(np.interp(e, d, z)) for z in w); return x, y, math.degrees(full), q, e
    u = t - OUT - (.150, .142, .134, .110, .036, .026, .017, .008, 0.)[k - 1]; a = math.radians(OFF[0] + OFF[1] * (k - 1))                # the bear of 1924 comes from the left at 31.70: by then the place is empty
    if u <= 0: return None
    e = SPEED * u * u / (u + .10); return math.sin(a) * e, math.cos(a) * e, math.degrees(a), float(ss(.05, 1.3, e)), e


def horses(ks=range(1, 10), name="folk_1913"):
    """leg poses of the nine horses over one step of the trot (joint matrices, worked out once and kept in share/folk_gait.npz)"""
    import folk_1913 as F, folk_horse as FH
    ks = list(ks); f = SHARE + ("folk_gait.npz" if name == "folk_1913" else name + "_gait.npz"); b = FH.base(); leg = sorted({FH.B[n] for l in FH.LEG.values() for n in l}); m = b["W"][:, leg].sum(1) > .004; key = os.path.getmtime(SHARE + name + ".blend")
    if os.path.exists(f):
        d = np.load(f)
        if float(d["key"]) == key: return d["A"], np.flatnonzero(m)
    out = np.zeros((len(ks), NPH, len(b["h"]), 3, 4), np.float32); a = time.time(); per = {"FL": 0., "HR": 0., "FR": .5, "HL": .5}
    for n_, k in enumerate(ks):
        h, off, gz, base, c, M = F.stance(k); L0 = list(h.L)
        for i in range(NPH):
            h.L = list(L0); h.fk()
            for l, p in per.items():
                u = (i / NPH + p) % 1.; so = h.sole(l); y = so[1] + (STEP * .5) * ((u * 2 - .5) if u < .5 else (1.5 - u * 2)) * .92; lift = 0. if u < .5 else .17 * math.sin(math.pi * (u - .5) * 2) ** .8; h.plant(l, (so[0] * .92, y), 0., lift=lift)
            out[n_, i] = h.mats()
    np.savez(f, A=out, key=key); print("folk: leg poses", round(time.time() - a, 1), "s", flush=True); return out, np.flatnonzero(m)


def rest(q, ids):
    """points of the unposed legs, every horse has its own build"""
    import folk_horse as FH
    FH.use(q.get("build", "old")); return FH.base()["v"][ids].astype(np.float32)


def riders(t):
    c = show("folk_1913", 29.70 <= t <= 32.25)
    if c is None or not 29.70 <= t <= 32.25: return
    import folk_1913 as F
    if "riders" not in _c:
        import folk_horse as FH
        A, ids = horses(); b = FH.base(); W = b["W"][ids]; top = np.argsort(-W, 1)[:, :4]; w4 = np.take_along_axis(W, top, 1); w4 /= w4.sum(1, keepdims=True); mv = {}; vr = {k: rest(F.R[k], ids) for k in range(1, 10)}
        for k in range(1, 10): sp, M = F.spot(k); at = sp + M @ np.array([0, .62, 0]); q = Mover(bpy.data.collections[f"folk_1913_{k}"], at); o = bpy.data.objects[f"folk13_{k}_horse"]; q.o, q.v0, q.moved, q.M, q.st = o, points(o), False, M, F.stance(k, True); mv[k] = q
        fr = F.frame(); G = np.stack([W[:, [FH.B[n] for n in l]].sum(1) for l in FH.LEG.values()], 1); low = {k: (G.argmax(1), v[:, 2] < .07, np.array([1 - float(ss(.12, .95, z)) for z in v[:, 2]]) * np.minimum(G.sum(1), 1)) for k, v in vr.items()}; _c["riders"] = mv, A, ids, vr, top, w4.astype(np.float32), fr[1][:2], fr[2][:2], low
    mv, A, ids, vr, top, w4, X, Y, low = _c["riders"]
    for k, q in mv.items():
        Q = []; g = [ride(k, s) for s in (t - H, t, t + H)]; yaw0 = math.radians(F.R[k]["yaw"])
        for r in g:
            if r is None: Q.append((*q.at, 0., 0.)); continue
            x, y, full, turn, s = r; Q.append((*(q.at + X * x - Y * y), (math.radians(full) - yaw0) * turn, .0))
        if all(r is None for r in g):
            q.put([None] * 3)
            if q.moved: set_points(q.o, q.v0); q.moved = False
            if k == 6: turn_head(t)
            continue
        q.put(Q); trot(q, [None if r is None else r[4] * (1 if t > 31 else -1) for r in g], [0. if r is None else float(ss(.0, .6, r[4])) for r in g], A[k - 1], ids, vr[k], top, w4, low[k], Q)


def trot(q, S, w, A, ids, vr, top, w4, low=None, Q=None):
    """legs of one horse: S = metres ridden at the three moments (None = stands), w = how much of the trot, A = its table of leg poses; low = (which leg, hoof or not, share of the ground), Q = its three places: every hoof follows the ground under it"""
    V = []
    for s, k in zip(S, w):                                              # stand melts into the trot over the first half metre
        if s is None or k == 0: V.append(q.v0[ids]); continue
        f = (s / STEP % 1.) * NPH; i = int(f) % NPH; u = f - int(f); B = A[i] * (1 - u) + A[(i + 1) % NPH] * u; p = np.einsum("nk,nkij->nij", w4, B[top]); p = np.einsum("nij,nj->ni", p[..., :3], vr) + p[..., 3]; sz, M, ce, ba = q.st; p = (p * sz) @ M.T + ce + [0, 0, ba]; V.append(q.v0[ids] * (1 - k) + p * k)
    if low is not None:
        leg, hoof, fall = low; ba = q.st[3]
        for i, (x, y, a, up) in enumerate(Q):
            p = V[i] = V[i].copy(); c, s_ = math.cos(a), math.sin(a); g = float(ground.height(x, y)); k = w[i]
            for l in range(4):
                h = p[hoof & (leg == l)].mean(0); d = h[:2] - q.at; z = (1 - k) * float(ground.height(h[0], h[1])) + k * ba - q.g0 + g; m = leg == l; p[m, 2] += fall[m] * (float(ground.height(x + c * d[0] - s_ * d[1], y + s_ * d[0] + c * d[1])) - z)
    v = q.v0.copy(); v[ids] = V[1]; vel = np.zeros_like(v); vel[ids] = (V[2] - V[0]) / 2 * bpy.context.scene.render.fps; set_points(q.o, v, vel); q.moved = True


def turn_head(t):
    """the sixth man looks round while the shutter of 31.10 is open; before and after he keeps still. Runs once more slowly than the real plate so that one sees it: 30.98 to 31.24"""
    val = lambda s: float(ss(30.98, 31.24, s))
    for o in bpy.data.collections["folk_1913_6"].all_objects:
        if o.type != "MESH" or not o.data.shape_keys: continue
        q = o.data.shape_keys.key_blocks.get("moves")
        if q is None: continue
        o.data.shape_keys.animation_data_clear()
        for f, s in enumerate((t - H, t, t + H)): q.value = val(s); q.keyframe_insert("value", frame=f)
        o.cycles.use_motion_blur = o.cycles.use_deform_motion = True; o.cycles.motion_steps = 2


# --- people who walk in and out -------------------------------------------------------------------------------------------------------------
class Walker(Mover):
    """a standing person who can take steps: legs swing as a whole, feet of the standing leg keep to the ground. facing = compass the body looks to"""
    LEGS = ("trousers", "shoes", "cargo", "skin")
    def __init__(s, col, at, facing, stride=1.30):
        super().__init__(col, at); a = math.radians(facing); s.f = np.array([math.sin(a), math.cos(a)]); s.r = np.array([-s.f[1], s.f[0]]); s.stride = stride; s.parts = []; s.moved = False
        tr = [o for o in col.all_objects if o.name.endswith("_trousers")]; top = max(float(points(o)[:, 2].max()) for o in tr) if tr else s.g0 + .95; s.hip = top - s.g0 - .06
        for o in col.all_objects:
            if o.type == "MESH" and o.name.split("_")[-1] in s.LEGS:
                v = points(o); z = (v[:, 2] - s.g0) / s.hip; side = np.clip((v[:, :2] - s.at) @ -s.r / .06, -1, 1); m = z < 1
                if m.any(): s.parts.append((o, v, np.where(m, (1 - z), 0.).clip(0, 1.1), side))
    def step(s, dist, d, dv):
        """legs for `dist` metres walked, d = direction (unit, world) in which the ground passes, dv = metres in one picture; None = stand"""
        if dist is None:
            if s.moved:
                for o, v, w, si in s.parts: set_points(o, v)
                s.moved = False
            return
        amp = s.stride / 4 * min(1., dist / .35)
        def shift(x):
            out = {}
            for si, ph in ((1., 0.), (-1., .5)): u = (x / s.stride + ph) % 1.; out[si] = (amp * (1 - 4 * u) if u < .5 else amp * (4 * u - 3), 0. if u < .5 else .10 * math.sin(math.pi * (u - .5) * 2) * min(1., dist / .35))
            return out
        a, b, c = (shift(dist + k * dv) for k in (-1, 0, 1)); fps = bpy.context.scene.render.fps
        for o, v, w, si in s.parts:
            q = v.copy(); vel = np.zeros_like(v)
            for g in (1., -1.):
                m = w * (1 + g * si) / 2; m2 = w ** 1.5 * (1 + g * si) / 2; q[:, :2] += (m * b[g][0])[:, None] * d; q[:, 2] += m2 * b[g][1]; vel[:, :2] += (m * (c[g][0] - a[g][0]) / 2 * fps)[:, None] * d; vel[:, 2] += m2 * (c[g][1] - a[g][1]) / 2 * fps
            set_points(o, q, vel)
        s.moved = True


class Few:
    """points held by at most four bones each: stands in for the wide table of folk.Goer (numpy in Blender has no BLAS, the wide product took seconds on the busy machine)"""
    def __init__(s, Q):
        q = Q.reshape(len(Q), -1, 4); i = np.argsort(-q[:, :, 3], 1)[:, :4]; s.n = len(Q); s.J = []
        for j in range(4):
            c = q[np.arange(len(Q)), i[:, j]]; m = np.flatnonzero(c[:, 3] > 0)
            if len(m): s.J.append((None if len(m) == len(Q) else m, i[m, j].astype(np.intp), np.ascontiguousarray(c[m], np.float32)))
    def __matmul__(s, M):
        M = np.asarray(M, np.float32).reshape(-1, 4, 3); v = None
        for m, i, c in s.J:
            x = np.einsum("nk,nkr->nr", c, M[i])
            if v is None: v = x
            elif m is None: v += x
            else: v[m] += x
        return v


class Goer(Mover):
    """a person with a table of steps (share/folk_<group>_<k>_gait.npz, made by folk_gait.bake): whole body walks or runs, arms swing, clothes and hair go along.
    go(t, shows): shows = list of dicts with seconds a (first seen), b (stands), c (lets go), e (gone) and
        into=[(x, y), ...] the way he comes, out=[(x, y), ...] the way he goes (both without the place itself), home=(x, y, compass) when he stands somewhere else than built,
        or line=[(x, y), ...] with a, e only: walks past without a stop. Returns metres to his place, or None when he is not there."""
    def __init__(s, col, group, k):
        super().__init__(col, col["at"]); s.az = float(col["az"]); s.up = float(col["z"]) - s.g0; f = SHARE + f"folk_{group}_{k}_gait.npz"; d = np.load(f); s.A = d["A"].astype(np.float32); s.S = float(d["stride"]); s.run = str(d["kind"]) == "run"; s.parts = []; s.moved = False; s.ways = {}
        for o in col.all_objects:
            if "i_" + o.name in d:                                     # Q = share of every bone times the point: one product with the matrices moves all points
                p = s.pts(o); i = d["i_" + o.name].astype(int); w = d["w_" + o.name].astype(np.float32); w = np.where(w < .02, 0, w); w /= w.sum(1, keepdims=True); us = np.unique(i[w > 0]); Q = np.zeros((len(p), len(us), 4), np.float32); at = np.searchsorted(us, np.where(w > 0, i, us[0])); r = np.arange(len(p)); p1 = np.c_[p, np.ones(len(p), np.float32)]
                for j in range(4): np.add.at(Q, (r, at[:, j]), w[:, j, None] * p1)
                s.parts.append((o, p, us, Few(Q) if len(us) > 5 else Q.reshape(len(p), -1)))
            elif o.type in ("MESH", "CURVES"): print("folk: no steps for", o.name)
    def pts(s, o):
        if o.type == "MESH": return points(o)
        v = np.empty(len(o.data.position_data) * 3, np.float32); o.data.position_data.foreach_get("vector", v); return v.reshape(-1, 3)
    def write(s, o, p, vel=None):
        if o.type == "MESH": return set_points(o, p, vel)
        o.data.position_data.foreach_set("vector", np.asarray(p, np.float32).ravel()); a = o.data.attributes.get("velocity")
        if vel is not None: a = a or o.data.attributes.new("velocity", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", np.asarray(vel, np.float32).ravel())
        elif a: o.data.attributes.remove(a)
        o.data.update_tag()
    def way(s, P):
        """smooth line through the points -> places every few centimetres with their distance from the start"""
        q = tuple(tuple(map(float, p)) for p in P)
        if q not in s.ways:
            P = np.array(q); E = np.r_[[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]]; X = [P[0]]
            for i in range(len(P) - 1):
                a, b, c, d = E[i:i + 4]; u = np.linspace(0, 1, 41)[1:, None]; X += list(.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u ** 2 + (3 * b - 3 * c + d - a) * u ** 3))
            X = np.array(X); s.ways[q] = X, np.r_[0, np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=1))]
        return s.ways[q]
    def where(s, t, sh):
        """(x, y, compass, metres walked with sign, share of the walk 0..1, metres to the place)"""
        hx, hy, haz = sh.get("home", (*s.at, s.az))
        if "line" in sh: X, D = s.way(sh["line"]); m = D[-1] * float(np.clip((t - sh["a"]) / (sh["e"] - sh["a"]), 0, 1)); q, r, k, sg = m, m, 1., 1
        else:
            if t <= sh["b"]: X, D = s.way([(hx, hy), *sh["into"][::-1]]); q = D[-1] * (1 - float(np.clip((t - sh["a"]) / (sh["b"] - sh["a"]), 0, 1))) ** sh.get("ease", 1.6); sg = -1
            elif t >= sh["c"]: X, D = s.way([(hx, hy), *sh["out"]]); q = D[-1] * float(np.clip((t - sh["c"]) / (sh["e"] - sh["c"]), 0, 1)) ** sh.get("ease", 1.6); sg = 1
            else: return hx, hy, haz, 0., 0., 0.
            r = sg * q; k = float(ss(0, .55, q))
        f = lambda m: np.array([np.interp(m, D, X[:, 0]), np.interp(m, D, X[:, 1])]); x = f(q); d = (f(min(q + .05, D[-1])) - f(max(q - .05, 0))) * sg; az = math.degrees(math.atan2(*d)); turn = float(ss(0., 1.0, q)) if "line" not in sh else 1.; return x[0], x[1], haz + ((az - haz + 180) % 360 - 180) * turn, r, k, q
    def go(s, t, shows):
        sh = next((x for x in shows if x["a"] <= t <= x["e"]), None); s.col.hide_render = s.col.hide_viewport = sh is None
        if sh is None: return None
        W = [s.where(np.clip(u, sh["a"], sh["e"]), sh) for u in (t - H, t, t + H)]; built = "home" not in sh
        if built and all(w[4] == 0 for w in W): s.put([None] * 3)
        else: s.put([(w[0], w[1], -math.radians((w[2] - s.az)), -s.up * float(ss(.1, .5, w[5])) if built else sh.get("up", 0.) - s.up) for w in W])
        if all(w[4] == 0 for w in W):
            if s.moved: [s.write(o, p) for o, p, i, w in s.parts]; s.moved = False
            return 0.
        M = []
        for w in W: f = (w[3] / s.S % 1.) * len(s.A); i = int(f) % len(s.A); u = f - int(f); M.append(((s.A[i] * (1 - u) + s.A[(i + 1) % len(s.A)] * u), w[4]))
        fps = bpy.context.scene.render.fps
        for o, p, i, w in s.parts:
            Q = []
            for A, k in M:
                if k == 0: Q.append(p); continue
                v = w @ A[i].transpose(0, 2, 1).reshape(-1, 3); Q.append(v if k == 1 else p * (1 - k) + v * k)
            s.write(o, Q[1], (Q[2] - Q[0]) / 2 * fps)
        s.moved = True; return W[1][5]


def play(t, group, table):
    """a whole group: table {k: list of shows}. Loads share/folk_<group>.blend when the first one is due. -> {k: Goer} while somebody is there, else None"""
    on = any(x["a"] <= t <= x["e"] for v in table.values() for x in v); c = show("folk_" + group, on)
    if c is None or not on: return None
    if "g_" + group not in _c: _c["g_" + group] = {k: Goer(bpy.data.collections[f"folk_{group}_{k}"], group, k) for k in table if f"folk_{group}_{k}" in bpy.data.collections}
    for k, w in _c["g_" + group].items(): w.go(t, table[k])
    return _c["g_" + group]


# second the first steps in, stands, turns away, is gone; direction from which each one comes (compass, seen from the place)
CREW = {1: (36.92, 37.20, 38.48, 38.74, 255), 2: (36.90, 37.20, 38.50, 38.78, 250), 3: (36.94, 37.22, 38.52, 38.79, 95), 4: (36.98, 37.29, 38.42, 38.68, 115), 5: (36.90, 37.18, 38.47, 38.73, 85), 6: (36.92, 37.18, 38.45, 38.70, 80)}


def crew(t):
    on = 36.88 <= t <= 38.80; c = show("folk_2021", on)
    if c is None or not on: return
    import folk_c21 as F
    if "crew" not in _c:
        P, yaw, *_ = F.eye(); _c["crew"] = {k: Walker(bpy.data.collections[f"folk_2021_{k}"], P[:2] + FM.polar(yaw + q["b"], q["d"]), yaw + q["b"] + q["t"]) for k, q in F.R.items()}
    for k, w in _c["crew"].items():
        a, b, c_, e, az = CREW[k]; away = FM.polar(az, 1.); D = 6.5
        def pos(s):
            u = (s - a) / (b - a) if s < 37.8 else (e - s) / (e - c_); u = float(np.clip(u, 0, 1)); return D * (1 - u) ** 1.6
        d = [pos(s) for s in (t - H, t, t + H)]; w.e.hide_render = True; gone = d[1] >= D - 1e-6; w.col.hide_render = gone
        if gone: continue
        if max(d) < 1e-4: w.put([None] * 3); w.step(None, None, None); continue
        ang = math.atan2(*(away if t > 37.8 else -away)); face = math.atan2(*w.f); turn = lambda x: -((ang - face + math.pi) % (2 * math.pi) - math.pi) * float(ss(.0, .9, x)); w.put([(*(w.at + away * x), turn(x), 0.) for x in d]); q = turn(d[1]); R_ = np.array([[math.cos(-q), -math.sin(-q)], [math.sin(-q), math.cos(-q)]]); w.step(d[1], R_ @ (away * (1 if t > 37.8 else -1)), abs(d[2] - d[0]) / 2)


# --- 1903: freight wagon with driver, four horses, two troopers ----------------------------------------------------------------------------------
TEAM = {31: (-.55, 3.55), 32: (.55, 3.50), 33: (-.55, 6.30), 34: (.55, 6.25), 21: (2.35, 1.2), 22: (-2.15, 4.9)}          # metres to the right of the wagon's middle, ahead of it


def wagon(t):
    """everybody follows the wagon road, each horse with its own place on it"""
    import things
    on = things.T_WAGON[0] <= t <= things.T_WAGON[1]; c, m = show("folk_1903", on), show("folk_y1903", on)
    if c is None or m is None or not on: return
    def place(s, dx, dy, w=.5, l=1.3):
        y = things._wagon_y(s) + dy; d = np.array([-.068 * y, 1.]); d /= np.linalg.norm(d); r = np.array([d[1], -d[0]]); p = np.array([things.road(y, 9.3), y]) + r * (dx + things._wagon_out(s))
        if dx < -2: d = d + r * (things._wagon_out(s + .01) - things._wagon_out(s - .01)) / .02 / 5.2 * .7          # the free rider beside the leaders turns into his way
        return things._ride(p, d, w, l)
    if "team" not in _c:
        import folk_1913 as F, folk_horse as FH
        ks = sorted(TEAM); A, ids = horses(ks, "folk_1903"); b = FH.base(); W = b["W"][ids]; top = np.argsort(-W, 1)[:, :4]; w4 = np.take_along_axis(W, top, 1); w4 /= w4.sum(1, keepdims=True); mv = {}; vr = {k: rest(F.R[k], ids) for k in ks}
        for n, k in enumerate(ks):
            q = Mover(bpy.data.collections[f"folk_1903_{k}"], (0, 0)); q.o = bpy.data.objects[f"folk03_{k}_horse"]; q.v0 = points(q.o); q.moved = False; q.st = F.stance(k, True); q.A = A[n]; mv[k] = q
        man = Mover(m, (0, 0)); dc = bpy.data.collections["folk_y1903_1"]; hd = {s: np.array(dc["hand_" + s]) for s in "lr"}; rn = {}
        import folk_lib as L, folk_mats as MT
        lm = MT.leather("folk_rein", (.030, .017, .010), .5, .4)
        for k in (31, 32, 33, 34):
            for s in "LR": rn[k, s] = L.mesh(f"folk03_rein_{k}{s}", np.zeros((20 * 5, 3)), [[i * 5 + j, i * 5 + (j + 1) % 5, (i + 1) * 5 + (j + 1) % 5, (i + 1) * 5 + j] for i in range(19) for j in range(5)], [lm], col=c)
        _c["team"] = mv, man, hd, rn, ids, vr, top, w4.astype(np.float32)
    mv, man, hd, rn, ids, vr, top, w4 = _c["team"]; T = (t - H, t, t + H); man.put_m([Matrix([list(r) for r in things.wagon_at(s)]) for s in T]); P = {}
    for k, q in mv.items(): P[k] = [place(s, *TEAM[k]) for s in T]; q.put_m(P[k]); trot(q, [things._wagon_way(s) + 40 + k * .83 for s in T], [1., 1., 1.], q.A, ids, vr[k], top, w4)
    for (k, s), o in rn.items():                                         # reins from the bits to the driver's hands
        X = []
        for i in range(3):
            a = np.array(P[k][i] @ Vector(bpy.data.collections[f"folk_1903_{k}"]["bit" + s])); b = np.array(things.wagon_at(T[i]) @ Vector(hd["l" if k in (31, 33) else "r"])); u = np.linspace(0, 1, 20)[:, None]; mid = np.array(P[31 if k % 2 else 32][i] @ Vector((.16 * (1 if s == "R" else -1), -.15, 1.66))); p = np.where(u < .5, a + (mid - a) * u * 2, mid + (b - mid) * (u * 2 - 1)); p[:, 2] -= (.10 * np.abs(np.sin(2 * np.pi * u[:, 0]))); th = np.arange(5) * 2 * np.pi / 5; X.append((p[:, None] + .008 * np.stack([np.cos(th), 0 * th, np.sin(th)], 1)[None]).reshape(-1, 3))
        set_points(o, X[1], (X[2] - X[0]) / 2 * bpy.context.scene.render.fps)


# --- 1905: eight people on the roots, 1911: five in the open car -----------------------------------------------------------------------------
# second he starts, stands, lets go, is gone; degrees round the tree to where he vanishes
Y05 = {1: (27.06, 27.62, 28.20, 28.66, 104), 2: (27.02, 27.45, 28.18, 28.62, 94), 3: (27.08, 27.60, 28.24, 28.70, 110), 4: (26.98, 27.50, 28.12, 28.52, -124), 5: (26.96, 27.44, 28.16, 28.62, 132), 6: (27.04, 27.58, 28.15, 28.54, -92), 7: (27.02, 27.46, 28.10, 28.42, -66), 8: (26.96, 27.42, 28.10, 28.48, -110)}


def roots(t):
    """they come round the tree inside the fence, climb to their places and leave the same way"""
    on = 26.95 <= t <= 28.75; c = show("folk_y1905", on)
    if c is None or not on: return
    if "y05" not in _c:
        _c["y05"] = {}
        for k in Y05:
            q = bpy.data.collections.get(f"folk_y1905_{k}")
            if q: w = _c["y05"][k] = Walker(q, q["at"], q["az"]); w.home = math.degrees(math.atan2(w.at[0], w.at[1])), float(np.hypot(*w.at)); w.up = float(q["z"]) - w.g0; w.path = np.load(SHARE + "folk_y1905_path.npz")[str(k)]
    for k, w in _c["y05"].items():
        a, b, c_, e, off = Y05[k]; Z = w.path; L = float(np.linalg.norm(np.diff(Z[:, 1:4], axis=0), axis=1).sum()); down = w.up + w.g0 - Z[0, 3]
        def far(s): u = (s - a) / (b - a) if s < 27.95 else (e - s) / (e - c_); return float(1 - np.clip(u, 0, 1)) ** 1.7
        def at(u): x, y, z = (float(np.interp(u, Z[:, 4], Z[:, i])) for i in (1, 2, 3)); return np.array([x, y]), z + down * (1 - float(ss(0, .06, u))) - float(ground.height(x, y)) - w.up      # feet on the bark of the root or on the ground all the way (folk_rootpath.py)
        us = [far(s) for s in (t - H, t, t + H)]; w.col.hide_render = us[1] >= 1
        if us[1] >= 1: continue
        if max(us) < 1e-4: w.put([None] * 3); w.step(None, None, None); continue
        P = [at(u) for u in us]; d = at(min(1, us[1] + .02))[0] - at(max(0, us[1] - .02))[0]; d = d / (np.linalg.norm(d) + 1e-9); d = d if t > 27.95 else -d; ang = math.atan2(*d); face = math.atan2(*w.f); q_ = -((ang - face + math.pi) % (2 * math.pi) - math.pi); w.put([(*p, q_ * float(ss(.02, .22, u)), up) for (p, up), u in zip(P, us)]); q = q_ * float(ss(.02, .22, us[1])); R_ = np.array([[math.cos(-q), -math.sin(-q)], [math.sin(-q), math.cos(-q)]]); w.step(us[1] * L, R_ @ d, abs(us[2] - us[0]) / 2 * L)


def car(t):
    """the five sit in the car and come and go with it"""
    import things
    on = things.T_CAR[0] <= t <= things.T_CAR[3]; c = show("folk_y1911", on)
    if c is None or not on: return
    if "y11" not in _c: _c["y11"] = Mover(c, (0, 0))
    _c["y11"].put_m([Matrix([list(r) for r in things.car_at(s)]) for s in (t - H, t, t + H)])


# --- today ------------------------------------------------------------------------------------------------------------------------------------
def visitors(t):
    """everybody is already there when the foot of the tree comes back into the picture (42.7); nobody moves"""
    on = t >= 40.6; c = show("folk_today", on)
    if c is None or not on: return
    for n in ("folk_today_fence", "folk_today_sign"):
        q = bpy.data.collections.get(n)
        if q and n == "folk_today_fence" and q.hide_render == FENCE: q.hide_render = q.hide_viewport = not FENCE


def film(t):
    import importlib
    a = time.time(); more = []; own = False
    for m in ("folk_camp", "folk_work", "folk_climb"):    # each has its own film(t)
        if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), m + ".py")):
            try: mod = importlib.import_module(m); more.append(mod.film); own = own or hasattr(mod, "VISITORS")
            except Exception as e: import traceback; print("folk: trouble in", m, repr(e)[:300]); traceback.print_exc()
    for f in (wagon, roots, car, riders, crew, *([] if own else [visitors]), *more):
        try: f(t)
        except Exception as e:
            import traceback; print("folk: trouble in", f.__module__, f.__name__, "at", t, repr(e)[:300]); traceback.print_exc()
    TIMES[round(t, 4)] = time.time() - a
