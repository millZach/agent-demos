"""The first maker.  add(sc, t, q="draft") puts her, her chair and her clothes into any scene as she is at second t; load() is our own test place (stage.py).
Everything goes into the collection WOMAN. Data comes from cache/woman (all.sh makes it)."""
import bpy, math, os, sys
import numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, "/root/worlds/src")
from common import film
from woman import pose
CAMERA = "kitchen"
SIDE = {"side": ((1.62, -.98, 1.16), (-.06, -.46, 1.03), 40.), "hand": ((.60, -.62, 1.12), (.02, -.10, .86), 50.), "front": ((-.25, .85, 1.30), (-.05, -.60, 1.10), 40.)}
if os.environ.get("W_SIDE") in SIDE:                       # a camera that stands still: W_SIDE=side ./W ... run.py woman ...
    CAMERA = "woman side"; _cam, _side = film.cam, [np.array(x) if k < 2 else x for k, x in enumerate(SIDE[os.environ["W_SIDE"]])]; film.cam = lambda world, t: tuple(_side) if world == CAMERA else _cam(world, t)
CACHE = "/root/worlds/cache/woman"


from woman.scene_key import key  # which built figure belongs to a second (stills; for movement cloth and hair get built for every picture)


def mesh(name, v, f, mats=(), smooth=True, col=None, attrs=None, corner=None, uv=None):
    """attrs: numbers per point, corner: numbers per face corner"""
    me = bpy.data.meshes.new(name); v = np.asarray(v, np.float32); f = np.asarray(f, np.int32); n = f.shape[1]; me.vertices.add(len(v)); me.vertices.foreach_set("co", v.ravel()); me.loops.add(f.size); me.loops.foreach_set("vertex_index", f.ravel()); me.polygons.add(len(f)); me.polygons.foreach_set("loop_start", np.arange(len(f), dtype=np.int32) * n); me.update(calc_edges=True)
    if smooth: me.polygons.foreach_set("use_smooth", np.ones(len(f), bool))
    for dom, dd in (("POINT", attrs), ("CORNER", corner)):
        for k, a in (dd or {}).items():
            a = np.ascontiguousarray(a, np.float32); q = me.attributes.new(k, "FLOAT_VECTOR" if a.ndim == 2 else "FLOAT", dom); q.data.foreach_set("vector" if a.ndim == 2 else "value", a.ravel())
    if uv is not None: me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.ascontiguousarray(uv, np.float32).ravel())
    for m in mats: me.materials.append(m)
    ob = bpy.data.objects.new(name, me); (col or bpy.context.scene.collection).objects.link(ob); return ob


def strands(name, P, r0, r1, mat, col, vary=None):
    """P [n, k, 3] world metres; thickness from root r0 to tip r1"""
    n, k = P.shape[:2]; c = bpy.data.hair_curves.new(name); c.add_curves([k] * n); c.attributes["position"].data.foreach_set("vector", np.ascontiguousarray(P, np.float32).ravel()); t = np.linspace(0, 1, k); r = np.tile(r0 + (r1 - r0) * t ** 1.6, (n, 1)); r = r * vary[:, None] if vary is not None else r; a = c.attributes.get("radius") or c.attributes.new("radius", "FLOAT", "POINT"); a.data.foreach_set("value", r.astype(np.float32).ravel()); c.materials.append(mat); o = bpy.data.objects.new(name, c); col.objects.link(o); return o


def unfold(v, f, rings=4, it=40):
    """the webs between the fingers fold over in a few places when the hand bends: evens out only those places"""
    v = v.copy(); q = v[f]; fn = np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]); fn /= np.linalg.norm(fn, axis=1)[:, None] + 1e-20; N = np.zeros_like(v)
    for k in range(3): N[:, k] = np.bincount(f.ravel(), np.repeat(fn[:, k], 4), len(v))
    N /= np.linalg.norm(N, axis=1)[:, None] + 1e-20; bad = np.zeros(len(v), bool); bad[f[(N[f] * fn[:, None]).sum(2).min(1) < .30].ravel()] = True; n0 = bad.sum()
    for _ in range(rings): bad[f[bad[f].any(1)].ravel()] = True
    g = f[bad[f].any(1)]; e = np.concatenate([g[:, [0, 1]], g[:, [1, 2]], g[:, [2, 3]], g[:, [3, 0]]]); e = np.unique(np.sort(e, 1), axis=0); u, i = np.unique(e, return_inverse=True); i = i.reshape(-1, 2); x = v[u]; m = bad[u]; c = np.bincount(i.ravel(), minlength=len(u))
    for _ in range(it): y = np.stack([np.bincount(i[:, 0], x[i[:, 1], k], len(u)) + np.bincount(i[:, 1], x[i[:, 0], k], len(u)) for k in range(3)], 1) / c[:, None]; x[m] += .6 * (y - x)[m]
    v[u] = x; print(f"  hand: {n0} folded points evened out ({bad.sum()} touched of {len(v)})"); return v


def hand(s, J, squeeze=()):
    """points of one hand and forearm in this pose. squeeze: solids (functions) the pads are flattened on"""
    d = np.load(f"{CACHE}/hand/W{s}.npz"); H = pose.HR; rest = H.rest(); B = pose.skel.BONES; arm = J["arm" + s]
    if s == "L": arm = {k: pose.MIR @ m @ pose.MIR for k, m in arm.items()}
    M = np.stack([arm[b] @ np.linalg.inv(rest[b]) if b in arm else np.eye(4) for b in B])
    def bend(v, wi, wv):
        h = np.c_[v, np.ones(len(v))]; o = np.zeros((len(v), 3))
        for q in range(wi.shape[1]): o += wv[:, q, None] * np.einsum("nij,nj->ni", M[wi[:, q]][:, :3], h)
        return o
    v, f, nails = bend(d["v"], d["wi"], d["wv"]), d["f"], []
    for i in range(5):
        q = d[f"nail{i}_v"]; b = B.index("dp%d" % (i + 1)); nails.append((np.c_[q, np.ones(len(q))] @ M[b][:3].T, d[f"nail{i}_f"], d[f"nail{i}_m"], q))
    v = unfold(v, f)
    if s == "L": v = v * [-1, 1, 1]; f = f[:, ::-1]; nails = [(a * [-1, 1, 1], b[:, ::-1], m, r) for a, b, m, r in nails]
    for fun in squeeze:                                           # flesh that would go into a key or the lid stops at it and spreads
        e = 2e-4; D = fun(v); m = D < .0009; q = v[m]; g = np.stack([fun(q + np.eye(3)[i] * e) - fun(q - np.eye(3)[i] * e) for i in range(3)], 1) / 2 / e; k = np.clip(.0009 - D[m], 0, .004); v[m] = q + g * (np.where(D[m] < 0, -D[m], 0) + .0000)[:, None] + 0 * k[:, None]
    return v, f, d, nails


def down(s, v, f, d, col, mats, n=2600):
    """small hairs of the forearm and the back of the hand. They lie towards the little finger"""
    rng = np.random.default_rng(11 + (s == "L")); r = d["rest"]; dor = d["m1"][:, 0]; w = np.clip((dor - .35) / .4, 0, 1) * np.where(r[:, 1] < -.012, 1.0, .10 * (r[:, 1] < .075)) * (1 - d["isf"]) * ~np.isin(d["wi"][np.arange(len(v)), d["wv"].argmax(1)], [i_ for i_, b_ in enumerate(pose.skel.BONES) if b_.endswith("1")]); c = f[:, 0]; a = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 3]] - v[f[:, 0]]), axis=1); p = a * w[c]; i = c[rng.choice(len(f), n, p=p / p.sum())]; q = v[f]; N = np.zeros_like(v); fn = np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]); [np.add.at(N, f[:, k], fn) for k in range(4)]; N = N[i] / np.linalg.norm(N[i], axis=1)[:, None]
    B = pose.at(key_now[0])["arm" + s]["fore2"]; y, x = B[:3, 1], B[:3, 0] * (1 if s == "R" else -1); di = y + (.55 if s == "R" else .55) * x + rng.normal(0, .28, (n, 3)); di -= N * (di * N).sum(1)[:, None]; di /= np.linalg.norm(di, axis=1)[:, None]; l = rng.gamma(5., .0012, n) + .0012; t = np.linspace(0, 1, 7)[None, :, None]; st = rng.uniform(.18, .55, n)[:, None, None]; P = v[i][:, None] + l[:, None, None] * (di[:, None] * t + N[:, None] * st * t * (1.35 - t)) - N[:, None] * .0001; strands("W_down" + s, P, .000013, .000004, mats.hair("W_downm", .42, .5, .3), col)


key_now = ["up"]


def solids(k, T=None):
    from woman import touch
    if k == "push": q = touch.shut(T); return [lambda P: touch.lid(P, q)]
    return {"type": [touch.deck], "click": [touch.deck], "up": []}[k]


def nearest(what, k, T):
    """sweatshirt or body of this moment. While the lid goes down there are several (hoodie_push_7.60.npz, body_push_7.60.npz ...): the nearest"""
    p = f"{CACHE}/{what}_{k}.npz"
    if k == "push":
        import glob
        q = sorted(glob.glob(f"{CACHE}/{what}_push_[0-9]*.npz"), key=lambda x: abs(float(x[:-4].split("_")[-1]) - T))
        if q: return q[0]
    return p


def cloth_file(k, T): return nearest("hoodie", k, T)


def under(v, f, hv, hf, what, zmax=9., deep=.012, gap=.0055, rings=4, it=24, keep=None):
    """neck skin or shirt that would come through the cloth goes inwards along its own normal until it lies `gap` below the cloth, with a soft edge;
    keep: round pieces (centre and radius in mm) that stay as they are, the lower jaw"""
    from mathutils.bvhtree import BVHTree
    q = v[f]; fn = np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]); N = np.stack([np.bincount(f.ravel(), np.repeat(fn[:, k], 4), len(v)) for k in range(3)], 1); N /= np.linalg.norm(N, axis=1)[:, None] + 1e-20
    if ((q.mean(1) - v.mean(0)) * fn).sum() < 0: N = -N
    c = np.flatnonzero(v[:, 2] < zmax); lo, hi = v[c].min(0) - .05, v[c].max(0) + .05; m = ((hv[hf] > lo) & (hv[hf] < hi)).all(2).any(1); u, i = np.unique(hf[m], return_inverse=True); tr = BVHTree.FromPolygons(hv[u].tolist(), i.reshape(-1, 3).tolist())
    def depth(v, far):
        """how far the cloth lies under each point, seen from inside (0 = nothing within reach)"""
        o = v - N * deep; h = [tr.ray_cast(o[a], N[a], far)[3] for a in c]; d = np.zeros(len(v)); d[c] = [0. if x is None else far - x for x in h]; return d
    d = depth(v, deep + gap); n0 = int((d > gap).sum()); w = d.copy(); cnt = np.bincount(f.ravel(), minlength=len(v)) + 1e-20
    for _ in range(rings): x = np.repeat(w[f].max(1), 4); w = w.copy(); np.maximum.at(w, f.ravel(), x)
    for _ in range(it): w = np.bincount(f.ravel(), np.repeat(w[f].mean(1), 4), len(v)) / cnt
    w = np.maximum(w, d)
    if keep is not None: q = (np.linalg.norm(v[:, None] * 1e3 - keep[None, :, :3], axis=2) - keep[None, :, 6]).min(1); q = np.clip((q - 5) / 14, 0, 1); w = w * q * q * (3 - 2 * q)
    v2 = v - N * w[:, None]; n1 = int((depth(v2, deep) > 0).sum())
    print(f"  {what}: {n0} points stood outside the cloth, {n1} after moving in by at most {w.max() * 1e3:.1f} mm"); under.w = w; return v2


def neckcut(v, f, w, J):
    """skin that lies under the sweatshirt and can never be seen is left out: shoulders and back below the collar, and in front the fold between chin and collar, that shone red against the lamp, gets a skin that lets no light through"""
    c = v[f].mean(1); a, b = np.asarray(J["C7"]), np.asarray(J["notch"]); u = np.clip((c - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1); far = (np.linalg.norm(c - a - u[:, None] * (b - a), axis=1) > .088) & (c[:, 2] < a[2] + .02); q = (c - J["head"]) @ np.asarray(J["Rh"]); fold = (w[f].min(1) > .0025) & (q[:, 1] > -.055) & (q[:, 2] < -.085); print(f"  neck: {int(far.sum())} faces under the collar left out, {int(fold.sum())} in the fold without light through them"); return f[~far], fold[~far]


def teecut(v, f, part, J):
    """of the T-shirt only the collar (8.5 cm round the neck) and the waist can ever be seen; the rest is left out, so nothing can come through the back of the hoodie"""
    c = v[f].mean(1); a, b = np.asarray(J["C7"]), np.asarray(J["notch"]); u = np.clip((c - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1); near = np.linalg.norm(c - a - u[:, None] * (b - a), axis=1) < .085
    return (part != 0) | near | (c[:, 2] < J["hip"][2] + .16)


def add(sc, t, q="draft"):
    if q in ("move", "real"): from woman import moving; return moving.add(sc, t, q)
    from woman import mats, gear, touch
    try:
        from kitchen import laptop
        if abs(laptop.shut(t) - touch.shut(t)) > .004: print("WARNING: the lid in kitchen/laptop.py moves differently now, change touch.shut")
    except Exception as e: print("no kitchen to compare the lid with:", e)
    k = key(t); T = min(max(t, pose.LIDTIME[0]), pose.LIDTIME[1]) if k == "push" else k; key_now[0] = T; J = pose.at(T); col = bpy.data.collections.new("WOMAN"); sc.collection.children.link(col); final = q != "draft"
    skin, nail, face = mats.skin_hands(), mats.nails(), mats.skin_face()
    # hands and forearms
    for s in "RL":
        v, f, d, nails = hand(s, J, solids(k, T)); mesh("W_hand" + s, v, f, [skin], col=col, attrs={a: d[a] for a in ("rest", "m1", "m2", "m3", "m4", "thin")})
        for i, (a, b, m, r) in enumerate(nails): mesh(f"W_nail{s}{i}", a, b, [nail], col=col, attrs=dict(m1=m, rest=r))
        down(s, v, f, d, col, mats)
    a = J["armL"]["fore2"]; w = J["wrL"] - a[:3, 1] * .026; q = np.linspace(0, 2 * math.pi, 33)[:-1]; gear.curve("W_hairtie", [np.stack([w + a[:3, 0] * math.cos(b) * .0268 + a[:3, 2] * (math.sin(b) * .0205 - .0012) + a[:3, 1] * (.0035 * math.sin(b * 2 + 1)) for b in q])], .0016, mats.plain("W_tie", (.018, .016, .018), .8, bump=.0002), col, 3, True)
    # head
    d = np.load(f"{CACHE}/head_{k}.npz"); hv = d["v"]; p = cloth_file(k, T)
    from woman import jaw; cl = np.load(p) if os.path.exists(p) else None; hv = under(hv, d["f"], cl["v"], cl["f"], "neck", J["C7"][2] + .075, keep=jaw.jaw_(J, pose.numbers(k)["jaw"])) if cl is not None else hv
    hf_, fold = neckcut(hv, d["f"], under.w, J) if cl is not None else (d["f"], np.zeros(len(d["f"]), bool)); o = mesh("W_head", hv, hf_, [face, mats.plain("W_fold", (.055, .026, .018), .8)], col=col, attrs=dict(rest=d["rest"], z1=d["z1"], z2=d["z2"])); o.data.polygons.foreach_set("material_index", fold.astype(np.int32))
    # what is under the hoodie and below it
    d = np.load(nearest("body", k, T)); bv = under(d["v"].astype(float), d["f"], cl["v"], cl["f"], "shirt", deep=.035) if cl is not None else d["v"]; keep = teecut(bv, d["f"], d["part"], J) if cl is not None else np.ones(len(d["f"]), bool); o = mesh("W_body", bv, d["f"][keep], [mats.knit_dark("W_tee", (.42, .41, .39)), mats.knit_dark("W_leggings", (.0115, .0115, .0135), .8), mats.knit_dark("W_socks", (.235, .205, .165), 2.2)], col=col, attrs=dict(rest=d["v"])); o.data.polygons.foreach_set("material_index", d["part"][keep].astype(np.int32))
    # hoodie
    p = cloth_file(k, T)
    if os.path.exists(p):
        d = np.load(p); c = d["c"].reshape(-1, 6); uv = c[:, :2]; pan = c[:, 5]; nm = list(d["names"]); front = pan == nm.index("F"); stain = np.exp(-(((uv[:, 0] - .055) / .012) ** 2 + ((uv[:, 1] - .30) / .016) ** 2) ** 2) * front; slv = np.isin(pan, [nm.index("SR"), nm.index("SL")]); stain = np.maximum(stain, .8 * np.exp(-(((uv[:, 0] + .04) / .010) ** 2 + ((uv[:, 1] - .10) / .007) ** 2) ** 2) * (pan == nm.index("SR"))); worn = np.clip(slv * np.exp(-((uv[:, 1] - .16) / .09) ** 2) * .8 + (c[:, 3] < .012) * .5, 0, 1)
        o = mesh("W_hoodie", d["v"], d["f"], [mats.jersey()], col=col, uv=uv, corner=dict(seam=np.minimum(c[:, 2], c[:, 3] + .012 * (c[:, 4] < .5) - .010 * (c[:, 4] < .5)), rib=c[:, 4], stain=stain, worn=worn)); m = o.modifiers.new("thick", "SOLIDIFY"); m.thickness, m.offset, m.use_rim, m.use_even_offset = .0026, -1, True, False
        c = d["pc"].reshape(-1, 6); o = mesh("W_pocket", d["pv"], d["pf"], [mats.jersey()], col=col, uv=c[:, :2] + .5, corner=dict(seam=c[:, 2], rib=c[:, 4] * 0, stain=c[:, 4] * 0, worn=np.exp(-(c[:, 2] / .008) ** 2) * .6)); m = o.modifiers.new("thick", "SOLIDIFY"); m.thickness, m.offset, m.use_even_offset = .0022, -1, False
        cord = mats.plain("W_cord", (.40, .39, .37), .9, bump=.0002)
        for l in d["cords"]: gear.curve("W_cord", [l], np.interp(np.linspace(0, 1, len(l)), [0, .93, .94, .97, .975, 1], [.0021, .0021, .0034, .0034, .0024, .0030]), cord, col, 2)
        F = d["fuzz"]; F = F if final else F[::4]; strands("W_fuzz", F, .0000085, .000004, mats.fuzz(), col)
    # hair
    h = np.load(f"{CACHE}/hair_{k}.npz"); H, H2, H3 = mats.hair(), mats.hair("W_hair_fine", .30, .30, .24), mats.hair("W_hair_baby", .44, .34, .26); fat = 1.4 if k == "up" else 1.; rng = np.random.default_rng(1)
    for n, a, b in (("scalp", 44e-6, 34e-6), ("knot", 44e-6, 30e-6), ("curls", 44e-6, 24e-6), ("stray", 38e-6 * fat, 20e-6 * fat), ("wisp", 58e-6 * fat, 30e-6 * fat), ("fly", 52e-6 * fat, 28e-6 * fat), ("baby", 28e-6 * fat, 13e-6 * fat), ("brows", 42e-6, 12e-6), ("lashes", 50e-6, 10e-6)):
        if n not in h: continue
        P = h[n]; P = P[::3] if not final and n in ("scalp", "knot") else P; w = 1.6 if not final and n in ("scalp", "knot") else 1.; strands("W_hair_" + n, P, a * w, b * w, H3 if n == "baby" else H2 if n in ("stray", "wisp", "fly") else H, col, rng.uniform(.75, 1.2, len(P)))
    R, U = J["Rh"], h["core"]; me = bpy.data.meshes.new("W_knotcore"); import bmesh; bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1.0); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new("W_knotcore", me); col.objects.link(o); M = Matrix(R.tolist()).to_4x4(); M.translation = Vector(U); o.matrix_world = M @ Matrix.Diagonal((.019, .017, .017, 1)); me.materials.append(mats.plain("W_core", (.010, .006, .004), .8, spec=.1))
    metal = mats.plain("W_metal", (.62, .55, .44), .22, 1.0); gear.pencil(col, *h["pencil"], dict(paint=mats.plain("W_paint", (.62, .36, .035), .34), wood=mats.plain("W_pw", (.46, .30, .17), .7), lead=mats.plain("W_lead", (.03, .03, .032), .35), metal=mats.plain("W_fer", (.55, .52, .42), .3, 1.0), rubber=mats.plain("W_rub", (.50, .21, .17), .8)))
    gear.glasses(col, J, metal, mats.glass()); gear.chair(col, mats.wood_chair())
    return col


def load(sc, t, q="draft"):
    if q in ("move", "real"):                                # the simple grey kitchen with its real lid, and she in it; "real": the finished room with its own light
        from kitchen import scene as ks
        got = ks.load(sc, t, os.environ.get("W_ROOM", "draft") if q == "real" else q, her=False); add(sc, t, q); return got if CAMERA == "kitchen" else {}
    from woman import stage
    stage.build(sc, t, q); add(sc, t, q); return stage.lens(t)
