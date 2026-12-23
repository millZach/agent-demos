"""Builds assets/maloca.blend (and maloca_rough.blend with 'rough'):  tools/b light maloca/build.py -- final"""
import sys, os, json, time
sys.path[:0] = ["/root/work/wideopen/maloca", "/root/work/wideopen/src"]
import bpy, numpy as np
import look, paint, roof, frame, weave, things, growth

t0 = time.time(); a = look.args(); q = a[0] if a else "final"; fine = {"final": 1.0, "rough": .62}[q]; look.empty(); m = paint.everything(); C = {}
for n in ("roof", "frame", "mats", "things", "growth"):
    C[n] = bpy.data.collections.new("maloca_" + n); bpy.context.scene.collection.children.link(C[n])
R = [m[k] for k in roof.MATS]; order = [0, 3, 5, 1, 6, 2, 4, 5, 0, 2, 6, 3, 1, 4, 2, 5, 3, 0, 4, 6, 1, 3, 6, 4, 1, 2, 0, 5]                    # which lower kind each blade has: no neighbour alike, no turn repeated
low = [roof.lower(v, fine).obj(f"_low{v}", R, C["roof"], keys=roof.KEYS) for v in range(roof.KINDS)]
for k in range(roof.N):
    o = roof.upper(k, fine).obj(f"maloca_blade_{k:02d}", R, C["roof"], keys=roof.KEYS); l = bpy.data.objects.new(f"maloca_slice_{k:02d}", low[order[k]].data); C["roof"].objects.link(l); l.parent = o; o["kind"] = order[k]
for v, o in enumerate(low):
    o.data.name = f"maloca_low_{v}"; bpy.data.objects.remove(o)
for i, g in enumerate(roof.bits()):
    g.mesh(f"maloca_bit_{i}", R).use_fake_user = True
for i in range(170):
    o = bpy.data.objects.new(f"maloca_bit_{i:03d}", bpy.data.meshes[f"maloca_bit_{i % 4}"]); C["roof"].objects.link(o); o.scale = (0, 0, 0); o.location = (0, 0, -30)
w = bpy.data.objects.new("maloca_wheel", None); C["roof"].objects.link(w)
for k in range(roof.N): bpy.data.objects[f"maloca_blade_{k:02d}"].parent = w
P = dict(posts=frame.build(m, C["frame"], fine)); P["mats"] = weave.build(m, C["mats"], fine); P["things"] = things.build(m, C["things"], P["posts"], fine); P["flowers"] = growth.build(m, C["growth"], fine); P["ring_beam_in"] = [frame.R_IN, round(frame.ZB_IN, 3), frame.BEAM_IN]; P["ring_beam_out"] = [frame.R_OUT, round(frame.ZB_OUT, 3), frame.BEAM_OUT]
used = set()
for n, c in C.items():
    s = i = 0
    for o in c.objects:
        if o.type == "MESH":
            i += len(o.data.vertices)
            if o.data.name not in used: s += len(o.data.vertices); used.add(o.data.name)
    print(f"{n:8s} {len(c.objects):4d} objects, {s:8d} points stored, {i:8d} with repeats"); P["points_" + n] = s
import api; h = {"parts": list(C)}; api.rest()
p = f"{look.HERE}/assets/maloca{'' if q == 'final' else '_' + q}.blend"; bpy.ops.wm.save_as_mainfile(filepath=p[:-6] + ".new.blend", compress=True); os.replace(p[:-6] + ".new.blend", p); q == "final" and json.dump(P, open(f"{look.HERE}/maloca/places.json", "w"), indent=0); print(f"SAVED {p} {os.path.getsize(p) / 1e6:.0f} MB, {time.time() - t0:.0f} s, {look.memory():.1f} GB")
