"""The ground on our way, for a scene that already holds the lead's land. Inside Blender.

    sys.path.append("<project>/walk"); import api as walk          (or load this file by path if another api.py is in the way)
    walk.load()                     adds the pool, floor and gap, takes the same places out of the lead's meshes
    walk.rings(t, eye)              the water as the eye sees it at film time t; perfectly still before the touch"""
import bpy, math, os, pathlib, sys
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parent.parent
for q in (str(ROOT / "src"), str(ROOT / "walk")):
    if q not in sys.path: sys.path.append(q)
import importlib.util, land_scene, plan, scatter, slowlight as SL
def _mine(name):
    """My own file by its place: plants/, runner/ and giant/ have a mats.py too, and a plain import takes whichever comes first."""
    n = f"walk_{name}"
    if n not in sys.modules: q = importlib.util.spec_from_file_location(n, ROOT / "walk" / f"{name}.py"); m = importlib.util.module_from_spec(q); sys.modules[n] = m; q.loader.exec_module(m)
    return sys.modules[n]
mats = _mine("mats")
TEX = ROOT / "tex"; NIGHT = .22; _o = {}; DRAFT = tuple(os.environ.get("WALK_DRAFT", "").split())          # DRAFT = ("gap",) or WALK_DRAFT=gap: take my draft out/walk/walk_gapn.npz, for my own test pictures
def _file(name): return ROOT / "out" / "walk" / f"walk_{name}n.npz" if name in DRAFT else TEX / f"walk_{name}.npz"
def _open(name, only=None):
    z = np.load(_file(name)); out = {}
    for k in z.files:
        n, _, a = k.partition("/")
        if not a or (only and n not in only): continue
        v = z[k]; v = (v / 65535.0) ** 2 if v.dtype == np.uint16 else v / 255.0 if v.dtype == np.uint8 and a != "kind" else v; out.setdefault(n, {})[a] = v.astype("f4") if v.dtype.kind == "f" else v
    return out
def cut_faces(co, q, inside, more, step=.012, tri=None):
    """Take a place (function of x, y) out of a mesh of squares (q) and triangles (tri). Faces that lie across the border are first divided into pieces of about a centimetre, so however large they are no gap opens; a triangle there becomes three squares first (corner, middle of a side, middle, middle of the other side), all others stay triangles. more: numbers per point (n, w), carried along. Returns points, squares, triangles, numbers, how many went, how many were cut."""
    tri = np.zeros((0, 3), "i4") if tri is None else tri; lost = 0
    if len(tri):
        a, b, d = (co[tri[:, k]] for k in range(3)); c = np.stack([inside(p[:, 0], p[:, 1]) for p in (a, b, d, (a + b) / 2, (b + d) / 2, (d + a) / 2, (a + b + d) / 3)]); out, over = c.all(0), c.any(0) & ~c.all(0); T = tri[over]; lost = int(out.sum()); tri = tri[~out & ~over]
        if len(T):
            a, b, d = T.T; m = len(T); ab, bd, da, mid = (len(co) + m * k + np.arange(m) for k in range(4)); new = lambda v: np.concatenate([v, (v[a] + v[b]) / 2, (v[b] + v[d]) / 2, (v[d] + v[a]) / 2, (v[a] + v[b] + v[d]) / 3]).astype("f4")
            co, more, q = new(co), {k: new(v) for k, v in more.items()}, np.concatenate([q] + [np.stack(f, -1) for f in ((a, ab, mid, da), (b, bd, mid, ab), (d, da, mid, bd))]).astype("i4")
    at = inside(co[:, 0], co[:, 1]); c = at[q]; m = co[q].mean(1); mid = inside(m[:, 0], m[:, 1]); gone = c.all(1) & mid; cross = ~gone & (c.any(1) | mid); P, F, A, n = [co], [q[~gone & ~cross]], {k: [v] for k, v in more.items()}, len(co); Q = q[cross]
    if not gone.any() and not cross.any() and not lost: return co, q, tri, more, 0, 0
    e = np.linalg.norm(co[Q] - co[np.roll(Q, -1, 1)], axis=2).max(1) if len(Q) else np.zeros(0); K = np.ceil(e / step).clip(1, 14).astype(int)
    for k in np.unique(K):
        I = Q[K == k]; u = np.linspace(0, 1, k + 1); V, U = np.meshgrid(u, u, indexing="ij"); W = np.stack([(1 - U) * (1 - V), U * (1 - V), U * V, (1 - U) * V], -1).reshape(-1, 4).astype("f4"); g = np.arange((k + 1) ** 2).reshape(k + 1, k + 1); cell = np.stack([g[:-1, :-1], g[:-1, 1:], g[1:, 1:], g[1:, :-1]], -1).reshape(-1, 4)
        new = np.einsum("gc,fcd->fgd", W, co[I]).reshape(-1, 3); f = (cell[None] + (np.arange(len(I)) * len(W))[:, None, None]).reshape(-1, 4); t = new[f].mean(1); f = f[~inside(t[:, 0], t[:, 1])]; P.append(new); F.append(f + n); n += len(new); [A[x].append(np.einsum("gc,fcd->fgd", W, v[I]).reshape(-1, v.shape[1])) for x, v in more.items()]
    P, F = np.concatenate(P), np.concatenate(F); used = np.zeros(len(P), bool); used[F.ravel()] = True; used[tri.ravel()] = True; to = np.cumsum(used) - 1; return P[used].astype("f4"), to[F].astype("i4"), to[tri].astype("i4"), {k: np.concatenate(v)[used].astype("f4") for k, v in A.items()}, int(gone.sum()) + lost, int(cross.sum())
def clear(inside, names=("near", "ledge", "rest")):
    """Take a place (function of x, y) out of meshes: the lead's (squares) or mine (squares and triangles)."""
    for n in names:
        o = bpy.data.objects.get(n)
        if not o or o.type != "MESH": continue
        me = o.data; co = np.empty(len(me.vertices) * 3, "f4"); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); q = np.empty(len(me.loops), "i4"); me.loops.foreach_get("vertex_index", q); at0 = np.empty(len(me.polygons), "i4"); me.polygons.foreach_get("loop_start", at0); size = np.diff(np.append(at0, len(q))); more, kind = {}, {}
        if not np.isin(size, (3, 4)).all(): raise ValueError(f"walk: {n} has faces with more than four corners")
        sq, tr = (q[at0[size == k][:, None] + np.arange(k)] for k in (4, 3))
        for at in me.attributes:
            w, key = {"FLOAT": (1, "value"), "FLOAT_VECTOR": (3, "vector"), "FLOAT_COLOR": (4, "color"), "BYTE_COLOR": (4, "color")}.get(at.data_type, (0, ""))
            if w and at.domain == "POINT" and at.name != "position" and not at.name.startswith("."): b = np.empty(len(co) * w, "f4"); at.data.foreach_get(key, b); more[at.name] = b.reshape(-1, w); kind[at.name] = (at.data_type, key)
        co, sq, tr, more, gone, cut_ = cut_faces(co, sq, inside, more, tri=tr)
        if not gone and not cut_: continue
        q = np.concatenate([sq.ravel(), tr.ravel()]).astype("i4"); start = np.concatenate([np.arange(len(sq)) * 4, len(sq) * 4 + np.arange(len(tr)) * 3]).astype("i4")
        new = bpy.data.meshes.new(n + " open"); new.vertices.add(len(co)); new.vertices.foreach_set("co", co.ravel()); new.loops.add(len(q)); new.loops.foreach_set("vertex_index", q); new.polygons.add(len(start)); new.polygons.foreach_set("loop_start", start); new.polygons.foreach_set("use_smooth", np.ones(len(start), bool))
        for k, v in more.items(): new.attributes.new(k, kind[k][0], "POINT").data.foreach_set(kind[k][1], np.ascontiguousarray(v).ravel())
        new.update(); [new.materials.append(x) for x in me.materials]; o.data = new; bpy.data.meshes.remove(me); print(f"walk: {gone} faces taken out of {n}, {cut_} cut at the border")
def thin_stones(inside):
    """Take the lead's stones out of a place."""
    for o in bpy.data.objects:
        if not o.name.startswith("stones") or o.type != "MESH" or "rot" not in o.data.attributes: continue
        me = o.data; n = len(me.vertices); co = np.empty(n * 3, "f4"); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); ok = ~inside(co[:, 0], co[:, 1])
        if ok.all(): continue
        new = bpy.data.meshes.new(me.name); new.vertices.add(int(ok.sum())); new.vertices.foreach_set("co", co[ok].ravel())
        for a, t, w, key, dt in (("rot", "FLOAT_VECTOR", 3, "vector", "f4"), ("size", "FLOAT_VECTOR", 3, "vector", "f4"), ("pick", "INT", 1, "value", "i4")): b = np.empty(n * w, dt); me.attributes[a].data.foreach_get(key, b); new.attributes.new(a, t, "POINT").data.foreach_set(key, b.reshape(n, w)[ok].ravel())
        o.data = new
def in_pool(x, y):
    return np.hypot(x - 4, y - 35) < 7.75
def solid(name, d, mat):
    """A mesh from points, squares and triangles with numbers per point. Colours take one byte each, nothing is stored twice."""
    co, q = d["co"], [d[k] for k in ("face", "tri") if k in d and len(d[k])]; me = bpy.data.meshes.new(name)
    if not q: o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); return o                      # film.py thins what is far away; of a small thing nothing may be left then
    me.vertices.add(len(co)); me.vertices.foreach_set("co", np.ascontiguousarray(co, "f4").ravel()); n = np.concatenate([np.full(len(f), f.shape[1], "i4") for f in q]); me.loops.add(int(n.sum())); me.loops.foreach_set("vertex_index", np.concatenate([np.ascontiguousarray(f, "i4").ravel() for f in q])); me.polygons.add(len(n)); me.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(n)[:-1]]).astype("i4")); me.polygons.foreach_set("use_smooth", np.ones(len(n), bool)); me.materials.append(mat); me.update()
    for k, v in d.items():
        if k in ("co", "face", "tri"): continue
        if v.ndim == 2: me.attributes.new(k, "BYTE_COLOR", "POINT").data.foreach_set("color", np.concatenate([v, np.ones((len(v), 1), "f4")], 1).astype("f4").ravel())
        else: me.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", v.astype("f4").ravel())
    me.attributes.new("place", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.ascontiguousarray(co, "f4").ravel()); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); return o
_whole, _p = solid, {}                                                                          # film.py thins what solid() makes; the prints move point by point and need every one
def _prints(mat):
    """The floor where the second giant steps while we look (walk/floor.py live()): one mesh that is pressed down step by step, and the water that then rises in each print."""
    _p.clear(); f = _file("prints")
    if not f.exists(): return {}
    z = np.load(f); g = lambda k: z[k].astype("f4") if z[k].dtype.kind == "f" else z[k]; d = {k[2:]: g(k) for k in z.files if k.startswith("p/")}; T = z["steps"]; o = {"prints": _whole("walk prints", d, mat)}; w = mats.seep()
    for n in range(len(T)): r = z[f"s{n}/ring"]; me = bpy.data.meshes.new(f"walk seep {n}"); me.from_pydata([tuple(v) for v in r], [], [list(range(len(r)))[::-1]]); me.materials.append(w); q = bpy.data.objects.new(me.name, me); bpy.context.collection.objects.link(q); q.location.z = -60; q.visible_shadow = False; o[me.name] = q
    _p.update(ob=o["prints"], co=d["co"], col=d["col"], wet=d["wet"], T=T, s=[(g(f"s{n}/i"), g(f"s{n}/z"), g(f"s{n}/c"), g(f"s{n}/w")) for n in range(len(T))], seep=[o[f"walk seep {n}"] for n in range(len(T))], now=None); return o
def _press(t, e):
    """Puts the clay under the second giant's feet and the water in its prints as the eye e sees them at film time t. A pure function of t."""
    if not _p: return
    T, on, moving = _p["T"], [], False
    for n, (x, y, land, leave, lo, hi) in enumerate(T):
        te = t - math.dist((x, y, -6.0), e) / 4; q = (te - land + .04) / .34; on.append(-1 if -.8 < q < 1.8 else float(q > 0)); moving |= on[-1] < 0; k = 1 - math.exp(-max(te - leave - .12, 0) / 1.7); _p["seep"][n].location.z = lo - .004 + (hi - lo + .004) * k if te > leave + .12 else -60
    if on == _p["now"] and not moving: return
    co, col, wet = _p["co"].copy(), _p["col"].copy(), _p["wet"].copy()
    for n, k in enumerate(on):
        if k == 0: continue
        i, z, c, w = _p["s"][n]
        if k < 0: a = np.clip((t - np.linalg.norm(_p["co"][i] - np.asarray(e, "f4"), axis=1) / 4 - T[n][2] + .04) / .34, 0, 1); k = a * a * (3 - 2 * a); c = c * k[:, None]
        co[i, 2] += z * k; col[i] += c; wet[i] += w * k
    me = _p["ob"].data; me.vertices.foreach_set("co", co.ravel()); me.attributes["col"].data.foreach_set("color", np.concatenate([col.clip(.004, .9), np.ones((len(col), 1), "f4")], 1).ravel()); me.attributes["wet"].data.foreach_set("value", wet.clip(0, 1)); me.update(); _p["now"] = on
def _trails():
    """The land's own mesh gets the giants' real footprints instead of the round hollows it was made with (walk/floor.py land_fix())."""
    f, o = _file("near"), bpy.data.objects.get("near")
    if not f.exists() or not o or "round" in o: return
    z = np.load(f); me = o.data; n = len(me.vertices); co = np.empty(n * 3, "f4"); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); w = np.zeros(n, "f4"); c = np.empty(n * 3, "f4"); me.attributes["col"].data.foreach_get("vector", c); c = c.reshape(-1, 3); has = "wet" in me.attributes; has and me.attributes["wet"].data.foreach_get("value", w); hit = 0; X, Y = co[:, 0].copy(), co[:, 1].copy()
    for k in sorted({q.split("/")[0] for q in z.files}):
        x0, y0, dx = z[k + "/at"]; dz = z[k + "/dz"].astype("f4"); H, W = dz.shape; u, v = (X - x0) / dx, (Y - y0) / dx; m = np.flatnonzero((u >= 0) & (v >= 0) & (u < W - 1.001) & (v < H - 1.001)); i, j = v[m].astype(int), u[m].astype(int); a, b = v[m] - i, u[m] - j
        def at(A): A = A.astype("f4"); s = (slice(None),) + (None,) * (A.ndim - 2); return (A[i, j] * (1 - b)[s] + A[i, j + 1] * b[s]) * (1 - a)[s] + (A[i + 1, j] * (1 - b)[s] + A[i + 1, j + 1] * b[s]) * a[s]
        co[m, 2] += at(dz); c[m] *= at(z[k + "/col"]); w[m] = np.clip(w[m] + at(z[k + "/wet"]), 0, 1); hit += len(m)
    me.vertices.foreach_set("co", co.ravel()); me.attributes["col"].data.foreach_set("vector", c.ravel()); has and me.attributes["wet"].data.foreach_set("value", w); me.update(); o["round"] = 0; print(f"walk: the giants' real footprints put into the land, {hit} points")
def load(what=("pool", "floor", "gap"), night=NIGHT, mirror=.75):
    o = {}; sm = mats.shore(night)
    if "pool" in what:
        clear(in_pool); thin_stones(lambda x, y: np.hypot(x - 4, y - 35) < 7.6); o.update({n: solid("walk " + n, d, sm) for n, d in _open("pool").items()}); old = bpy.data.objects.get("pool")
        if old: bpy.data.objects.remove(old)
        z = _open("stones"); some = z.pop("some"); o.update({n: solid("walk " + n, d, mats.river(night) if "tide" in d else sm) for n, d in z.items()}); o.update(_grit(some, "some", night))
        o["water"] = _water(mirror); o["floating"] = _floating(); o.update(_leaf(night)); o.update(_signs())
    if "floor" in what:
        z = np.load(_file("floor")); cov = z["cover"]; x0, y0, dx = z["cover_at"]
        def inside(x, y): i, j = np.floor((x - x0) / dx + .5).astype(int), np.floor((y - y0) / dx + .5).astype(int); m = (i >= 0) & (j >= 0) & (i < cov.shape[1]) & (j < cov.shape[0]); return m & cov[j.clip(0, cov.shape[0] - 1), i.clip(0, cov.shape[1] - 1)]
        _trails(); clear(inside); y = _open("floor", ("floor",)); o["floor"] = solid("walk floor", y["floor"], sm); o.update(_prints(sm)); _press(0.0, plan.eye(0.0)[0]); o.update(_grit({k.split("/")[1]: z[k] for k in z.files if k.startswith("grit/")}, "grit", night))
    if "gap" in what and (TEX / "walk_gap.npz").exists():
        z = np.load(_file("gap")); cov = z["cover"]; x0, y0, dx = z["cover_at"]
        def inside(x, y, cov=cov): i, j = np.floor((x - x0) / dx + .5).astype(int), np.floor((y - y0) / dx + .5).astype(int); m = (i >= 0) & (j >= 0) & (i < cov.shape[1]) & (j < cov.shape[0]); return m & cov[j.clip(0, cov.shape[0] - 1), i.clip(0, cov.shape[1] - 1)]
        mine = lambda x, y: (x > -1.75) & (x < 3.57) & (y > 5.7) & (y < 11.2)
        def here(n): return [q.name for q in bpy.data.objects if q.type == "MESH" and q.name.startswith(n) and q.name[len(n):].isdigit() and min(c[0] for c in q.bound_box) < 4.8 and max(c[0] for c in q.bound_box) > -2.8 and min(c[1] for c in q.bound_box) < 11.2 and max(c[1] for c in q.bound_box) > 4.6]
        clear(inside); clear(inside, here("lid")); clear(mine, here("wall")); swept = z["swept"] if "swept" in z.files else cov; thin_stones(lambda x, y: inside(x, y, swept) & (y > 4.6)); cm = mats.cliff(night); o.update({"gap " + n: solid("walk gap " + n, d, cm if n in ("rock", "lip") else mats.broken(night) if "fresh" in d else sm) for n, d in _open("gap", ("rock", "ground", "lip", "edge", "slab", "skin")).items()}); o.update(_grit({k.split("/")[1]: z[k] for k in z.files if k.startswith("grit/")}, "chips", night))
    _o.update(o); return o
def _grit(p, name, night):
    """The lead's twelve broken shapes as many small copies, dark and pale."""
    shapes = np.load(TEX / "stones.npz"); out = {}; ms = [bpy.data.materials.get(n) or mats.stone(n, k, s, c, night) for n, k, s, c in (("walk stone dark", "dark", .5, (.085, .072, .070, 1)), ("walk stone pale", "pale", .6, (.36, .30, .24, 1)))]
    for w in (0, 1):
        for lod in range(3):
            q = (p["lod"] == lod) & (p["pale"] == w)
            if q.any(): c = scatter.shapes(f"walk {name} {w}{lod}", [scatter.mesh(f"walk{name}{w}{lod}_{i:02d}", shapes[f"v{i}_{lod}"], shapes[f"f{i}_{lod}"], ms[w]) for i in range(12)]); out[f"{name}{w}{lod}"] = scatter.copies(f"walk {name}{w}{lod}", p["co"][q], p["rot"][q], p["scale"][q], p["kind"][q], c)
    return out
def _water(mirror):
    """One sheet of rings around the place we touch, finest there."""
    x0, y0 = TOUCH; r = np.concatenate([[.0004], np.arange(.001, .42, .001), np.geomspace(.42, 12, 90)[1:]]); a = np.linspace(0, 2 * math.pi, 361)[:-1]; A, Rr = np.meshgrid(a, r); P = np.stack([x0 + np.cos(A) * Rr, y0 + np.sin(A) * Rr, np.full(A.shape, plan.WATER)], -1); k = np.hypot(P[..., 0] - 4, P[..., 1] - 35); s = np.maximum(1, k / 6.3); P[..., 0] = 4 + (P[..., 0] - 4) / s; P[..., 1] = 35 + (P[..., 1] - 35) / s
    ob = land_scene.grid("walk water", P[::-1], mats.water(mirror), wrap=True, flow=np.zeros(P.shape, "f4")); ob.data.attributes["flow"].name = "ripple"; ob["rest"] = plan.WATER; ob.data.attributes.new("drift", "FLOAT_VECTOR", "POINT"); return ob
def _floating():
    """Flat torn flakes and short threads of dull grey-brown and bone, half sunk, in the thin rafts that still air pushes together (places: skins.film)."""
    z = np.load(TEX / "walk_float.npz"); r = np.random.default_rng(3); shp = []; tones = [(.150, .118, .090), (.240, .200, .152), (.400, .350, .285), (.095, .075, .060), (.300, .255, .200), (.190, .155, .120), (.460, .405, .335), (.125, .100, .082), (.260, .220, .165), (.420, .380, .315), (.170, .138, .105), (.110, .090, .072)]
    for i, c in enumerate(tones):
        m = mats.bits(f"walk bit {i}", c, .85)
        if i >= 8: n = 18; t = np.linspace(-1, 1, n); bend = np.cumsum(np.cumsum(r.normal(0, .035, n))); y = bend - np.polyval(np.polyfit(t, bend, 1), t); w = .030; V = np.concatenate([np.stack([t, y + dy, 0 * t + dz], -1) for dy, dz in ((w, 0), (0, w), (-w, 0))]); a = np.arange(n - 1); F = np.concatenate([np.stack([a + k * n, a + 1 + k * n, a + 1 + (k + 1) * n, a + (k + 1) * n], -1) for k in (0, 1)])[:, ::-1]
        else:
            n = int(r.integers(11, 17)); a = np.sort(r.uniform(0, 2 * math.pi, n)); long = r.uniform(.45, .85); R = np.clip(r.normal(.82, .17, n), .45, 1.0); ring = np.stack([np.cos(a) * R, np.sin(a) * R * long], -1); tw, cu = r.normal(0, .10), r.uniform(.02, .16); V = np.concatenate([[[0, 0]], ring * .55, ring]); V = np.c_[V, tw * V[:, 0] * V[:, 1] + cu * (V ** 2).sum(1) - .03 + r.normal(0, .012, len(V))]; j = np.arange(n); k = (j + 1) % n
            F = np.concatenate([np.stack([0 * j, 1 + j, 1 + k], -1), np.stack([1 + j, 1 + n + j, 1 + n + k], -1), np.stack([1 + j, 1 + n + k, 1 + k], -1)])
        shp.append(scatter.mesh(f"walkbit_{i:02d}", V.astype("f4"), F, m, smooth=False))
    return scatter.copies("walk floating", z["co"], z["rot"], z["size"][:, None].repeat(3, 1), z["kind"], scatter.shapes("walk bits", shp))
def _signs():
    """The few dry things that float beside our mirrored face, and tell that it is water (walk/signs.py)."""
    if not (TEX / "walk_signs.npz").exists(): return {}
    z = np.load(TEX / "walk_signs.npz"); m = mats.scrap(); return {"sign " + n: solid("walk sign " + n, {k: z[f"{n}/{k}"] for k in ("co", "face", "col", "thin")}, m) for n in sorted({k.split("/")[0] for k in z.files if "/" in k})}
# single things: a dead leaf on the lower step of the right-hand stone, a small folded leaf on the water against the left-hand one, a scroll on top of it. Piece of plants/litter.py, place, turns (degrees), size
LEAVES = [(0, (2.42, 30.16, -6.372), (0, 0, 75), .16)]                       # on the left stone. None on the water: in a mirror full of sky a single thing seems to hang in the air
def _leaf(night):
    """Needs the plants builder's code; without it the pool simply has no leaves."""
    out = {}
    try:
        if str(ROOT) not in sys.path: sys.path.append(str(ROOT))
        from plants import api as P
        for i, at, turn, size in LEAVES: q = P.plant("litter", i, at=at, size=size, night=night); q.rotation_euler = [math.radians(v) for v in turn]; q.name = f"walk leaf {i}"; out[q.name] = q
    except Exception as e: print("walk: no leaves,", type(e).__name__, e)
    return out
TOUCH = (3.194, 30.515)                                                                 # where the muzzle meets the water at plan.TOUCH
BREATH = dict(on=22.85, off=24.17, crest=.0075, lean=.0062, creep=.055)                   # our own breath on the water before we touch it: first and last moment (the water's own time), metres from crest to crest, how steep, how fast the rings creep outward in the pictures (the real ones run past more than one crest per picture)
SIPS = [(0.0, .0060), (.34, .0022), (.62, .0026), (.98, .0020), (1.30, .0024)]          # seconds after the touch, how far it draws the water up (metres)
_w = {}
def blown(te, r):
    """How strongly we breathe on the water, for places r metres from the point under our nostrils: weak from high above, growing as we come down, over before we touch."""
    soft = lambda v: np.clip(v, 0, 1) ** 2 * (3 - 2 * np.clip(v, 0, 1)); b = BREATH; s = te - r / .39; return soft((s - b["on"]) / .45) * (.35 + .65 * soft((s - 23.15) / .75)) * soft((b["off"] - s) / .17) * soft((24.22 - te) / .10) * (1 + .28 * np.sin((s - 22.9) * 15))
def breath(dx, dy, r, te):
    """Very fine rings under the nostrils: height and lean."""
    k = 2 * math.pi / BREATH["crest"]; a = np.arctan2(dy, dx); ph = k * (r - BREATH["creep"] * te) + .55 * np.sin(3 * a + 1) + .35 * np.sin(7 * a + 2.2); e = BREATH["lean"] * blown(te, r) * np.clip(r / .02, 0, 1) ** 2 * np.exp(-(r / .075) ** 1.3); return e / k * np.sin(ph), e * np.cos(ph)
def ripple(x, y, te):
    """Height of the water and its slope (d/dx, d/dy) at places x, y at the water's own time te (arrays). A pure function: the touch and every small sip after it send out rings; before the touch it is flat."""
    if not _w: z = np.load(TEX / "walk_rings.npz"); _w.update({k: z[k] for k in z.files})
    R, T = _w["r"], _w["tau"]; dx, dy = x - TOUCH[0], y - TOUCH[1]; r = np.hypot(dx, dy); te = np.broadcast_to(te, r.shape); fr = np.interp(r, R, np.arange(len(R))); i = np.minimum(fr.astype(int), len(R) - 2); u = fr - i; h, sl = np.zeros(r.shape), np.zeros(r.shape); far = r < R[-1]
    for t0, amp in SIPS:
        q = te - plan.TOUCH - t0; on = (q > 0) & far
        if not on.any(): continue
        ft = np.clip(q, 0, T[-1] - 1e-4) / (T[1] - T[0]); j = np.minimum(ft.astype(int), len(T) - 2); v = ft - j; k = np.exp(-np.clip(q - T[-1], 0, None) * 3) * on * amp; pick = lambda A: (A[i, j] * (1 - u) + A[i + 1, j] * u) * (1 - v) + (A[i, j + 1] * (1 - u) + A[i + 1, j + 1] * u) * v
        h += k * (pick(_w["h"]) - np.exp(-(r / .011) ** 2) * (1 - np.exp(-q / .05))); sl += k * (pick(_w["s"]) + 2 * r / .011 ** 2 * np.exp(-(r / .011) ** 2) * (1 - np.exp(-q / .05)))
    b, bs = breath(dx, dy, r, te); h += b; sl += bs
    c = 1 / np.maximum(r, 1e-6); return -h, -sl * dx * c, -sl * dy * c
def _drift(co, te):
    """How far our breath has pushed the dust on the water by now: outward, unevenly, so that the streaks tear. Nothing moves beside the floating things."""
    if _w.get("n") != len(co):
        x, y = co[:, 0].astype(float), co[:, 1].astype(float); r = np.maximum(np.hypot(x - TOUCH[0], y - TOUCH[1]), 1e-6); free = np.ones(len(co)); f = TEX / "walk_signs.npz"; z = np.load(f) if f.exists() else {}
        for a, b, size in (z["places"] if "places" in z else ()): free = np.minimum(free, np.clip((np.hypot(x - a, y - b) - size - .004) / .012, 0, 1))
        w = lambda *q: sum(np.sin(2 * math.pi * (x * a + y * b) + c) for a, b, c in q) / len(q); _w.update(n=len(co), r1=r, push=np.stack([(x - TOUCH[0]) / r * .0055 + .0045 * w((61, 23, 1), (-37, 58, 2.2), (18, -83, .4)), (y - TOUCH[1]) / r * .0055 + .0045 * w((-29, 66, 3), (71, 34, 5.1), (-88, 15, 1.7)), 0 * x], -1) * (free * np.exp(-(r / .33) ** 2))[:, None])
    q = np.clip((te - _w["r1"] / .39 - 22.95) / 1.05, 0, 1); return _w["push"] * (q * q * (3 - 2 * q))[:, None]
def rings(t, eye=None):
    """Moves the water of the pool, and the clay under the second giant, to what the eye sees at film time t. Light needs its time from the water to the eye, so every place shows its own moment."""
    _press(t, eye if eye is not None else plan.eye(t)[0]); o = bpy.data.objects.get("walk water")
    if not o: return
    me = o.data; n = len(me.vertices); co = np.empty(n * 3, "f4"); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); e = np.array(eye if eye is not None else plan.eye(t)[0], float); te = t - np.linalg.norm(co * [1, 1, 0] + [0, 0, plan.WATER] - e, axis=1) / 4.0; h, sx, sy = ripple(co[:, 0].astype(float), co[:, 1].astype(float), te); co[:, 2] = plan.WATER + h; me.vertices.foreach_set("co", co.ravel()); me.attributes["ripple"].data.foreach_set("vector", np.stack([-sx, -sy, 0 * sx], -1).astype("f4").ravel()); me.attributes["drift"].data.foreach_set("vector", _drift(co, te).astype("f4").ravel()); me.update()
