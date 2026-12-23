"""The river and the sky alone (no hand, butterfly, flowers): under 2 GB, for the light queue. Shows a cut-out of the full 2560 picture so that stars have their true size.
  tools/b light space/lite.py -- 1938,1980 OUTDIR [x0,y0,x1,y1 | full] [width] [spp]"""
import sys, time
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/space"]
import bpy, look, os
os.environ["SPACE_STANDIN"] = "1"
a = look.args(); F = [int(x) for x in a[0].split(",")]; out = a[1]; box = None if len(a) < 3 or a[2] == "full" else [float(x) for x in a[2].split(",")]; W = int(a[3]) if len(a) > 3 else 2560; spp = int(a[4]) if len(a) > 4 else 32
look.empty(); look.RANGE = (min(F), max(F)); import scene, parts
def none(*k, **q): raise RuntimeError("left out")
_get = parts.get; parts.get = (lambda k, *q: _get(k, *q) if k == "river" or (k == "maloca" and "house" in a) or (k == "hands" and "hand" in a) else none()) if "all" not in a else parts.get; scene.StandInButterfly = scene.StandInHand = lambda c: type("No", (), {"animate": lambda s, f: None})(); 
if "hand" not in a: scene.touched = scene.answering = lambda: []
S = scene.build("rough"); s = look.setup((W, W * 9 // 16), spp); r = s.render
if box: r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = box[0], box[2], 1 - box[3], 1 - box[1]
os.makedirs(out, exist_ok=True)
if 'nocards' in a: bpy.data.objects['space clouds'].hide_render = True
for f in F: scene.animate(S, f, f)
for f in F: s.frame_set(f); look.shoot(f"{out}/{f}{'_cut' if box else ''}.jpg")
