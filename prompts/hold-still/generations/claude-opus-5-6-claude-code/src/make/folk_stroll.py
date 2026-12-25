"""a distant visitor of the 1940s and 50s: a man in shirt, dark trousers and felt hat walks past behind the far rail, 26 to 28 m from the lens. He comes from outside the picture on the right and is gone behind the trunk before the snow gathers.
build: blender -b -P src/folk_stroll.py -- build <folder> (person and steps are those of visitor 4 of today, in other clothes); film(t) is called by folk.film(t)"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
SRC = "/root/work/holdstill/folk/out/ct_4"; T_STROLL = 32.72, 33.46
WAY = [(1.2, 13.9), (-1.6, 12.7), (-4.4, 11.2), (-7.2, 9.9), (-9.6, 8.9)]


def film(t):
    import folk
    folk.play(t, "stroll", {1: [dict(a=T_STROLL[0], e=T_STROLL[1], line=WAY)]})


def build(out):
    import bpy, numpy as np, folk_lib as L, folk_mats as MT
    S = L.new()
    with bpy.data.libraries.load(SRC + ".blend") as (a, b): b.collections = ["folk_today_4"]
    c = b.collections[0]; c.name = "folk_stroll_1"; C = bpy.data.collections.new("folk_stroll"); S.collection.children.link(C); C.children.link(c)
    mt = {m.name.split(".")[0]: m for m in MT.person("stroll", 341, dust=.10, shirt=(.40, .365, .29), trousers=(.050, .042, .034), face="old_caucasian_male", hair_=(.20, .19, .17), tan=.85, shoe=(.035, .022, .014), felt_=(.105, .080, .055)).values()}
    for o in c.all_objects:
        o.name = o.name.replace("folkt_4_", "folkstroll_1_")
        for s in [s for s in o.material_slots if s.material]:
            n = s.material.name.split(".")[0].replace("folk_t_4_", "folk_stroll_"); s.material = mt.get(n, s.material); print(o.name, n, "new" if n in mt else "kept")
    d = dict(np.load(SRC + "_gait.npz")); d = {k.replace("folkt_4_", "folkstroll_1_"): v for k, v in d.items() if not k.startswith("P_")}; np.savez_compressed(out + "/folk_stroll_1_gait.npz", **d); L.save(out + "/folk_stroll.blend")


if __name__ == "__main__" and "--" in sys.argv: build(sys.argv[-1])
