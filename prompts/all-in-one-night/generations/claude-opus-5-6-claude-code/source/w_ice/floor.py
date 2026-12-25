"""sea floor: sand against the glass, rocks, kelp, sunken sledge, small animals"""
from mats import *
from ice import disk, RG
def zf(x, y, fine=True):
    r = -.500 + .195 * y / .7 + .045 * fb2(x, y, 1.9, 3, 51) + .075 * np.exp(-((x + .50) ** 2 + (y - .05) ** 2) / .045) + .060 * np.exp(-((x - .55) ** 2 + (y - .22) ** 2) / .05) - .035 * np.exp(-((x - .10) ** 2 + (y + .25) ** 2) / .06)
    if fine: r = r + .0032 * np.sin((y * 1.0 + x * .35 + .02 * fb2(x, y, 6, 2, 53)) * 210) * ss(-.1, .4, fb2(x, y, 3, 2, 52)) + .006 * fb2(x, y, 17, 4, 54)
    return r
def Z(x, y): return float(zf(np.array([x]), np.array([y]), False)[0])
def build_floor(c):
    q = np.random.default_rng(21); SA, ST = sand(), stone(); V, F, rim = disk(zf, 260, 760); quads("sea floor", V, F, c, SA)
    nt = 760; a = np.linspace(0, 2 * np.pi, nt, endpoint=False); th0 = np.arccos(rim[:, 2] / RG); u = np.linspace(0, 1, 60); th = th0[None] * (1 - u[:, None]) + np.pi * u[:, None]; V = np.stack([RG * np.sin(th) * np.cos(a), RG * np.sin(th) * np.sin(a), RG * np.cos(th)], -1).reshape(-1, 3)
    n = N("sand against the glass"); w = W(n); P = w["P"]; t = n.t; h = attr(n, "v"); wa = noise(n, P, 4, 4); lay = noise(n, vm(t, "MULTIPLY", P, (1.2, 1.2, 26)), 1.0, 6, .6); A = boxtex(n, P, TI + "sandy_gravel_02_diffuse.jpg", 4.2); C = boxtex(n, P, TI + "shell_floor_01_diffuse.jpg", 5.5); B2 = boxtex(n, P, TI + "coast_sand_rocks_02_diffuse.jpg", 5.0)
    k = (h * 3.2 + (wa - .5) * .9); col = mixc(n, k.ss(.10, .16), B2, C); col = mixc(n, k.ss(.42, .50), col, A); col = vm(t, "MULTIPLY", col, n.ramp(lay, [(.36, (.50, .56, .47)), (.50, (1.0, 1.0, .86)), (.66, (.62, .66, .54))])); hv = n("HueSaturation", None, Saturation=.55, Value=1.5, Color=col).outputs[0]; pb = n("TexVoronoi", None, Vector=vm(t, "ADD", vm(t, "MULTIPLY", P, (1, 1, 1.6)), vm(t, "SCALE", n("TexNoise", None, Vector=P, Scale=25).outputs["Color"], scale=.03)), Scale=44); pc = sep(t, pb.outputs["Color"]); st_ = (1.0 - X(t, pb.outputs[0]).ss(.26, .36)) * pc[0].ss(.52, .60) * k.ss(.05, .2); col = mixc(n, st_, hv, mixc(n, pc[1], (.16, .17, .15), (.62, .58, .48))); col = vm(t, "SCALE", col, scale=(1.15 - h * .7))
    b = n("BsdfPrincipled", None, Base_Color=vm(t, "MULTIPLY", col, (.62, .95, .80)), Roughness=.42, Normal=bump(n, X(t, boxtex(n, P, TI + "sandy_gravel_02_displacement.jpg", 4.2, "Non-Color")), .8, .006)); b = glow(n, b, vm(t, "SCALE", col, scale=(1.0 - h * 1.3).max(.15)), .17); o = quads("sand against the glass", V, grid(60, nt, True)[:, ::-1], c, off(n.out(b))); q_ = o.data.attributes.new("v", "FLOAT", "POINT"); q_.data.foreach_set("value", np.repeat(u, nt).astype(np.float32))
    # rocks
    b = B(); R_ = [(-.47, -.16, .105), (-.56, .02, .13), (-.38, -.02, .060), (-.33, -.27, .045), (-.62, -.22, .06), (.52, .16, .115), (.62, -.02, .080), (.37, -.02, .040), (-.03, .40, .095), (-.18, .46, .11), (-.36, .36, .10), (.52, -.26, .045), (-.13, -.40, .036), (.36, -.33, .037)]; ROCKS = []
    def fit(V): r = np.linalg.norm(V, axis=1); return V * np.minimum(1, .7815 / r)[:, None]
    for i, (x, y, r) in enumerate(R_ + [(q.uniform(-.65, .65), q.uniform(-.6, .55), q.uniform(.008, .026)) for _ in range(75)]):
        if np.sqrt(x * x + y * y + (Z(x, y) + r * .28) ** 2) + r * (.35 if r > .06 else .9) > .775: continue
        big = r > .035; V, F = rock(100 + i, r, 110 if big else 24, 70 if big else 16, 11, .30); V = V + norm_of(V, F) * (r * .10 * fbm(V / r * 6 + i, 4))[:, None] if big else V; V = V * (1, 1, q.uniform(.75, 1.25)) + (x, y, Z(x, y) + r * .28); b.add((fit(V), F)); 
        if big: ROCKS.append((x, y, r, fit(V), norm_of(V, F)))
    b.build("rocks", c, ST); b = B("rnd", "h")
    for i in range(5200):                                         # pebbles, shells
        x, y = q.uniform(-.75, .75), q.uniform(-.75, .6); z = Z(x, y); 
        if x * x + y * y + z * z > .775 ** 2 or fb2(np.array([x]), np.array([y]), 6, 2, 61)[0] < q.normal() * .3: continue
        r = np.exp(q.normal(np.log(.0032), .45)); V, F = rock(i, 1, 9, 6, 3, .2); b.add((V * r * q.uniform(.6, 1.2, 3) * (1, 1, .7) @ euler(0, 0, q.uniform(0, 6)).T + (x, y, z + r * .2), F), 0, rnd=q.random())
    for i in range(420):
        x, y = q.uniform(-.7, .7), q.uniform(-.70, .45); z = Z(x, y)
        if x * x + y * y + z * z > .77 ** 2: continue
        r = q.uniform(.004, .0085); u, w_ = np.meshgrid(np.linspace(0, 1, 9), np.linspace(-1, 1, 17), indexing="ij"); A = w_ * 1.05; rr = r * u ** .8 * (1 - .12 * np.abs(w_) ** 3) * (1 + .035 * np.cos(w_ * 26)); V = np.stack([rr * np.sin(A), rr * np.cos(A), r * .38 * np.sin(u * np.pi * .85) * (1 - .4 * w_ ** 2) * (1 + .1 * np.cos(w_ * 26))], -1).reshape(-1, 3); b.add((V @ euler(q.normal() * .35 + (np.pi if i % 4 == 0 else 0), q.normal() * .3, q.uniform(0, 6.28)).T + (x, y, z + .0025), grid(9, 17)), 1, rnd=q.random())
    for i in range(60):                                           # whelks
        x, y = q.uniform(-.6, .6), q.uniform(-.68, .3); z = Z(x, y)
        if x * x + y * y + z * z > .765 ** 2: continue
        t_ = np.linspace(0, 1, 46); r = q.uniform(.005, .009); a_ = t_ * 21; P = np.stack([r * .55 * (1 - t_) * np.cos(a_), r * .55 * (1 - t_) * np.sin(a_), r * 1.7 * t_], -1); VF = tub(P, r * .50 * (1 - t_) ** .9 + .0002, 9); b.add((VF[0] @ (euler(q.uniform(1.2, 1.9), 0, q.uniform(0, 6.28))).T + (x, y, z + r * .5), VF[1]), 1, rnd=q.random())
    b.build("pebbles and shells", c, [soft("pebble", (.10, .115, .10), (.42, .38, .32), 0, .6), soft("shell", (.55, .42, .34), (.86, .80, .72), .15, .35)])
    return ROCKS
def build_life(c, ROCKS):
    q = np.random.default_rng(33); sway = G_["sway"]
    # kelp: long ribbons with frilled edges, thin stalks
    b = B("rnd", "h", "ph", "amp")
    def ribbon(P0, L, wd, lean, ph, amp, kind=0):
        n = int(26 + L * 90); s = np.linspace(0, 1, n); az_ = q.uniform(0, 6.28); d = np.array([np.cos(az_), np.sin(az_), 0]); tw_ = q.uniform(-2.2, 2.2); C = P0 + np.outer(s * L, (0, 0, 1)) + np.outer(L * s ** 2 * lean, (np.cos(q.uniform(-.6, .6)), .2, -.18)) + np.outer(.012 * np.sin(s * 9 + ph) * s, d); w = np.linspace(-1, 1, 9); prof = wd * np.sin(np.clip(s * .93 + .035, 0, 1) * np.pi) ** .55; ang = az_ + tw_ * s; Wv = np.stack([np.cos(ang), np.sin(ang), 0 * s], -1); Nv = np.stack([-np.sin(ang), np.cos(ang), 0 * s], -1)
        fr = prof[:, None] * .42 * np.abs(w[None]) ** 2 * np.sin(s[:, None] * L * 260 + ph + w[None] * 1.4) + .10 * prof[:, None] * np.cos(w[None] * 3); V = (C[:, None] + Wv[:, None] * (prof[:, None] * w[None])[..., None] + Nv[:, None] * fr[..., None]).reshape(-1, 3); r = np.linalg.norm(V, axis=1); V *= np.minimum(1, .774 / np.maximum(r, 1e-6))[:, None]; b.add((V, grid(n, 9)), kind, rnd=np.repeat(np.full(n, q.random() * .8), 9) + .2 * np.tile(np.abs(w), n), h=np.repeat(s, 9), ph=ph, amp=amp)
        return C
    def kelp(x, y, n, L0, wd0):
        z = Z(x, y)
        for i in range(n):
            px, py = x + q.normal() * .016, y + q.normal() * .016; L = L0 * q.uniform(.55, 1.1); ph = x * 5 + y * 3 + q.uniform(-.5, .5); top = np.sqrt(max(.74 ** 2 - (px + .1 * L) ** 2 - py ** 2, .01)); L = min(L, .17 - z, top - z); 
            if L > .05: ribbon(np.array([px, py, z - .004]), L, wd0 * q.uniform(.7, 1.25), q.uniform(.12, .42), ph, .055 * L / .4)
    for x, y, n, L, w in ((-.63, -.18, 8, .52, .017), (-.55, -.34, 7, .40, .015), (-.60, .08, 10, .58, .018), (-.48, .20, 9, .56, .017), (-.40, .36, 9, .50, .016), (-.66, -.05, 6, .50, .017), (.63, .12, 9, .48, .016), (.60, -.20, 6, .34, .014), (.50, .36, 9, .50, .016), (.34, .46, 8, .46, .015), (-.10, .56, 8, .44, .015), (.12, .56, 7, .40, .015), (-.27, .50, 8, .46, .016), (.68, -.05, 6, .40, .015), (-.42, -.46, 5, .20, .011), (.46, -.42, 5, .16, .010)): kelp(x, y, n, L, w)
    for i in range(420):                                          # low weed on rocks and sand
        x, y = q.uniform(-.66, .66), q.uniform(-.62, .45); 
        if x * x + y * y > .42 or fb2(np.array([x]), np.array([y]), 5, 2, 71)[0] < .12: continue
        L = q.uniform(.02, .06); 
        for _ in range(3): ribbon(np.array([x + q.normal() * .004, y + q.normal() * .004, Z(x, y) - .002]), L * q.uniform(.6, 1.1), .0026, q.uniform(-.4, .6), x * 5 + y * 3 + q.uniform(-.4, .4), .008, 1 if i % 3 else 2)
    o = b.build("kelp", c, [soft("kelp leaf", (.12, .125, .022), (.34, .25, .045), .50, .3), soft("green weed", (.07, .20, .035), (.17, .38, .06), .4, .4), soft("red weed", (.26, .035, .05), (.48, .08, .09), .4, .4)]); sway.on(o)
    # anemones, urchins, stars, sponges on the big rocks
    b = B("rnd", "h", "ph", "amp"); k = 0
    for x, y, r, V, Nn in ROCKS:
        top = np.where((Nn[:, 2] > .25) & (Nn[:, 1] < .35) & (np.linalg.norm(V, axis=1) < .755))[0]
        if len(top) < 20: continue
        for j in q.choice(top, min(len(top), int(5 + r * 70)), False):
            p, n = V[j], unit(Nn[j] + (0, 0, .4)); M = frame(n); k += 1; typ = k % 5
            if typ in (0, 1, 3) and y < .25:                       # anemone
                s = q.uniform(.007, .014); r_ = q.random(); mt = q.integers(0, 3); V2, F2 = rev([(-.3, 1.0), (0, .85), (.5, .72), (.95, .82), (1.05, .74), (1.0, .3), (.95, .0001)], 20, "z"); b.add((V2 * s * .55 @ M.T + p, F2), mt, rnd=r_, h=0, ph=k, amp=0)
                for i in range(34): 
                    a_ = i * 2.4; ro = .74 * np.sqrt((i + 6) / 40); L = s * q.uniform(.8, 1.25) * (1.15 - .4 * ro); d = np.array([np.cos(a_) * ro * 1.2, np.sin(a_) * ro * 1.2, 1.0]); u = np.linspace(0, 1, 8); P = np.outer(np.full(8, s * .55), (np.cos(a_) * ro, np.sin(a_) * ro, .98)) + np.outer(u * L, unit(d)) + np.outer(u ** 2 * L * .35, (np.cos(a_), np.sin(a_), -.5)); VF = tub(P, s * .060 * (1 - .55 * u), 6); b.add((VF[0] @ M.T + p, VF[1]), mt, rnd=r_, h=np.append(np.repeat(u, 6), [0, 1]), ph=k + i * .13, amp=s * .35)
            elif typ == 2:                                         # sea urchin
                s = q.uniform(.004, .008); V2, F2 = sph((s, s, s * .75), 14, 9); b.add((V2 @ M.T + p + n * s * .5, F2), 3, rnd=.2); 
                for d in unit(q.normal(size=(90, 3)) + (0, 0, .5)): b.add((np.concatenate([frame(d)[:, :2].T * s * .05, -frame(d)[:, :1].T * s * .05, [d * s * 1.9]]) @ M.T + p + n * s * .5, [[0, 1, 3], [1, 2, 3], [2, 0, 3]]), 3, rnd=q.random())
            else:                                                  # sponge tubes
                for i in range(5): d = unit(n + q.normal(size=3) * .35); s = q.uniform(.005, .013); q0 = p + (M[:, :2] @ q.normal(size=2)) * .006; b.add(tub(np.array([q0 - d * .002, q0 + d * s * .5, q0 + d * s, q0 + d * s * 1.02, q0 + d * s * .8]), s * .28 * np.array([.8, 1, .95, .7, .4]), 12), 4, rnd=q.random())
    def star(p, M, R0, m_):
        a_ = np.linspace(0, 2 * np.pi, 80, endpoint=False); rad = R0 * (.30 + .70 * np.maximum(np.cos(((a_ * 5 / (2 * np.pi)) % 1 - .5) * np.pi * 1.0), 0) ** 0 * (np.abs(((a_ * 5 / (2 * np.pi)) % 1) - .5) * 2) ** 1.9); u = np.linspace(0, 1, 9); U, A = np.meshgrid(u, a_, indexing="ij"); Rr = rad[None] * U; hgt = R0 * .16 * np.sqrt(np.maximum(1 - U ** 2, 0)) * (1 - .5 * Rr / R0); V = np.stack([Rr * np.cos(A + .25 * Rr / R0), Rr * np.sin(A + .25 * Rr / R0), hgt * (1 + .12 * np.sin(A * 45) * np.sin(U * 25))], -1).reshape(-1, 3); b.add((V @ M.T + p, grid(9, 80, True)), m_, rnd=q.random())
    for i in range(26):
        x, y = q.uniform(-.55, .55), q.uniform(-.62, .2); z = Z(x, y)
        if x * x + y * y + z * z < .75 ** 2: star(np.array([x, y, z + .001]), euler(q.normal() * .15, q.normal() * .15, q.uniform(0, 6)), q.uniform(.008, .016), 5)
    for th, ph_, r in ((2.02, -1.92, .021), (2.10, -1.20, .016)): d = np.array([np.sin(th) * np.cos(ph_), np.sin(th) * np.sin(ph_), np.cos(th)]); star(d * .7845, frame(-d, .4), r, 5)     # two stars holding on to the glass
    o = b.build("rock life", c, [soft("anemone rose", (.50, .10, .16), (.75, .30, .30), .45, .35, grad=(.92, .80, .72)), soft("anemone white", (.62, .58, .46), (.86, .82, .74), .5, .35), soft("anemone green", (.10, .34, .20), (.22, .50, .28), .45, .35, grad=(.70, .55, .75)), soft("urchin", (.055, .05, .035), (.18, .24, .10), .05, .35), soft("sponge", (.55, .32, .06), (.72, .50, .14), .15, .8), soft("sea star", (.48, .11, .035), (.70, .28, .08), .05, .6)]); sway.on(o)
def sledge(c):
    """old wooden sledge, half sunk in the sand, with its load"""
    q = np.random.default_rng(44); x0, y0 = .17, -.30; M = euler(.10, -.13, .42); O = np.array([x0, y0, Z(x0, y0) + .004]); b = B("rnd", "h", "ph", "amp"); T = lambda V: np.asarray(V) @ M.T * 1.65 + O
    for s in (-1, 1):
        u = np.linspace(0, 1, 40); P = np.stack([-.050 + .105 * u + .010 * np.sin(np.clip((u - .8) / .2, 0, 1) * np.pi), s * .017 + 0 * u, .001 + .030 * np.clip((u - .78) / .22, 0, 1) ** 1.8], -1); V, F = tub(P, 1.0, 8); C = np.concatenate([np.repeat(P, 8, 0), P[:1], P[-1:]]); b.add((T(C + (V - C) * (.0018, .0014, .0018)), F), 0, rnd=.3)
        b.add(tub(T(np.stack([np.linspace(-.048, .046, 12), 0 * np.linspace(0, 1, 12) + s * .0165, .0165 + .0015 * np.sin(np.linspace(0, 3, 12))], -1)), .0017, 7), 0, rnd=.6)
        for x in (-.040, -.016, .008, .030): b.add(tub(T([[x, s * .017, .001], [x + .002, s * .0165, .0165]]), .0015, 6), 0, rnd=q.random()); b.add(tub(T([[x - .001, s * .0165 + .002 * np.cos(a), .0150 + .0022 * np.sin(a)] for a in np.linspace(0, 12.5, 24)]), .00035, 4), 1)
    for i, y in enumerate(np.linspace(-.0145, .0145, 6)):
        if i == 4: continue
        V, F = rbox((.048 - .006 * q.random(), .0021, .0008), .0004, 6); V = V + (q.normal() * .002, y, .0186); V[:, 2] += .0008 * fbm(V * 60, 2); b.add((T(V), F), 0, rnd=q.random())
    for (x, y, z, h_, a_, m_) in ((-.026, .001, .0285, (.0125, .0120, .0088), .1, 0), (.004, .003, .0262, (.0110, .0095, .0066), -.25, 0), (-.022, 0, .0432, (.0085, .0075, .0058), .5, 2)):
        V, F = rbox(h_, .0006 if m_ == 0 else .0012, 6); b.add((T(V @ euler(.05, .03, a_).T + (x, y, z)), F), m_, rnd=q.random())
        if m_ == 0:
            for sx_ in (-1, 0, 1): hh = np.array(h_) * 1.04; hh[0] = .0011; V, F = rbox(hh, .0003, 4); b.add((T((V + (sx_ * h_[0] * .8, 0, 0)) @ euler(.05, .03, a_).T + (x, y, z)), F), 0, rnd=q.random())
        else:
            for ax in (0, 1): hh = np.array(h_) * 1.05; hh[ax] = .0012; V, F = rbox(hh, .0004, 4); b.add((T(V @ euler(.05, .03, a_).T + (x, y, z)), F), 3, rnd=.4, h=0)
            for s in (-1, 1): a = np.linspace(0, 6.28, 18); P = np.stack([s * .0045 * np.sin(a / 2), .0014 * np.sin(a), .0030 * np.sin(a) * .7 + .0024 * np.sin(a / 2)], -1) + (x, y, z + .0062); W_ = np.array([.0, .0016, 0]); b.add((T(np.concatenate([P - W_, P + W_])), grid(2, 18)), 3, rnd=.5)
    P = np.stack([np.linspace(.055, .115, 30), .012 * np.sin(np.linspace(0, 5, 30)), np.interp(np.linspace(0, 1, 30), [0, .3, 1], [.030, .004, -.001])], -1); b.add(tub(T(P), .0008, 6), 1); a = np.linspace(0, 26, 130); b.add(tub(T(np.stack([.030 + .0062 * np.cos(a), .001 + .0062 * np.sin(a), .0205 + a * .00016 + .0004 * np.sin(a * 2.3)], -1)), .0009, 6), 1)
    # crab on the crate
    pc = T([[.004, .003, .0342]])[0]; V, F = sph((.0058, .0040, .0024), 18, 12); b.add((V @ M.T + pc, F), 4, rnd=.3)
    for s in (-1, 1):
        for i in range(4): a = -.7 + i * .42; P = np.array([[s * .0045, -.001 + i * .001, 0], [s * .0085, -.0022 + i * .0022, .0024], [s * .0118, -.0040 + i * .0034, -.0026]]); b.add(tub(P @ M.T + pc, [.0006, .0005, .0002], 5), 4, rnd=.5)
        P = np.array([[s * .0035, -.0030, .0003], [s * .0060, -.0062, .0016], [s * .0040, -.0088, .0018]]); b.add(tub(P @ M.T + pc, [.0008, .0009, .0009], 6), 4, rnd=.2); b.add((sph((.0014, .0026, .0013), 10, 8)[0] + (P[2] + (-s * .0006, -.0014, 0)) @ M.T + pc, sph(1, 10, 8)[1]), 4, rnd=.1); b.add(tub(np.array([[s * .0013, -.0034, .0012], [s * .0014, -.0040, .0030]]) @ M.T + pc, .0004, 5), 4)
    # ship's bell and an old lantern in the sand, a bottle with a letter
    p = np.array([-.03, -.40, Z(-.03, -.40) + .009]); V, F = rev([(0, .0175), (.0015, .0178), (.004, .0155), (.010, .0120), (.018, .0105), (.0225, .0092), (.0245, .0055), (.0250, .0001)], 44, "z"); b.add((V @ euler(1.15, .2, .5).T + p, F), 5); V, F = tor(.0045, .0012, 18, 7, "y"); b.add((V @ euler(1.15, .2, .5).T + p + euler(1.15, .2, .5) @ np.array([0, 0, .028]), F), 5)
    p = np.array([.33, -.30, Z(.33, -.30) + .004]); V, F = rev([(-.017, .0001), (-.0168, .0052), (-.015, .0062), (.002, .0062), (.007, .0050), (.0095, .0026), (.0160, .0024), (.0172, .0030), (.0180, .0026)], 28, "x"); Mb = euler(.1, -.22, .9); b.add((V @ Mb.T + p, F), 6); V, F = rev([(-.012, .0001), (-.012, .0032), (.001, .0032), (.001, .0001)], 14, "x"); b.add((V @ Mb.T + p, F), 7); V, F = rev([(.0150, .0021), (.0195, .0024), (.0197, .0001)], 14, "x"); b.add((V @ Mb.T + p, F), 0)
    n = N("sledge wood"); P = n("TexCoord").outputs["Object"]; r = attr(n, "rnd"); f = noise(n, P, 60, 6, .65); g = noise(n, vm(n.t, "MULTIPLY", P, (30, 260, 260)), 1.0, 4); cc = mixc(n, g, (.10, .075, .048), (.44, .34, .22)); cc = mixc(n, (f + r * .2).ss(.58, .72), cc, (.055, .095, .035)); wood = wet(n, n("BsdfPrincipled", None, Base_Color=tinted(n, cc), Roughness=.7, Normal=bump(n, g + f * .5, .7, .0012)))
    n = N("bottle"); bt = wet(n, n("BsdfGlass", None, Color=(.55, .92, .66), Roughness=.05, IOR=1.18)); o = b.build("sunken sledge", c, [wood, plain("old rope", (.36, .29, .18), .9, dirt=.5), plain("green parcel", (.03, .16, .07), .5), soft("gold ribbon", (.62, .36, .07), (.85, .55, .14), .2, .35), plain("crab", (.55, .13, .05), .4), G_["brass"], bt, plain("letter", (.80, .72, .55), .7)])
def swimmers(c):
    q = np.random.default_rng(55); b = B("ph", "rnd", "sz", vec=("loc", "cen")); 
    n, m = 22, 12; s = np.linspace(0, 1, n); a = np.linspace(0, 2 * np.pi, m, endpoint=False); hh = .150 * np.sin(np.clip(s * .97 + .015, 0, 1) ** .72 * np.pi) ** .85 + .012 * (s < .97) + .008; ww = hh * .42; S, A = np.meshgrid(s, a, indexing="ij"); V0 = np.stack([.5 - S, ww[:, None] * np.cos(A), hh[:, None] * np.sin(A) * np.where(np.sin(A) > 0, .85, 1.1)], -1).reshape(-1, 3); F0 = grid(n, m, True)
    def finp(P): return np.array(P, float), np.array([[0, 1, 2, 3]])
    parts = [(V0, F0, 0), (*finp([[-.44, 0, .012], [-.64, 0, .15], [-.58, 0, .02], [-.52, 0, 0]]), 1), (*finp([[-.44, 0, -.012], [-.64, 0, -.15], [-.58, 0, -.02], [-.52, 0, 0]]), 1), (*finp([[.08, 0, .12], [-.06, 0, .215], [-.14, 0, .15], [-.12, 0, .11]]), 1), (*finp([[-.10, 0, -.13], [-.18, 0, -.20], [-.26, 0, -.12], [-.24, 0, -.09]]), 1), (*finp([[.20, .05, -.03], [.08, .12, -.09], [.05, .10, -.07], [.12, .055, -.05]]), 1), (*finp([[.20, -.05, -.03], [.08, -.12, -.09], [.05, -.10, -.07], [.12, -.055, -.05]]), 1), (sph(.021, 8, 6)[0] * (1, .5, 1) + (.385, -.045, .02), sph(1, 8, 6)[1], 2), (sph(.021, 8, 6)[0] * (1, .5, 1) + (.385, .045, .02), sph(1, 8, 6)[1], 2)]
    P = []
    while len(P) < 74:
        p = q.normal(size=3) * (.085, .050, .036)
        if all(np.linalg.norm(p - r) > .021 for r in P): P.append(p)
    for p in P:
        z_ = q.uniform(.024, .032); ph = q.uniform(0, 6.28)
        for V, F, m_ in parts: b.add((V * z_, F), m_, ph=ph, rnd=q.random(), sz=z_, loc=V, cen=p)
    n = N("silver fish"); w = W(n); g = n("NewGeometry"); lc = sep(n.t, n("Attribute", dict(attribute_name="loc")).outputs["Vector"]); r = attr(n, "rnd"); cc = n.ramp(lc[2] * 2.2 + .5, [(.18, (.80, .88, .86)), (.60, (.62, .74, .72)), (.74, (.07, .13, .12))]); sc = X(n.t, n("TexVoronoi", None, Vector=vm(n.t, "MULTIPLY", n("Attribute", dict(attribute_name="loc")).outputs["Vector"], (38, 1, 38)), Scale=1.0).outputs[0]); silver = wet(n, n("BsdfPrincipled", None, Base_Color=tinted(n, cc), Metallic=.65, Roughness=.27, Normal=bump(n, sc, .4, .0006)))
    o = b.build("shoal", c, [silver, soft("fish fin", (.35, .42, .38), (.6, .68, .62), .5, .3), plain("fish eye", (.01, .01, .01), .1)])
    g = GN("swim"); ph, sz = g.attr("ph"), g.attr("sz"); lx, ly, lz = g.attr("loc", "FLOAT_VECTOR"); cx, cy, cz = g.attr("cen", "FLOAT_VECTOR"); t = g.time; a = t * -.115 + 1.15 + cx * 1.2
    px, py = a.cos() * .36 + .02, a.sin() * .15 + .07; hd = (a.cos() * -.15).op("ARCTAN2", a.sin() * .36); hd = hd + (t * .8 + ph).sin() * .12
    tail = (.35 - lx).max(0.0); wy = ly + tail * tail * .26 * (t * 11.0 + ph * 3.0 + lx * 6.0).sin(); X_ = lx * sz; Y_ = wy * sz; br = 1.0 + (t * .5).sin() * .08
    g.position(px + cx * br + X_ * hd.cos() - Y_ * hd.sin() + (t * .9 + ph).sin() * .006, py + cy * br + X_ * hd.sin() + Y_ * hd.cos() + (t * .7 + ph * 2.0).sin() * .006, cz * br - .10 + lz * sz + (t * .8 + ph * 1.7).sin() * .007 + (t * .23).sin() * .02); g.on(o)
    # large animals far back: two narwhals; and a seal that looks at the boat
    def beast(kind):
        b = B("h", "rnd"); s = np.linspace(0, 1, 60); a = np.linspace(0, 2 * np.pi, 26, endpoint=False); S, A = np.meshgrid(s, a, indexing="ij")
        if kind == "narwhal": R_ = np.interp(s, [0, .02, .06, .14, .30, .48, .68, .84, .95, 1], [.002, .045, .072, .094, .118, .112, .072, .032, .014, .006]); zc = np.interp(s, [0, .1, .4, 1], [.012, .004, 0, .010]); fw = 1.0
        else: R_ = np.interp(s, [0, .015, .05, .10, .16, .22, .36, .55, .74, .88, .96, 1], [.003, .036, .066, .092, .096, .100, .148, .158, .112, .058, .030, .010]); zc = np.interp(s, [0, .06, .14, .26, .5, 1], [.030, .040, .040, .012, 0, .012]); fw = 1.05
        R_ = np.convolve(np.pad(R_, 2, mode="edge"), [.1, .2, .4, .2, .1], "valid"); V = np.stack([.5 - S, R_[:, None] * np.cos(A) * fw, zc[:, None] + R_[:, None] * np.sin(A)], -1).reshape(-1, 3); b.add((V, grid(60, 26, True)), 0, rnd=.5)
        def flip(P, th_=.012, m_=0):
            P = np.asarray(P, float); c_ = P.mean(0); g_ = np.concatenate([P * 1.0]); u = np.linspace(0, 1, 8); L = []; 
            for i in range(8): e0 = P[0] + (P[1] - P[0]) * u[i]; e1 = P[3] + (P[2] - P[3]) * u[i]; w = np.linspace(0, 1, 9); L.append(e0 + np.outer(w, e1 - e0))
            L = np.array(L); nn = unit(np.cross(P[1] - P[0], P[3] - P[0])); pr = np.sin(np.linspace(.04, .96, 9) * np.pi) ** .6 * th_ * (1.1 - .7 * u[:, None]); VV = np.concatenate([(L + pr[..., None] * nn).reshape(-1, 3), (L - pr[..., None] * nn).reshape(-1, 3)]); G0 = grid(8, 9); b.add((VV, np.concatenate([G0, G0[:, ::-1] + 72])), m_, rnd=.4)
        if kind == "narwhal":
            u = np.linspace(0, 1, 60); P = np.stack([.485 + .52 * u, .006 * np.cos(u * 60) * (1 - u), .012 + .030 * u + .006 * np.sin(u * 60) * (1 - u)], -1); b.add(tub(P, .0095 * (1 - .8 * u), 9), 1, rnd=.5)
            for s_ in (-1, 1): flip([[.28, s_ * .085, -.06], [.17, s_ * .175, -.12], [.13, s_ * .165, -.11], [.20, s_ * .08, -.075]]); flip([[-.45, 0, .010], [-.56, s_ * .15, .014], [-.61, s_ * .12, .014], [-.53, 0, .010]], .008)
        else:
            for s_ in (-1, 1): flip([[.22, s_ * .11, -.07], [.10, s_ * .20, -.13], [.05, s_ * .18, -.12], [.13, s_ * .11, -.09]]); flip([[-.45, s_ * .012, .012], [-.60, s_ * .075, .03], [-.63, s_ * .035, .01], [-.50, s_ * .006, .008]], .010); b.add((sph((.016, .012, .018), 12, 8)[0] + (.455, s_ * .052, .060), sph(1, 12, 8)[1]), 1); b.add((sph((.018, .024, .018), 12, 8)[0] + (.485, s_ * .018, .024), sph(1, 12, 8)[1]), 0, rnd=.9)
            b.add((sph((.010, .012, .008), 10, 8)[0] + (.505, 0, .040), sph(1, 10, 8)[1]), 1)
        return b
    def hide(name, a_, b_, sp):
        n = N(name); P = n("TexCoord").outputs["Object"]; f = noise(n, P, sp, 3); z_ = sep(n.t, P)[2]; cc = mixc(n, f.ss(.50, .60), a_, b_); cc = mixc(n, (z_ * -9.0 + .1 + (f - .5)).clamp(), cc, (.55, .56, .50)); return wet(n, n("BsdfPrincipled", None, Base_Color=tinted(n, cc), Roughness=.42, Normal=bump(n, f, .2, .004)))
    wv = GN("body wave"); t = wv.time; p = sep(wv.t, wv.t.nodes.new("GeometryNodeInputPosition").outputs[0]); k = (.30 - p[0]).max(0.0); wv.offset(0.0, 0.0, k * k * .30 * (t * 2.1 + p[0] * 4.0).sin()); wy = GN("body wave sideways"); t = wy.time; p = sep(wy.t, wy.t.nodes.new("GeometryNodeInputPosition").outputs[0]); k = (.05 - p[0]).max(0.0); wy.offset(0.0, k * k * .42 * (t * 2.6 + p[0] * 5.0).sin(), 0.0)
    nh, tk = hide("narwhal hide", (.30, .33, .31), (.07, .085, .085), 26), plain("tusk", (.72, .68, .54), .4); T = np.arange(-2, 56.5, .5)
    for i, (L, x, y, z, v_, hd, pit) in enumerate(((.215, .02, .43, .010, .024, np.pi - .16, .05), (.160, .25, .52, -.085, .021, np.pi - .10, .02))):
        o = beast("narwhal").build(f"narwhal {i}", c, [nh, tk]); o.scale = (L,) * 3; o.rotation_euler = (0, -pit, hd); wv.on(o)
        for t in T: d = v_ * 9 * (1 - np.exp(-(t + 2) / 9)); o.location = (x + np.cos(hd) * d, y + np.sin(hd) * d, z + .006 * np.sin(t * .8 + i) + pit * d); o.keyframe_insert("location", frame=float(t * FPS))
    o = beast("seal").build("seal", c, [hide("seal hide", (.20, .21, .19), (.055, .06, .058), 60), plain("seal eye", (.008, .008, .008), .08, dirt=0, bump_=0)]); o.scale = (.080,) * 3; wy.on(o); o.rotation_mode = "XYZ"
    for t in T: s = 1 - np.exp(-(t + 2) / 6); o.location = (.40 + .035 * np.sin(s * 2.2), -.12 + .05 * s, .012 + .060 * s + .004 * np.sin(t * 1.1)); o.rotation_euler = (.25 * np.sin(t * .6), -.62 + .15 * np.sin(t * .5), np.pi - .15 + .35 * np.sin(t * .35 + .3)); o.keyframe_insert("location", frame=float(t * FPS)); o.keyframe_insert("rotation_euler", frame=float(t * FPS))
    # jellyfish
    b = B("h", "ph", "rnd", vec=("cen",)); jl = [(.52, -.30, -.20, .026), (-.40, .16, -.04, .022), (.30, .06, -.26, .018), (-.52, -.32, -.02, .020), (.62, .06, .02, .017)]
    for i, (x, y, z, r) in enumerate(jl):
        u, a = np.meshgrid(np.linspace(0, 1, 18), np.linspace(0, 2 * np.pi, 40, endpoint=False), indexing="ij"); th_ = u * 1.75; rr = r * np.sin(th_) * (1 + .03 * np.cos(a * 16) * u ** 3); V = np.stack([rr * np.cos(a), rr * np.sin(a), r * .85 * np.cos(th_)], -1).reshape(-1, 3); b.add((V, grid(18, 40, True)), 0, h=u.ravel() * .5, ph=i * 1.9, rnd=np.abs(np.sin(a.ravel() * 4)), cen=(x, y, z))
        for j in range(26): a_ = j * 2 * np.pi / 26; L = r * q.uniform(2.2, 4.6); s = np.linspace(0, 1, 22); P = np.stack([r * .96 * np.cos(a_) * (1 - .25 * s) + .05 * L * np.sin(s * 8 + j), r * .96 * np.sin(a_) * (1 - .25 * s) + .05 * L * np.cos(s * 7 + j * 2), -.15 * r - L * s], -1); b.add(tub(P, .00028, 4, False), 1, h=np.repeat(.5 + .5 * s, 4), ph=i * 1.9 + j * .1, cen=(x, y, z))
        for j in range(4): a_ = j * 1.57; s = np.linspace(0, 1, 30); w = np.linspace(-1, 1, 5); C = np.stack([r * .22 * np.cos(a_) * (1 + .4 * np.sin(s * 9 + j)), r * .22 * np.sin(a_) * (1 + .4 * np.sin(s * 8)), r * .3 - r * 2.4 * s], -1); V = (C[:, None] + np.stack([np.cos(a_ + 1.57 + s * 4), np.sin(a_ + 1.57 + s * 4), 0 * s], -1)[:, None] * (w[None, :, None] * (r * .16 * (1 - .7 * s))[:, None, None])).reshape(-1, 3); b.add((V, grid(30, 5)), 2, h=np.repeat(.3 + .7 * s, 5), ph=i * 1.9, rnd=.8, cen=(x, y, z))
    n = N("jelly bell"); lw = X(n.t, n("LayerWeight", None, Blend=.45).outputs["Facing"]); r = attr(n, "rnd"); cc = tinted(n, mixc(n, r.ss(.75, 1.0), (.75, .55, .50), (.85, .22, .14))); jb = wet(n, n("MixShader", None, Fac=lw * .55 + r.ss(.85, 1.0) * .25 + .10, i1=n("BsdfTransparent"), i2=n("AddShader", None, i0=n("BsdfTranslucent", None, Color=cc), i1=n("BsdfGlossy", None, Color=(.25, .25, .25), Roughness=.15))))
    o = b.build("jellyfish", c, [jb, soft("jelly thread", (.75, .45, .36), (.85, .6, .5), .5, .3), soft("jelly arm", (.80, .36, .25), (.85, .55, .42), .6, .3)])
    g = GN("jelly"); h, ph = g.attr("h"), g.attr("ph"); cx, cy, cz = g.attr("cen", "FLOAT_VECTOR"); x, y, z = sep(g.t, g.t.nodes.new("GeometryNodeInputPosition").outputs[0]); t = g.time; p = (t * 2.0 + ph - h * 2.6).sin(); sc = 1.0 + p * .16 * h.min(.6) * 1.6; bob = (t * 2.0 + ph - .9).sin() * .0022 + (t * .22 + ph).sin() * .020
    g.position(cx + x * sc + (t * .6 + ph - h * 3.0).sin() * h * h * .010 + (t * .17 + ph).sin() * .018, cy + y * sc + (t * .5 + ph * 2.0 - h * 3.0).cos() * h * h * .008, cz + z - p * .0020 * h + bob); g.on(o)
