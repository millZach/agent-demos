"""The valley below, the hills behind it and the edges of our own field.
python src/meadow_valley.py  (venv, once)  paints the field map and scatters hedges and trees into tex/valley.npz, tex/valley_near.png, tex/valley_far.png
build(...)                   (Blender)     makes the land and the trees"""
import numpy as np, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain, meadow_field as field
TEX = "/work/grass/tex"
NEAR = (-1300.0, 1300.0, 130.0, 2730.0); FAR = (-6500.0, 6500.0, -500.0, 12500.0)

def land(x, y):
    """Ground height outside our own field."""
    x, y = np.asarray(x, float), np.asarray(y, float); z = np.interp(np.minimum(y, 399), terrain._y, terrain._z); f = field.ss(y, 250, 900)
    z = z + f * (field.fbm(x, y, 900, 71) - .5) * 26 + field.ss(np.abs(x), 200, 900) * (1 - field.ss(y, 60, 400)) * (field.fbm(x, y, 420, 75) - .5) * 40 + field.ss(np.abs(x), 60, 400) * (field.fbm(x, y, 150, 77) - .5) * 5 * (1 - f)
    z = z - 9 * np.exp(-((y - 1050 - 90 * np.sin(x / 420.0)) / 260) ** 2)                                # the stream runs here
    r = 1700 + 500 * (field.fbm(x, y * 0, 1500, 81) - .5); z = z + field.ss(y, r, r + 2600) * (95 + 150 * (field.fbm(x, y, 2600, 83) - .35)) + field.ss(y, 5200, 9500) * (130 + 160 * (field.fbm(x, y, 3800, 87) - .4)); return z

def bake():
    import cv2; g = np.random.default_rng(12); polys = []
    def split(P, depth):
        A = .5 * abs(np.dot(P[:, 0], np.roll(P[:, 1], 1)) - np.dot(P[:, 1], np.roll(P[:, 0], 1))); far = P[:, 1].mean() > 2600
        if A < g.uniform(1.4e4, 6.5e4) * (2.6 if far else 1) or depth > 16: polys.append(P); return
        e = np.roll(P, -1, 0) - P; k = np.argmax((e ** 2).sum(1)); d = e[k] / np.linalg.norm(e[k]); th = g.normal(0, .13); n = np.array([d[0] * np.cos(th) - d[1] * np.sin(th), d[0] * np.sin(th) + d[1] * np.cos(th)]); c = P[k] + e[k] * g.uniform(.36, .64); s = (P - c) @ n; a, b = [], []
        for i in range(len(P)):
            j = (i + 1) % len(P); (a if s[i] >= 0 else b).append(P[i])
            if s[i] * s[j] < 0: q = P[i] + (P[j] - P[i]) * s[i] / (s[i] - s[j]); a.append(q); b.append(q)
        split(np.array(a), depth + 1); split(np.array(b), depth + 1)
    R = lambda a: np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]); split(np.array([(-6400, 140), (6400, 140), (6400, 7000), (-6400, 7000)], float) @ R(.10), 0)
    pal = [((.050, .088, .018), .24), ((.080, .125, .022), .17), ((.120, .150, .034), .13), ((.028, .062, .018), .15), ((.300, .265, .120), .12), ((.330, .250, .075), .06), ((.115, .078, .048), .05), ((.175, .180, .060), .08)]; pc = np.array([p for _, p in pal]); pc /= pc.sum()      # pasture x3, dark crop, cut hay, ripening, ploughed, mown
    imgs = {}
    for nm, (x0, x1, y0, y1), n in (("near", NEAR, 4096), ("far", FAR, 4096)):
        im = np.zeros((n, n, 3), np.float32); im[:] = (.06, .095, .022); g2 = np.random.default_rng(5); sx, sy = n / (x1 - x0), n / (y1 - y0); yy, xx = np.mgrid[0:n, 0:n].astype(np.float32); X, Y = x0 + xx / sx, y0 + yy / sy
        px = lambda P: np.round(np.stack([(P[:, 0] - x0) * sx, (P[:, 1] - y0) * sy], -1) * 16).astype(np.int32)
        lab = np.zeros((n, n), np.int32)
        for i, P in enumerate(polys): cv2.fillPoly(lab, [px(P)], i + 1, 8, 4)
        K = len(polys) + 1; col = np.zeros((K, 3), np.float32); col[0] = (.06, .095, .022); amp = np.zeros(K, np.float32); per = np.ones(K, np.float32); an = np.zeros(K, np.float32)
        for i in range(1, K): k = g2.choice(len(pal), p=pc); col[i] = np.array(pal[k][0]) * g2.uniform(.82, 1.2); amp[i] = [.04, .07, .16, .10, .34, .16, .14, .30][k]; per[i] = g2.uniform(10, 26); an[i] = g2.uniform(0, 3.14)
        rows = np.sin((X * np.cos(an[lab]) + Y * np.sin(an[lab])) * 6.283 / per[lab]); im = col[lab] * (1 + amp[lab] * rows + .5 * (field.fbm(X, Y, 46, 21) - .5) + .35 * (field.fbm(X, Y, 9, 23, 2) - .5))[..., None]
        for P in polys: cv2.polylines(im, [px(P)], True, (.022, .036, .010), max(1, int(round(5 * sx))), cv2.LINE_AA, 4)
        lx = np.arange(-900, 1300, 10.0); lane = np.stack([lx, 640 + 120 * np.sin(lx / 260) + .25 * lx], -1); cv2.polylines(im, [px(lane)], False, (.27, .245, .20), max(1, int(round(4.5 * sx))), cv2.LINE_AA, 4)
        cv2.imwrite(f"{TEX}/valley_{nm}.png", (np.clip(im[..., ::-1], 0, 1) ** (1 / 2.2) * 65535).astype(np.uint16)); imgs[nm] = im
    H, T = [], []                                 # hedge pieces (x, y, angle, height), trees (x, y, height)
    seen = set()
    for P in polys:
        for a, b in zip(P, np.roll(P, -1, 0)):
            key = tuple(sorted([tuple(np.round(a / 3)), tuple(np.round(b / 3))])); L = np.hypot(*(b - a))
            if key in seen or L < 8: continue
            seen.add(key); m = (a + b) / 2; d = np.hypot(*m)
            if abs(np.degrees(np.arctan2(m[0], m[1]))) > 62 or d > 4200: continue
            st = 4.2 if d < 1500 else 8.5; u = np.arange(0, L, st); keep = g.uniform(0, 1, len(u)) > .06 + .25 * (g.uniform() < .2); hh = g.uniform(1.7, 3.6); q = a + (b - a) * (u / L)[:, None]; q = q[keep] + g.normal(0, .5, (keep.sum(), 2)); ang = np.full(len(q), np.arctan2(*(b - a)[::-1]))
            H.append(np.stack([q[:, 0], q[:, 1], ang, hh * g.uniform(.8, 1.3, len(q)), np.full(len(q), st / 4.2)], -1)); k = g.uniform(0, 1, len(q)) < (.075 if d < 1500 else .16) * g.uniform(.3, 2.0); T.append(np.stack([q[k, 0], q[k, 1], g.uniform(7, 17, k.sum())], -1))
    for cx, cy, rx, ry, n in ((-520, 1250, 160, 70, 420), (640, 900, 90, 60, 170), (150, 1750, 260, 60, 480), (-1100, 2100, 300, 120, 700), (1250, 2300, 350, 110, 800), (-200, 3000, 500, 130, 1000), (900, 3500, 600, 130, 1000), (-1500, 3600, 600, 150, 1000), (-300, 560, 40, 22, 45)):
        a = g.uniform(0, 6.283, n); q = np.sqrt(g.uniform(0, 1, n)) * (1 + .25 * np.sin(a * 3 + cx)); T.append(np.stack([cx + rx * q * np.cos(a), cy + ry * q * np.sin(a), g.uniform(10, 18, n)], -1))
    lx = np.arange(-1000, 1300, 7.0); st = 1050 + 90 * np.sin(lx / 420.0); k = g.uniform(0, 1, len(lx)) < .5; T.append(np.stack([lx[k], st[k] + g.normal(0, 5, k.sum()), g.uniform(6, 13, k.sum())], -1)); H, T = np.concatenate(H), np.concatenate(T); T = T[np.abs(np.degrees(np.arctan2(T[:, 0], T[:, 1]))) < 60]
    np.savez(f"{TEX}/valley.npz", H=H, T=T); print("fields", len(polys), "hedge pieces", len(H), "trees", len(T))
    cv2.imwrite("valley_map.jpg", cv2.resize((np.clip(imgs["near"][::4, ::4, ::-1] * 2.5, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8), (900, 900))[::-1])

def crown(g, blobs, n, size, mat, geo, G, flat=.5):
    """Leaf clumps on the skin of a heap of blobs. blobs (k, 4): x, y, z, r"""
    w = blobs[:, 3] ** 2; b = blobs[g.choice(len(blobs), n, p=w / w.sum())]; d = geo.unit(g.normal(0, 1, (n, 3)) + (0, 0, .25)); p = b[:, :3] + d * (b[:, 3] * g.uniform(.62, 1.06, n))[:, None]; f = geo.unit(d * flat + g.normal(0, .6, (n, 3)) - (0, 0, .15))
    geo.scales(G, p, f, geo.unit(d + g.normal(0, .5, (n, 3))), size * g.uniform(.7, 1.4, n), size * .8 * g.uniform(.7, 1.3, n), np.clip(g.uniform(0, .6, n) + .4 * (blobs[g.integers(0, len(blobs), n), 3] > 0) * g.uniform(0, 1, n), 0, 1), mat, sv=.6)

def tree(seed, geo, n=5600, size=.030):
    """A field tree of height 1."""
    g = np.random.default_rng(300 + seed); G = geo.Geo(); kind = seed % 4; lo, top, w, mid, k = ((.13, .84, .50, .46, 26), (.20, .92, .30, .55, 20), (.08, .80, .40, .36, 22), (.24, .90, .42, .60, 18))[kind]       # broad oak, ash, bushy hedge tree, old open crown
    lean = g.normal(0, .06, 2); a = g.uniform(0, 6.283, k); z = g.uniform(lo, top, k); r = w * np.sqrt(np.clip(1 - ((z - mid) / (.53 * (top - lo))) ** 2, .06, 1)) * g.uniform(.35, 1.0, k) * (1 + .30 * np.cos(a * 2 + g.uniform(0, 6))); B = np.stack([r * np.cos(a) + lean[0] * z, r * np.sin(a) + lean[1] * z, z, g.uniform(.07, .17, k) * (1.15 if kind == 0 else 1)], -1); B = np.concatenate([B, [[lean[0] * .5, lean[1] * .5, mid, .20]]])
    crown(g, B, n, size, geo.LEAF, geo, G); P = np.array([[[0, 0, 0], [.01, 0, .2], [0, .01, .45], [0, 0, .7]]]); T = geo.unit(np.gradient(P, axis=1)); S = np.broadcast_to(np.array([1.0, 0, 0]), P.shape); geo.tubes(G, P, T, S, np.array([.024]), np.array([.5]), geo.DARK, 6); return G.done()
def hedge(seed, geo, n=1500, size=.13):
    """A piece of hedge 4.6 m long, 1 m high (scaled later), along x."""
    g = np.random.default_rng(400 + seed); G = geo.Geo(); k = 14; B = np.stack([np.linspace(-2.3, 2.3, k) + g.normal(0, .15, k), g.normal(0, .18, k), g.uniform(.35, .70, k), g.uniform(.28, .46, k)], -1); crown(g, B, n, size, geo.LEAF, geo, G); return G.done()
def hawthorn(seed, geo, bloom=.5, n=12500):
    """A hawthorn 1 unit high (about 4.5 m) with blossom along its boughs."""
    g = np.random.default_rng(500 + seed); G = geo.Geo(); P, R = [], []
    def grow(p, d, L, r, depth):
        k = 5; q = [p]; 
        for i in range(k): d = geo.unit(d + g.normal(0, .16, 3) + np.array([-.02, -.03, .05])); q.append(q[-1] + d * L / k)
        P.append(np.array(q)); R.append(r)
        if depth < 3:
            for _ in range(int(g.integers(3, 5))): grow(q[int(g.integers(2, k + 1))], geo.unit(d + g.normal(0, .75, 3) + np.array([0, 0, .1])), L * g.uniform(.5, .78), r * .55, depth + 1)
    for _ in range(3): grow(np.array([g.normal(0, .02), g.normal(0, .02), 0]), geo.unit(np.array([g.normal(0, .35), g.normal(0, .35), 1.0])), .40, .020, 0)
    P = np.array(P); T = geo.unit(np.gradient(P, axis=1)); S = geo.unit(np.cross(T, np.array([.3, .9, .1]))); geo.tubes(G, P, T, S, np.array(R), np.full(len(P), .5), geo.DARK, 5, taper=.6)
    tip = P[np.array(R) < .0075]; i = g.integers(0, len(tip), n); j = g.integers(1, 6, n); c = tip[i, j] + g.normal(0, .030, (n, 3)); mid = np.array([0, 0, .55]); o = geo.unit(c - mid + g.normal(0, .25, (n, 3))); geo.scales(G, c, geo.unit(o + g.normal(0, .7, (n, 3))), o, .0230 * g.uniform(.7, 1.3, n), .0190, g.uniform(0, 1, n), geo.LEAF, sv=.6)
    m = int(n * bloom * .8); i = g.integers(0, len(tip), m); keep = g.uniform(0, 1, len(tip))[i] < .75; i = i[keep]; m = len(i); c = tip[i, g.integers(2, 6, m)] + np.array([0, 0, .008]) + g.normal(0, .017, (m, 3)); o = geo.unit(c - mid + g.normal(0, .2, (m, 3)) + (0, 0, .3)); geo.scales(G, c, geo.unit(np.cross(o, g.normal(0, 1, (m, 3)))), o, .0115 * g.uniform(.7, 1.3, m), .0110, g.uniform(0, 1, m), geo.WHITE, sv=.5, cup=.4); return G.done()

def build(scene, coll, cam, view, fr, M):
    import bpy; geo = M.geo; g = np.random.default_rng(8); Z = np.load(f"{TEX}/valley.npz"); N = M.N
    # land
    az = np.radians(np.linspace(-100, 100, 361)); rr = np.concatenate([np.arange(90, 420, 7.0), 420 * np.exp(np.linspace(0, np.log(12000 / 420), 200))]); A, R = np.meshgrid(az, rr); X, Y = R * np.sin(A), R * np.cos(A); H = land(X, Y); inside = np.minimum(108 - np.abs(X), 148 - Y); H = H - np.clip(inside * .25, 0, 3.0); n = len(az); k = len(rr)
    f = (np.arange(k - 1)[:, None] * n + np.arange(n - 1)[None]).ravel(); Q = np.stack([f, f + n, f + n + 1, f + 1], -1); geoland = dict(V=np.stack([X, Y, H], -1).reshape(-1, 3).astype(np.float32), C=np.ones((n * k, 4), np.float32), Q=Q, T=np.zeros((0, 3), int), MQ=np.zeros(len(Q), int), MT=np.zeros(0, int))
    m = bpy.data.materials.new("valley_land"); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); q = N(t); pos = t.nodes.new("ShaderNodeNewGeometry").outputs["Position"]; xyz = t.nodes.new("ShaderNodeSeparateXYZ"); q.put(xyz.inputs[0], pos)
    def tex(nm, B): i = t.nodes.new("ShaderNodeTexImage"); i.image = M.image(f"{TEX}/valley_{nm}.png"); i.extension = "EXTEND"; q.put(i.inputs[0], q.map(pos, (-B[0] / (B[1] - B[0]), 1 + B[2] / (B[3] - B[2]), 0), scale=(1 / (B[1] - B[0]), -1 / (B[3] - B[2]), 1))); return i.outputs[0]
    e = q.m("MULTIPLY", q.ramp(q.m("ABSOLUTE", xyz.outputs[0]), 1150, 1290, 1, 0), q.ramp(xyz.outputs[1], 2500, 2700, 1, 0)); c = q.mix(e, tex("far", FAR), tex("near", NEAR)); c = q.v("MULTIPLY", c, (2.0, 1.75, 1.7)); own = M.sward(q, pos); c = q.mix(q.ramp(q.m("ADD", xyz.outputs[1], q.m("MULTIPLY", q.m("ABSOLUTE", xyz.outputs[0]), .25)), M.FOOT - 2, M.FOOT + 1), own, c)   # our own field ends at the hedge below
    d = t.nodes.new("ShaderNodeBsdfDiffuse"); q.put(d.inputs[0], c); o = t.nodes.new("ShaderNodeOutputMaterial"); q.put(o.inputs[0], M.haze(q, d.outputs[0]))
    me = M.to_mesh(geoland, "valley_land", {"blade": m}); coll.objects.link(bpy.data.objects.new("valley_land", me))
    # leaves with air in front of them
    def far_leaf(nm, stops, tr, base=None):
        m = bpy.data.materials.new("valley_" + nm); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); q = N(t); a = t.nodes.new("ShaderNodeAttribute"); a.attribute_name = "Col"; s = t.nodes.new("ShaderNodeSeparateColor"); q.put(s.inputs[0], a.outputs["Color"]); b = t.nodes.new("ShaderNodeAttribute"); b.attribute_type = "INSTANCER"; b.attribute_name = "tint"
        r = t.nodes.new("ShaderNodeValToRGB"); q.put(r.inputs[0], s.outputs[0]); r.color_ramp.elements[0].color = (*stops[0], 1); r.color_ramp.elements[1].color = (*stops[1], 1); c = q.v("MULTIPLY", r.outputs[0], b.outputs["Color"]); d = t.nodes.new("ShaderNodeBsdfDiffuse"); q.put(d.inputs[0], c); l = t.nodes.new("ShaderNodeBsdfTranslucent"); q.put(l.inputs[0], q.v("MULTIPLY", c, tr)); w = t.nodes.new("ShaderNodeAddShader"); q.put(w.inputs[0], d.outputs[0]); q.put(w.inputs[1], l.outputs[0]); o = t.nodes.new("ShaderNodeOutputMaterial"); q.put(o.inputs[0], M.haze(q, w.outputs[0])); return m
    vm = {"leaf": far_leaf("leaf", ((.026, .050, .012), (.070, .110, .022)), (1.2, 1.5, .5)), "dark": far_leaf("bark", ((.05, .042, .034), (.07, .06, .05)), (0, 0, 0)), "white": far_leaf("blossom", ((.55, .53, .46), (.74, .72, .66)), (.7, .7, .65))}
    def put(name, shapes, x, y, z, sx, sy, sz, yaw, idx, tint):
        L = M.Lib(name, vm); [L.put(M.to_mesh(s, name, vm)) for s in shapes]; n = len(x); c = M.Cloud(name, L, n, coll); A = np.zeros((n, 4, 4)); co, si = np.cos(yaw), np.sin(yaw); A[:, 0, 0], A[:, 0, 1], A[:, 1, 0], A[:, 1, 1], A[:, 2, 2] = co * sx, si * sx, -si * sy, co * sy, sz; A[:, 3, 0], A[:, 3, 1], A[:, 3, 2], A[:, 3, 3] = x, y, z, 1; c.set(M=A, idx=idx, vis=np.ones(n, bool), tint=np.concatenate([tint, np.ones((n, 1))], 1))
    def ok(x, y): return y + .25 * np.abs(x) > M.FOOT + 5
    h = Z["H"]; h = h[ok(h[:, 0], h[:, 1])]; n = len(h); tint = lambda n, s=.18: np.clip(1 + g.normal(0, s, (n, 1)) + g.normal(0, .06, (n, 3)), .5, 1.6); base = lambda x, y: np.where((np.abs(x) < 110) & (y < 150), terrain.height(x, np.minimum(y, 399)), land(x, y))
    xf = np.arange(-420, 420, 4.0); h = np.concatenate([h, np.stack([xf, M.FOOT - .25 * np.abs(xf) + g.normal(0, .5, len(xf)), np.where(xf > 0, -.245, .245), g.uniform(2.0, 3.2, len(xf)), np.ones(len(xf))], -1)]); n = len(h); put("hedge", [hedge(s, geo) for s in range(6)], h[:, 0], h[:, 1], base(h[:, 0], h[:, 1]) - .15, h[:, 4] * 1.05, np.sqrt(h[:, 3] * .75), h[:, 3], h[:, 2], g.integers(0, 6, n), tint(n)); w = np.concatenate([Z["T"], [(-52, 157, 11), (-38, 160, 8), (-9, 167, 12), (22, 164, 9), (41, 159, 13), (58, 155, 10), (96, 146, 14), (-88, 148, 13), (-120, 139, 9)]]); w = w[w[:, 1] + .25 * np.abs(w[:, 0]) > M.FOOT - 2]; n = len(w); s = w[:, 2]
    put("tree", [tree(s, geo) for s in range(12)], w[:, 0], w[:, 1], base(w[:, 0], w[:, 1]) - .2, s * g.uniform(.85, 1.35, n), s * g.uniform(.85, 1.35, n), s, g.uniform(0, 6.28, n), g.integers(0, 12, n), tint(n, .22))
    # our own field: a thorn hedge down the right side, a fence on the left, hawthorns in flower, bushes along the brow
    y = np.arange(-34, 128, 1.55); x = 35.5 + 1.6 * np.sin(y * .05) + g.normal(0, .3, len(y)); y2 = np.arange(-30, 120, 2.6); k = g.uniform(0, 1, len(y2)) < .20; x2 = np.full(k.sum(), -31.0) + g.normal(0, .8, k.sum()); y2 = y2[k]; bx = np.array([-19, -16.5, 14, 27.5, 30, -26, 21, -27, 24, -14.5, 12.5]); by = np.array([-15, -17, -21, -12, -14, -24, 27, 44, 66, -30, 103.0]); bs = np.array([4.6, 3.6, 3.9, 4.8, 3.6, 5.2, 3.4, 4.1, 3.0, 5.0, 4.4])
    X = np.concatenate([x, x2, bx]); Y = np.concatenate([y, y2, by]); S = np.concatenate([g.uniform(2.1, 3.3, len(x)), g.uniform(1.6, 3.4, len(x2)), bs]); n = len(X); near = np.array([hawthorn(s, geo, b) for s, b in ((0, .75), (1, .5), (2, .2), (3, .05))], dtype=object)
    put("hawthorn", list(near), X, Y, base(X, Y) - .05, S * g.uniform(.95, 1.3, n), S * g.uniform(.95, 1.3, n), S, g.uniform(0, 6.28, n), np.concatenate([g.choice(4, n - len(bx), p=[.12, .28, .35, .25]), g.integers(0, 2, len(bx))]), tint(n, .12))
    G = geo.Geo(); y = np.arange(-40, 130, 2.7); x = -31 + .12 * np.sin(y); z = base(x, y); box = np.array([[a, b, c] for c in (0, 1) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]); Q = np.array([[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7], [4, 5, 6, 7]]); n = len(y); lean = g.normal(0, .035, (n, 2))
    V = box[None] * np.array([.045, .045, 1.25]) + np.stack([x, y, z - .1], -1)[:, None]; V[:, 4:, :2] += lean[:, None]; C = np.zeros((n, 8, 4)); C[..., 0] = g.uniform(0, 1, n)[:, None]; G.add(V, C, (np.arange(n)[:, None, None] * 8 + Q[None]).reshape(-1, 4), None, geo.STRAW)
    for hz in (.35, .62, .88, 1.10): P = np.stack([x + lean[:, 0] * hz, y, z + hz], -1)[None]; T = geo.unit(np.gradient(P, axis=1)); S_ = np.broadcast_to(np.array([1.0, 0, 0]), P.shape); geo.tubes(G, P, T, S_, np.array([.0016]), np.array([.2]), geo.DARK, 3, taper=1)
    vm["straw"] = far_leaf("post", ((.13, .11, .085), (.24, .21, .17)), (0, 0, 0)); coll.objects.link(bpy.data.objects.new("fence", M.to_mesh(G.done(), "fence", vm)))
    # a farm and a village
    G = geo.Geo(); wall, roof = [], []
    for cx, cy, n, sp in ((-330, 880, 7, 30), (420, 1420, 26, 85), (-900, 1900, 9, 40), (60, 2350, 14, 70)):
        for _ in range(n):
            L, W, Hh, a = g.uniform(9, 17), g.uniform(6, 9), g.uniform(3.2, 5.6), g.uniform(0, 3.14); px, py = cx + g.normal(0, sp), cy + g.normal(0, sp * .55); z = float(land(px, py)); u = np.array([[-L, -W, 0], [L, -W, 0], [L, W, 0], [-L, W, 0], [-L, -W, Hh * 2], [L, -W, Hh * 2], [L, W, Hh * 2], [-L, W, Hh * 2], [-L, 0, Hh * 2 + W * 1.7], [L, 0, Hh * 2 + W * 1.7]]) * .5; c, s = np.cos(a), np.sin(a); v = np.stack([px + u[:, 0] * c - u[:, 1] * s, py + u[:, 0] * s + u[:, 1] * c, z + u[:, 2]], -1); C = np.zeros((10, 4)); C[:, 0] = g.uniform()
            G.add(v, C, [[0, 1, 5, 4], [2, 3, 7, 6]], None, geo.WHITE); G.add(v, C, [[1, 2, 6, 5], [3, 0, 4, 7]], [[5, 6, 9], [7, 4, 8]], geo.WHITE); G.add(v * 1.0, C, [[4, 5, 9, 8], [6, 7, 8, 9]], None, geo.RED)
    z = float(land(430, 1400)); t8 = np.array([[a * 3, b * 3, c] for c in (0, 17) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] + [[0, 0, 23]]) + (430, 1400, z); C = np.zeros((9, 4)); G.add(t8, C, Q[:4], [[4, 5, 8], [5, 6, 8], [6, 7, 8], [7, 4, 8]], geo.STRAW)
    vm["red"] = far_leaf("roof", ((.17, .075, .045), (.12, .11, .11)), (0, 0, 0)); vm2 = {**vm, "white": far_leaf("wall", ((.36, .30, .23), (.52, .48, .40)), (0, 0, 0))}; o = bpy.data.objects.new("houses", M.to_mesh(G.done(), "houses", vm2)); coll.objects.link(o); return True

if __name__ == "__main__": bake()
