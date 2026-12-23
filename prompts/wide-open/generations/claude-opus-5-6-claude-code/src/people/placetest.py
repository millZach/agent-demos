"""Everybody through api.py in the river's light, seen by our own eyes. tools/b light people/placetest.py -- out.jpg WxH spp t [t ...]"""
import sys; sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen"]
import bpy, look, eyes, parts, os
a = look.args(); ts = [float(x) for x in a[3:]]; look.empty(); fs = [round(t * 60) for t in ts]; look.RANGE = (min(fs), max(fs)); river = parts.get("river"); people = parts.get("people"); river.light(None, min(fs), max(fs)); h = people.load("final", seats=tuple(int(x) for x in os.environ.get('SEATS', '2,3,4,5,6,7,8,9').split(',')))
for f in fs:
    people.animate(h, f, f); people.hearts(h, f, f)
bpy.ops.mesh.primitive_plane_add(size=15); m = bpy.data.materials.new("floor"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (.17, .10, .06, 1); b.inputs["Roughness"].default_value = .55; bpy.context.object.data.materials.append(m)
look.setup(tuple(map(int, a[1].split("x"))), int(a[2])); c = look.camera(); zoom = float(os.environ.get('ZOOM', 1)); at = os.environ.get('AT')
for t, f in zip(ts, fs):
    e = eyes.eye(t)
    if at:
        y, q = map(float, at.split(',')); e = dict(e, m=eyes.matrix(e['pos'], y, q))
    e = dict(e, hfov=e['hfov'] / zoom); look.aim(c, e); look.shoot(a[0].replace(".jpg", f"_{t:g}.jpg"), f)
