"""Do our thin layers stack deeper than the scene's transparent bounces allow? (then Cycles paints black). Renders each time twice, with the scene's limit and with 200, and counts
pixels that differ. tools/b light air/layers.py -- 14.5,15.5,20.5 [part to hide: lace|pot|none]"""
import sys
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen", "/root/work/wideopen/air"]
import bpy, numpy as np, look, eyes, stand, api, parts
a = look.args(); look.empty(); stand.build(3.6); look.setup((480, 270), 24); cam = look.camera(); h = api.load(); c = bpy.context.scene.cycles; limit = c.transparent_max_bounces; print("LIMIT", limit)
def shot(f):
    look.shoot(f); im = bpy.data.images.load("/root/work/wideopen/" + f); x = np.array(im.pixels[:]).reshape(270, 480, 4)[:, :, :3] * 255; bpy.data.images.remove(im); return x @ (.2126, .7152, .0722)
nodes = h["thin"].modifiers[0].node_group.nodes
for t in [float(x) for x in a[0].split(",")]:
    look.aim(cam, eyes.eye(t)); api.set_time(h, t); parts.get("river").light(None, int(t * 60), int(t * 60)); bpy.context.scene.frame_set(int(t * 60)); keep = {k: nodes[k].outputs[0].default_value for k in ("lace", "threads")}
    for name, off in (("all", ()), ("no lace", ("lace",)), ("no pot", ("threads",))):
        for k, v in keep.items():
            nodes[k].outputs[0].default_value = 0.0 if k in off else v
        c.transparent_max_bounces = limit; A = shot(f"look/air/lay_{t:05.2f}.jpg"); c.transparent_max_bounces = 200; B = shot(f"look/air/lay_{t:05.2f}_200.jpg"); print("LAYERS", t, f"{name:8s}", "pixels darker than they should be:", int((B - A > 8).sum()), "worst", round(float((B - A).max()), 1), flush=True)
