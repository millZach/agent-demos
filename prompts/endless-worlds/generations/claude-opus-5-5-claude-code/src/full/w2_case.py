"""World 2's surroundings, seen when the camera comes in through the clock glass: the inside of the watch case behind and above the gear wall,
and the three-armed bridge that carries the dropper, with the closed oil reservoir on top."""
from w2_parts import *
CV = cam_dir(6, 41); RS, LIM = 38.7, 17.0          # the case is open where p . CV > LIM: the side the camera comes from
sph = lambda az, el, r=RS: r * np.stack([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)], -1)
def inward(p):
    """Frame on the shell: x sideways, y into the room, z up along the shell."""
    y = -np.asarray(p) / np.linalg.norm(p); z = np.array([0, 0, 1.0]); z = z - y * (z @ y); z /= np.linalg.norm(z); return np.c_[np.cross(y, z), y, z]
def quiet(o): o.visible_shadow = o.visible_diffuse = o.visible_glossy = False; return o      # seen by the camera only: it takes no light from the room
def case(W, place, wheel_me, rng):
    g = G(); rad = np.radians; A, E = np.meshgrid(rad(np.arange(-45, 226, 2.5)), rad(np.arange(-6.6, 82, 2.5)), indexing='ij'); P = sph(A, E); d = P @ CV; perp = P - d[..., None] * CV
    edge = LIM * CV + perp / np.linalg.norm(perp, axis=-1)[..., None] * math.sqrt(RS ** 2 - LIM ** 2); V = np.where((d > LIM)[..., None], edge, P); na, ne = A.shape; i, j = np.meshgrid(np.arange(na - 1), np.arange(ne - 1), indexing='ij'); i, j = i.ravel(), j.ravel()
    F = np.c_[i * ne + j, i * ne + j + 1, (i + 1) * ne + j + 1, (i + 1) * ne + j]; inside = (d.ravel()[F] < LIM).any(1); odd = (i // 6 + j // 5) % 2 == 1
    for m, q in (('gun_s', odd), ('gun_r', ~odd)): g.add(V.reshape(-1, 3), F[inside & q], m, True)
    def run(az, el, r, rr, mat, seg=6):          # a rib along the shell, cut where the case is open
        p = sph(az, el, r); p = p[p @ CV < LIM - .3]
        if len(p) > 2: g.tube(p, rr, mat, seg)
    el = rad(np.linspace(-6, 80, 60))
    for a in rad(np.arange(-45, 226, 15)): run(np.full(60, a), el, 38.30, .50, 'bronze_s', 8); run(np.full(60, a), el, 37.80, .10, 'brass_s', 5)
    for e in rad((6, 20, 34, 48, 62)):
        az = rad(np.linspace(-45, 225, 220)); run(az, np.full(220, e), 38.38, .36, 'bronze_s', 8); b = sph(rad(np.arange(-45, 226, 2.5 / math.cos(e))), np.full(len(np.arange(-45, 226, 2.5 / math.cos(e))), e), 38.00)
        for p in b[b @ CV < LIM - .6]: g.ball(p, .13, 'cap', 6)
    u = np.cross(CV, [0, 0, 1.0]); u /= np.linalg.norm(u); w = np.cross(u, CV); t = np.linspace(0, TAU, 241); ring = LIM * CV + math.sqrt(38.3 ** 2 - LIM ** 2) * (np.cos(t)[:, None] * u + np.sin(t)[:, None] * w); ok = ring[:, 2] > -4.3; k = int(np.argmax(~ok)); ring, ok = np.roll(ring[:-1], -k, 0), np.roll(ok[:-1], -k); ring = ring[ok]
    out = LIM * CV + (ring - LIM * CV) * math.sqrt(39.85 ** 2 - LIM ** 2) / math.sqrt(38.3 ** 2 - LIM ** 2); m_ = len(ring); q_ = np.arange(m_ - 1); g.add(np.r_[ring, out], np.c_[q_, q_ + 1, m_ + q_ + 1, m_ + q_], 'gun_s', True)          # flange out to the glass, so no sky shows round the edge
    g.tube(ring, .50, 'bronze_s', 10); g.tube(ring - .42 * CV, .16, 'brass_s', 6)
    one = [G() for _ in range(6)]; [window(q, (0, 0, 0), np.eye(3), .026, .044, rng, True) for q in one]
    for a in np.arange(-37.5, 220, 15):           # small windows, three to a bay: people live in the case too
        for e in (12.0, 26.0, 41.0):
            if rng.random() < .30: continue
            for s in (-2.1, 0, 2.1):
                p = sph(rad(a + s / math.cos(rad(e))), rad(e), 38.45)
                if p @ CV < LIM - 2: g.put(one[rng.integers(6)], p, inward(p), 24.0, {'win': 'pane' if rng.random() < .42 else 'win', 'wall': 'cap', 'trim': 'cap'})
    for a, e in ((73, 53), (121, 53)):            # skylights
        p = sph(rad(a), rad(e), 38.2); F_ = facing(-p); g.lathe([('gun_s', [(3.0, -.3), (3.0, .35)]), ('bronze_s', [(3.0, .35), (2.45, .50), (2.4, .10)])], None, 48, p, F_); g.add(np.c_[circ(2.42, 48), np.full(48, .10)] @ F_.T + p, np.arange(48)[None], 'dial')
        for q in range(4): g.box(p + F_ @ [0, 0, .12], (4.8, .12, .16), 'iron', rot=F_ @ rz(q * PI / 4))
        g.tube(np.c_[1.25 * np.cos(t[::8]), 1.25 * np.sin(t[::8]), np.full(len(t[::8]), .2)] @ F_.T + p, .07, 'iron', 5)
    quiet(g.obj(W, 'case'))
    b = G(); e = rad(np.linspace(-6.3, -62, 30)); b.lathe([('gun_s', np.c_[39.85 * np.cos(e), 39.85 * np.sin(e)][::-1])], None, 160); [b.lathe([('bronze_s', [(39.78 * math.cos(q + o_), 39.78 * math.sin(q + o_)) if o_ else (39.94 * math.cos(q), 39.94 * math.sin(q)) for o_ in (-.007, 0, .007)])], None, 160) for q in rad((-9.0, -17.0, -27.0))]; quiet(b.obj(W, 'bowl'))          # the case below the floor
    for k, (a, e, r, N, st, m) in enumerate(((27, 31, 4.4, 60, 's5', 'gun'), (70, 37, 5.6, 72, 'a4', 'bronze'), (122, 37, 5.8, 72, 's5', 'gun'), (168, 29, 4.4, 60, 'a4', 'bronze'))):       # big slow wheels, half lost in the dark
        p = sph(rad(a), rad(e), 36.7); o = place(wheel_me(N, st, m), f'case{k}', p, r, TAU / N * (-1) ** k, 0.0, facing(-p)); quiet(o); h = G(); F_ = facing(-p); h.lathe([('gun_s', [(r * .12, -1.9), (r * .12, .2)]), ('bronze_s', [(r * .12, .2), (r * .07, .55), (0, .6)])], None, 20, p, F_); quiet(h.obj(W, f'case_hub{k}'))
def hanger(W, kit, rng, PN, U):
    g = G(); z0 = 29.6; rf = math.sqrt(38.2 ** 2 - (z0 + .5) ** 2); bag = Bag(); T = z0 + 1.06
    for j, a in enumerate(np.radians((97, 48, 146))):
        e = np.array([math.cos(a), math.sin(a), 0]); n = np.array([-e[1], e[0], 0]); x = np.linspace(.5, rf, 40); hw = 1.15 + 1.9 * (x / rf) ** 3.2; g.plate(arm(x[:, None] * e[:2], hw), z0 + .015 * j, z0 + 1.0 + .015 * j, 'gun_g', .13, 'brass_s', 'gun_s')
        g.box(e * rf * .52 + [0, 0, z0 - 1.5], (rf * .92, .50, 1.5), 'gun_s', rot=rz(a)); g.box(e * rf * .52 + [0, 0, z0 - 1.75], (rf * .92, .95, .26), 'bronze_s', rot=rz(a)); [g.box(e * q + [0, 0, z0 - 1.5], (.20, 1.0, 1.5), 'gun_s', rot=rz(a)) for q in np.arange(4.4, rf - 1, 1.9)]
        foot = e * 32.4 + [0, 0, 19.6]; g.tube([foot, e * 9.0 + [0, 0, z0 - 1.6]], .46, 'steel_s', 12); g.tube([e * 27.0 + [0, 0, 26.6 - 2.9], e * 19.0 + [0, 0, z0 - 1.6]], .28, 'steel_s', 10); g.ball(foot, .95, 'bronze_s', 14); g.ball(e * 9.0 + [0, 0, z0 - 1.7], .80, 'bronze_s', 14)          # strut and its knee
        p = e * (rf + .05) + [0, 0, z0 + .5]; F_ = facing(-p); g.lathe([('gun_s', [(3.3, -.4), (3.3, .25)]), ('bronze_s', [(3.3, .25), (3.0, .45), (0, .45)])], None, 40, p, F_); [screw(g, p + F_ @ [2.55 * math.cos(q), 2.55 * math.sin(q), .44], .36, ang=q * 3, rot=F_) for q in np.arange(8) * TAU / 8]
        for s in (-1, 1): railing(g, np.c_[(x[8:-3, None] * e[:2] + s * (hw[8:-3, None] - .22) * n[:2]), np.full(len(x[8:-3]), T)], .42, 'brass_s', 1, .028)
        for q in (5.4, rf - 4.2): screw(g, e * q + [0, 0, T - .05], .42, ang=q)
        for q in rng.uniform(5, rf - 3, 6): bag(PN[int(rng.integers(len(PN)))], e * q + n * rng.uniform(-.7, .7) + [0, 0, T], 9.0, rng.uniform(0, TAU))
        for q in np.linspace(6, rf - 4, 4): bag('lamp', e * q + n * .85 + [0, 0, T], 9.0, float(a))
        for q in (8.2, 13.5): bag(('crates', 'barrel', 'cart')[(j + int(q)) % 3], e * q - n * .6 + [0, 0, T], 9.0, float(a))
    a = math.radians(97); g.text('OLEUM PERPETVVM', 1.05, 'brass_s', (7.2 * math.cos(a) + .32, 7.2 * math.sin(a), T - .02), rz(a), depth=.03)
    # collar that holds the dropper, the reservoir with its sight glass, and a closed cap with a filler screw
    g.lathe([('gun_s', [(2.2, z0 - 1.2), (3.2, z0 - .9), (3.2, z0 + 1.35)]), ('brass_p', [(3.2, z0 + 1.35), (3.0, z0 + 1.55)]), ('brass_c', [(3.0, z0 + 1.55), (3.0, z0 + 2.30)]), ('gold_p', [(3.0, z0 + 2.30), (3.14, z0 + 2.38), (3.14, z0 + 2.55), (2.9, z0 + 2.62), (2.5, z0 + 2.62)])], None, 96)
    g.lathe([('oil', [(2.45, z0 + 2.6), (2.45, z0 + 3.55), (0, z0 + 3.56)])], None, 64); g.lathe([('glass', [(2.62, z0 + 2.6), (2.62, z0 + 4.1)])], None, 64); [g.cyl((2.86 * math.cos(q), 2.86 * math.sin(q), z0 + 2.5), .10, 1.7, 'steel_p', 10) for q in np.arange(12) * TAU / 12]
    c = np.linspace(0, PI / 2, 14)[:-1]; g.lathe([('brass_s', [(2.5, z0 + 4.1), (3.1, z0 + 4.1)]), ('brass_p', [(3.1, z0 + 4.1), (3.16, z0 + 4.2), (3.16, z0 + 4.42), (3.02, z0 + 4.5)]), ('brass_c', np.c_[3.0 * np.cos(c), z0 + 4.5 + 1.7 * np.sin(c)]), ('brass_p', [(.60, z0 + 6.10), (.75, z0 + 6.2), (.75, z0 + 6.45), (.5, z0 + 6.55)]), ('rose_s', [(.5, z0 + 6.55), (.5, z0 + 6.95), (0, z0 + 7.0)])], None, 96)
    [screw(g, (2.80 * math.cos(q), 2.80 * math.sin(q), z0 + 1.50), .17, ang=q * 4) for q in np.arange(16) * TAU / 16]; g.obj(W, 'hanger'); bag.place(kit, 'loft')
