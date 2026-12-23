"""Which thing is it? The same frame again and again, each time with one kind of object left out.  tools/b light space/who.py -- FRAME OUTDIR [width] [left,right,bottom,top]      CPU=1 blender ... : without a card"""
import sys, os
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/space"]; os.environ["SPACE_STANDIN"] = "1"
import bpy, look
a = look.args(); f = int(a[0]); look.empty(); look.RANGE = (f, f); import scene, parts
def none(*k, **q): raise RuntimeError("left out")
_get = parts.get; parts.get = lambda k, *q: _get(k, *q) if k == 'river' else none(); scene.StandInButterfly = scene.StandInHand = lambda c: type("No", (), {"animate": lambda s, f: None})(); scene.touched = scene.answering = lambda: []
S = scene.build("rough"); W = int(a[2]) if len(a) > 2 else 480; s = look.setup((W, W * 9 // 16), 6)
if os.environ.get('CPU'): s.cycles.device = 'CPU'; s.cycles.denoising_use_gpu = False; s.render.threads = 4
x = [float(v) for v in a[3].split(',')] if len(a) > 3 else None          # part of the picture: left, right, bottom, top
if x: s.render.use_border = s.render.use_crop_to_border = True; s.render.border_min_x, s.render.border_max_x, s.render.border_min_y, s.render.border_max_y = x
os.makedirs(a[1], exist_ok=True); scene.animate(S, f, f); s.frame_set(f); obs = [o for o in s.objects if o.type in ("MESH", "POINTCLOUD") and o.name.startswith("space")]
kinds = sorted({" ".join(o.name.split(".")[0].split()[:3]).rstrip("0123456789 ") for o in obs if not o.hide_render}); print("KINDS", kinds)
look.shoot(f"{a[1]}/all.jpg")
for k in kinds:
    if k in ("space wake", "space last flower", "space card"): continue
    h = [o for o in obs if o.name.startswith(k) and not o.hide_render]
    for o in h: o.hide_render = True
    look.shoot(f"{a[1]}/{k.replace(' ', '_')}.jpg")
    for o in h: o.hide_render = False
