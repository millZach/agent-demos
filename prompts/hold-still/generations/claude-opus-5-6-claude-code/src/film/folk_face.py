"""Weathered skin for a close look: every man gets his own painted chart (calculated from the shape of his head, no photograph): lash line, eye sockets, sun lines, folds, stubble, sunburn, shine; and his own brows and lashes.
o = dict(line, stub, sun, sock, hollow, shine, freck: 0..1; burn, dust, neck, blotch = weather of the skin; pale = forehead above the hat line; brows = dict(dens, thick, arch, tilt, gap, long, z))"""
import numpy as np, math, os, hashlib, json
import folk_human as H, folk_dress as DR
from folk_human import unit
TEX = "/root/work/holdstill/tex/"; N = 1024; VERSION = 6
g_ = lambda a, w: np.exp(-(a / w) ** 2)
def st(a, b, q): t = np.clip((q - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def chart(h, u, F, uv):
    """second uv of the head piece (its own square) and, for every point of the picture, the place on the head at rest"""
    P = h.v0[u]; W = h.b["W"][:13380][u][:, h.I["head"]]; s = np.r_[0, np.cumsum([len(f) for f in F])]; hd = np.zeros(len(uv), bool)
    for i, f in enumerate(F):
        if W[f].min() > .05 or P[f][:, 2].min() > h.J[h.I["neck_01"]][2] - .10 * h.k / .1: hd[s[i]:s[i + 1]] = 1
    lo, hi = uv[hd].min(0), uv[hd].max(0); d = (hi - lo).max() * 1.02; q = np.where(hd[:, None], (uv - (lo + hi) / 2) / d + .5, 0.); pos = np.zeros((N, N, 3), np.float32); on = np.zeros((N, N), bool)
    for i, f in enumerate(F):
        if not hd[s[i]]: continue
        for a, b, c in [(0, j, j + 1) for j in range(1, len(f) - 1)]:
            A, B, C = (q[s[i] + j] * N - .5 for j in (a, b, c)); m0 = np.maximum(np.floor(np.minimum(np.minimum(A, B), C)).astype(int) - 1, 0); m1 = np.minimum(np.ceil(np.maximum(np.maximum(A, B), C)).astype(int) + 2, N); x, y = np.meshgrid(np.arange(m0[0], m1[0]), np.arange(m0[1], m1[1])); D = (B[0] - A[0]) * (C[1] - A[1]) - (C[0] - A[0]) * (B[1] - A[1])
            if abs(D) < 1e-9: continue
            v = ((x - A[0]) * (C[1] - A[1]) - (C[0] - A[0]) * (y - A[1])) / D; w = ((B[0] - A[0]) * (y - A[1]) - (x - A[0]) * (B[1] - A[1])) / D; t = 1 - v - w; e = -1.6 / max(1., abs(D) ** .5); m = (v > e) & (w > e) & (t > e); new = m & ~(on[y, x] & ((v < 0) | (w < 0) | (t < 0))); p = t[..., None] * P[f[a]] + v[..., None] * P[f[b]] + w[..., None] * P[f[c]]; pos[y[new], x[new]] = p[new]; on[y[new], x[new]] = 1
    return q, pos, on


def lash_roots(h):
    """[(side, upper?, points along the edge of the lid from the nose outwards)]"""
    out = []
    for sg, (a, b), gs in ((1, (14598, 14670), ("helper-l-eyelashes-1", "helper-l-eyelashes-2")), (-1, (14670, 14742), ("helper-r-eyelashes-1", "helper-r-eyelashes-2"))):
        q = h.v0[a:b]; c = (q.min(0) + q.max(0)) / 2
        for g in gs:
            i = np.concatenate([np.arange(x, y + 1) for x, y in h.b["vg"][g]]); p = h.v0[i]; d = np.linalg.norm(p - c, axis=1); x = p[:, 0] * sg; e = np.linspace(x.min(), x.max() + 1e-6, 12); R = []
            for j in range(11):
                m = np.flatnonzero((x >= e[j]) & (x < e[j + 1]))
                if len(m): R.append(p[m[np.argmin(d[m])]])
            out.append((sg, float(p[:, 2].mean()) > c[2], np.array(R)))
    return out


def noise3(P, scale, seed, octaves=3):
    """soft random numbers in space, mean 0, spread about 1"""
    r = np.random.default_rng(seed); v = 0; a = 1.; t = 0
    for o in range(octaves):
        q = (P - P.min(0)) * scale * 2 ** o + 1; n = np.ceil(q.max(0)).astype(int) + 3; G = r.normal(size=n).astype(np.float32).ravel(); i = q.astype(int); f = q - i; f = f * f * (3 - 2 * f); w = 0
        for c in range(8): d = np.array([c & 1, c >> 1 & 1, c >> 2]); j = i + d; w = w + G[(j[:, 0] * n[1] + j[:, 1]) * n[2] + j[:, 2]] * np.prod(np.where(d, f, 1 - f), 1)
        v = v + a * w * 1.7; t += a * a; a *= .55
    return v / math.sqrt(t)


def png(f, A):
    """(h, w) of 16 bit or (h, w, 3) of 8 bit"""
    import zlib, struct
    d16 = A.dtype == np.uint16; h, w = A.shape[:2]; B = (A.astype(">u2") if d16 else A).reshape(h, -1).view(np.uint8).reshape(h, -1); raw = np.c_[np.zeros((h, 1), np.uint8), B].tobytes(); ch = lambda t, x: struct.pack(">I", len(x)) + t + x + struct.pack(">I", zlib.crc32(t + x))
    with open(f + ".part", "wb") as o: o.write(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", w, h, 16 if d16 else 8, 0 if d16 else 2, 0, 0, 0)) + ch(b"IDAT", zlib.compress(raw, 5)) + ch(b"IEND", b""))
    os.replace(f + ".part", f)


def paint(h, k, o, u, F, uv):
    """-> (second uv, {c: colour, d: shine/stubble/pores, h: relief})"""
    key = hashlib.md5(json.dumps([VERSION, o, np.round(h.v0[:13380:97], 4).tolist()], sort_keys=True, default=float).encode()).hexdigest()[:10]; files = {q: f"{TEX}folk_face_{k}_{key}_{q}.png" for q in "cdh"}; q2, pos, on = chart(h, u, F, uv)
    if all(os.path.exists(f) for f in files.values()): return q2, files
    s = h.k / .1; r = np.random.default_rng(700 + k); v = h.v0[:13380]; ey = h.v0[14598:14742].mean(0); P = (pos[on] - [0, ey[1], ey[2]]) / s; x, y, z = P.T; ax = np.abs(x); mo = (DR.lips(h) - ey) / s; B = (v - [0, ey[1], ey[2]]) / s; front = st(.075, .045, y)
    f_ = B[(np.abs(B[:, 0]) < .012) & (B[:, 2] < -.015) & (B[:, 2] > mo[2] + .010)]; tip = f_[np.argmin(f_[:, 1])]; wg = B[(B[:, 2] > tip[2] - .012) & (B[:, 2] < tip[2] + .004) & (B[:, 1] < tip[1] + .020) & (np.abs(B[:, 0]) < .024)]; wx = min(np.abs(wg[:, 0]).max(), .0195); lp = (h.v0[H._c["lips"]] - ey) / s; mx = np.quantile(np.abs(lp[:, 0]), .97); ex = np.abs(h.v0[14598:14670, 0].mean()) / s
    col = np.ones((len(P), 3)); hgt = np.zeros(len(P)); sh = lambda m, c: np.multiply(col, 1 + np.asarray(m)[:, None] * (np.asarray(c) - 1), out=col); ln, sun, sock, hol, stub = (float(o.get(a, b)) * f for a, b, f in (("line", .5, 1.), ("sun", .6, 1.), ("sock", .5, .72), ("hollow", .4, .60), ("stub", .4, .9)))
    def line(p, w, dep, dark, side=0, wob=.0006):
        """one line of the skin: p = points (x, z), w = half width, dep = depth (metres), dark = how much darker"""
        p = np.asarray(p, float); n = 14; t = np.linspace(0, 1, n); T = np.linspace(0, 1, len(p)); c = np.stack([np.interp(t, T, p[:, 0]), np.interp(t, T, p[:, 1])], 1)
        for _ in range(3): c[1:-1] = (c[:-2] + 2 * c[1:-1] + c[2:]) / 4
        c[1:-1] += np.stack([np.interp(t[1:-1], np.linspace(0, 1, 5), r.normal(0, wob * 1.3, 5)) for _ in (0, 1)], 1); X = x * side if side else x; m = np.flatnonzero((X > c[:, 0].min() - 5 * w) & (X < c[:, 0].max() + 5 * w) & (z > c[:, 1].min() - 5 * w) & (z < c[:, 1].max() + 5 * w) & (y < .08)); best = np.full(len(m), 9.); at = np.zeros(len(m)); q = np.stack([X[m], z[m]], 1)
        for i in range(n - 1): a, b = c[i], c[i + 1]; e = b - a; l = np.clip(((q - a) @ e) / (e @ e + 1e-12), 0, 1); d = np.linalg.norm(q - a - l[:, None] * e, axis=1); j = d < best; best[j] = d[j]; at[j] = (i + l[j]) / (n - 1)
        tp = np.clip(np.minimum(at, 1 - at) * 5 + .15, 0, 1); d = best / w; hgt[m] -= dep * tp * (g_(d, 1.) - .35 * g_(d - 2.1, .9)); col[m] *= 1 - dark * tp[:, None] * g_(d, 1.25)[:, None] * np.array([.85, 1., 1.05])
    # broad tones: what makes a face readable from ten metres
    sh(sock * st(.022, .010, np.hypot((ax - ex) / 1.35, z - .007)) * front, (.60, .52, .47)); sh(.8 * sock * g_(ax - ex + .016, .007) * g_(z - .004, .010) * front, (.62, .52, .47)); sh(.65 * sock * g_((ax - ex) / 1.3, .012) * g_(z + .013 - 6 * (ax - ex) ** 2, .0045) * front, (.74, .64, .60))
    sh(hol * g_((ax - .049) * .8 + (z + .046) * .6, .017) * g_((z + .055), .030) * front, (.70, .62, .58)); sh(.55 * g_(ax - wx * .92, .0045) * g_(z - tip[2] - .012, .014) * st(tip[1] + .04, tip[1] + .02, y), (.80, .72, .70)); sh(.5 * g_(x, .016) * g_(z - (mo[2] - .0155), .0050) * front, (.74, .68, .66)); sh(.25 * st(.056, .070, ax) * st(-.03, .01, z) * front, (.80, .74, .70))
    n1, n2, n3 = noise3(P, 55, k, 3), noise3(P, 190, k + 40, 2), noise3(P, 20, k + 80, 2)
    # sun: nose, cheekbones, ears, lower lip; the forehead stayed pale under the hat
    red = np.maximum(g_(x, .013) * g_(z - tip[2] - .006, .018) * st(tip[1] + .035, tip[1] + .015, y), .75 * g_(ax - .045, .020) * g_(z + .026, .015) * front); red = np.maximum(red, .8 * st(.066, .074, ax) * g_(z + .012, .036) * st(.045, .06, y)); red = np.maximum(red, .35 * g_(z - .038, .012) * front); sh(np.clip(red * (1 + .35 * n1), 0, 1.3) * sun, (.98, .69, .60)); sh(np.clip(.30 + .14 * n1, 0, 1) * sun * .55, (.90, .78, .70)); sh(np.clip(n2 * .5 - .1, 0, 1) * .35, (.88, .74, .68)); sh(np.clip(n3 * .4, 0, 1) * .4, (.84, .80, .78)); sh(float(o.get("pale", .5)) * st(.040, .050, z + .0015 * n1), (1.30, 1.38, 1.42)); sh(st(-.095, -.125, z) * .5, (.86, .72, .66))
    # weather (24 December): no face is of one colour. Burnt and peeling nose, cheeks, ears and chin; throat and nape darker than the face; dust of the road where nobody wiped it off
    bn, du, nk, bl = (float(o.get(a, b)) for a, b in (("burn", .7), ("dust", .6), ("neck", .8), ("blotch", .6))); n4, n5, n6 = noise3(P, 30, k + 120, 3), noise3(P, 75, k + 160, 3), noise3(P, 24, k + 200, 3)
    hot = np.maximum.reduce([g_(x, .0135) * g_(z - tip[2] - .010, .024) * st(tip[1] + .040, tip[1] + .018, y), .95 * g_(ax - .043, .021) * g_(z + .029 - .10 * (ax - .043), .0165) * front, .9 * st(.066, .074, ax) * g_(z + .006, .032) * st(.045, .06, y), .45 * g_(x, .020) * g_(z - mo[2] + .034, .011) * front]) * np.clip(.85 + .42 * n4, .15, 1.35)
    sh(np.clip(hot * bn, 0, 1.2), (.97, .60, .50)); peel = st(.55, 1.15, n5) * st(.45, .85, hot); sh(peel * bn * .7, (1.22, 1.34, 1.36)); sh(st(.25, 1.05, n4) * bl * st(-.10, -.07, z) * front * (1 - .6 * np.clip(hot, 0, 1)), (.80, .67, .60)); sh(st(.20, 1.0, -n4) * bl * .55 * front, (1.10, 1.13, 1.12))
    th = st(-.080, -.108, z + .010 * n4) * (1 - .35 * st(.2, 1.1, n6)); sh(th * nk, (.70, .54, .47)); dst = np.clip(st(-.15, .95, n6 + .35 * n5) * (.45 + .55 * np.maximum(st(.040, .066, ax), st(-.050, -.075, z))) * (1 - .75 * np.clip(hot, 0, 1)), 0, 1); sh(dst * du, (.98, 1.12, 1.22)); sh(dst * du * st(.4, 1.1, n5) * .8, (.70, .66, .62))
    if o.get("freck"): fr = st(.95, 1.5, noise3(P, 420, k + 9, 1)) * st(.062, .03, ax) * g_(z + .020, .030) * front; sh(fr * o["freck"], (.72, .56, .46))
    # lips: dry, dark where they meet
    d_ = np.hypot(x / mx, (z - mo[2]) / .0085); lip = st(1.05, .72, d_) * st(.03, .02, y - mo[1]); sh(lip * .75, (.86, .74, .72)); sh(lip * g_(z - mo[2] + .001 + 3. * x * x * (1 if k in (4, 9) else .2), .0011), (.40, .32, .32))
    # shaved beard
    zm = z - mo[2]; jaw = st(.016, .004, zm - 9. * np.maximum(ax - .020, 0) ** 1.15) * st(-.085, -.058, zm) * st(.105, .080, y) * st(.080, .070, ax) * (1 - lip) * (1 - .6 * g_(ax - .016, .006) * g_(zm + .014, .007)); lipb = st(.026, .020, ax) * st(.003, .007, zm) * st(.021, .015, zm); jaw = np.maximum(jaw, lipb) * np.clip(.86 + .10 * n1, 0, 1.1)
    # lines
    ox = ex + .0165
    for sd in (1, -1):
        for a, l in zip((30, 9, -13, -33), (.016, .021, .020, .015)): a = math.radians(a + r.normal(0, 4)); l *= r.uniform(.75, 1.2) * (.6 + .6 * ln); line([(ox + .002, .001 + .004 * math.sin(a)), (ox + .002 + l * .5 * math.cos(a), .001 + (.004 + l * .55) * math.sin(a)), (ox + l * math.cos(a), .001 + (.004 + l) * math.sin(a) - .002)], .0009, .0007 * ln, .34 * ln, sd)
        for j, (zz, l) in enumerate(((-.0095, 1.), (-.0150, .8))): line([(ex - .012 * l, zz + .002), (ex, zz - .0020), (ex + .013 * l, zz + .0025)], .0011 + .0004 * j, .0006 * ln, .26 * ln, sd)
        line([(ex - .015, .0125), (ex, .0155), (ex + .016, .0100)], .0009, .0007, .34, sd)          # fold of the upper lid
        line([(wx + .0035, tip[2] + .007), (wx + .0085, tip[2] - .007), (mx + .0085, mo[2] + .008), (mx + .0105, mo[2] - .006)], .0027, .0009 * (.30 + ln), .14 + .20 * ln, sd); line([(mx + .003, mo[2] - .001), (mx + .0055, mo[2] - .010), (mx + .0045, mo[2] - .021)], .0018, .0006 * ln, .22 * ln, sd); line([(.0065 + r.normal(0, .0008), .014), (.0075, .024), (.0066, .031)], .0014, .0004 * ln, .17 * ln, sd)
    for j in range(4): zz = .031 + .0072 * j + r.normal(0, .0008); w_ = .036 - .003 * abs(j - 1.5) + r.normal(0, .003); line([(-w_, zz + .001 + r.normal(0, .001)), (-w_ * .45, zz + .0035), (0, zz + .0012), (w_ * .45, zz + .0035), (w_, zz + .0005 + r.normal(0, .001))], .0010, .0008 * ln, .30 * ln)
    for j in range(3): zz = mo[2] - .098 - .013 * j; line([(-.045, zz + .012), (0, zz), (.045, zz + .012)], .0018, .0004 * ln, .20 * ln)
    # edge of the lids with the roots of the lashes
    for sg, up, R in lash_roots(h):
        R = (R - [0, ey[1], ey[2]]) / s; best = np.full(len(P), 9.); m = np.flatnonzero((x * sg > 0) & (np.abs(z) < .03) & (ax < .06) & (y < .05))
        for a, b in zip(R[:-1], R[1:]): e = b - a; q = P[m] - a; l = np.clip(q @ e / (e @ e + 1e-12), 0, 1); best[m] = np.minimum(best[m], np.linalg.norm(q - l[:, None] * e, axis=1))
        sh(g_(best, .0016 if up else .0011) * (.92 if up else .60), (.16, .11, .09)); sh(g_(best, .0040) * (.35 if up else .22), (.60, .46, .42))
    gl = np.clip(float(o.get("shine", .5)) * np.maximum.reduce([g_(x, .010) * g_(z - tip[2] - .012, .020) * front, .8 * g_(ax - .044, .014) * g_(z + .022, .011) * front, .8 * g_(x, .035) * g_(z - .036, .014) * front, .5 * g_(x, .010) * g_(z - mo[2] + .035, .010) * front]) * (1 + .25 * n2), 0, 1)
    C, D, Hh = np.full((N, N, 3), .5, np.float32), np.zeros((N, N, 3), np.float32), np.full((N, N, 1), .5, np.float32); C[on] = np.clip(col, 0, 2) / 2; D[on] = np.stack([gl, np.clip(jaw * stub, 0, 1), st(.07, .03, ax)], 1); Hh[on] = np.clip(hgt / .006 + .5, 0, 1)[:, None]; os.makedirs(TEX, exist_ok=True); full = on.copy()
    for _ in range(9):                                                 # colours run a little over the seams
        for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            sf = np.roll(full, d, (0, 1)); m = sf & ~full
            for A in (C, D, Hh): A[m] = np.roll(A, d, (0, 1))[m]
            full = full | m
    png(files["c"], np.round(C[::-1] * 255).astype(np.uint8)); png(files["d"], np.round(D[::-1] * 255).astype(np.uint8)); png(files["h"], np.round(Hh[::-1, :, 0] * 65535).astype(np.uint16))
    print("painted", k, key, "nose", np.round(tip * 1000), "wing %.0f mouth %.0f eye %.0f mm" % (wx * 1000, mx * 1000, ex * 1000), flush=True); return q2, files


def add_uv(o, q):
    a = o.data.uv_layers.new(name="face"); a.data.foreach_set("uv", np.asarray(q, np.float32).ravel()); o.data.uv_layers.active_index = 0; o.data.uv_layers[0].active_render = True


def brows(h, seed, o, k=5):
    """brows and lashes as strands on the posed head"""
    from folk_tack import tree, near, cast
    b = dict(dens=1., thick=1., arch=1., tilt=0., gap=1., long=1., z=0., drop=.0010); b.update(o.get("brows", {})); r = np.random.default_rng(seed); v = h.v0; T = tree(v[:13380], [h.b["F"][i] for i in h.b["body"]]); s = h.k / .1; out = {}; P, D, L_, up = [], [], [], []
    for sg, (a, e) in ((1, (14598, 14670)), (-1, (14670, 14742))):
        c = v[a:e].mean(0); ph = r.uniform(0, 6.28, 3); tl = r.normal(0, .0008)
        for _ in range(int(900 * b["dens"])):
            u = r.beta(1.25, 1.35); 
            if r.random() > .72 + .28 * math.sin(17 * u + ph[0]) or r.random() > min(1, (.35 + u * 4)) * min(1, (1.08 - u) * 3.2): continue
            x = c[0] + sg * (-.0155 * b["gap"] + (.0385 * b["long"] - .0) * u) * s; th = .0030 * b["thick"] * (.75 + .5 * math.sin(math.pi * min(1, u * 1.2 + .1))) * (1 - .62 * u ** 2); z = c[2] + (.0158 + b["z"] + tl + b["arch"] * .0052 * math.sin(math.pi * min(1, u * .92 + .06)) - (.0004 + b["tilt"]) * u - b["drop"] * (1 - u) ** 1.6 + r.normal(0, .5) * th + .0005 * math.sin(9 * u + ph[1])) * s; p, m = cast(T, (x, -.4, z), (0, 1, 0))
            if p is None: continue
            P.append(p + m * .0003); D.append(unit(np.array([sg * (.62 + .50 * u), 0, .55 - 1.10 * u + r.normal(0, .22)]) + m * .25)); L_.append(.0088 * s * r.uniform(.55, 1.15) * (1.1 - .35 * u)); up.append(r.uniform(.0006, .0016))
    P, D, L_ = np.array(P), np.array(D), np.array(L_); X = np.zeros((len(P), k, 3)); X[:, 0] = P
    for j in range(1, k):
        q = X[:, j - 1] + D * (L_ / (k - 1))[:, None]
        for i in range(len(P)):
            c, m, d = near(T, q[i]); g = (q[i] - c) @ m
            if g < up[i]: q[i] += m * (up[i] - g)
        X[:, j] = q
    out["brow"] = X; Q = []
    for sg, upper, R in lash_roots(h):
        c = v[14598:14670].mean(0) if sg > 0 else v[14670:14742].mean(0)
        for t in r.uniform(.04, .98, 46 if upper else 22):
            i = t * (len(R) - 1); j = int(i); p = R[j] + (R[min(j + 1, len(R) - 1)] - R[j]) * (i - j); d0 = unit(p - c); d0 = unit(np.array([d0[0] * .9 + sg * .25 * (t - .3), -.75, (-.12 if upper else -.35)])); l = (.0075 if upper else .0045) * s * r.uniform(.7, 1.1); w = np.linspace(0, 1, k)[:, None]; Q.append(p + d0 * l * w + np.array([0, 0, 1.]) * l * (.45 if upper else -.10) * w ** 2)
    out["lash"] = np.array(Q); i = h.I["head"]; return {q: (x - h.J[i]) @ h.G[i].T + h.P[i] for q, x in out.items()}


def skin(name, img, files, tan=1., mul=(.405, .280, .200), hair=(.03, .02, .012), sat=.92):
    """the skin picture times the painted chart; pores, stubble and shine"""
    import folk_lib as L
    m = L.M(name); t = m.img(img, m.uv()); uv = m.n("ShaderNodeUVMap", dict(uv_map="face")).outputs[0]; C, D, Hh = (m.img(files[q], uv, raw=True).outputs[0] for q in "cdh"); hs = m.n("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = sat; m.t.links.new(t.outputs[0], hs.inputs["Color"]); c = m.mix(1., hs.outputs[0], tuple(x / tan for x in mul), "MULTIPLY"); c = m.n("ShaderNodeVectorMath", dict(operation="MULTIPLY"), i0=c, i1=C).outputs[0]; c = m.n("ShaderNodeVectorMath", dict(operation="SCALE"), i0=c); c.inputs["Scale"].default_value = 2.; c = c.outputs[0]
    sp = m.n("ShaderNodeSeparateColor", i0=D); gl, stb, por = sp.outputs[0], sp.outputs[1], sp.outputs[2]; dots = m.map(m.noise(1500, 2, .5), .42, .58, .55, 1.); c = m.mix(m.math("MULTIPLY", stb, dots), c, m.mix(1., c, (.34, .35, .40), "MULTIPLY")); we = m.math("MULTIPLY", m.attr("weath", "Fac"), m.map(m.noise(34, 4, .6), .30, .68, .55, 1.)); c = m.mix(we, c, m.mix(1., c, (.68, .50, .42), "MULTIPLY")); c = m.mix(m.math("MULTIPLY", m.attr("scalp", "Fac"), .85), c, hair); p1, p2 = m.noise(850, 3, .6), m.noise(260, 3, .55)
    ro = m.math("ADD", m.math("SUBTRACT", .60, m.math("MULTIPLY", gl, .26)), m.math("MULTIPLY", m.math("SUBTRACT", p2, .5), .22)); hh = m.math("ADD", m.math("MULTIPLY", m.math("SUBTRACT", Hh, .5), .006), m.math("ADD", m.math("MULTIPLY", p1, .00022), m.math("MULTIPLY", p2, .00035))); hh = m.math("ADD", hh, m.math("MULTIPLY", m.math("MULTIPLY", stb, dots), .00025))
    m.set(Base_Color=c, Roughness=ro, Specular_IOR_Level=.40, Subsurface_Weight=.10, Subsurface_Radius=(1., .35, .2), Subsurface_Scale=.006, Normal=m.bump(hh, 1.)); return m.m


def eyeball(name, iris=(.06, .035, .018)):
    import folk_lib as L
    m = L.M(name); a = m.attr("iris", "Fac"); c = m.mix(m.map(a, 24., 28.), tuple(x * .55 for x in iris), (.19, .150, .128)); c = m.mix(m.map(a, 40., 62.), c, (.17, .085, .070)); c = m.mix(m.map(a, 21., 25., 0, .7), c, tuple(x * .25 for x in iris)) if False else c; c = m.mix(m.map(a, 10., 11.5), (.003, .003, .003), c); m.set(Base_Color=c, Roughness=.10, Specular_IOR_Level=.5); return m.m
