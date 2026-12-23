"""World 2, the Brass Clockwork: a town living inside a watch movement.
Five log-spiral arms of wheels, each wheel a copy of the last at 1/1.45 of the size and joined to it by a steel pinion, all driven
from the 140-tooth centre wheel round the platform. Everything moves one tooth per beat. Round the back stand tiers of upright wheelwork."""
from w2_hero import *
from w2_case import case, hanger
Q, PHI, AR, N0, NP_, N2 = 1.45, math.radians(25), 48 / 188, 48, 8, 36      # size step, turn per step, wheel radius / r, teeth: wheel, pinion, side wheel
R0, TH0, BB = .34, math.radians(-96), math.log(1.45) / math.radians(25)
U = 1.45                                                                    # size of houses and people on a wheel of radius 1
HW = dict(m0=.154, m1=.129, m2=.184, g0=.114, g1=.134, g2=.104, t0=.124, t1=.110, t2=.112, t3=.116, s0=.244, s1=.184, k0=.134, k1=.114)
T0 = math.radians(31)                                                       # the free lane between two arms: a spiral avenue
fz = lambda r: -.30 - .10 * np.asarray(r, float)
pol = lambda r, a, z=0.0: np.array([r * math.cos(a), r * math.sin(a), z])
def settle(x): return 1 - math.exp(-11 * x) * (math.cos(12 * x) + 11 / 12 * math.sin(12 * x))     # a quick tick with one small rebound; never half a tooth in one frame, or wheels seem to run backwards
ROOFS = dict(slate=.15, green=.46, copper=.71, tile=.86, lead=.96)            # places in the roof palette
HOMES = ['m0', 'm1', 'm2', 'g0', 'g1', 'g2', 'k0', 'm2', 'g1'] * 3 + ['s0', 's1', 'k1', 't0', 't1', 't2', 't3']      # about one tower in nine houses
def palette(rng):
    """Two roofs for one town: most houses take the first. The small offset picks the run of wall colours."""
    k = list(ROOFS.values()); a, b = rng.choice(5, 2, replace=False, p=(.30, .25, .15, .18, .12)); o = rng.uniform(-.03, .03); return lambda: float(k[a if rng.random() < .78 else b] + o)
def ticks(beats): b = math.floor(beats + 1e-6); return b + settle(beats - b)

def build():
    W = World(1, 'Brass clockwork', horizon='59636c', haze_len=45, haze_max=.33, sky='clear', sky_rot=math.radians(-146), sky_strength=.64, sky_tint=(1.0, .97, .93),
              sun_dir=(50, -65), sun=(1, .89, .73), sun_w=10.0, aperture=.0045, exposure=.30)
    make_mats(W); rng = np.random.default_rng(202); parts, HN, PN = library(W); kit = Kit(W, 'town', parts); SP = []      # SP: (object, base turn, turn per beat)
    cache = {}
    def wheel_me(N, st, m, sp=None):
        k = (N, st, m, sp)
        if k not in cache: cache[k] = wheel(N, st, m, sp).obj(W, f'wheel_{N}_{st}_{m}_{sp}', proto=True).data
        return cache[k]
    def place(me, name, loc, scale, rate=0.0, turn=0.0, rot=None):
        """Object at loc; rot (3x3) orients it, turn/rate spin it about its own axis."""
        ob = bpy.data.objects.new(f'W2_{name}', me); W.link(ob); ob.scale = (scale,) * 3; ob.location = loc
        if rot is not None: ob.rotation_mode = 'QUATERNION'; W.orient[ob.name] = Matrix(np.asarray(rot).tolist()).to_quaternion()
        SP.append((ob, turn, rate)); return ob
    W.orient = {}
    # ------------------------------------------------ the floor
    nr, nt = 220, 240; r = .28 * (39.6 / .28) ** (np.arange(nr + 1) / nr); th = np.arange(nt) * TAU / nt; A, B = np.meshgrid(r, th, indexing='ij'); V = np.stack([A * np.cos(B), A * np.sin(B), fz(A)], -1).reshape(-1, 3); V *= np.minimum(1, 39.7 / np.linalg.norm(V, axis=1))[:, None]
    i, j = np.meshgrid(np.arange(nr), np.arange(nt), indexing='ij'); i, j = i.ravel(), j.ravel(); j2 = (j + 1) % nt; W.mesh('floor', V, np.c_[i * nt + j, (i + 1) * nt + j, (i + 1) * nt + j2, i * nt + j2], [W.M['floor']], smooth=True)
    # ------------------------------------------------ the going train
    p = AR * NP_ / N0; D = abs(1 - Q * np.exp(1j * PHI)); ra, rb = AR + p, Q * (AR + p); u = (Q * np.exp(1j * PHI) - 1) / D; x = (ra ** 2 - rb ** 2 + D ** 2) / (2 * D); s1 = 1 + u * (x + 1j * math.sqrt(ra ** 2 - x ** 2)); R2 = N2 * AR / N0; s2 = 1 + AR + R2
    ba, bb = np.angle(s1 - 1), np.angle(s1 - Q * np.exp(1j * PHI)); pin = G()
    tooth_band(pin, NP_, -.0660, -.0380, .02, 'steel_c', 'steel_p', 'steel_p', .0016, PINION, mesh_phase(0, N0, ba, NP_), p); tooth_band(pin, NP_, -.1020, -.0700, .02, 'steel_c', 'steel_p', 'steel_p', .0022, PINION, mesh_phase(PHI, N0, bb, NP_), p * Q)
    pin.lathe([('steel_c', [(.030, -.0380), (.030, -.0340)]), ('steel_c', [(.030, -.0340), (.008, -.0340)]), ('steel_p', [(.013, -.0340), (.011, -.018)]), ('gold_p', [(.016, -.030), (.018, -.028), (.016, -.026)]), ('steel_p', [(.011, -.018), (0, -.016)])], None, 20); pin = pin.obj(W, 'pinion', proto=True).data
    arb = arbor().obj(W, 'arbor', proto=True).data; STY = [('barrel', 'brass', None), ('s5', 'brass', 'steel'), ('barrel', 'bronze', None), ('a4', 'rose', 'nickel'), ('c6', 'nickel', 'brass'), ('s5', 'rose', None), ('barrel', 'nickel', None), ('a4', 'brass', None), ('s5', 'steel', 'brass'), ('c6', 'brass', 'bronze'), ('spring', 'brass', None), ('spring', 'nickel', None)]
    TXT = ['FIFTEEN JEWELS', 'ADJUSTED', 'WORLD No. 2', 'FIVE ARMS', 'REGULATED', 'OIL HERE']; cocks = {m: bridge(0, text=t, metal=m, swan=s).obj(W, f'cock_{m}', proto=True).data for m, t, s in (('nickel', TXT[0], False), ('brass', TXT[1], True), ('steel', TXT[4], False), ('gun', TXT[5], True))}
    circles = []; wheels = []; cam = np.array([math.sin(math.radians(16)), -math.cos(math.radians(16))])
    BAL = {(a_, k) for k in range(1, 12) for a_ in range(5) if (a_, k) in ((0, 2), (4, 2), (0, 5), (4, 5), (1, 8), (0, 8), (4, 8), (3, 5))}
    ob = center_wheel(W); SP.append((ob, mesh_phase(TH0 + PHI, N0, TH0 + PHI + PI, 140), -TAU / 140)); ob.location = (0, 0, -.3395)
    for arm_ in range(5):
        for k in range(1, 13):
            rk = R0 * Q ** k; a = TH0 + arm_ * TAU / 5 + k * PHI; c = pol(rk, a); sc = AR * rk; z = float(fz(rk)) + .12 * sc
            if rk * (1 + AR) > 38.6: continue
            st = STY[int(rng.integers(len(STY)))] if k > 1 else STY[(arm_ * 3) % 10]; w = place(wheel_me(N0, *st), f'w{arm_}_{k}', (c[0], c[1], z), sc, TAU / N0, a); place(arb, f'a{arm_}_{k}', (c[0], c[1], z - .10 * sc), sc, TAU / N0, a); circles.append((c[0], c[1], sc * 1.05)); wheels.append((w, st[0], rk, a, sc, k, arm_))
            e = np.exp(1j * a) * rk; pc = e * s1
            if abs(pc) * 1.1 < 38.8: place(pin, f'p{arm_}_{k}', (pc.real, pc.imag, -.30), rk, -TAU / NP_, a); circles.append((pc.real, pc.imag, p * Q * rk * 1.35))
            sw = e * s2; rs = abs(sw); r2 = R2 * rk
            if rs + r2 < 38.3:
                if (arm_, k) in BAL: wheels.append((None, 'balance', rs, a, r2, k, arm_)); circles.append((sw.real, sw.imag, r2 * 1.05)); continue
                st = STY[int(rng.integers(len(STY)))]; zz = z + .10 * sc - .10 * r2; w = place(wheel_me(N2, *st), f's{arm_}_{k}', (sw.real, sw.imag, zz), r2, -TAU / N2, mesh_phase(a, N0, a, N2)); place(arb, f'b{arm_}_{k}', (sw.real, sw.imag, zz - .10 * r2), r2, -TAU / N2); circles.append((sw.real, sw.imag, r2 * 1.06)); wheels.append((w, st[0], rs, a, r2, k + .5, arm_))
    # ------------------------------------------------ towns on the wheels, cocks over some of them
    npc = len(PN)
    def town(bag, st, mode):
        """Streets on a wheel (pitch radius 1). mode: row = terraces of houses, tram = a track round the rim, works = yards and cranes."""
        T = T_; HM = HOMES; flat = ['m2', 'g1', 's1', 's0', 'm0', 'g0', 'm2', 'g1']; pal = palette(rng)
        def row(r, z, names, n, fill, face=1, s=U, ph=None):
            """n terraces on a ring of radius r, each filling that share of its part of the ring, with open street between them."""
            ph = rng.uniform(0, TAU) if ph is None else ph
            for j in range(n):
                t = ph + j * TAU / n; end = t + TAU / n * fill * rng.uniform(.75, 1.15)
                while True:
                    h = names[rng.integers(len(names))]; w = HW[h] * s; q_ = t + w / 2 / r; t += (w + .004) / r
                    if t > end: break
                    bag(h, pol(r, q_, z), np.array([1, 1, rng.uniform(.88, 1.18)]) * s, q_ - PI / 2 + (0 if face > 0 else PI), pal())
            return ph
        lit = lambda r, n, z, o=0.0: [bag('lamp', pol(r, (j + o) * TAU / n, z), U, 0) for j in range(n)]
        def folk(r0, r1, z, n):
            for _ in range(n): t = rng.uniform(0, TAU); bag(PN[rng.integers(npc)], pol(rng.uniform(r0, r1), t, z), U * rng.uniform(.95, 1.1), rng.uniform(0, TAU))
        props = ['barrel', 'barrel2', 'crates', 'crates2', 'cart', 'gauge', 'wash0', 'wash1', 'wash2', 'spare0']
        def stuff(r0, r1, z, n, names=props):
            for _ in range(n): t = rng.uniform(0, TAU); bag(names[rng.integers(len(names))], pol(rng.uniform(r0, r1), t, z), U, t + PI / 2 + rng.uniform(-.2, .2))
        for j in range(16): bag('railo', (0, 0, T), 1.0, j * TAU / 16)
        for j in range(5): t = (j + rng.uniform(.2, .8)) * TAU / 5; bag(('p3', 'p11')[j % 2], pol(.948, t, T), U, t)
        if mode == 'row': ph = row(.815, T, flat if st != 'barrel' else HM, 3 if st == 'barrel' else 2, .62); folk(.72, .90, T, 9); lit(.712, 5, T, .3); stuff(.74, .88, T, 4)
        elif mode == 'tram':
            bag('track', (0, 0, T), 1.0, 0); folk(.80, .90, T, 11); lit(.885, 5, T, .3); stuff(.83, .89, T, 6)
            for j in range(3): bag(f'tram{j}', pol(.74, (j + rng.uniform(0, .6)) * TAU / 3, T + .006), 1.25, (j) * TAU / 3)
        else: folk(.74, .90, T, 12); stuff(.76, .88, T, 8, ['spare0', 'spare1', 'crates', 'crates2', 'barrel', 'cart', 'pipes']); lit(.885, 4, T, .3); [bag('crane', pol(.82, (j + rng.uniform(0, .6)) * TAU / 3, T), U, rng.uniform(0, TAU)) for j in range(3)]; [bag('s0', pol(.80, t, T), U * .95, t - PI / 2, pal()) for t in (.4, .75, 2.9)]
        if st == 'barrel':
            z = T + .014; [bag('raili', (0, 0, z), 1.0, j * TAU / 16) for j in range(16)]; row(.530, z, HM, 2, .58); folk(.40, .66, z, 10); lit(.665, 4, z, .6); stuff(.38, .46, z, 4); z = T + .028; bag(('t2', 't0', 'k1', 's1', 't3')[int(rng.integers(5))], pol(.20, 2.2, z), U, .6, pal()); folk(.20, .30, z, 4)
            bag(('stack0', 'stack1')[int(rng.integers(2))], pol(.44, rng.uniform(0, TAU), T + .014), (1.0, 1.0, rng.uniform(.6, .95)), 0)
        elif st == 'spring': z = T + .012; bag(('t0', 't3', 't1')[int(rng.integers(3))], pol(.185, 1.0, z), U * .9, 0, pal()); folk(.17, .25, z, 5); lit(.245, 4, z); [bag('raili', (0, 0, T), 1.035, j * TAU / 16) for j in range(16)]
        elif st == 'c6': z = T + .016; bag(('t2', 'k1', 'm1', 't3')[int(rng.integers(4))], pol(.165, 1.1, z), U * .95, .4, pal()); bag('g1', pol(.170, 3.9, z), U * .85, 2.3, pal()); [bag('raili', (0, 0, T), 1.04, j * TAU / 16) for j in range(16)]; folk(.21, .26, T - .012, 3); [bag('jewel', pol(.68, (j + .5) * TAU / 6, T - .012), .8, 0) for j in range(6)]
        else: [bag('railm', (0, 0, T), 1.04 if st == 's5' else 1.09, j * TAU / 16) for j in range(16)]; z = T + .012; bag(('t0', 't1', 'k1', 'm1', 't2', 't3', 'm0')[int(rng.integers(7))], pol(.185, 1.0, z), U, 0, pal()); bag('g1', pol(.185, 3.1, z), U * .85, 1.5, pal()); folk(.18, .25, z, 4); lit(.245, 4, z)
    for n_, (w, st, rr, a, sc, k, arm_) in enumerate(wheels):
        if st == 'balance': continue
        c = pol(rr, a) if w is None else np.array(w.location); back = math.sin(a) > .2
        covered = (n_ * 7 + arm_) % 5 == 1 and not back; calm = (int(2 * k) * 3 + arm_ * 2) % 7 in ((0, 3) if k >= 8 else (0,))          # calm: bare polished wheel, so the eye can rest
        if covered:          # a plain wheel under a cock: the watch itself
            b = Bag(); [b('railo', (0, 0, T_), 1.0, j * TAU / 16) for j in range(16)]; [b(('p3', 'p11', 'p1', 'p6')[j % 4], pol(.945 if j % 4 < 2 else .80, j * TAU / 11 + .2, T_), U, j * TAU / 11 + .2) for j in range(7)]; [b('lamp', pol(.88, j * TAU / 4, T_), U, 0) for j in range(4)]; b.place(kit, f'town{n_}', w)
            m = ('nickel', 'brass', 'steel', 'gun')[n_ % 4]; ang = min((a + d for d in np.radians(np.arange(0, 360, 10))), key=lambda t: sum(max(0, cr + .20 * sc - math.hypot(c[0] - 1.32 * sc * math.cos(t) - cx, c[1] - 1.32 * sc * math.sin(t) - cy)) for cx, cy, cr in circles)); zb = c[2] + .46 * sc; o = bpy.data.objects.new(f'W2_cock{n_}', cocks[m]); W.link(o); o.location = (c[0], c[1], zb); o.scale = (sc,) * 3; o.rotation_euler = (0, 0, ang); circles.append((c[0] - 1.32 * sc * math.cos(ang), c[1] - 1.32 * sc * math.sin(ang), .2 * sc))
        elif calm:
            b = Bag(); [b('railo', (0, 0, T_), 1.0, j * TAU / 16) for j in range(16)]; [b(PN[int(rng.integers(npc))], pol(rng.uniform(.72, .94), rng.uniform(0, TAU), T_), U, rng.uniform(0, TAU)) for j in range(6)]; [b('lamp', pol(.885, (j + .2) * TAU / 3, T_), U, 0) for j in range(3)]; b('cart', pol(.80, rng.uniform(0, TAU), T_), U, rng.uniform(0, TAU)); b.place(kit, f'town{n_}', w)
        else: b = Bag(); town(b, st, 'tram' if st == 'spring' else ('row', 'row', 'tram', 'row', 'works')[int(rng.integers(5))]); b.place(kit, f'town{n_}', w)
    # ------------------------------------------------ balance, hairspring, pallet and escape wheel
    bal, esc, pal = (f.obj(W, n, proto=True).data for f, n in ((balance(), 'balance'), (escape_wheel(), 'escape'), (pallet(), 'pallet'))); ck = bridge(0, L=1.22, text='FAST       SLOW', metal='nickel', swan=True).obj(W, 'balance_cock', proto=True).data; W.swing, W.springs, W.forks = [], [], []
    for w, st, rr, a, sc, k, arm_ in wheels:
        if st != 'balance': continue
        c = pol(rr, a); z0 = float(fz(rr)); o = bpy.data.objects.new(f'W2_bal{arm_}{k}', bal); W.link(o); o.scale = (sc * .98,) * 3; o.location = (c[0], c[1], z0 + .30 * sc); W.swing.append(o)
        n_ = 420; s_ = np.linspace(0, 1, n_); me = bpy.data.meshes.new('W2_hair'); F = np.array([[i * 4 + j_, i * 4 + (j_ + 1) % 4, i * 4 + 4 + (j_ + 1) % 4, i * 4 + 4 + j_] for i in range(n_ - 1) for j_ in range(4)]); h = W.mesh(f'hair{arm_}{k}', np.zeros((n_ * 4, 3)), F, [W.M['blue_p']], smooth=True); h.location = (c[0], c[1], z0 + .30 * sc); h.scale = (sc,) * 3; W.springs.append((h, s_))
        ang = a + PI + (1.15 if arm_ % 2 else -1.15); o = bpy.data.objects.new(f'W2_bcock{arm_}{k}', ck); W.link(o); o.location = (c[0], c[1], z0 + .66 * sc); o.scale = (sc * .95,) * 3; o.rotation_euler = (0, 0, ang)
        for q_ in np.arange(0, TAU, .02):          # the escape wheel goes where there is room beside the balance
            e = c + pol(sc * 1.62, q_);
            if all(math.hypot(e[0] - cx, e[1] - cy) > cr + sc * .40 for cx, cy, cr in circles): break
        else: q_ = a + PI / 2; e = c + pol(sc * 1.45, q_)
        ze = float(fz(np.hypot(*e[:2]))); place(esc, f'esc{arm_}{k}', (e[0], e[1], ze + .22 * sc), sc * .42, -TAU / 16, q_ + PI); f_ = c + pol(sc * 1.08, q_); o = bpy.data.objects.new(f'W2_fork{arm_}{k}', pal); W.link(o); o.location = (f_[0], f_[1], z0 + .215 * sc); o.scale = (sc * .30,) * 3; W.forks.append((o, q_ + PI)); circles.append((e[0], e[1], .46 * sc))
    # ------------------------------------------------ tiers of upright wheelwork round the back
    walls(W, kit, place, wheel_me, rng, circles); r2_ = np.random.default_rng(77); case(W, place, wheel_me, r2_); hanger(W, kit, r2_, PN, U)
    # the rest of the movement hangs above and behind the camera: only its turning shadows are seen
    to_sun = -np.array([-math.sin(math.radians(-65)) * math.sin(math.radians(50)), math.cos(math.radians(-65)) * math.sin(math.radians(50)), -math.cos(math.radians(50))])
    for j, (r_, az_, ro_, N_, st_) in enumerate(((1.15, 232, .50, 48, 's5'), (1.75, 318, .46, 48, 'a4'), (2.9, 246, .50, 60, 'a4'), (4.1, 322, .44, 48, 's5'), (6.2, 238, .52, 60, 's5'), (8.8, 312, .42, 48, 'c6'), (12.5, 252, .50, 72, 'a4'), (17.5, 300, .42, 60, 's5'), (19.0, 222, .48, 72, 's5'))):
        f_ = pol(r_, math.radians(az_), float(fz(r_))) + to_sun * r_ * (.8 if r_ > 18 else 1.5); o = place(wheel_me(N_, st_, 'bronze'), f'shade{j}', f_, r_ * ro_, TAU / N_ * (-1) ** j, 0.0, facing(to_sun * [.5, .5, 1])); o.visible_camera = o.visible_glossy = o.visible_diffuse = o.visible_transmission = False
    # the toothed rim of the case, out of sight towards the sun, puts the far wall and the floor below it in shadow
    e1 = np.array([-to_sun[1], to_sun[0], 0]); e1 = e1 / np.linalg.norm(e1); e2 = np.cross(to_sun, e1); e2 *= np.sign(e2[2]); nn, tt = np.array([-.418, .908]), np.array([.908, .418]); hh, RR = 10.2, 34.6; ed = math.sqrt(RR ** 2 - hh ** 2); P = []
    for j in range(int(2 * ed / 1.9)): P += [nn * (hh - d) + tt * (-ed + (j + f) * 1.9) for f, d in ((0, 0), (.24, 0), (.36, 1.0), (.64, 1.0), (.76, 0))]
    b0 = math.atan2(hh, ed); P += [nn * RR * math.sin(q) + tt * RR * math.cos(q) for q in np.linspace(b0, PI - b0, 40)]; P = np.array(P); o = W.mesh('rim_shade', to_sun * 18 + P[:, :1] * e1 + P[:, 1:] * e2, [np.arange(len(P))], [W.M['iron']]); o.visible_camera = o.visible_glossy = o.visible_diffuse = o.visible_transmission = False
    # ------------------------------------------------ spiral avenues with trams, and the quarters between the wheels
    avenues(W, kit, rng, HN, PN); quarters(W, kit, rng, HN, PN, circles)
    bag = Bag(); dropper(W); platform(W); stand(W, bag); bag.place(kit, 'crew'); air(W, rng)
    # ------------------------------------------------ what moves
    n_ = 420; s_ = np.linspace(0, 1, n_)
    def tick(fr, u):
        T = ticks(fr['beats'])
        for ob, t0, rate in SP:
            an = t0 + rate * T; q = W.orient.get(ob.name)
            if q is None: ob.rotation_euler = (0, 0, an)
            else: ob.rotation_quaternion = q @ mathutils.Quaternion((0, 0, 1), an)
        sw = 1.35 * math.sin(PI * fr['beats'])
        for o in W.swing: o.rotation_euler = (0, 0, sw)
        for h, s in W.springs:
            an = 8 * TAU * s + sw * (1 - s); rr = .10 + .60 * s + .012 * sw * np.sin(s * PI); C = np.c_[rr * np.cos(an), rr * np.sin(an), np.full(n_, .235)]; t = np.c_[-np.sin(an), np.cos(an)]; o_ = np.c_[np.cos(an), np.sin(an)] * .0034
            V = np.stack([np.c_[C[:, :2] + o_, C[:, 2] - .022], np.c_[C[:, :2] + o_, C[:, 2] + .022], np.c_[C[:, :2] - o_, C[:, 2] + .022], np.c_[C[:, :2] - o_, C[:, 2] - .022]], 1).reshape(-1, 3); h.data.vertices.foreach_set('co', V.astype('f4').ravel()); h.data.update()
        b = math.floor(fr['beats'] + 1e-6); y = settle(min(1, (fr['beats'] - b) * 1.4)); side = (1 if b % 2 else -1); ang = .16 * (-side + 2 * side * y)
        for o, a0 in W.forks: o.rotation_euler = (0, 0, a0 + ang)
        for v in W.v_glow: v.outputs[0].default_value = 1 + .25 * fr['beat']
        for v in W.v_time: v.outputs[0].default_value = fr['t']
        W.run_trams(fr['t'])
        s = W.root.scale[0]; near_ = float(ss(.12, .31, u)); W.pool.data.energy = 4 * PI * 625 * 9.5 * (1 - near_) * s * s; W.pool.data.shadow_soft_size = .10 * s
        for v in W.v_beam: v.outputs[0].default_value = 1 - near_
        for v in W.v_sc: v.outputs[0].default_value = s
        W.v_off.outputs[0].default_value = W.v_off.outputs[0].default_value + .8 * R * s if s < .5 else .8 * R * math.exp(-u * LN)          # haze starts near the middle of the view, not at the lens
    W.tick.append(tick); W.spin = SP
    if os.environ.get('W2_CHECK'): import w2_check; tick(FR[315], .4); w2_check.run(W); w2_check.motion(W, tick)
    return W

# ==================================================================== the wall
PANELS = [  # each: list of (parent, teeth, direction in degrees, metal, style, layer)
    [(None, 72, (-.10, .50), 'brass', 's5', 0), (0, 36, 24, 'rose', 'a4', 0), (1, 30, -78, 'steel', 'c6', 0), (0, 24, 196, 'nickel', 'rim', 0), (0, 30, 138, 'bronze', 'a4', 0), (2, 24, -38, 'brass', 'barrel', 0), (3, 18, 250, 'steel', 'rim', 0), (1, 18, 88, 'brass', 'rim', 0)],
    [(None, 60, (.17, .47), 'rose', 'a4', 0), (0, 48, 163, 'brass', 's5', 0), (1, 24, 215, 'steel', 'a4', 0), (0, 24, 52, 'nickel', 'c6', 0), (1, 24, 100, 'brass', 'barrel', 0), (0, 18, -60, 'steel', 'rim', 0), (0, 18, 108, 'bronze', 'rim', 0)],
    [(None, 48, (-.24, .50), 'nickel', 'c6', 0), (0, 72, 6, 'brass', 'a4', 0), (1, 18, 78, 'steel', 'rim', 0), (0, 24, 120, 'rose', 'a4', 0), (0, 30, 262, 'bronze', 's5', 0), (1, 24, -70, 'nickel', 'barrel', 0)]]
MW = .0070                     # module of the wall wheels for a tier at distance 1
def wall_frame(var, axles):
    """Frame of one wall panel, unit distance, seen from the centre: x to the right, z up, y towards the viewer. Deck at z = .20, in front of the wheels."""
    g = G(); hw = .53; dy = .063
    g.box((0, .055 + dy, .185), (2 * hw, .165, .020), 'bronze_s', bev=.003); g.box((0, .1385 + dy, .180), (2 * hw, .006, .030), 'brass_s'); g.box((0, .055 + dy, .205), (2 * hw, .150, .0015), 'gun_r'); [g.ball((x, .1420 + dy, .195), .0028, 'bronze_s', 6) for x in np.linspace(-.51, .51, 52)]
    railing(g, np.c_[np.linspace(-hw, hw, 60), np.full(60, .132 + dy), np.full(60, .2065)], .012, 'brass_s', 1, .0008)
    for x in (-.50, -.25, 0, .25, .50):       # pillars turned like the pillars of a watch
        g.lathe([('steel_p', [(.026, 0), (.026, .010)]), ('brass_p', [(.026, .010), (.018, .018), (.022, .026), (.018, .034)]), ('steel_c', [(.0130, .034), (.0115, .145)]), ('brass_p', [(.0115, .145), (.019, .152), (.015, .160), (.024, .172), (.024, .182)])], None, 20, (x, .075 + dy, 0))
    for x0 in (-.50, -.25, 0, .25):           # arches under the deck
        a = np.linspace(0, PI, 15); P = np.r_[[[.245, .055], [.005, .055]], np.c_[.125 - .108 * np.cos(a), .052 * np.sin(a) - .012][:, :]]; g.plate(P, 0, .014, 'bronze_s', .002, 'brass_p', loc=(x0, .118 + dy, .130), rot=rx(PI / 2))
    for x in (-.50, .50): g.box((x, -.035, .19), (.036, .030, .60), 'gun_s', bev=.004); [g.box((x, -.018, z), (.030, .006, .010), 'brass_s') for z in np.linspace(.24, .76, 9)]; [screw(g, (x, -.015, z), .0065, ang=z * 40, rot=rx(-PI / 2)) for z in np.linspace(.27, .73, 8)]
    for z in (.785, .335 if var % 2 else .62): g.box((0, -.040, z), (1.02, .022, .034), 'gun_s', bev=.004); [g.ball((x, -.028, z + .017), .0034, 'bronze_s', 6) for x in np.linspace(-.47, .47, 40)]
    for x0, x1, z0, z1 in ((-.48, 0, .21, .785), (0, .48, .785, .21), (-.48, 0, .785, .40), (0, .48, .40, .785)): g.tube([(x0, -.050, z0), (x1, -.050, z1)], .0075, 'iron', 6)
    link = [(a, b) for a, b in zip(axles[:-1], axles[1:])]                                                  # striped bridges that carry the arbors
    for (a, b) in link:
        a, b = np.array(a[:2]), np.array(b[:2]); d = b - a; L = np.linalg.norm(d); t = np.linspace(0, 1, 18); e = .040; path = a + (t[:, None] * (L + 2 * e) - e) * d / L; s = t * (L + 2 * e) - e; h = .026 - .008 * np.sin(np.clip(s / L, 0, 1) * PI); h = np.where(s < 0, np.sqrt(np.maximum(0, e * e - s * s)) * .68 + .001, h); h = np.where(s > L, np.sqrt(np.maximum(0, e * e - (s - L) ** 2)) * .68 + .001, h)
        P = arm(path, h); g.plate(P * [-1, 1] if False else P, 0, .012, ('nickel_g', 'brass_g', 'rose_g')[var % 3], .003, 'gold_p' if var % 3 == 0 else 'steel_p', loc=(0, -.016, 0), rot=np.array([[1, 0, 0], [0, 0, 1], [0, 1, 0]]).astype(float) @ np.diag([1, 1, 1]))
    for x, z, R_ in axles: g.cyl((x, -.030, z), .010, .080, 'steel_p', 12, rot=rx(-PI / 2)); jewel(g, (x, .0445, z), .0095 if R_ < .15 else .0130, rot=rx(-PI / 2))
    for x in (-.40, -.13, .13, .40): g.tube([(x, .000, .79), (x, .02, .84), (x, .05, .845)], .003, 'iron', 5); g.ball((x, .055, .838), .0055, 'lamp', 8)
    g.box((0, -.02, .819), (1.04, .075, .008), 'brass_s', bev=.002); railing(g, np.c_[np.linspace(-.52, .52, 50), np.full(50, .014), np.full(50, .827)], .013, 'brass_s', 1, .0009); return g
def walls(W, kit, place, wheel_me, rng, circles):
    tiers = [1.62, 2.98, 5.45, 10.0, 18.3, 31.5]; frames = []; W.mesh_pairs = []
    for var, spec in enumerate(PANELS):
        ax = []
        for par, N, d, m, st, l in spec:
            R_ = N * MW / 2; c = np.array(d, float) if par is None else np.array(ax[par][:2]) + (ax[par][2] + R_) * np.array([math.cos(math.radians(d)), math.sin(math.radians(d))]); ax.append((c[0], c[1], R_))
        frames.append((wall_frame(var, ax).obj(W, f'wall{var}', proto=True).data, ax, spec))
    for ti, rw in enumerate(tiers):
        bag = Bag()
        for pi_, off in enumerate((-55, 0, 55) if ti < 5 else (-77, -38.5, 0, 38.5, 77)):
            a = math.radians(100 + (7 if ti % 2 else -7) + off); me, ax, spec = frames[(ti + pi_ * 2) % 3]; c = pol(rw, a, float(fz(rw))); X = np.array([math.sin(a), -math.cos(a), 0]); Y = np.array([-math.cos(a), -math.sin(a), 0]); 
            B = np.c_[np.cross(Y, [0, 0, 1]), Y, [0, 0, 1]]; s = rw * (.66 if ti == 5 else 1.0); o = bpy.data.objects.new(f'W2_wall{ti}{pi_}', me); W.link(o); o.location = c; o.scale = (s, s, s); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Matrix(B.tolist()).to_quaternion()
            kx = 1.0; pal = palette(rng); psi = [0.0] * len(ax); om = [0.0] * len(ax); F = np.c_[B[:, 0], np.cross(B[:, 1], B[:, 0]), B[:, 1]]          # wheel axes: local z looks at the viewer
            for q_, ((x, z, R_), (par, N, d, m, st, l)) in enumerate(zip(ax, spec)):
                if par is not None: W.mesh_pairs.append((f'W2_ww{ti}{pi_}{par}', f'W2_ww{ti}{pi_}{q_}', spec[par][1], N))
                up = F[2, 1]; sg = 1 if up > 0 else -1
                if par is None: om[q_] = TAU / N
                else: be = math.atan2((z - ax[par][1]) * sg, x - ax[par][0]); psi[q_] = mesh_phase(psi[par], spec[par][1], be, N); om[q_] = -math.copysign(TAU / N, om[par])
                place(wheel_me(N, st, m), f'ww{ti}{pi_}{q_}', c + B @ np.array([x * s * kx, (.002 + .0035 * 0) * s, z * s]), R_ * s, om[q_], psi[q_], F)
            f = AR * .80 * s; yaw = math.atan2(B[1, 0], B[0, 0]); hs = [h for h in HOMES if h[0] != 's']; gaps = [(q_, q_ + rng.uniform(.10, .17)) for q_ in rng.uniform(-.50, .36, 2)]          # two open stretches of deck per panel
            at = lambda x, y, z: c + B @ np.array([x * s * kx, y * s, z * s])
            f *= 1.3; x = -.51
            while x < .50:
                h = hs[rng.integers(len(hs))]; w = HW[h] * f / s / kx
                if any(a_ < x + w and x < b_ for a_, b_ in gaps): x += .02; continue
                if x + w < .52: bag(h, at(x + w / 2, .122, .2065), np.array([1, 1, rng.uniform(.85, 1.2)]) * f, yaw, pal())
                x += w + .0015
            for x in np.arange(-.5, .51, .125): bag('lamp', at(x, .190, .2065), f, yaw)
            for _ in range(22): bag(f'p{rng.integers(12)}', at(rng.uniform(-.51, .51), rng.uniform(.160, .190), .2065), f, rng.uniform(0, TAU))
            for _ in range(7): bag(('cart', 'barrel', 'crates', 'wash0', 'wash1', 'wash2')[rng.integers(6)], at(rng.uniform(-.5, .5), rng.uniform(.165, .182), .2065), f, yaw + rng.uniform(-.2, .2))
            x = -.50
            while x < .49:
                h = hs[rng.integers(len(hs))]; w = HW[h] * f * .85 / s / kx
                if rng.random() < .74: x += .07; continue
                if x + w < .52: bag(h, at(x + w / 2, -.028, .827), np.array([1, .75, rng.uniform(.6, 1.0)]) * f * .85, yaw, pal())
                x += w + .0015
            for _ in range(7): bag(f'p{rng.integers(12)}', at(rng.uniform(-.5, .5), .006, .827), f * .9, rng.uniform(0, TAU))
            for x in (-.36, .10, .42): bag('ladder', at(x, -.008, .21), np.array([1.2, 1.2, 14.5]) * f * .158, yaw)
        bag.place(kit, f'tier{ti}')
    # the far dial of the clock, lit from outside, seen from behind
    g = G(); a = np.arange(96) * TAU / 96; g.add(np.c_[np.cos(a), np.sin(a), 0 * a], np.arange(96)[None], 'dial'); g.lathe([('gun_s', [(1.06, -.03), (1.06, .05)]), ('brass_p', [(1.06, .05), (1.0, .05)]), ('gun_s', [(1.0, .05), (.97, .0)])], None, 96)
    for k, s in enumerate(ROMAN): t = G(); b = PI / 2 - k * TAU / 12; t.text(s, .20, 'iron'); t.V[0][:, 0] *= -1; t.P = [(f[:, ::-1], *q) for f, *q in t.P]; g.put(t, (-.80 * math.cos(b), .80 * math.sin(b), .012), rz(PI / 2 - b if False else -(b - PI / 2)).T)
    for k in range(12): b = k * TAU / 12; g.box((.5 * math.cos(b), .5 * math.sin(b), .005), (1.0, .012, .02), 'iron', rot=b)
    for r_ in (.62, .97, .28): g.lathe([('iron', [(r_ + .008, .0), (r_ + .008, .02), (r_ - .008, .02), (r_ - .008, 0)])], None, 96)
    a = math.radians(100); F = facing((-math.cos(a), -math.sin(a), 0)); o = g.obj(W, 'dial'); o.location = pol(34.5, a, 6.5); o.scale = (11, 11, 11); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Matrix(F.tolist()).to_quaternion()

# ==================================================================== streets
def lane(arm_, r): return TH0 + arm_ * TAU / 5 + T0 + np.log(np.asarray(r) / R0) / BB
LDIR = math.atan(BB)           # angle of the avenue away from the circle
def avenues(W, kit, rng, HN, PN):
    g = G(); lr = np.linspace(math.log(.46), math.log(35), 420); r = np.exp(lr); side = np.array([math.cos(0), 0])
    def off(arm_, r, d):
        """Point beside the avenue's middle line, d*r to the side."""
        t = lane(arm_, r); er = np.stack([np.cos(t), np.sin(t)], -1); et = np.stack([-np.sin(t), np.cos(t)], -1); tan = er * math.sin(LDIR) + et * math.cos(LDIR); nor = er * math.cos(LDIR) - et * math.sin(LDIR); r_ = np.asarray(r)[..., None]; xy = er * r_ + nor * r_ * d; return np.concatenate([xy, fz(np.linalg.norm(xy, axis=-1))[..., None]], -1), np.arctan2(tan[..., 1], tan[..., 0])
    bag = Bag(); props = ['barrel', 'barrel2', 'crates', 'cart', 'spare0', 'gauge', 'pipes', 'cart']
    for arm_ in range(5):
        L = [off(arm_, r, d)[0] + np.c_[0 * r, 0 * r, h * r] for d, h in ((-.036, .0), (-.036, .0032), (-.033, .0036), (-.030, .0022), (.030, .0022), (.033, .0036), (.036, .0032), (.036, 0))]; n = len(r); i = np.arange(n - 1)
        for l in range(7): g.add(np.r_[L[l], L[l + 1]], np.c_[i, n + i, n + i + 1, i + 1], 'floor' if l == 3 else 'nickel_s')
        for d in (-.0209, -.0021, .0021, .0209): g.tube(off(arm_, r, d)[0] + np.c_[0 * r, 0 * r, .0040 * r], .0008 * r, 'steel_p', 4)
        s = np.exp(np.arange(lr[0], lr[-1], .0085))
        for d in (-.0115, .0115): P, t = off(arm_, s, d); P[:, 2] += .0022 * s; W.sleep = getattr(W, 'sleep', []) + [(P, s, t)]
        for rr in np.exp(np.arange(lr[0], lr[-1], .110)):
            for d in (-.0335, .0335): P, t = off(arm_, rr, d); bag('lamp', P + [0, 0, .0035 * rr], AR * rr * U, float(t))
        for rr in np.exp(rng.uniform(lr[0], lr[-1], 130)): P, t = off(arm_, rr, rng.choice((-1, 1)) * rng.uniform(.022, .032)); bag(PN[rng.integers(len(PN))], P + [0, 0, .0028 * rr], AR * rr * U, float(t) + (0 if rng.random() < .5 else PI))
        for rr in np.exp(rng.uniform(lr[0], lr[-1], 46)): P, t = off(arm_, rr, rng.choice((-1, 1)) * rng.uniform(.0375, .043)); bag(props[rng.integers(len(props))], P, AR * rr * U, float(t) + rng.uniform(-.2, .2))
    g.obj(W, 'avenues'); bag.place(kit, 'avenue_folk'); sl = G().box((0, 0, 0), (.0032, .0220, .0012), 'paint', col=(.13, .085, .05, 1)).obj(W, 'sleeper', proto=True); k2 = Kit(W, 'sleepers', {'s': sl}); P, s, t = (np.concatenate([q[k] for q in W.sleep]) for k in range(3)); k2.put('sleepers', P, s, t)
    nt = 11; ph = np.array([(a_, sd, (j + .37 * a_ + .5 * sd) / nt) for a_ in range(5) for sd in (0, 1) for j in range(nt)]); ob = kit.put('trams', np.zeros((len(ph), 3)), 1.0, np.zeros((len(ph), 3)), [f'tram{(int(a_) + int(q * nt)) % 3}' for a_, sd, q in ph]); me = ob.data
    def run(t):
        q = (ph[:, 2] + np.where(ph[:, 1] > 0, 1, -1) * t * .016) % 1; rr = np.exp(math.log(.50) + q * (math.log(33) - math.log(.50))); P = np.zeros((len(ph), 3)); ro = np.zeros((len(ph), 3))
        for j, (a_, sd, _) in enumerate(ph): P[j], ro[j, 2] = off(a_, rr[j], .0115 if sd else -.0115)
        P[:, 2] += .0044 * rr; grow = np.minimum(1, np.minimum(q, 1 - q) * 60); me.vertices.foreach_set('co', P.astype('f4').ravel()); me.attributes['i_scale'].data.foreach_set('vector', np.repeat((AR * rr * grow * U * 1.2)[:, None], 3, 1).astype('f4').ravel()); me.attributes['i_rot'].data.foreach_set('vector', ro.astype('f4').ravel()); me.update()
    W.run_trams = run
def quarters(W, kit, rng, HN, PN, circles):
    """Fill the ground between the wheels: houses first, then chimneys and cranes, then small things and people."""
    C = np.array(circles); bag = Bag(); acc = np.zeros((0, 3)); D_ = AR * U
    def ok(xy, rad):
        r = np.linalg.norm(xy, axis=1); m = ((np.linalg.norm(xy[:, None] - C[None, :, :2], axis=2) - C[None, :, 2]).min(1) > rad) & (np.hypot(r, .3 + .1 * r) + rad < 38.8) & (r > .42)
        for a_ in range(5): d = (np.arctan2(xy[:, 1], xy[:, 0]) - lane(a_, r) + PI) % TAU - PI; m &= np.abs(d) * r * math.cos(PI / 2 - LDIR) > .041 * r + rad * .9
        return m
    def fill(n, f, gap, keep=None):
        nonlocal acc
        r = np.exp(rng.uniform(math.log(.44), math.log(37), n)); t = rng.uniform(0, TAU, n); xy = np.c_[r * np.cos(t), r * np.sin(t)]; m = ok(xy, f * r); m &= keep(xy, r) if keep else True; xy, r = xy[m], r[m]; out = []
        for q, rr in zip(xy, r):
            if len(acc) and (np.hypot(acc[:, 0] - q[0], acc[:, 1] - q[1]) < acc[:, 2] + f * rr * gap).any(): continue
            acc = np.r_[acc, [[q[0], q[1], f * rr]]]; out.append((q, rr))
        return out
    near = lambda q: (lambda j: math.atan2(C[j, 1] - q[1], C[j, 0] - q[0]))(np.argmin(np.linalg.norm(C[:, :2] - q, axis=1) - C[:, 2]))
    sites = np.zeros((0, 3))
    for r_, t_ in zip(np.exp(rng.uniform(math.log(.62), math.log(34), 2600)), rng.uniform(0, TAU, 2600)):
        q = np.array([r_ * math.cos(t_), r_ * math.sin(t_)])
        if not len(sites) or (np.hypot(sites[:, 0] - q[0], sites[:, 1] - q[1]) > .58 * np.maximum(sites[:, 2], r_)).all(): sites = np.r_[sites, [[*q, r_]]]
    pals = [palette(rng) for _ in sites]; here = lambda q: int(np.argmin(np.hypot(sites[:, 0] - q[0], sites[:, 1] - q[1]) / sites[:, 2])); n_homes = 0
    intown = lambda xy, r: (np.linalg.norm(xy[:, None] - sites[None, :, :2], axis=2) < .33 * sites[None, :, 2]).any(1)
    for q, rr in fill(420, .036, 1.0, intown): z = float(fz(rr)); k = rng.random(); h = rr * rng.uniform(.17, .33); bag('stack0' if k < .5 else 'stack1', (*q, z), (rr * .24, rr * .24, h), near(q) + PI / 2); W.smoke = getattr(W, 'smoke', []) + [(q[0], q[1], z + h, rr)]
    for q, rr in fill(16000, .0300, 1.03, intown): bag(HOMES[rng.integers(len(HOMES))], (*q, float(fz(rr))), np.array([1, 1, rng.uniform(.85, 1.30)]) * D_ * rr * rng.uniform(.92, 1.08), near(q) - PI / 2, pals[here(q)]()); n_homes += 1
    for q, rr in fill(220, .036, 1.0, intown): bag('crane', (*q, float(fz(rr))), AR * rr * U, rng.uniform(0, TAU))
    small = ['barrel', 'barrel2', 'crates', 'crates2', 'cart', 'spare0', 'spare1', 'pipes', 'screw', 'lamp', 'gauge', 'wash0', 'wash1', 'wash2']
    for q, rr in fill(9000, .0088, 1.0, lambda xy, r: intown(xy, r) | (rng.random(len(xy)) < .16)):
        n = small[rng.integers(len(small))] if rng.random() < .55 else PN[rng.integers(len(PN))]; bag(n, (*q, float(fz(rr))), AR * rr * U, rng.uniform(0, TAU))
    bag.place(kit, 'quarters'); print('quarters', len(bag.r), 'towns', len(sites), 'houses', n_homes, 'chimneys', len(W.smoke), flush=True)

# ==================================================================== air
def air(W, rng):
    az = math.radians(14); el = math.radians(34); right = np.array([math.cos(az), math.sin(az), 0]); up = np.array([0, 0, 1.0]); q = []
    k = 10; v = np.linspace(0, 1, k + 1); wd = .10 + .42 * v ** .8; dr = .55 * v ** 1.6; pts = [(np.array([dr[i] + s * wd[i], 0, v[i] * 2.2]), np.array([s, v[i], 0])) for i in range(k + 1) for s in (-1, 1)]
    for i in range(k): c = [2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2]; q.append(([pts[j][0] for j in c], [pts[j][1] for j in c]))
    puff = {m: card(W, f'plume_{m}', m, q, proto=True) for m in ('smoke', 'steam')}; kt = Kit(W, 'plumes', puff); b = Bag()
    for x, y, z, rr in getattr(W, 'smoke', []):
        if y > -9 and math.sqrt((math.hypot(x, y) + .1 * rr) ** 2 + (z + .40 * rr) ** 2) < 37.5: b('smoke', (x, y, z - .004 * rr), (.15 * rr, .15 * rr, .17 * rr), az)
    n = 46; r = np.exp(rng.uniform(math.log(.5), math.log(30), n)); t = rng.uniform(0, TAU, n)
    for rr, tt in zip(r, t):
        if rr * math.sin(tt) > -9 and rr < 26: b('steam', pol(rr, tt, float(fz(rr)) + .02 * rr), np.array([.17, .17, .12]) * rr * rng.uniform(.7, 1.3), az)
    o = b.place(kt, 'air'); o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
    # shafts of light: long soft cards along the sun's direction, turned to the camera
    L = np.array([-math.sin(math.radians(-65)) * math.sin(math.radians(50)), math.cos(math.radians(-65)) * math.sin(math.radians(50)), -math.cos(math.radians(50))]); cam = cam_dir(14, 38); S = np.cross(L, cam); S /= np.linalg.norm(S); q = []
    for x, y, w, ln_ in ((5, 13, 1.8, 34),):
        e = np.array([x, y, float(fz(math.hypot(x, y)))]); a = e - L * ln_; a = a * min(1, 38.5 / np.linalg.norm(a)); rnd = rng.random()
        for j in range(6): p0, p1 = a + (e - a) * j / 6, a + (e - a) * (j + 1) / 6; w0, w1 = w * (.5 + .6 * j / 6), w * (.5 + .6 * (j + 1) / 6); q.append(([p0 - S * w0, p0 + S * w0, p1 + S * w1, p1 - S * w1], [(-1, j / 6, rnd), (1, j / 6, rnd), (1, (j + 1) / 6, rnd), (-1, (j + 1) / 6, rnd)]))
    card(W, 'shafts', 'shaft', q); q = []; e = np.array([0, 0, -.10]); a = e - L * 24
    for j in range(10): p0, p1 = a + (e - a) * j / 10, a + (e - a) * (j + 1) / 10; w0, w1 = (1.15 - .65 * np.array([j, j + 1]) / 10); q.append(([p0 - S * w0, p0 + S * w0, p1 + S * w1, p1 - S * w1], [(-1, j / 10, 0), (1, j / 10, 0), (1, (j + 1) / 10, 0), (-1, (j + 1) / 10, 0)]))
    o = card(W, 'beam', 'beam', q); o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
    # the light that makes the shaft: a warm pool on the platform, so the place we are going is the brightest thing in the first view
    ld = bpy.data.lights.new('W2_pool', 'SPOT'); ld.color = (1, .90, .74); ld.spot_size = 2 * math.atan(2.9 / 25); ld.spot_blend = .75; o = W.pool = W.link(bpy.data.objects.new('W2_pool', ld)); o.location = -L * 25; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = mathutils.Vector(L.tolist()).to_track_quat('-Z', 'Y'); o.light_linking.receiver_collection = W.col; o.light_linking.blocker_collection = W.col
