"""Puts the land meshes into the open Blender scene.  import land_scene; land_scene.load(px=2.5)"""
import bpy, numpy as np, math
import world, slowlight as SL, ground, farmats
ROOT = SL.ROOT
def grid(name, co, mat, wrap=False, quad=None, **at):
    """A mesh from a grid of points (rows, columns, 3), or from a list of points and its faces of four corners."""
    R, C = co.shape[:2] if quad is None else (len(co), 1); me = bpy.data.meshes.new(name); me.vertices.add(R * C); me.vertices.foreach_set("co", co.reshape(-1).astype("f4")); i = np.arange(R * C, dtype="i4").reshape(R, C); a, b = (i, np.roll(i, -1, 1)) if wrap else (i[:, :-1], i[:, 1:]); q = np.stack([a[:-1], b[:-1], b[1:], a[1:]], -1).reshape(-1, 4)
    q = q if quad is None else quad.astype("i4"); me.loops.add(q.size); me.loops.foreach_set("vertex_index", q.ravel()); me.polygons.add(len(q)); me.polygons.foreach_set("loop_start", np.arange(0, q.size, 4, dtype="i4")); me.polygons.foreach_set("use_smooth", np.ones(len(q), bool))
    for k, v in at.items():
        if k in ("place", "fall", "flow"): x = me.attributes.new(k, "FLOAT_VECTOR", "POINT"); x.data.foreach_set("vector", v.reshape(-1).astype("f4"))
        elif v.ndim == (3 if quad is None else 2): x = me.attributes.new(k, "FLOAT_VECTOR", "POINT"); x.data.foreach_set("vector", np.ascontiguousarray(v, "f4").reshape(-1))
        elif not v.any(): continue                                                      # a shader reads 0 where a mesh has no such attribute
        else: x = me.attributes.new(k, "FLOAT", "POINT"); x.data.foreach_set("value", v.reshape(-1).astype("f4"))
    me.update(); me.materials.append(mat); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); return o
def cracks(co, col, cell=.01):
    """What every point of our ledge knows about the crack it lies in, smooth along the crack, for ground.crack_walls(). Read from a map with cells of 1 cm, so that the single squares of the mesh no longer show.
    edge: height of the plates round it (m) and how deep the crack goes (m); plates: their colour; faces: which way the wall looks."""
    x, y, z = np.asarray(co, "f8").T; x0, y0 = x.min() - .2, y.min() - .2; W, H = int((x.max() - x0 + .2) / cell) + 1, int((y.max() - y0 + .2) / cell) + 1; u, v = (x - x0) / cell - .5, (y - y0) / cell - .5; i = np.round(v).astype("i8") * W + np.round(u).astype("i8")
    def reach(a, r, f):
        for ax in (0, 1):
            b = a.copy()
            for s in range(1, r + 1): f(b, np.roll(a, s, ax), out=b); f(b, np.roll(a, -s, ax), out=b)
            a = b
        return a
    def soft(a, r):
        for ax in (0, 1): c = np.cumsum(np.pad(a, [(r + 1, r) if q == ax else (0, 0) for q in (0, 1)]), ax, dtype="f8"); n = 2 * r + 1; a = ((c[n:] - c[:-n]) if ax == 0 else (c[:, n:] - c[:, :-n])) / n
        return a
    def at(a): j, k = np.floor(v).astype("i8").clip(0, H - 2), np.floor(u).astype("i8").clip(0, W - 2); p, q = v - j, u - k; return a[j, k] * (1 - p) * (1 - q) + a[j, k + 1] * (1 - p) * q + a[j + 1, k] * p * (1 - q) + a[j + 1, k + 1] * p * q
    hi, lo = np.full(W * H, -99.0), np.full(W * H, 99.0); np.maximum.at(hi, i, z); np.minimum.at(lo, i, z); hi, lo = hi.reshape(H, W), lo.reshape(H, W); top = reach(hi, 6, np.maximum); low = reach(lo, 4, np.minimum); none = (top < -98) | (low > 98); top[none], low[none] = 0, 0; rim, gape = soft(soft(top, 3), 3), soft(top - low, 3)
    m = z > at(top) - .006; w = np.bincount(i[m], minlength=W * H).reshape(H, W).astype("f8"); ws = soft(soft(w, 5), 5) + 1e-9; plates = np.stack([at(soft(soft(np.bincount(i[m], col[m, c], W * H).reshape(H, W), 5), 5) / ws) for c in range(3)], 1); bad = at(ws) < 1e-4; plates[bad] = np.median(col[m], 0)
    mid = np.where(hi > -98, np.maximum((hi + lo) / 2, top - .05), top); mid = soft(soft(mid, 2), 1); gx, gy = np.gradient(mid, axis=1), np.gradient(mid, axis=0); a, b = -at(gx), -at(gy); r = np.hypot(a, b) + 1e-9
    return dict(edge=np.stack([at(rim), at(gape), 0 * z], 1).astype("f4"), plates=plates.astype("f4"), faces=np.stack([.93 * a / r, .93 * b / r, 0 * z + .36], 1).astype("f4"))
def far_material(night=.05):
    m, k, out = SL.material("land far"); P = k.new("ShaderNodeNewGeometry").outputs["Position"]; d = k.v("DISTANCE", P, tuple(world.EYE)); a, b = ground.layer(k, P, "gravel", 3, 3.2), ground.layer(k, P, "gravel", 5, 13.0); w = k.step(d, 260, 700); bw = lambda c: (lambda n: (k.put(n.inputs[0], c), n.outputs[0])[1])(k.new("ShaderNodeRGBToBW")); g = k.m("MULTIPLY", k.mix(w, bw(a[0]), (1, 1, 1, 1)), bw(b[0])); c = k.v("SCALE", k.attr("col"), scale=k.m("POWER", k.sep(g)[0] if False else g, .8)); c = k.v("MINIMUM", c, (.8, .8, .8)); c = k.mix(k.attr("frost", "Fac"), c, (.78, .83, .90, 1))
    h = k.m("ADD", k.m("MULTIPLY", a[1], k.m("SUBTRACT", 1.0, w)), k.m("MULTIPLY", b[1], .8)); bp = k.new("ShaderNodeBump"); k.put(bp.inputs["Height"], h); bp.inputs["Distance"].default_value = 1.0; bp.inputs["Strength"].default_value = .8; k.put(out.inputs[0], SL.use(k, c, bp.outputs[0], night=night)[0]); return m
def plain_material(night=.05):
    m, k, out = SL.material("mountains"); c = k.mix(k.attr("frost", "Fac"), k.attr("col"), (.78, .83, .90, 1)); k.put(out.inputs[0], SL.use(k, c, night=night)[0]); return m
def near_material(night=.05):
    m, k, out = SL.material("land near"); c = k.mix(k.attr("frost", "Fac"), k.attr("col"), (.78, .83, .90, 1)); b = k.new("ShaderNodeBsdfPrincipled"); k.put(b.inputs["Base Color"], c); k.put(b.inputs["Roughness"], k.step(k.attr("wet", "Fac"), 0, 1, .95, .35)); g = k.new("ShaderNodeNewGeometry"); P = g.outputs["Position"]
    mx = k.new("ShaderNodeMixShader"); k.put(mx.inputs[0], k.step(k.v("DISTANCE", P, tuple(world.EYE)), 84, 116)); k.put(mx.inputs[1], b.outputs[0]); k.put(mx.inputs[2], SL.use(k, c, night=night)[0]); k.put(out.inputs[0], mx.outputs[0]); return m
def load(px=2.5, what=("far", "near", "ledge", "walls", "mountains", "rest"), night=.05):
    o = {}; fm = farmats.land(night); gm = ground.material(night=night)
    for w in what:
        z = np.load(SL.DATA / f"mesh_{w}_{px:g}.npz")
        if w == "walls":
            cl = [(80, ground.rock("cliff near", "cliff", .55, night=night, far=True, second=("face", 1.0), own=.35)), (330, farmats.cliff("cliff middle", 3.4, night)), (820, farmats.cliff("cliff far", 6.5, night)), (1e9, farmats.cliff("cliff great", 26.0, night))]
            for j in range(int(z["n"])): co = z[f"co{j}"]; r = np.median(np.hypot(co[..., 0], co[..., 1])); o[f"wall{j}"] = grid(f"wall{j}", co, next(m for lim, m in cl if r < lim), col=z[f"col{j}"], frost=z[f"frost{j}"])
            for j in range(int(z["nl"])): co = z[f"lid{j}"]; c = np.broadcast_to(np.array([.47, .385, .295], "f4"), co.shape); q = np.zeros(co.shape[:2], "f4"); o[f"lid{j}"] = grid(f"lid{j}", co, gm, col=c, frost=q, wet=q, rubble=q, place=co, bare=q + 1, chip=q, own=q + 1)
        elif w == "pillars":
            for j in range(int(z["n"])): o[f"pillar{j}"] = grid(f"pillar{j}", z[f"co{j}"][:, ::1], fm, wrap=True, col=z[f"col{j}"], frost=z[f"frost{j}"])
        elif "quad" in z.files: o[w] = grid(w, z["co"], ground.material("ground ledge", night, cracks=True), quad=z["quad"], place=z["co"], **{k: z[k] for k in ("col", "frost", "wet", "rubble", "bare", "chip", "own")}, **cracks(z["co"], z["col"]))
        else: 
            more = dict(rubble=z["rubble"][::-1], place=z["co"][::-1], bare=z["bare"][::-1], chip=z["chip"][::-1], own=z["own"][::-1]) if w in ("near", "ledge") else {}; o[w] = grid(w, z["co"][::-1], gm if w in ("near", "ledge") else farmats.mountains(night) if w == "mountains" else fm, col=z["col"][::-1], frost=z["frost"][::-1], **({} if w in ("far", "mountains", "rest") else dict(wet=z["wet"][::-1])), **more)
    for n, x in o.items():
        if n not in ("near", "ledge", "rest") and not n.startswith("lid"): x.visible_diffuse = False
    if "rest" in o: o["rest"].visible_camera = False
    return o
