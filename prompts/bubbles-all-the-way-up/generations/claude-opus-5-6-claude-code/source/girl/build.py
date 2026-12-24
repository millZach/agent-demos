"""Blender half: everything from out/girl/*.npz with its materials into the collection "girl", standing in the cabin frame. Saves assets/girl.blend.
  tools/b cpu girl/build.py [-- name]        look.py calls build() itself and needs no asset"""
import os, sys
import bpy
if __name__ == "__main__": bpy.ops.wm.read_factory_settings(use_empty=True)
sys.path.insert(0, os.path.join(os.environ.get("PLANCK", "."), "girl"))
from world import *
import numpy as np
import eyes_mat as E, place
from dims import KE, GAZE
OUT = f"{ROOT}/out/girl"
TARGET = np.array(GAZE)


def skin():
    """skin as a camera sees it: light goes in and comes out red; pores and a net of fine lines as real relief (far below a millimetre); on top a thin oily film that is different in every zone"""
    m, g = material("girl_skin"); at = lambda n, o="Vector": g.add("ShaderNodeAttribute", attribute_name=n).outputs[o]; col, rest = at("col", "Color"), at("rest"); ro, wet, blood = g.sep(at("mask")); pore, line, oil = g.sep(at("zone")); lx, ly, lt = g.sep(at("lipc")); lip = at("lip", "Fac")

    def mul(*a):
        r = a[0]
        for b in a[1:]: r = g.m("MULTIPLY", r, b)
        return r

    def add(*a):
        r = a[0]
        for b in a[1:]: r = g.m("ADD", r, b)
        return r

    def step(x, a, b, c=0., d=1.):
        n = g.add("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
        for i, v in enumerate((x, a, b, c, d)): g.put(n.inputs[i], v)
        return n.outputs[0]

    def cells(vec, scale, feature="F1"):
        n = g.add("ShaderNodeTexVoronoi", feature=feature); g.put(n.inputs["Vector"], vec); n.inputs["Scale"].default_value = scale; return n
    big, bigc = g.noise(rest, .42, 2, .5); mid, midc = g.noise(rest, 1.55, 3, .55); fine, _ = g.noise(rest, 3.4, 3, .6); warp = g.v("ADD", rest, g.v("SCALE", g.v("SUBTRACT", midc, (.5, .5, .5)), scale=.9))
    p1 = cells(rest, 1.02); r1 = g.sep(p1.outputs["Color"])[0]; pit1 = step(p1.outputs["Distance"], add(mul(r1, .20), .10), .02); p2 = cells(g.v("ADD", rest, (7.3, 3.1, 5.7)), 1.75); r2 = g.sep(p2.outputs["Color"])[0]; pit2 = step(p2.outputs["Distance"], add(mul(r2, .16), .08), .02)
    e1 = step(cells(warp, 1.05, "DISTANCE_TO_EDGE").outputs["Distance"], .17, 0.); e2 = step(cells(warp, 2.3, "DISTANCE_TO_EDGE").outputs["Distance"], .20, 0.)
    fold = g.xyz(mul(lx, 9.), mul(ly, 9.), mul(lt, 1.1)); fur, _ = g.noise(fold, 1.5, 4, .62); furrow = step(fur, .50, .30)
    dry = g.m("SUBTRACT", 1., g.m("MULTIPLY", wet, .85)); h = add(mul(pit1, pore, -62e-6), mul(pit2, pore, -30e-6), mul(e1, line, -20e-6), mul(e2, line, -10e-6), mul(g.m("SUBTRACT", big, .5), step(oil, .22, .62, .45, 1.), 95e-6), mul(g.m("SUBTRACT", mid, .5), 40e-6), mul(g.m("SUBTRACT", fine, .5), 11e-6), mul(furrow, lip, -55e-6), mul(g.m("SUBTRACT", fur, .5), lip, 75e-6)); h = mul(h, dry)
    bump = g.add("ShaderNodeBump"); bump.inputs["Strength"].default_value = 1.; bump.inputs["Distance"].default_value = 1.; g.put(bump.inputs["Height"], h)
    c = g.mix(step(fine, .36, .66, 0., .22), col, g.mix(1., col, (.93, .80, .78), "MULTIPLY")); c = g.mix(mul(pit1, pore, .55), c, g.mix(1., col, (.74, .54, .48), "MULTIPLY")); c = g.mix(mul(pit2, pore, .30), c, g.mix(1., col, (.78, .60, .55), "MULTIPLY")); c = g.mix(mul(e1, line, .13), c, g.mix(1., col, (.80, .64, .60), "MULTIPLY")); c = g.mix(mul(furrow, lip, .24), c, g.mix(1., col, (.72, .50, .50), "MULTIPLY"))
    b = g.add("ShaderNodeBsdfPrincipled"); I = b.inputs; g.put(I["Base Color"], c); g.put(I["Roughness"], add(ro, mul(g.m("SUBTRACT", mid, .5), .16))); g.put(I["Normal"], bump.outputs[0]); I["IOR"].default_value = 1.42; I["Specular IOR Level"].default_value = .5
    b.subsurface_method = "RANDOM_WALK_SKIN"; I["Subsurface Weight"].default_value = 1.; I["Subsurface Radius"].default_value = (1., .35, .16); g.put(I["Subsurface Scale"], add(mul(blood, .00125), .00055)); I["Subsurface Anisotropy"].default_value = .8; I["Subsurface IOR"].default_value = 1.4
    turn = g.add("ShaderNodeValue"); turn.name = turn.label = "face_apple"; turn.outputs[0].default_value = 0.; matte = mul(at("apple", "Fac"), turn.outputs[0]); g.put(I["Roughness"], add(ro, mul(g.m("SUBTRACT", mid, .5), .16), mul(matte, .08)))          # when she grins (face_move.py turns it up) the lifted cheeks shine less and more softly, otherwise each has a round white spot on it
    film = mul(oil, step(big, .30, .66, .50, 1.), step(mid, .25, .7, .75, 1.), g.m("SUBTRACT", 1., mul(matte, .78))); g.put(I["Coat Weight"], g.m("MAXIMUM", mul(film, OIL), mul(wet, .9))); g.put(I["Coat Roughness"], add(.25, mul(wet, -.18), mul(matte, .24))); I["Coat IOR"].default_value = 1.50; g.put(I["Coat Normal"], bump.outputs[0]); g.out(b.outputs[0]); return m


OIL = 1.0              # how much of the oily film
HAIR = dict(baby=[(0, (.050, .025, .014)), (.55, (.125, .068, .039)), (1, (.42, .29, .19))], brows=[(0, (.030, .015, .009)), (1, (.13, .070, .040))], lashes=[(0, (.0095, .0042, .0026)), (1, (.034, .0150, .0080))], down=[(0, (.62, .48, .34)), (1, (.80, .68, .52))])


def hairs(kind):
    if kind in ("hair", "wisps", "temple"): import hair_mat; return hair_mat.make("girl_" + kind)                    # the hair of her head has its own file
    m, g = material("girl_" + kind); b = g.add("ShaderNodeBsdfHairPrincipled", model="CHIANG", parametrization="COLOR"); c = g.ramp(g.attr("tone"), HAIR[kind])
    g.put(b.inputs["Color"], c); rough = (.24, .30) if kind == "baby" else (.34, .34)
    for k, v in (("Roughness", rough[0]), ("Radial Roughness", rough[1]), ("Coat", 0), ("IOR", 1.52), ("Offset", math.radians(2.5)), ("Random Roughness", .25), ("Random Color", .10)):
        if k in b.inputs: b.inputs[k].default_value = v
    g.out(b.outputs[0]); return m


def curves(name, P, r, tone, mat, col):
    n, k = P.shape[:2]; c = bpy.data.hair_curves.new(name); c.add_curves([k] * n); c.points.foreach_set("position", P.astype("f4").ravel()); c.points.foreach_set("radius", r.astype("f4").ravel()); c.materials.append(mat); o = bpy.data.objects.new(name, c); col.objects.link(o)
    a = c.attributes.new("tone", "FLOAT", "CURVE"); a.data.foreach_set("value", np.asarray(tone, "f4")); return o


def mesh(name, v, f, mats, col, attrs=None):
    """v in metres. attrs: name -> (n, 3) or (n,)"""
    o = E.mesh(name, np.asarray(v) * 1000, f, mats, col, None)
    for k, a in (attrs or {}).items(): E.attribute(o, k, a, "FLOAT_VECTOR" if np.ndim(a) == 2 else "FLOAT")
    return o


def head(col):
    d = np.load(os.environ.get("GIRL_HEAD", f"{OUT}/head.npz")); mesh("girl_skin", d["skin_v"], d["skin_f"], [skin()], col, dict(col=d["skin_c"], mask=d["skin_m"], rest=d["skin_rest"], zone=d["skin_z"], lipc=d["skin_lc"], lip=d["skin_l"]))
    for k in ("hair", "wisps", "baby", "temple", "brows", "lashes", "down"):
        if f"h_{k}_p" in d.files: curves("girl_" + k, d[f"h_{k}_p"], d[f"h_{k}_r"], d[f"h_{k}_t"], hairs(k), col)
    mesh("girl_tears", d["tears_v"], d["tears_f"], [E.simple("girl_tears", (1, 1, 1), 0, extra=E.tears)], col); wm, im, bk = E.white("us"), E.iris("us"), E.simple("girl_dark", (.002, .001, .001), .9); up = Vector(d["M"][:3, 2]).normalized()
    for n, c, r_, sc_ in (("teeth", (.70, .64, .52), .22, .0011), ("tongue", (.47, .150, .125), .30, .0016)):
        if n + "_v" in d.files and "gaze" not in d.files: mesh("girl_" + n, d[n + "_v"], d[n + "_f"], [E.simple("girl_" + n, c, r_, .8, sc_, .6)], col)
    if "m_teeth_up_v" in d.files: import mouth_mat; mouth_mat.add(col, d, mesh)                    # what stands behind the lips of the grin (mouth.py)
    look = d["gaze"] if "gaze" in d.files else TARGET                                         # a head in another pose (faces.py) brings its own
    for i, side in enumerate("rl"):
        c = d["M"][:3, :3] @ d["eyes"][i] + d["M"][:3, 3]; y = Vector(look - c).normalized(); z = (up - y * up.dot(y)).normalized(); x = y.cross(z); W = Matrix.Translation(c.tolist()) @ Matrix((x, y, z)).transposed().to_4x4() @ Matrix.Scale(.96 * KE, 4)
        for n, mm in (("ball", wm), ("iris", im), ("back", bk)):
            o = E.mesh(f"girl_{n}_{side}", d[n + "_v"] * ([1, 1, 1] if i else [-1, 1, 1]), d[n + "_f"] if i else d[n + "_f"][:, ::-1], [mm], col, None); o.matrix_world = W
            if n == "ball" and "lids" in d.files:                         # where the edge of the upper lid (u) and of the lower lid (d) runs over the ball: z = a + b x + c x^2 in the ball's own measures. eyes_mat.white() lays their shade on it
                for k, q in zip("ud", d["lids"][i]): p = (np.linalg.inv(np.array(W)) @ np.c_[q, np.ones(len(q))].T).T; c2, c1, c0 = np.polyfit(p[:, 0], p[:, 2], 2); o[f"lid_{k}0"], o[f"lid_{k}1"], o[f"lid_{k}2"] = float(c0), float(c1), float(c2)
            if n == "iris": E.attribute(o, "tone", d["iris_t"]); E.attribute(o, "out", d["iris_u"])


def faces(col):
    """her other faces (faces.py): shape keys of the skin and the tear line, offsets on every point of the small hairs, teeth and gums that wait behind the lips (hidden). face_move.py sets them going"""
    p = f"{OUT}/faces.npz"
    if not os.path.exists(p) or "GIRL_HEAD" in os.environ: return
    F = np.load(p); O = bpy.data.objects; d = np.load(f"{OUT}/head.npz"); M = d["M"][:3, :3]
    if F["skin_grin"].shape != d["skin_v"].shape: print("faces.npz does not belong to this head: run faces.py keys", flush=True); return
    for part in ("skin", "tears"):
        o = O["girl_" + part]; rest = d[part + "_v"]; o.shape_key_add(name="rest", from_mix=False)
        for k in [q[len(part) + 1:] for q in F.files if q.startswith(part + "_")]: b = o.shape_key_add(name=k, from_mix=False); b.data.foreach_set("co", (rest + F[f"{part}_{k}"]).astype("f4").ravel()); b.slider_min, b.slider_max, b.value = -10., 10., 0.
    for part in ("brows", "lashes", "down"):
        c = O["girl_" + part].data
        for k in [q[len(part) + 1:] for q in F.files if q.startswith(part + "_")]: a = c.attributes.new("k_" + k, "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", F[f"{part}_{k}"].ravel())
    o = O["girl_skin"]; o["lids_rest"] = d["lids"].astype(float).ravel().tolist(); o["head_up"] = (M[:, 2] / np.linalg.norm(M[:, 2])).tolist(); o["head_back"] = (-M[:, 1] / np.linalg.norm(M[:, 1])).tolist()
    for q in F.files:
        if q.startswith("lids_"): o[q] = F[q].astype(float).ravel().tolist()
    if "in_i" in F.files: a = O["girl_skin"].data.attributes["col"]; c = np.empty(3 * len(d["skin_v"]), "f4"); a.data.foreach_get("vector", c); c = c.reshape(-1, 3); c[F["in_i"]] = F["in_c"]; a.data.foreach_set("vector", c.ravel()); E.attribute(O["girl_skin"], "apple", F["apple"])          # behind the lips it is dark red; the lifted cheeks
    import mouth_mat
    for o in mouth_mat.add(col, F, mesh): o.hide_render = True


def tube(C, r, m=10, up=(.3, .2, .9)):
    """a round tube along the points C (closed ends left open), radius r (number or per point)"""
    C = np.asarray(C, float); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; u = np.cross(T[0], up); u /= np.linalg.norm(u); U = []
    for t in T: u = u - t * (u @ t); u /= np.linalg.norm(u); U.append(u.copy())
    U = np.array(U); W = np.cross(T, U); a = np.arange(m) * 2 * np.pi / m; P = C[:, None] + (np.cos(a)[None, :, None] * U[:, None] + np.sin(a)[None, :, None] * W[:, None]) * np.broadcast_to(np.asarray(r, float).reshape(-1, 1, 1), (len(C), 1, 1)); n = len(C); i, j = np.meshgrid(np.arange(n - 1), np.arange(m), indexing="ij"); k = (j + 1) % m
    return P.reshape(-1, 3), np.stack([i * m + j, i * m + k, (i + 1) * m + k, (i + 1) * m + j], -1).reshape(-1, 4)


def steel():
    m, g = material("girl_wire"); p = g.coord(); n, _ = g.noise(p, 900, 5, .6); s, _ = g.noise(g.v("MULTIPLY", p, (1, 1, 1)), 170, 4, .6); b = g.add("ShaderNodeBsdfPrincipled"); I = b.inputs; g.put(I["Base Color"], g.mix(g.ramp(s, [(.52, 0.), (.70, 1.)]), (.46, .45, .43), (.17, .095, .055))); g.put(I["Metallic"], g.ramp(s, [(.55, 1.), (.75, .25)])); g.put(I["Roughness"], g.ramp(n, [(.3, .22), (.7, .45)])); bm = g.add("ShaderNodeBump"); bm.inputs["Distance"].default_value = .0001; bm.inputs["Strength"].default_value = .5; g.put(bm.inputs["Height"], n); g.put(I["Normal"], bm.outputs[0]); I["Coat Weight"].default_value = .7; I["Coat Roughness"].default_value = .05; g.out(b.outputs[0]); return m


def wire(col):
    """a bent piece of steel wire: a ring, not quite round, whose two ends are twisted round each other into a handle"""
    d = f"{OUT}/wire.npz"
    if not os.path.exists(d): return
    d = np.load(d); mm = steel(); mesh("girl_wire", d["v"], d["f"], [mm], col); m, g = material("girl_soap"); b = g.add("ShaderNodeBsdfPrincipled"); I = b.inputs; I["Transmission Weight"].default_value = 1; I["Roughness"].default_value = 0; I["IOR"].default_value = 1.34; I["Base Color"].default_value = (.985, .99, .985, 1); lp = g.add("ShaderNodeLightPath"); x = g.add("ShaderNodeMixShader"); g.put(x.inputs[0], lp.outputs["Is Shadow Ray"]); g.l.new(b.outputs[0], x.inputs[1]); g.l.new(g.shader("ShaderNodeBsdfTransparent"), x.inputs[2]); g.out(x.outputs[0]); mesh("girl_soap", d["soap_v"], d["soap_f"], [m], col)                    # the soapy water on the ring


def build(name="girl"):
    col = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(col); head(col); faces(col); wire(col)
    for part in {"1": (), "hand": ("hand",)}.get(os.environ.get("GIRL_LEAN"), ("knit", "hand")):
        if os.path.exists(f"{ROOT}/girl/{part}_mat.py") and os.path.exists(f"{OUT}/{part}.npz"): __import__(part + "_mat").add(col, np.load(f"{OUT}/{part}.npz"))
    return col


if __name__ == "__main__":
    build(); t = f"{ROOT}/assets/.girl.tmp.blend"; os.makedirs(f"{ROOT}/assets", exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=t, compress=False); o = os.environ.get("GIRL_OUT", f"{ROOT}/assets/girl.blend"); os.replace(t, o); print("saved", o, os.path.getsize(o) // 1000000, "MB")
