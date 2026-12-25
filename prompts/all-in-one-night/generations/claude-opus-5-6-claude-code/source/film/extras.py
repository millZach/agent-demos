"""about 70 more globes over the whole tree, each with a world as a picture, asleep until the light front passes. Writes extras.blend: EXTRAS and SEVEN (pictures for the ten real globes when they are far away) and extras.npz
blender -b --factory-startup -P extras.py -- --n 70      (reads tree/tips.npz, tree/tree.blend, tree/bulbs.npz, film/cards/*.exr)"""
import sys; sys.path.insert(0, "/root/work/christmas/common"); from kit import *
from mathutils.kdtree import KDTree
W = "/root/work/christmas/"; HERE = W + "film/"; a = args(n="70", seed="4"); rg = np.random.default_rng(int(a["seed"])); s = clean(); T = bring(W + "tree/tree.blend", "TREE")
def co(o): m = o.data; P = np.zeros(len(m.vertices) * 3, np.float32); m.vertices.foreach_get("co", P); return P.reshape(-1, 3).astype(float)
wood = co(bpy.data.objects["tree boughs"]); spr = co(bpy.data.objects["tree sprays"]); kd = KDTree(len(wood)); [kd.insert(p, i) for i, p in enumerate(wood)]; kd.balance(); ks = KDTree(len(spr)); [ks.insert(p, i) for i, p in enumerate(spr)]; ks.balance()
bpy.data.collections.remove(T); tip = np.load(W + "tree/tips.npz")["tip"].astype(float); B = np.load(W + "tree/bulbs.npz"); lead = B["X"][:int(B["J"][-1]) + 1]; WIRE = 1.25
r = np.hypot(tip[:, 0], tip[:, 1]); C = tip - [0, 0, WIRE]; ok = (C[:, 2] > 3.0) & (C[:, 2] < 55.5) & (r > crown(C[:, 2]) * .90 - .1); C, tp = C[ok], tip[ok]; print("tips far out", len(C))
def dist(P, Q): return np.sqrt(np.min([((P - q) ** 2).sum(1) for q in Q], 0))
def keep(m, why):
    global C, tp
    C, tp = C[m], tp[m]; print(why, len(C), flush=True)
keep(dist(C, GLOBES) > 3.0, "away from the seven"); keep(dist(C, [camera(f)[0] for f in range(0, NF, 6)]) > 2.9, "away from the camera"); keep(dist(C, lead) > 1.45, "away from the leading string")
m = np.ones(len(C), bool)                               # never in front of a globe or the star while the camera looks there
for f in range(0, round((T_STAR + 4) * 60), 6):
    p = camera(f)[0]
    for k in range(NW + 1):
        X, rr = (GLOBES[k], 1.0) if k < NW else (STAR, 2.3); x, y, d = project(f, X); q = rr / max(d, .1) * LENS / SENSOR * 2560
        if d < .3 or not (-q < x < 2560 + q and -q < y < 1440 + q): continue
        g = X - p; dg = np.linalg.norm(g); c = C - p; dc = np.linalg.norm(c, axis=1); an = np.arccos(np.clip((c @ g) / (dc * dg), -1, 1)); m &= ~((dc < dg + 1) & (an < np.arcsin(np.minimum(.95 / dc, 1)) + np.arcsin(min(rr / dg, 1)) + .01))
keep(m, "not in front of the seven or the star")
keep(np.array([(kd.find(c)[2] or 9) > .95 for c in C]), "no bough through the glass"); near = np.array([len(ks.find_range(c, 1.0)) for c in C]); keep(near <= np.quantile(near, .55), "few twigs in the way")
pick = []; dd = dist(C, GLOBES)                          # spread over the whole tree, a little uneven
for i in range(int(a["n"])):
    good = np.nonzero(dd > 3.05)[0]
    if not len(good): break
    q = np.sort(dd[good])[::-1]; j = rg.choice(good[dd[good] >= q[min(len(q) - 1, max(3, len(q) // 40))]]); pick.append(j); dd = np.minimum(dd, np.linalg.norm(C - C[j], axis=1))
C, tp = C[pick], tp[pick]; n = len(C); print("globes", n, "nearest to each other", round(min(np.min(np.linalg.norm(C[i] - np.delete(C, i, 0), axis=1)) for i in range(n)), 2), "camera", dist(C, [camera(f)[0] for f in range(0, NF, 6)]).min().round(2))
kind = np.zeros(n, int); done = [(GLOBES[k], k) for k in range(NW)]
for i in range(n):
    o = np.argsort([np.linalg.norm(C[i] - p) for p, _ in done])[:4]; bad = {done[j][1] for j in o}; cnt = np.bincount(kind[:i], minlength=NW).astype(float); cnt[list(bad)] += 1000; kind[i] = int(rg.choice(np.nonzero(cnt == cnt.min())[0])); done.append((C[i], kind[i]))
front = lambda z: T_STAR + .12 + 6.75 * np.clip((62 - z) / 60.5, 0, 1) ** .92
def picture(k):
    q = N("world picture " + WORLDS[k]); at = lambda nm: q("Attribute", dict(attribute_type="OBJECT", attribute_name=nm)).outputs["Fac"]; M = q.math; T_ = q("Value"); T_.outputs[0].driver_add("default_value").driver.expression = "frame/60"
    v = q("VectorMath", dict(operation="SUBTRACT"), i0=q("NewGeometry").outputs["Position"], i1=q("ObjectInfo").outputs["Location"]).outputs[0]; v = q("VectorTransform", dict(vector_type="VECTOR", convert_from="WORLD", convert_to="CAMERA"), Vector=v).outputs[0]; x = q("SeparateXYZ", None, Vector=v)
    uv = q("CombineXYZ", None, X=M("ADD", M("MULTIPLY", x.outputs[0], M("MULTIPLY", at("flip"), .5 / (R * .985))), .5), Y=M("ADD", M("MULTIPLY", x.outputs[1], .5 / (R * .985)), .5)).outputs[0]
    im = q.image(HERE + f"cards/{WORLDS[k]}.exr", "Linear Rec.709", uv); im.extension = "EXTEND"; wake = q("MapRange", dict(interpolation_type="SMOOTHSTEP"), Value=M("SUBTRACT", T_.outputs[0], at("on")), i1=0.0, i2=.5, i3=0.0, i4=1.0).outputs[0]; amt = M("ADD", at("lo"), M("MULTIPLY", wake, M("SUBTRACT", at("hi"), at("lo"))))
    lp = q("LightPath"); e = q("AddShader", None, i0=q("Emission", None, Color=im.outputs[0], Strength=amt), i1=q("Emission", None, Color=COL[WORLDS[k]], Strength=M("MULTIPLY", wake, at("glow")))); see = M("MAXIMUM", lp.outputs["Is Camera Ray"], lp.outputs["Is Glossy Ray"])
    m = q.out(q("MixShader", None, Fac=see, i1=q("BsdfTransparent"), i2=e)); m.cycles.emission_sampling = "NONE"; return m
E_, S_ = coll("EXTRAS"), coll("SEVEN"); PM = [picture(k) for k in range(NW)]; first = globe_shell("extra globe", E_, C[0]); shell = [o for o in E_.objects if o.parent == first]; pics = []
for k in range(NW): pics.append(ball("picture " + WORLDS[k], .786, E_, PM[k], 64, 40).data)
for o in [o for o in E_.objects if o.name.startswith("picture ")]: bpy.data.objects.remove(o)
def globe_at(name, c, P, k, on, lo, hi, glow, flip, turn, watt, shells=None):
    e = bpy.data.objects.new(name, None); c.objects.link(e); e.location = P; e.rotation_euler = (0, 0, turn)
    for q in shell: o = bpy.data.objects.new(name + q.name[len("extra globe"):], q.data); c.objects.link(o); o.parent = e
    b = bpy.data.objects.new(name + " picture", pics[k]); c.objects.link(b); b.location = P; [b.__setitem__(x, float(v)) for x, v in dict(on=on, lo=lo, hi=hi, glow=glow, flip=flip).items()]
    l = lamp(name + " light", c, tuple(P), 0, COL[WORLDS[k]], .30); key(l.data, "energy", [(on, watt * lo / hi), (on + .5, watt)])
br = bpy.data.materials["globe brass"]
for i in range(n):
    globe_at(f"extra {i:02d}", E_, C[i], kind[i], front(C[i][2]) + rg.normal(0, .03), .11, 2.7 * rg.uniform(.85, 1.2), .18, rg.choice([-1, 1]), rg.uniform(0, 6.28), 45 * rg.uniform(.8, 1.2)); u = np.linspace(0, 1, 26); P = C[i] + [0, 0, 1.035] + np.outer(u, tp[i] + [0, 0, .02] - C[i] - [0, 0, 1.035]); P += np.outer(.035 * np.sin(2 * np.pi * u), side(rg.uniform(0, 6.28))); tube(f"extra wire {i:02d}", P, .008, E_, br, 6)
for k in range(NW): globe_at("far " + WORLDS[k], S_, GLOBES[k], k, front(GLOBES[k][2]), 1.0, 3.8, .28, 1, az(k) + math.pi / 2, 60)
for o in shell + [first]: bpy.data.objects.remove(o)
np.savez(HERE + "extras.npz", C=C, tip=tp, kind=kind); bpy.ops.wm.save_as_mainfile(filepath=HERE + "extras_new.blend"); os.replace(HERE + "extras_new.blend", HERE + "extras.blend"); print("SAVED", n, np.bincount(kind))
