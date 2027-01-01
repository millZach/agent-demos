"""rd30_base.py: reads the two bodies of hd30 and writes lib/rd30_body_<who>.npz: rest points (turned: +y forward, +x to the right), faces of the body, weights on a short list of bones, bone heads and tails."""
import bpy, numpy as np, json
KEEP = ["pelvis", "spine05", "spine04", "spine03", "spine02", "spine01", "neck01", "neck02", "neck03", "head"]
SIDE = ["upperleg01", "upperleg02", "lowerleg01", "lowerleg02", "foot", "clavicle", "shoulder01", "upperarm01", "upperarm02", "lowerarm01", "lowerarm02", "wrist"] + ["metacarpal%d" % i for i in range(1, 5)] + ["finger%d-%d" % (i, j) for i in range(1, 6) for j in range(1, 4)]
BN = KEEP + [b + ".R" for b in SIDE] + [b + ".L" for b in SIDE]
def target(n, par):
    while n is not None:
        if n in ("root", "pelvis.L", "pelvis.R"): return "pelvis"
        if n in BN: return n
        if n.startswith("toe"): return "foot" + n[-2:]
        if n.startswith("breast"): return "spine02"
        n = par.get(n)
    return None
for who in ("woman", "man"):
    bpy.ops.wm.open_mainfile(filepath="/root/collie/lib/hd30_person_%s.blend" % who)
    o = bpy.data.objects["hd30_%s_body" % who]; rig = bpy.data.objects["hd30_%s_rig" % who]; me = o.data
    if me.shape_keys:
        kb = o.shape_key_add(name="mix", from_mix=True); v = np.empty(len(me.vertices) * 3, np.float32); kb.data.foreach_get("co", v)
    else: v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v)
    v = v.reshape(-1, 3).astype(float); par = {b.name: b.parent.name if b.parent else None for b in rig.data.bones}
    ix = {b: i for i, b in enumerate(BN)}; gn = [g.name for g in o.vertex_groups]; body = o.vertex_groups["body"].index
    W = np.zeros((len(v), len(BN)), np.float32); isb = np.zeros(len(v), bool); gmap = {}
    for i, n in enumerate(gn):
        if n in par: t = target(n, par); gmap[i] = ix[t] if t else None
    marks = {n: np.zeros(len(v), bool) for n in ("fingernails", "toenails", "genitals", "nipple")}
    for p in me.vertices:
        for g in p.groups:
            if g.group == body and g.weight > .5: isb[p.index] = True
            if gmap.get(g.group) is not None: W[p.index, gmap[g.group]] += g.weight
            n = gn[g.group]
            if n in marks and g.weight > .5: marks[n][p.index] = True
    new = np.full(len(v), -1); new[isb] = np.arange(isb.sum()); F = [tuple(new[list(p.vertices)]) for p in me.polygons if all(isb[q] for q in p.vertices)]
    F4 = np.array([f for f in F if len(f) == 4]); F3 = np.array([f for f in F if len(f) == 3]).reshape(-1, 3)
    W = W[isb]; s = W.sum(1); print(who, "verts", isb.sum(), "quads", len(F4), "tris", len(F3), "no weight", (s < 1e-4).sum()); W /= np.maximum(s, 1e-6)[:, None]
    flip = np.array([-1, -1, 1.0]); Hd, Tl = {}, {}
    for b in BN:
        if b == "pelvis": Hd[b] = np.array(rig.data.bones["pelvis.L"].head_local); Tl[b] = Hd[b] + [0, 0, .07]; continue
        q = rig.data.bones[b]; Hd[b] = np.array(q.head_local); Tl[b] = np.array(q.tail_local)
    np.savez("/root/collie/lib/rd30_body_%s.npz" % who, v=(v[isb] * flip).astype(np.float32), f4=F4.astype(np.int32), f3=F3.astype(np.int32), W=W, bones=np.array(BN), head=np.array([Hd[b] * flip for b in BN]), tail=np.array([Tl[b] * flip for b in BN]), **{"m_" + n: m[isb] for n, m in marks.items()})
    vv = v[isb] * flip; print("  size", vv.min(0).round(3), vv.max(0).round(3)); [print("  ", b, (Hd[b] * flip).round(3), (Tl[b] * flip).round(3)) for b in BN if b.endswith(".R") and "finger" not in b and "meta" not in b or b in KEEP]
