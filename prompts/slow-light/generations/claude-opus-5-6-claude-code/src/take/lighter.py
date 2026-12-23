"""Light versions of still things for one section of the film (take/sections.py). A section shows the land from a short piece of our way only; what the eye never sees in it needs few points, there it only bounces light.
    L = Lighter(t0, t1, "A")         the eyes and views of the section
    with L.during(land_scene, walk): load...        land and pool are thinned while they load
    L.after()                        once everything is loaded: the meshes that are no grids (the ledge)
What the eye sees in a section keeps every point it has, down to the width of a pixel, so nothing can pop from one section to the next. Seen are also what shows in the pool and what throws a shadow on something seen: take/unseen.py -> tex/take_seen.npz."""
import contextlib, pathlib
import numpy as np
import path
from sections import TILE
PX = 2 / 1920                                                                            # width of one pixel at one metre: 90 degrees over 1920
KEEP = ("torn clay", "walk water", "pool")                                               # these are moved point by point while the film runs
SEEN = pathlib.Path(__file__).resolve().parent.parent / "tex" / "take_seen.npz"
class Lighter:
    def __init__(s, t0, t1, name=None):
        T = np.arange(t0, t1 + .05, .1); s.E = np.array([path.eye(t)[0] for t in T]); s.said = {}; s.name = name; z = np.load(SEEN) if name and SEEN.exists() else None; s.seen = {k.split("/", 1)[1]: z[k] for k in z.files if k.startswith(name + "/")} if z is not None else {}
        if z is not None and int(z["tile"]) != TILE: raise RuntimeError("take_seen.npz has another tile size: python take/unseen.py")
    def far(s, P):
        """How near our eye comes to each point in the section. In small pieces that stay in the processor's own memory: eight times quicker than whole arrays."""
        P = np.ascontiguousarray(P, "f4").reshape(-1, 3); o = np.empty(len(P), "f4"); E = s.E.astype("f4"); n = 1 << 15; q, w = np.empty(n, "f4"), np.empty(n, "f4")
        for i in range(0, len(P), n):
            x, y, z = P[i:i + n].T.copy(); m = len(x); a, b, best = q[:m], w[:m], np.full(m, np.inf, "f4")
            for e in E: np.subtract(x, e[0], out=a); a *= a; np.subtract(y, e[1], out=b); b *= b; a += b; np.subtract(z, e[2], out=b); b *= b; a += b; np.minimum(best, a, out=best)
            np.sqrt(best, out=o[i:i + m])
        return o
    def cell(s, co): return float(np.percentile(s.far(co[::max(1, len(co) // 3000)]), 3)) * PX * .95      # smallest lump anyone could see, for things that are all about as far away
    def tiles(s, name, co, at):
        """A grid as points and squares: whole where it is seen, every 4th or 8th point where not. None if there is nothing to save."""
        m = s.seen.get(name); R, C = co.shape[:2]
        if m is None or m.ndim != 2 or m.shape != (-(-(R - 1) // TILE), -(-(C - 1) // TILE)) or m.mean() > .9: return None
        k = 4 if float(s.far(co[::max(1, R // 40), ::max(1, C // 40)]).min()) < 12 else 8; n = np.arange(R * C, dtype="i4").reshape(R, C); F = np.repeat(np.repeat(m, TILE, 0), TILE, 1)[:R - 1, :C - 1]; i, j = np.nonzero(F); f = [np.stack([n[i, j], n[i, j + 1], n[i + 1, j + 1], n[i + 1, j]], 1)]
        a, b = np.r_[np.arange(0, R - 1, k), R - 1], np.r_[np.arange(0, C - 1, k), C - 1]; g = n[np.ix_(a, b)]; i, j = np.nonzero(~m[np.ix_(a[:-1] // TILE, b[:-1] // TILE)]); f.append(np.stack([g[i, j], g[i, j + 1], g[i + 1, j + 1], g[i + 1, j]], 1)); f = np.concatenate(f); use = np.zeros(R * C, bool); use[f.ravel()] = True; new = np.cumsum(use) - 1
        s.said[name] = (R * C, int(use.sum())); return co.reshape(-1, 3)[use], new[f].astype("i4"), {q: np.ascontiguousarray(np.asarray(v).reshape(R * C, *np.asarray(v).shape[2:])[use]) for q, v in at.items()}
    @contextlib.contextmanager
    def during(s, land=None, walk=None):
        g0, w0 = land and land.grid, walk and walk.solid
        def grid(name, co, mat, wrap=False, **at):
            r = s.tiles(name, co, at) if co.ndim == 3 and not wrap and name not in KEEP and all(np.shape(v)[:2] == co.shape[:2] for v in at.values()) else None
            return g0(name, co, mat, wrap, **at) if r is None else g0(name, r[0], mat, quad=r[1], **r[2])
        def solid(name, d, mat):
            n = len(d["co"]); g = s.flags(name, n)
            if n > 8000:
                k, far = own(d), s.far(d["co"]); c = far * PX * .95; c = c if g is None else np.where(g, c, np.clip(far * PX * 6, 3 * k, 12 * k)); keep = c < 1.4 * k      # what is seen: lumps smaller than a pixel
                if keep.mean() < .9:
                    q = cluster(d, c, keep=keep)
                    while len(q["face"]) + len(q["tri"]) < 300 and not keep.all(): c = c / 2; keep = c < 1.4 * k; q = cluster(d, c, keep=keep)      # a small thing far away is smaller than a pixel as a whole: it still keeps a body
                    d = q; s.said[name] = (n, len(d["co"]))
            return w0(name, d, mat)
        try:
            if land: land.grid = grid
            if walk: walk.solid = solid
            yield s
        finally:
            if land: land.grid = g0
            if walk: walk.solid = w0
    def flags(s, name, n):
        """Which of the n points of a mesh that is no grid are seen; None if that is not known."""
        m = s.seen.get(name); return np.unpackbits(m)[:n].astype(bool) if m is not None and m.ndim == 1 and len(m) == -(-n // 8) else None
    def after(s):
        """The ledge is a list of points and squares, and holes are cut into it while loading, so it comes last: points nobody sees become lumps. They are found again by their place; points the cut has added stay."""
        import bpy
        o = bpy.data.objects.get("ledge"); f = SEEN.parent / "mesh_ledge_1.npz"
        if o is None or "ledge" not in s.seen or not f.exists(): return
        z = np.load(f); z = z["co"] if "quad" in z.files else None; g = None if z is None else s.flags("ledge", len(z))
        if g is None: return print("lighter: the ledge stays as it is, take_seen.npz belongs to another one: python take/unseen.py")
        me = o.data; n = len(me.vertices); d = read(me); keep = ~np.isin(mark(d["co"]), mark(z[~g]))
        if keep.mean() > .9: return
        far = s.far(d["co"]); k = own(d); d = cluster(d, np.clip(far * PX * 6, 3 * k, 12 * k), keep=keep); s.said["ledge"] = (n, len(d["co"])); new = build("ledge light", d); [new.materials.append(x) for x in me.materials]; o.data = new; bpy.data.meshes.remove(me)
    def report(s): a, b = (sum(v[i] for v in s.said.values()) for i in (0, 1)); return f"{a / 1e6:.1f} M points of still ground became {b / 1e6:.1f} M: " + ", ".join(f"{k} {v[0] / 1e6:.2f} -> {v[1] / 1e6:.2f}" for k, v in sorted(s.said.items(), key=lambda q: q[1][1] - q[1][0])[:7])
def mark(co): q = (np.ascontiguousarray(co, "f4") + np.float32(0)).view("u4").reshape(-1, 3).astype("u8"); return (q[:, 0] * np.uint64(0x9E3779B97F4A7C15)) ^ (q[:, 1] * np.uint64(0xC2B2AE3D27D4EB4F)) ^ (q[:, 2] * np.uint64(0x165667B19E3779F9))      # one number for each place
def read(me):
    """A mesh of squares and triangles back into numbers."""
    n = len(me.vertices); f = np.empty(len(me.loops), "i4"); me.loops.foreach_get("vertex_index", f); a = np.empty(len(me.polygons), "i4"); me.polygons.foreach_get("loop_start", a); w = np.diff(np.r_[a, len(f)]); d = dict(co=np.empty(n * 3, "f4"), face=f[a[w == 4][:, None] + np.arange(4)], tri=f[a[w == 3][:, None] + np.arange(3)]); me.vertices.foreach_get("co", d["co"]); d["co"] = d["co"].reshape(-1, 3)
    for a in me.attributes:
        w, key = {"FLOAT": (1, "value"), "FLOAT_VECTOR": (3, "vector")}.get(a.data_type, (0, ""))
        if w and a.domain == "POINT" and a.name != "position" and not a.name.startswith("."): b = np.empty(n * w, "f4"); a.data.foreach_get(key, b); d[a.name] = b.reshape(n, 3) if w == 3 else b
    return d
def build(name, d):
    """Points, squares and triangles as a mesh, with the kinds of attributes land_scene.grid makes."""
    import bpy
    co = d["co"]; q = [d[k] for k in ("face", "tri") if k in d and len(d[k])]; n = np.concatenate([np.full(len(f), f.shape[1], "i4") for f in q]); me = bpy.data.meshes.new(name); me.vertices.add(len(co)); me.vertices.foreach_set("co", np.ascontiguousarray(co, "f4").ravel()); me.loops.add(int(n.sum())); me.loops.foreach_set("vertex_index", np.concatenate([np.ascontiguousarray(f, "i4").ravel() for f in q])); me.polygons.add(len(n)); me.polygons.foreach_set("loop_start", np.r_[0, np.cumsum(n)[:-1]].astype("i4")); me.polygons.foreach_set("use_smooth", np.ones(len(n), bool))
    for k, v in d.items():
        if k not in ("co", "face", "tri") and v.any(): me.attributes.new(k, "FLOAT_VECTOR" if v.ndim == 2 else "FLOAT", "POINT").data.foreach_set("vector" if v.ndim == 2 else "value", np.ascontiguousarray(v, "f4").ravel())
    me.update(); return me
def own(d):
    """Middle spacing of a mesh's own points."""
    F = d["face"] if len(d.get("face", ())) else d["tri"]; f = F[::max(1, len(F) // 4000)]; return float(np.median(np.linalg.norm(d["co"][f[:, 0]] - d["co"][f[:, 1]], axis=1)))
def cluster(d, cell, keep=None):
    """All points inside one small cube become one, with the mean of their colours; faces that shrink to nothing go. cell may differ from point to point (then in steps of 2); points marked in keep stay as they are."""
    co = np.asarray(d["co"], float); N = len(co); lv = np.zeros(N, "i8")
    if np.ndim(cell): c0 = float(np.min(cell)); lv = np.floor(np.log2(np.asarray(cell) / c0)).astype("i8"); cell = (c0 * 2.0 ** lv)[:, None]
    q = np.floor((co - co.min(0)) / cell).astype("i8"); n = q.max(0) + 1; key = lv + 16 * (q[:, 0] + n[0] * (q[:, 1] + n[1] * q[:, 2]))
    if keep is not None: key = np.where(keep, -1 - np.arange(N), key)
    _, inv, cnt = np.unique(key, return_inverse=True, return_counts=True); inv = inv.ravel(); m = len(cnt); o = {}
    mean = lambda v: np.stack([np.bincount(inv, v[:, i], m) / cnt for i in range(v.shape[1])], 1).astype("f4") if v.ndim == 2 else (np.bincount(inv, v, m) / cnt).astype("f4")
    f = inv[np.asarray(d["face"])] if len(d.get("face", ())) else np.empty((0, 4), "i8"); s4 = np.sort(f, 1); four = (np.diff(s4, axis=1) > 0).all(1); rest = f[~four]; t = [rest[:, [0, 1, 2]], rest[:, [0, 2, 3]]] + ([inv[np.asarray(d["tri"])]] if len(d.get("tri", ())) else []); t = np.concatenate(t); t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
    once = lambda a: a[np.sort(np.unique(np.sort(a, 1), axis=0, return_index=True)[1])] if len(a) else a
    for k, v in d.items():
        if k not in ("face", "tri"): o[k] = mean(np.asarray(v, float))
    o["face"], o["tri"] = once(f[four]).astype("i4"), once(t).astype("i4"); return o
