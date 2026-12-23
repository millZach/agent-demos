"""Cloud shade on the near land: soft patches of shadow from broken clouds behind us, so the sunlight is not the same everywhere.
Inside Blender, once, after look.sun():   import clouds; clouds.attach()
Outside:   python src/clouds.py            paints tex/clouds.npz and a map with the giants, the pool and our way on it (look/still/clouds.jpg)

How: a sheet high over the land that nothing sees except the sun's shadow rays. Its picture says how much sun comes through, drawn in floor coordinates:
the place (x, y) on the basin floor (z = -6) that a sunbeam would reach. A thing higher up is lit by the beam that lands further on, see beam()."""
import math, pathlib, sys
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(ROOT / "src"), str(ROOT / "land")]
import world
X0, X1, Y0, Y1, STEP, TOP, FLOOR = -78., 88., -10., 98., .25, 34., -6.
S = world.sun_travel(world.SUN_NOW); LEAN = S[:2] / -S[2]                                    # how far a beam moves over the ground for every metre it falls
def beam(P): P = np.atleast_2d(np.asarray(P, float)); return P[:, :2] + LEAN * (P[:, 2:3] - FLOOR)
def paint(seed=11, deep=.20):
    import noise as N
    x, y = np.meshgrid(np.arange(X0, X1, STEP), np.arange(Y0, Y1, STEP)); n = N.fbm2(x + 300, y + 120, 46., 3, seed) + .22 * N.fbm2(x, y, 13., 3, seed + 1); n = (n - n.mean()) / n.std()
    ss = lambda a: np.clip(a, 0, 1) ** 2 * (3 - 2 * np.clip(a, 0, 1)); blob = lambda cx, cy, rx, ry: np.exp(-(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2))
    n = n + 2.6 * blob(6.5, 14.5, 7, 6) + 2.2 * blob(-4.5, 24, 9, 11) + 2.6 * blob(3.2, 34, 9, 9) + 2.6 * blob(-29.5, 53.5, 9, 7)        # sun on our shadow, on the hero, on the pool and on the giant "left" (11.5 to 17.7 s; it was black there, 22 Dec, 17:50)
    n = n - 2.0 * blob(-24, 40, 15, 11) - 1.6 * blob(26, 58, 24, 11) - 1.5 * blob(-7, 11, 7, 5) - 1.3 * blob(30, 34, 11, 10)              # shade beside and behind them
    sun = deep + (1 - deep) * ss((n + 1.25) / 1.7); out = ss((np.minimum(np.minimum(x - X0, X1 - x) / 14, np.minimum((y - Y0) / 5, (Y1 - y) / 16)))); return (1 - out * (1 - sun)).astype("f4")
def attach(file="tex/clouds.npz"):
    import bpy
    m = np.load(ROOT / file)["m"]; h, w = m.shape; old = bpy.data.objects.get("clouds")
    if old: bpy.data.objects.remove(old)
    im = bpy.data.images.get("clouds"); im and bpy.data.images.remove(im); im = bpy.data.images.new("clouds", w, h, float_buffer=True, is_data=True); im.pixels.foreach_set(np.dstack([m, m, m, np.ones_like(m)]).astype("f4").ravel()); im.pack()
    d = LEAN * (TOP - FLOOR); me = bpy.data.meshes.new("clouds"); me.from_pydata([(x - d[0], y - d[1], TOP) for x, y in ((X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1))], [], [(0, 1, 2, 3)]); uv = me.uv_layers.new(name="uv"); uv.data.foreach_set("uv", np.array([0, 0, 1, 0, 1, 1, 0, 1], "f4"))
    mt = bpy.data.materials.new("clouds"); mt.use_nodes = True; nt = mt.node_tree; nt.nodes.clear(); u, t, b, o = (nt.nodes.new(k) for k in ("ShaderNodeUVMap", "ShaderNodeTexImage", "ShaderNodeBsdfTransparent", "ShaderNodeOutputMaterial")); u.uv_map = "uv"; t.image = im; t.extension = "EXTEND"; nt.links.new(u.outputs[0], t.inputs[0]); nt.links.new(t.outputs[0], b.inputs[0]); nt.links.new(b.outputs[0], o.inputs[0]); me.materials.append(mt)
    q = bpy.data.objects.new("clouds", me); bpy.context.scene.collection.objects.link(q); q.visible_camera = q.visible_diffuse = q.visible_glossy = q.visible_transmission = q.visible_volume_scatter = False; q.visible_shadow = True; return q
if __name__ == "__main__":
    import cv2, cast, plan
    m = paint(); np.savez_compressed(ROOT / "tex" / "clouds.npz", m=m); k = 5; im = cv2.cvtColor((m[::-1] * 200 + 30).astype("u1"), cv2.COLOR_GRAY2BGR); im = cv2.resize(im, None, fx=k / 4, fy=k / 4); at = lambda q: (int((q[0] - X0) / STEP * k / 4), int((Y1 - q[1]) / STEP * k / 4))
    for n in cast.GIANTS: a, b, _ = cast.place(n); cv2.line(im, at((a, b)), at(beam((a, b, 3.0))[0]), (40, 90, 255), 3); cv2.putText(im, n, at((a, b)), 0, .5, (0, 0, 200), 1)
    cv2.circle(im, at((3.1, 33)), 14, (200, 120, 0), 2); [cv2.circle(im, at(beam((x, y, 0 if y < 6.6 else -6))[0]), 3, (0, 140, 0), -1) for x, y in plan.WAY]; f = ROOT / "look" / "still" / "clouds.jpg"; f.parent.mkdir(parents=True, exist_ok=True); print(cv2.imwrite(str(f), im), m.shape, "sun through", round(float(m.mean()), 2))
