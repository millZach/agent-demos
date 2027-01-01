"""wt30.py: the water of the film as real surfaces: sheets and threads (closed thin skins with their own thickness), drops, the big puddle with waves and foam.
import wt30;  w = wt30.Water(col);  w.pose(k)          k = step of the film's clock (picture n = k / 2); data from wt30_make.py and wt30_pud.py in cache/wt30/"""
import bpy, os, numpy as np
D = os.environ.get("WTD", "/root/collie/cache/wt30") + "/%04d.npz"; PF = "/root/collie/cache/wt30/pud.npz"
class Nt:
    """short words for shader nodes"""
    def __init__(s, name): s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear(); s.out = s.n("OutputMaterial")
    def n(s, k, **p):
        q = s.t.nodes.new("ShaderNode" + k)
        for a, b in p.items(): setattr(q, a, b)
        return q
    def put(s, v, i):
        if hasattr(v, "links"): s.t.links.new(v, i)
        elif v is not None: i.default_value = v
    def M(s, op, a, b=None, c=None, clamp=False): q = s.n("Math", operation=op, use_clamp=clamp); [s.put(v, q.inputs[i]) for i, v in enumerate((a, b, c))]; return q.outputs[0]
    def at(s, name): return s.n("Attribute", attribute_name=name)
    def mix(s, f, a, b): q = s.n("MixShader"); s.put(f, q.inputs[0]); s.put(a, q.inputs[1]); s.put(b, q.inputs[2]); return q.outputs[0]
    def mixc(s, f, a, b): q = s.n("Mix", data_type="RGBA"); s.put(f, q.inputs[0]); s.put(a, q.inputs[6]); s.put(b, q.inputs[7]); return q.outputs[2]
    def sh(s, k, col=None, rough=None, nrm=None, **p):
        q = s.n(k, **p)
        if col is not None: s.put(col, q.inputs["Color"])
        if rough is not None: q.inputs["Roughness"].default_value = rough
        if nrm is not None: s.put(nrm, q.inputs["Normal"])
        return q.outputs[0]
MILK = (.094, .075, .053, 1); DEEP = (.085, .062, .040, 1); CLAY = (.050, .036, .025, 1)
KN = {}
def vary(n):
    """tests only: WTV="690 S:pm=300,milk=.09/.06/.04,wave=.002,shine=1 D:pm=150;691 ..." gives single pictures another material"""
    for q in os.environ.get("WTV", "").split(";"):
        w = q.split()
        if not w or int(w[0]) != n: continue
        for x in w[1:]:
            a, _, b = x.partition(":")
            for y in b.split(","): u, _, v = y.partition("="); v = tuple(map(float, v.split("/"))); i = KN[a][u]; i.default_value = (*v, 1) if len(v) > 1 else (-v[0] if u == "pm" else v[0])
def water_mat(name, per_metre=300., shine=1., wave=.0022):
    """muddy water: clear where thin, milky coffee brown where thick; clods of mud are opaque; shine = how much of the mirrored sky stays (torn water is never as smooth as its model)"""
    t = Nt(name); op = t.M("SUBTRACT", 1.0, t.M("EXPONENT", pm_ := t.M("MULTIPLY", t.at("thick").outputs["Fac"], -per_metre))); mud = t.at("mud").outputs["Fac"]; clod = t.at("clod").outputs["Fac"]; op = t.M("MAXIMUM", t.M("MULTIPLY", op, t.M("MULTIPLY_ADD", mud, .9, .55)), clod, clamp=True)
    c = t.mixc(clod, MILK, CLAY); K = KN.setdefault("S" if wave else "D", {}); K["pm"] = pm_.node.inputs[1]; K["milk"] = c.node.inputs[6]; fr = t.n("Fresnel"); fr.inputs["IOR"].default_value = 1.333; nz = t.n("TexNoise"); nz.inputs["Scale"].default_value = 95.; nz.inputs["Detail"].default_value = 2.; bu = t.n("Bump"); bu.inputs["Strength"].default_value = 1.; bu.inputs["Distance"].default_value = 1.; geo = t.n("NewGeometry"); t.put(geo.outputs["Position"], nz.inputs["Vector"]); wv = t.M("MULTIPLY", nz.outputs[0], wave); K["wave"] = wv.node.inputs[1]; t.put(wv, bu.inputs["Height"]); nr = bu.outputs[0] if wave else None; [t.put(nr, fr.inputs["Normal"]) for _ in (1,) if wave]; f = t.M("MULTIPLY", fr.outputs[0], shine); K["shine"] = f.node.inputs[1]; body = t.mix(f, t.mix(.42, t.sh("BsdfDiffuse", c, None, nr), t.sh("BsdfTranslucent", c, None, nr)), t.sh("BsdfGlossy", (1, 1, 1, 1), .09, nr)); q = t.n("BsdfRefraction"); q.inputs["IOR"].default_value = 1.333; q.inputs["Roughness"].default_value = 0; q.inputs["Color"].default_value = (.97, .955, .93, 1); K["tint"] = q.inputs["Color"]; [t.put(nr, q.inputs["Normal"]) for _ in (1,) if wave]; t.put(t.mix(op, t.mix(f, q.outputs[0], t.sh("BsdfGlossy", (1, 1, 1, 1), .04, nr)), body), t.out.inputs[0]); return t.m
def attr(d, nm, ty, v, dom="POINT"):
    a = d.attributes.get(nm) or d.attributes.new(nm, ty, dom); a.data.foreach_set("vector" if ty == "FLOAT_VECTOR" else "value", np.asarray(v, np.float32).ravel())
def clear(i):
    """drops thrown up by a paw: most nearly clear, a few as brown as the puddle"""
    return .06 + .80 * np.mod(i.astype(np.float64) * .6180339887, 1.) ** 3
def skin(p, h, f, rim):
    """closes a sheet: its two sides lie half a thickness off the middle and meet in the rim"""
    a, b, c = p[f[:, 0]], p[f[:, 1]], p[f[:, 2]]; g = np.cross(b - a, c - a).astype(np.float64); n = np.stack([sum(np.bincount(f[:, i], g[:, j], len(p)) for i in range(3)) for j in range(3)], 1); n = (n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-20)).astype(np.float32); hn = n * h[:, None]; up = p + hn; k = np.where(~rim)[0]; dn = p[k] - hn[k]; ix = np.arange(len(p), dtype=np.int32); ix[k] = len(p) + np.arange(len(k), dtype=np.int32); return np.concatenate([up, dn]), np.concatenate([f, ix[f][:, ::-1]]), k
def ico(k):
    """a round ball of triangles, split k times"""
    g = (1 + 5 ** .5) / 2; v = [(-1, g, 0), (1, g, 0), (-1, -g, 0), (1, -g, 0), (0, -1, g), (0, 1, g), (0, -1, -g), (0, 1, -g), (g, 0, -1), (g, 0, 1), (-g, 0, -1), (-g, 0, 1)]; f = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]; v = [np.array(x, float) / np.linalg.norm(x) for x in v]
    for _ in range(k):
        mid = {}; nf = []
        def m(a, b):
            q = (min(a, b), max(a, b))
            if q not in mid: x = v[a] + v[b]; v.append(x / np.linalg.norm(x)); mid[q] = len(v) - 1
            return mid[q]
        for a, b, c in f: x, y, z = m(a, b), m(b, c), m(c, a); nf += [(a, x, z), (b, y, x), (c, z, y), (x, y, z)]
        f = nf
    return np.array(v, np.float32), np.array(f, np.int32)
BALL = ico(2)
def blobs(p, r, i, t):
    """drops of a few millimetres are never round: they are drawn out, dented and swing; the number i of a drop fixes its shape for its whole life"""
    V, F = BALL; n = len(p); q = np.random.default_rng(12); tab = q.normal(size=(4096, 16)).astype(np.float32); w = tab[(i * 7919) % 4096]; amp = np.clip((r / .0016) ** .8, .25, 1.6) * .10 * np.exp(.35 * w[:, 0]); ph = 6.28 * w[:, 1] + t * 2 * np.pi * np.clip(28 * (.002 / r) ** 1.5, 5, 60); a = w[:, 2:5]; a = a / np.linalg.norm(a, axis=1, keepdims=True); b = np.cross(a, w[:, 5:8]); b /= np.maximum(np.linalg.norm(b, axis=1, keepdims=True), 1e-6); x, y = V @ a.T, V @ b.T; z2 = 1 - x * x - y * y; s = amp * (.75 + .45 * np.sin(ph)); rad = 1 + s * (1.5 * x * x - .5) * 1.5 + .45 * s * (y * y - z2) + .55 * amp * w[:, 8] * (x ** 3 - .6 * x) + .25 * amp * w[:, 9] * x * y; rad = np.clip(rad, .35, 2.4); P = p[:, None] + (V[None] * (rad.T * r[:, None])[..., None]); return P.reshape(-1, 3).astype(np.float32), (F[None] + (np.arange(n, dtype=np.int32) * len(V))[:, None, None]).reshape(-1, 3)
class Water:
    def __init__(s, col):
        s.pc = bpy.data.pointclouds.new("wt30_drops"); s.o = bpy.data.objects.new("wt30_drops", s.pc); s.pc.materials.append(water_mat("wt30_drop", 300., 1., 0)); s.me = bpy.data.meshes.new("wt30_sheet"); s.so = bpy.data.objects.new("wt30_sheet", s.me); s.me.materials.append(water_mat("wt30_sheet")); s.n = 0
        for o in (s.o, s.so): col.objects.link(o); o.visible_shadow = False; o.visible_diffuse = False
        c = bpy.context.scene.cycles; s.b = (c.max_bounces, c.transmission_bounces); s.pud = None
        if os.path.exists(PF):
            import wt30_surf; s.pud = wt30_surf.Puddle(col); q = bpy.data.objects.get("Puddle")
            if q: q.hide_render = True
    def pose(s, k):
        n = int(k) // 2; f = D % n; sc = bpy.context.scene; c = sc.cycles; z = np.load(f) if os.path.exists(f) else None
        if os.environ.get("NEED") and z is None: raise RuntimeError("no water for step %d" % k)
        m = 0 if z is None else len(z["r"]); s.o.hide_render = m == 0; sh = z is not None and "sp" in z.files; s.so.hide_render = not sh and not (m and (z["px"] > .95).any()); c.max_bounces, c.transmission_bounces = (14, 14) if m > 3000 or sh else s.b; fps = sc.render.fps
        big = np.zeros(m, bool) if not m else (z["px"] > .95) & (z["kd"] != 9); nb = int(big.sum())
        if m:
            if m != s.n: s.pc.resize(m); s.n = m
            r = np.where(big, z["r"] * .02, z["r"]).astype(np.float32); kd = z["kd"]; mu = z["m"].astype(np.float32) / 255; attr(s.pc, "position", "FLOAT_VECTOR", z["p"] + z["o"]); attr(s.pc, "velocity", "FLOAT_VECTOR", z["v"].astype(np.float32) * fps); attr(s.pc, "radius", "FLOAT", r); attr(s.pc, "thick", "FLOAT", np.where(kd == 5, r * clear(z["i"]), r).astype(np.float32)); attr(s.pc, "mud", "FLOAT", mu); attr(s.pc, "clod", "FLOAT", np.where((kd == 1) & (r > .0011), .95, np.where(kd == 1, .45, 0))); s.pc.update_tag(); s.o.update_tag()
        if sh or nb:
            p, h, fa, rim, v = (z["sp"], z["sh"].astype(np.float32), z["sf"], z["sb"], z["sv"].astype(np.float32) * fps) if sh else (np.zeros((0, 3), np.float32), np.zeros(0, np.float32), np.zeros((0, 3), np.int32), np.zeros(0, bool), np.zeros((0, 3), np.float32))
            P, F, q = skin(p, h, fa, rim) if sh else (p, fa, np.zeros(0, int)); v = np.concatenate([v, v[q]]); h = np.concatenate([h, h[q]]); mud = np.full(len(P), .6, np.float32); clod = np.zeros(len(P), np.float32)
            if nb: bp, bf = blobs(z["p"][big], z["r"][big], z["i"][big].astype(np.int64), float(z["t"])); u = lambda x: np.repeat(np.asarray(x, np.float32), len(BALL[0]), 0); F = np.concatenate([F, bf + len(P)]); P = np.concatenate([P, bp]); v = np.concatenate([v, u(z["v"][big].astype(np.float32) * fps)]); h = np.concatenate([h, u((z["r"][big] * np.where(kd[big] == 5, clear(z["i"][big]), 1.)).astype(np.float32))]); mud = np.concatenate([mud, u(mu[big])]); clod = np.concatenate([clod, u(np.where(kd[big] == 1, .95, 0))])
            me = s.me; me.clear_geometry(); me.vertices.add(len(P)); me.loops.add(F.size); me.polygons.add(len(F)); me.vertices.foreach_set("co", (P + z["o"]).astype(np.float32).ravel()); me.loops.foreach_set("vertex_index", F.astype(np.int32).ravel()); me.polygons.foreach_set("loop_start", np.arange(0, F.size, 3, dtype=np.int32)); me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)) if hasattr(me.polygons[0], "use_smooth") else None; attr(me, "velocity", "FLOAT_VECTOR", v); attr(me, "thick", "FLOAT", h); attr(me, "mud", "FLOAT", mud); attr(me, "clod", "FLOAT", clod); me.update(); s.so.update_tag()
        if s.pud: s.pud.pose(n)
        vary(n)
