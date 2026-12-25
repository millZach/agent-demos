# ---------------------------------------------------------------- what lives: falling snow and petals, birds, mist, clouds, waterfalls
FALL = []
def flakes(k, n, size, speed, col, sway, name):
    """things that fall through the air round the window of a place; where each one is follows from the time alone"""
    p = PLACES[k]; q = np.random.default_rng(900 + k); m, g, o = mat(name); air(g, g.n("ShaderNodeMixShader", i={0: .4, 1: g.n("ShaderNodeBsdfDiffuse", i={0: (*col, 1)}).outputs[0], 2: g.n("ShaderNodeBsdfTranslucent", i={0: (*col, 1)}).outputs[0]}).outputs[0], p, o); c = coll(name); mesh(name, *(ball(8, 5) if name == "snowflake" else (np.array([(-1, 0, 0), (0, -.6, .12), (1, 0, 0), (0, .6, .12)], float), np.array([(0, 1, 2, 3)]))), (m,), col=c)
    r = CLEAR * (1.18 + 2.2 * q.uniform(0, 1, n) ** .8); an = q.uniform(0, 6.283, n); P = np.c_[r * np.cos(an), r * np.sin(an), q.uniform(-110, 150, n)]; o = scatter(name + "s", P + p["c"], q.uniform(0, 6.28, n), size * q.uniform(.6, 1.4, n), 0 * r, c, None, 0., q.uniform(-1.5, 1.5, (n, 2)), p["hz"], p["hd"]); FALL.append((o, P, p["c"], speed * q.uniform(.75, 1.25, n), q.uniform(0, 6.28, n), sway))
BIRD_F = np.array([(0, 1, 2), (0, 2, 3), (1, 4, 5), (1, 5, 2), (3, 6, 7), (3, 2, 7), (4, 8, 5), (6, 9, 7)])
def birds():
    """specks in loose flocks: a slim body, wings of two parts that beat"""
    m, g, o = mat("bird"); air(g, g.n("ShaderNodeBsdfDiffuse", i={0: (.05, .048, .045, 1)}).outputs[0], HOME, o); q = np.random.default_rng(5); B = []
    V_ = (at(10., 8.8, 7.6, 430.), (-6.5, 3.4, .35))
    for i in range(27): sd = (-1) ** i; k = (i + 1) // 2; f_ = np.array(V_[1]) / np.linalg.norm(V_[1]); rt = np.array([f_[1], -f_[0], 0]); B.append((np.array(V_[0]) - f_ * k * 2.6 + rt * sd * k * (2.1 if sd > 0 else 1.5) + q.normal(0, .35, 3), np.array(V_[1]), 1.7 + .35 * k + q.normal(0, .2), 9.5 + q.normal(0, .25), q.uniform(.95, 1.1), 10.))
    for f, (c, v, n, sp) in enumerate(((at(10., 20., 9.0, 400.), (-7.5, 4., .4), 23, 20.), (at(10., -17., 3.4, 900.), (7., 4., .3), 21, 34.), (at(4., 6., 4., 420.), (-6., 5., .8), 11, 18.), (at2(14.6, -11., -5., 330.), (4., 13., 3.), 26, 24.), (at2(15.4, 9., 1., 620.), (-8., 6., 1.), 24, 34.))):
        for _ in range(n): B.append((np.array(c) + q.normal(0, 1, 3) * [sp, sp, sp * .3], np.array(v), q.uniform(0, 6.28), q.uniform(9., 12.), q.uniform(.85, 1.1), (10., 10., 4., 14.6, 15.4)[f]))
    o = mesh("birds", np.zeros((len(B) * 10, 3)), np.concatenate([BIRD_F + 10 * i for i in range(len(B))]), (m,), None, None, False); return o, B
def fly(t):
    o, B = BIRDS; V = []
    for c, v, ph, w, s, t0 in B:
        p = c + v * (t - t0) + np.array([math.sin(t * .5 + ph), math.cos(t * .43 + ph), .6 * math.sin(t * .8 + ph)]) * (.8 if s > .94 and t0 == 10. else 3.); f = v / np.linalg.norm(v); rt = np.cross(f, [0, 0, 1.]); up = np.cross(rt, f); gl = .55 + .45 * math.sin(t * .9 + ph); b = math.sin(t * w + ph) * gl; b2 = math.sin(t * w + ph - .8) * gl; A = lambda sg: (p + s * (f * .10 + rt * sg * .55 + up * (.30 * b + .08)), p + s * (-f * .16 + rt * sg * .50 + up * (.28 * b + .08)), p + s * (-f * .22 + rt * sg * 1.12 + up * (.30 * b + .38 * b2)))
        l, r_ = A(-1), A(1); V += [p + f * s * .42, p - rt * s * .07 + f * s * .10, p - f * s * .45, p + rt * s * .07 + f * s * .10, l[0], l[1], r_[0], r_[1], l[2], r_[2]]
    o.data.vertices.foreach_set("co", np.array(V, "f4").ravel()); o.data.update()
def update(t):
    for c in CLOCK: c.default_value = float(t)
    for o, p, r, ph, yw in WORLDS: k = min(1., 260 / (r + 160)); o.location = p + np.array([math.sin(.11 * t + ph) * 3.0, math.cos(.09 * t + ph * 1.7) * 3.0, math.sin(.16 * t + ph) * 4.0]) * k; o["yaw"] = float(yw + (.020 if r > 100 else .012) * (t - 10.)); o.update_tag()
    for o, t0 in LATE: s = min(max((t - t0) / 3.6, 0.), 1.); o["veil"] = 1. - s * s * (3 - 2 * s); o.hide_render = s <= 0.; o.update_tag()       # far worlds that come out of the haze while we rise
    for o, P, c, v, ph, sway in FALL:
        q = P.copy(); q[:, 2] = (P[:, 2] + 110 - v * t) % 260 - 110; q[:, 0] += sway * np.sin(.9 * t + ph) + .8 * t; q[:, 1] += sway * np.cos(.7 * t + ph * 1.3); r_ = np.hypot(q[:, 0], q[:, 1]); bad = r_ < CLEAR * 1.12; q[bad, :2] *= (CLEAR * 1.12 / r_[bad])[:, None]; o.data.vertices.foreach_set("co", (q + c).astype("f4").ravel()); o.data.update()
    "life" in OFF or fly(t); (x, y, z), az, up, f = cam_at(t); set_cam((x, y, z), az, up, f, roll_at(t))
if "life" not in OFF and "places" not in OFF: BIRDS = birds(); flakes(0, 5200, .16, 1.6, (.9, .92, .95), 1.2, "snowflake"); flakes(2, 1500, .13, 1.1, (.86, .52, .58), 2.4, "petal")
elif "life" not in OFF: BIRDS = birds()
