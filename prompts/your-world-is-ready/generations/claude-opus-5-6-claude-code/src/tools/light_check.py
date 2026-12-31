#!/usr/bin/env python3
"""light_check.py : does the light jump or flicker in a folder of joined pictures?   No card, under a minute for the whole film.

    ./W -f -p -m 2 -t 8 tools/light_check.py raw/rough2_film                 the whole film
    ./W -f -p -m 2 -t 8 tools/light_check.py raw/rough3_film 18.7 23.4       only these seconds
    words behind it: out=<folder>  top=<lines of each list, 12>  fps=60  p=<processes, 8>

Pictures: anything that ends in five digits and .jpg or .png, number = second x fps (every one, every second one, as they are there). The loop is looked at too when the first and the last picture are there.
What it does: brightness (0-255) of the whole picture and of 16 x 9 fields. Between two pictures the camera's way (zoom and shift) is found on the pictures themselves and taken out, so "light" below is what the
SAME THING got brighter or darker. "raw" is the picture as it is, with the camera. Lists, worst first:
    A  WHOLE PICTURE     flashes (comes and goes back within .25 s) and steps (stays)
    B  FLASHES IN FIELDS one place gets brighter or darker as a whole and goes back within .25 s, camera taken out
    C  STEPS IN FIELDS   one place gets brighter or darker as a whole from one picture to the next and stays
    D  BLINKS AT THE EDGE  raw: a field at the edge goes dark or bright for a moment (a gap that one sees for some pictures)
    E  RESTLESS          things that look different in every picture (noise, too few samples, gone for one picture and there again): how far a point stands out from BOTH its neighbours in time, followed for .4 s
                         with the camera and compared with how much fine drawing the place has; "x 2.5" = two and a half times as restless as the middle of the picture around it. Also: places and whole pictures
                         that are different in one picture only, and pictures that stand still
B and C leave out what is only something else that moves through the place (people, cars). It cannot know what a thing is: a large arm, a lid that closes, a sign that changes are in the lists too. Look at sheet.jpg: the worst places, five pictures each, the field framed.
Files: out/lead/light/<folder>/ list.txt, sheet.jpg, curve.png, numbers.npz (n, g = fields, d = light of the fields to the next picture, p = zoom and shift, e = how badly the camera's way was found, u = 1 only the light changed / 0 something moved, rest = E)"""
import os
for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[k] = "1"
import re
import sys
import time
import warnings
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image, ImageDraw

warnings.filterwarnings("ignore")
T0 = time.time()
LUM = np.array([.2126, .7152, .0722], np.float32)
GX, GY = 16, 9                                                        # fields of the lists
FX, FY = 32, 18                                                       # finer ones for the restless places


# ------------------------------------------------------------------------------------------- pictures
def load(p):
    im = Image.open(p)
    im.draft("RGB", (640, 360))
    a = np.asarray(im.convert("RGB").resize((320, 180), Image.BOX), np.float32) @ LUM
    return a, a.reshape(90, 2, 160, 2).mean((1, 3))


class Grid:
    def __init__(s, w, h):
        s.w, s.h = w, h
        s.X, s.Y = (q.astype(np.float32) for q in np.meshgrid((np.arange(w) + .5) / w * 2 - 1, ((np.arange(h) + .5) / h * 2 - 1) * 9 / 16))

    def warp(s, a, p):
        k = np.exp(p[0])
        x, y = (k * s.X + p[1] + 1) / 2 * s.w - .5, ((k * s.Y + p[2]) * 16 / 9 + 1) / 2 * s.h - .5
        x0, y0 = np.floor(x).astype(np.int32), np.floor(y).astype(np.int32)
        ok = (x0 >= 0) & (y0 >= 0) & (x0 < s.w - 1) & (y0 < s.h - 1)
        x0, y0 = x0.clip(0, s.w - 2), y0.clip(0, s.h - 2)
        fx, fy = x - x0, y - y0
        i = y0 * s.w + x0
        a = a.ravel()
        return (a[i] * (1 - fx) + a[i + 1] * fx) * (1 - fy) + (a[i + s.w] * (1 - fx) + a[i + s.w + 1] * fx) * fy, ok

    def fit(s, a, b, q, its):
        """b laid on a. Only the pattern counts (logarithm, even part taken off, far-off points weigh little), so a change of the light does not disturb it"""
        q = np.array(q, float)
        la = np.log1p(a)
        for _ in range(its):
            v, m = s.warp(b, q)
            lb = np.log1p(v)
            r = la - lb
            r = (r - np.median(r[m]))[m] if m.any() else r[m]
            if len(r) < 200:
                return 9.0, q
            gy, gx = np.gradient(lb)
            gx, gy = gx[m] * s.w / 2, gy[m] * s.h / 2 * 16 / 9
            J = np.stack([gx * s.X[m] + gy * s.Y[m], gx, gy], 1)
            Jw = J / (np.abs(r) + .03)[:, None]
            dq = np.clip(np.linalg.solve(Jw.T @ J + np.eye(3) * 1e-3, Jw.T @ r), -.05, .05)
            q = q + dq
            if np.abs(dq).max() < 4e-5:
                break
        return float(np.minimum(np.abs(r), .3).mean() + (0 if m.mean() > .5 else 9)), q


BIG, LOW = Grid(320, 180), Grid(160, 90)


def fields(a, b, q):
    """light of the 16 x 9 fields from a to b with the camera's way q taken out; how even the change is (1 = only the light, 0 = something else is there now)"""
    f = lambda z: z.reshape(GY, 20, GX, 20).sum((1, 3))
    v, ok = BIG.warp(b, q)
    c = f(ok.astype(np.float32))
    n = np.maximum(c, 1)
    A, V = a * ok, v * ok
    ma, mv = f(A) / n, f(V) / n
    d = mv - ma
    saa, sav, svv = f(A * A) / n - ma * ma, f(A * V) / n - ma * mv, f(V * V) / n - mv * mv
    rest = np.sqrt(np.maximum(svv - sav * sav / np.maximum(saa, 1e-3), 0))          # what is left when brightness and contrast of the field may change freely
    return np.where(c > 80, d, np.nan), np.abs(d) / (np.abs(d) + rest + .3)


def back(p):
    k = np.exp(-p[0])
    return p * 0 + (-p[0], -k * p[1], -k * p[2])


def boil(a, b, c, p, q):
    """how far picture b stands out from BOTH its neighbours, point by point (above both or below both), the neighbours laid on b: near 0 for all that moves or changes evenly. And the fine drawing of b"""
    f = lambda z: z.reshape(FY, 10, FX, 10).mean((1, 3))
    A, ok = BIG.warp(a, back(p))
    C, ok2 = BIG.warp(c, q)
    gy, gx = np.gradient(b)
    return f((np.maximum(b - np.maximum(A, C), 0) + np.maximum(np.minimum(A, C) - b, 0)) * (ok & ok2)), f(np.hypot(gx, gy))


def chunk(job):
    """job: list of (path, path of the next picture), and one pair more (or None) that is only looked at for its picture"""
    r, more = job
    I = [load(r[0][0])] + [load(b) for _, b in r]                     # 0.3 MB each
    q, E, Q = np.zeros(3), [], []
    for (a, sa), (b, sb) in zip(I, I[1:]):
        T = [LOW.fit(sa, sb, q, 12)]
        if T[0][0] > .02:                                             # not clearly right: look elsewhere too (a standing picture, faster ways)
            T += [LOW.fit(sa, sb, (z, 0, 0), 14) for z in (0.0, -.03, -.08, .02)]
        e, q = BIG.fit(a, b, min(T, key=lambda x: x[0])[1], 6)
        E.append(e); Q.append(q)
    R, W = [], []
    for i in range(len(r)):
        a, b = I[i][0], I[i + 1][0]
        soft = np.median(Q[max(0, i - 2):i + 3], 0)                   # the camera moves evenly: one picture alone may be measured badly
        e = BIG.fit(a, b, soft, 1)[0]
        Q2 = soft if e < 1.03 * E[i] + .001 else Q[i]
        W.append(Q2)
        R.append((E[i], Q2, *fields(a, b, Q2), I[i][0].reshape(GY, 20, GX, 20).mean((1, 3)), I[i + 1][0].reshape(GY, 20, GX, 20).mean((1, 3)), float(np.abs(a - b).mean())))
    if more:
        I.append(load(more[1]))
        W.append(BIG.fit(I[-2][0], I[-1][0], W[-1], 5)[1])
    none = (np.full((FY, FX), np.nan),) * 2
    return [(*x[:6], *boil(I[i][0], I[i + 1][0], I[i + 2][0], W[i], W[i + 1]), x[6]) if i + 2 < len(I) else (*x[:6], *none, x[6]) for i, x in enumerate(R)]


# ------------------------------------------------------------------------------------------- lists
def near(a, k, skip):
    """middle value of the neighbours in time (up to k pictures away, not the nearest ones)"""
    n = len(a)
    o = [j for j in range(-k, k + 1) if abs(j) > skip]
    I = np.arange(n)[:, None] + np.array(o)
    return np.nanmedian(np.where(((I >= 0) & (I < n)).reshape(I.shape + (1,) * (a.ndim - 1)), a[I.clip(0, n - 1)], np.nan), 1)


def bump(S, k):
    """how much a value stands out from both sides within k pictures: + bright, - dark. S: (time, ...)"""
    n = len(S)
    P = np.concatenate([np.repeat(S[:1], k, 0), S, np.repeat(S[-1:], k, 0)])
    W = np.lib.stride_tricks.sliding_window_view(P, k, 0)             # W[i] = P[i .. i+k-1]
    L, R = W[:n], W[k + 1:k + 1 + n]
    up, down = S - np.maximum(L.min(-1), R.min(-1)), np.minimum(L.max(-1), R.max(-1)) - S
    return np.where(up > down, np.maximum(up, 0), -np.maximum(down, 0))


def follow(a, p, i, k):
    """mean of a (one map of fine fields a picture, a[j] = picture j + 1) for the things of picture i + 1, over k pictures before and after, going with the camera"""
    X, Y = np.meshgrid((np.arange(FX) + .5) / FX * 2 - 1, ((np.arange(FY) + .5) / FY * 2 - 1) * 9 / 16)
    S, C = np.zeros((FY, FX)), np.zeros((FY, FX))

    def add(m, x, y):
        c, r = np.floor((x + 1) / 2 * FX).astype(int), np.floor((y * 16 / 9 + 1) / 2 * FY).astype(int)
        v = np.where((c >= 0) & (r >= 0) & (c < FX) & (r < FY), m[r.clip(0, FY - 1), c.clip(0, FX - 1)], np.nan)
        S[:], C[:] = S + np.nan_to_num(v), C + np.isfinite(v)
    add(a[i], X, Y)
    for way in (1, -1):
        x, y = X, Y
        for j in range(1, k + 1):
            h = i + way * j
            if not 0 <= h < len(a):
                break
            q = back(p[h + 1]) if way < 0 else p[h]                   # p[m]: from picture m to m + 1
            z = np.exp(q[0])
            x, y = z * x + q[1], z * y + q[2]
            add(a[h], x, y)
    return S / np.maximum(C, 1), C


def events(size, lim, s, gap):
    """size, lim: (time, y, x). Hits that lie near each other in time and place become one event"""
    I = np.argwhere(np.abs(size) > lim)
    I = I[np.argsort(-np.abs(size[tuple(I.T)]))] if len(I) else I
    out = []
    for i, y, x in I:
        for e in out:
            if abs(s[i] - s[e["i"]]) <= gap and any(abs(y - b) <= 2 and abs(x - c) <= 2 for b, c in e["f"]):
                e["t0"], e["t1"] = min(e["t0"], s[i]), max(e["t1"], s[i])
                e["f"].add((y, x))
                break
        else:
            out.append(dict(i=int(i), y=int(y), x=int(x), v=float(size[i, y, x]), t0=s[i], t1=s[i], f={(y, x)}))
    for e in out:
        e["score"] = abs(e["v"]) * len(e["f"]) ** .5
    return sorted(out, key=lambda e: -e["score"])


def where(e):
    ys, xs = [q[0] for q in e["f"]], [q[1] for q in e["f"]]
    c = "" if len(e["f"]) == 1 else f" ({len(e['f'])} fields, x {min(xs) * 80}-{max(xs) * 80 + 80}, y {min(ys) * 80}-{max(ys) * 80 + 80})"
    return f"x {e['x'] * 80 + 40} y {e['y'] * 80 + 40}{c}"


def main():
    a = [x for x in sys.argv[1:] if "=" not in x]
    o = dict(x.split("=", 1) for x in sys.argv[1:] if "=" in x)
    if not a or not os.path.isdir(a[0]):
        sys.exit(__doc__)
    D, fps, top = a[0].rstrip("/"), float(o.get("fps", 60)), int(o.get("top", 12))
    lo, hi = (float(a[1]), float(a[2])) if len(a) > 2 else (-1e9, 1e9)
    F = {}
    for x in sorted(os.listdir(D)):
        m = re.search(r"(?<!\d)(\d{5})\.(jpg|jpeg|png)$", x)
        if m and lo - 1e-6 <= int(m.group(1)) / fps <= hi + 1e-6:
            if int(m.group(1)) in F:
                sys.exit(f"two pictures with the number {m.group(1)} in {D}: {os.path.basename(F[int(m.group(1))])}, {x}")
            F[int(m.group(1))] = f"{D}/{x}"
    N = sorted(F)
    if len(N) < 12:
        sys.exit(f"only {len(N)} pictures (five digits, .jpg or .png) in {D} between {lo} and {hi}. EXR pictures: join them first")
    st = int(np.median(np.diff(N)))
    holes = [(x, y) for x, y in zip(N, N[1:]) if y - x != st]
    loop = N[0] == 0 and N[-1] + st == round(40.5 * fps)
    if loop:                                                          # begin in the dark before the square, so that the join lies in the middle
        c = next(i for i, x in enumerate(N) if x >= 37 * fps)
        N = N[c:] + N[:c]
    pairs = [(F[x], F[y]) for x, y in zip(N, N[1:])]
    P = int(o.get("p", 8))
    k = max(12, min(40, len(pairs) // (P * 4)))
    C = [(pairs[i:i + k], pairs[i + k] if i + k < len(pairs) else None) for i in range(0, len(pairs), k)]
    if P < 2:
        R = [r for q in map(chunk, C) for r in q]
    else:
        with ProcessPoolExecutor(P) as ex:
            R = [r for q in ex.map(chunk, C) for r in q]
    n, s = np.array(N), np.array(N) / fps
    e, p, d, u = np.array([r[0] for r in R]), np.stack([r[1] for r in R]), np.stack([r[2] for r in R]), np.stack([r[3] for r in R])
    g, bo, fine = np.stack([r[4] for r in R] + [R[-1][5]]), np.stack([r[6] for r in R[:-1]]), np.stack([r[7] for r in R[:-1]])       # bo[i]: picture i + 1 against its neighbours                      # raw fields of every picture
    lost = ~(e < .3)                                                    # camera's way not found: cut, black, or nothing the same
    d[lost] = np.nan
    bo[lost[:-1] | lost[1:]] = np.nan
    for x, y in holes:                                                # a hole is not a step
        if x in N[:-1]:
            i = N.index(x)
            d[i] = np.nan
            bo[max(0, i - 1):i + 1] = np.nan
    t = np.where(s >= 37 - 1e-6, s - 40.5, s) if loop else s          # goes on over the join
    clock = lambda x: f"{x + 40.5 if x < 0 else x:.3f}"
    say, pic = [], []
    w = lambda x="": (say.append(x), print(x, flush=True))
    w(f"{D}: {len(N)} pictures, {clock(t[0])} to {clock(t[-1])} s, every {'' if st == 1 else str(st) + '. '}picture of {fps:g} a second{', with the join of the loop' if loop else ''}")
    if holes:
        w("PICTURES MISSING after: " + ", ".join(f"{x} ({x / fps:.2f} s)" for x, y in holes[:12]) + (" ..." if len(holes) > 12 else ""))
    if lost.any():
        I = np.flatnonzero(lost)
        B = np.split(I, np.flatnonzero(np.diff(I) > 2) + 1)
        w("camera's way not found (a cut, black, or everything new; left out of B, C, E): " + ", ".join(f"{clock(t[b[0]])}-{clock(t[b[-1] + 1])}" for b in B[:12]))

    d0 = np.nan_to_num(d)
    S = np.concatenate([np.zeros((1, GY, GX)), np.cumsum(d0, 0)])     # light of a place, camera taken out, added up
    kw = max(1, round(.13 * fps / st))                                # up in .13 s and back in .13 s = a flash of at most .25 s
    kn = max(6, round(.5 * fps / st))

    # A
    M, m = g.mean((1, 2)), np.concatenate([[0], np.cumsum(np.nan_to_num(np.nanmean(d, (1, 2))))])
    w("\nA  WHOLE PICTURE")
    A = []
    for name, v, lim in (("light", m, .8), ("raw", M, 1.5)):
        b = bump(v, kw)
        ok = (np.abs(b) > np.maximum(lim, 3 * near(np.abs(b), kn, kw))) & (np.abs(bump(v, max(1, kw // 2))) > .4 * np.abs(b))       # the second: not the soft bottom of a slow fade
        for i in np.flatnonzero(ok):
            if abs(b[i]) == np.abs(b[max(0, i - kw):i + kw + 1]).max():
                A.append((abs(b[i]) * (1 if name == "light" else .8), i, f"FLASH {clock(t[i])} s: {name} {b[i]:+.1f} and back, picture {' '.join(f'{x:.0f}' for x in M[max(0, i - kw):i + kw + 1])}"))
    dl, dr = np.diff(m), np.diff(M)
    for name, v, lim, r in (("light", dl, 1.0, 4), ("raw", dr, 3.0, 4)):
        q = np.abs(v)
        ok = q > np.maximum(lim, r * near(q, max(4, round(.25 * fps / st)), 1))
        for i in np.flatnonzero(ok):
            if q[i] == q[max(0, i - 3):i + 4].max():
                A.append((q[i], i, f"STEP  {clock(t[i])} -> {clock(t[i + 1])} s: light {dl[i]:+.1f}, raw {dr[i]:+.1f} (picture {M[i]:.0f} -> {M[i + 1]:.0f})"))
    seen, B = [], []
    for z in sorted(A, key=lambda z: -z[0]):
        if all(abs(t[z[1]] - x) > .15 for x in seen):
            seen.append(t[z[1]]); B.append(z)
    for z in B[:top]:
        w("   " + z[2])
        pic.append((z[0] * 6, "A", z[1], None))
    if not B:
        w("   nothing")
    q = np.abs(dr)
    I = [i for i in np.argsort(-q) if q[i] == q[max(0, i - round(.5 * fps / st)):i + round(.5 * fps / st) + 1].max()][:5]
    w("   quickest changes, fast or slow, with the camera (raw, a picture): " + ", ".join(f"{clock(t[i])} s {dr[i]:+.1f}" for i in I))
    if loop:
        i = N.index(0) - 1
        w(f"   join of the loop {clock(t[i])} -> 0.000 s: light {dl[i]:+.2f}, raw {dr[i]:+.2f}, largest field {np.nanmax(np.abs(d[i])):.1f} (usual there {np.nanmedian(np.nanmax(np.abs(d[i - 15:i + 15]), (1, 2))):.1f})")

    # B, C, D
    b = bump(S, kw)
    top_b = np.abs(b) >= np.stack([np.abs(b)[max(0, i - kw):i + kw + 1].max(0) for i in range(len(b))]) - 1e-9
    ev = np.where(np.abs(d0) > 0, u, 0)                                # was it the light (1) or did something move through (0)? the largest change near the moment counts
    j = np.stack([np.abs(np.concatenate([np.zeros((kw, GY, GX)), d0, np.zeros((kw, GY, GX))])[i:i + 2 * kw]).argmax(0) for i in range(len(b))])
    even_b = np.take_along_axis(np.stack([np.concatenate([np.zeros((kw, GY, GX)), ev, np.zeros((kw, GY, GX))])[i:i + 2 * kw] for i in range(len(b))]), j[:, None], 1)[:, 0]
    LB = events(np.where(top_b & (even_b > .5), b, 0), np.maximum(3.0, 4 * near(np.abs(b), kn, kw)), t, .12)
    q = np.abs(d0)
    back = np.minimum(np.abs(np.roll(d0, 1, 0)) * (np.roll(d0, 1, 0) * d0 < 0), 1e9), np.abs(np.roll(d0, -1, 0)) * (np.roll(d0, -1, 0) * d0 < 0)
    LC = events(np.where((back[0] < .5 * q) & (back[1] < .5 * q) & (u > .5), d0, 0), np.maximum(3.0, 5 * near(np.maximum(q, .2), kn, 1)), t[:-1], .12)
    edge = np.zeros((GY, GX), bool)
    edge[[0, -1]] = edge[:, [0, -1]] = True
    kr = max(1, round(.17 * fps / st))
    r = bump(g, kr) * edge
    top_r = np.abs(r) >= np.stack([np.abs(r)[max(0, i - kr):i + kr + 1].max(0) for i in range(len(r))]) - 1e-9
    LD = events(np.where(top_r, r, 0), np.maximum(40.0, 4 * near(np.abs(r), kn, kr)), t, .12)
    for name, L, f in (("\nB  FLASHES IN FIELDS (light, comes and goes)", LB, "B"), ("\nC  STEPS IN FIELDS (light, stays)", LC, "C"), ("\nD  BLINKS AT THE EDGE (raw)", LD, "D")):
        w(f"{name}: {len(L)}")
        for x in L[:top]:
            i = x["i"]
            v = g[max(0, i - 3):i + 5, x["y"], x["x"]]
            w(f"   {clock(t[i])} s {where(x)}: {x['v']:+.0f}{' and back' if f != 'C' else ''}, field was {' '.join(f'{z:.0f}' for z in v)}" + (f"; goes on {clock(x['t0'])}-{clock(x['t1'])}" if x["t1"] - x["t0"] > .05 else ""))
            pic.append((x["score"] * (.4 if f == "D" else 1), f, i, (x["y"], x["x"])))

    # E
    w("\nE  RESTLESS (stands out from both its neighbours in time, followed with the camera)")
    zt, kf = t[1:-1], max(3, round(.2 * fps / st))
    H = []
    for h in np.arange(np.floor(zt[0] * 2) / 2, zt[-1], .5):
        k = np.flatnonzero((zt >= h) & (zt < h + .5) & np.isfinite(bo).any((1, 2)))
        for i in ([k[len(k) // 4], k[3 * len(k) // 4]] if len(k) > 3 else k[:1]):
            r, c = follow(bo, p, i, kf)
            v = np.where(c > kf * 1.2, r / (follow(fine, p, i, kf)[0] + 1.5), np.nan)
            mid = np.nanmedian(v)
            v = np.nan_to_num(v / max(mid, .12)) * (r > 2.5)
            for _ in range(3):
                y, x = np.unravel_index(v.argmax(), v.shape)
                if v[y, x] < 1.8:
                    break
                H.append((float(v[y, x]), i, int(y), int(x), float(r[y, x])))
                v[max(0, y - 2):y + 3, max(0, x - 2):x + 3] = 0
    T = []                                                            # the same thing at several moments becomes one line
    for x in sorted(H, reverse=True):
        for e_ in T:
            a_, b_ = (e_[0], x) if e_[0][1] < x[1] else (x, e_[0])
            if b_[1] - a_[1] > 1.1 * fps / st:
                continue
            X_, Y_ = (a_[3] + .5) / FX * 2 - 1, ((a_[2] + .5) / FY * 2 - 1) * 9 / 16
            for j in range(a_[1], b_[1]):
                q = p[j + 1]
                X_, Y_ = (X_ - 0) * np.exp(-q[0]) - np.exp(-q[0]) * q[1], Y_ * np.exp(-q[0]) - np.exp(-q[0]) * q[2]
            if abs((X_ + 1) / 2 * FX - .5 - b_[3]) < 2 and abs((Y_ * 16 / 9 + 1) / 2 * FY - .5 - b_[2]) < 2:
                e_.append(x)
                break
        else:
            T.append([x])
    T.sort(key=lambda e_: -e_[0][0] * len(e_) ** .5)
    for e_ in T[:top]:
        o_ = sorted(e_, key=lambda x: x[1])
        w("   " + ", ".join(f"{clock(zt[x[1]])[:-1]} s x {x[3] * 40 + 20} y {x[2] * 40 + 20}" for x in o_[:5]) + f": x {e_[0][0]:.1f} (stands out by {e_[0][4]:.0f} of 255)")
        pic.append((e_[0][0] * 5 * len(e_) ** .5, "E", e_[0][1] + 1, (e_[0][2] / 2, e_[0][3] / 2)))
    if not T:
        w("   nothing")
    L1 = []                                                           # a place that is different in one picture only
    for i in range(1, len(bo) - 1):
        if not np.isfinite(bo[i]).any():
            continue
        m_, c = follow(bo, p, i, kf)
        o_ = (m_ * c - np.nan_to_num(bo[i])) / np.maximum(c - 1, 1)       # the same thing in the pictures around
        v = np.where(c > kf, np.nan_to_num(bo[i]), 0) / (o_ + .7)
        v[np.nan_to_num(bo[i]) < 4] = 0
        y, x = np.unravel_index(v.argmax(), v.shape)
        if v[y, x] > 3.5:
            L1.append((float(v[y, x]), i, int(y), int(x), float(bo[i][y, x]), float(o_[y, x]), int((v > 3).sum())))
    L1.sort(key=lambda x: -x[0] * x[6] ** .5)
    w("   places that are different in ONE picture only: " + str(len(L1)))
    for x in L1[:max(3, top // 2)]:
        w(f"   {clock(zt[x[1]])} s x {x[3] * 40 + 20} y {x[2] * 40 + 20} ({x[6]} small fields): stands out by {x[4]:.0f} of 255, in the pictures around {x[5]:.1f}")
        pic.append((x[0] * 2 * x[6] ** .5, "E", x[1] + 1, (x[2] / 2, x[3] / 2)))
    q = np.nan_to_num(np.nanmean(bo, (1, 2)))
    k = [i for i in np.flatnonzero(q > np.maximum(1.5, 2.2 * near(q, kn, 1))) if q[i] == q[max(0, i - 2):i + 3].max()]
    k.sort(key=lambda i: -q[i])
    w("   whole pictures that do not fit between their neighbours: " + (", ".join(f"{clock(zt[i])} s ({q[i]:.1f}, usual there {near(q, kn, 1)[i]:.1f})" for i in k[:top]) or "none"))
    pic += [(q[i] * 8, "E", i + 1, None) for i in k[:4]]
    same = np.array([r[8] for r in R]) < .02
    w("   pictures that stand still (the same as the one before): " + (", ".join(f"{clock(t[i + 1])} s" for i in np.flatnonzero(same)[:top]) or "none"))

    # files
    out = o.get("out", f"out/lead/light/{os.path.basename(D)}" + (f"_{a[1]}_{a[2]}" if len(a) > 2 else ""))
    os.makedirs(out, exist_ok=True)
    np.savez_compressed(out + "/numbers.npz", n=n, g=g, d=d, p=p, e=e, u=u, rest=bo, fine=fine)
    CW, CH = 384, 216
    pic = sorted(pic, key=lambda x: -x[0])
    keep = []
    for x in pic:                                                     # the same moment only once
        if all(abs(t[x[2]] - t[y[2]]) > .12 or (x[3] and y[3] and max(abs(x[3][0] - y[3][0]), abs(x[3][1] - y[3][1])) > 3) for y in keep):
            keep.append(x)
    keep = keep[:14]
    im = Image.new("RGB", (CW * 5, (CH + 4) * max(1, len(keep))))
    dr_ = ImageDraw.Draw(im)
    for j, (_, f, i, q) in enumerate(keep):
        for c, h in enumerate(range(i - 2, i + 3)):
            if 0 <= h < len(N):
                x0, y0 = c * CW, j * (CH + 4)
                z = Image.open(F[N[h]])
                z.draft("RGB", (640, 360))
                im.paste(z.convert("RGB").resize((CW, CH), Image.BOX), (x0, y0))
                if q:
                    dr_.rectangle((x0 + q[1] * 24, y0 + q[0] * 24, x0 + q[1] * 24 + (12 if f == "E" else 24), y0 + q[0] * 24 + (12 if f == "E" else 24)), outline=(255, 60, 60))
                dr_.text((x0 + 4, y0 + 3), f"{f} {clock(t[h])} s  {M[h]:.0f}" + (f"  field {g[h, int(q[0]), int(q[1])]:.0f}" if q else ""), fill=(255, 255, 0), stroke_width=1, stroke_fill=(0, 0, 0))
    im.save(out + "/sheet.jpg", quality=88)
    W_, H_ = 60 + max(600, min(2400, int((t[-1] - t[0]) * 60))), 420
    cu = Image.new("RGB", (W_, H_), "white")
    q = ImageDraw.Draw(cu)
    X = lambda v: 40 + (v - t[0]) / (t[-1] - t[0]) * (W_ - 60)
    top_m = max(60, M.max() * 1.05)
    Y = lambda v: H_ - 30 - v / top_m * (H_ - 50)
    for v in range(0, int(top_m) + 1, 20):
        q.line((40, Y(v), W_ - 20, Y(v)), fill=(225, 225, 225)); q.text((6, Y(v) - 6), str(v), fill=(90, 90, 90))
    for v in np.arange(np.ceil(t[0]), t[-1] + .001, 1 if t[-1] - t[0] > 6 else .25):
        q.line((X(v), 20, X(v), H_ - 30), fill=(225, 225, 225)); q.text((X(v) - 8, H_ - 24), f"{v + 40.5 if v < 0 else v:g}", fill=(90, 90, 90))
    q.line([(X(x), Y(y)) for x, y in zip(t, M)], fill=(20, 70, 190), width=2)
    for z in B[:top]:
        q.line((X(t[z[1]]), 20, X(t[z[1]]), 34), fill=(210, 40, 40), width=3)
    cu.save(out + "/curve.png")
    w(f"\n{out}/list.txt, sheet.jpg (the worst places, five pictures each), curve.png, numbers.npz        {time.time() - T0:.0f} s")
    open(out + "/list.txt", "w").write("\n".join(say) + "\n")


if __name__ == "__main__":
    main()
