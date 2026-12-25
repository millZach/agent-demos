"""Hold Still, the trunk.   import trunk
    trunk.build(year, look_az=150, step=.007, top=12.5)     # the whole trunk at a year, finest where the camera at compass look_az looks; returns the object, call again with another year to change it
    trunk.boards(year), trunk.foil(year)                    # the two boards in the hollow, the foil of 2021
look_az=None makes it equally fine all around. top = height up to which rows are `step` apart; above that they get coarser (up to `coarse`)."""
import bpy, math, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import film
import trunk_field as F
TEX = "/root/work/holdstill/tex/"


GLOW = 7.                                                                    # light of the embers at their brightest


def coll(name):
    c = bpy.data.collections.get(name)
    if c is None: c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c)
    return c


def grid(name, nr, nc, P, attrs, ring=True, mat=None, collection="trunk"):
    """closed or open grid mesh (rows x columns); attrs: name -> (type, field, array)"""
    me = bpy.data.meshes.get(name); m = nc if ring else nc - 1; nf = (nr - 1) * m
    if me is None or len(me.vertices) != nr * nc or len(me.polygons) != nf:
        old = me; me = bpy.data.meshes.new(name + "_m" if old else name); me.vertices.add(nr * nc); me.loops.add(nf * 4); me.polygons.add(nf)
        a = (np.arange(nr - 1, dtype=np.int32)[:, None] * nc + np.arange(m, dtype=np.int32)[None]).ravel(); b = (np.arange(nr - 1, dtype=np.int32)[:, None] * nc + ((np.arange(m, dtype=np.int32) + 1) % nc)[None]).ravel()
        q = np.empty((nf, 4), np.int32); q[:, 0] = b; q[:, 1] = a; q[:, 2] = a + nc; q[:, 3] = b + nc                 # seen from outside counter-clockwise: columns run clockwise with the compass
        me.loops.foreach_set("vertex_index", q.ravel()); me.polygons.foreach_set("loop_start", np.arange(0, nf * 4, 4, dtype=np.int32)); del q, a, b
        me.polygons.foreach_set("use_smooth", np.ones(nf, bool))
        o = bpy.data.objects.get(name)
        if o is None: o = bpy.data.objects.new(name, me); coll(collection).objects.link(o)
        else: o.data = me
        if old: bpy.data.meshes.remove(old); me.name = name
        if mat: me.materials.append(mat)
    me.vertices.foreach_set("co", np.ascontiguousarray(P, np.float32).ravel())
    for k, (t, f, v) in attrs.items():
        a = me.attributes.get(k) or me.attributes.new(k, t, "POINT"); a.data.foreach_set(f, np.ascontiguousarray(v, np.float32).ravel())
    me.update(calc_edges=len(me.edges) == 0); return bpy.data.objects[name]


# --- materials -----------------------------------------------------------------------------------
class N:
    """short way to write a node tree"""
    def __init__(s, name):
        s.m = bpy.data.materials.get(name)
        s.new = s.m is None
        if s.new: s.m = bpy.data.materials.new(name)
        s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear()

    def __call__(s, kind, inp=None, **kw):
        n = s.t.nodes.new("ShaderNode" + kind)
        for k, v in kw.items(): setattr(n, k, v)
        for k, v in (inp or {}).items():
            if hasattr(v, "links") or isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, n.inputs[k])
            else: n.inputs[k].default_value = v
        return n

    def math(s, op, a, b=0., c=None, clamp=False):
        i = {0: a, 1: b}
        if c is not None: i[2] = c
        return s("Math", i, operation=op, use_clamp=clamp).outputs[0]

    def mix(s, f, a, b, blend="MIX"):
        n = s("Mix", data_type="RGBA", blend_type=blend); L = s.t.links
        for k, v in ((0, f), (6, a), (7, b)):
            if isinstance(v, bpy.types.NodeSocket): L.new(v, n.inputs[k])
            else: n.inputs[k].default_value = v
        return n.outputs[2]


def img(name, colour=False):
    i = bpy.data.images.get(name) or bpy.data.images.load(TEX + name, check_existing=True); i.name = name; i.colorspace_settings.name = "Non-Color"; return i


def bark_material(name="trunk_bark", bump=1.):
    old = bpy.data.materials.get(name)
    if old: return old
    n = N(name); at = lambda k: n("Attribute", attribute_name=k); col_ = at("trunk_col"); col = col_.outputs["Color"]; smo = n.math("SUBTRACT", 1., col_.outputs["Alpha"], True); x = at("trunk_x"); sx = n("SeparateColor", {0: x.outputs["Color"]}); char, gloss, pale = sx.outputs; uv = at("trunk_uv").outputs["Vector"]
    A = n("Mapping", {"Vector": uv, "Scale": (1 / 2.27, 1 / 2.27, 1)}).outputs[0]; B = n("Mapping", {"Vector": uv, "Location": (.37, .21, 0), "Scale": (1 / 1.13, 1 / 2.26, 1)}).outputs[0]
    ca, cb = (n("TexImage", {"Vector": v}, image=img(f"trunk_fine_{k}_col.png")).outputs[0] for v, k in ((A, "a"), (B, "b"))); ha, hb = (n("TexImage", {"Vector": v}, image=img(f"trunk_fine_{k}_h.png")).outputs[0] for v, k in ((A, "a"), (B, "b")))
    q = n("Mapping", {"Vector": uv, "Scale": (2.1, .8, 1)}).outputs[0]; w = n("TexNoise", {"Vector": q, "Scale": 1., "Detail": 3.}).outputs[0]; w = n.math("MULTIPLY_ADD", w, 3.0, -1.55, True)
    det = n.mix(w, ca, cb); hh = n.mix(w, ha, hb)
    # very fine fibre of our own on top
    q = n("Mapping", {"Vector": uv, "Scale": (230, 17, 1)}).outputs[0]; f1 = n("TexNoise", {"Vector": q, "Scale": 1., "Detail": 3., "Roughness": .6}).outputs[0]
    amt = n.math("MULTIPLY", n.math("MULTIPLY_ADD", char, -.55, .92), n.math("MULTIPLY_ADD", smo, -.65, 1.)); det = n.mix(amt, (.5, .5, .5, 1), det); c = n("VectorMath", {0: col, 1: det}, operation="MULTIPLY").outputs[0]
    f1 = n.mix(smo, f1, n("TexNoise", {"Vector": uv, "Scale": 55., "Detail": 4., "Roughness": .7}).outputs[0]); vo = n("TexVoronoi", {"Vector": n("VectorMath", {0: uv, 1: n("VectorMath", {0: n("TexNoise", {"Vector": uv, "Scale": 9., "Detail": 4.}).outputs[1], "Scale": .10}, operation="SCALE").outputs[0]}, operation="ADD").outputs[0], "Scale": 13.}, feature="DISTANCE_TO_EDGE").outputs["Distance"]; ck = n.math("MULTIPLY", n.math("MULTIPLY_ADD", vo, -22., 1., True), n.math("MULTIPLY", smo, n.math("MULTIPLY_ADD", n("TexNoise", {"Vector": uv, "Scale": 3.}).outputs[0], 4., -1.7, True)))
    k = n.math("MULTIPLY", n.math("MULTIPLY_ADD", f1, .62, .69), n.math("MULTIPLY_ADD", ck, -.55, 1.)); k = n.math("MULTIPLY", k, 2.); c = n("VectorMath", {0: c, "Scale": k}, operation="SCALE").outputs[0]
    fine = n("Value"); fine.name = "trunk_fine"; fine.outputs[0].default_value = .016
    h = n.math("ADD", n.math("MULTIPLY", hh, n.math("MULTIPLY_ADD", smo, -.6, 1.)), n.math("SUBTRACT", n.math("MULTIPLY", f1, .35), n.math("MULTIPLY", ck, .7))); b = n("Bump", {"Height": h, "Strength": .85 * bump, "Distance": fine.outputs[0]}).outputs[0]
    ro = n.math("MULTIPLY_ADD", n.math("MULTIPLY", char, gloss), -.36, .86); ro = n.math("ADD", ro, n.math("MULTIPLY_ADD", hh, .16, -.08), clamp=True)
    p = n("BsdfPrincipled", {"Base Color": c, "Roughness": ro, "Specular IOR Level": .32, "Normal": b})
    # embers: while it burns, the charred wood glows in the cracks between its blocks and in slowly wandering patches (film_build sets the strength and the time)
    gl = n("Value"); gl.name = "trunk_glow"; gl.outputs[0].default_value = 0.; tm = n("Value"); tm.name = "trunk_time"; tm.outputs[0].default_value = 0.
    at_ = n("NewGeometry").outputs["Position"]                                  # places in the world, not the pattern of the bark: that one is mirrored inside the hollow and gave faces
    wd = n("VectorMath", {0: at_, 1: n("VectorMath", {0: n("TexNoise", {"Vector": at_, "Scale": 11., "Detail": 4.}).outputs[1], "Scale": .05}, operation="SCALE").outputs[0]}, operation="ADD").outputs[0]; g1 = n("Mapping", {"Vector": wd, "Scale": (1., 1., .30)}).outputs[0]; g2 = n("Mapping", {"Vector": wd, "Scale": (1., 1., .75)}).outputs[0]
    def vein(v, scale, detail, sharp): q = n.math("ABSOLUTE", n.math("SUBTRACT", n("TexNoise", {"Vector": v, "Scale": scale, "Detail": detail, "Roughness": .62}).outputs[0], .5)); return n.math("POWER", n.math("MULTIPLY_ADD", q, -sharp, 1., True), 2.2)          # cracks that wander and end, no closed cells: a net of cells looked like scales
    tiny = n("TexNoise", {"Vector": wd, "Scale": 85., "Detail": 5., "Roughness": .7}).outputs[0]; crust = n("TexNoise", {"Vector": g2, "Scale": 26., "Detail": 5., "Roughness": .68}).outputs[0]; line = n.math("MAXIMUM", vein(g1, 12., 4., 13.), n.math("MULTIPLY", vein(g2, 21., 4., 11.), .75))
    low = n("Mapping", {"Vector": at_, "Scale": (1., 1., .45)}).outputs[0]; big = n("TexNoise", {"Vector": low, "W": n.math("MULTIPLY", tm.outputs[0], .50 / 2.3), "Scale": 2.3, "Detail": 6., "Roughness": .66}, noise_dimensions="4D").outputs[0]; small = n("TexNoise", {"Vector": low, "W": n.math("MULTIPLY", tm.outputs[0], 2.0 / 13.), "Scale": 13., "Detail": 4., "Roughness": .65}, noise_dimensions="4D").outputs[0]
    patch = n.math("MULTIPLY_ADD", big, 5.2, -2.45, True); ins = n.math("MULTIPLY", gloss, 4., clamp=True); out_ = n.math("MULTIPLY", n.math("MULTIPLY_ADD", char, 2., -1.15, True), .10); where = n.math("MAXIMUM", ins, out_); heat = n.math("MULTIPLY", n.math("MULTIPLY", where, patch), n.math("MULTIPLY_ADD", small, 2.4, -.72, True)); block = n.math("MULTIPLY", n.math("MULTIPLY_ADD", crust, 4.2, -1.75, True), n.math("MULTIPLY_ADD", tiny, 2.6, -.85, True)); seam = n.math("MULTIPLY", line, n.math("MULTIPLY_ADD", tiny, 2.6, -.6, True)); amount = n.math("MULTIPLY", heat, n.math("ADD", n.math("MULTIPLY_ADD", block, .70, .05), n.math("MULTIPLY", seam, .55)))
    ec = n.mix(n.math("MULTIPLY", amount, 1.5, clamp=True), (1., .085, .006, 1), (1., .30, .045, 1)); em = n("Emission", {"Color": ec, "Strength": n.math("MULTIPLY", amount, gl.outputs[0])}); n("OutputMaterial", {0: n("AddShader", {0: p.outputs[0], 1: em.outputs[0]}).outputs[0]}); return n.m


def plain(name, rgb, rough=.8, **k):
    m = bpy.data.materials.get(name)
    if m: return m
    n = N(name); p = n("BsdfPrincipled", {"Base Color": (*rgb, 1), "Roughness": rough, **k}); n("OutputMaterial", {0: p.outputs[0]}); return n.m


# --- the trunk -----------------------------------------------------------------------------------
def build(year, look_az=None, step=.03, top=12.5, coarse=.10, z1=None, name="trunk", threads=8, back=.09, wide=1.62, say=True):
    t = time.time(); a = film.age(year); tip = float(film.height(a))
    if year > 1290: tip = min(tip, film.height(film.AGE_TODAY))
    Z = F.rows(-1.6, (z1 or 83.85), top, step, coarse); Z = np.minimum(Z, max(tip, .001)) if tip < Z[-1] else Z; T = F.columns(look_az, step, back=back, wide=wide)
    P, C, X, UV = F.surface(year, T, Z, step, threads=threads)
    one = np.ones((len(C), 1), np.float32); o = grid(name, len(Z), len(T), P, {"trunk_col": ("BYTE_COLOR", "color", np.clip(C, 0, 1)), "trunk_x": ("BYTE_COLOR", "color", X), "trunk_uv": ("FLOAT2", "vector", UV)}, True, bark_material())
    if say: print(f"trunk {year:.1f}: {len(Z)} rows x {len(T)} columns = {len(P) * 2 / 1e6:.2f} M triangles, {time.time() - t:.1f} s", flush=True)
    return o


def film_build(year, cam, lens=30., width=2560, tris=1.5e6, threads=8, loose=True, name="trunk", sec=None):
    """for the moving film: the trunk at a year with a net that fits the camera (cam = its place in metres). Bark and strips keep their compass angle and height, whatever the camera does."""
    import topfall; t = time.time(); a = film.age(year); tip = min(max(float(film.height(a)), .004), topfall.cut(year)); R = max(float(film.radius(1.4, a)), .01); T, Z, res = F.net(cam, tip, lens, width, tris, max(R, .02))
    P, C, X, UV = F.surface(year, T, Z, res, threads=threads); o = grid(name, len(Z), len(T), P, {"trunk_col": ("BYTE_COLOR", "color", np.clip(C, 0, 1)), "trunk_x": ("BYTE_COLOR", "color", X), "trunk_uv": ("FLOAT2", "vector", UV)}, True, bark_material())
    q = min(1., max(0., (float(np.min(res)) - .007) / .018)); bark_material().node_tree.nodes["trunk_fine"].outputs[0].default_value = .016 * (1. + 1.5 * q)          # what the coarser net loses in fine relief comes back from the material
    import hero; q = bark_material().node_tree.nodes; q["trunk_glow"].outputs[0].default_value = 0. if sec is None else GLOW * hero.glow(sec); q["trunk_time"].outputs[0].default_value = sec or 0.
    s = bpy.data.objects.get("trunk_strips"); near = math.hypot(cam[0], cam[1]) - R < 25. and R > .6
    if loose and near: s = strips(year, None, zmax=min(12., tip), n=7000, hair=0, threads=threads)
    if s: s.hide_render = s.hide_viewport = not (loose and near)
    extras(year); print(f"trunk {year:.1f}: {len(P) * 2 / 1e6:.2f} M triangles, {time.time() - t:.1f} s", flush=True); return o


def strips(year, look_az=None, zmax=9., n=5200, hair=16000, name="trunk_strips", threads=8, seed=5, spread=100., z0=.15):
    """loose strips and hairs of bark that stand off the ridges: real thin ribbons, they break the outline and throw small shadows"""
    t0 = time.time(); rg = np.random.default_rng(seed); m = n + hair; K = 7
    if look_az is None: az = rg.random(m) * 360
    else: az = look_az + np.degrees(np.arcsin(np.clip(rg.uniform(-1, 1, m) * 1.02, -1, 1))) * spread / 90.
    z = z0 + (zmax - z0) * rg.random(m) ** .9; big = np.arange(m) < n
    L = np.where(big, .05 + .34 * rg.random(m) ** 2.6, .025 + .10 * rg.random(m) ** 2); w = np.where(big, .004 + .022 * rg.random(m) ** 2.2, .0009 + .0016 * rg.random(m)); lift = np.where(big, .006 + .050 * rg.random(m) ** 3 * (L / .2), .004 + .030 * rg.random(m) ** 2)
    down = np.where(rg.random(m) < .7, -1., 1.); cur = rg.uniform(.6, 1.6, m)[:, None]; r1 = rg.random(m)[:, None]; r2 = rg.random((m, K)); tw = rg.normal(0, .5, m)[:, None]; b = rg.uniform(.75, 1.5, m)[:, None]; side = rg.normal(0, .055, m) * L; t = np.linspace(0, 1, K)[None]; age = film.age(year)
    zz = z[:, None] + down[:, None] * L[:, None] * t; r0 = np.maximum(film.radius(np.maximum(z, 0), age), .05); aa = np.radians(az)[:, None] + side[:, None] * t ** 1.5 / r0[:, None]
    f = lambda A_, Z_: F.surface(year, A_.ravel(), Z_.ravel(), .012, at=True, threads=threads)
    P, C, X, UV = f(aa, zz); P = P.reshape(m, K, 3); c0 = C.reshape(m, K, 4)[:, 0, :3]; pl = 1 - C.reshape(m, K, 4)[:, :, 3].min(1); x0 = X.reshape(m, K, 4)[:, 0]; uv = UV.reshape(m, K, 2)[:, 0]
    rad = np.hypot(P[..., 0], P[..., 1]); jump = np.abs(np.diff(rad, axis=1)).max(1); fd = lambda v, lo, hi: np.clip((hi - v) / (hi - lo), 0, 1); k_ = fd(x0[:, 0], .25, .5) * fd(x0[:, 2], .25, .5) * fd(x0[:, 3], .30, .60) * np.clip((rad[:, 0] - .3) / .3, 0, 1) * fd(jump, .06, .11) * fd(pl, .10, .45); ok = k_ > .02          # they shrink away, they never pop
    P, c0, x0, uv, w, lift, L, aa, cur, r1, r2, tw, b = (q[ok] for q in (P, c0, x0, uv, w * k_, lift * k_, L, aa, cur, r1, r2, tw, b)); m = len(P); rad = np.hypot(P[..., 0], P[..., 1]); top = np.maximum.accumulate(rad, 1)
    e = .0015 + lift[:, None] * t ** (1.4 + cur); rr = np.maximum(rad, top - L[:, None] * .15 * t) + e; A_ = aa; wid = w[:, None] * (1 - t ** (1.6 + 1.5 * r1)) * (.75 + .5 * r2) + .0004
    V = np.empty((m, K, 3, 3), np.float32); tw = tw * t
    for i, s in enumerate((-1., 0., 1.)):
        da = s * wid * np.cos(tw) / rr; q = rr + np.where(s == 0, .22 * wid, 0) + s * wid * np.sin(tw); V[:, :, i, 0] = np.sin(A_ + da) * q; V[:, :, i, 1] = np.cos(A_ + da) * q; V[:, :, i, 2] = P[..., 2]
    base = (np.arange(m, dtype=np.int32) * K * 3)[:, None]; k = np.array([(i * 3 + j, i * 3 + j + 1, i * 3 + j + 4, i * 3 + j + 3) for i in range(K - 1) for j in range(2)], np.int32); q = (base[:, None] + k[None]).reshape(-1, 4)
    old = bpy.data.meshes.get(name); me = bpy.data.meshes.new(name + "_n"); me.vertices.add(m * K * 3); me.loops.add(len(q) * 4); me.polygons.add(len(q)); me.vertices.foreach_set("co", V.ravel()); me.loops.foreach_set("vertex_index", q.ravel()); me.polygons.foreach_set("loop_start", np.arange(0, len(q) * 4, 4, dtype=np.int32)); me.polygons.foreach_set("use_smooth", np.ones(len(q), bool))
    c = np.clip(c0 * b * np.array([1.04, 1., .95]) + np.array([.02, .011, .007]), 0, .6); rep = lambda a: np.repeat(a, K * 3, 0); s3 = np.tile(np.array([-1., 0., 1.]), (m, K, 1)) * wid[:, :, None]
    for nm, ty, fi, v in (("trunk_col", "BYTE_COLOR", "color", rep(np.hstack([c, np.ones((m, 1))]))), ("trunk_x", "BYTE_COLOR", "color", rep(np.hstack([x0[:, :3] * 0, x0[:, 3:]]))), ("trunk_uv", "FLOAT2", "vector", np.stack([uv[:, 0, None, None] + s3, uv[:, 1, None, None] + (P[..., 2] - P[:, :1, 2])[..., None] + s3 * 0], -1))): me.attributes.new(nm, ty, "POINT").data.foreach_set(fi, np.ascontiguousarray(v, np.float32).ravel())
    me.update(calc_edges=True); me.materials.append(bark_material()); o = bpy.data.objects.get(name)
    if o is None: o = bpy.data.objects.new(name, me); coll("trunk").objects.link(o)
    else: o.data = me
    if old: bpy.data.meshes.remove(old)
    me.name = name; print(f"strips: {m} ribbons, {len(q) * 2 / 1e6:.2f} M triangles, {time.time() - t0:.1f} s", flush=True); return o


def extras(year, foil=True):
    """boards and foil belong to a few years only: they are made when needed and hidden otherwise"""
    b = 1903.7 < year < 2005.; f = foil and 2021.32 < year < 2022.12
    if b: boards(year)
    for o in bpy.data.objects:
        if o.name.startswith("trunk_board"): o.hide_render = o.hide_viewport = not b
    if f: globals()["foil"](year)
    for o in bpy.data.objects:
        if o.name.startswith("trunk_foil"): o.hide_render = o.hide_viewport = not f


# --- the boards ----------------------------------------------------------------------------------
def _paint(name, base, worn, seed):
    m = bpy.data.materials.get(name)
    if m: return m
    n = N(name); c = n("TexCoord").outputs["Object"]; g = n("Mapping", {"Vector": c, "Scale": (3, 40, 60)}).outputs[0]; a = n("TexNoise", {"Vector": g, "Scale": 1., "Detail": 5., "Roughness": .65}).outputs[0]; b = n("TexNoise", {"Vector": c, "Scale": 9. + seed, "Detail": 6.}).outputs[0]
    k = n.math("MULTIPLY_ADD", n.math("MULTIPLY", a, b), 9., -2.35, True); r = n.mix(k, (*base, 1), (*worn, 1)); r = n.mix(n.math("MULTIPLY_ADD", b, 1.6, -.65, True), r, tuple(x * .55 for x in base) + (1,))
    p = n("BsdfPrincipled", {"Base Color": r, "Roughness": .62, "Normal": n("Bump", {"Height": a, "Distance": .002, "Strength": .6}).outputs[0]}); n("OutputMaterial", {0: p.outputs[0]}); return n.m


def _plank(name, w, h, d, mat, seed):
    """a sawn board, a little uneven at the edges, corners broken"""
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.); bmesh.ops.scale(bm, vec=(w, d, h), verts=bm.verts); bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if abs((e.verts[0].co - e.verts[1].co).x) > w * .5], cuts=30, use_grid_fill=True)
    rg = np.random.default_rng(seed); k = np.cumsum(rg.normal(0, .0009, 64)); k2 = np.cumsum(rg.normal(0, .0009, 64))
    for v in bm.verts: i = int((v.co.x / w + .5) * 31); v.co.z += k[i] if v.co.z > 0 else k2[i]; v.co.y += .0025 * math.sin(v.co.x * 5.1 + seed)
    bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.calc_face_angle(0) > 1.], offset=.003, segments=2, affect="EDGES"); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat); o = bpy.data.objects.new(name, me); coll("trunk_boards").objects.link(o); return o


def _text(name, body, size, x, z, mat, font=None, stretch=1., space=1.05):
    c = bpy.data.curves.new(name, "FONT"); c.body = body; c.size = size; c.align_x = "LEFT"; c.align_y = "CENTER"; c.extrude = .0006; c.space_character = space; c.fill_mode = "FRONT"
    if font: c.font = font
    o = bpy.data.objects.new(name, c); o.location = (x, 0, z); o.rotation_euler = (math.pi / 2, 0, 0); o.scale = (stretch, 1, 1); c.materials.append(mat); coll("trunk_boards").objects.link(o); return o


SIGN = dict(z=4.40, az=film.HOLLOW_AZ + 1.5, w=.96, h=.245, yaw=film.HOLLOW_AZ - 12.)             # height above the foot of the tree, compass, size, direction it faces, metres in front of the deepest wall


def boards(year):
    if bpy.data.objects.get("trunk_board"): return
    white = _paint("trunk_board_white", (.62, .60, .53), (.30, .26, .20), 1); black = plain("trunk_board_black", (.012, .011, .010), .55); dark = _paint("trunk_board_dark", (.060, .052, .046), (.12, .095, .07), 3); cream = plain("trunk_board_cream", (.50, .47, .40), .7)
    font = None
    for f in ("/usr/share/fonts/truetype/liberation/LiberationSansNarrow-Regular.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if os.path.exists(f): font = bpy.data.fonts.load(f); break
    w, h = SIGN["w"], SIGN["h"]; root = bpy.data.objects.new("trunk_board", None); coll("trunk_boards").objects.link(root); fr = -.0150
    kids = [_plank("trunk_board_sign", w, h, .024, white, 2), _plank("trunk_board_notice", .53, .30, .016, dark, 5)]; kids[1].location = (.085, -.004, -.285)
    # frame: a thin darker line around the white board
    for (cx, cz, a, b) in ((0, h / 2 - .008, w, .010), (0, -h / 2 + .008, w, .010), (-w / 2 + .006, 0, .008, h), (w / 2 - .006, 0, .008, h)):
        q = _plank("trunk_board_frame", a, b, .006, _paint("trunk_board_edge", (.36, .33, .27), (.2, .17, .13), 4), 7) if a > b else _plank("trunk_board_frame", a, b, .006, _paint("trunk_board_edge", (.36, .33, .27), (.2, .17, .13), 4), 8); q.location = (cx, fr, cz); kids.append(q)
    t = _text("trunk_board_t1", "GEN. SHERMAN.", .150, -.415, -.002, black, font, 1.); t.location.y = fr - .0002; kids.append(t); bpy.context.view_layer.update(); k = .84 / max(t.dimensions.x, .01); t.scale = (k, 1.12, 1)
    for i, (s_, sz, x0, wd) in enumerate((("Wood and Bark of", .048, -.12, .36), ("Sequoia Trees", .046, -.035, .32), ("EITHER STANDING OR FALLEN", .024, -.165, .48), ("WILL NOT BE MOLESTED IN", .024, -.165, .48), ("THIS PARK.", .024, .02, .16), ("BY ORDER OF THE SUPERINTENDENT", .015, -.10, .36))):
        t = _text(f"trunk_board_n{i}", s_, sz, x0, -.180 - (.0, .050, .098, .138, .172, .198)[i], cream, font); t.location.y = -.0165; bpy.context.view_layer.update(); t.scale = (wd / max(t.dimensions.x, .01), 1, 1); kids.append(t)
    for i, (x, z) in enumerate(((-w / 2 + .05, .06), (-w / 2 + .05, -.06), (w / 2 - .05, .06), (w / 2 - .05, -.06), (-.15, -.17), (.32, -.40))):
        me = bpy.data.meshes.new("trunk_board_nail"); import bmesh; bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=.0045); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new("trunk_board_nail", me); me.materials.append(black); coll("trunk_boards").objects.link(o); o.location = (x, fr, z); kids.append(o)
    for o in kids: o.parent = root
    # place: in front of the back wall of the hollow
    yw = math.radians(SIGN["yaw"]); n = np.array([math.sin(yw), math.cos(yw)]); e = np.array([-n[1], n[0]]); c0 = film.polar(SIGN["az"], 3.); mid = float(c0 @ e)
    T = np.radians(np.linspace(SIGN["az"] - 22, SIGN["az"] + 22, 261)); Zs = np.linspace(SIGN["z"] - .46, SIGN["z"] + .15, 25); P, *_ = F.surface(max(year, 1905.), T, Zs, .02, F.ground_ring()); lat = P[:, :2] @ e - mid; d = P[:, :2] @ n
    out = d[np.abs(lat) < w / 2 + .03].max() + .02; x, y = n * out + e * mid; root.location = (x, y, SIGN["z"]); root.rotation_euler = (0, math.radians(1.2), -yw + math.pi)
    print("board stands", round(out - float(np.median(d[np.abs(lat) < .2])), 2), "m in front of the back wall,", round(float((film.polar(SIGN["az"], 1.) @ n) * film.radius(SIGN["z"], film.age(1913))) - out, 2), "m behind the mean bark", flush=True)


# --- the foil ------------------------------------------------------------------------------------
def foil(year, step=None):
    """the sheets are pulled up between film seconds 37.2 and 37.75 and come down again just before 38.5"""
    ez = lambda a, b, x: (lambda q: q * q * (3 - 2 * q))(min(1., max(0., (x - a) / (b - a)))); sp = ez(2021.30, 2021.70, year) * (1. - ez(2021.75, 2022.15, year)); up = max(.12 * sp, ez(2021.698, 2021.7195, year) * (1. - .88 * ez(2021.7435, 2021.7499, year)) * min(1., sp + .001)); o = bpy.data.objects.get("trunk_foil")
    if o and abs(o.get("up", -1.) - up) + abs(o.get("spread", -1.) - sp) < 1e-4: return
    import trunk_foil; o = trunk_foil.build(step or (.006 if up > .9999 else .009), up=up, spread=sp); o["up"] = up; o["spread"] = sp
