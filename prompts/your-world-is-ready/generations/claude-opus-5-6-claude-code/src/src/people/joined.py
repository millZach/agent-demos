"""joined.py: many people of the crowd as a few large nets instead of one net each (film only).
For every single net the card builds a search tree of its own, one after the other, 1 to 4 ms each, however small it is; 449 bodies and 240 heads of hair were most of what a picture cost.
Between begin() and end() stuff.put makes nobody, it only hands over the points; moving.add(L) then calls build(L), which puts them together, 48 at a time, place and turn worked into the points.
The materials stay the same ones. What belonged to a single person (seed of the shoes, collar of the old coats) lies in the points now."""
import math

import bpy
import numpy as np

PARTS = {}                                                       # name of the empty net that stuff.put got -> what would have been in it
_keep, _geo = {}, {}
MOST, HEADS = 700000, 48                                         # points and people in one net


def begin():
    from people import hair, stuff
    if _keep:
        return

    def mesh(name, V, Q, mats, mi, attrs, uv=None):
        me = bpy.data.meshes.new(name)
        PARTS[me.name] = dict(V=np.asarray(V, "f4"), Q=np.asarray(Q, "i4"), mats=mats, mi=np.asarray(mi, "i4"), attrs=attrs)
        return me

    _keep.update(mesh=stuff.mesh, velocity=stuff.velocity)
    stuff.mesh = mesh
    stuff.velocity = lambda me, v: None if me.name in PARTS else _keep["velocity"](me, v)          # the empty net has no points; the large one gets its speed in Net.write
    hair.TAKE[0] = lambda X, r, c: dict(X=X.astype("f4"), r=r.astype("f4"), c=c.astype("f4"))


def end():
    from people import hair, stuff
    stuff.mesh, stuff.velocity = _keep.pop("mesh"), _keep.pop("velocity")
    hair.TAKE[0] = None


def _own(m):
    """a material that asks the object for a number asks the points instead"""
    q = [n for n in m.node_tree.nodes if n.type == "ATTRIBUTE" and n.attribute_type == "OBJECT"]
    if not q:
        return m
    if m.name not in _geo:
        c = _geo[m.name] = m.copy()
        for n in c.node_tree.nodes:
            if n.type == "ATTRIBUTE" and n.attribute_type == "OBJECT":
                n.attribute_type = "GEOMETRY"
        c.cycles.emission_sampling = m.cycles.emission_sampling
    return _geo[m.name]


class Net:
    def __init__(s, sc, L, name):
        from people import stuff
        s.L, s.at, n = L, [], 0
        Q, MI, mats, at = [], [], [], {}
        for o in L:
            p = PARTS[o.ob.data.name]
            s.at.append((n, n + len(p["V"])))
            Q.append(p["Q"] + n)
            for m in p["mats"]:
                if m.name not in at:
                    at[m.name] = len(mats)
                    mats.append(_own(m))
            MI.append(np.array([at[m.name] for m in p["mats"]], "i4")[p["mi"]])
            n += len(p["V"])
        s.n = n
        cat = lambda k: np.concatenate([np.asarray(PARTS[o.ob.data.name]["attrs"][k][1], "f4") for o in L])
        me = stuff.mesh(name, np.zeros((n, 3), "f4"), np.concatenate(Q), mats, np.concatenate(MI), {k: (PARTS[L[0].ob.data.name]["attrs"][k][0], cat(k)) for k in ("col", "rest", "uv2")})
        used = {q.attribute_name for m in mats for q in m.node_tree.nodes if q.type == "ATTRIBUTE" and q.attribute_type == "GEOMETRY"}
        for k, w in (("seed", 1), ("wet", 1), ("lapon", 1), ("lapz", 1), ("lap", 3)):
            if k in used:
                v = np.zeros((n, w), "f4")
                for o, (a, b) in zip(L, s.at):
                    if k in o.ob:
                        v[a:b] = np.array(o.ob[k], "f4")
                me.attributes.new(k, "FLOAT" if w == 1 else "FLOAT_VECTOR", "POINT").data.foreach_set("value" if w == 1 else "vector", v.ravel())
        s.ob = bpy.data.objects.new(name, me)
        sc.collection.objects.link(s.ob)
        s.hair, H = None, [(k, o.hair) for k, o in enumerate(L) if o.hair is not None]
        if H:
            hc = bpy.data.hair_curves.new("H_" + name)
            hc.add_curves([m for _, h in H for m in [h["X"].shape[1]] * len(h["X"])])
            s.hat, m = {}, 0
            for k, h in H:
                q = h["X"].shape[0] * h["X"].shape[1]
                s.hat[k] = (m, m + q)
                m += q
            s.m = m
            rad = hc.attributes.get("radius") or hc.attributes.new("radius", "FLOAT", "POINT")
            rad.data.foreach_set("value", np.concatenate([h["r"].ravel() for _, h in H]))
            c = np.concatenate([h["c"][:, :3] for _, h in H])
            hc.attributes.new("col", "FLOAT_COLOR", "CURVE").data.foreach_set("color", np.concatenate([c, np.ones((len(c), 1), "f4")], 1).ravel())
            hc.materials.append(stuff.mat("hair2_strand"))
            s.hair = bpy.data.objects.new(hc.name, hc)
            sc.collection.objects.link(s.hair)

    def write(s, t, pool):
        from common import move
        P, V = np.empty((s.n, 3), "f4"), np.empty((s.n, 3), "f4")
        if s.hair is not None:
            HP, HV = np.empty((s.m, 3), "f4"), np.empty((s.m, 3), "f4")

        def one(k):
            r = s.L[k].at(t)
            x, y, z, h = r[-1]
            c, q = math.cos(math.radians(h)), math.sin(math.radians(h))
            M, o = np.array([[c, q, 0], [-q, c, 0], [0, 0, 1]], "f4"), np.array([x, y, z], "f4")
            a, b = s.at[k]
            np.add(r[0] @ M, o, out=P[a:b])
            V[a:b] = r[1] @ M
            if len(r) == 5:
                a, b = s.hat[k]
                np.add(r[2] @ M, o, out=HP[a:b])
                HV[a:b] = r[3] @ M
        list(pool.map(one, range(len(s.L))))
        move._write(s.ob, P, V)
        if s.hair is not None:
            move._write(s.hair, HP, HV)


def build(L):
    """-> (large nets, those of L that stay by themselves)"""
    own = [o for o in L if o.ob.data.name not in PARTS]
    some = [o for o in L if o.ob.data.name in PARTS]
    if not some:
        return [], own
    sc = bpy.context.scene
    nets, now, n = [], [], 0
    size = lambda o: len(PARTS[o.ob.data.name]["V"])
    some.sort(key=lambda o: (o.A.get("new") is None, -size(o)))   # first cast and new one apart, large ones first
    for i, o in enumerate(some):
        if now and (n + size(o) > MOST or len(now) >= HEADS or (o.A.get("new") is None) != (now[0].A.get("new") is None)):
            nets.append(Net(sc, now, f"PEOPLE_{len(nets)}"))
            now, n = [], 0
        now.append(o)
        n += size(o)
    nets.append(Net(sc, now, f"PEOPLE_{len(nets)}"))
    from common import move
    move.MORE.extend(x for k in nets for x in (k.ob, k.hair) if x is not None)
    me = [o.ob.data for o in some]
    bpy.data.batch_remove([o.ob for o in some])
    for m in me:
        PARTS.pop(m.name)
    bpy.data.batch_remove(me)
    for o in some:
        o.ob, o.hair = None, None if o.hair is None else True      # their points lie in the large net now
    print(f"people joined: {len(some)} in {len(nets)} nets, {sum(k.n for k in nets) / 1e6:.1f} million points, hair {sum(getattr(k, 'm', 0) for k in nets) / 1e6:.1f}", flush=True)
    return nets, own
