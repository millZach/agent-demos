"""hold() in numbers: without look.SHOTS (or with every whole frame in it) the curves are those of the old hold(); with film times every step lies halfway between two pictures.   blender -b --factory-startup -t 1 -P space/check_hold.py -- NEW_HOLD.txt|- OLD_SCENE.py"""
import sys, re
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen"]
import bpy, numpy as np, look, film
w = sys.argv[sys.argv.index("--") + 1:]; cut = lambda s: re.search(r"^def hold\(.*?(?=^\S|\Z)", s, re.S | re.M).group(0)
N, O = {}, {}
for d, f in ((N, "space/scene.py" if w[0] == "-" else w[0]), (O, w[1])): d.update(bpy=bpy, np=np, look=look); exec(cut(open(f).read()), d)
def curves(fn, shots, groups, name):
    look.SHOTS = shots; o = bpy.data.objects.new(name, None)
    for a, b in groups: fn(o, "location", a, [(np.sin(f * .1), f * f * .01, f) for f in range(a, b + 1)])
    return [c for c in o.animation_data.action.layers[0].strips[0].channelbags[0].fcurves]
G = [(1739, 1800), (1900, 1960)]; T = np.arange(1739.6, 1959.4, .05); old = curves(O["hold"], None, G, "a")
for k, s in (("no SHOTS", None), ("whole frames", [float(f) for f in range(1740, 1960)])):
    new = curves(N["hold"], s, G, "b" + k); print(k, "largest difference to the old hold", max(abs(p.evaluate(t) - q.evaluate(t)) for p, q in zip(old, new) for t in T if not 1799.4 < t < 1899.6))
own = sorted(film.own("space", F) for F in range(2160, 2286)); lo, hi = int(np.floor(own[0])), int(np.ceil(own[-1])); c = curves(N["hold"], own, [(lo - 1, hi + 1)], "c"); d = curves(O["hold"], None, [(lo - 1, hi + 1)], "d"); H = {u: .25 * film.rate(F) for F, u in ((F, film.own("space", F)) for F in range(2160, 2286))}
for n, x in (("new", c), ("old", d)): print(n, "pictures in whose open shutter something steps:", sum(any(abs(q.evaluate(u - H[u]) - q.evaluate(u + H[u])) > 1e-6 for q in x) for u in own), "of", len(own))
print("value off from the one at the picture's own time, at most", max(abs(c[2].evaluate(u) - u) for u in own))
