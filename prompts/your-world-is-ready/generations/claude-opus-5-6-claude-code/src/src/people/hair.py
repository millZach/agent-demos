"""Single hairs for the people near the camera. The smooth mass of wear.hairmass stays as the inside; on it lie strands that run from the crown down along the mass,
lift off a little and end at different lengths. They are bound to the points of the mass, so they move with the stored person.
Pixels are 4-6 mm wide where people stand, so a strand is a lock of a few hairs (radius .4 mm) and not a single one."""
import bpy
import numpy as np
from mathutils.kdtree import KDTree

from people import cast, person, stuff

_c = {}
TAKE = [None]                                                    # people/joined.py: takes the strands instead of having an object made for every head


class Tree:
    """nearest points; Blender's Python has no scipy"""

    def __init__(self, V):
        self.t = KDTree(len(V))
        for i, v in enumerate(V.tolist()):
            self.t.insert(v, i)
        self.t.balance()

    def query(self, P):
        f = self.t.find
        return None, np.fromiter((f(p)[1] for p in P.tolist()), int, len(P))


#            length, lift of the tip, how wild, strands
KIND = dict(short=(.040, .007, .30, 5200), crop=(.014, .004, .35, 5200), side=(.055, .009, .22, 5200), bob=(.120, .006, .12, 6500), long=(.200, .008, .13, 8000), wet=(.200, .003, .08, 5000), pony=(.120, .004, .08, 6000), bun=(.090, .004, .10, 5000),
            topbun=(.090, .004, .10, 5000), curly=(.045, .016, .9, 6500), afro=(.030, .014, 1.2, 7000), grey=(.110, .007, .16, 6500), braid=(.070, .005, .14, 5500), balding=(.022, .005, .35, 3000))
K = 7


def grow(A, kind):
    """rest pose: which point of the mass each strand point belongs to, and its offset"""
    L, lift, wild, n = KIND[kind]
    pid = A["pid"]
    idx = np.where(pid == person.HAIR)[0]
    if len(idx) < 50:
        return None
    V = A["rest"][idx].astype(float)
    back = -np.ones(len(pid), int)
    back[idx] = np.arange(len(idx))
    q = A["q"]
    q = back[q[(back[q] >= 0).all(1)]]
    a, b, c = V[q[:, 0]], V[q[:, 1]], V[q[:, 2]]
    fn = np.cross(b - a, c - a)
    fn2 = np.cross(c - a, V[q[:, 3]] - a)
    ar = np.linalg.norm(fn, axis=1) + np.linalg.norm(fn2, axis=1)
    N = np.zeros_like(V)
    for j in range(4):
        np.add.at(N, q[:, j], fn + fn2)
    N /= np.linalg.norm(N, axis=1)[:, None] + 1e-9
    r = np.random.default_rng(len(idx))
    f = r.choice(len(q), n, p=ar / ar.sum())
    w = r.dirichlet((1, 1, 1, 1), n)
    P = np.einsum("nj,njk->nk", w, V[q[f]])
    top = V[:, 2].max()
    hi = V[V[:, 2] > top - .10]
    mid = np.array([hi[:, 0].mean(), hi[:, 1].mean(), top - .09])
    crown = np.array([mid[0] + .008, mid[1] - .040, top + .01])           # whorl at the back of the crown
    front = V[:, 1].max()
    if kind in ("pony", "bun"):                                         # combed to the knot at the back
        knot = np.array([mid[0], V[(V[:, 2] > top - .13), 1].min() + .02, top - .075])
    elif kind == "topbun":
        knot = np.array([mid[0], mid[1] - .03, top])
    else:
        knot = None
    T = Tree(V)
    own = r.normal(0, wild, (n, 3))
    cl = r.normal(0, wild * .8, (260, 3))                                # locks that hold together
    lk = Tree(P[r.choice(n, 260, replace=False)]).query(P)[1]
    own = own * .55 + cl[lk]
    ln = L * r.uniform(.55, 1.15, n) / (K - 1)
    out = np.zeros((n, K, 3))
    who = np.zeros((n, K), int)
    d0 = None
    for k in range(K):
        _, i = T.query(P)
        nn = N[i]
        h = .0006 + (lift * r.uniform(.2, 1.3, n) if k == 0 else 0) * 0
        # hold on to the surface: distance along the normal is set to what the strand should have here
        s = k / (K - 1)
        if k == 0:
            tip = lift * r.uniform(.1, 1.0, n) ** 1.6
        want = .0008 + tip * s ** 1.7
        dist = ((P - V[i]) * nn).sum(1)
        near = np.linalg.norm(P - V[i], axis=1) < .02
        P = np.where(near[:, None], P + nn * (want - dist)[:, None], P)
        out[:, k], who[:, k] = P, i
        # direction
        d = P - crown
        d[:, 2] = np.minimum(d[:, 2], 0) * 1.6 - .25 * np.linalg.norm(d[:, :2], axis=1)
        if kind in ("side", "short"):                                    # parted and brushed over the forehead
            m = np.clip((P[:, 1] - mid[1]) / .06, 0, 1) * np.clip((P[:, 2] - top + .07) / .04, 0, 1)
            d = d / (np.linalg.norm(d, axis=1)[:, None] + 1e-9)
            d = d * (1 - m[:, None]) + np.array([.95, .45, -.1]) * m[:, None]
        if knot is not None:
            e = knot - P
            m = np.clip((np.linalg.norm(e, axis=1) - .03) / .03, 0, 1)[:, None]
            m = m * (P[:, 2] > knot[2] - .11)[:, None]
            d = d / (np.linalg.norm(d, axis=1)[:, None] + 1e-9)
            d = d * (1 - m) + m * e / (np.linalg.norm(e, axis=1)[:, None] + 1e-9)
        if kind == "afro":
            d = nn + 0
        d = d / (np.linalg.norm(d, axis=1)[:, None] + 1e-9) + own * (1 + .6 * s)
        if kind in ("curly", "afro"):                                    # rings
            ph = r.uniform(0, 6.3, n) if k == 0 else ph + 1.9
            u = np.cross(nn, d)
            d = d + (u * np.cos(ph)[:, None] + nn * np.sin(ph)[:, None]) * 1.1
        flat = (d * nn).sum(1)[:, None] * nn
        d = np.where(near[:, None], d - flat * (.95 if kind not in ("curly", "afro") else .3), d + np.array([0, 0, -.8]))
        d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9
        if d0 is not None:
            d = d * .65 + d0 * .35
        d0 = d
        P = P + d * ln[:, None]
    return dict(idx=idx[who], off=(out - V[who]).astype("f4"), root=idx[who[:, 0]])


def material():
    if "m" in _c:
        try:
            _c["m"].name
            return _c["m"]
        except ReferenceError:
            pass
    g = stuff.N("HAIR")
    c = g.attr("tone").outputs["Color"]
    i = g.n("HairInfo")
    v = g.math("ADD", .60, g.math("MULTIPLY", i.outputs["Random"], .95))
    c2 = g.n("VectorMath", dict(operation="SCALE"), i0=c)
    g.t.links.new(v, c2.inputs["Scale"])
    b = g.n("BsdfHairPrincipled", dict(model="CHIANG", parametrization="COLOR"), Color=c2.outputs[0], Roughness=.32, Radial_Roughness=.42)
    _c["m"] = g.done(b.outputs[0])
    return _c["m"]


def put(sc, A, V, col, ob, mirror=False):
    """A stored person, V its points at this moment (as drawn, scaled), col the colours used, ob the object it hangs on"""
    i = A["id"]
    c = cast.BY[i]
    on = {x[0] for x in c.get("on", [])}
    if not c.get("hair") or on & {"hood", "furhood", "hijab", "headscarf", "turban"} or on & {"beanie", "bobble", "slouch", "cap", "capback"} and c["hair"] not in ("long", "bob", "wet", "curly", "afro"):
        return None
    if i not in _c:
        _c[i] = grow(A, c["hair"])
    G = _c[i]
    if G is None:
        return None
    # turn of the head from the points of the hair themselves
    r = np.unique(G["root"])
    a, b = A["rest"][r].astype(float), V[r].astype(float)
    if mirror:
        b = b * (-1, 1, 1)
    a, b0 = a - a.mean(0), b - b.mean(0)
    U, _, W = np.linalg.svd(a.T @ b0)
    R = (U @ np.diag([1, 1, np.sign(np.linalg.det(U @ W))]) @ W).T
    X = (V[G["idx"]] * ((-1, 1, 1) if mirror else (1, 1, 1))) + G["off"] @ R.T
    if mirror:
        X = X * (-1, 1, 1)
    n = len(X)
    hc = bpy.data.hair_curves.new(f"H_{i}")
    hc.add_curves([K] * n)
    hc.attributes["position"].data.foreach_set("vector", X.astype("f4").ravel())
    rad = hc.attributes.get("radius") or hc.attributes.new("radius", "FLOAT", "POINT")
    rad.data.foreach_set("value", np.tile(np.array([.00050, .00050, .00048, .00044, .00038, .00028, .00012]), n).astype("f4"))
    t = hc.attributes.new("tone", "FLOAT_COLOR", "CURVE")
    t.data.foreach_set("color", np.concatenate([np.clip(col[G["root"], :3], .002, .9), np.ones((n, 1))], 1).astype("f4").ravel())
    hc.materials.append(material())
    o = bpy.data.objects.new(hc.name, hc)
    o.location, o.rotation_euler = ob.location, ob.rotation_euler
    sc.collection.objects.link(o)
    return o


def grown(sc, A, f, col, ob, scale=1.0, mirror=False, tint=None, level=0):
    """strands of the second crowd (crowd2/hair2.py): lie ready in the rest pose, head, neck and chest move them"""
    k = f"h{level}"
    if k + "P" not in A:
        return None
    P, r, c, W = (A[k + x] for x in ("P", "r", "col", "W"))
    n, m = P.shape[:2]
    F = A["frames"]
    a = int(np.floor(f))
    w = f - a
    g = lambda i: A["Mh"][i % F if bool(A["loop"]) else min(i, F - 1)]
    M = g(a) * (1 - w) + g(a + 1) * w
    X = np.einsum("jab,smb,smj->sma", M[:, :, :3], P, W, optimize=True) + np.einsum("ja,smj->sma", M[:, :, 3], W)
    X = X * scale
    if mirror:
        X = X * (-1, 1, 1)
    if c.ndim == 3:
        c = c[:, m // 2]
    if tint is not None:                                              # same factor as the mass under it
        q = np.flatnonzero(A["pid"] == 1)
        if len(q):
            c = np.clip(c * np.median(col[q, :3], 0) / np.maximum(np.median(A["col"][q, :3], 0), .003), .002, .8)
    if TAKE[0]:
        return TAKE[0](X, np.broadcast_to(r if r.ndim == 2 else r[:, None], (n, m)), c)
    hc = bpy.data.hair_curves.new(f"H_{A['id']}")
    hc.add_curves([m] * n)
    hc.attributes["position"].data.foreach_set("vector", X.astype("f4").ravel())
    rad = hc.attributes.get("radius") or hc.attributes.new("radius", "FLOAT", "POINT")
    rad.data.foreach_set("value", np.broadcast_to(r if r.ndim == 2 else r[:, None], (n, m)).astype("f4").ravel())
    t = hc.attributes.new("col", "FLOAT_COLOR", "CURVE")
    t.data.foreach_set("color", np.concatenate([c[:, :3], np.ones((n, 1))], 1).astype("f4").ravel())
    hc.materials.append(stuff.mat("hair2_strand"))
    o = bpy.data.objects.new(hc.name, hc)
    o.location, o.rotation_euler = ob.location, ob.rotation_euler
    sc.collection.objects.link(o)
    return o
