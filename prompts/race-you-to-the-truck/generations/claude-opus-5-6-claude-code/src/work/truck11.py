"""A used red pickup seen from behind with its tailgate down: worn paint, stamped sheet metal, wheel wells, mud, wet leaves and an old dog blanket.
Local place: x right, y towards the cab, z up; 0 = rear edge of the open tailgate, on the ground."""
import numpy as np, math
def sm(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def nz(p, k, seed, n=11):
    r = np.random.default_rng(seed); o = np.zeros(len(p))
    for _ in range(n): w = r.normal(0, 1, 3); w *= k * r.uniform(.45, 1.7) / np.linalg.norm(w); o += np.sin(p @ w + r.uniform(0, 6.28))
    return o / math.sqrt(n / 2)
def fine(p, k, seed): return .55 * nz(p, k, seed) + .30 * nz(p, 2.3 * k, seed + 1) + .20 * nz(p, 5.1 * k, seed + 2)
def grid(nx, ny, fn):
    u, v = np.meshgrid(np.linspace(0, 1, nx), np.linspace(0, 1, ny)); P = fn(u.ravel(), v.ravel()); i = np.arange((nx - 1) * (ny - 1)); a = i // (nx - 1) * nx + i % (nx - 1); return np.stack(P, -1).astype(float), np.stack([a, a + 1, a + nx + 1, a + nx], 1)
def rbox(c, s, r=.02, n=7):
    """box with rounded edges"""
    V, F, o = [], [], 0; s = np.asarray(s, float) / 2; r = min(r, s.min() * .98); g = np.concatenate([[-1.0], np.linspace(-.999, .999, n), [1.0]])
    for ax in range(3):
        for sg in (-1, 1):
            b, d = [k for k in range(3) if k != ax]; m = 10; e = lambda L: np.unique(np.concatenate([-L + r * np.linspace(0, 1, 5), np.linspace(-L + r, L - r, m), L - r * np.linspace(0, 1, 5)])); B, D = np.meshgrid(e(s[b]), e(s[d])); P = np.zeros((B.size, 3)); P[:, b], P[:, d], P[:, ax] = B.ravel(), D.ravel(), sg * s[ax]; q = np.clip(P, -(s - r), s - r); t = P - q; t /= np.linalg.norm(t, axis=1)[:, None] + 1e-12; P = q + t * r
            nx, ny = B.shape[1], B.shape[0]; i = np.arange((nx - 1) * (ny - 1)); a = i // (nx - 1) * nx + i % (nx - 1); f = np.stack([a, a + 1, a + nx + 1, a + nx], 1); f = f if (sg > 0) == (ax != 1) else f[:, ::-1]; V.append(P + np.asarray(c)); F.append(f + o); o += len(P)
    return np.concatenate(V), np.concatenate(F)
def cat(parts):
    V, F, o = [], [], 0
    for v, f in parts: V.append(v); F.append(np.asarray(f) + o); o += len(v)
    return np.concatenate(V), np.concatenate(F)
RED, RED2, STEEL, MUD, DRY = map(np.array, ((.090, .010, .008), (.118, .021, .017), (.088, .085, .082), (.040, .029, .021), (.070, .053, .039)))
def mix(a, b, w): w = np.asarray(w)[:, None]; return a * (1 - w) + b * w
def worn(p, seed, scratch=0.0, low=.0, mudz=(.95, .45)):
    """faded paint, chips down to the metal, dirt running upwards from the wheels; returns colour and roughness"""
    n = fine(p, 5, seed); c = mix(np.tile(RED, (len(p), 1)), RED2, sm(.5 + .45 * n)); r = np.full(len(p), .56) + .10 * n
    chip = sm((fine(p, 46, seed + 9) - 1.55 + .75 * scratch) / .18); c = mix(c, STEEL, chip * .85); r = r + .15 * chip
    d = sm((mudz[0] - p[:, 2]) / (mudz[0] - mudz[1]) + .33 * fine(p, 11, seed + 20)) * .9 if mudz else 0 * n; d = np.maximum(d, low * sm(.5 + fine(p, 7, seed + 30))); c = mix(c, mix(np.tile(MUD, (len(p), 1)), DRY, sm(.5 + .5 * n)), d); return np.clip(c, .004, 1), np.clip(r + .35 * d, .15, .95)
def build(G):
    add, mat, tube, T = G["add"], G["mat"], G["tube"], G["T"]; bpy = G["bpy"]; r = np.random.default_rng(8); obs = []
    def cm(name, spec=.5):
        m = mat(name, (.5, .5, .5), .5); nt = m.node_tree; b = nt.nodes["Principled BSDF"]
        if "T_col" not in nt.nodes:
            a = nt.nodes.new("ShaderNodeAttribute"); a.name = "T_col"; a.attribute_name = "col"; nt.links.new(a.outputs["Color"], b.inputs["Base Color"]); q = nt.nodes.new("ShaderNodeAttribute"); q.attribute_name = "rgh"; nt.links.new(q.outputs["Fac"], b.inputs["Roughness"]); b.inputs["Specular IOR Level"].default_value = spec
            if name == "truckliner":          # grainy as sprayed rubber
                tc = nt.nodes.new("ShaderNodeTexCoord"); no = nt.nodes.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 150; no.inputs["Detail"].default_value = 4; nt.links.new(tc.outputs["Object"], no.inputs["Vector"]); bu = nt.nodes.new("ShaderNodeBump"); bu.inputs["Strength"].default_value = .85; bu.inputs["Distance"].default_value = .0036; nt.links.new(no.outputs[0], bu.inputs["Height"]); nt.links.new(bu.outputs[0], b.inputs["Normal"]); mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = .28; mr.inputs["From Max"].default_value = .66; mr.inputs["To Min"].default_value = .50; mr.inputs["To Max"].default_value = .05; nt.links.new(q.outputs["Fac"], mr.inputs["Value"]); nt.links.new(mr.outputs["Result"], b.inputs["Specular IOR Level"])
        return m
    def put(name, vf, c, rg, m="truckpaint"):
        v, f = vf; o = add("Pickup " + name, v, f, cm(m), True); o = o or bpy.data.objects["Pickup " + name]; k = o.data.color_attributes.new("col", "FLOAT_COLOR", "POINT"); k.data.foreach_set("color", np.c_[np.broadcast_to(c, (len(v), 3)), np.ones(len(v))].astype(np.float32).ravel()); q = o.data.attributes.new("rgh", "FLOAT", "POINT"); q.data.foreach_set("value", np.broadcast_to(rg, len(v)).astype(np.float32)); o.matrix_world = T; obs.append(o); return o
    def paint(name, vf, seed, scratch=0.0, low=0.0, mudz=(.95, .45)): return put(name, vf, *worn(vf[0], seed, scratch, low, mudz))
    def liner(name, vf, seed, wet=0.0, mud=None):
        p = vf[0]; n = fine(p, 6, seed); c = np.tile(np.array([.030, .030, .0315]), (len(p), 1)) * (1 + .22 * n)[:, None]; dust = sm(.30 + .55 * fine(p, 4.2, seed + 3)) * .55; c = mix(c, np.array([.044, .043, .041]), dust * .5); g = np.full(len(p), .76) + .10 * dust
        if mud is not None: d = np.clip(mud, 0, 1); c = mix(c, mix(np.tile(MUD * .85, (len(p), 1)), DRY * .8, sm(.5 + .4 * nz(p, 8, seed + 5))), d); g = g + .12 * d
        w = np.clip(wet, 0, 1); c = c * (1 - .35 * w)[:, None] if np.ndim(w) else c * (1 - .35 * w); return put(name, vf, np.clip(c, .003, 1), np.clip(g - .56 * w, .14, .97), "truckliner")
    # ---- floor: pressed ribs, paint worn off their tops, mud and water standing in the grooves
    rib = lambda x: sm((np.abs(((x + 10.0725) / .125) % 1 - .5) - .12) / .24)
    fl = grid(330, 200, lambda u, v: (-.80 + 1.60 * u, .552 + 1.975 * v, .864 + .008 * rib(-.80 + 1.60 * u) + 0 * v)); p = fl[0]; p[:, 2] += .0025 * nz(p, 6, 3); rb = rib(p[:, 0]); liner("floor", fl, 40, wet=sm(-.42 + .75 * nz(p, 2.6, 45) + .35 * (1 - rb)) * (1 - .85 * rb) * .72, mud=np.maximum(sm(-.55 + 1.3 * fine(p, 13, 43) - .25 * rb) * .55, sm(-.35 + .80 * fine(p, 4.5, 44) - .35 * rb) * .45))
    # ---- side walls with a rolled rail and one pressed line, wheel wells
    for sg in (-1, 1):
        w = grid(200, 70, lambda u, v: (sg * (.80 - .030 * sm((.862 + .473 * v - 1.275) / .02) + .010 * sm((.012 - np.abs(.862 + .473 * v - 1.12)) / .010) - .008 * sm((.02 - np.abs(((.552 + 1.975 * u) / .49) % 1 - .5) * .49) / .012)), .552 + 1.975 * u, .862 + .473 * v)); w = (w[0], w[1] if sg > 0 else w[1][:, ::-1]); p = w[0]; liner("wall%d" % sg, w, 50 + sg, wet=.10, mud=sm((1.00 - p[:, 2]) / .16 + .5 * fine(p, 9, 53 + sg)) * .60)
        def wellf(u, v, sg=sg): y = .985 + 1.03 * u; h = .225 * sm((y - .985) / .20) * sm((2.015 - y) / .20) + .002; th = v * math.pi / 2; q = 2 / 5.5; return sg * (.801 - (.185 + .010 * (h / .225)) * np.cos(th) ** q), y, .866 + h * np.sin(th) ** q
        wh = grid(420, 170, wellf); wh = (wh[0], wh[1] if sg < 0 else wh[1][:, ::-1]); p = wh[0]; liner("well%d" % sg, wh, 60 + sg, wet=.0, mud=np.maximum(sm(-.75 + 1.5 * fine(p, 22, 63)) * .60, sm(-.40 + .8 * fine(p, 5, 64)) * .30))
        paint("rail%d" % sg, rbox((sg * .872, 1.54, 1.325), (.156, 2.02, .036), .013), 64 + sg, .60, .10, None); paint("side%d" % sg, rbox((sg * .935, 1.54, 1.00), (.050, 2.02, .62), .022), 68 + sg, .1)
        put("pockets%d" % sg, cat([rbox((sg * .872, y_, 1.3425), (.052, .060, .003), .001, 3) for y_ in (.70, 1.50, 2.38)]), (.006, .006, .006), .8)
        an = np.linspace(-.15, math.pi + .15, 40); arch = cat([tube((sg * .955, 1.50 + .46 * math.cos(a), .40 + .46 * math.sin(a)), (sg * .955, 1.50 + .46 * math.cos(b), .40 + .46 * math.sin(b)), .032, .032, 10) for a, b in zip(an[:-1], an[1:])]); paint("arch%d" % sg, arch, 70 + sg, .1, .5)
        paint("post%d" % sg, rbox((sg * .885, .565, 1.02), (.150, .050, .63), .016), 74 + sg, .55, .25)
        # lamp: red, clear, red behind one dark frame
        put("lamp frame%d" % sg, rbox((sg * .892, .536, 1.075), (.118, .034, .418), .012), (.012, .012, .012), .5); L = []
        for z0, z1, cl in ((1.155, 1.272, (.155, .006, .005)), (1.085, 1.150, (.34, .33, .31)), (.880, 1.080, (.120, .005, .004))): b_ = rbox((sg * .892, .520, (z0 + z1) / 2), (.098, .030, z1 - z0 - .006), .010); b_[0][:, 1] += .0016 * np.sin(b_[0][:, 0] * 520); q = sm(.05 + .5 * fine(b_[0], 12, 79)) * .45; put("lens%d %d" % (sg, z0 * 100), b_, mix(np.tile(np.array(cl), (len(b_[0]), 1)), MUD, q), .16 + .5 * q, "trucklens")
        # cable that holds the tailgate, hook in the bed, mud flap
        a, b = np.array([sg * .715, .13, .880]), np.array([sg * .800, .580, 1.235]); put("cable%d" % sg, cat([tube(a, b, .0045, .0045, 8), rbox(a - [0, 0, .004], (.022, .040, .012), .004, 3), rbox(b, (.020, .028, .040), .005, 3)]), (.030, .029, .028), .45)
        ho = np.linspace(0, math.pi, 9); put("hook%d" % sg, cat([tube((sg * (.792 - .026 * math.sin(a_)), 2.26 + .032 * math.cos(a_), 1.16), (sg * (.792 - .026 * math.sin(b_)), 2.26 + .032 * math.cos(b_), 1.16), .005, .005, 8) for a_, b_ in zip(ho[:-1], ho[1:])]), (.20, .19, .18), .4)
        fl_ = grid(20, 24, lambda u, v: (sg * .80 - .15 + .30 * u, .90 + .012 * np.sin(5 * u) + 0 * v, .20 + .36 * v)); put("flap%d" % sg, fl_, mix(np.tile(np.array([.014, .014, .015]), (len(fl_[0]), 1)), MUD, sm(.6 + .5 * fine(fl_[0], 9, 81))), .7)
    # ---- front wall of the bed, cab with rear window, roof, third brake light
    fw = grid(180, 60, lambda u, v: (-.80 + 1.6 * u, 2.525 - .010 * sm((np.abs(((u * 1.6) / .32) % 1 - .5) - .22) / .08) - .028 * sm((v - .90) / .05), .862 + .473 * v)); p = fw[0]; liner("front wall", fw, 90, wet=.08, mud=sm((.98 - p[:, 2]) / .14 + .5 * fine(p, 9, 91)) * .6); paint("front rail", rbox((0, 2.57, 1.325), (1.76, .11, .036), .013), 92, .5, .1, None)
    def cab(u, v): hw = np.interp(v, [0, .42, .93, 1], [.875, .865, .735, .665]); z = np.interp(v, [0, .42, .93, 1], [.80, 1.36, 1.775, 1.815]); y = np.interp(v, [0, .42, .93, 1], [2.68, 2.68, 2.80, 2.90]); a = (u - .5) * 2; rr = np.abs(a) ** 9; return hw * a, y + .10 * rr, z
    cb = grid(90, 60, cab); p = cb[0]; c, g = worn(p, 95, .0, .16, None); put("cab", cb, c, g * .85)
    paint("cab side", cat([rbox((sg * .865, 3.55, 1.05), (.05, 1.70, .72), .022) for sg in (-1, 1)] + [rbox((0, 3.55, 1.835), (1.36, 1.30, .050), .024)] + [tube((sg * .855, 4.35, 1.38), (sg * .685, 3.95, 1.82), .035, .035, 10) for sg in (-1, 1)] + [tube((sg * .83, 2.76, 1.38), (sg * .70, 2.88, 1.80), .045, .045, 10) for sg in (-1, 1)] + [rbox((0, 5.0, 1.00), (1.80, 1.35, .30), .06)]), 97, .0, .2)
    def win(w0, w1, z0, z1, off): return lambda u, v: ((np.interp(v, [0, 1], [w0, w1])) * (u - .5) * 2, np.interp(z0 + (z1 - z0) * v, [1.36, 1.775], [2.68, 2.80]) - off, z0 + (z1 - z0) * v)
    put("window rubber", grid(40, 20, win(.700, .625, 1.395, 1.735, .004)), (.008, .008, .008), .7); gl = grid(120, 40, win(.672, .600, 1.415, 1.715, .008)); p = gl[0]; k = sm(.05 + .6 * fine(p, 5, 98)) * .25; put("window", gl, mix(np.tile(np.array([.010, .012, .012]), (len(p), 1)), DRY, k), .06 + .3 * k, "truckglass"); put("window bars", cat([tube((sg * .19, 2.683, 1.415), (sg * .183, 2.765, 1.715), .007, .007, 6) for sg in (-1, 1)]), (.01, .01, .01), .6); put("third lamp", rbox((0, 2.800, 1.795), (.26, .030, .030), .010), (.10, .005, .004), .2, "trucklens")
    # ---- open tailgate: inner side with a pressed panel and a screwed cover, chipped edge
    def tg(u, v): x, y = -.745 + 1.49 * u, .004 + .540 * v; e = np.minimum(np.minimum(x + .745, .745 - x), np.minimum(y - .004, .544 - y)); q = np.maximum(np.abs(x) - .52, np.abs(y - .285) - .150); return x, y, .8585 - .010 * (1 - sm(e / .012)) - .009 * sm(-q / .014 + .5) + .006 * sm((.010 - np.abs(np.abs(x) - .62)) / .008) * (np.abs(y - .28) < .19)
    t_ = grid(360, 140, tg); p = t_[0]; liner("tailgate inside", t_, 101, wet=sm(.05 + .8 * nz(p, 5, 106)) * .8, mud=sm(.06 + .62 * fine(p, 6, 102)) * .65)
    tg = rbox((0, .274, .8215), (1.496, .546, .049), .018); c, g = worn(tg[0], 107, 1.05, .55, None); put("tailgate", tg, c * .70, g); put("cover screws", cat([tube((x_, y_, .849), (x_, y_, .8535), .007, .006, 10) for x_ in (-.49, -.16, .16, .49) for y_ in (.160, .410)]), (.13, .125, .12), .45); put("tailgate gap", rbox((0, .550, .845), (1.50, .016, .020), .004), (.006, .006, .006), .9)
    # ---- bumper, plate, hitch and what hangs below
    bp = rbox((0, .490, .560), (1.84, .150, .165), .030); p = bp[0]; d = sm(.42 + .7 * fine(p, 7, 111) + (.55 - p[:, 2]) * 3); rust = sm((fine(p, 24, 112) - .8) / .3); c = mix(np.tile(np.array([.030, .030, .031]), (len(p), 1)), np.array([.060, .036, .022]), rust * .5); put("bumper", bp, mix(c, MUD, d * .9), np.clip(.42 + .4 * d, .1, .9)); put("bumper pads", cat([rbox((sg * .55, .485, .646), (.56, .120, .010), .004) for sg in (-1, 1)] + [rbox((0, .413, .560), (.40, .012, .150), .004)]), (.014, .014, .014), .75)
    pl = grid(60, 30, lambda u, v: (-.152 + .304 * u, .404 + 0 * u, .485 + .152 * v)); p = pl[0]; u, v = (p[:, 0] + .152) / .304, (p[:, 2] - .485) / .152; c = np.tile(np.array([.36, .37, .38]), (len(p), 1)); c = mix(c, np.array([.10, .13, .20]), sm((np.sin(u * 41) * np.sin(u * 17 + 1) + .1) / .3) * ((v > .28) & (v < .70)) * .8); c = mix(c, MUD, sm(.35 + .7 * fine(p, 14, 115)) * .8); put("plate", pl, c, .5)
    put("under", cat([rbox((0, .60, .42), (1.30, .10, .07), .02), rbox((0, .47, .405), (.075, .30, .075), .01), tube((-.70, 1.50, .38), (.70, 1.50, .38), .055, .055, 14), rbox((.0, 1.50, .38), (.30, .34, .30), .12), rbox((-.50, 1.60, .47), (.07, 1.9, .04), .01), rbox((.50, 1.60, .47), (.07, 1.9, .04), .01), rbox((-.42, 2.4, .60), (.09, 4.0, .16), .02), rbox((.42, 2.4, .60), (.09, 4.0, .16), .02), tube((0, .98, .56), (0, .98, .74), .34, .34, 40)]), (.022, .020, .018), .8); put("exhaust", tube((.60, 1.30, .43), (.63, .58, .41), .030, .030, 18), (.075, .055, .042), .55)
    def tyre(x, y):
        n, m_ = 120, 26; a = np.linspace(0, 2 * math.pi, n, endpoint=False); s_ = np.linspace(-1, 1, m_); R = .385 - .055 * np.abs(s_) ** 5; W = .125 * np.sign(s_) * np.abs(s_) ** .75; A_, S_ = np.meshgrid(a, np.arange(m_)); R_ = R[S_] - .012 * ((np.sin(A_ * 34 + 2.5 * np.sign(s_[S_]) * np.abs(s_[S_])) > .25) & (np.abs(s_[S_]) < .86)) - .010 * (np.abs(np.abs(s_[S_]) - .35) < .07); V = np.stack([x + W[S_], y + R_ * np.cos(A_), .385 + R_ * np.sin(A_)], -1).reshape(-1, 3); F = np.array([[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(m_ - 1) for j in range(n)]); return V, F
    ty = cat([tyre(x, y) for x in (-.80, .80) for y in (1.50, 4.75)]); put("tyres", ty, mix(np.tile(np.array([.016, .016, .016]), (len(ty[0]), 1)), MUD, sm(.55 + .5 * fine(ty[0], 13, 121))), .75); put("rims", cat([tube((x - .10, y, .385), (x + .10, y, .385), .27, .27, 30) for x in (-.80, .80) for y in (1.50, 4.75)]), (.05, .045, .04), .6)
    # ---- things in the bed: old dog blanket, plastic box, strap, wet leaves, needles, crumbs of mud
    def bl(u, v):
        x, y = -.66 + .82 * u + .05 * np.sin(6 * v + 1), 1.62 + .80 * v + .04 * np.sin(7 * u); P = np.stack([x, y, 0 * x], -1); f_ = np.abs(nz(P * [1, .8, 1], 8.5, 131)) * .028 + np.abs(nz(P, 17, 133)) * .010; ed = np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v)); return x, y, .876 + .010 + (f_ + .012) * sm(ed / .10)
    b_ = grid(150, 150, bl); p = b_[0]; g_ = np.stack(np.meshgrid(np.linspace(0, 1, 150), np.linspace(0, 1, 150)), -1).reshape(-1, 2); st = lambda a, w: (np.abs((a % .25) / .25 - .5) < w); c = np.tile(np.array([.070, .080, .095]), (len(p), 1)); c = mix(c, np.array([.022, .028, .045]), .75 * st(g_[:, 0] * 1.03, .17)); c = mix(c, np.array([.022, .028, .045]), .55 * st(g_[:, 1], .17)); c = mix(c, np.array([.20, .19, .17]), .5 * (st(g_[:, 0] * 1.03 + .125, .03) | st(g_[:, 1] + .125, .03))); c = mix(c, MUD * .7, sm(.25 + .7 * fine(p, 6, 135)) * .75) * .72; put("blanket", b_, c, .95)
    bx = rbox((.46, 2.29, 1.005), (.52, .36, .26), .035); c = mix(np.tile(np.array([.040, .048, .050]), (len(bx[0]), 1)), DRY, sm(.0 + .6 * fine(bx[0], 8, 141)) * .5); put("box", bx, c, .55); put("box lid", rbox((.46, 2.29, 1.148), (.56, .40, .035), .014), (.020, .021, .022), .5)
    q = np.linspace(0, 6 * math.pi, 90); co = np.stack([.42 + (.115 + .010 * np.sin(q * 1.7)) * np.cos(q), 1.93 + (.095 + .012 * np.cos(q * 1.3)) * np.sin(q), .886 + .006 * q / math.pi], -1); put("strap", cat([tube(co[i], co[i + 1], .0075, .0075, 6) for i in range(89)]), (.10, .055, .018), .85)
    n = 260; xy = np.stack([r.uniform(-.76, .76, n), np.where(r.random(n) < .30, r.uniform(.03, .54, n), .56 + 1.93 * r.random(n) ** .8)], -1); LV, LF, LC, o = [], [], [], 0
    for i in range(n):
        s_ = .007 + .020 * r.random() ** 2.0; a = r.uniform(0, 6.28); k = 11; an = np.linspace(0, 2 * math.pi, k, endpoint=False); ra = s_ * (1 + .33 * np.cos(5 * an) * (r.random() < .6)) * np.array([1.0, .75][int(r.random() < .5)]); lx, ly = ra * np.cos(an) * 1.25, ra * np.sin(an); z = (.862 + .013 * rib(xy[i:i + 1, 0])[0] if xy[i, 1] > .55 else .8595) + .003; P = np.stack([xy[i, 0] + lx * math.cos(a) - ly * math.sin(a), xy[i, 1] + lx * math.sin(a) + ly * math.cos(a), z + .006 * r.random(k) * (np.arange(k) % 2) + r.uniform(0, .004)], -1); LV += [P, [[xy[i, 0], xy[i, 1], z + .002]]]; LF += [[o + j, o + (j + 1) % k, o + k] for j in range(k)]; LC.append(np.tile(np.array([(.115, .062, .020), (.075, .040, .018), (.150, .105, .030), (.045, .050, .018)][r.integers(4)]) * r.uniform(.7, 1.2), (k + 1, 1))); o += k + 1
    put("leaves", (np.concatenate(LV), np.array(LF)), np.concatenate(LC), .28)
    n = 900; a = r.uniform(0, 6.28, n); c0 = np.stack([r.uniform(-.77, .77, n), .02 + 2.48 * r.random(n)], -1); L = r.uniform(.008, .020, n); dv = np.stack([np.cos(a), np.sin(a)], -1); z = np.where(c0[:, 1] > .55, .878, .861) + .001; w_ = .0009; pv = np.stack([-dv[:, 1], dv[:, 0]], -1); NV = np.stack([np.c_[c0 - dv * L[:, None] - pv * w_, z], np.c_[c0 - dv * L[:, None] + pv * w_, z], np.c_[c0 + dv * L[:, None], z + .002]], 1).reshape(-1, 3); put("needles", (NV, np.arange(3 * n).reshape(-1, 3)), (.055, .034, .016), .6)
    n = 260; c0 = np.stack([r.uniform(-.77, .77, n), .02 + 2.3 * r.random(n) ** 1.3], -1); put("crumbs", cat([rbox((c0[i, 0], c0[i, 1], (.876 if c0[i, 1] > .55 else .860)), np.array([1, r.uniform(.6, 1), .5]) * .003 + r.random() ** 3 * np.array([.020, .016, .010]), .003, 1) for i in range(90)]), MUD * 1.1, .7)
    return obs
