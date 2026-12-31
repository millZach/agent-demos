"""Paints the wings scale by scale. ./W -p -m 6 -t 4 src/moth/wingtex.py  ->  cache/moth/wing_{F,H}_{col,aux}.png and wear_{F,H}_{L,R}.png
Every scale is a small rounded tile with one colour, taken from the pattern under its root. col = colour, aux = height, light that comes through, gloss.
wear = R alpha (torn edge, notches), G rubbed places."""
import os
import sys

import numpy as np
import torch
from PIL import Image

sys.path.insert(0, "/root/worlds/src/moth")
from common.card import card
import wingdef as W

Image.MAX_IMAGE_PIXELS = None
OUT = "/root/worlds/cache/moth"
os.makedirs(OUT, exist_ok=True)
RES = .00023
D = "cuda"
SL, SW = .0046, .0027             # length and width of a scale


def h2(i, j, s=0):
    """hash -> 0..1"""
    v = torch.sin(i * 127.1 + j * 311.7 + s * 74.7) * 43758.5453
    return v - torch.floor(v)


def noise(x, y, f, seed=0):
    x, y = x * f + seed * 17.3, y * f + seed * 5.1
    xi, yi = torch.floor(x), torch.floor(y)
    u, v = x - xi, y - yi
    u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
    a, b, c, d = h2(xi, yi, seed), h2(xi + 1, yi, seed), h2(xi, yi + 1, seed), h2(xi + 1, yi + 1, seed)
    return (a * (1 - u) + b * u) * (1 - v) + (c * (1 - u) + d * u) * v


def fbm(x, y, f, o=4, seed=0):
    s, a, t = 0, 1, 0
    for i in range(o):
        s = s + a * noise(x, y, f * 2 ** i, seed + i * 3)
        t += a
        a *= .55
    return s / t


def ss(x, a, b):
    t = ((x - a) / (b - a)).clamp(0, 1)
    return t * t * (3 - 2 * t)


def dist(P, Q):
    """distance of every P to the points Q, and which"""
    out, idx = [], []
    for p in P.split(200000):
        d = torch.cdist(p, Q)
        m, i = d.min(1)
        out.append(m)
        idx.append(i)
    return torch.cat(out), torch.cat(idx)


C = {k: torch.tensor(v, device=D, dtype=torch.float32) for k, v in dict(
    rust=(.265, .070, .024), deep=(.115, .030, .013), cream=(.66, .53, .37), tan=(.40, .285, .185), brown=(.050, .024, .014), umber=(.125, .070, .043),
    rose=(.40, .200, .170), gray=(.255, .205, .165), ochre=(.50, .285, .070), blue=(.150, .195, .275), black=(.0065, .0055, .006), white=(.80, .76, .70), pale=(.55, .42, .30)).items()}


def pattern(w, X, Y):
    """colour, light through, both as they would be without scales, on any grid"""
    P = torch.stack([X.ravel(), Y.ravel()], 1)
    vs = W.veins(w, .003)
    names = [k for k in vs if k != "x"]
    V = torch.tensor(np.vstack([vs[k] for k in names]), device=D, dtype=torch.float32)
    dv, _ = dist(P, V)
    dv = dv.view(X.shape)
    do = dist(P, torch.tensor(W.outer(w), device=D, dtype=torch.float32))[0].view(X.shape)
    de = dist(P, torch.tensor(W.outline(w), device=D, dtype=torch.float32))[0].view(X.shape)
    dr = torch.sqrt(X * X + Y * Y)
    d = dr / (dr + do)
    n1, n2, n3 = fbm(X, Y, 9, 4, 1) - .5, fbm(X, Y, 34, 3, 2) - .5, fbm(X, Y, 4, 3, 5) - .5
    arch = 1 - torch.exp(-(dv / .030) ** 2)                        # 0 on a vein, 1 between two
    k = torch.ones_like(X)[..., None]
    out = dict(dv=dv, do=do, de=de)

    def mix(c, col, a):
        return c * (1 - a[..., None]) + col * a[..., None]

    if w == "F":
        dd = d + n1 * .030 + n2 * .010
        c = C["umber"] * k
        c = mix(c, C["rust"], .55 * ss(dd, .50, .20))
        c = mix(c, C["gray"], .80 * ss(dd, .30, .60) * (.55 + .9 * (n1 + .5)).clamp(0, 1))
        c = mix(c, C["rust"], .55 * torch.exp(-((Y - .02 - .05 * X) / .085) ** 2) * ss(dd, .60, .44))
        costa = ss(Y - (.02 + .13 * X), -.02, .05) * ss(X, 1.3, .8)       # grey dusted leading edge
        c = mix(c, C["pale"], .50 * costa)
        a1 = dd - .235 - .030 * arch                                       # first pale band
        c = mix(c, C["deep"], .85 * ss(a1, -.13, -.01) * ss(a1, .004, -.004))
        c = mix(c, C["cream"], ss(a1, -.004, .004) * ss(a1, .030, .020))
        c = mix(c, C["brown"], .9 * ss(a1, .022, .028) * ss(a1, .052, .032))
        # main band: black, white, rust running out into rose
        b = dd - .640 - .034 * arch + .018 * torch.sin(Y * 9)
        c = mix(c, C["brown"], .75 * ss(b, -.085, -.012))
        c = mix(c, C["black"], ss(b, -.016, -.010) * ss(b, .002, -.002))
        c = mix(c, C["white"], ss(b, -.002, .002) * ss(b, .028, .020))
        c = mix(c, C["rust"], ss(b, .020, .030))
        c = mix(c, C["rose"], ss(b, .062, .120))
        c = mix(c, C["gray"], .75 * ss(b, .125, .185))
        c = mix(c, C["cream"], .35 * ss(b, .15, .21) * (n2 + .75))
        z = dd - .895 - .040 * arch + .030 * torch.exp(-(dv / .012) ** 2)   # dark zigzag line
        c = mix(c, C["cream"], .72 * ss(z, -.030, -.010))
        c = mix(c, C["brown"], ss(z, -.007, -.002) * ss(z, .012, .007))
        c = mix(c, C["tan"], .75 * ss(z, .012, .022))
        c = mix(c, C["pale"], .6 * ss(do, .020, .012))
        c = mix(c, C["brown"], .85 * ss(do, .0065, .0035))
        # spot at the end of the cell
        (sx, sy), sr = W.SPOT["F"]
        u, v = (X - sx) / (sr * .62), (Y - sy) / sr
        e = torch.sqrt(u * u + v * v) - .22 * torch.cos(3 * torch.atan2(v, u) + .5) + n1 * .3
        c = mix(c, C["black"], ss(e, 1.36, 1.24))
        c = mix(c, C["rust"], ss(e, 1.12, 1.02))
        c = mix(c, C["cream"], ss(e, .80, .68))
        c = mix(c, C["rose"], .6 * ss(e, .34, .10))
        # apex: rose field, small eye
        ax, ay = 1.600, -.046
        q = torch.sqrt((X - ax) ** 2 + (Y - ay) ** 2)
        c = mix(c, C["rose"], .85 * ss(q, .175, .085) * ss(z, .02, -.01))
        e2 = torch.sqrt(((X - ax) / 1.15) ** 2 + ((Y - ay) / .85) ** 2)
        c = mix(c, C["cream"], ss(e2, .050, .045))
        c = mix(c, C["black"], ss(e2, .043, .039))
        arc = torch.sqrt(((X - ax + .010) / 1.0) ** 2 + ((Y - ay - .004) / .85) ** 2)
        c = mix(c, C["blue"] * 1.5, ss(arc, .030, .027) * ss(arc, .019, .023) * ss(X - ax, .012, -.004))
    else:
        (ex, ey), R = W.EYE["H"]
        E0 = torch.sqrt(((X - ex) / 1.04) ** 2 + ((Y - ey) / .98) ** 2) / R
        E = E0 + n2 * .05 + n1 * .05
        dd = d + n1 * .030 + n2 * .010
        c = C["umber"] * k
        c = mix(c, C["rust"], .90 * ss(dd, .46, .16))
        c = mix(c, C["deep"], .55 * ss(dd, .20, .06))
        c = mix(c, C["gray"], .60 * ss(dd, .36, .60) * (.45 + 1.0 * (n1 + .5)).clamp(0, 1))
        c = mix(c, C["pale"], .45 * ss(Y - .16 * X, .05, .16))
        a1 = dd - .215 - .040 * arch
        c = mix(c, C["cream"], ss(a1, -.005, .005) * ss(a1, .036, .024))
        c = mix(c, C["brown"], .9 * ss(a1, .026, .034) * ss(a1, .075, .040))
        b = dd - .735 - .034 * arch - .045 * torch.exp(-(E0 / 1.45) ** 4)
        c = mix(c, C["brown"], .70 * ss(b, -.10, -.012))
        c = mix(c, C["black"], ss(b, -.016, -.010) * ss(b, .002, -.002))
        c = mix(c, C["white"], ss(b, -.002, .002) * ss(b, .030, .022))
        c = mix(c, C["rust"], ss(b, .022, .032))
        c = mix(c, C["rose"], ss(b, .055, .100))
        c = mix(c, C["pale"], .8 * ss(b, .105, .140))
        z = dd - .930
        zz = z + .026 * (1 - arch) + .010 * n2
        moon = ss(arch, .10, .42) * ss(zz, -.026, -.014) * ss(zz, .010 + .012 * n1, -.004)      # a dark half moon between every two veins
        c = mix(c, C["brown"], moon)
        c = mix(c, C["cream"], .55 * ss(z, .012, .024))
        c = mix(c, C["brown"], .85 * ss(do, .0065, .0035))
        # the eye. From outside in: dark cloud, thicker above like a brow, black ring with blue dust, yellow ring with rays, black pupil, white glint
        ang = torch.atan2(Y - ey, X - ex)
        up = torch.cos(ang - 1.25)                                              # towards the body and up
        c = mix(c, C["brown"], .92 * ss(E, 1.62 + .22 * up, 1.02))
        c = mix(c, C["rust"], .55 * ss(E, 1.30, 1.16) * ss(E, 1.02, 1.10) * (1 - .8 * ss(up, -.1, .7)))
        c = mix(c, C["black"], ss(E, 1.06 + .05 * up, 1.00 + .05 * up))
        blue = ss(E, .98, .90) * ss(E, .70, .80) * ss(up, -.25, .55)
        c = mix(c, C["blue"], .85 * blue)
        rays = fbm(ang * 2.2 + 9, E0 * .55, 7, 3, 8)
        iris = C["ochre"] * (.62 + .85 * rays)[..., None]
        iris = iris * (1 - .55 * ss(E, .52, .42))[..., None] + .10 * C["rust"] * ss(E, .52, .42)[..., None]
        ring = ss(E, .705, .680) * ss(E, .395, .415)
        c = c * (1 - ring[..., None]) + iris * ring[..., None]
        c = mix(c, C["cream"], .80 * ss(E, .705, .685) * ss(E, .640, .665))
        c = mix(c, C["black"], ss(E, .415, .395))
        g = torch.sqrt(((X - ex + .012) / 1.25) ** 2 + ((Y - ey - .034) / .85) ** 2) / R
        c = mix(c, C["white"], ss(g, .135, .100))
        out["E"] = E0
    c = mix(c, C["rust"] * .75, .60 * torch.exp(-(dv / .0052) ** 2) * ss(d, .97, .90) * (1 if w == "F" else ss(E0, 1.0, 1.25)))
    # large uneven patches, sun-bleached and rubbed
    c = c * (1 + .42 * n3 + .20 * n1)[..., None]
    lum = c.mean(-1)
    tr = (.10 + .80 * lum.clamp(0, .6)) * (1 - .8 * torch.exp(-(dv / .006) ** 2))
    out.update(col=c.clamp(.004, .9), tr=tr)
    return out


def sample(img, x, y, box):
    """bilinear; img (h,w,c), row 0 = y0"""
    x0, x1, y0, y1 = box
    g = torch.stack([(x - x0) / (x1 - x0) * 2 - 1, (y - y0) / (y1 - y0) * 2 - 1], -1)[None]
    return torch.nn.functional.grid_sample(img.permute(2, 0, 1)[None], g, align_corners=True, mode="bilinear", padding_mode="border")[0].permute(1, 2, 0)


def srgb(c):
    c = c.clamp(0, 1)
    return torch.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)


def save(name, a):
    Image.fromarray((a.clamp(0, 1) * 255 + .5).byte().flip(0).cpu().numpy()).save(f"{OUT}/{name}.png", compress_level=1)
    print("WROTE", name, tuple(a.shape), flush=True)


def wing(w):
    x0, x1, y0, y1 = box = W.BOX[w]
    nx, ny = int(round((x1 - x0) / .001)), int(round((y1 - y0) / .001))
    gy, gx = torch.meshgrid(torch.linspace(y0, y1, ny, device=D), torch.linspace(x0, x1, nx, device=D), indexing="ij")
    f = pattern(w, gx, gy)
    col, tr = f["col"], f["tr"][..., None]
    soft = torch.cat([col, tr, f["dv"][..., None]], -1)
    NX, NY = int(round((x1 - x0) / RES)), int(round((y1 - y0) / RES))
    xs = torch.linspace(x0, x1, NX, device=D)
    colo, auxo = [], []
    for ys in torch.linspace(y0, y1, NY, device=D).split(256):
        Y, X = torch.meshgrid(ys, xs, indexing="ij")
        wx = X + (fbm(X, Y, 14, 3, 21) - .5) * .022                      # rows are not perfect circles
        wy = Y + (fbm(X, Y, 14, 3, 22) - .5) * .022
        r = torch.sqrt(wx ** 2 + wy ** 2) + .10
        th = torch.atan2(wy, wx + .10)
        r = torch.sqrt((wx + .10) ** 2 + wy ** 2)
        row = torch.floor(r / SL)
        best = torch.full_like(X, 9e9)
        cx, cy, hh, id1, id2 = X.clone(), Y.clone(), torch.zeros_like(X), torch.zeros_like(X), torch.zeros_like(X)
        for back in (2, 1, 0):                                             # scales nearer to the root lie on top
            k = row - back
            rk = k * SL
            n = torch.round(6.28318 * (rk + SL) / SW)
            ph = h2(k, k * 0 + 3, 1)
            for side in (0, 1):
                a = (th + 3.2) / 6.4 * n + ph + side * .5
                j = torch.floor(a) + side * 1000.
                t = (a - torch.floor(a) - .5) * 1.0                      # across, -.5 .. .5
                q1, q2, q3 = h2(k, j, 2), h2(k, j, 3), h2(k, j, 4)
                L = SL * (1.55 + .55 * q1)
                s = (r - rk - side * SL * .42 - (q2 - .5) * SL * .5) / L         # along, 0 .. 1
                wdt = .60 + .16 * q3
                tt = (t + (q2 - .5) * .22) / wdt
                tip = 1 - .16 * (2 * tt) ** 2 * (1 + .6 * (q1 - .5)) - .05 * torch.cos(tt * 19 + q3 * 6)       # rounded, slightly toothed end
                ok = (s > 0) & (s < tip) & (tt.abs() < .5) & (q3 > .015)
                pr = k + side * .5
                take = ok & (pr < best)
                best = torch.where(take, pr, best)
                # middle of this scale in the plane, for its one colour
                am = (torch.floor(a) + .5 - ph - side * .5) / n * 6.4 - 3.2
                rm = rk + side * SL * .42 + L * .5
                cx = torch.where(take, X + (rm * torch.cos(am) - .10 - wx), cx)
                cy = torch.where(take, Y + (rm * torch.sin(am) - wy), cy)
                hs = .18 + .62 * s + (q1 - .5) * .55 * tt - .55 * tt * tt * 1.2 + .12 * (q2 - .5) + .035 * torch.cos(tt * 38)
                hh = torch.where(take, hs, hh)
                id1 = torch.where(take, q1 * .5 + h2(k, j, 9) * .5, id1)
                id2 = torch.where(take, h2(k, j, 11), id2)
        bare = best > 1e9
        jx, jy = (id1 - .5) * .0075, (id2 - .5) * .0075
        S = sample(soft, cx + jx, cy + jy, box)
        c = S[..., :3] * (.80 + .42 * id2)[..., None]
        odd = (h2(torch.floor(id1 * 9973), torch.floor(id2 * 9973), 5) > .965) & (id2 > .35) & (S[..., :3].mean(-1) > .035)       # some scales of a foreign colour: powdery look
        pale = C["pale"] * (.7 + .5 * id1)[..., None]
        c = torch.where(odd[..., None], .55 * c + .45 * pale, c)
        c = torch.where(bare[..., None], S[..., :3] * .45 + .03, c)
        c = c * (.86 + .22 * hh.clamp(0, 1))[..., None]                       # darker where the next one covers it
        colo.append(srgb(c))
        auxo.append(torch.stack([hh.clamp(0, 1), (S[..., 3] * (.85 + .3 * id1)).clamp(0, 1), .3 + .7 * id2], -1))
    save(f"wing_{w}_col", torch.cat(colo))
    save(f"wing_{w}_aux", torch.cat(auxo))
    save(f"wing_{w}_small", srgb(col))
    # ---- wear, a different one on every side
    poly = W.outline(w)
    ins = torch.tensor(W.inside(torch.stack([gx.ravel(), gy.ravel()], 1).cpu().numpy(), poly), device=D).view(gx.shape)
    sd = torch.where(ins, -f["de"], f["de"])
    om = np.random.default_rng(5 if w == "F" else 6)
    ol = W.outer(w)
    for si, side in enumerate("LR"):
        fr = fbm(gx, gy, 60, 4, 31 + si)
        fine = noise(gx, gy, 420, 40 + si)
        s = sd + .0045 * (fr - .35) + .0032 * (fine - .5)
        worn = ss(f["do"], .10, 0) * ss(fbm(gx, gy, 11, 3, 50 + si), .48, .70)
        s = s + .010 * worn * noise(gx, gy, 130, 60 + si)
        for q in range(9 if w == "F" else 7):                                   # notches: narrow wedges from the edge inwards
            i = om.integers(6, len(ol) - 6)
            p, tan = ol[i], ol[i + 3] - ol[i - 3]
            tan = tan / np.linalg.norm(tan)
            inn = np.array([-abs(tan[1]), -tan[0] * np.sign(tan[1] + 1e-9)])
            nrm = np.array([tan[1], -tan[0]])
            if np.dot(nrm, -p) < 0:
                nrm = -nrm
            nrm = nrm + tan * om.uniform(-.5, .5)
            nrm /= np.linalg.norm(nrm)
            deep, wide = om.uniform(.010, .050) if q else om.uniform(.075, .11), om.uniform(.004, .012) if q else .022
            a = (gx - p[0]) * float(nrm[0]) + (gy - p[1]) * float(nrm[1])
            b = -(gx - p[0]) * float(nrm[1]) + (gy - p[1]) * float(nrm[0]) + .004 * (fr - .5) * 3 + .003 * torch.sin(a * 160)
            wed = b.abs() - wide * (1 - a / deep).clamp(0, 1)
            cut = torch.where((a > -.03) & (a < deep), -wed, torch.full_like(a, -1.))
            s = torch.maximum(s, cut)
        al = ss(s, .0006, -.0006)
        rub = ss(fbm(gx, gy, 6, 4, 70 + si), .56, .74) * ss(f["do"], .30, .02) + .8 * ss(s, -.020, -.003) * fr
        streak = ss(noise(gx * .4 + gy * 1.0, gy * .4 - gx * .15, 38, 80 + si), .86, .96) * ss(fbm(gx, gy, 5, 2, 90 + si), .50, .62)
        save(f"wear_{w}_{side}", torch.stack([al, (rub + .6 * streak).clamp(0, 1), fr], -1))


with card():
    with torch.no_grad():
        for w in "FH":
            wing(w)
            torch.cuda.empty_cache()
# a look at all of it: open wings, flat
from PIL import ImageDraw  # noqa
prev = Image.new("RGB", (2400, 1300), (60, 60, 62))
for w, rot, org, z in (("H", -18, (1255, 640), 1), ("F", 20, (1265, 560), 1)):
    im = Image.open(f"{OUT}/wing_{w}_col.png")
    x0, x1, y0, y1 = W.BOX[w]
    s = 600
    im = im.resize((int((x1 - x0) * s), int((y1 - y0) * s)), Image.LANCZOS)
    al = Image.open(f"{OUT}/wear_{w}_R.png").split()[0].resize(im.size, Image.LANCZOS)
    im.putalpha(al)
    big = Image.new("RGBA", (2400, 2400))
    big.paste(im, (1200 + int(x0 * s), 1200 - int(y1 * s)))
    big = big.rotate(rot, Image.BICUBIC)
    for m in (0, 1):
        b = big.transpose(Image.FLIP_LEFT_RIGHT) if m else big
        ox = org[0] if not m else 2400 - org[0]
        prev.paste(b, (ox - 1200, org[1] - 1200), b)
os.makedirs("/root/worlds/out/moth", exist_ok=True)
prev.save("/root/worlds/out/moth/wingflat.jpg", quality=92)
im = Image.open(f"{OUT}/wing_H_col.png")
W_, H_ = im.size
im.crop((int(W_ * .42), int(H_ * .30), int(W_ * .42) + 1200, int(H_ * .30) + 900)).save("/root/worlds/out/moth/wingclose.jpg", quality=92)
