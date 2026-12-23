"""The torn clay the runner leaves, with its flying lumps and dust, for a Blender scene.

    import sys; sys.path.insert(0, "<project>/runner"); import scar
    s = scar.load(night=.22)           # after the land is loaded: takes that strip out of the land's own meshes and puts its own in
    s.show(t, eye)                     # every frame: every point as its light shows it at film time t. Nothing is torn before that light arrives
    s.seen, s.late                     # objects for moments.link: what is looked at, and copies that only throw the lumps' late shadows

Plain numbers, no Blender:  scar.floor(te) -> height added to the untouched ground and how bare the dark clay lies, on the grid scar.data()["co"], for one own time or one per point;  scar.at(x, y, te) -> the same at any places.
Made once by runner/scar_build.py (assets/scar.npz). Everything is a pure function of its own time."""
import math, pathlib, sys
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent; C, G = 4.0, 9.81; _Z = None
def data():
    global _Z
    if _Z is None: z = np.load(ROOT / "assets" / "scar.npz"); _Z = {k: z[k].astype(np.float32) if z[k].dtype == np.float16 else z[k] for k in z.files}
    return _Z
def smooth(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)
def _hop(v, u): return np.where(u > 0, np.maximum(v * u - .5 * G * u * u, 0), 0)
def _mix(Z, te):
    ur, uf = te - Z["taur"], te - Z["tauf"]; sr, sf = smooth(ur / .045), smooth(uf / .040); k = Z["If"] * sf; return (Z["zr"] * sr + _hop(Z["hopr"], ur)) * (1 - k) + Z["zf"] * sf + _hop(Z["hopf"], uf), np.maximum(Z["er"] * sr * (1 - k), Z["ef"] * sf)
def floor(te): return _mix(data(), te)
def at(x, y, te):
    """Height added and bareness (0 pale crust, 1 dark damp clay) at any places, from the nearest point of the grid."""
    Z = data(); xs, ys = Z["co"][0, :, 0], Z["co"][:, 0, 1]; near = lambda a, v: np.clip(np.searchsorted((a[1:] + a[:-1]) / 2, v), 0, len(a) - 1); i, j = near(ys, y), near(xs, x); off = (x < xs[0]) | (x > xs[-1]) | (y < ys[0]) | (y > ys[-1]); h, b = _mix({k: Z[k][i, j] for k in ("taur", "tauf", "If", "zr", "zf", "er", "ef", "hopr", "hopf")}, te); return np.where(off, 0, h), np.where(off, 0, b)
def lumps(te):
    """Place, turn (euler) and size of every flying lump, each at its own time."""
    Z = data(); T = Z["ct"]; n = np.arange(T.shape[1]); te = np.broadcast_to(np.asarray(te, float), n.shape); q = (te[None] >= T[1:]).sum(0); u = np.maximum(te - T[q, n], 0); p = Z["cp"][q, n] + Z["cv"][q, n] * np.where(q < 3, u, 0)[:, None]; p[:, 2] -= np.where(q < 3, .5 * G * u * u, 0); left = np.where(te < T[1], T[1] - te + .45 * (T[3] - T[1]), .45 * np.maximum(T[3] - te, 0)); return p, Z["ce"] + Z["cw"] * left[:, None], Z["cs"] * (te >= T[0])[:, None]
def lumps_seen(t, eye, sun=None):
    """The same as the eye sees them at film time t; sun: direction to the sun, for the copies that throw the shadows we see."""
    e = np.asarray(eye, float); te = np.full(data()["ct"].shape[1], t - 1.5)
    for _ in range(24):
        p = lumps(te)[0]; d = np.linalg.norm(p - e, axis=1)
        if sun is not None: L = np.maximum(p[:, 2] + 5.95, 0) / sun[2]; d = L + np.linalg.norm(p - np.asarray(sun) * L[:, None] - e, axis=1)
        te = te * .3 + (t - d / C) * .7
    return lumps(te)
def puffs(t, eye):
    """Dust as soft discs that face the eye: middle, radius, density, age."""
    D = data()["dust"]; e = np.asarray(eye, float); p0, t0, v, r0, r1, life, a = D[:, :3].copy(), D[:, 3], D[:, 4:7], D[:, 7], D[:, 8], D[:, 9], D[:, 10]; p0[:, 2] += _ground(p0); k = 3.4; te = t - np.linalg.norm(p0 - e, axis=1) / C
    for _ in range(12): u = np.maximum(te - t0, 0); p = p0 + v * ((1 - np.exp(-k * u)) / k)[:, None] + np.stack([.10 * u, .05 * u, .05 * u], 1); te = t - np.linalg.norm(p - e, axis=1) / C
    u = te - t0; w = np.clip(u, 0, None); r = r0 + (r1 - r0) * (1 - np.exp(-2.6 * w)); dens = a * smooth(u / .05) * np.clip(1 - w / life, 0, 1) ** 1.5 * (r0 / r) ** .7; return p, r, dens, w
def _ground(p): Z = data(); xs, ys = Z["co"][0, :, 0], Z["co"][:, 0, 1]; return Z["co"][np.clip(np.searchsorted(ys, p[:, 1]), 0, len(ys) - 1), np.clip(np.searchsorted(xs, p[:, 0]), 0, len(xs) - 1), 2]
# ================================================================ Blender
def _soil(k, P):
    """Dark damp clay under the crust."""
    n1, n2 = k.noise(P, 9.0, 5, .6), k.noise(P, 60.0, 4, .6); c = k.mix(n1, (.030, .021, .018, 1), (.092, .062, .046, 1)); c = k.mix(k.step(n2, .55, .75), c, (.135, .098, .074, 1)); b = k.new("ShaderNodeBsdfPrincipled"); k.put(b.inputs["Base Color"], c); k.put(b.inputs["Roughness"], k.m("ADD", .50, k.m("MULTIPLY", n1, .35))); b.inputs["Specular IOR Level"].default_value = .45; bp = k.new("ShaderNodeBump"); k.put(bp.inputs["Height"], k.m("ADD", n2, k.m("MULTIPLY", n1, 2.0))); bp.inputs["Distance"].default_value = .008; bp.inputs["Strength"].default_value = .6; k.put(b.inputs["Normal"], bp.outputs[0]); return b
def _floor_material(night, plain):
    """The land's own ground, with the dark clay showing wherever the crust is off."""
    import bpy, ground, slowlight as SL
    if plain:
        m, k, out = SL.material("torn clay"); P = k.new("ShaderNodeNewGeometry").outputs["Position"]; b = k.new("ShaderNodeBsdfPrincipled"); k.put(b.inputs["Base Color"], k.v("MULTIPLY", k.attr("col"), k.mix(k.noise(P, 5, 8), (.8, .8, .8, 1), (1.2, 1.2, 1.2, 1)))); b.inputs["Roughness"].default_value = .95; k.put(out.inputs["Surface"], b.outputs[0])
    else: m = ground.material("torn clay", night=night)
    nt = m.node_tree; k = SL.Nodes(nt); out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"); surf = out.inputs["Surface"].links[0].from_socket; P = k.new("ShaderNodeNewGeometry").outputs["Position"]; f = k.step(k.m("ADD", k.attr("torn", "Fac"), k.m("MULTIPLY", k.m("SUBTRACT", k.noise(P, 38.0, 4, .65), .5), .55)), .38, .58); mx = k.new("ShaderNodeMixShader"); k.put(mx.inputs[0], f); k.put(mx.inputs[1], surf); k.put(mx.inputs[2], _soil(k, P).outputs[0]); k.put(out.inputs["Surface"], mx.outputs[0]); d = next((n for n in nt.nodes if n.type == "DISPLACEMENT"), None)
    if d and d.inputs["Height"].links: h = d.inputs["Height"].links[0].from_socket; k.put(d.inputs["Height"], k.m("MULTIPLY", h, k.m("SUBTRACT", 1.0, f)))
    return m
def _lump(seed, n=22):
    """A broken piece of ground: flat pale crust on top, rough dark clay everywhere else."""
    r = np.random.default_rng(seed); u, v = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, n)); F, V = [], []; one = np.ones_like(u)
    for ax in range(3):
        for sg in (-1, 1): q = [u, v]; q.insert(ax, one * sg); V.append(np.stack(q, -1).reshape(-1, 3)); i = np.arange(n * n).reshape(n, n) + len(F) * n * n; f = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); F.append(f if (sg > 0) == (ax != 1) else f[:, ::-1])
    D = np.concatenate(V); D /= np.linalg.norm(D, axis=1, keepdims=True); F = np.concatenate(F); key = np.round(D * 1e5).astype(np.int64); _, a, b = np.unique(key, axis=0, return_index=True, return_inverse=True); D = D[a]; F = b.ravel()[F]
    N = r.normal(size=(13, 3)); N /= np.linalg.norm(N, axis=1, keepdims=True); H = r.uniform(.72, 1.12, 13); N = np.vstack([[r.normal(0, .10), r.normal(0, .10), 1], N]); H = np.r_[r.uniform(.42, .62), H]; N[0] /= np.linalg.norm(N[0]); c = D @ N.T; R = np.where(c > .05, H / np.maximum(c, .05), 9); top = R.argmin(1) == 0; rad = R.min(1); w = sum(np.sin(D @ (r.normal(size=3) * f) + r.uniform(0, 6)) * g for f, g in ((3, .05), (5, .045), (8, .035), (13, .03), (21, .02), (33, .014)) for _ in range(3)); rad = rad * (1 + w * np.where(top, .25, 1.0)); return D * rad[:, None], F.astype("i4"), top.astype("f4")
def _lump_material():
    import slowlight as SL
    m, k, out = SL.material("torn lump"); P = k.new("ShaderNodeTexCoord").outputs["Object"]; b = _soil(k, k.v("SCALE", P, scale=.05)); c = b.inputs["Base Color"].links[0].from_socket; t = k.step(k.m("ADD", k.attr("crust", "Fac"), k.m("MULTIPLY", k.m("SUBTRACT", k.noise(P, 3.0, 4), .5), .5)), .4, .6); k.put(b.inputs["Base Color"], k.mix(t, c, k.mix(k.noise(P, 5.0, 4), (.33, .27, .21, 1), (.52, .44, .35, 1)))); k.put(out.inputs["Surface"], b.outputs[0]); return m
def _dust_material():
    """A soft ragged puff on a disc that faces the eye, shaded as if it were round."""
    import slowlight as SL
    m, k, out = SL.material("torn dust"); q = k.attr("disc", "Vector"); s = k.sep(q); r2 = k.m("ADD", k.m("MULTIPLY", s[0], s[0]), k.m("MULTIPLY", s[1], s[1])); seed = k.attr("seed", "Fac"); age = k.attr("age", "Fac"); n = k.noise(k.xyz(k.m("ADD", k.m("MULTIPLY", s[0], .55), k.m("MULTIPLY", seed, 91.7)), k.m("ADD", k.m("MULTIPLY", s[1], .55), k.m("MULTIPLY", seed, 37.1)), k.m("MULTIPLY", age, .45)), 2.6, 6, .62)
    f = k.step(k.m("ADD", k.m("SUBTRACT", 1.0, k.m("SQRT", r2)), k.m("MULTIPLY", k.m("SUBTRACT", n, .58), 1.9)), .02, .95); a = k.m("MULTIPLY", k.m("MULTIPLY", f, k.attr("dens", "Fac")), k.step(k.attr("over", "Fac"), .0, .24)); a = k.m("MULTIPLY", a, k.step(r2, 1.0, .72)); g = k.new("ShaderNodeNewGeometry"); d = k.new("ShaderNodeBsdfDiffuse"); t = k.new("ShaderNodeBsdfTranslucent"); col = (.60, .50, .395, 1); N = k.attr("round", "Vector")
    for x in (d, t): x.inputs["Color"].default_value = col; k.put(x.inputs["Normal"], N)
    ad = k.new("ShaderNodeMixShader"); ad.inputs[0].default_value = .42; k.put(ad.inputs[1], d.outputs[0]); k.put(ad.inputs[2], t.outputs[0]); tr = k.new("ShaderNodeBsdfTransparent"); mx = k.new("ShaderNodeMixShader"); k.put(mx.inputs[0], a); k.put(mx.inputs[1], tr.outputs[0]); k.put(mx.inputs[2], ad.outputs[0]); k.put(out.inputs["Surface"], mx.outputs[0]); return m
def _set(me, name, kind, v):
    a = me.attributes.get(name) or me.attributes.new(name, kind, "POINT"); a.data.foreach_set("vector" if kind == "FLOAT_VECTOR" else "value", np.ascontiguousarray(v, "f4").ravel())
class Scar:
    def __init__(s, o, lump, late, dust): s.o, s.lump, s.late_, s.dust = o, lump, late, dust; s.co = data()["co"][::-1].copy(); s.done = None; s.seen = [q for q in (lump,) if q]; s.late = [q for q in (late,) if q]; Z = data(); s.last = float(max(Z[k][Z[k] < 900].max() for k in ("taur", "tauf"))) + .3
    def objects(s): return s.seen
    def show(s, t, eye):
        """Everything as its light shows it at film time t."""
        Z = data(); e = np.asarray(eye, float); te = t - np.linalg.norm(Z["co"] - e.astype("f4"), axis=2) / C; now = "before" if te.max() < min(Z["taur"].min(), Z["tauf"].min()) else "after" if te.min() > s.last else None
        if now is None or now != s.done: z, b = floor(te); s.co[..., 2] = (Z["co"][..., 2] + z)[::-1]; me = s.o.data; me.vertices.foreach_set("co", np.ascontiguousarray(s.co, "f4").ravel()); _set(me, "torn", "FLOAT", b[::-1]); me.update()
        s.done = now
        import world
        for o, sun in ((s.lump, None), (s.late_, world.to_sun())):
            if o: p, r, q = lumps_seen(t, e, sun); me = o.data; me.vertices.foreach_set("co", np.ascontiguousarray(p, "f4").ravel()); _set(me, "rot", "FLOAT_VECTOR", r); _set(me, "size", "FLOAT_VECTOR", q); me.update()
        if s.dust:
            p, r, d, age = puffs(t, e); on = d > .003; s.dust.hide_render = not on.any(); r = np.where(on, r, 0); f = e - p; f /= np.linalg.norm(f, axis=1, keepdims=True); a = np.cross((0, 0, 1.0), f); a /= np.linalg.norm(a, axis=1, keepdims=True); u = np.cross(f, a); q = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)], float); V = p[:, None] + r[:, None, None] * (a[:, None] * q[None, :, :1] + u[:, None] * q[None, :, 1:]); me = s.dust.data; me.vertices.foreach_set("co", V.astype("f4").ravel()); R = f[:, None] * .55 + .60 * (a[:, None] * q[None, :, :1] + u[:, None] * q[None, :, 1:]); _set(me, "round", "FLOAT_VECTOR", R); _set(me, "dens", "FLOAT", np.repeat(d, 4)); _set(me, "age", "FLOAT", np.repeat(age, 4)); _set(me, "over", "FLOAT", V[..., 2] - _ground(p)[:, None]); me.update()
        return s
def load(night=.22, clear=True, dust=True, plain=False):
    """plain: a simple pale clay for tests without the land."""
    import bpy
    for q in ("src", "walk"):
        if str(ROOT / q) not in sys.path: sys.path.append(str(ROOT / q))
    import land_scene, scatter
    Z = data(); co = Z["co"][::-1]; q = np.zeros(co.shape[:2], "f4"); xs, ys = Z["co"][0, :, 0], Z["co"][:, 0, 1]
    if clear:
        import importlib.util as U
        sp = U.spec_from_file_location("walk_api_for_scar", ROOT / "walk" / "api.py"); W = U.module_from_spec(sp); sp.loader.exec_module(W); W.clear(lambda x, y: (x > xs[0] + .05) & (x < xs[-1] - .05) & (y > ys[0] + .05) & (y < ys[-1] - .05), [o.name for o in bpy.data.objects if o.name in ("near", "ledge", "rest", "take floor", "walk floor")])
    o = land_scene.grid("torn clay", co, _floor_material(night, plain), col=Z["col"][::-1], frost=Z["frost"][::-1], wet=Z["wet"][::-1], rubble=Z["rubble"][::-1], place=co, bare=q, chip=q, own=Z["own"][::-1] if "own" in Z else q, torn=q); m = _lump_material(); kinds = []
    for i in range(12): v, f, c = _lump(100 + i); x = scatter.mesh(f"torn lump {i:02d}", v, f, m); _set(x.data, "crust", "FLOAT", c); kinds.append(x)
    P, R, S = lumps(0.0); K = scatter.shapes("torn lump shapes", kinds); a, b = (scatter.copies(n, P, R, S, Z["ck"], K) for n in ("torn lumps", "torn lumps late")); D = None
    if dust:
        n = len(Z["dust"]); me = bpy.data.meshes.new("torn dust"); me.vertices.add(n * 4); me.loops.add(n * 4); me.loops.foreach_set("vertex_index", np.arange(n * 4, dtype="i4")); me.polygons.add(n); me.polygons.foreach_set("loop_start", np.arange(0, n * 4, 4, dtype="i4")); me.update(); q4 = np.array([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], "f4"); _set(me, "disc", "FLOAT_VECTOR", np.tile(q4, (n, 1))); _set(me, "seed", "FLOAT", np.repeat(Z["dust"][:, 11], 4)); me.materials.append(_dust_material()); D = bpy.data.objects.new("torn dust", me); bpy.context.collection.objects.link(D); D.visible_shadow = D.visible_glossy = D.visible_diffuse = False; c = bpy.context.scene.cycles; c.transparent_max_bounces = max(c.transparent_max_bounces, 64)
    return Scar(o, a, b, D)
