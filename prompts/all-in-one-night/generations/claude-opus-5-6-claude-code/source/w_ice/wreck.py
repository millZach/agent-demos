"""far things: the bones of an old whaler, its anchor and chain, a helmet diver with a lantern"""
from mats import *
from ice import zq
from floor import Z
def plank(b, P, Nr, w, t, m_=0, rnd=.5):
    """board along the line P; Nr = direction of its thickness at every point"""
    P = np.asarray(P, float); T = unit(np.gradient(P, axis=0)); Nr = unit(np.broadcast_to(Nr, P.shape) - T * (np.broadcast_to(Nr, P.shape) * T).sum(1)[:, None]); S = np.cross(T, Nr); c = np.array([(-1, -.7), (-.9, -1), (.9, -1), (1, -.7), (1, .7), (.9, 1), (-.9, 1), (-1, .7)]); V = (P[:, None] + S[:, None] * (c[None, :, :1] * w) + Nr[:, None] * (c[None, :, 1:] * t)).reshape(-1, 3); n = len(P); F = grid(n, 8, True); e = (n - 1) * 8; b.add((V, np.concatenate([F, [[0, 1, 2, 3], [0, 3, 4, 7], [7, 4, 5, 6], [e + 3, e + 2, e + 1, e], [e + 7, e + 4, e + 3, e], [e + 6, e + 5, e + 4, e + 7]]])), m_, rnd=rnd)
def build_wreck(c):
    q = np.random.default_rng(77); b = B("rnd", "h", "ph", "amp"); O = np.array([.36, .41, Z(.36, .41) + .012]); M = euler(.0, 0, np.pi + .88) @ euler(-.36, -.10, 0)      # leaning, bow to the left and a little towards us
    L, Hh, W_ = .44, .150, .085
    def sec(u, v_):                                                # u along the ship -1..1 (1 = bow), v 0 keel .. 1 rail
        w = W_ * np.clip(1 - np.abs(u) ** 3.2, 0, 1) ** .7 * (.12 + .88 * np.sin(np.clip(v_ * 1.25, 0, 1) * np.pi / 2) ** .8) * (1 - .10 * v_ ** 3); return np.array([u * L / 2 * (1 + .22 * v_ * (u > 0) + .06 * v_ * (u < 0)), w, Hh * (v_ * (1 + (.50 if u > 0 else .34) * u * u) + .07 * u * u)])
    T = lambda P: np.asarray(P, float) @ M.T + O
    vv = np.linspace(0, 1, 18)
    for i, u in enumerate(np.linspace(-.93, .93, 21)):             # ribs, some broken
        for s in (-1, 1):
            top = q.uniform(.80, 1.16); P = np.array([sec(u, v_) * (1, s, 1) for v_ in np.minimum(vv * top, 1.18)]); P = P + fbm(P * 40 + i, 2)[:, None] * .0015; plank(b, T(P), (M @ np.array([0, s, .2])), .0030, .0026, 0, q.random())
    plank(b, T([sec(u, 0) * (1, 0, 1) - (0, 0, .003) for u in np.linspace(-1, 1, 30)]), M @ np.array([0, 1, 0]), .0045, .0032, 0, .2)
    st = np.array([[L / 2 * (1 + .22 * v_) + .012 * v_ ** 2, 0, Hh * (v_ * 1.50 + .07)] for v_ in np.linspace(0, 1.12, 16)]); plank(b, T(st), M @ np.array([0, 1, 0]), .0042, .0034, 0, .3); st2 = st * (-1, 1, .95); plank(b, T(st2), M @ np.array([0, 1, 0]), .0042, .0034, 0, .3)
    for s in (-1, 1):                                              # planking, holes in it
        for v_ in np.arange(.05, 1.0, .068):
            u0 = -.97
            while u0 < .95:
                u1 = u0 + q.uniform(.45, 1.3); gone = q.random() < (.12 + .62 * max(v_ - .30, 0) if s > 0 else .30)
                if not gone: us = np.linspace(u0, min(u1, .97), 16); P = np.array([sec(u, v_) * (1, s, 1) for u in us]); P[:, 1] += s * .0042; P[-2:, 2] -= q.uniform(0, .004) * np.array([.4, 1]); plank(b, T(P), M @ np.array([0, s, .15]), .0050, .0011, 0, q.random())
                u0 = u1 + (.004 if not gone else 0)
    for u in np.linspace(-.6, .7, 8): 
        if q.random() < .75: w = sec(u, .86)[1]; plank(b, T([[u * L / 2, y, Hh * .86 - .002 * q.random()] for y in np.linspace(-w, w, 6)]), M @ np.array([0, 0, 1]), .0030, .0026, 0, q.random())
    for y in np.linspace(-.040, .040, 11):                         # what is left of the deck
        if q.random() < .5: a0 = q.uniform(-.5, .1); plank(b, T([[x * L / 2, y, Hh * .89] for x in np.linspace(a0, a0 + q.uniform(.3, .7), 8)]), M @ np.array([0, 0, 1]), .0034, .0008, 0, q.random())
    for x, h, br in ((.080, .335, .12), (-.085, .200, .1)):         # masts, one broken
        P = np.stack([x - .02 * np.linspace(0, 1, 20) ** 2, 0 * np.linspace(0, 1, 20), np.linspace(.01, h, 20)], -1); b.add(tub(T(P), np.linspace(.0046, .0028, 20), 10), 0, rnd=.4)
        if br: Y = np.linspace(-.095, .080, 14); b.add(tub(T(np.stack([x - .012 + 0 * Y, Y, h * .74 + .18 * Y], -1)), np.interp(Y, [-.095, 0, .08], [.0014, .0028, .0016]), 8), 0, rnd=.6)
    for k in range(7):                                             # shrouds that still hang
        a_ = T([.080 - .012, 0, .27]); e = T(sec(.52 - .07 * k, .98) * (1, -1 if k < 4 else 1, 1)); u = np.linspace(0, 1, 20); P = a_ + (e - a_) * u[:, None]; P[:, 2] -= np.sin(u * np.pi) * .012 * (k % 3); b.add(tub(P, .0007, 4), 1, rnd=.5)
    for k in range(34):                                            # weed hanging from it
        u, v_ = q.uniform(-.9, .95), q.uniform(.4, .95); s = -1 if q.random() < .7 else 1; p = T(sec(u, v_) * (1, s, 1)); L_ = q.uniform(.015, .05); s_ = np.linspace(0, 1, 14); w = np.linspace(-1, 1, 3); C = p + np.outer(s_, (0, 0, 1)) * L_ * .9 + np.stack([.004 * np.sin(s_ * 6 + k), .003 * np.cos(s_ * 5 + k), 0 * s_], -1); V = (C[:, None] + np.array([np.cos(k), np.sin(k), 0])[None, None] * (w[None, :, None] * (.0022 * np.sin(np.clip(s_ + .05, 0, 1) * np.pi) ** .5)[:, None, None])).reshape(-1, 3); b.add((V, grid(14, 3)), 2, rnd=q.random(), h=np.repeat(s_, 3), ph=p[0] * 5 + p[1] * 3, amp=.010)
    # anchor on the left, its chain goes up into the ice
    A0 = np.array([-.36, -.10, Z(-.36, -.10) + .030]); Ma = euler(.35, .55, .5) @ np.diag([1.0, 1, 1]); Ta = lambda P: np.asarray(P, float) @ Ma.T + A0
    b.add(tub(Ta([[0, 0, -.045], [0, 0, .045]]), [.0052, .0040], 12), 3); a = np.linspace(-1.15, 1.15, 24); b.add(tub(Ta(np.stack([.046 * np.sin(a), 0 * a, .012 - .057 * np.cos(a)], -1)), .0048 * (1.1 - .35 * np.abs(a)), 12), 3)
    for s in (-1, 1): p = np.array([s * .046 * np.sin(1.15), 0, .012 - .057 * np.cos(1.15)]); V, F = rbox((.0085, .0105, .0016), .0012, 5); b.add((Ta(V * np.interp(V[:, :1], [-.0085, .0085], [1, .55]) @ euler(0, -s * .95 + (0 if s > 0 else np.pi), 0).T + p), F), 3)
    b.add(tub(Ta([[0, -.036, .036], [0, .036, .036]]), .0034, 10), 3); 
    for s in (-1, 1): b.add((sph(.0050, 12, 8)[0] @ Ma.T + Ta([0, s * .036, .036]), sph(1, 12, 8)[1]), 3)
    V, F = tor(.0072, .0016, 22, 8, "y"); b.add((Ta(V + (0, 0, .0515)), F), 3); p0 = Ta([0, 0, .058]); xe, ye = -.455, .03; p1 = np.array([xe, ye, zq(xe, ye) + .012]); u = np.linspace(0, 1, 400); P = p0 + (p1 - p0) * u[:, None]; P[:, 2] -= .055 * np.sin(u * np.pi) * (1 - u * .5); P[:, 0] += .02 * np.sin(u * np.pi)
    d = np.append(0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))); n = int(d[-1] / .0078); a = np.linspace(0, 2 * np.pi, 16, endpoint=False)
    for i in range(n): 
        s0 = (i + .5) * d[-1] / n; p = np.array([np.interp(s0, d, P[:, k]) for k in range(3)]); t = unit(np.array([np.interp(s0 + .003, d, P[:, k]) for k in range(3)]) - np.array([np.interp(s0 - .003, d, P[:, k]) for k in range(3)])); Mf = frame(t, (i % 2) * np.pi / 2 + .3); C = np.stack([.0030 * np.cos(a), 0 * a, .0054 * np.sin(a)], -1); C = np.concatenate([C, C[:1]]); VF = tub(C, .00125, 6, False); b.add((VF[0] @ Mf.T + p, VF[1]), 3, rnd=q.random())
        if q.random() < .30: V, F = rock(500 + i, .0030, 10, 8, 2, .4); b.add((V + p + q.normal(size=3) * .0015, F), 4)
    n = N("wreck wood"); P = n("TexCoord").outputs["Object"]; r = attr(n, "rnd"); f = noise(n, P, 38, 6, .65); cc = mixc(n, (f * 1.2 + r * .5 - .4).clamp(), (.045, .040, .028), (.36, .29, .19)); cc = mixc(n, (f - r * .15).ss(.50, .62), cc, (.07, .12, .05)); wood = wet(n, n("BsdfPrincipled", None, Base_Color=tinted(n, cc), Roughness=.8, Normal=bump(n, f, .8, .003)))
    n = N("rusty iron"); P = n("TexCoord").outputs["Object"]; f = noise(n, P, 70, 7, .68); cc = n.ramp(f, [(.32, (.030, .022, .018)), (.50, (.17, .070, .028)), (.62, (.38, .16, .055)), (.72, (.30, .27, .20))]); iron = wet(n, n("BsdfPrincipled", None, Base_Color=tinted(n, cc), Roughness=.8, Normal=bump(n, f, .9, .0015)))
    o = b.build("wreck and anchor", c, [wood, plain("shroud", (.10, .085, .055), .9), soft("wreck weed", (.05, .13, .03), (.14, .26, .05), .4, .4), iron, plain("mussels", (.045, .05, .075), .3)]); G_["sway"].on(o)
def lantern_mat():
    n = N("diver lantern glass"); k = X(n.t, n("LightPath").outputs["Is Camera Ray"]); return wet(n, n("Emission", None, Color=(1.0, .42, .10), Strength=k * -116.0 + 120.0))
def build_diver(c):
    """walks slowly along the wreck, seen from behind, bubbles from the helmet are in fx"""
    b = B("leg", "sd"); 
    def limb(P, r, m_=0, leg=0.0, sd=0.0): b.add(tub(P, r, 14), m_, leg=leg, sd=sd)
    V, F = rev([(.70, .001), (.72, .15), (.80, .185), (.95, .20), (1.12, .215), (1.28, .215), (1.38, .17), (1.42, .10)], 26, "z"); b.add((V * (1, .78, 1), F), 0)
    V, F = rev([(1.36, .10), (1.36, .20), (1.40, .215), (1.44, .19), (1.46, .12)], 26, "z"); b.add((V * (1, .85, 1), F), 1); b.add((sph((.165, .165, .175), 26, 18)[0] + (0, 0, 1.60), sph(1, 26, 18)[1]), 1)
    for a in (0, 1.57, -1.57): V, F = rev([(.150, .062), (.176, .060), (.176, .045), (.162, .043)], 18, "y"); b.add((V @ euler(0, 0, a).T + (0, 0, 1.62), F), 1)
    V, F = rbox((.13, .075, .20), .03, 6); b.add((V + (0, -.22, 1.14), F), 1)
    for s in (-1, 1):
        h = np.linspace(0, 1, 12); P = np.stack([s * (.10 + .03 * h), .02 * np.sin(h * 3), .82 - .72 * h], -1); limb(P, np.interp(h, [0, .5, .55, 1], [.105, .085, .080, .070]), 0, np.append(np.repeat(h, 14), [0, 1]), s); V, F = rbox((.062, .14, .055), .03, 6); b.add((V + (s * .13, .05, .055), F), 2, leg=1, sd=s)
        ar = np.array([[s * .19, 0, 1.31], [s * .29, .03, 1.10], [s * .31, .16 + .10 * (s > 0), .98 + .06 * (s > 0)]]); limb(np.stack([np.interp(np.linspace(0, 2, 12), range(3), ar[:, k]) for k in range(3)], -1), np.linspace(.070, .050, 12)); b.add((sph(.055, 12, 8)[0] + ar[2], sph(1, 12, 8)[1]), 0)
    u = np.linspace(0, 1, 60); P = np.stack([.05 + .10 * np.sin(u * 5), -.28 - 1.2 * u, 1.40 + 1.8 * u ** 1.3 + .10 * np.sin(u * 9)], -1); b.add(tub(P, .016, 6), 2)
    lp = np.array([.31, .27, .84]); V, F = rev([(-.10, .001), (-.10, .055), (-.08, .060), (-.08, .045), (.06, .045), (.06, .060), (.09, .040), (.10, .001)], 14, "z"); b.add((V * (1.05, 1.05, 1) + lp, F), 1); b.add((sph((.050, .050, .070), 14, 10)[0] + lp - (0, 0, .01), sph(1, 14, 10)[1]), 3); b.add(tub(np.array([lp + (0, 0, .09), lp + (0, 0, .15)]), .010, 6), 1)
    o = b.build("diver", c, [plain("diving suit", (.46, .36, .22), .85), G_["brass"], plain("lead shoes", (.06, .06, .06), .6), lantern_mat()]); bpy.data.materials['diver lantern glass'].cycles.emission_sampling = 'FRONT'; o.scale = (.042,) * 3; o.rotation_mode = "XYZ"
    g = GN("walk"); leg, sd = g.attr("leg"), g.attr("sd"); t = g.time; st = (t * 2.1).sin() * sd; g.offset(0.0, leg * leg * st * .16, leg * (st * -1.0 + .15).max(0.0) * .10); g.on(o)
    T = np.arange(-2, 56.5, .25)
    for t in T: s = 1 - np.exp(-(t + 2) / 12); x = .015 + .10 * s; y = .19 + .02 * s; o.location = (x, y, Z(x, y) + .002 + .0010 * abs(np.sin(t * 2.1))); o.rotation_euler = (-.10, .03 * np.sin(t * 2.1), -1.25 + .1 * np.sin(t * .4)); o.keyframe_insert("location", frame=float(t * FPS)); o.keyframe_insert("rotation_euler", frame=float(t * FPS))
