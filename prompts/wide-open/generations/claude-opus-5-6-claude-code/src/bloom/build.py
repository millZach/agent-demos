"""Builds assets/bloom.blend on the farm:  tools/b light bloom/build.py -- [trees] [mats] [air] ...   (no names = everything)"""
import os, sys, time
sys.path[:0] = ["/root/work/wideopen/bloom", "/root/work/wideopen/src"]
import bpy
import numpy as np
import look, plant, mats, grow, nodes, shapes, flight, weave, threads


def tuft(m, coll):
    """A tuft of moss: 14 blades, 1 cm high."""
    r = np.random.default_rng(3); M = shapes.Mesh()
    for i in range(16):
        a, l = r.uniform(0, 6.28), r.uniform(.3, 1.1); d = np.array([np.cos(a) * l, np.sin(a) * l, 1.0]); P = shapes.bezier(np.array([np.cos(a), np.sin(a), 0]) * .003 * r.uniform(0, 1), d * .004, d * .008, d * .011 * r.uniform(.7, 1.2) + [0, 0, -.002 * l], 4); T = shapes.unit(np.cross(d, r.normal(size=3))); w = np.array([.0013, .0017, .0013, .0002])[:, None] * T
        M.add(np.stack([P - w, P + w], 1), shapes.quads(4, 2), tip=np.repeat([0, .4, .8, 1.0], 2))
    o = M.obj("bloom_tuft", [m], coll); return o


def mosses(G, tufts):
    from nodes import S, geometry
    g, n, i, geo, out = geometry("bloom moss", ("T", "t")); x = n.node("GeometryNodeInstanceOnPoints"); n.link(geo, x.inputs["Points"]); ob = n.node("GeometryNodeObjectInfo"); ob.inputs["Object"].default_value = tufts; ob.inputs["As Instance"].default_value = True; n.link(S(n, ob.outputs["Geometry"], "o"), x.inputs["Instance"])
    k = grow.spring(n, (i["T"] - n.attr("birth")) / .6) * n.attr("big"); al = n.node("FunctionNodeAlignRotationToVector", axis="Z"); n.link(n.attr("nor", "v"), al.inputs["Vector"]); n.link(S(n, al.outputs[0], "o"), x.inputs["Rotation"]); n.link(n.vec(k, k, k), x.inputs["Scale"])
    sp = n.node("GeometryNodeSetPosition"); n.link(geo, sp.inputs["Geometry"]); p = grow._pos(n); n.link(p + grow.carry(n, i["T"], i["t"], p), sp.inputs["Position"]); n.link(S(n, sp.outputs[0], "o"), x.inputs["Points"]); out(S(n, x.outputs[0], "o")); return g


def points(name, P, coll, **a):
    me = bpy.data.meshes.new(name); me.vertices.add(len(P)); me.vertices.foreach_set("co", np.asarray(P, np.float32).ravel())
    for k, x in a.items():
        x = np.asarray(x, np.float32); at = me.attributes.new(k, "FLOAT_VECTOR" if x.ndim == 2 else "FLOAT", "POINT"); at.data.foreach_set("vector" if x.ndim == 2 else "value", x.ravel())
    o = bpy.data.objects.new(name, me); coll.objects.link(o); return o


def trees(M, G, which=range(11)):
    plant.HEIGHT = np.load(mats.TEX + "/bark_h.npy"); hidden = bpy.data.collections.new("bloom_parts"); bpy.context.scene.collection.children.link(hidden); tf = tuft(M["moss"], hidden); tf.location = (0, 0, -50); MG = mosses(G, tf)
    for k in which:
        t0 = time.time(); c = bpy.data.collections.new(f"bloom_tree{k}"); bpy.context.scene.collection.children.link(c); t = plant.tree(k)
        a = t.wood.obj(f"bloom_wood{k}", [M["bark"]], c); nodes.give(a, G["grow2"], late=.42, sap=.10); a = t.green.obj(f"bloom_stalk{k}", [M["stalk"]], c); nodes.give(a, G["grow2"], late=.0, sap=.0)
        a = t.leaf.obj(f"bloom_leaf{k}", [M["leaf"]], c); nodes.give(a, G["frond"]); a = t.flower.obj(f"bloom_flower{k}", [M["petal"], M["stalk"]], c); nodes.give(a, G["grow4"])
        q = [np.concatenate(x) for x in zip(*t.moss)] if t.moss else [np.zeros((0, 3))] * 2; a = points(f"bloom_moss{k}", q[0], c, nor=q[1], birth=q[2], big=q[3], a1=q[4], b1=q[5], flex=q[6], a2=np.zeros((len(q[0]), 3)), b2=np.zeros(len(q[0]))); nodes.give(a, MG)
        print(f"tree {k}: {t.count}, {len(q[0])} tufts, {time.time() - t0:.1f} s", flush=True)


def group(name): c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c); return c


def save(name="bloom"):
    p = f"{look.HERE}/assets/{name}.blend"; os.makedirs(os.path.dirname(p), exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=p + ".new", compress=False, copy=True); os.replace(p + ".new", p); print("saved", p, round(os.path.getsize(p) / 1e6), "MB")


def everything(only=None):
    look.empty(); M, G = mats.make(), grow.groups(); trees(M, G, only or range(11)); flight.build(M, group); weave.build(M, group); threads.build(M, group); save("bloom_dev" if only else "bloom_try")          # look at it first (BLOOM_TRY=_try in front of the call), then: mv assets/bloom_try.blend assets/bloom.blend


if __name__ == "__main__": everything([int(x) for x in look.args() if x.isdigit()])
