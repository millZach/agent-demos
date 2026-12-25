"""Hold Still: from linear light (EXR from look.render) to the finished picture: air between camera and things, glow, lens, film curve, colour, grain. Changed only by the lead.
py/bin/python src/finish.py in.exr out.jpg|out.png [exposure=0] [haze=0] [hazecol=.55,.65,.8] [glare=0] [warm=0] [sat=1] [contrast=1] [grain=1] [seed=0] [bw=0]
exposure in stops. haze = share of air after 100 m (0 to 1). hazecol = colour of the air, in linear light before exposure (a good start is the colour of the sky near the horizon); 'auto' takes it from the picture's own sky.
glare = how much brighter the air gets towards the sun. bw=1 gives a black and white picture like the old photographs."""
import sys, os, json, numpy as np, cv2, OpenEXR
IN = np.array([[.842479062253094, .0423282422610123, .0423756549057051], [.0784335999999992, .878468636469772, .0784336], [.0792237451477643, .0791661274605434, .879142973793104]], np.float32)      # AgX by Troy Sobotka, fitted by Benjamin Wrensch
OUT = np.array([[1.19687900512017, -.0528968517574562, -.0529716355144438], [-.0980208811401368, 1.15190312990417, -.0980434501171241], [-.0990297440797205, -.0989611768448433, 1.15107367264116]], np.float32)
O = dict(exposure=0., haze=0., hazecol="auto", glare=0., warm=0., sat=1., contrast=1., grain=1., seed=0., bw=0., glow=.06, vignette=1., air=0., air_h=900., air_z=0., air_tint="1,1,1", haze_from=0., foot=0., leaf=0., bark=0.)
lum = lambda a: a @ np.float32([.2126, .7152, .0722])


def read(p):
    with OpenEXR.File(p) as f:
        c = {k: v.pixels for q in f.parts for k, v in q.channels.items()}; g = lambda e: next((c[k] for k in c if k.endswith(e)), None)
        rgb = g(".Combined"); m = g("Mist.Z")
        return rgb[:, :, :3].astype(np.float32), None if m is None else np.squeeze(m).astype(np.float32)


LAND = .05                                                                    # with a distance pass over 200 km: beyond this value there is either the plain in the west, up to 170 km away (all around it is far too), or sky mixed in


def rise(info, h, w):
    """how steeply every point of the picture looks up (1 = straight up, 0 = level)"""
    L = info["lens"] / 36.; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); D = np.stack([(xx + .5) / w - .5, -((yy + .5) / h - .5) * h / w, np.full((h, w), -L, np.float32)], -1); return (D @ np.float32(info["rot"])[2]) / np.linalg.norm(D, axis=-1)


def layers(m, st, dep, F, sky=0., up=None, low=0., L=None):
    """distance passes are averages: a point of 97 % leaf and 3 % sky gets a distance of 6 km. -> (F(distance) for every point, laid on its near and its far part, share of sky). sky = what F is worth for the sky itself.
    Lines and dots of one or two points that are farther than all around them are such mixtures and take the value next to them. up = rise(...): above eye level there is no plain, so a point next to pure sky, or in a window that holds both sky and something near (B), is a mixture with sky (thin twigs were washed out by the air of 200 km)."""
    w = m.shape[1]; b = np.ones((5, 5), np.uint8); k = np.ones((3, 3), np.uint8) if w < 1800 else b; m = m.astype(np.float32); hi = cv2.dilate(m, b); B = np.ones((max(5, w // 256 | 1),) * 2, np.uint8); twig = False if up is None else (up > .001) & ((hi > .9995) | ((cv2.dilate(m, B) > .9995) & (cv2.erode(m, B) <= .015)))
    ok = (m <= LAND) | ((m <= .9995) & (cv2.erode(m, b) > .015) & ~np.bool_(twig)); f = np.where(ok, F(st + m * dep), 0).astype(np.float32); own = ok & ~((m > 1400. / dep) & (cv2.erode(m, b) < .5 * m)); f = np.minimum(f, cv2.dilate(cv2.erode(np.where(own, f, 9).astype(np.float32), k), k))      # own: one ray of 24 into the sky makes 8.3 km, just under LAND; such a point took the smoke from the 5 x 5 points round it (black specks at every gap between needles). a leaf that stands alone among half open points keeps its own air (it lost all of it and was a black speck in the smoke)
    near = cv2.erode(np.where(own, f, 9).astype(np.float32), b); n = max(15, w // 85 | 1); o = own.astype(np.float32); c = cv2.blur(o, (n, n)); near = np.where(near < 9, near, np.where(c > .02, cv2.blur(np.where(own, f, 0).astype(np.float32), (n, n)) / np.maximum(c, .02), 0)); far = np.where((hi > .9995) | twig, sky, F(st + hi * dep)); q = np.where(ok, 0, np.clip((m - LAND) / (1 - LAND), 0, 1)); e = np.where(ok, f, near * (1 - q) + far * q).astype(np.float32); q = q.astype(np.float32)
    if up is None: return e, q
    # soft edges (blur, depth of field, fine twigs) of things nearer than 1.4 km in front of sky or far land: the distance tells how much background is in the point, each part gets its own air. Otherwise a leaf with 2 % sky counts as land 4 km away, and crowns get hard blocks and floating tufts
    N = 1400. / dep; one = ((m <= N) & (m <= 2.5 * cv2.erode(m, b) + 60. / dep)).astype(np.float32); f1 = np.where(one > 0, F(st + m * dep), 0).astype(np.float32); m1 = m * one; fn = np.zeros_like(m); mn = np.zeros_like(m); got = np.zeros(m.shape, bool)
    for z in (n, 3 * n, 9 * n, 27 * n):                                         # how far away is the thing itself: from its solid parts next to the point, for thin crowns from further around
        c = cv2.blur(one, (z, z)); k_ = ~got & (c > .015); fn[k_] = (cv2.blur(f1, (z, z))[k_] / c[k_]); mn[k_] = (cv2.blur(m1, (z, z))[k_] / c[k_]); got |= k_
    land = (cv2.erode(m, b) > .6 * m) & (hi < 1.6 * m) & (m < .9) & (m > N); land = cv2.dilate(cv2.morphologyEx(land.astype(np.uint8), cv2.MORPH_OPEN, np.ones((9, 9), np.uint8)), np.ones((7, 7), np.uint8)).astype(np.float32)      # land far away is even all around a point, an edge is not
    even = (cv2.erode(m, np.ones((1, 5), np.uint8)) > .6 * m) & (cv2.dilate(m, np.ones((1, 5), np.uint8)) < 1.6 * m) & (m < .9995) & (m > 4 * N) & (up < .03); land = np.maximum(land, cv2.morphologyEx(even.astype(np.uint8), cv2.MORPH_OPEN, np.ones((1, 9), np.uint8)).astype(np.float32))      # a far range that shows only as a thin strip above the horizon
    land = land * (1 - ((up > .03) & (m > .3))) * (1 - low * ((up > .001) & (m > .02)))                          # low = 1: the camera stands on the ground, there is no land above eye level farther than 4 km
    ln = land * (m < 20000. / dep); c = cv2.blur(ln, (3 * n, 3 * n)); d_ = np.maximum(c, 1e-6); ml = cv2.blur(m * ln, (3 * n, 3 * n)) / d_; k_ = (cv2.blur(one, (3 * n, 3 * n)) <= .015) & (c > .03) & (m > .5 * ml)      # trees on a far ridge are no soft edge of something near: they take the air of that ridge, not of our own tree far away in the picture
    fn = np.where(k_, cv2.blur(F(st + m * dep).astype(np.float32) * ln, (3 * n, 3 * n)) / d_, fn).astype(np.float32); mn = np.where(k_, ml, mn).astype(np.float32); got |= k_
    H = cv2.dilate(m, np.ones((n, n), np.uint8)); row = cv2.dilate(m, np.ones((3, 9 * n), np.uint8)); below = up <= .001; by = cv2.dilate(land, np.ones((n, n), np.uint8)) > 0
    H = np.where(below, np.minimum(row, .95), np.where(by, H, np.maximum(H, row))).astype(np.float32); open_ = np.where(below, 0, np.maximum((H > .9995) | ((up > .03) & (H > .3)), low * (H > .02))).astype(np.float32)     # what lies behind the edge. Below eye level it is the plain, never the sky, and it is equally far all along a row. Above: far land, if some shows close by, otherwise the farthest thing along the row, for all points of a crown alike (two rules side by side made light speckles)
    bg = open_ * sky + (1 - open_) * F(st + H * dep); share = np.clip((m - mn) / np.maximum(open_ + (1 - open_) * H - mn, 1e-6), 0, 1)      # in soft leaves no point is all sky: distances that no land has up there are sky, too
    w_ = np.where((one > 0) | ~got, 0, 1 - cv2.GaussianBlur(land.astype(np.float32), (0, 0), 1.)).astype(np.float32); f = (e * (1 - w_) + (fn * (1 - share) + bg * share) * w_).astype(np.float32); q = (q * (1 - w_) + open_ * share * w_).astype(np.float32); z = cv2.dilate((w_ > .01).astype(np.uint8), k if w < 1800 else np.ones((3, 3), np.uint8)) > 0
    if L is not None:                                                            # third result: how much of the point's own light the air swallows. A point of half leaf, half sky is half leaf in area, but nearly all its light is sky: weighted by area, edges of leaves kept too much light in smoke (light rim round every crown)
        L = np.minimum(L, 1e3).astype(np.float32); pure = ((m > .9995) | (land > .99)).astype(np.float32)

        def around(mask):                                                       # mean light of these points round about
            v = np.zeros_like(m); go = np.zeros(m.shape, bool)
            for y in (n, 3 * n, 9 * n, 27 * n): c = cv2.blur(mask, (y, y)); k2 = ~go & (c > .02); v[k2] = (cv2.blur(L * mask, (y, y))[k2] / c[k2]); go |= k2
            return cv2.GaussianBlur(np.where(go, v, L).astype(np.float32), (0, 0), n / 6.), go
        (Lb, gb), (Ln, gn) = around(pure), around(one); c = np.clip((Lb / np.maximum(Ln, 1e-7) - 1.5) / 1.5, 0, 1) * gb * gn; sh = share.astype(np.float32); k3 = np.ones((3, 3), np.uint8)      # c: is what lies behind clearly brighter than the leaves here?
        sc = np.clip(np.clip((L - Ln) / np.maximum(Lb - Ln, 1e-7), 0, 1), cv2.erode(sh, k3), cv2.dilate(sh, k3)); share = (cv2.medianBlur(sh, 3) * (1 - c) + sc * c).astype(np.float32)      # the colours are clean, the distances are noise of 24 rays: how much sky a point holds is read from its light, within the limits of the distances round it
        f = (e * (1 - w_) + (fn * (1 - share) + bg * share) * w_).astype(np.float32); q = (np.where(ok, 0, np.clip((m - LAND) / (1 - LAND), 0, 1)) * (1 - w_) + open_ * share * w_).astype(np.float32)
        part = lambda v: v * Lb / np.maximum(np.maximum(L, v * Lb + (1 - v) * np.minimum(Ln, Lb)), 1e-7); v1 = np.where(ok, 0, part(np.clip((m - LAND) / (1 - LAND), 0, 1))); v2 = part(share); g = (np.where(ok, e, near * (1 - v1) + far * v1) * (1 - w_) + (fn * (1 - v2) + bg * v2) * w_).astype(np.float32)
        G = np.log2(np.maximum(L, 1e-5)); y = max(5, w // 100 | 1); B_ = lambda v: cv2.blur(v, (y, y)); Gm = B_(G); Gv = B_(G * G) - Gm * Gm; t_ = np.clip(cv2.blur(w_, (y, y)) * 2.5 - .25, 0, 1)      # in the dark the air makes nearly all the light, and the distances of blurred twigs are chance: there the air follows the clean colours (guided filter), only where near and far are mixed all around

        def calm(v):
            v = np.where(z, cv2.medianBlur(v, 3), v); vm = B_(v); a_ = (B_(G * v) - Gm * vm) / (Gv + .15); b_ = vm - a_ * Gm; v2 = np.clip(B_(a_) * G + B_(b_), 0, 1)
            return (v * (1 - t_) + v2 * t_).astype(np.float32)
        return calm(f), np.where(z, cv2.medianBlur(q, 3), q), calm(g)
    return np.where(z, cv2.medianBlur(f, 3), f), np.where(z, cv2.medianBlur(q, 3), q)      # the colours are cleaned of noise by the renderer, the distances are not: single dark points


def valley(a, mist, info, o):
    """air that gets thinner with height (real mountain haze). air = light lost per kilometre at height air_z (metres above our tree's foot), air_h = height over which it falls to a third. The colour of the air is the picture's own sky just above the horizon, direction by direction."""
    h, w = a.shape[:2]; st, dep = info["mist"]; sky = mist > (.93 if dep >= 1e5 else .9995); L = info["lens"] / 36.; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); D = np.stack([(xx + .5) / w - .5, -((yy + .5) / h - .5) * h / w, np.full((h, w), -L, np.float32)], -1); D /= np.linalg.norm(D, axis=-1, keepdims=True); R = np.float32(info["rot"]); up = D @ R[2]; zc = info["cam"][2]; H = o["air_h"]

    def share(d): z = up * d if np.ndim(d) == 2 else np.zeros(1); t = np.where(np.abs(z) > .5, (1 - np.exp(np.clip(-z / H, -30, 8))) / np.where(np.abs(z) > .5, z, 1) * H, 1.); return 1 - np.exp(-np.maximum(o["air"] * d / 1000. * np.exp(-(zc - o["air_z"]) / H) * t, 0))
    lo = np.where(sky, up, 9.); r = lo.argmin(0); col = np.zeros((w, 3), np.float32); ok = lo.min(0) < 5
    for x in np.where(ok)[0]: y1 = r[x]; y0 = max(0, y1 - max(6, h // 24)); col[x] = np.median(a[y0:y1 + 1, x], 0)
    if ok.sum() < 8: base = np.float32([.55, .65, .8]) * float(np.percentile(lum(a), 90)); col[:] = base
    else:
        q = np.where(ok)[0]
        for c in range(3): col[:, c] = np.interp(np.arange(w), q, col[q, c])
        k = int(w * .12) | 1; col = cv2.GaussianBlur(np.pad(col, ((k, k), (0, 0)), mode="edge")[None], (0, 0), w * .04)[0][k:-k]
    air = np.broadcast_to(col[None], a.shape) * np.float32([float(x) for x in str(o["air_tint"]).split(",")])
    if o["glare"] > 0 and "sun_cam" in info: c = np.clip(D @ np.float32(info["sun_cam"]), 0, 1); air = air * (1 + o["glare"] * (c ** 6 * 1.2 + c ** 40 * 2.5))[..., None] * np.float32([1.04, 1., .95])
    if dep >= 1e5: zz = min(max((zc - 16.) / 18., 0.), 1.); x = np.clip(1 - up / .035, 0, 1); e = layers(mist, st, dep, share, sky=(share(np.full((h, w), st + dep, np.float32)) * x * x * (3 - 2 * x) * zz).astype(np.float32), up=up, low=1 - zz * zz * (3 - 2 * zz), L=lum(a)); e, g = e[0][..., None], e[2][..., None]
    else: e = g = np.where(sky, 0, share(st + mist * dep))[..., None]
    return a * (1 - g) + air * e


def curve(a):
    a = np.maximum(a, 1e-10) @ IN; x = np.clip((np.log2(np.maximum(a, 1e-10)) + 12.47393) / 16.5, 0, 1); x2 = x * x; x4 = x2 * x2
    return 15.5 * x4 * x2 - 40.14 * x4 * x + 31.96 * x4 - 6.868 * x2 * x + .4298 * x2 + .1191 * x - .00232


def finish(a, mist=None, info=None, **k):
    o = dict(O); o.update(k); info = info or {}; a = np.nan_to_num(np.maximum(a, 0), posinf=1e3); h, w = a.shape[:2]; s = w / 2560.
    if o["haze"] > 0 and mist is not None:
        st, dep = info.get("mist", [0., 400.]); d = st + mist * dep; f = 1 - (1 - o["haze"]) ** (np.maximum(d - o["haze_from"], 0) / 100.); far = mist > .995
        if o["hazecol"] == "auto": col = np.median(a[far], 0) if far.mean() > .002 else np.float32([.55, .65, .8]) * float(np.percentile(lum(a), 90))
        else: col = np.float32([float(x) for x in str(o["hazecol"]).split(",")])
        air = np.broadcast_to(np.float32(col), a.shape).copy()
        if o["glare"] > 0 and "sun_cam" in info:
            L = info["lens"] / 36.; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); D = np.stack([(xx + .5) / w - .5, -((yy + .5) / h - .5) * h / w, np.full((h, w), -L, np.float32)], -1); D /= np.linalg.norm(D, axis=-1, keepdims=True); c = np.clip(D @ np.float32(info["sun_cam"]), 0, 1)
            air *= (1 + o["glare"] * (c ** 6 * 1.2 + c ** 40 * 2.5))[..., None] * np.float32([1.04, 1., .95])
        f = np.where(far, 0, f)[..., None]; a = a * (1 - f) + air * f
    if o["air"] > 0 and mist is not None and "rot" in info: a = valley(a, mist, info, o)
    a = a * 2. ** o["exposure"]
    if o["warm"]: a = a * np.float32([1 + .12 * o["warm"], 1., 1 - .14 * o["warm"]])
    # light that spreads in the lens
    b = np.minimum(a, 30.); g = np.zeros_like(b); small = cv2.resize(b, (w // 4, h // 4), interpolation=cv2.INTER_AREA)
    for r, q, t in ((3, .40, (1, 1, 1)), (14, .30, (1.03, 1, .96)), (60, .20, (1.07, 1, .92)), (190, .10, (1.1, 1, .88))):
        f = cv2.GaussianBlur(b, (0, 0), r * s) if r < 5 else cv2.resize(cv2.GaussianBlur(small, (0, 0), max(r * s / 4, .6)), (w, h), interpolation=cv2.INTER_LINEAR); g += q * f * np.float32(t)
    a = a * (1 - o["glow"]) + g * o["glow"]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); u, v = (xx - w / 2 + .5) / (w / 2), (yy - h / 2 + .5) / (w / 2); r2 = u * u + v * v; a *= (1 / (1 + .17 * o["vignette"] * r2) ** 2)[..., None]
    for c, m in ((0, 1.00035), (2, .99965)): a[:, :, c] = cv2.remap(a[:, :, c], (u / m * (w / 2) + w / 2 - .5), (v / m * (w / 2) + h / 2 - .5), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    if o["bw"]: a = np.repeat((a @ np.float32([.12, .42, .46]))[..., None], 3, -1)                # old plates see blue well and red badly
    y = np.clip(curve(a) @ OUT, 0, 1).astype(np.float32); l = lum(y)[..., None]
    if o["leaf"]:                                                                # sunlit needles lean a little too far to yellow: turn only that small range of colours towards green, as in the photographs; brightness stays
        q = cv2.cvtColor(y, cv2.COLOR_RGB2HSV); ed = lambda lo, hi, v: (lambda u: u * u * (3 - 2 * u))(np.clip((v - lo) / (hi - lo), 0, 1)); H_ = q[..., 0]; tw = ed(44, 56, H_) * (1 - ed(68, 86, H_)) * ed(.06, .18, q[..., 1]); q[..., 0] = H_ + 9. * o["leaf"] * tw; q[..., 1] *= 1 - .06 * o["leaf"] * tw; z = cv2.cvtColor(q.astype(np.float32), cv2.COLOR_HSV2RGB); y = np.clip(z * (l / np.maximum(lum(z)[..., None], 1e-4)), 0, 1)
    if o["bark"]:                                                                # sunlit sequoia bark is golden orange in the photographs, ours leans to pink: turn only that small range
        q = cv2.cvtColor(y, cv2.COLOR_RGB2HSV); ed = lambda lo, hi, v: (lambda u: u * u * (3 - 2 * u))(np.clip((v - lo) / (hi - lo), 0, 1)); H_ = q[..., 0]; tw = ed(7, 14, H_) * (1 - ed(27, 37, H_)) * ed(.16, .32, q[..., 1]); q[..., 0] = H_ + 5. * o["bark"] * tw; q[..., 1] = np.clip(q[..., 1] * (1 + .18 * o["bark"] * tw), 0, 1); z = cv2.cvtColor(q.astype(np.float32), cv2.COLOR_HSV2RGB); y = np.clip(z * (l / np.maximum(lum(z)[..., None], 1e-4)), 0, 1)
    m = .42 + (l - .42) * 1.16 * o["contrast"]; m = np.where(m > .62, .62 + .40 * (1 - np.exp(-np.maximum(m - .62, 0) / .36)), m); m = np.where(m < .10, .10 * np.exp((m - .10) / .10 * .85), m); y = y * (m / np.maximum(l, 1e-4)); l = m
    if not o["bw"]:
        y = l + (y - l) * 1.12 * o["sat"]; n = lambda lo, hi: np.clip((l - lo) / (hi - lo), 0, 1); y = y + (1 - n(.08, .40)) * np.float32([-.006, .001, .008]) + n(.60, .95) * np.float32([.010, .003, -.012])
    rng = np.random.default_rng(int(1000 + o["seed"])); n = cv2.GaussianBlur(rng.normal(size=(h, w, 3)).astype(np.float32), (0, 0), max(.62 * s, .4)); n /= n.std(); n = .8 * n.mean(-1, keepdims=True) * 1.7 + .3 * n; q = np.clip(l, 0, 1)
    y = y + n * .0085 * (2.2 if o["bw"] else 1.) * o["grain"] * (.35 + 2.6 * q * (1 - q)); y = np.clip(y, 0, 1) * .985 + .012
    return (np.clip(y, 0, 1) * 255 + rng.random((h, w, 1)).astype(np.float32) - .5).clip(0, 255).round().astype(np.uint8)


if __name__ == "__main__":
    P = [x for x in sys.argv[1:] if "=" not in x]; k = {}
    for x in sys.argv[1:]:
        if "=" in x: n, v = x.split("=", 1); k[n] = v if n in ("hazecol", "air_tint") else v if n == "patch" else float(v)
    a, m = read(P[0])
    if "patch" in k:                                                             # a part drawn again, set in with a soft edge: patch=file.exr@x,y (left upper corner in pixels); several with ;
        for q in k.pop("patch").split(";"):
            f, at, *only = q.split("@"); x, y = (int(v) for v in at.split(",")); b, _ = read(f); h, w = b.shape[:2]; e = np.zeros((h, w), np.float32)
            for bx in (only[0].split("/") if only else [f"{x},{y},{x + w},{y + h}"]): x0, y0, x1, y1 = (int(v) for v in bx.split(",")); X, Y = np.arange(w) + x + .5, np.arange(h) + y + .5; e = np.maximum(e, np.clip(np.minimum(np.minimum(X - x0, x1 - X)[None], np.minimum(Y - y0, y1 - Y)[:, None]) / 9., 0, 1))      # @boxes: only these places, x0,y0,x1,y1/...
            e = (e * e * (3 - 2 * e))[..., None].astype(np.float32); a[y:y + h, x:x + w] = a[y:y + h, x:x + w] * (1 - e) + b * e; print("set in", f, w, h, "at", x, y)
    j = os.path.splitext(P[0])[0] + ".json"; info = json.load(open(j)) if os.path.exists(j) else {}
    y = finish(a, m, info, **k)[:, :, ::-1]; os.makedirs(os.path.dirname(os.path.abspath(P[1])), exist_ok=True); cv2.imwrite(P[1], y, [cv2.IMWRITE_JPEG_QUALITY, 94]); print(P[1], y.shape, "mean", round(float(y.mean()), 1), "linear middle", round(float(np.median(lum(a))), 4))
