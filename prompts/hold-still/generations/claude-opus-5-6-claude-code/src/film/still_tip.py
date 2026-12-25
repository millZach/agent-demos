"""still 2: the growing tip above the forest, about AD 296.  blender -b -P src/still_tip.py -- out=... [pct= spp= az= sky= turn= far= woods= t=]"""
import bpy, sys, os, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import film, look, land, green
K = dict(out="out/tip.exr", spp=192, pct=50, az=196., el=0., far=1500., t=film.STILLS["tip"], save="", sky="kloofendal_48d_partly_cloudy_puresky", turn=0., lens=0., woods=9500., gain=1., fstop=8., near=120.)
for a in sys.argv[sys.argv.index("--") + 1:]: n, v = a.split("=", 1); K[n] = type(K[n])(v)
S = look.empty(); look.start(spp=K["spp"], pct=K["pct"], mist=(0, 200000)); P, yaw, pitch, lens = film.camera(K["t"]); lens = K["lens"] or lens; d = look.sun_dir(yaw, pitch); C = look.camera(P, np.array(P) + np.array(d) * 10, lens=lens, focus=float(np.hypot(P[0], P[1])), fstop=K["fstop"])
print("camera", np.round(P, 2), "looks to", round(yaw % 360, 1), "pitch", round(pitch, 2), "lens", round(lens, 1), "year", round(film.year(K["t"])))
look.photo_sky(K["sky"], K["az"], K["el"] or None, K["gain"], turn=K["turn"], tint=(.95, 1.02, .98))
with bpy.data.libraries.load(land.S + "green_tip.blend", link=False) as (a, b): b.collections = ["green_tip"]
S.collection.children.link(b.collections[0]); green.place(film.year(K["t"]), eye=tuple(P), near=K["near"], far=K["far"], skip=lambda F: (F["kind"] == 2) & (np.hypot(F["x"], F["y"]) > 260)); land.near("duff", eye=(0, 0), step=.012, r0=.5); land.far(yaw % 360, 75.)
if K["woods"] > 1400: land.woods(yaw % 360, 44., 1400., K["woods"])
LIFT = 1.22                                                                   # sunlit needles of our own tip a little lighter than those of the crowd
for m in {x.material for o in bpy.data.collections["green_tip"].all_objects for x in o.material_slots if x.material}:
    if "leaf" not in m.name.lower() and "needle" not in m.name.lower(): print("tip material left", m.name); continue
    print("tip material lifted", m.name)
    for n in list(m.node_tree.nodes):
        i = n.inputs.get("Base Color") or (n.inputs.get("Color") if n.type == "BSDF_TRANSLUCENT" else None)
        if i is None or not i.links: continue
        v = m.node_tree.nodes.new("ShaderNodeVectorMath"); v.operation = "MULTIPLY"; f = LIFT * (1.12 if n.type == "BSDF_TRANSLUCENT" else 1); v.inputs[1].default_value = (f, f, f); q = i.links[0].from_socket; m.node_tree.links.new(q, v.inputs[0]); m.node_tree.links.new(v.outputs[0], i)
if K["save"]: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(K["save"]), compress=False)
look.render(os.path.abspath(K["out"]))
