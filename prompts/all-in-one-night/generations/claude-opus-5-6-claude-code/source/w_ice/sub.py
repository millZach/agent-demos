"""the hero: a small riveted brass research submarine with a fir wreath round its big porthole. Bow +x, up +z, the viewer looks at its -y side"""
from mats import *
from ice import zb
def sx(t): return -.265 + .33 * (1 - np.exp(-(t + 1.5) / 5.2))                # way of the boat, closed form so the bubbles can use it too
SY = -.40; SCALE = 1.20
def sz(t): return -.125 + .040 * (1 - np.exp(-(t + 1.5) / 5.0)) + .0035 * np.sin(.9 * t + .4)
YAW, PH = -.30, dict(x=.028, r=.0225)
_p = np.array([(-.108, .006), (-.100, .0125), (-.085, .0225), (-.065, .0335), (-.040, .0440), (-.012, .0505), (.020, .0525), (.050, .0510), (.075, .0455), (.092, .0375), (.098, .0325)])
def hr(x):
    P = _p; t = np.array(x, float); h = np.diff(P[:, 0]); m = np.gradient(P[:, 1], P[:, 0]); i = np.clip(np.searchsorted(P[:, 0], t) - 1, 0, len(h) - 1); u = (t - P[i, 0]) / h[i]
    return (2*u**3 - 3*u**2 + 1) * P[i, 1] + (u**3 - 2*u**2 + u) * h[i] * m[i] + (-2*u**3 + 3*u**2) * P[i + 1, 1] + (u**3 - u**2) * h[i] * m[i + 1]
def rivets(b, P, Nn, r=.00095, mat=0):
    V, F = sph(1, 8, 6); 
    for p, n in zip(P, Nn): b.add(((V * (r, r, r * .75)) @ frame(n).T + p, F), mat)
def bolts(b, c, R_, n, ax, r=.0014, h=.0011, mat=0):
    """ring of hexagon bolts round an axis (y)"""
    for a in np.linspace(0, 2 * np.pi, n, endpoint=False):
        V, F = rev([(0, .0001), (0, r), (h * .8, r), (h, r * .8), (h, .0001)], 6, "z"); M = frame(ax, a); b.add((V @ M.T + np.array(c) + R_ * np.array([np.cos(a), 0, np.sin(a)]), F), mat)
def build_sub(c):
    root = bpy.data.objects.new("SUB", None); root.empty_display_size = .05; c.objects.link(root); br = G_["brass"]; q = np.random.default_rng(12); b = B(); mats = [br, plain("dark iron", (.055, .062, .060), .55, metal=.6, dirt=.5), plain("copper pipe", (.62, .24, .11), .32, metal=1.0, dirt=.5), plain("red paint", (.36, .030, .022), .45, dirt=.45), plain("cream paint", (.66, .60, .46), .45, dirt=.4)]
    # hull plates with a real hole for the porthole
    xs = np.linspace(-.108, .098, 230); V, F = rev(np.stack([xs, hr(xs)], -1), 200); a = np.arctan2(V[:, 2], V[:, 1]); nn = norm_of(V, F); plate = fbm(np.stack([np.floor((V[:, 0] + .2) / .0335), np.floor(a / .785), 0 * a], -1) * 3.7 + .31, 1); V = V + nn * (plate * .0011 + fbm(V * 55, 2) * .0008 - .0011 * np.maximum(fbm(V * 24 + 5, 2) - .25, 0))[:, None]
    m = V[F].mean(1); hole = (m[:, 1] < 0) & (np.hypot(m[:, 0] - PH["x"], m[:, 2]) < PH["r"] + .0006); lowp = (m[:, 2] < -.0215 - 0 * m[:, 0]); b.add((V, F[~hole]), np.repeat(np.where(lowp, 3, 0)[~hole], 1).astype(int) if False else 0)
    for x0 in (-.082, -.0555, -.022, .0605 + .012, .0905): 
        w = .0034; t = np.linspace(-w, w, 9); hh = .0013 * (1 - (t / w) ** 6); b.add(rev(np.stack([x0 + t, hr(x0 + t) + hh], -1), 150))
        for dx in (-.0019, .0019): k = int(2 * np.pi * hr(x0) / .0046); A = np.linspace(0, 2 * np.pi, k, endpoint=False) + (dx > 0) * np.pi / k; r = hr(x0 + dx) + .0012; n = np.stack([0 * A, np.cos(A), np.sin(A)], -1); rivets(b, n * r + (x0 + dx, 0, 0), n)
    for A in (.62, 2.52, 3.75, 5.67, 1.571, 4.712):
        x = np.linspace(-.096, .090, 90); w = np.linspace(-.0030, .0030, 7); Xg, Wg = np.meshgrid(x, w, indexing="ij"); r = hr(Xg) + .0011 * (1 - (Wg / .0030) ** 6); an = A + Wg / hr(Xg); V = np.stack([Xg, r * np.cos(an), r * np.sin(an)], -1).reshape(-1, 3); b.add((V, grid(90, 7)))
        xr = np.arange(-.092, .088, .0050); 
        for s in (-.0015, .0015): r = hr(xr) + .0011; an = A + s / hr(xr); n = np.stack([0 * an, np.cos(an), np.sin(an)], -1); rivets(b, n * r[:, None] + np.stack([xr, 0 * xr, 0 * xr], -1), n, .0008)
    # bow window
    b.add(rev([(.094, .0335), (.096, .0375), (.101, .0375), (.103, .0350), (.103, .0290), (.099, .0275)], 90)); A = np.linspace(0, 2 * np.pi, 16, endpoint=False)
    for a_ in A: V, F = rev([(0, .0001), (0, .0016), (.0014, .0016), (.0018, .0012), (.0018, .0001)], 6, "x"); b.add((V + (.1028, .0325 * np.cos(a_), .0325 * np.sin(a_)), F))
    # big porthole: flange, inner room
    X0 = PH["x"]; pr = [(-.036, .0305), (-.0545, .0305), (-.0575, .0292), (-.0585, .0275), (-.0585, .0245), (-.0570, .0228), (-.0530, .0218), (-.0505, .0215), (-.0480, .0222)]; V, F = rev(pr, 96, "y"); b.add((V + (X0, 0, 0), F[:, ::-1])); bolts(b, (X0, -.0584, 0), .0262, 16, (0, -1, 0))
    # tower, hatch, wheel, rails, periscope, aerial
    tw = np.array([-.018, 0, 0]); V, F = rev([(.040, .0205), (.050, .0190), (.054, .0182), (.072, .0180), (.0735, .0200), (.0755, .0200), (.0765, .0180), (.0800, .0150), (.0830, .0090), (.0838, .0001)], 72, "z"); b.add((V * (1.18, .86, 1) + tw, F))
    for zc in (.0565, .0700): A = np.linspace(0, 2 * np.pi, 34, endpoint=False); n = np.stack([np.cos(A), np.sin(A), 0 * A], -1); rivets(b, n * (.0183 * 1.18, .0183 * .86, 0) + tw + (0, 0, zc), n, .0008)
    V, F = tor(.0078, .0008, 30, 7, "z"); b.add((V + tw + (0, 0, .0885), F), 3); b.add((tub(np.array([[0, 0, .082], [0, 0, .0888]]), .0011, 8)[0] + tw, tub(np.array([[0, 0, .082], [0, 0, .0888]]), .0011, 8)[1]))
    for a_ in (0, 1.05, 2.09): d = np.array([np.cos(a_), np.sin(a_), 0]) * .0078; b.add(tub(np.array([tw + (0, 0, .0885) - d, tw + (0, 0, .0885) + d]), .0006, 6), 3)
    for px, h, r in ((-.031, .118, .0017), (-.0345, .108, .0011)): P = np.array([[px, .006, .070], [px, .006, h - .003], [px, .006, h], [px + .002, .0055, h + .0015], [px + .0062, .005, h + .0015]]); b.add(tub(P if r > .0015 else P[:3], r, 9), 0 if r > .0015 else 1)
    b.add((sph(.0022, 10, 8)[0] + (-.0345, .006, .1085), sph(1, 10, 8)[1]), 3)
    for sy in (-1, 1):                                            # hand rails on posts, ballast tanks, straps
        x = np.linspace(-.072, .070, 40); P = np.stack([x, sy * .0215 + 0 * x, np.sqrt(np.maximum(hr(x) ** 2 - .0215 ** 2, 1e-6)) + .0085], -1); b.add(tub(P, .0008, 7), 2)
        for i in range(2, 40, 6): b.add(tub(np.array([P[i], P[i] * (1, .93, 1) - (0, 0, .0095)]), .0007, 6), 2)
        s = np.array([-1, -.98, -.9, -.8, -.6, 0, .6, .8, .9, .98, 1]); r = .0118 * np.array([.05, .35, .72, .9, 1, 1, 1, .9, .72, .35, .05]); V, F = rev(np.stack([s * .062, r], -1), 40); b.add((V + (.000, sy * .026, -.0475), F), 3)
        for x0 in (-.036, .036): 
            V, F = rev([(x0 - .0024, .0118), (x0 - .002, .0128), (x0 + .002, .0128), (x0 + .0024, .0118)], 40); b.add((V + (0, sy * .026, -.0475), F)); b.add(tub(np.array([[x0, sy * .026, -.040], [x0, sy * .020, -.036]]), .003, 8), 1)
            A = np.linspace(0, 2 * np.pi, 18, endpoint=False); n = np.stack([0 * A, np.cos(A), np.sin(A)], -1); rivets(b, n * .0127 + (x0, sy * .026, -.0475), n, .0007)
        P = np.array([[-.060, sy * .030, -.030], [-.064, sy * .036, -.018], [-.058, sy * .041, -.004], [-.045, sy * .0425, .002]]); b.add(tub(np.stack([np.interp(np.linspace(0, 3, 20), range(4), P[:, i]) for i in range(3)], -1), .0013, 8), 2)
    # stern: nozzle, struts, rudder post
    V, F = rev([(-.124, .0292), (-.126, .0305), (-.122, .0322), (-.110, .0318), (-.106, .0300), (-.108, .0290), (-.116, .0282), (-.124, .0292)], 72); b.add((V, F))
    for a_ in np.linspace(.785, 7.068, 4, endpoint=False): d = np.array([0, np.cos(a_), np.sin(a_)]); b.add(tub(np.array([d * .014 + (-.098, 0, 0), d * .030 + (-.114, 0, 0)]), .0016, 7), 1)
    # arm under the bow holding a tin star
    P = np.array([[.070, -.024, -.040], [.086, -.030, -.046], [.104, -.034, -.034], [.118, -.032, -.040]]); 
    for i in range(3): b.add(tub(P[i:i + 2], [.0024, .0021], 9), 1); b.add((sph(.0033, 14, 10)[0] + P[i], sph(1, 14, 10)[1]))
    for s in (-1, 1): b.add(tub(np.array([P[3], P[3] + (.004, s * .0035, -.001), P[3] + (.009, s * .0012, -.002)]), [.0013, .0011, .0006], 6), 1)
    # parcels in a net on the after deck
    for i, (x, y, h_, m_, a_) in enumerate((((-.056), .004, (.0085, .0075, .0062), 3, .2), (-.0705, -.003, (.0065, .0060, .0050), 4, -.3), (-.0575, -.002, (.0056, .0052, .0040), 4, .7))):
        z = hr(x) + h_[2] + (.0125 if i == 2 else .0005); V, F = rbox(h_, .0012, 6); M = euler(0, -.28 if i < 2 else .1, a_); b.add((V @ M.T + (x, y, z), F), m_)
        for ax in (0, 1): hh = np.array(h_) * 1.03; hh[ax] = .0010; V, F = rbox(hh, .0004, 4); b.add((V @ M.T + (x, y, z), F), 0 if m_ == 3 else 3)
    for i in range(9):
        x = -.082 + i * .0042; y = np.linspace(-.022, .022, 22); z = np.sqrt(np.maximum(hr(x) ** 2 - y ** 2, 0)) + .0145 * np.exp(-(y / .010) ** 4) * np.exp(-((x + .063) / .014) ** 4) + .0008; b.add(tub(np.stack([x + .0008 * np.sin(y * 700), y, z], -1), .00045, 5), 4)
    for j in range(7): y = -.012 + j * .004; x = np.linspace(-.084, -.044, 22); z = np.sqrt(hr(x) ** 2 - y ** 2) + .0145 * np.exp(-(y / .010) ** 4) * np.exp(-((x + .063) / .014) ** 4) + .0008; b.add(tub(np.stack([x, y + 0 * x, z], -1), .00045, 5), 4)
    # yoke of the headlamp, cable
    A = np.linspace(-.2, np.pi + .2, 22); HL = np.array([.066, 0, .0660]); b.add(tub(HL + np.stack([0 * A, .0168 * np.cos(A), -.0168 * np.sin(A)], -1), .0017, 8), 1); b.add(tub(np.array([HL - (0, 0, .0255), HL - (0, 0, .0165)]), [.0045, .0028], 12)); P = np.array([[.052, .004, .0545], [.044, .006, .058], [.030, .007, .0535], [.006, .004, .060]]); b.add(tub(np.stack([np.interp(np.linspace(0, 3, 26), range(4), P[:, i]) for i in range(3)], -1), .0010, 7), 1)
    o = b.build("submarine", c, mats); o.parent = root
    # rooms: warm inside of the big porthole
    b = B("rnd", "h"); V, F = rev([(-.0525, .0214), (-.030, .0222), (-.022, .0225)], 48, "y"); b.add((V + (X0, 0, 0), F), 0); V, F = rbox((.024, .0015, .024), .0005, 4); b.add((V + (X0, -.0205, 0), F), 0)
    for i in range(7): b.add((rbox((.0010, .0007, .022), .0003, 3)[0] + (X0 - .021 + i * .007, -.0222, 0), rbox((1, 1, 1), .1, 3)[1]), 1)
    for x, z, r in ((-.0105, .0088, .0042), (-.0015, .0112, .0032), (-.0165, .0005, .0028)): V, F = rev([(-.0232, r), (-.0246, r), (-.0246, r * .84)], 24, "y"); b.add((V + (X0 + x, 0, z), F), 2); V, F = rev([(-.0240, r * .86), (-.0240, .0001)], 24, "y"); b.add((V + (X0 + x, 0, z), F), 3); b.add(tub(np.array([[X0 + x, -.0247, z], [X0 + x + r * .5, -.0247, z + r * .45]]), .0003, 4), 1)
    b.add((rbox((.020, .006, .0008), .0004, 4)[0] + (X0, -.029, -.0125), rbox((1, 1, 1), .1, 4)[1]), 1); V, F = rev([(0, .0021), (.0045, .0022), (.0045, .0018), (.001, .0017), (.001, .0001)], 14, "z"); b.add((V + (X0 - .0105, -.0325, -.0117), F), 5); V, F = tor(.0014, .0004, 12, 6, "y"); b.add((V + (X0 - .0130, -.0325, -.0095), F), 5)
    r = [(-.018, .0100), (-.011, .0098), (-.006, .0085), (-.0025, .0050), (-.0005, .0034), (0, .0032)]; V, F = rev(r, 26, "z"); b.add((V * (1.1, .55, 1) + (X0 + .0065, -.0335, .0005), F), 4, rnd=.3); b.add((sph((.0050, .0050, .0056), 22, 16)[0] + (X0 + .0065, -.0335, .0048), sph(1, 22, 16)[1]), 6); V, F = rev([(-.0010, .0054), (.0010, .0056), (.0014, .0053), (.0038, .0043), (.0060, .0018), (.0064, .0001)], 24, "z"); b.add((V + (X0 + .0065, -.0335, .0058), F), 5); b.add((sph(.0018, 12, 8)[0] + (X0 + .0065, -.0335, .0128), sph(1, 12, 8)[1]), 7)
    dry = True; cabin = b.build("cabin", c, [plain("cabin wall", (.42, .25, .12), .5, dry=dry), plain("cabin wood", (.17, .08, .035), .4, dry=dry), plain("cabin brass", (.75, .48, .16), .3, metal=1, dry=dry), plain("dial", (.85, .80, .62), .4, dry=dry, em=(1, .8, .45), est=.25), plain("jersey", (.055, .085, .13), .9, dry=dry), plain("red wool", (.50, .025, .02), .9, dry=dry), plain("hair", (.13, .07, .035), .8, dry=dry), plain("pompom", (.8, .76, .68), .95, dry=dry)]); cabin.parent = root
    b = B(); V, F = rev([(-.0540, .0222), (-.0556, .0160), (-.0564, .0080), (-.0566, .0001)], 48, "y"); b.add((V + (X0, 0, 0), F)); V, F = rev([(.101, .0295), (.112, .0262), (.121, .0185), (.1262, .0090), (.1275, .0001)], 48); b.add((V, F)); o = b.build("window glass", c, clear_glass()); o.parent = root
    L = lamp("cabin light", c, (X0 - .004, -.0405, .0165), .030, WARM, .003); L.parent = root; L = lamp("bow light", c, (.095, 0, .006), .020, WARM, .004); L.parent = root
    b = B(); b.add(rev([(.090, .0300), (.088, .0290), (.086, .0001)], 40)); V, F = rbox((.0015, .010, .0095), .001, 4); b.add((V + (.0935, .004, -.009), F), 1); 
    for i in range(4): b.add((sph(.0012, 8, 6)[0] + (.0955, -.004 + i * .005, -.003), sph(1, 8, 6)[1]), 2)
    o = b.build("bow room", c, [plain("bow wall", (.40, .24, .12), .6, dry=dry), plain("bow seat", (.20, .05, .03), .6, dry=dry), emit("tiny lamps", (1, .45, .12), 6, True)[0]]); o.parent = root
    # two small ports, tower port
    b = B()
    for x, y, z, r in ((-.0325, -1, .004, .0082), (-.0600, -1, .003, .0070)): 
        R0 = float(hr(x)); V, F = rev([(-R0 + .004, r * 1.45), (-R0 - .0030, r * 1.42), (-R0 - .0038, r * 1.25), (-R0 - .0036, r * 1.02), (-R0 - .0016, r * .97)], 40, "y"); b.add((V + (x, 0, z), F), 0); V, F = rev([(-R0 - .0018, r), (-R0 - .0030, r * .5), (-R0 - .0033, .0001)], 32, "y"); b.add((V + (x, 0, z), F), 1); bolts(b, (x, -R0 - .0036, z), r * 1.21, 8, (0, -1, 0), .0008, .0007)
    V, F = rev([(-.0145, .0058), (-.0182, .0057), (-.0186, .0050), (-.0170, .0043)], 28, "y"); b.add((V + tw + (0, 0, .0635), F), 0); V, F = rev([(-.0168, .0044), (-.0176, .0001)], 24, "y"); b.add((V + tw + (0, 0, .0635), F), 1)
    n = N("lit port"); f = n("Fresnel", None, IOR=1.5); P = n("TexCoord").outputs["Object"]; e = noise(n, P, 120, 3); port = off(n.out(n("MixShader", None, Fac=f, i1=n("Emission", None, Color=n.ramp(e, [(.35, (.55, .15, .025)), (.6, (1.0, .50, .16))]), Strength=1.5), i2=n("BsdfGlossy", None, Color=(1, 1, 1), Roughness=.05)))); o = b.build("small ports", c, [br, port]); o.parent = root
    # ship's lamp over the porthole
    b = B(); P = np.array([[X0, -.041, .034], [X0, -.052, .046], [X0, -.066, .0505], [X0, -.0745, .0475]]); u = np.linspace(0, 3, 22); b.add(tub(np.stack([np.interp(u, range(4), P[:, i]) for i in range(3)], -1), .0011, 8), 0); Ml = euler(-.55, 0, 0); O_ = np.array([X0, -.0750, .0470])
    b.add((rev([(.0010, .0001), (.0012, .0030), (-.0006, .0038), (-.0030, .0066), (-.0052, .0088), (-.0056, .0086), (-.0032, .0058), (-.0010, .0030)], 30, "z")[0] @ Ml.T + O_, rev([(0, 1)] * 8, 30, "z")[1]), 0); b.add((sph(.0024, 14, 10)[0] @ Ml.T + O_ + Ml @ np.array([0, 0, -.0030]), sph(1, 14, 10)[1]), 1)
    o = b.build("porthole lamp", c, [br, emit("porthole lamp bulb", (1.0, .60, .24), 22, True)[0]]); o.parent = root; L = lamp("wreath light", c, tuple(O_ + Ml @ np.array([0, 0, -.0062])), 3.2, (1.0, .72, .42), .003, "SPOT"); L.parent = root; L.data.spot_size = 2.35; L.data.spot_blend = .6; L.rotation_euler = (-.38, 0, 0)
    # wreath
    b = B("rnd", "h", "ph", "amp"); W0 = np.array([X0, -.0555, 0]); Rw = .0385; n = 5200; u = q.uniform(0, 2 * np.pi, n); ra = np.stack([np.cos(u), 0 * u, np.sin(u)], -1); ta = np.stack([-np.sin(u), 0 * u, np.cos(u)], -1); ph = q.uniform(0, 2 * np.pi, n); rr = .0040 * np.sqrt(q.random(n)); out_ = ra * np.cos(ph)[:, None] + np.array([0, -1, 0]) * np.sin(ph)[:, None]; out_[:, 1] = np.minimum(out_[:, 1], .25)
    lump = 1 + .28 * np.sin(u * 13 + 1) * np.sin(u * 5); P = W0 + ra * Rw + out_ * (rr * lump)[:, None]; d = unit(ta * q.uniform(.5, 1.2, n)[:, None] + out_ * q.uniform(.5, 1.2, n)[:, None] + q.normal(size=(n, 3)) * .22) * (q.uniform(.0050, .0082, n) * lump)[:, None]; w = unit(np.cross(d, q.normal(size=(n, 3)))) * .00036
    V = np.concatenate([P - w, P + w, P + d]); b.add((V, np.stack([np.arange(n), np.arange(n) + n, np.arange(n) + 2 * n], -1)), 0, rnd=np.tile(q.random(n), 3)); V, F = tor(Rw, .0036, 60, 8); b.add((V + W0, F), 1)
    for k in range(17): a_ = q.uniform(0, 6.28); p = W0 + np.array([np.cos(a_), 0, np.sin(a_)]) * (Rw + q.normal() * .003) + (0, -.0062, 0); b.add((sph(q.uniform(.0014, .0020), 12, 9)[0] + p, sph(1, 12, 9)[1]), 2, rnd=q.random())
    for a_ in (.55, 2.2, 3.7): p = W0 + np.array([np.cos(a_), 0, np.sin(a_)]) * Rw + (0, -.0055, 0); V, F = rock(int(a_ * 10), .0036, 12, 12, 0, .25); b.add((V * (.8, .8, 1.25) + p, F), 5)
    BW = W0 + np.array([.004, -.0085, -Rw - .001]); t = np.linspace(0, 1, 26)      # bow of red ribbon
    def rib(Pc, wd, up, m_=3, sway=0.0, h=None): 
        T = unit(np.gradient(Pc, axis=0)); S_ = unit(np.cross(T, up)); w_ = np.linspace(-.5, .5, 5); V = (Pc[:, None] + S_[:, None] * (w_[None, :, None] * np.asarray(wd)[:, None, None]) + np.cross(S_, T)[:, None] * ((w_ ** 2)[None, :, None] * .0016)).reshape(-1, 3); b.add((V, grid(len(Pc), 5)), m_, rnd=.5, h=np.repeat(h, 5) if h is not None else 0, ph=q.uniform(0, 6), amp=sway)
    for s in (-1, 1):
        a_ = t * 2 * np.pi; r = .0135; P = BW + np.stack([s * r * np.sin(a_ / 2) ** .8 * 1.05, -.0035 * np.sin(a_), .0062 * np.sin(a_) * -1 + .0022 * np.sin(a_ / 2)], -1); rib(P, .0062 * (.35 + .65 * np.sin(a_ / 2)), np.array([.1 * s, .25, 1.0]) if False else np.array([0, 1.0, 0.05]) * 1.0 + np.array([.3 * s, 0, 0]))
        s2 = np.linspace(0, 1, 34); P = BW + np.stack([s * (.0025 + .0125 * s2 ** .8) - .007 * s2, -.001 - .0020 * np.sin(s2 * 6), -.033 * s2 + .0], -1); rib(P, .0052 * np.ones(34), np.array([0, 1.0, 0]) + np.array([.0, 0, .02]), 3, .0060, s2)
    V, F = rbox((.0030, .0026, .0030), .0012, 5); b.add((V + BW + (0, -.0010, 0), F), 3)
    for i, s in enumerate((-1, 1)): V, F = rev([(0, .0030), (.0008, .0031), (.0022, .0022), (.0042, .0016), (.0048, .0001)], 18, "z"); b.add((V + BW + (s * .0055, -.002, -.0085), F), 4)
    nd = soft("wreath needles", (.030, .115, .035), (.12, .30, .085), .25, .38); o = b.build("wreath", c, [nd, plain("wreath core", (.018, .035, .012), .9), plain("berries", (.55, .012, .012), .2, dirt=.15, Coat_Weight=1.0), soft("ribbon", (.42, .010, .012), (.58, .022, .020), .30, .45), br, plain("cones", (.20, .10, .05), .75)]); o.parent = root; G_["sway"].on(o)
    # moving parts
    def part(name, b, loc, mats_=mats): e = b.build(name, c, mats_); e.parent = root; e.location = loc; return e
    b = B(); b.add(rev([(-.012, .0001), (-.0105, .0024), (-.006, .0044), (.002, .0052), (.006, .0050)], 30)); u = np.linspace(0, 1, 16); w = np.linspace(-1, 1, 9)
    for k in range(4):
        U, Wd = np.meshgrid(u, w, indexing="ij"); r = .004 + .0232 * U; ch = .0088 * np.sin(np.clip(U * .92 + .10, 0, 1) * np.pi) ** .55; tw_ = np.arctan2(.030, 6.28 * r * .9) + .35; ang = Wd * ch / r * np.cos(tw_) * .9; xx = Wd * ch * np.sin(tw_)
        for th_ in (-1, 1): thk = .0007 * (1 - Wd ** 2) ** .5 * (1.3 - U); V = np.stack([xx + th_ * thk, r * np.cos(ang), r * np.sin(ang)], -1).reshape(-1, 3); b.add((V @ rot((1, 0, 0), k * np.pi / 2).T, grid(16, 9)[:, ::th_]))
    prop = part("propeller", b, (-.113, 0, 0))
    def fin(span, c0, c1, th_=.0021):
        U, A = np.meshgrid(np.linspace(0, 1, 14), np.linspace(0, 2 * np.pi, 30, endpoint=False), indexing="ij"); ch = (c0 + (c1 - c0) * U) * np.sqrt(np.clip(1 - np.maximum(U - .86, 0) ** 2 / .0205, .05, 1)); x = np.sign(np.cos(A)) * np.abs(np.cos(A)) ** .8 * ch / 2 - .10 * c0 * U; z = np.sin(A) * th_ * (1 - .4 * U) * (1.15 + np.cos(A) * .6); V = np.stack([x, -U * span, z], -1).reshape(-1, 3); return V, grid(14, 30, True)
    pl = []
    for s in (1, -1):
        b = B(); V, F = fin(.040, .034, .026); b.add((V * (1, s, 1), F)); P = np.array([[0, 0, 0], [0, -.012 * s, 0]]); b.add(tub(P, .0032, 12))
        for yy in (.008, .034): V, F = rbox((.0135, .0011, .0026), .0006, 4); b.add((V + (-.001, -yy * s, 0), F)); rivets(b, [(-.001 + i * .0045, -yy * s, .0027) for i in (-2, -1, 0, 1, 2)], [(0, 0, 1)] * 5, .0007)
        pl.append(part("diving plane " + "RL"[s > 0], b, (-.066, -.0345 * s, -.002)))
    b = B(); V, F = fin(.030, .022, .017, .0016); b.add((V @ rot((1, 0, 0), -np.pi / 2).T, F)); b.add((V @ rot((1, 0, 0), np.pi / 2).T, F), 3); rud = part("rudder", b, (-.137, 0, 0)); 
    gim = bpy.data.objects.new("headlamp gimbal", None); c.objects.link(gim); gim.parent = root; gim.location = HL; gim.rotation_mode = "XYZ"
    b = B(); b.add(rev([(-.0165, .0001), (-.0160, .0040), (-.0145, .0062), (-.0110, .0082), (-.0040, .0112), (.0020, .0128), (.0070, .0134), (.0090, .0146), (.0112, .0146), (.0118, .0132), (.0100, .0126)], 56)); b.add(rev([(.0095, .0128), (.0020, .0112), (-.0040, .0070), (-.0060, .0001)], 40), 5)
    for z in (-.006, 0, .006): y = np.sqrt(.0138 ** 2 - z ** 2); A = np.linspace(-1, 1, 14); b.add(tub(np.stack([.0118 + .0030 * (1 - A ** 4), A * y, z + 0 * A], -1), .00050, 6))
    for s in (-1, 1): b.add((rev([(0, .0030), (.0040, .0030), (.0046, .0024), (.0046, .0001)], 16, "y")[0] * (1, s, 1) + (0, s * .0122, 0), rev([(0, 1)] * 4, 16, "y")[1]))
    bolts_ = np.linspace(0, 2 * np.pi, 10, endpoint=False); rivets(b, [(.0101, .0147 * np.cos(a_), .0147 * np.sin(a_)) for a_ in bolts_], [(0, np.cos(a_), np.sin(a_)) for a_ in bolts_], .0009)
    refl, e_ref = emit("headlamp inside", (.50, 1.0, .72), 1.0, True); o = b.build("headlamp", c, mats + [refl]); o.parent = gim
    b = B(); b.add(rev([(.0092, .0126), (.0104, .0080), (.0110, .0001)], 40)); lens, e_lens = emit("headlamp glass", (.55, 1.0, .74), 1.0, True); o = b.build("headlamp glass", c, lens); o.parent = gim; o.visible_shadow = False
    f = lamp("soft light on the boat", c, (.04, -.185, .150), .36, (1.0, .86, .66), 0, "AREA"); f.data.shape = "DISK"; f.data.size = .11; f.data.spread = 1.7; f.parent = root; f.rotation_euler = Vector((.03, -.185, .150)).to_track_quat("Z", "Y").to_euler(); f.visible_camera = False; f.visible_glossy = True
    return dict(root=root, prop=prop, planes=pl, rudder=rud, gimbal=gim, lens=[e_ref, e_lens], cabin=cabin)
def animate(c, S):
    root = S["root"]; T = np.concatenate([np.arange(-2, 9, .1), np.arange(9, 56.1, .5)]); root.rotation_mode = "XYZ"; root.scale = (SCALE,) * 3
    def curve(o, path, i, vals):
        for t, v_ in zip(T, vals): 
            x = getattr(o, path); x[i] = v_; o.keyframe_insert(path, index=i, frame=float(t * FPS))
    curve(root, "location", 0, sx(T)); curve(root, "location", 1, SY + .004 * np.sin(.5 * T)); curve(root, "location", 2, sz(T))
    curve(root, "rotation_euler", 0, .035 * np.sin(1.05 * T + 1)); curve(root, "rotation_euler", 1, -.055 - .030 * np.sin(.62 * T - .5)); curve(root, "rotation_euler", 2, YAW + .045 * np.sin(.4 * T + .2))
    spin = 5.2 * T - 1.6 * np.maximum(T - 4, 0) * (T > 4) ; curve(S["prop"], "rotation_euler", 0, spin)
    dv = -.18 + .34 * ss(.4, 2.2, T) + .06 * np.sin(1.9 * T); [curve(p, "rotation_euler", 1, dv) for p in S["planes"]]; curve(S["rudder"], "rotation_euler", 2, .16 * np.sin(.8 * T + .5))
    # the headlamp swings slowly up through the hanging ice
    el = np.radians(4 + 62 * ss(-.45, 3.6, T) + 3 * np.sin(.45 * (T - 3.6)) * (T > 3.6)); aw = .62 - .30 * ss(0, 4, T)
    rx, ry, rz = .035 * np.sin(1.05 * T + 1), -.055 - .030 * np.sin(.62 * T - .5), YAW + .045 * np.sin(.4 * T + .2)
    curve(S["gimbal"], "rotation_euler", 1, -el - ry); curve(S["gimbal"], "rotation_euler", 2, aw - rz)
    half = .20; k = lamp("KEYLIGHT headlamp", c, (.0125, 0, 0), 430, (.34, 1.0, .62), .0045, "SPOT"); k.data.spot_size = 2 * half; k.data.spot_blend = .42; k.parent = S["gimbal"]; k.rotation_euler = (0, -np.pi / 2, 0)
    on = [(-1, 0.0), (T_ON[0], 0.0), (T_ON[0] + .06, .30), (T_ON[0] + .11, .16), (T_ON[0] + .30, 1.0), (1.5, 1.0), (3.6, .62), (9.0, .30), (56, .30)]; P0 = k.data.energy; key(k.data, "energy", [(t, v_ * P0) for t, v_ in on]); [key(e.inputs["Strength"], "default_value", [(t, v_ * s_ + .004) for t, v_ in on[:5] + [(56, 1.0)]]) for e, s_ in zip(S["lens"], (3.0, 26.0))]
    # the beam seen in the water: one cone of thin haze, always ends inside the globe
    V, F = rev([(0, .0118)] + [(np.cos(a_) , np.sin(a_)) for a_ in np.linspace(half * 1.04, 0.0005, 8)], 64); cone = B().add((V, F)); n = N("beam haze"); o_ = n("OutputMaterial"); n.put(o_, "Volume", n("VolumeScatter", None, Color=(.80, 1, .92), Density=.17, Anisotropy=.35)); dn = o_.inputs['Volume'].links[0].from_node.inputs['Density']; key(dn, 'default_value', [(t, .17 * v_) for t, v_ in on]); cone = cone.build("beam", c, n.m); cone.parent = S["gimbal"]; cone.location = (.0128, 0, 0); cone.visible_shadow = False
    A = np.linspace(0, 2 * np.pi, 16, endpoint=False); ed = np.concatenate([[[1, 0, 0]], np.stack([np.full(16, np.cos(half)), np.sin(half) * np.cos(A), np.sin(half) * np.sin(A)], -1)]); s = np.linspace(.02, 1.4, 180); Ls = []
    for i, t in enumerate(T):
        Ma = rot((0, 0, 1), aw[i]) @ rot((0, 1, 0), -el[i]); Mr = rot((0, 0, 1), rz[i]) @ rot((0, 1, 0), ry[i]) @ rot((1, 0, 0), rx[i]); p0 = np.array([sx(t), SY, sz(t)]) + Mr @ np.array([.066, 0, .066]) * SCALE; P = p0 + (ed @ Ma.T)[:, None] * s[None, :, None]; bad = (np.linalg.norm(P, axis=-1) > .772) | (P[..., 2] > zb(P[..., 0], P[..., 1], False) + .045); Ls.append(np.where(bad.any(1), s[bad.argmax(1)], 1.4).min())
    Ls = np.array(Ls); w = np.hanning(9); w /= w.sum(); Ls = np.minimum(np.convolve(np.pad(Ls, 4, mode="edge"), w, "valid"), Ls); print("length of the beam", Ls[::10].round(2))
    for i in range(3): curve(cone, "scale", i, Ls / SCALE)
    return k
