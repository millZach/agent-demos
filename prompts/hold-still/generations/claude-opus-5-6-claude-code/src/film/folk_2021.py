"""The six of September 2021 who wrap the foot of the tree, after the photograph of the National Park Service.
   one:  blender -b --factory-startup -P src/folk_2021.py -- one 5       -> out/c21_5.blend
   all:  blender -b --factory-startup -P src/folk_2021.py -- all         -> share/folk_2021.blend, collection folk_2021"""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
G_, YEL, RED = (.021, .033, .021), (.66, .36, .012), (.30, .014, .012); B = dict
# b: degrees right of the middle of the picture, d: metres from the camera, t: turn against the line of sight (+ = faces to our right)
R = {
    1: B(b=-10.0, d=9.12, t=34, clav_r=20, spec=B(body=B(age=.56, muscle=.55, weight=.44, height=1.78, seed=211, race=(.3, .7, 0)), lean=17, pelvis=11, side=-9, foot_r=(-.13, .04, 8, 10), foot_l=(.13, .34, 20, 16), hip=(0, -.27), bend=.004, neck=(-6, 0, 0), head=(-14, 0, 4), hand_l=B(at=(.06, -.42, 1.30), fingers=(-.3, -.7, .5), palm=(-.3, -.7, -.5), curl=.4), hat=("hard_hat", 4), gloves="lr", cargo=1, seed=1), mat=B(shirt=(.40, .235, .036), trousers=(.050, .051, .038), face="young_african_male", helmet=(.36, .035, .012), tan=.55, hair_=(.008, .006, .005))),
    2: B(b=-3.4, d=9.22, t=4, spec=B(body=B(age=.62, muscle=.55, weight=.70, height=1.80, seed=212, race=(.6, .2, .2)), lean=3, foot_l=(.13, .02, 12, 0), foot_r=(-.13, -.03, 14, 0), hand_l=B(at=(.09, -.36, 1.13), fingers=(-.5, -.8, -.1), palm=(-.6, 0, -.7), curl=.5), hand_r=B(at=(-.13, -.33, 1.08), fingers=(.6, -.7, -.1), palm=(.6, 0, -.7), curl=.55), head=(6, 0, -3), hat=("hard_hat", 1), gloves="lr", cargo=1, seed=2), mat=B(shirt=(.33, .200, .062), trousers=G_, helmet=YEL, face="middleage_caucasian_male", tan=1.5, hair_=(.008, .006, .005))),
    3: B(b=-.4, d=9.70, t=-2, spec=B(body=B(age=.52, muscle=.55, weight=.47, height=1.79, seed=213), lean=17, hip=(0, -.05), foot_l=(.14, .02, 10, 0), foot_r=(-.13, .16, 14, 0), head=(-4, 3, 4), hat=("hard_hat", 0), braces=1, cargo=1, gloves="lr", seed=3), press=B(l=(.10, 1.2, 1.50), r=(-.16, 1.2, 1.38)), mat=B(shirt=(.47, .250, .030), trousers=G_, helmet=YEL)),
    4: B(b=3.3, d=9.56, t=6, spec=B(body=B(age=.53, muscle=.58, weight=.50, height=1.75, seed=214), lean=34, twist=6, foot_l=(.10, -.16, 6, 0), foot_r=(-.12, .30, 10, 42), hip=(0, -.10), bend=.02, neck=(4, 0, 0), head=(2, -4, 0), hat=("hard_hat", 2), cargo=1, gloves="lr", seed=4), press=B(l=(.16, 1.1, 1.12), r=(-.20, 1.1, 1.06)), mat=B(shirt=(.36, .228, .080), trousers=G_, helmet=YEL)),
    5: B(b=11.8, d=9.66, t=-5, spec=B(body=B(age=.54, muscle=.62, weight=.49, height=1.83, seed=215), lean=13, side=-5, hip=(0, -.04), foot_l=(.17, -.02, 12, 0), foot_r=(-.15, .12, 16, 0), neck=(0, 0, 0), head=(-2, -6, 3), hat=("hard_hat", -3), braces=1, cargo=1, seed=5, rolled=.86), press=B(l=(.14, .75, 2.12), r=(-.16, 1.1, 1.22)), clav=-14, mat=B(shirt=(.42, .245, .042), trousers=(.020, .035, .022), helmet=RED, face="toigo_light_skin_male_freckles")),
    6: B(b=17.0, d=9.55, t=-72, spec=B(body=B(age=.52, muscle=.52, weight=.44, height=1.82, seed=216), lean=4, foot_l=(.10, .03, 6, 0), foot_r=(-.11, -.02, 10, 0), hand_l=B(at=(.05, -.40, 1.13), fingers=(-.25, -.95, .05), palm=(-.7, 0, -.6), curl=(.3, .4, .5, .5)), hand_r=B(at=(-.10, -.47, 1.27), fingers=(.2, -.95, .15), palm=(.7, 0, -.6), curl=(.15, .3, .4, .45)), neck=(2, 0, 0), head=(4, 0, -6), hat=("hard_hat", 3), cargo=1, seed=6, rolled=.84), mat=B(shirt=(.41, .240, .046), trousers=(.034, .046, .030), helmet=RED, hair_=(.012, .008, .006)))}


def eye():
    import film
    return film.camera(37.9)


def foil(at, r=2.2):
    """triangles of the foil round one place"""
    from folk_tack import tree
    d = np.load("/root/work/holdstill/folk/tmp/foil.npz"); v, f = d["v"], d["f"]; ok = (np.hypot(v[:, 0] - at[0], v[:, 1] - at[1]) < r); f = f[ok[f].all(1)]; u, i = np.unique(f, return_inverse=True); return tree(v[u].astype(float), i.reshape(-1, 3)), v[u]


def one(k, out):
    import bpy, time, folk_lib as L, folk_person as PE, folk_mats as MT, folk_tack as TK, film; from folk_human import unit
    t0 = time.time(); L.new(); q = R[k]; P, yaw, p_, l_ = eye(); at = P[:2] + film.polar(yaw + q["b"], q["d"]); sp = dict(q["spec"]); T, fv = foil(at); W = PE.Person(f"folk21_{k}", sp, at, yaw + q["b"] + q["t"]); W.stand(); extra = []; view = np.append(film.polar(yaw + q["b"], 1), 0); side = np.append(film.polar(yaw + q["b"] + 90, 1), 0)
    for h_, (x, y, z) in q.get("press", {}).items(): (W.h.set(**{"clavicle_" + h_: (0, q["clav"] * (1 if h_ == "l" else -1), 0)}) if "clav" in q and h_ == "l" else 0); W.press(h_, T, [*at, W.z0] + view * y + side * -x + np.array([0, 0, z]), lift=.024)
    if k == 1:                                                        # pole: its tip holds the upper edge of the foil
        g = foil(at, 4.)[1]; b = (np.degrees(np.arctan2(g[:, 0] - P[0], g[:, 1] - P[1])) - yaw + 180) % 360 - 180; m = np.abs(b + 6.4) < .5; tip = g[m][g[m][:, 2].argmax()] - view * .03; W.h.set(clavicle_r=(0, q["clav_r"], 0)); sh = W.w(W.h.P[W.h.I["upperarm_r"]]); hr = sh + unit(np.array([0, 0, .92]) + view * .30 + side * .14) * .50 * W.s; ax = unit(tip - hr); hl = hr - ax * .46; back = W.M.T @ view; W.grip("r", hr, ax, back + [0, 0, .1]); a, e = hr - ax * .45, tip; V, F = TK.tube(np.linspace(a, e, 12), .0145, 14); extra.append(("pole", V, F, "pole")); V, F = TK.tube(np.linspace(e - ax * .10, e + ax * .0, 3), .020, 14); extra.append(("pole_end", V, F, "steel")); print("pole %.2f m, tip at height %.2f" % (np.linalg.norm(e - a), tip[2] - W.z0))
    W.dress().check(); mt = MT.person(f"21_{k}", 210 + k, dust=.30, **q["mat"]); mt["pole"] = MT.plastic("folk_pole", (.03, .10, .42), .4); col = bpy.data.collections.new(f"folk_2021_{k}"); W.put(col, mt)
    if k == 6:                                                         # roll of foil tape in the right hand
        i = W.h.I["middle_01_l"]; c = W.w(W.h.P[i]) + W.M @ np.array([-.030, -.02, -.035]); th = np.linspace(0, 2 * np.pi, 33)[:-1]; ring = lambda r, z: np.stack([r * np.cos(th), 0 * th + z, r * np.sin(th)], 1) @ W.M.T + c; V = np.concatenate([ring(.048, -.024), ring(.048, .024), ring(.036, .024), ring(.036, -.024)]); F = [[a * 32 + j, a * 32 + (j + 1) % 32, ((a + 1) % 4) * 32 + (j + 1) % 32, ((a + 1) % 4) * 32 + j] for a in range(4) for j in range(32)]; extra.append(("tape", V, TK.outward(V, F), "steel"))
    for n, V, F, m in extra: L.mesh(f"folk21_{k}_{n}", V, F, [mt[m]], col=col)
    print("MAN", k, W.say, round(time.time() - t0, 1)); fo = foil(at, 1.6)[0]; from folk_tack import near
    for n, v, F, *_ in W.P:                                            # does anything stand inside the foil?
        w = W.w(v); w = w[::7]; bad = 0
        for p in w:
            c, m, d = near(fo, p); m = m if m[2] > 0 or m @ view < 0 else -m
            if d < .12 and (p - c) @ m < -.004: bad += 1
        if bad: print("  in the foil:", n, bad, "of", len(w))
    L.save(out); print("BUILT", k, round(time.time() - t0, 1), "s", os.path.getsize(out) // 1000, "kB")


def all_(out, ks=range(1, 7), stem="c21", name="folk_2021"):
    import bpy, folk_lib as L
    S = L.new(); C = bpy.data.collections.new(name); S.collection.children.link(C)
    for k in ks:
        f = f"/root/work/holdstill/folk/out/{stem}_{k}.blend"
        if not os.path.exists(f): print("missing", k); continue
        with bpy.data.libraries.load(f) as (a, b): b.collections = [f"{name}_{k}"]
        C.children.link(b.collections[0])
    seen = {}
    for m in list(bpy.data.materials):
        n = m.name.split(".")[0]
        if n != m.name and n in seen: m.user_remap(seen[n]); bpy.data.materials.remove(m)
        else: seen.setdefault(n, m)
    from folk_tack import tree
    big = {}
    for o in C.all_objects:
        if o.type == "MESH" and o.name.split("_")[-1] in ("shirt", "trousers", "shoes", "gloves"): v = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", v); big.setdefault(o.name.split("_")[1], []).append((v.reshape(-1, 3), [list(p.vertices) for p in o.data.polygons]))
    TT = {k: tree(np.concatenate([v for v, F in b]), [[i + n for i in f] for (v, F), n in zip(b, np.r_[0, np.cumsum([len(v) for v, F in b])[:-1]].astype(int).tolist()) for f in F]) for k, b in big.items()}; K = sorted(TT)
    for i, a in enumerate(K):
        for b in K[i + 1:]:
            n = len(TT[a].overlap(TT[b]))
            if n: print("TOUCH", a, b, n)
    print("ALL", len(C.all_objects), "objects", sum(len(o.data.polygons) for o in C.all_objects if o.type == "MESH"), "faces"); L.save(out)


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]
    if a[0] == "one":
        for k in a[1:]: one(int(k), f"/root/work/holdstill/folk/out/c21_{k}.blend")
    else: all_(a[1] if len(a) > 1 else "/root/work/holdstill/share/folk_2021.blend")
