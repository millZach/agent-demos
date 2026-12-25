"""Hold Still: what moves in the air, drawn into the finished linear picture with the depth of the render: snowflakes, rain, sparks, ash, flames, smoke, the stroke of lightning. Pure numpy and OpenCV. Changed only by the lead.
    a = air.draw(a, depth, info, t, open=1/60.)      a = linear picture (h, w, 3), depth = metres along the view, info = the .json of the render"""
import numpy as np, cv2, math, os, json
import film, fire, light, hero
SHEET = {}


def settle(d):
    """distance passes are averages: the edge of a twig against the sky seems to lie kilometres away, stood still in the blur and left dark dots along every branch. A point whose distance fits fewer than three of its eight neighbours is such an edge and belongs to the nearest thing next to it."""
    q = np.log(np.maximum(d, 1e-3)).astype(np.float32); p = np.pad(q, 1, mode="edge"); n = np.zeros(d.shape, np.int8); h, w = d.shape
    for y in (0, 1, 2):
        for x in (0, 1, 2):
            if (y, x) != (1, 1): n += np.abs(p[y:y + h, x:x + w] - q) < .15
    k = np.ones((5, 5), np.uint8); d = np.where((n < 3) & (d < 5.9e4), cv2.erode(d.astype(np.float32), k), d).astype(np.float32); return cv2.morphologyEx(d, cv2.MORPH_OPEN, k)      # and gaps smaller than five points between leaves move with the leaves (otherwise light speckles)


def smear(a, d, t, open, K=11):
    """blur of the moving camera for pictures that were drawn with the camera standing still: every pixel gathers what passes over it while the shutter is open. Near things also spread over what lies behind them."""
    h, w = d.shape; V = at(t, h, w); yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); d = np.minimum(d, 60000.).astype(np.float32); T = [min(max(t + q, 0.), 45.) for q in (np.arange(K) + .5) / K * open - open / 2]

    def where_from(U, z):                                                      # pixel of the still picture that this pixel shows at the moment of view U, if the thing there is z away
        x = (xx - w / 2 + .5) / U.f; y = -(yy - h / 2 + .5) / U.f; q = np.stack([x * z, y * z, -z], -1); P = q @ U.R.T.astype(np.float32) + (U.c - V.c).astype(np.float32); q = P @ V.R.astype(np.float32); k = V.f / np.maximum(-q[..., 2], 1e-3); return (q[..., 0] * k + w / 2 - .5).astype(np.float32), (-q[..., 1] * k + h / 2 - .5).astype(np.float32)
    ray = np.sqrt(((xx - w / 2 + .5) / V.f) ** 2 + ((yy - h / 2 + .5) / V.f) ** 2 + 1); z = d / ray; own = 0.
    if t < 9.6:                                                                # our own leader grows as fast as the camera climbs: it stands still in the picture, so it stays sharp
        P = np.stack([(xx - w / 2 + .5) / V.f * z, -(yy - h / 2 + .5) / V.f * z, -z], -1) @ V.R.T.astype(np.float32) + V.c.astype(np.float32); tip = float(film.height(film.age(film.year(t)))); r = np.hypot(P[..., 0], P[..., 1]); span = max(.35 * tip, .02) if tip < 9 else 3.2; own = sm(tip - span, tip - span * .3, P[..., 2]) * (1 - sm(span * .45, span * .7, r)); own = own.astype(np.float32)
    a0, b0 = where_from(at(T[0], h, w), z); m = int(min(max(np.percentile(np.hypot(a0 - xx, b0 - yy), 99.5), 1), w / 24)) * 2 + 1; near = cv2.erode(z, np.ones((m, m), np.uint8)); out = np.zeros_like(a)
    for s in T:
        U = at(s, h, w); x1, y1 = where_from(U, z); x2, y2 = where_from(U, near); z2 = cv2.remap(z, x2, y2, cv2.INTER_NEAREST, borderMode=cv2.BORDER_REPLICATE); f = (z2 < near * 1.25 + .3) & (near < z * .8); u, v = np.where(f, x2, x1), np.where(f, y2, y1); u, v = (u * (1 - own) + xx * own).astype(np.float32), (v * (1 - own) + yy * own).astype(np.float32); out += cv2.remap(a, u, v, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return out / K
sm = lambda a, b, v: (lambda q: q * q * (3 - 2 * q))(np.clip((np.asarray(v, float) - a) / (b - a), 0, 1))


def sheet(k):
    if k not in SHEET: d = np.load(f"{os.environ.get('HS_SHARE', '/root/work/holdstill/share')}/fire_{k}.npz"); q = d["Q"].astype(np.float32); SHEET[k] = (q[:, :, ::-1], float(d["wide"]), float(d["tall"]))
    return SHEET[k]


class View:
    """projects places in the world into the picture"""
    def __init__(s, h, w, cam, R, lens): s.h, s.w, s.c, s.R, s.f = h, w, np.asarray(cam, float), np.asarray(R, float), lens / 36. * w
    def __call__(s, P): q = (np.asarray(P, float) - s.c) @ s.R; z = -q[..., 2]; k = s.f / np.maximum(z, 1e-3); return q[..., 0] * k + s.w / 2 - .5, -q[..., 1] * k + s.h / 2 - .5, z


def at(t, h, w):
    p, yaw, pit, lens = film.view(t); a, e = math.radians(yaw), math.radians(pit); f = np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)]); r = np.array([math.cos(a), -math.sin(a), 0.]); u = np.cross(r, f); return View(h, w, p, np.stack([r, u, -f], 1), lens)


def cloud(seed, n, box):
    """points in a box that repeats itself in all directions, so the camera can move through it for ever"""
    return np.random.default_rng(seed).random((n, 3)) * box


def wrap(P, c, box): return c + (P - c + box / 2) % box - box / 2


def dots(a, depth, V0, V1, P0, P1, size, col, alpha, soft=.8, back=False):
    """small bodies that move from P0 to P1 while the shutter is open. col = light they send, alpha = how much they cover"""
    h, w = depth.shape; x0, y0, z0 = V0(P0); x1, y1, z1 = V1(P1); ok = (z0 > .12) & (z1 > .12); L = np.hypot(x1 - x0, y1 - y0); r = size * V0.f / np.maximum(z0, .1); ok &= (np.minimum(x0, x1) < w + r) & (np.maximum(x0, x1) > -r) & (np.minimum(y0, y1) < h + r) & (np.maximum(y0, y1) > -r) & (L < w)
    cov, lum = np.zeros((h, w), np.float32), np.zeros((h, w, 3), np.float32); S = 16; i = np.where(ok)[0]; i = i[np.argsort(-z0[i])]
    for j in i:
        rr = max(r[j], .5); k = alpha[j] * min(1., (r[j] / .5) ** 2 if r[j] < .5 else 1.) * min(1., 2 * rr / (2 * rr + L[j])) ** (.85); xa, xb = sorted((x0[j], x1[j])); ya, yb = sorted((y0[j], y1[j])); m = int(rr * 1.6 + 3); X0, X1, Y0, Y1 = max(int(xa) - m, 0), min(int(xb) + m + 1, w), max(int(ya) - m, 0), min(int(yb) + m + 1, h)
        if X1 <= X0 or Y1 <= Y0 or k < .004: continue
        if (depth[Y0:Y1, X0:X1] < z0[j]).all(): continue
        gx, gy = np.meshgrid(np.arange(X0, X1), np.arange(Y0, Y1)); dx, dy = x1[j] - x0[j], y1[j] - y0[j]; q = np.clip(((gx - x0[j]) * dx + (gy - y0[j]) * dy) / max(dx * dx + dy * dy, 1e-6), 0, 1); d = np.hypot(gx - x0[j] - q * dx, gy - y0[j] - q * dy); D = depth[Y0:Y1, X0:X1]; free = (D > z0[j]).astype(np.float32)
        if rr > 3.:                                                          # a wide soft disc is one point of light: the place in its middle decides whether one sees it, otherwise the ground cuts it off in a straight line. Only what stands much nearer (the seed) still covers it sharply
            m2 = max(int(rr * .5), 1); xc, yc = int(np.clip((x0[j] + x1[j]) / 2, 0, w - 1)), int(np.clip((y0[j] + y1[j]) / 2, 0, h - 1)); u = min((rr - 3.) / 3., 1.); free = free * (1 - u) + u * float((depth[max(yc - m2, 0):yc + m2 + 1, max(xc - m2, 0):xc + m2 + 1] > z0[j]).mean()) * (D > .3 * z0[j])
        f = np.clip(1 - (d - rr * (1 - soft * .5)) / max(rr * soft, .7), 0, 1) * k
        if rr > 3.:                                                          # what a moving disc really leaves on the film: every point gets the share of the open shutter during which the disc lies over it (soft ends instead of a capsule)
            l = math.hypot(dx, dy); e = (dx / l, dy / l) if l > 1e-3 else (0., 1.); l = max(l, 1.6); s_ = (gx - (x0[j] + x1[j]) / 2) * e[0] + (gy - (y0[j] + y1[j]) / 2) * e[1]; p_ = (gx - (x0[j] + x1[j]) / 2) * e[1] - (gy - (y0[j] + y1[j]) / 2) * e[0]; c_ = np.sqrt(np.clip(rr * rr - p_ * p_, 0, None)); f = f * (1 - u) + u * alpha[j] * np.clip(np.minimum(s_ + c_, l / 2) - np.maximum(s_ - c_, -l / 2), 0, None) / l
        f = f * free; c = cov[Y0:Y1, X0:X1]; lum[Y0:Y1, X0:X1] = lum[Y0:Y1, X0:X1] * (1 - f[..., None]) + col[j] * f[..., None]; cov[Y0:Y1, X0:X1] = c + f * (1 - c)
    return a * (1 - cov[..., None]) + lum


_born = {}                                                                    # the lamps of every thirtieth of a second at which a spark was born


def flames(a, depth, V, t, stop, wicks=()):
    """flames stand upright and turn towards the camera, always in the shape of the simulation; their foot melts into the ground, so no straight edge shows. wicks: burning spouts of the drip torches"""
    F = fire.flames(t); W = np.array([[x, y, z + .07, .17, .24, 1., (t * 30 + 23 * i) % 64, 1.] for i, (x, y, z) in enumerate(wicks or ())]).reshape(-1, 8); F = np.concatenate([np.asarray(F, float).reshape(-1, 8), W])
    if not len(F): return a
    x, y, z = V(F[:, :3]); F = F[(z > .5)]; z = z[z > .5]; g = np.zeros(depth.shape, np.float32); up = np.array([0, 0, 1.]); rt = V.R[:, 0] - up * V.R[2, 0]; rt /= np.linalg.norm(rt); h, w = depth.shape
    for i in np.argsort(-z):
        f = F[i]; rn2 = abs(math.sin(round((f[6] - t * 30) % 64, 4) * 39.346 + 1.7) * 24634.6345) % 1; q, sw, st = sheet(int(f[5]) + int(rn2 > .5)); n = f[6] % 64; j = int(n); u = n - j; I = q[j, 0] * (1 - u) + q[(j + 1) % 64, 0] * u; ph, pw = I.shape; big = f[5] == 3; top = f[4] / (.44 if not big else .56); full = top * sw / st; part = min(max(f[3] / full, .3), 1.); cw = max(int(pw * part), 8); own = round((f[6] - t * 30) % 64, 4); rnd = abs(math.sin(own * 12.9898 + 4.1) * 43758.5453) % 1; x0 = int((.18 + .64 * rnd) * pw - cw / 2) if part < .9 else 0; x0 = min(max(x0, 0), pw - cw); I = I[:, x0:x0 + cw]
        if rnd * 7 % 1 > .5: I = I[:, ::-1]
        wide = full * cw / pw; e = np.clip(np.minimum(np.arange(cw) + .5, cw - .5 - np.arange(cw)) / (cw * .22), 0, 1); e = e * e * (3 - 2 * e); rise = (ph * (.03 if big else .06)) * (1 - e) + ph * (.02 if big else .05) * (.5 + .5 * np.sin(np.arange(cw) / cw * 9 + rnd * 40)); limb = 11.5 < t < 15.8 and f[2] > 4.; foot = np.clip((ph - 1 - np.arange(ph)[:, None] - rise[None]) / (ph * (.15 if limb else .03 if big else .05)), 0, 1); I = I * foot * e[None]
        # the flames on the falling limb of 699 flicker sideways
        o = f[:3] - up * .07; lean = rt * top * (.20 * math.sin(t * 5.3 + own * 7.) + .10 * math.sin(t * 11.7 + own * 3.)) if limb else 0.; C = np.array([o - rt * wide / 2 + up * top + lean, o + rt * wide / 2 + up * top + lean, o + rt * wide / 2, o - rt * wide / 2]); X, Y, Z = V(C)
        if (Z < .3).any(): continue
        X0, X1, Y0, Y1 = max(int(X.min()) - 1, 0), min(int(X.max()) + 2, w), max(int(Y.min()) - 1, 0), min(int(Y.max()) + 2, h)
        if X1 - X0 < 1 or Y1 - Y0 < 1: continue
        M = cv2.getPerspectiveTransform(np.float32([[0, 0], [cw, 0], [cw, ph], [0, ph]]), np.float32(np.stack([X - X0, Y - Y0], 1))); D = depth[Y0:Y1, X0:X1]; m = np.clip((D - z[i] + .30) / .6, 0, 1)
        if m.max() <= 0: continue
        r = max((X.max() - X.min()) / cw, 1e-3)
        if r < .6: I = cv2.GaussianBlur(I.astype(np.float32), (0, 0), .4 / r)
        T = cv2.warpPerspective(I.astype(np.float32), M, (X1 - X0, Y1 - Y0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT); g[Y0:Y1, X0:X1] += T * m * f[7]
    # thin gas glows deep orange, thick gas yellow; never white
    e = g[..., None]; body = 1 - np.exp(-e * 9.); hot = 1 - np.exp(-e * 3.); col = np.float32([1., .22, .018]) * (1 - hot) + np.float32([1., .50, .10]) * hot; glow = cv2.GaussianBlur(body[..., 0], (0, 0), w / 110.)[..., None] * np.float32([1., .34, .07])
    if t < 3.:                                                                  # the opening: the flames stand far behind the sharp plane, the lens turns every point into a disc
        r = coc(t, 1e4, V); n = int(r + 2); yy, xx = np.mgrid[-n:n + 1, -n:n + 1]; k = np.clip(r + .5 - np.hypot(xx, yy), 0, 1).astype(np.float32); k /= k.sum(); free = sm(.016, .05, depth)[..., None].astype(np.float32); light_ = cv2.filter2D((col * body * (.8 + 1.7 * hot)).astype(np.float32), -1, k, borderType=cv2.BORDER_REPLICATE) + glow * .3; return a + light_ * free * 1.9 * 2. ** -stop
    return a * (1 - .45 * body) + (col * body * (.8 + 1.7 * hot) + glow * .16) * 1.35 * 2. ** -stop


def coc(t, z, V):
    """radius in points of the disc a point at distance z becomes (the lens of seed_film: sharp at the seed)"""
    p, yaw, pit, f = film.view(t); d = math.hypot(p[0], p[1]) / math.cos(math.radians(pit)); u = (1 - math.cos(math.pi * min(max((t - 1.65) / 1.85, 0), 1))) / 2; return d * (.0245 + .0225 * u) * np.abs(1 / d - 1 / z) * V.f / 2


def bolt(a, depth, t, V, stop):
    import weather_flash as W
    f = W.flash(t)
    if f < .02: return a
    g = np.random.default_rng(4); ours = film.HOLD > 0; N = np.array([-8.6, 12.3]) if not ours else np.array([0., 0.]); zt = 69.5 if not ours else 83.4; top = np.array([N[0], N[1], zt])

    def split(p, k, wild=.085):
        out = p
        for j in range(k):
            q = [out[0]]
            for b, c in zip(out[:-1], out[1:]): d = np.linalg.norm(c - b); q += [(b + c) / 2 + g.normal(0, wild, 3) * d, c]
            out = q
        return out
    # the channel: down from the cloud in thousands of small bends, then along the dead trunk to where the limb sits
    main = split([top + [-30., 44., 330.], top + [-9., 12., 90.], top + [-1.2, 2., 14.], top], 8); rows = [(main, 1.)]; away = V.c[:2] - N; away = away / np.linalg.norm(away); side = np.array([-away[1], away[0]]); run = []
    for i in range(60): z = zt - i * .42; r = .30 + (zt - z) * (.022 if not ours else .16); an = 1.1 * math.sin(i * .31) + g.normal(0, .18); run.append(np.array([*(N + (away * math.cos(an) + side * math.sin(an)) * r), z]))
    rows.append((split(run, 2, .12), .8)); L = np.zeros(depth.shape, np.float32); w = depth.shape[1]
    for s in (620, 690, 740, 752, 761): b = main[min(s, len(main) - 2)]; ln = np.linalg.norm(b - top) * .5 + 1.; rows.append((split([b, b + np.array([g.uniform(-.6, .6), g.uniform(-.4, .4), -g.uniform(.3, .8)]) * ln], 6), .22))
    for P, k in rows:
        x, y, z = V(np.array(P))
        for i in range(len(x) - 1):
            if z[i] > 1 and z[i + 1] > 1 and max(abs(x[i]), abs(y[i]), abs(x[i + 1]), abs(y[i + 1])) < 3e4:
                xi, yi = int(min(max(x[i], 0), w - 1)), int(min(max(y[i], 0), depth.shape[0] - 1))
                if depth[yi, xi] < z[i] - 1.: continue
                cv2.line(L, (int(x[i] * 16), int(y[i] * 16)), (int(x[i + 1] * 16), int(y[i + 1] * 16)), k, max(1, int(round(w / 900 * (1.5 if k > .5 else .8)))), cv2.LINE_AA, 4)
    glow = cv2.GaussianBlur(L, (0, 0), w / 420) * 1.2 + cv2.GaussianBlur(L, (0, 0), w / 90) * 2.2; return a + (L[..., None] * 26 + glow[..., None] * np.float32([.8, .88, 1.1]) * 3) * f * 2. ** -stop


# snow thrown up by the limb of 2006: (second, middle x, y, compass of the piece in radians, half length, strength); filled from share/limb_hits.json, which roll.py writes
SNOWZ = ((-.89, .27), (-.18, .17), (-.72, 0.))                                   # height of the snow at the three pieces, and how much higher it lies on the uphill side: measured in the picture of 35.0 s with lead_snowz.py (the lowest corner of a piece lies under the snow)


def _hits():
    if "hits" not in _born:
        try: _born["hits"] = json.load(open("/root/work/holdstill/share/limb_hits.json"))
        except OSError: _born["hits"] = []
    return _born["hits"]


def powder(a, depth, V, C, r, dens, col):
    """fine snow in the air: every puff a soft hill of density without an edge; what stands in front covers it gradually. Worked out at half size"""
    D = cv2.resize(depth, None, fx=.5, fy=.5, interpolation=cv2.INTER_NEAREST); h, w = D.shape; x, y, z = V(C); x, y = x / 2, y / 2; S = np.zeros((h, w), np.float32)
    for j in np.where(z > .4)[0]:
        sg = max(r[j] * V.f / z[j] / 2 * .62, .6); n = int(sg * 2.9) + 1; X0, X1, Y0, Y1 = max(int(x[j]) - n, 0), min(int(x[j]) + n + 1, w), max(int(y[j]) - n, 0), min(int(y[j]) + n + 1, h)
        if X1 <= X0 or Y1 <= Y0: continue
        gx, gy = np.exp(-.5 * ((np.arange(X0, X1) - x[j]) / sg) ** 2), np.exp(-.5 * ((np.arange(Y0, Y1) - y[j]) / sg) ** 2); S[Y0:Y1, X0:X1] += (gy[:, None] * gx[None] * dens[j]).astype(np.float32) * np.clip((D[Y0:Y1, X0:X1] - z[j]) / (1.6 * r[j]) + .5, 0, 1)
    A = cv2.resize(1 - np.exp(-S), (a.shape[1], a.shape[0]), interpolation=cv2.INTER_LINEAR)[..., None]; return a * (1 - A) + np.float32(col) * A


def thrown(a, depth, t, V0, V1, light_, open_):
    """grains fly up and out along the whole piece and fall back, a thin cloud of the finest stays in the air and drifts off"""
    if not 34.79 < t < 36.0: return a
    for i, (th, x, y, z, an, half, k) in enumerate(_hits()):
        u = t - th; z, dz = SNOWZ[i]
        if u <= 0: continue
        g = np.random.default_rng(300 + i); n = int(4200 * k); s = g.uniform(-1, 1, n) * half; side = np.where(g.random(n) < .5, -1., 1.); d = np.array([math.cos(an), math.sin(an)]); q = np.array([-d[1], d[0]]); up = np.abs(g.normal(0, 5.2, n)) * np.clip(1.15 - .5 * np.abs(s) / half, .4, 1.) + .6; out = side * np.abs(g.normal(2., 1.7, n)); P = np.stack([x + d[0] * s + q[0] * side * .12, y + d[1] * s + q[1] * side * .12, z + side * dz + .05], 1); v = np.stack([q[0] * out + d[0] * g.normal(0, .4, n), q[1] * out + d[1] * g.normal(0, .4, n), up], 1); drag = np.where(np.arange(n) % 9 == 0, 2.4, 5.)
        # one in nine is a clump and flies on, the powder is stopped by the air
        def at_(e): e = max(e, 0.); w = ((1 - np.exp(-drag * e)) / drag)[:, None]; return P + v * w + np.array([0, 0, -1.]) * (9.81 / drag[:, None] * (e - w)) + np.array([.25, .1, 0]) * e * e
        A, B = at_(u - open_ / 2), at_(u + open_ / 2); live = B[:, 2] > z + side * dz - .02; fade = 1 - sm(.45, .95, u)
        if live.any() and fade > 0: a = dots(a, depth, V0, V1, A[live], B[live], (g.uniform(.0025, .0095, n) * np.where(np.arange(n) % 9 == 0, 2.6, 1.))[live], np.repeat(light_[None], int(live.sum()), 0), np.full(int(live.sum()), .85 * fade), soft=.9)
        m = int(620 * k); s = g.uniform(-1, 1, m) * half; side = g.uniform(-1, 1, m); e8 = 1 - math.exp(-8 * u); r = 10 ** g.uniform(-1.2, -.55, m) * (.45 + 1.5 * e8); rise = np.abs(g.normal(.50, .48, m)) * np.clip(1.2 - .7 * np.abs(s) / half, .3, 1.) * 1.35 * (1 - math.exp(-9. * u))
        C = np.stack([x + d[0] * s + q[0] * side * 1.3 * e8 + .3 * u, y + d[1] * s + q[1] * side * 1.3 * e8 + .12 * u, z + side * dz + .06 + rise], 1); al = float(sm(0., .03, u)) * (1 - float(sm(.08, .44, u)))
        if al > .002: a = powder(a, depth, V0, C, r, al * g.uniform(.08, .33, m) * (.13 / r) ** .5, light_ * .94)
    return a


def shed(a, depth, t, V0, V1, light_, open_):
    """the great limb of January 2006 seen from 84 m: snow bursts off its needles when it cracks and tears loose, a veil hangs in the air along its way down, and powder jumps up where it strikes"""
    import green_limb as GL, ground
    if not GL.T_CRACK < t < GL.T_HIT + 1.9: return a
    if "shed" not in _born:
        g = np.random.default_rng(77); n = 6000; k = np.arange(n); u = g.uniform(.05, 1, n); q = np.clip((u - .16) / .84, 0, 1); b = np.radians(228.); h = np.array([np.sin(b), np.cos(b), 0]); W = h * (1.9 + 9.5 * np.minimum(1, u[:, None] * 2.3) ** .8 + 2.2 * u[:, None]); W[:, 2] = 39.8 + 1.2 * u + 21. * q * q * (3 - 2 * q); W += g.normal(0, 1, (n, 3)) * (.5 + 1.5 * u[:, None])
        born = np.where(k < 900, GL.T_CRACK + .02 + g.uniform(0, .22, n) ** 1., np.where(k < 4400, GL.T_FREE + (GL.T_HIT - GL.T_FREE) * g.uniform(0, 1, n) ** .8, GL.T_HIT + .30 * u + g.uniform(0, .05, n))); at0, vel = np.zeros((n, 3)), np.zeros((n, 3))
        for i in range(n):
            def pos(e): R, m = GL.limb(2006.06, min(max(e, 0.), GL.T_HIT + .30)); return W[i] @ R.T + m
            at0[i] = pos(born[i]); vel[i] = (at0[i] - pos(born[i] - .03)) / .03
        ground_ = np.asarray(ground.height(at0[:, 0], at0[:, 1]), float); land_ = k >= 4400; at0[land_, 2] = ground_[land_] + .2; vel[land_] = np.stack([g.normal(0, 4.2, n), g.normal(0, 4.2, n), np.abs(g.normal(4.5, 4.5, n)) + .5], 1)[land_]
        _born["shed"] = at0, vel * np.where(land_, 1., g.uniform(.15, .75, n))[:, None], born, land_, 10 ** g.uniform(-.75, 0., n), g.uniform(0, 6.28, n)
    P, v, born, land_, k, ph = _born["shed"]; e = t - born; live = (e > 0) & (e < 1.7)
    if not live.any(): return a
    w_ = 1 - float(sm(34.3, 34.8, t)); white = light_ * (.95 - .30 * w_) + float(light_ @ np.float32([.2126, .7152, .0722])) * .78 * w_                    # sunlit snow is white, not the blue of the sky
    P, v, e, land_, k, ph = P[live], v[live], e[live], land_[live], k[live], ph[live]; w = ((1 - np.exp(-3.2 * e)) / 3.2)[:, None]; C = P + v * w + np.stack([.5 * e + .25 * np.sin(ph + e * 2), .2 * e + .25 * np.cos(ph + e * 1.7), -(.9 + 1.1 * (1 - k)) * e], 1); r = (.07 + .62 * k * (.35 + .65 * (1 - np.exp(-2.6 * e)))) * np.where(land_, 2.1, 1.); al = np.clip(e / .05, 0, 1) * np.where(land_, 1 - sm(.30, 1.15, e), 1 - sm(.35, 1.65, e)) * np.where(land_, .085, .072)
    return powder(a, depth, V0, C, r, al * (.30 / r) ** .4, white)


def broken_top(a, depth, t, V, V0, V1, light_, open_, stop):
    """splinters, needles, steam of the stroke and dust of the impact (topfall.py)"""
    import topfall as TF, weather_flash as W
    T = film.real(t)
    if not TF.TS - .02 < T < 18.: return a
    p, r, d, c, no = TF.puffs(T); L = float(light_ @ np.float32([.2126, .7152, .0722])); f = W.flash(t)
    for k, col in ((2, np.float32([.62, .66, .50]) * L * .55), (1, np.float32([1.12, .82, .56]) * L * 1.25), (0, np.float32([.95, .97, 1.]) * L * (1.0 + 1.6 * f))):
        q = c == k
        for j in range(9 if k == 1 else 1):                                      # the cloud of the impact in nine layers, some lighter, some darker: it billows instead of standing there as one grey wall
            u = q & (no % 9 == j) if k == 1 else q
            if u.any(): a = powder(a, depth, V, p[u], r[u], d[u], col * (1. if k != 1 else (.62, 1.18, .86, 1.36, .74, 1.05, 1.30, .92, 1.22)[j]))
    A, s, c, al, i = TF.bits(T - open_ / 2); B, _, _, _, j = TF.bits(T + open_ / 2); both, x, y = np.intersect1d(i, j, return_indices=True)
    if len(both): col = np.float32([[.95, .62, .38], [.30, .20, .14], [.20, .25, .10]])[c[x]] * L * np.float32(np.random.default_rng(3).uniform(.6, 1.4, 9000))[both][:, None] * (1 + 1.2 * f); a = dots(a, depth, V0, V1, A[x], B[y], s[x] * .5, col, al[x] * .95, soft=.6)
    return a


def draw(a, depth, info, t, open=1 / 60., stop=0.):
    """stop = the exposure the picture will get, in stops: lights in the air are set against the finished picture"""
    h, w = a.shape[:2]; V = at(t, h, w); V0, V1 = at(max(t - open / 2, 0), h, w), at(min(t + open / 2, 45), h, w); fw = -V.R[:, 2]; l_ = a @ np.float32([.2126, .7152, .0722]); amb = float(np.percentile(l_, 78)); tint = np.median(a[l_ > amb], 0) if amb > 0 else np.ones(3); tint = np.float32(tint / max(float(tint @ np.float32([.2126, .7152, .0722])), 1e-6)); a = flames(a, depth, V, t, stop, info.get("wicks")); a = hero.layer(a, depth, V, t, stop); a = bolt(a, depth, t, V, stop)
    if t < 2.5:                                                              # sparks of the night fire: each a soft disc, rising while we fall
        n = 420; g = np.random.default_rng(23); d = 10 ** g.uniform(-.35, .95, n); an = np.where(g.random(n) < .75, np.radians(215) + g.uniform(-.62, .62, n), g.uniform(0, 6.283, n)); up = g.uniform(.10, .45, n); top = 1.1 + .35 * d; z0 = g.uniform(0, 1, n) * top; pos = lambda q: np.stack([np.sin(an) * d + .03 * d * np.sin(q * 2.3 + z0 * 9), np.cos(an) * d + .03 * d * np.cos(q * 1.9 + z0 * 7), (z0 + up * q) % top], 1); P = pos(t); z = np.maximum(V(P)[2], .05); r = coc(t, z, V) + .0006 * V.f / z; k = 10 ** g.uniform(-.75, .55, n) * (1 - sm(1.75, 2.4, t)) * np.clip(1.2 - P[:, 2] / top, 0, 1) * (.75 + .25 * np.sin(t * 13 + z0 * 40)); a = dots(a, depth, V0, V1, P, P + np.stack([0 * up, 0 * up, up * open], 1), r * z / V.f, (np.float32([[1., .43, .105]]) * 1.15 * 2. ** -stop * k[:, None]).astype(np.float32), np.clip(k * 1.1, 0, .9), soft=.12)
    s = light.val(light.FALL, t)
    if s > .01:                                                              # snow: three swarms, near ones large and soft
        scale = 1. if t > 5 else .06 + .10 * max(t - 3.5, 0)                       # at the seedling the camera is centimetres away: a small box
        for k, (box, n) in enumerate(((3.2, 420), (9., 1500), (26., 3400))):
            B = np.array([box] * 3) * scale; P = cloud(40 + k, int(n * s), B); g = np.random.default_rng(60 + k); sp = g.uniform(.8, 1.3, len(P)); fall = lambda q: P + np.stack([.55 * q * sp + .10 * np.sin(q * 5 + P[:, 2] * 9), .20 * q + .10 * np.cos(q * 4 + P[:, 0] * 9), -1.15 * q * sp], 1) * (1. if scale == 1. else .10); c = V.c + fw * B[0] * .45; A = wrap(fall(t - open / 2), c, B); d = fall(t + open / 2) - fall(t - open / 2); size = g.uniform(.0016, .0036, len(P)) * (1. if scale == 1. else .32); near_ = np.clip((np.linalg.norm(A - V.c, axis=1) - .8) / .9, 0, 1) if scale == 1. else 1.; a = dots(a, depth, V0, V1, A, A + d, size, np.repeat(tint[None] * amb * 1.25, len(P), 0), np.full(len(P), .85) * near_)
    a = thrown(a, depth, t, V0, V1, tint * amb * 1.15, open)
    a = shed(a, depth, t, V0, V1, tint * amb * 1.10, open)
    if film.HOLD: a = broken_top(a, depth, t, V, V0, V1, tint * amb, open, stop)
    r = light.val(light.RAIN, t)
    if r > .01:                                                              # rain: thin bright threads
        for k, (box, n) in enumerate(((3., 260), (9., 1500), (24., 3600))):
            B = np.array([box] * 3); P = cloud(80 + k, int(n * r), B); sp = np.random.default_rng(90 + k).uniform(7., 9., len(P)); q = lambda u: np.stack([.9 * u + 0 * sp, .4 * u + 0 * sp, -sp * u], 1); A = wrap(P + q(t - open / 2), V.c + fw * box * .45, B); a = dots(a, depth, V0, V1, A, A + q(open), np.full(len(P), .0011), np.repeat(tint[None] * amb * 1.7, len(P), 0), np.full(len(P), .62), soft=1.)
    n = 340; g = np.random.default_rng(7); life, ph = g.uniform(.5, 1.5, n), g.uniform(0, 9, n); dr, v = g.normal(0, .35, (n, 3)) * [1, 1, .3], g.normal(0, .55, (n, 3)) + [0, 0, 2.4]; size = g.uniform(.0015, .0035, n); c = np.floor((t + ph) / life); u = (t + ph) / life - c; tb = c * life - ph; o = np.zeros((n, 3)); pw = np.zeros(n)      # sparks rise from every fire. Each belongs to the place where it was born and keeps it while it lives, however the fire moves on
    for j in range(n):
        if not 3. < tb[j] < 36.75 or (tb[j] > 20 and j >= 150): continue
        q = round(tb[j] * 30) / 30.; F = _born.get(q)
        if F is None: F = _born[q] = fire.lamps(q)
        if len(F): m = np.cumsum(F[:, 3]); i = min(int(np.searchsorted(m, abs(math.sin(j * 12.9898 + c[j] * 78.233) * 43758.5453) % 1 * m[-1])), len(F) - 1); o[j] = F[i, :3]; pw[j] = min(1., F[i, 3] * 1.5) * min(1., m[-1] / 6)
    k = (1 - u) ** 1.2 * pw; q = k > .01
    if q.any(): J = np.arange(n)[q]; pos = lambda e: o[q] + dr[q] + v[q] * (e * life[q])[:, None] + np.stack([np.sin(e * 9 + J), np.cos(e * 7 + 2 * J), 0 * e], 1) * .18 * e[:, None]; a = dots(a, depth, V0, V1, pos(u[q]), pos(u[q] + open / life[q]), size[q], np.float32([[1., .40, .10]]) * 9. * 2. ** -stop * k[q][:, None].astype(np.float32), np.minimum(k[q], 1.) * .9)
    return a
