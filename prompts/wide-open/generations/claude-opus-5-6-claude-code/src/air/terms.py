"""What each part of the air adds to the picture, in the stand-in room. tools/b light air/terms.py -- 5.5"""
import sys
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen", "/root/work/wideopen/air"]
import bpy, numpy as np, look, eyes, stand, api, parts
t = float(look.args()[0]); look.empty(); stand.build(3.6); look.setup((640, 360), 32); cam = look.camera(); h = api.load(lace=False, jewels=False); look.aim(cam, eyes.eye(t)); api.set_time(h, t); parts.get("river").light(None, int(t * 60), int(t * 60)); bpy.context.scene.frame_set(int(t * 60))
pane = h["thin"].data.materials[0].node_tree.nodes; keep = {k: pane[k].outputs[0].default_value for k in ("haze", "smoke", "amb r", "amb g", "amb b")}; thin = h["thin"].modifiers[0].node_group.nodes; base = None
def shot(name, **z):
    for k, v in keep.items():
        pane[k].outputs[0].default_value = z.get(k.split()[0], v)
    f = f"look/air/term_{name}.jpg"; look.shoot(f); im = bpy.data.images.load("/root/work/wideopen/" + f); a = np.array(im.pixels[:]).reshape(-1, 4)[:, :3] * 255; bpy.data.images.remove(im); l = a @ (.2126, .7152, .0722); print("TERM", f"{name:10s}", "mean", a.mean(0).round(1), "darkest 2%", round(float(l[l <= np.percentile(l, 2)].mean()), 2), flush=True)
shot("all"); shot("nohaze", haze=0.0); shot("nosmoke", smoke=0.0); shot("noamb", amb=0.0); shot("nopane", haze=0.0, smoke=0.0)
for n in ("dust", "threads"):
    thin[n].outputs[0].default_value = 0.0
shot("nothing", haze=0.0, smoke=0.0)
