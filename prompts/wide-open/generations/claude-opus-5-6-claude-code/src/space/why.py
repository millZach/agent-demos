"""Which part of a material is it? The same corner again, each time with one shader node of the material turned black.  CPU=1 blender ... -P space/why.py -- FRAME OUTDIR MATERIAL left,right,bottom,top"""
import sys, os
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/space"]; os.environ["SPACE_STANDIN"] = "1"
import bpy, look
a = look.args(); f = int(a[0]); look.empty(); look.RANGE = (f, f); import scene, parts
def none(*k, **q): raise RuntimeError("left out")
_get = parts.get; parts.get = lambda k, *q: _get(k, *q) if k == "river" else none(); scene.StandInButterfly = scene.StandInHand = lambda c: type("No", (), {"animate": lambda s, f: None})(); scene.touched = scene.answering = lambda: []
S = scene.build("rough"); s = look.setup((480, 270), 6); s.cycles.device = "CPU"; s.cycles.denoising_use_gpu = False; s.render.threads = 4; x = [float(v) for v in a[3].split(",")]; r = s.render; r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = x
os.makedirs(a[1], exist_ok=True); scene.animate(S, f, f); s.frame_set(f); t = bpy.data.materials[a[2]].node_tree; look.shoot(f"{a[1]}/0_all.jpg")
for i, q in enumerate([q for q in t.nodes if q.type.startswith(("BSDF", "EMISSION"))]):
    c = q.inputs[0]; l = c.links[0].from_socket if c.links else None; old = tuple(c.default_value)
    if l: t.links.remove(c.links[0])
    c.default_value = (0, 0, 0, 1); print("NODE", i, q.type, q.name, flush=True); look.shoot(f"{a[1]}/{i + 1}_{q.name.replace(' ', '_')}.jpg"); c.default_value = old
    if l: t.links.new(l, c)
