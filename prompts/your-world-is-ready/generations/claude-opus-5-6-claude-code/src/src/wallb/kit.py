"""Blender side tools of wallb: a Room collects objects in a collection that is not linked to the scene. Parts taken from src/moth/kit.py."""
import bpy
import numpy as np
from mathutils import Matrix, Vector

from wallb.move import CLICK, MOVES, ONE, Body, Clock, Rig, arm, breath, exhale, flicker, goal, limb, move, put, rest_of, ss, sway, turn

CACHE = "/root/worlds/cache/wallb"
W, H = 4.242, 2.386
X0, X1, Z0, Z1 = -W / 2, W / 2, -H / 2, H / 2


# ------------------------------------------------------------ numbers
def hsh(*k):
    v = np.zeros_like(np.asarray(k[0], float))
    for a, m in zip(k, (127.1, 311.7, 74.7, 269.5)):
        v = v + np.asarray(a, float) * m
    v = np.sin(v) * 43758.5453
    return v - np.floor(v)


def noise(P, f=1., seed=0):
    P = np.asarray(P, float) * f + seed * 13.37
    i = np.floor(P)
    u = P - i
    u = u * u * (3 - 2 * u)
    r = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                w = (u[..., 0] if a else 1 - u[..., 0]) * (u[..., 1] if b else 1 - u[..., 1]) * (u[..., 2] if c else 1 - u[..., 2])
                r = r + w * hsh(i[..., 0] + a, i[..., 1] + b, i[..., 2] + c, seed)
    return r * 2 - 1


def fbm(P, f=1., o=4, seed=0, gain=.5):
    s, a, t = 0, 1, 0
    for i in range(o):
        s = s + a * noise(P, f * 2 ** i, seed + i)
        t += a
        a *= gain
    return s / t


def smooth(x, a=0., b=1.):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def lerp(a, b, k):
    return np.asarray(a, float) * (1 - k) + np.asarray(b, float) * k


def mix3(a, b, k):
    k = np.clip(k, 0, 1)[:, None]
    return np.asarray(a) * (1 - k) + np.asarray(b) * k


def catmull(p, n=12):
    p = np.asarray(p, float)
    q = np.vstack([2 * p[:1] - p[1:2], p, 2 * p[-1:] - p[-2:-1]])
    out = []
    for i in range(1, len(q) - 2):
        a, b, c, d = q[i - 1:i + 3]
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        out.append(.5 * (2*b + (c - a)*t + (2*a - 5*b + 4*c - d)*t**2 + (3*b - a - 3*c + d)*t**3))
    out.append(q[-2:-1])
    return np.vstack(out)


def resample(p, n):
    p = np.asarray(p, float)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p[:, :3], axis=0), axis=1))])
    t = np.linspace(0, s[-1], n)
    return np.stack([np.interp(t, s, p[:, k]) for k in range(p.shape[1])], 1)


def curve(p, n):
    return resample(catmull(p, 12), n)


def frames(p):
    t = unit(np.gradient(p, axis=0))
    s = np.zeros_like(t)
    a = np.array([0, 0, 1.]) if abs(t[0, 2]) < .8 else np.array([1., 0, 0])
    s[0] = unit(np.cross(a, t[0]))
    for i in range(1, len(p)):
        v = s[i - 1] - t[i] * np.dot(s[i - 1], t[i])
        s[i] = v / max(np.linalg.norm(v), 1e-9)
    return t, s, np.cross(t, s)


def rot(axis, deg):
    a = np.radians(deg)
    x, y, z = unit(np.asarray(axis, float))
    c, s = np.cos(a), np.sin(a)
    C = 1 - c
    return np.array([[c + x*x*C, x*y*C - z*s, x*z*C + y*s], [y*x*C + z*s, c + y*y*C, y*z*C - x*s], [z*x*C - y*s, z*y*C + x*s, c + z*z*C]])


def grid(nu, nv, close_u=False, close_v=False, base=0):
    a = np.arange(nu if close_u else nu - 1)
    b = np.arange(nv if close_v else nv - 1)
    i, j = np.meshgrid(a, b, indexing="ij")
    i2, j2 = (i + 1) % nu, (j + 1) % nv
    return np.stack([i*nv + j, i2*nv + j, i2*nv + j2, i*nv + j2], -1).reshape(-1, 4) + base


def ball(c, r, nu=14, nv=20, sc=(1, 1, 1), R=None):
    a, b = np.meshgrid(np.linspace(0, np.pi, nu), np.linspace(0, 2 * np.pi, nv, endpoint=False), indexing="ij")
    V = np.stack([np.sin(a) * np.cos(b), np.sin(a) * np.sin(b), np.cos(a)], -1).reshape(-1, 3) * r * np.asarray(sc)
    if R is not None:
        V = V @ np.asarray(R).T
    return V + np.asarray(c), grid(nu, nv, close_v=True)


class Bag:
    """collects many pieces into one mesh, with a number (tone) per piece and uv"""
    def __init__(self):
        self.V, self.F, self.A, self.U, self.n = [], [], [], [], 0

    def add(self, V, F, tone=0., uv=None):
        F = np.asarray(F)
        if F.shape[1] == 3:
            F = np.concatenate([F, F[:, 2:]], 1)
        self.V.append(np.asarray(V, float)); self.F.append(F + self.n)
        self.A.append(np.broadcast_to(np.asarray(tone, float), (len(V),)))
        self.U.append(np.zeros((len(V), 2)) if uv is None else uv)
        self.n += len(V)
        return self

    def tube(self, p, r, k=8, tone=0., caps=True, squash=None):
        p = np.asarray(p, float)
        r = np.broadcast_to(np.asarray(r, float), (len(p),))
        t, s, u = frames(p)
        if caps:
            p = np.vstack([p[:1], p, p[-1:]])
            r = np.concatenate([[r[0] * .02], r, [r[-1] * .02]])
            s, u = np.vstack([s[:1], s, s[-1:]]), np.vstack([u[:1], u, u[-1:]])
        a = np.linspace(0, 2 * np.pi, k, endpoint=False)
        V = p[:, None] + r[:, None, None] * (np.cos(a)[None, :, None] * s[:, None] + np.sin(a)[None, :, None] * u[:, None] * (squash or 1))
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
        uv = np.stack(np.broadcast_arrays(L[:, None], a[None] / 6.2832), -1).reshape(-1, 2)
        return self.add(V.reshape(-1, 3), grid(len(p), k, close_v=True)[:, ::-1], tone, uv)

    def box(self, c, s, bevel=.003, R=None, tone=0., seg=2, wob=0., seed=0, cells=1):
        """box with rounded edges; wob = unevenness in metres"""
        s = np.asarray(s, float) / 2
        bevel = min(bevel, s.min() * .9)
        th = np.linspace(0, np.pi / 4, seg + 1)
        VV, FF, b, EE = [], [], 0, []

        def line(L):
            e = np.tan(th) * bevel
            m = max(1, int(round(2 * (L - bevel) / cells)))
            return np.unique(np.round(np.concatenate([-(L - bevel) - e, np.linspace(-(L - bevel), L - bevel, m + 1), (L - bevel) + e]), 9))
        for ax in range(3):
            for sg in (-1, 1):
                u, v = (ax + 1) % 3, (ax + 2) % 3
                a, c2 = line(s[u]), line(s[v])
                A, B = np.meshgrid(a, c2, indexing="ij")
                P = np.zeros(A.shape + (3,))
                P[..., ax], P[..., u], P[..., v] = sg * s[ax], A, B
                core = np.clip(P, -(s - bevel), s - bevel)
                P = core + unit(P - core) * bevel
                f = grid(len(a), len(c2), base=b)
                FF.append(f if sg > 0 else f[:, ::-1]); VV.append(P.reshape(-1, 3)); b += A.size
                EE.append(np.full(A.size, ax == int(np.argmax(s))))
        V = np.vstack(VV)
        if wob:
            q = V + np.asarray(c, float) * 3.1 + seed * 7.7
            V = V + wob * np.stack([noise(q, 3, 1), noise(q, 3, 2), noise(q, 3, 3)], 1) + wob * .3 * np.stack([noise(q, 17, 4), noise(q, 17, 5), noise(q, 17, 6)], 1)
        q_ = np.argsort(s)
        uv = np.stack([V[:, q_[2]], V[:, q_[1]] + V[:, q_[0]]], 1)              # the grain goes on round the edges
        e_ = np.concatenate(EE)                                             # sawn ends show the rings
        uv[e_] = np.stack([V[e_, q_[1]] * .3, np.hypot(V[e_, q_[1]] + s[q_[1]] * .6, V[e_, q_[0]] + s[q_[0]] * 2.2)], 1)
        if R is not None:
            V = V @ np.asarray(R).T
        return self.add(V + np.asarray(c, float), np.vstack(FF), tone, uv)

    def lathe(self, prof, c=(0, 0, 0), k=48, R=None, tone=0., wob=0., seed=0):
        """prof: (r, z) from bottom to top"""
        prof = np.asarray(prof, float)
        a = np.linspace(0, 2 * np.pi, k, endpoint=False)
        r = prof[:, 0][:, None] * np.ones(k)
        if wob:
            r = r * (1 + wob * np.sin(a * 2 + seed)[None] + wob * .6 * np.sin(a * 3 + seed * 2 + prof[:, 1][:, None] * 9))
        V = np.stack([r * np.cos(a), r * np.sin(a), prof[:, 1][:, None] * np.ones(k)], -1).reshape(-1, 3)
        uv = np.stack(np.broadcast_arrays(a[None] / 6.2832, np.linspace(0, 1, len(prof))[:, None]), -1).reshape(-1, 2)
        if R is not None:
            V = V @ np.asarray(R).T
        return self.add(V + np.asarray(c, float), grid(len(prof), k, close_v=True)[:, ::-1], tone, uv)

    def done(self, room, name, mat, parent=None, smooth_=True, M=None):
        if not self.n:
            return None
        V = np.vstack(self.V)
        if M is not None:
            V = V @ M[0].T + M[1]
        return room.mesh(name, V, np.vstack(self.F), mat, np.vstack(self.U), {"tone": np.concatenate(self.A)}, smooth_, parent)


# ------------------------------------------------------------ the room
class Room:
    def __init__(self, name, seed=0):
        self.c = bpy.data.collections.new(f"ROOM {name} {seed}")
        self.name, self.seed, self.lamps = name, seed, 0
        self.moves, self.forms = [], set()

    def find(self, name):
        """an object of this room by its first name"""
        return next((o for o in self.c.objects if o.name.split(".")[0] == name), None)

    def on(self, f):
        """f(t) sets something to second t"""
        self.moves.append(f)

    def link(self, ob, parent=None):
        self.c.objects.link(ob)
        if parent is not None:
            ob.parent = parent
        return ob

    def mesh(self, name, V, F, mat=None, uv=None, attrs=None, smooth_=True, parent=None):
        """F [n,3] or [n,4]; a quad that repeats its last point is a triangle"""
        V, F = np.asarray(V, "f4"), np.asarray(F, "i4")
        me = bpy.data.meshes.new(name)
        if F.shape[1] == 4:
            eq = np.stack([F[:, k] == F[:, (k + 1) % 4] for k in range(4)], 1)
            n = np.where(eq.any(1), 3, 4).astype("i4")
            keep = np.ones(F.shape, bool)
            keep[np.arange(len(F))[eq.any(1)], np.argmax(eq, 1)[eq.any(1)]] = False
            loops = F[keep]
        else:
            n, loops = np.full(len(F), 3, "i4"), F.ravel()
        me.vertices.add(len(V)); me.loops.add(len(loops)); me.polygons.add(len(F))
        me.vertices.foreach_set("co", V.ravel())
        me.loops.foreach_set("vertex_index", loops)
        me.polygons.foreach_set("loop_start", np.r_[0, np.cumsum(n)[:-1]].astype("i4"))
        if uv is not None:
            me.uv_layers.new(name="UV").data.foreach_set("uv", np.asarray(uv, "f4")[loops].ravel())
        for k, a in (attrs or {}).items():
            a = np.asarray(a, "f4")
            if a.ndim == 1:
                me.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", a)
            else:
                me.attributes.new(k, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", a.ravel())
        me.update(calc_edges=True)
        me.polygons.foreach_set("use_smooth", np.full(len(F), bool(smooth_)))
        for m in (mat if isinstance(mat, (list, tuple)) else [mat] if mat else []):
            me.materials.append(m)
        return self.link(bpy.data.objects.new(name, me), parent)

    def npz(self, name, mat, parent=None, rig=None, smooth_=True):
        """a sculpted form from cache/wallb. rig: faces that glue a limb to the body are left out (Rig.cut)"""
        d = np.load(f"{CACHE}/{name}.npz")
        old = bpy.data.meshes.get("wallb " + name)
        self.forms.add(name)
        if old is not None:                                             # a second copy of the room (other seed) uses the same form
            return self.link(bpy.data.objects.new(name, old), parent), d
        F = d["F"] if rig is None else d["F"][rig.cut(d["V"], d["F"])]
        ob = self.mesh(name, d["V"], F, mat, None, {k: d[k] for k in d.files if k not in ("V", "F", "N") and d[k].shape[:1] == d["V"].shape[:1]}, smooth_, parent)
        ob.data.name = "wallb " + name
        return ob, d

    def again(self, name, parent=None):
        """True when another copy of this room already made this coat: then it is used again"""
        old = bpy.data.hair_curves.get(f"wallb {self.name} {name}")
        self.forms.add(name)
        if old is None:
            return False
        self.link(bpy.data.objects.new(name, old), parent)
        return True

    def done(self, t):
        """copies with another seed get a slightly other light; then everything goes to second t"""
        if self.seed:
            r = np.random.default_rng(self.seed * 17 + 3)
            warm, k = r.uniform(-.16, .16), r.uniform(.72, 1.12)
            for ob in self.c.objects:
                if ob.type == "LIGHT":
                    c = ob.data.color
                    ob.data.color = (min(1, c[0] * (1 + warm)), c[1], min(1, c[2] * (1 - warm)))
                    ob.data.energy *= k * r.uniform(.85, 1.15)
        for ob in self.c.objects:                                            # skins that bend keep their pattern
            if ob.type == "MESH" and any(m and m.get("rest") for m in ob.data.materials) and "rest" not in ob.data.attributes:
                P = np.empty(len(ob.data.vertices) * 3, "f4")
                ob.data.vertices.foreach_get("co", P)
                ob.data.attributes.new("rest", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", P)
        MOVES[self.c.name] = self.moves
        return move(self.c, t)

    def glow(self, name, k):
        """lamp or material times k, whatever others did to its strength before"""
        for ob in [o for o in self.c.objects if o.name.split(".")[0] == name]:
            if ob.type == "LIGHT":
                ob.data.energy *= k / ob.data.get("glow", 1.0)
                ob.data["glow"] = k
                continue
            m = ob.data.materials[0]
            for n in m.node_tree.nodes:
                s = n.inputs.get("Strength") if n.type == "EMISSION" else n.inputs.get("Emission Strength") if n.type == "BSDF_PRINCIPLED" else None
                if s is not None and not s.is_linked:
                    s.default_value *= k / m.get("glow", 1.0)
            m["glow"] = k

    def value(self, name, node, v):
        """sets a number that a material keeps open (G.val)"""
        self.find(name).data.materials[0].node_tree.nodes[node].outputs[0].default_value = v

    def flutter(self, name, P, base, deg, period, seed=1):
        """leaves that tremble round their stalks: P points, base (n,3) the stalk of every point. returns before(P, t) for Body.hang"""
        base = np.asarray(base, float)
        h = np.stack([hsh(base[:, 0] * 7, base[:, 1] * 7, base[:, 2] * 7, k + seed) for k in range(5)], 1)
        D = (np.cross(unit(h[:, :3] - .5), np.asarray(P, float) - base) * np.radians(deg)).astype("f4")
        p, f = (h[:, 3] * 6.283).astype("f4"), (6.283 / period * (.7 + .6 * h[:, 4])).astype("f4")

        def before(P, t):
            wind = .65 + .35 * sway(t, 3.1, seed)
            return P + D * ((np.sin(f * t + p) + .4 * np.sin(f * 2.3 * t + p * 3)) * wind)[:, None].astype("f4")
        return before

    def hair(self, name, P, r, mat, attrs=None, parent=None):
        """P (n,k,3), r (n,k) or (k,)"""
        n, k = P.shape[:2]
        c = bpy.data.hair_curves.new(f"wallb {self.name} {name}")
        c.add_curves([k] * n)
        c.points.foreach_set("position", P.astype("f4").ravel())
        c.points.foreach_set("radius", np.broadcast_to(r, (n, k)).astype("f4").ravel())
        for m, a in (attrs or {}).items():
            a = np.asarray(a, "f4")
            if a.ndim == 1:
                c.attributes.new(m, "FLOAT", "CURVE").data.foreach_set("value", a)
            else:
                c.attributes.new(m, "FLOAT_VECTOR", "CURVE").data.foreach_set("vector", a.ravel())
        c.materials.append(mat)
        return self.link(bpy.data.objects.new(name, c), parent)

    def empty(self, name, M=None, parent=None):
        o = bpy.data.objects.new(name, None)
        if M is not None:
            o.matrix_local = Matrix([list(map(float, r)) for r in M])
        return self.link(o, parent)

    def many(self, name, protos, P, R, S, parent=None):
        """copies of a few meshes joined in one: protos [(V,F)], P (n,3), R (n,3,3), S (n,) -> V, F, which copy"""
        VV, FF, ID, b = [], [], [], 0
        k = np.arange(len(P)) % len(protos)
        for j, (v, f) in enumerate(protos):
            i = np.nonzero(k == j)[0]
            if not len(i):
                continue
            V = np.einsum("nij,vj->nvi", R[i], v) * S[i][:, None, None] + P[i][:, None]
            F = f[None] + (np.arange(len(i)) * len(v))[:, None, None] + b
            VV.append(V.reshape(-1, 3)); FF.append(F.reshape(-1, f.shape[1])); ID.append(np.repeat(i, len(v)))
            b += len(i) * len(v)
        return np.vstack(VV), np.vstack(FF), np.concatenate(ID)

    def lamp(self, name, pos, power, color, size, kind="AREA", look=None, spread=None, parent=None):
        self.lamps += 1
        l = bpy.data.lights.new(name, kind)
        l.energy, l.color = power, color
        if kind == "AREA":
            l.shape = "RECTANGLE" if isinstance(size, tuple) else "DISK"
            if isinstance(size, tuple):
                l.size, l.size_y = size
            else:
                l.size = size
            if spread:
                l.spread = np.radians(spread)
        elif kind == "SPOT":
            l.shadow_soft_size, l.spot_size, l.spot_blend = size, np.radians(spread or 45), .25
        else:
            l.shadow_soft_size = size
        o = bpy.data.objects.new(name, l)
        o.location = pos
        if look is not None:
            o.rotation_euler = (Vector(look) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
        o.visible_camera = False
        return self.link(o, parent)


# ------------------------------------------------------------ fur
def fur(room, name, R, N, T, L, base, tip, kids, spread, rad, mat, rng, k=6, clump=.65, lift=.55, sag=.12, wild=.18, sink=.004, grav=(0, 0, -1), parent=None, fly=.025):
    """tufts: every root R grows `kids` hairs that lean together. N out of the skin, T the way the coat lies, L length, base/tip colours"""
    n = len(R)
    L = np.broadcast_to(L, (n,)).astype(float)
    lift = np.broadcast_to(lift, (n,)).astype(float)[:, None]
    sag = np.broadcast_to(sag, (n,)).astype(float)[:, None]
    a = unit(np.cross(N, T))
    b = np.cross(a, N)
    low, low2 = noise(R, 9, 3)[:, None] * .22, noise(R, 8, 4)[:, None] * .16
    d1 = unit(N * (lift + .35) + T * .5 + a * low + rng.normal(0, wild * .5, (n, 3)))
    d2 = unit(N * lift + T + a * (low * 1.4) + N * low2 + rng.normal(0, wild, (n, 3)) + np.array(grav) * sag)
    m = n * kids
    rep = np.repeat(np.arange(n), kids)
    off = rng.normal(0, 1, (m, 2)) * (np.repeat(np.broadcast_to(spread, (n,)), kids))[:, None]
    O = a[rep] * off[:, :1] + b[rep] * off[:, 1:]
    ln = (L[rep] * rng.uniform(.62, 1.12, m) * (1 - .25 * (rng.uniform(0, 1, m) < .2)))[:, None]
    root = R[rep] - N[rep] * sink + O
    fl = (rng.uniform(0, 1, m) < fly)[:, None] * rng.normal(0, .30, (m, 3))
    D1, D2 = d1[rep] + rng.normal(0, .07, (m, 3)) + fl * .5, d2[rep] + rng.normal(0, .11, (m, 3)) + fl
    cl = clump * rng.uniform(.6, 1.15, m)[:, None]
    P = np.empty((m, k, 3), "f4")
    for i, u in enumerate(np.linspace(0, 1, k)):
        P[:, i] = root - O * (cl * u ** 1.2) + ln * (D1 * (2 * u * (1 - u) * .5) + D2 * u * u)
    r = np.asarray(rad) * np.interp(np.linspace(0, 1, k), [0, .25, .7, 1], [.8, 1, .72, .12])
    rr = r[None] * rng.uniform(.7, 1.25, (m, 1))
    vj = rng.uniform(.78, 1.22, (m, 1)) * np.repeat(rng.uniform(.82, 1.18, (n, 1)), kids, 0)
    B, Tp = np.broadcast_to(base, (n, 3))[rep] * vj, np.broadcast_to(tip, (n, 3))[rep] * vj
    return room.hair(name, P, rr, mat, dict(base=B, tip=Tp), parent)


def roots(V, F, n, rng, w=None):
    """n points spread over a mesh by area (times weight w per vertex): points, indices of the triangle corners, weights"""
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    A = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    if w is not None:
        A = A * w[F].mean(1)
    cs = np.cumsum(A)
    i = np.searchsorted(cs, rng.uniform(0, cs[-1], n)).clip(0, len(F) - 1)
    u, v = rng.uniform(0, 1, n), rng.uniform(0, 1, n)
    q = u + v > 1
    u[q], v[q] = 1 - u[q], 1 - v[q]
    B = np.stack([1 - u - v, u, v], 1)
    f = F[i]
    return np.einsum("nk,nkj->nj", B, V[f]), f, B


def at(f, B, X):
    X = np.asarray(X)
    return np.einsum("nk,nk->n", B, X[f]) if X.ndim == 1 else np.einsum("nk,nkj->nj", B, X[f])


# ------------------------------------------------------------ materials
class G:
    """short way to write node graphs. rest=True: patterns stick to the rest form (attribute `rest`), for skins that bend"""
    def __init__(self, name, rest=False):
        self.rest = rest
        self.m = bpy.data.materials.new(name)
        self.m.use_nodes = True
        if rest:
            self.m["rest"] = 1
        self.t = self.m.node_tree
        self.t.nodes.clear()
        self.o = self.t.nodes.new("ShaderNodeOutputMaterial")

    def put(self, sock, v):
        if v is None:
            return
        if isinstance(v, bpy.types.NodeSocket):
            self.t.links.new(v, sock)
        elif isinstance(v, (tuple, list, np.ndarray)):
            v = tuple(float(x) for x in v)
            sock.default_value = v + (1.,) if len(sock.default_value) == 4 and len(v) == 3 else v
        else:
            try:
                sock.default_value = v
            except TypeError:
                sock.default_value = (v,) * len(sock.default_value)

    def n(self, kind, props=None, out=0, **ins):
        x = self.t.nodes.new("ShaderNode" + kind)
        for k, v in (props or {}).items():
            setattr(x, k, v)
        for k, v in ins.items():
            k = k.replace("_", " ")
            s = x.inputs[int(k[1:])] if k[0] == "i" and k[1:].isdigit() else x.inputs[k]
            self.put(s, v)
        return x if out is None else x.outputs[out]

    def m_(self, op, a, b=0., c=0., clamp=False):
        return self.n("Math", dict(operation=op, use_clamp=clamp), i0=a, i1=b, i2=c)

    def mul(self, a, b): return self.m_("MULTIPLY", a, b)
    def add(self, a, b): return self.m_("ADD", a, b)
    def sub(self, a, b): return self.m_("SUBTRACT", a, b)

    def v(self, op, a, b=(0, 0, 0), s=1.):
        x = self.t.nodes.new("ShaderNodeVectorMath")
        x.operation = op
        self.put(x.inputs[0], a)
        self.put(x.inputs[1], b)
        if op == "SCALE":
            self.put(x.inputs["Scale"], s)
        return x.outputs[1 if op in ("LENGTH", "DOT_PRODUCT", "DISTANCE") else 0]

    def mix(self, f, a, b, mode="MIX"):
        x = self.t.nodes.new("ShaderNodeMix")
        x.data_type, x.blend_type = "RGBA", mode
        self.put(x.inputs[0], f); self.put(x.inputs[6], a); self.put(x.inputs[7], b)
        return x.outputs[2]

    def ramp(self, f, stops, mode="LINEAR"):
        x = self.t.nodes.new("ShaderNodeValToRGB")
        x.color_ramp.interpolation = mode
        e = x.color_ramp.elements
        while len(e) < len(stops):
            e.new(.5)
        for q, (p, c) in zip(e, stops):
            q.position = p
            q.color = (c, c, c, 1) if np.isscalar(c) else tuple(c) + (1,)
        self.put(x.inputs[0], f)
        return x.outputs[0]

    def rng(self, f, a, b, c=0., d=1.):
        return self.n("MapRange", dict(interpolation_type="SMOOTHSTEP"), i0=f, i1=a, i2=b, i3=c, i4=d)

    def noise(self, p, f, detail=3., rough=.55, dist=0., color=False):
        return self.n("TexNoise", out=1 if color else 0, Vector=p, Scale=f, Detail=detail, Roughness=rough, Distortion=dist)

    def voro(self, p, f, feature="F1", out=0, rand=1.):
        return self.n("TexVoronoi", dict(feature=feature), out=out, Vector=p, Scale=f, Randomness=rand)

    def obj(self): return self.n("Attribute", dict(attribute_name="rest"), out=1) if self.rest else self.n("TexCoord", out=3)

    def val(self, name, v):
        """a number that is changed later: material.node_tree.nodes[name].outputs[0].default_value"""
        n = self.t.nodes.new("ShaderNodeValue")
        n.name = name
        n.outputs[0].default_value = v
        return n.outputs[0]
    def uv(self): return self.n("TexCoord", out=2)
    def attr(self, name, out=2): return self.n("Attribute", dict(attribute_name=name), out=out)
    def xyz(self, v): return self.n("SeparateXYZ", out=None, i0=v).outputs
    def comb(self, a, b, c): return self.n("CombineXYZ", i0=a, i1=b, i2=c)
    def scale(self, p, s): return self.v("MULTIPLY", p, s if hasattr(s, "__len__") else (s, s, s))

    def bump(self, h, dist, strength=1., normal=None):
        x = self.n("Bump", out=None, Height=h, Distance=dist, Strength=strength)
        if normal is not None:
            self.put(x.inputs["Normal"], normal)
        return x.outputs[0]

    def bsdf(self, **k):
        return self.n("BsdfPrincipled", **k)

    def out(self, s, disp=None, vol=None):
        self.t.links.new(s, self.o.inputs[0])
        if vol is not None:
            self.t.links.new(vol, self.o.inputs[1])
        return self.m


def m_fur(name="fur", rough=.38, radial=.55, dark=(.45, .38, .34)):
    g = G(name)
    s = g.n("HairInfo", out=None).outputs["Intercept"]
    c = g.mix(g.rng(s, .15, .95), g.attr("base", 1), g.attr("tip", 1))
    c = g.mix(g.rng(s, .0, .30, .55, 0.), c, g.mix(1., c, dark, "MULTIPLY"))
    return g.out(g.n("BsdfHairPrincipled", dict(model="CHIANG", parametrization="COLOR"), Color=c, Roughness=rough, Radial_Roughness=radial, Random_Roughness=.3, IOR=1.5))


def m_plain(name, col, rough=.5, metal=0., **k):
    g = G(name)
    return g.out(g.bsdf(Base_Color=col, Roughness=rough, Metallic=metal, **k))


def m_wood(name, dark=(.055, .030, .017), light=(.23, .135, .072), grey=0., wear=.3, axis=0, rough=.62, scale=1.):
    """sawn wood: grain runs along uv.x of the bags; tone shifts each board"""
    g = G(name)
    p, tone = g.obj(), g.attr("tone")
    u = g.xyz(g.uv())
    q = g.comb(g.mul(u[0], 1.0), g.add(g.mul(u[1], 1.), g.mul(tone, 7.3)), g.mul(tone, 11.7))
    warp = g.noise(g.scale(q, (2.2, 9, 1)), 1.6 * scale, 3, .5)
    r = g.noise(g.scale(q, (1.1, 34, 1)), 2.0 * scale, 5, .62, 1.2)
    ring = g.noise(g.comb(g.mul(u[0], .5), g.add(g.mul(u[1], 26 * scale), g.mul(warp, 1.5)), tone), 1.9, 2, .5)
    fine = g.noise(g.scale(q, (9, 420, 1)), 1.0 * scale, 3, .6)
    mid = g.noise(g.scale(q, (3.2, 150, 1)), 1.0 * scale, 4, .65, .4)
    kn = g.voro(g.scale(q, (1.7, 6.5, 1)), 1.)                                 # knots and long cracks
    knot = g.mul(g.rng(kn, .27, .15), g.rng(g.noise(g.scale(q, (1.7, 6.5, 1)), .9, 2), .50, .58))
    crk = g.mul(g.rng(g.noise(g.scale(q, (1.3, 95, 1)), 1.0 * scale, 2, .5), .615, .645), g.rng(g.noise(g.scale(q, (2.5, 5, 1)), 1.3, 2), .50, .60))
    c = g.mix(g.rng(g.add(g.add(g.mul(r, .38), g.mul(ring, .34)), g.mul(mid, .28)), .36, .64), dark, light)
    c = g.mix(g.mul(g.rng(mid, .48, .66), .55), c, g.mix(1., c, (.46, .40, .36), "MULTIPLY"))
    c = g.mix(g.mul(knot, .85), c, g.mix(g.rng(kn, .05, .20), (.012, .008, .005), dark))
    c = g.mix(crk, c, (.006, .004, .003))
    c = g.mix(g.mul(g.rng(fine, .5, .72), .5), c, g.mix(1., c, (.42, .36, .32), "MULTIPLY"))
    c = g.mix(g.rng(g.n("TexWhiteNoise", dict(noise_dimensions="1D"), W=tone), 0, 1, .0, .55), c, g.mix(1., c, (.55, .50, .47), "MULTIPLY"))
    if grey:
        c = g.mix(grey, c, g.mix(g.rng(r, .3, .7), (.10, .095, .085), (.32, .30, .27)))
    c = g.mix(g.mul(g.rng(g.noise(p, 3.5, 4, .6), .52, .72), .55), c, g.mix(1., c, (.30, .26, .24), "MULTIPLY"))
    h = g.sub(g.add(g.add(g.mul(fine, .25), g.mul(r, .4)), g.mul(mid, .5)), g.mul(crk, 1.2))
    ro = g.add(g.mul(g.noise(p, 11, 4), .3), rough - .15)
    return g.out(g.bsdf(Base_Color=c, Roughness=ro, Specular_IOR_Level=.35, Normal=g.bump(h, .0018, .9)))


def rope(b, p, r, tone=.3, strands=3, pitch=7.):
    """a laid rope: strands that wind round each other"""
    p = resample(np.asarray(p, float), max(12, int(np.linalg.norm(np.diff(np.asarray(p, float), axis=0), axis=1).sum() / (r * pitch) * 12)))
    t, s, u = frames(p)
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    for i in range(strands):
        a = L / (r * pitch) * 6.2832 + i * 6.2832 / strands
        b.tube(p + r * .52 * (np.cos(a)[:, None] * s + np.sin(a)[:, None] * u), r * .56, 8, tone + .1 * i)


def seat_eyes(room, name, V, N, wish, r, mat, skin, up, look, sink=.45, half=.35, exact=None):
    """balls that sit in the skin nearest to the wished places, with an upper and a lower lid of skin. half: how far the lids close (0..1)"""
    b, l, parts_ = Bag(), Bag(), []
    for w in wish:
        w = np.asarray(w, float)
        if exact is not None:                                              # the place is known: only turn the lids
            V, N, sink = np.array([w]), np.array([exact(w)]), 0.
        i = np.argmin(((V - w) ** 2).sum(1))
        k = ((V - V[i]) ** 2).sum(1) < (r * 1.3) ** 2
        n = unit(N[k].mean(0))
        c = V[i] - n * r * sink
        b.add(*ball(c, r, 26, 36))
        f = unit(n * .8 + np.asarray(look, float) * .2)
        x = unit(np.cross(up, f)); z = np.cross(f, x)
        R = np.stack([f, x, z], 1)
        for sg, h in ((1, half), (-1, half * .55)):                        # each lid: a shell round the ball, cut by a plane through its corners
            VV, F = ball((0, 0, 0), r * 1.13, 28, 40)
            tilt = VV[:, 2] * sg + VV[:, 0] * (h - 1) * 1.0
            keep = (tilt > .0) & (VV[:, 0] > -r * .3)
            kf = keep[F].all(1)
            a_, q_ = compact(VV, F[kf])
            parts_.append((l.n, l.n + len(a_), c, x, sg))
            l.add(a_ @ R.T + c, q_)
    b.done(room, name, mat)
    l.done(room, name + " lids", skin)

    def blink(P, k):
        """k 0..1 closes the lids; P the points of the lids at rest"""
        P = P.copy()
        for i0, i1, c, x, sg in parts_:
            P[i0:i1] = (P[i0:i1] - c) @ rot(x, k * (62 if sg > 0 else -16)).T + c
        return P
    return blink


# ------------------------------------------------------------ laptop: hinge object LID, screen
def mist(room, name, y, x0, x1, z0, z1, amount=.25, col=(.85, .92, 1.), f=1.6, seed=0, tilt=0., low=0., puff=False):
    """a thin veil of snow or steam: a sheet that catches the real light and lets most of the view through. low > 0: thicker near the floor"""
    g = G(name)
    p, uv = g.obj(), g.xyz(g.uv())
    n = g.noise(g.v("ADD", p, g.comb(seed * 3.7, seed * 1.3, g.val("DRIFT", 0.))), f, 5, .55, .6)
    e = g.mul(g.mul(g.rng(uv[0], 0, .22), g.rng(uv[0], 1, .78)), g.mul(g.rng(uv[1], 0, .12), g.rng(uv[1], 1, .75)))
    if puff:                                                               # a cloud without edges
        dx, dz = g.sub(g.mul(uv[0], 2.), 1.), g.sub(g.mul(uv[1], 2.), 1.)
        r_ = g.m_("SQRT", g.add(g.mul(dx, dx), g.mul(dz, dz)))
        e = g.rng(g.add(r_, g.mul(g.sub(n, .5), 1.1)), .95, .10)
        e = g.mul(e, g.mul(e, g.rng(r_, 1., .75)))
    a = g.mul(g.mul(g.rng(n, .25, .75, .35, 1.), e), g.val("AMOUNT", amount))
    if low:
        a = g.mul(a, g.rng(uv[1], .9, .0, 1 - low, 1.))
    s = g.n("MixShader", i0=.5, i1=g.n("BsdfDiffuse", Color=col), i2=g.n("BsdfTranslucent", Color=col))
    m = g.out(g.n("MixShader", i0=a, i1=g.n("BsdfTransparent"), i2=s))
    return room.mesh(name, [(x0, y + tilt, z0), (x1, y + tilt, z0), (x1, y - tilt, z1), (x0, y - tilt, z1)], [[0, 1, 2, 3]], m, [(0, 0), (1, 0), (1, 1), (0, 1)], None, False)


def slit(room, lamp, target, along, half, dist=.05):
    """two black cards in front of a small lamp leave a stripe of light of +-half degrees round the plane through `along`"""
    lamp, d = np.asarray(lamp, float), unit(np.asarray(target, float) - lamp)
    a = unit(np.asarray(along, float) - d * np.dot(along, d))
    b = np.cross(d, a)
    g, big = dist * np.tan(np.radians(half)), dist * 1.35
    c = lamp + d * dist
    V, F = [], []
    for s in (-1, 1):
        n = len(V)
        V += [c - a * big + b * s * g, c + a * big + b * s * g, c + a * big + b * s * big, c - a * big + b * s * big]
        F.append([n, n + 1, n + 2, n + 3])
    o = room.mesh("shade cards", V, F, m_plain("black card", (0, 0, 0), 1.), None, None, False)
    o.visible_camera = o.visible_glossy = False
    return o


class Laptop:
    """own frame: hinge on the X axis, the keys towards -Y, the screen stands up +Z and leans back by `lean`. yaw turns it about Z: 0 = the screen looks to -Y (the camera),
    positive = it looks to the left (-X). upside turns it head down (hangs from the ceiling)."""
    def __init__(self, room, pos, yaw, lean=16, w=.60, d=.38, h=.40, upside=False):
        self.room, self.w, self.d, self.h = room, w, d, h
        R = rot((0, 0, 1), -yaw)
        if upside:
            R = R @ rot((0, 1, 0), 180)
        self.R, self.p = R, np.asarray(pos, float)
        M = np.eye(4)
        M[:3, :3], M[:3, 3] = R, self.p
        self.base = room.empty("LAPTOP", M)
        L = np.eye(4)
        L[:3, :3] = rot((1, 0, 0), -lean)
        self.M = Matrix([list(map(float, r)) for r in M])
        self.lid, self.lean = room.empty("LID", M @ L), lean             # turns about its X axis: -lean open, +90 shut. No parent: tidy() in src/wall looks only one level up and would press a shut lid flat
        self.Rl = R @ L[:3, :3]

    def world(self, q, lid=False):
        return np.asarray(q, float) @ (self.Rl if lid else self.R).T + self.p

    def screen(self, seed, t, mx=.03, z0=.05, z1=None, y=-.012, strength=2.5, tint=(1, 1, 1), scene=None):
        """the app from src/wall/screen.py; it is a sampled light by itself, no lamp needed. Made anew when its picture changes (a letter, the click, the lid)"""
        from wall import screen as ws
        z1 = z1 or self.h - .03
        a = self.w / 2 - mx
        P = self.world([(-a, y, z0), (a, y, z0), (a, y, z1), (-a, y, z1)], True)
        s = seed + 100 * self.room.seed
        self.clock = Clock(s)
        self.shown, self.ob = None, None

        def f(t):
            u = self.clock.own(t)
            key = (ws.typed(u, s), u >= CLICK, CLICK <= u < CLICK + .13, self.clock.lid(t) < 1)
            if key != self.shown:
                k = 1.0
                if self.ob is not None:
                    old, me = self.ob.data.materials[0], self.ob.data
                    k = old.get("gain", 1.0)                                    # what the wall did to its strength
                    bpy.data.objects.remove(self.ob); bpy.data.meshes.remove(me); bpy.data.materials.remove(old)
                self.pose(None)
                self.ob = ws.add(self.room.c, P, s, u, strength=strength * k, parent=self.lid, tint=tint, scene=scene)
                if k != 1:
                    self.ob.data.materials[0]["gain"] = k
                self.shown = key
            self.pose(t)
        self.room.on(f)
        return self.clock

    def pose(self, t):
        """hinge at second t: open, or shut from about 21.75 on. None = as it was built"""
        k = 0 if t is None else self.clock.lid(t)
        self.lid.matrix_basis = self.M @ Matrix.Rotation(np.radians(-self.lean + (90 + self.lean) * k), 4, "X")

    def edge(self, t, x, z=None, y=0.):
        """where the point x (from the middle), z (up the lid) of the lid is in the room at second t"""
        k = self.clock.lid(t)
        return self.R @ (rot((1, 0, 0), -self.lean + (90 + self.lean) * k) @ np.array([x, y, self.h if z is None else z])) + self.p

    def keys(self, rows=4, cols=11, w=None, y0=None, y1=None, z=.0, size=.8):
        """places of keys: (n,3) in the frame of the base, and the pitch"""
        w = w or self.w * .86
        y0, y1 = y0 or -self.d * .16, y1 or -self.d * .62
        px, py = w / cols, (y0 - y1) / rows
        P = [((c + .5) * px - w / 2 + (.25 * px if r % 2 else 0), y0 - (r + .5) * py, z) for r in range(rows) for c in range(cols - (r % 2))]
        return np.array(P), px, py


# ------------------------------------------------------------ nesting dolls
def dolls(room, places, sizes, base, face, dress, accent, owner=None, R=None, parent=None):
    """places (n,3) feet of the dolls, sizes heights. Colours linear. owner(u, v) -> (mask, colour) list paints the largest doll; u -1..1 round it (0 = front), v 0..1 up"""
    g = G("dolls " + room.name)
    c = g.n("VertexColor", dict(layer_name="paint"))
    k = g.noise(g.obj(), 90, 3)
    c = g.mix(g.mul(g.rng(k, .56, .72), .35), c, (.16, .09, .05))
    mat = g.out(g.bsdf(Base_Color=c, Roughness=g.rng(k, .3, .7, .28, .5), Coat_Weight=.35, Coat_Roughness=.18))
    prof = np.array([(.0, 0), (.20, 0), (.225, .012), (.255, .10), (.275, .22), (.27, .34), (.245, .46), (.205, .56), (.175, .63), (.17, .68), (.185, .75), (.19, .82), (.175, .89), (.135, .95), (.07, .985), (.0, 1.)])
    n = 80
    for i, (p, s) in enumerate(zip(places, sizes)):
        pr = resample(catmull(prof, 8), 72)
        b = Bag()
        b.lathe(pr, k=n)
        V = b.V[0] * s
        u = np.tile((np.arange(n) / n * 2 + .5 + 1) % 2 - 1, len(pr))      # 0 where the doll looks to -Y
        v = np.repeat(pr[:, 1], n)
        rr = np.random.default_rng(i * 7 + room.seed)
        col = np.tile(np.array(dress if i % 2 == 0 else accent, float), (len(V), 1))
        q = np.stack([np.cos(u * np.pi), np.sin(u * np.pi), v * 2], 1)
        col *= (1 + .18 * noise(q * (1, 1, 6), 4, i))[:, None]

        def lay(m, cc):
            m = np.clip(m, 0, 1)[:, None]
            col[:] = col * (1 - m) + np.array(cc) * m
        lay(smooth(v, .615, .635) * 1., np.array(accent if i % 2 == 0 else dress) * .9)      # kerchief
        fc = np.hypot(u / .30, (v - .79) / .115)
        lay(smooth(fc, 1.05, .95), face)
        lay(smooth(np.abs(v - .30), .012, .006), base)
        lay(smooth(np.abs(v - .10), .012, .006), base)
        for a in range(6):                                                  # flowers on the belly
            lay(smooth(np.hypot((u - .10 * np.cos(a * 1.047)) * .85, v - .45 - .055 * np.sin(a * 1.047)), .040, .028), base)
        if i == len(sizes) - 1 and owner:
            for m, cc in owner(u, v):
                lay(m, cc)
        else:
            for sx in (-1, 1):
                lay(smooth(np.hypot((u - .11 * sx) * .85, v - .80), .026, .016), (.02, .015, .012))
        Rz = rot((0, 0, 1), rr.uniform(-25, 25))
        V = V @ Rz.T
        if R is not None:
            V = V @ np.asarray(R).T
        ob = room.mesh(f"doll {i}", V + np.asarray(p), b.F[0], mat, None, None, True, parent)
        a = ob.data.color_attributes.new("paint", "FLOAT_COLOR", "POINT")
        a.data.foreach_set("color", np.concatenate([col, np.ones((len(col), 1))], 1).astype("f4").ravel())


def compact(V, F):
    """drops points that no face uses"""
    use = np.unique(F)
    new = np.full(len(V), -1)
    new[use] = np.arange(len(use))
    return V[use], new[F]


def rock_protos(rng, n=8, planes=14, sub=6):
    """small broken stones: a cube sphere cut by random planes"""
    out = []
    for _ in range(n):
        V, F = ball((0, 0, 0), 1, 9, 12)
        d = unit(rng.normal(0, 1, (planes, 3)))
        h = rng.uniform(.62, .95, planes)
        t = np.min(np.where((V @ d.T) > 1e-3, h / np.maximum(V @ d.T, 1e-3), 9), 1)
        V = V * np.minimum(t, 1.1)[:, None] * rng.uniform(.65, 1.2, 3)
        out.append((V, F))
    return out


def rand_rot(rng, n, tilt=None):
    """random turning matrices; tilt in degrees keeps them roughly upright"""
    if tilt is None:
        q = unit(rng.normal(0, 1, (n, 4)))
        w, x, y, z = q.T
        return np.stack([1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w), 2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w), 2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)], 1).reshape(n, 3, 3)
    return np.array([rot(rng.normal(0, 1, 3), rng.normal(0, tilt)) @ rot((0, 0, 1), rng.uniform(0, 360)) for _ in range(n)])
