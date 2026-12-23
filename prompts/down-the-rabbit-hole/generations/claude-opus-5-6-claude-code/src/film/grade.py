"""The same grade as comp.py, compiled (numba) and in few passes over memory. About ten times faster, one processor thread per copy.
cache/venv/bin/python grade.py <exr dir> <glow.npz> <out dir> <frames|all> [--ext png|jpg] [--keep] [--ev x] [--dk x] [--haze x] [--fog x] [--bloom x] [--motes x] [--part i/n]
Tables (exposure, white balance, haze, fog, bloom, motes) live in comp.py and are read from there.
"""
import sys, os, math, time, glob, types
os.environ.setdefault('NUMBA_CACHE_DIR', '/root/work/alice/cache/numba'); os.environ.setdefault('NUMBA_NUM_THREADS', '1'); os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np, numba as nb
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comp as K
FPS, N, LENS = K.FPS, K.N, K.LENS
jit = nb.njit(cache=True, fastmath=True, nogil=True, error_model='numpy')


@jit
def small(a, k):
    h, w = a.shape[0] // k, a.shape[1] // k; o = np.zeros((h, w), np.float32); s = 1.0 / (k * k)
    for y in range(h):
        for x in range(w):
            t = 0.0
            for j in range(k):
                for i in range(k): t += a[y * k + j, x * k + i]
            o[y, x] = t * s
    return o


@jit
def calm(d, cap):
    """depth without its grain: where things are blurred each pixel's distance is an average of few samples. medians of three, across and down, twice: outlines stay"""
    h, w = d.shape; a = np.empty_like(d); b = np.empty_like(d)
    for y in range(h):
        for x in range(w): a[y, x] = min(d[y, x], cap)
    for _ in range(2):
        for y in range(h):
            for x in range(w): p, q, r = a[y, max(x - 1, 0)], a[y, x], a[y, min(x + 1, w - 1)]; b[y, x] = max(min(p, q), min(max(p, q), r))
        for y in range(h):
            for x in range(w): p, q, r = b[max(y - 1, 0), x], b[y, x], b[min(y + 1, h - 1), x]; a[y, x] = max(min(p, q), min(max(p, q), r))
    return a


@jit
def soft(m, g, cap, r):
    """the mean of m over the marked places round each pixel (g: how much a place is marked), over about r pixels: three running means across and down"""
    H, W = m.shape; a = np.empty((2, H, W), np.float32); b = np.empty((2, H, W), np.float32)
    for y in range(H):
        for x in range(W): a[0, y, x] = g[y, x] * min(m[y, x], cap); a[1, y, x] = g[y, x]
    for _ in range(3):
        for k in range(2):
            for y in range(H):
                t = 0.0
                for x in range(-r, W):
                    if x + r < W: t += a[k, y, x + r]
                    if x - r - 1 >= 0: t -= a[k, y, x - r - 1]
                    if x >= 0: b[k, y, x] = t
            c = np.zeros(W, np.float64)
            for y in range(-r, H):
                if y + r < H:
                    for x in range(W): c[x] += b[k, y + r, x]
                if y - r - 1 >= 0:
                    for x in range(W): c[x] -= b[k, y - r - 1, x]
                if y >= 0:
                    for x in range(W): a[k, y, x] = max(c[x], 0.0) / ((2 * r + 1) * (2 * r + 1))
    for y in range(H):
        for x in range(W): b[0, y, x] = a[0, y, x] / a[1, y, x] if a[1, y, x] > 1e-4 else min(m[y, x], cap)
    return b[0]


@jit
def glassy(m):
    """where the distance is nothing but noise. the layer is averaged over all rays: soft and right at blurred edges, but behind glass each ray is either sent back or let through, and the mean of a
    few hundred such draws jumps from pixel to pixel. how loud it is: how far points lie off the middle of their two neighbours, the median of sixteen places round about, against the whole range
    there: at a blurred edge the grain is a small part of the step, behind glass it is all there is"""
    H, W = m.shape; h, w = (H + 1) // 2, (W + 1) // 2; q = np.zeros((h, w), np.float32); o = np.empty_like(m); b = np.empty(16, np.float32)
    for y in range(h):
        for x in range(w):
            n = 0; py, px = min(2 * y, H - 1), min(2 * x, W - 1); lo = 1e9; hi = 0.0
            for j in (-4, -1, 1, 4):
                for i in (-4, -1, 1, 4):
                    yy, xx = min(max(py + j, 1), H - 2), min(max(px + i, 1), W - 2); lo = min(lo, m[yy, xx]); hi = max(hi, m[yy, xx])
                    b[n] = max(abs(2 * m[yy, xx] - m[yy, xx - 1] - m[yy, xx + 1]), abs(2 * m[yy, xx] - m[yy - 1, xx] - m[yy + 1, xx])) * .5; n += 1
            for i in range(1, n):
                v = b[i]; k = i - 1
                while k >= 0 and b[k] > v: b[k + 1] = b[k]; k -= 1
                b[k + 1] = v
            q[y, x] = min(max((b[7] / (hi - lo + 1e-3) - .12) / .08, 0.0), 1.0) * min(max((b[7] - .04) / .08, 0.0), 1.0)
    for y in range(H):
        for x in range(W):
            g = 0.0; ks = 0.0; cy, cx = y // 2, x // 2
            for j in (-2, -1, 0, 1, 2):
                for i in (-2, -1, 0, 1, 2):
                    e = 1.0 / (1 + i * i + j * j); g += e * q[min(max(cy + j, 0), h - 1), min(max(cx + i, 0), w - 1)]; ks += e
            o[y, x] = min(g / ks * 1.6, 1.0)
    return o


def clear(m, cap):
    """the noise behind glass gives way to its own mean over a few pixels. the same layer inside and outside, so there is no seam at the rim of a lamp glass (the plain depth layer had one: it
    jumps to the glass itself where that is seen edge on)"""
    g = glassy(m); return (1 - g) * np.minimum(m, np.float32(cap)) + g * soft(m, g, cap, max(2, round(m.shape[1] / 420)))


@jit
def airlight(q, dist, eye, P, E, C, sig):
    h, w = dist.shape; out = np.zeros((h, w, 3), np.float32); qw, qx, qy, qz = q; foot = 1.0 / (0.75 * w)
    for l in range(len(E)):
        if E[l] <= 1e-3: continue
        vx, vy, vz = P[l, 0] - eye[0], P[l, 1] - eye[1], P[l, 2] - eye[2]; D2 = vx * vx + vy * vy + vz * vz; iD = 1.0 / math.sqrt(D2 + 1e-6); core = max(0.022, foot * math.sqrt(D2)) ** 2; g = 0.62; amp = sig * E[l] / (4 * math.pi)
        for y in range(h):
            dy0 = (0.5 - (y + 0.5) / h) * h / w
            for x in range(w):
                dx0 = (x + 0.5) / w - 0.5; dz0 = -LENS; n = 1.0 / math.sqrt(dx0 * dx0 + dy0 * dy0 + dz0 * dz0); ax, ay, az = dx0 * n, dy0 * n, dz0 * n
                cx, cy, cz = qy * az - qz * ay + qw * ax, qz * ax - qx * az + qw * ay, qx * ay - qy * ax + qw * az
                rx, ry, rz = ax + 2 * (qy * cz - qz * cy), ay + 2 * (qz * cx - qx * cz), az + 2 * (qx * cy - qy * cx)
                t0 = rx * vx + ry * vy + rz * vz; ih = 1.0 / math.sqrt(max(D2 - t0 * t0, 0.0) + core); a = (math.atan((dist[y, x] - t0) * ih) + math.atan(t0 * ih)) * ih
                gap = t0 - dist[y, x]
                if gap > 0:      # the lamp is behind what is seen here: near the line to the lamp the air in front lies in shadow
                    u = min(gap * 25.0, 1.0); hh = dist[y, x] / (t0 * ih * 0.10); a *= 1 - u * u * (3 - 2 * u) * math.exp(-min(hh * hh, 50.0))
                c = t0 * iD; ph = 0.55 / (4 * math.pi) + 0.45 * (1 - g * g) / (4 * math.pi * max(1 + g * g - 2 * g * c, 1e-4) ** 1.5); v = amp * a * ph
                out[y, x, 0] += v * C[l, 0]; out[y, x, 1] += v * C[l, 1]; out[y, x, 2] += v * C[l, 2]
    return out


@jit
def lay_air(img, dist, air, dlo, mote, sig, fog):
    """air, fog and dust into the picture, in place"""
    H, W = dist.shape; h, w = dlo.shape; mh, mw = mote.shape[:2]
    for y in range(H):
        v = min(max((y + 0.5) * h / H - 0.5, 0.0), h - 1.0); y0 = int(v); y1 = min(y0 + 1, h - 1); fy = v - y0; mv = min(max((y + 0.5) * mh / H - 0.5, 0.0), mh - 1.0); my0 = int(mv); my1 = min(my0 + 1, mh - 1); gy = mv - my0
        for x in range(W):
            u = min(max((x + 0.5) * w / W - 0.5, 0.0), w - 1.0); x0 = int(u); x1 = min(x0 + 1, w - 1); fx = u - x0; a, b, c, d = (1 - fy) * (1 - fx), (1 - fy) * fx, fy * (1 - fx), fy * fx
            mu = min(max((x + 0.5) * mw / W - 0.5, 0.0), mw - 1.0); mx0 = int(mu); mx1 = min(mx0 + 1, mw - 1); gx = mu - mx0; ma, mb, mc, md = (1 - gy) * (1 - gx), (1 - gy) * gx, gy * (1 - gx), gy * gx
            D = dist[y, x]; q = 1.0 / (0.15 * D + 0.02)
            wa = a / (1 + ((D - dlo[y0, x0]) * q) ** 2) ** 2 + 1e-6 * a; wb = b / (1 + ((D - dlo[y0, x1]) * q) ** 2) ** 2 + 1e-6 * b; wc = c / (1 + ((D - dlo[y1, x0]) * q) ** 2) ** 2 + 1e-6 * c; wd = d / (1 + ((D - dlo[y1, x1]) * q) ** 2) ** 2 + 1e-6 * d; ws = wa + wb + wc + wd
            a, b, c, d = wa / ws, wb / ws, wc / ws, wd / ws; lo = a * dlo[y0, x0] + b * dlo[y0, x1] + c * dlo[y1, x0] + d * dlo[y1, x1]; r = min(1.0, D / max(lo, 0.02) / 0.8); Dm = min(D, 60.0); tr = math.exp(-sig * 0.85 * Dm); ff = 1 - math.exp(-sig * 3.0 * Dm)
            for k in range(3): img[y, x, k] = img[y, x, k] * tr + r * (a * air[y0, x0, k] + b * air[y0, x1, k] + c * air[y1, x0, k] + d * air[y1, x1, k]) + fog[k] * ff + ma * mote[my0, mx0, k] + mb * mote[my0, mx1, k] + mc * mote[my1, mx0, k] + md * mote[my1, mx1, k]


@jit
def specks(w, h, X, Y, Z, MX, MY, L, size, amount, foc, dist, fx, full):
    out = np.zeros((h, w, 3), np.float32); ap = 27.0 / 2.8 / 1000
    for i in range(len(X)):
        dd = Z[i]; coc = abs(ap * (dd - foc) / dd * 0.027 / max(foc - 0.027, .01)) / 0.036 * w / 2; r = math.hypot(max(coc, 0.45), 0.45)
        if r > 26: continue
        br = amount * size[i] * 2.2e-6 * (w / 2560) ** 2 / (dd * dd) * fx * fx / (2 * math.pi * r * r) / 6; ln = math.hypot(MX[i], MY[i]); m = int(min(max(1.0, ln / max(r, .7)), 40)); ext = int(2.5 * r + 1.5)
        for j in range(m):
            u = (j + 0.5) / m - 0.5; x, y = X[i] + MX[i] * u, Y[i] + MY[i] * u; x0, y0 = int(math.floor(x)) - ext, int(math.floor(y)) - ext
            for b in range(max(y0, 0), min(y0 + 2 * ext + 1, h)):
                gy = math.exp(-0.5 * ((b + .5 - y) / r) ** 2)
                for a in range(max(x0, 0), min(x0 + 2 * ext + 1, w)):
                    if dist[b, a] > dd:
                        g = gy * math.exp(-0.5 * ((a + .5 - x) / r) ** 2) * br / m
                        for k in range(3): out[b, a, k] += g * L[i, k]
    return out


@jit
def half(a):
    h, w = a.shape[0] // 2, a.shape[1] // 2; o = np.empty((h, w, 3), np.float32)
    for y in range(h):
        for x in range(w):
            for k in range(3): o[y, x, k] = 0.25 * (min(a[2 * y, 2 * x, k], 400.0) + min(a[2 * y, 2 * x + 1, k], 400.0) + min(a[2 * y + 1, 2 * x, k], 400.0) + min(a[2 * y + 1, 2 * x + 1, k], 400.0))
    return o


@jit
def blur(a, sig):
    r = max(1, int(3 * sig + 0.5)); g = np.empty(2 * r + 1, np.float32); s = 0.0
    for i in range(2 * r + 1): g[i] = math.exp(-0.5 * ((i - r) / sig) ** 2); s += g[i]
    g /= s; h, w = a.shape[:2]; t = np.empty_like(a); o = np.zeros_like(a)
    for y in range(h):
        for x in range(w):
            v0 = v1 = v2 = 0.0
            for i in range(-r, r + 1): xx = min(max(x + i, 0), w - 1); c = g[i + r]; v0 += c * a[y, xx, 0]; v1 += c * a[y, xx, 1]; v2 += c * a[y, xx, 2]
            t[y, x, 0] = v0; t[y, x, 1] = v1; t[y, x, 2] = v2
    for y in range(h):
        for i in range(-r, r + 1):
            yy = min(max(y + i, 0), h - 1); c = g[i + r]
            for x in range(w):
                for k in range(3): o[y, x, k] += c * t[yy, x, k]
    return o


@jit
def add_up(small_, big):
    """bilinear, added to the next larger level"""
    H, W = big.shape[:2]; h, w = small_.shape[:2]
    for y in range(H):
        v = min(max((y + 0.5) * h / H - 0.5, 0.0), h - 1.0); y0 = int(v); y1 = min(y0 + 1, h - 1); fy = v - y0
        for x in range(W):
            u = min(max((x + 0.5) * w / W - 0.5, 0.0), w - 1.0); x0 = int(u); x1 = min(x0 + 1, w - 1); fx = u - x0; a, b, c, d = (1 - fy) * (1 - fx), (1 - fy) * fx, fy * (1 - fx), fy * fx
            for k in range(3): big[y, x, k] += a * small_[y0, x0, k] + b * small_[y0, x1, k] + c * small_[y1, x0, k] + d * small_[y1, x1, k]


@jit
def expose(img, glow, k, M, vig):
    """bloom, white balance, exposure and the darker corners"""
    H, W = img.shape[:2]; h, w = glow.shape[:2]
    for y in range(H):
        v = min(max((y + 0.5) * h / H - 0.5, 0.0), h - 1.0); y0 = int(v); y1 = min(y0 + 1, h - 1); fy = v - y0; yy = (y + .5 - H / 2) / (W / 2)
        for x in range(W):
            u = min(max((x + 0.5) * w / W - 0.5, 0.0), w - 1.0); x0 = int(u); x1 = min(x0 + 1, w - 1); fx = u - x0; a, b, c, d = (1 - fy) * (1 - fx), (1 - fy) * fx, fy * (1 - fx), fy * fx; xx = (x + .5 - W / 2) / (W / 2)
            r, g, l = [img[y, x, i] * (1 - k) + k * (a * glow[y0, x0, i] + b * glow[y0, x1, i] + c * glow[y1, x0, i] + d * glow[y1, x1, i]) for i in range(3)]
            vg = 1 - vig * min((xx * xx + yy * yy) / 1.316, 1.2) ** 1.4
            for i in range(3): img[y, x, i] = max((M[i, 0] * r + M[i, 1] * g + M[i, 2] * l) * vg, 0.0)


@jit
def tame(img, a, lo, k):
    """skin lit by the lamps far below while the daylight above still sets the white balance turns orange: strong reds and oranges are led back towards the colour of skin in the shade"""
    H, W = img.shape[:2]
    for y in range(H):
        for x in range(W):
            r, g, b = img[y, x, 0], img[y, x, 1], img[y, x, 2]; m = min(g, b); d = r - m
            if r < g or r < b or d <= lo * r: continue
            h = 60 * (g - b) / d; w = min(max((h + 6) / 8, 0.0), 1.0) * min(max((44 - h) / 10, 0.0), 1.0) * a
            if w <= 0: continue
            s = d / r; f = 1 + w * ((lo + (s - lo) * k) / s - 1); l = .2126 * r + .7152 * g + .0722 * b
            img[y, x, 0] = l + (r - l) * f; img[y, x, 1] = l + (g - l) * f; img[y, x, 2] = l + (b - l) * f


@jit
def even(img, m):
    """a soft field of gains (m in stops, rows x columns x 3) over the whole picture"""
    H, W = img.shape[:2]; h, w = m.shape[:2]
    for y in range(H):
        v = min(max((y + 0.5) * h / H - 0.5, 0.0), h - 1.0); y0 = int(v); y1 = min(y0 + 1, h - 1); fy = v - y0
        for x in range(W):
            u = min(max((x + 0.5) * w / W - 0.5, 0.0), w - 1.0); x0 = int(u); x1 = min(x0 + 1, w - 1); fx = u - x0; a, b, c, d = (1 - fy) * (1 - fx), (1 - fy) * fx, fy * (1 - fx), fy * fx
            for k in range(3): img[y, x, k] *= 2.0 ** (a * m[y0, x0, k] + b * m[y0, x1, k] + c * m[y1, x0, k] + d * m[y1, x1, k])


@jit
def finish(img, amount, seed):
    """grain and dither, to 8 bit"""
    np.random.seed(seed); H, W = img.shape[:2]; n = np.empty((H + 2, W + 2), np.float32); o = np.empty((H, W, 3), np.uint8)
    for y in range(H + 2):
        for x in range(W + 2): n[y, x] = np.random.standard_normal()
    c0, c1 = 0.5706, 0.2147      # gaussian 0.62 px
    for y in range(H):
        for x in range(W):
            g = 0.0
            for j in range(3):
                cj = c0 if j == 1 else c1; g += cj * (c1 * n[y + j, x] + c0 * n[y + j, x + 1] + c1 * n[y + j, x + 2])
            r, gg, b = img[y, x, 0], img[y, x, 1], img[y, x, 2]; lum = min(max(.3 * r + .59 * gg + .11 * b, 0.0), 1.0); e = amount * 1.9 * g * (0.45 + 1.1 * math.sqrt(lum) * (1.15 - lum)) + (np.random.random() - .5) / 255
            for k in range(3): o[y, x, k] = int(min(max((img[y, x, k] + e) * 255 + .5, 0.0), 255.0))
    return o


def agx(cfgfile, look='AgX - High Contrast'):
    import PyOpenColorIO as ocio
    ocio.SetLoggingLevel(ocio.LOGGING_LEVEL_NONE); cfg = ocio.Config.CreateFromFile(cfgfile); lin = next(n for n in ('Linear Rec.709', 'Linear BT.709 I-D65', 'scene_linear') if cfg.getColorSpace(n)); disp = cfg.getDefaultDisplay()
    t = ocio.LegacyViewingPipeline(); t.setDisplayViewTransform(ocio.DisplayViewTransform(src=lin, display=disp, view='AgX')); t.setLooksOverrideEnabled(True); t.setLooksOverride(look); return t.getProcessor(cfg).getDefaultCPUProcessor()


def mote_table(f, eye, q, CP, CQ, P, E, C, foc, w, h):
    """where the specks are this frame and how the lamps light them (numbers only, drawn by specks())"""
    rng = np.random.default_rng(77); n = 5200; box = 3.2; base = rng.random((n, 3)) * box; size = rng.gamma(2.0, 0.5, n); drift = rng.normal(0, 0.035, (n, 3)); t = f / FPS; j0, j1 = max(f - 1, 0), min(f + 1, N)
    e0, e1 = (CP[f] + (CP[j1] - CP[j0]) / max(j1 - j0, 1) * s for s in (-.25, .25)); dq = CQ[j1] * np.sign(CQ[j1] @ q) - CQ[j0] * np.sign(CQ[j0] @ q); q0 = q - dq / max(j1 - j0, 1) * .25; q1 = q + dq / max(j1 - j0, 1) * .25; q0 /= np.linalg.norm(q0); q1 /= np.linalg.norm(q1); con = lambda a: np.array([a[0], -a[1], -a[2], -a[3]])
    zz = lambda ff: 0.86 * (float(np.interp(ff, [j0, f, j1] if j0 < f < j1 else [j0, j1], [CP[j0, 2], CP[f, 2], CP[j1, 2]] if j0 < f < j1 else [CP[j0, 2], CP[j1, 2]])) - CP[0, 2])
    where = lambda tt, ff: (base + drift * tt + np.array([0, 0, zz(ff)]) - eye + box / 2) % box - box / 2 + eye
    p = where(t, f); v = K.quat_rot(con(q), p - eye); z = -v[:, 2]; fx = LENS * w; X = w / 2 + v[:, 0] / np.maximum(z, 1e-3) * fx; Y = h / 2 - v[:, 1] / np.maximum(z, 1e-3) * fx; i = np.nonzero((z > 0.16) & (X > -20) & (X < w + 20) & (Y > -20) & (Y < h + 20))[0]
    rel = (where(t + 0.25 / FPS, f + 0.25) - where(t - 0.25 / FPS, f - 0.25)) - (e1 - e0); rel = np.where(np.abs(rel) > 1, 0, rel); vp = K.quat_rot(con(q1), p + rel / 2 - eye) - K.quat_rot(con(q0), p - rel / 2 - eye); MX = vp[:, 0] / np.maximum(z, .1) * fx; MY = -vp[:, 1] / np.maximum(z, .1) * fx
    on = E > 1e-3; d = p[i][:, None] - P[on][None]; L = ((E[on] / (4 * np.pi * ((d * d).sum(-1) + 0.01)))[..., None] * C[on][None]).sum(1)
    if t < 5: L = L + np.array([.9, 1.05, 1.2]) * 5.0 * max(0, 1 - t / 5)
    return X[i], Y[i], z[i], MX[i], MY[i], L, size[i], fx


def depth(oiio, path, first, cap):
    """metres to what each pixel shows. Blender writes the mist layer as a part of its own in the file; without it the haze would be wrong, so there is no stand-in"""
    m = None
    for i in range(first.nsubimages):
        ib = first if i == 0 else oiio.ImageBuf(path, i, 0); names = list(ib.spec().channelnames)
        for k, n in enumerate(names):
            if 'Mist' in n: m = np.clip(np.nan_to_num(np.ascontiguousarray(ib.get_pixels(oiio.FLOAT)[..., k]).astype(np.float32), nan=1.0), 0, 1) * np.float32(70)
    if m is None: raise SystemExit(f'NO DEPTH in {path}')
    return calm(clear(m, cap), cap)


def main():
    import OpenImageIO as oiio
    argv = sys.argv[1:]; src, glow, out, spec = argv[:4]; opt = lambda n, d=None: argv[argv.index(n) + 1] if n in argv else d; val = lambda n, d: float(opt(n, d))
    G = np.load(glow); P, E, C = (G[k].astype(np.float64) for k in 'PEC'); CP, CQ, FOC = G['cam_p'], G['cam_q'], G['focus']; os.makedirs(out, exist_ok=True); ext = opt('--ext', 'png'); fr = []
    cpu = agx(opt('--ocio') or sorted(glob.glob('/root/blender-5.2*/5.2/datafiles/colormanagement/config.ocio') + glob.glob('/usr/share/blender/5.2/datafiles/colormanagement/config.ocio') + glob.glob('/root/tools/*/5.2/datafiles/colormanagement/config.ocio'))[0]); hz, fz, bz, mz, ev, dk = val('--haze', 1), val('--fog', 1), val('--bloom', 1), val('--motes', 1), val('--ev', 0), val('--dk', 0)
    if spec == 'all': fr = sorted(int(x[:5]) for x in os.listdir(src) if x.endswith('.exr') and '.part' not in x)
    else:
        for part in spec.split(','):
            if part.endswith('s'): fr.append(int(round(float(part[:-1]) * FPS)))
            elif '-' in part: a, b = part.split('-'); st = 1; b, st = b.split('x') if 'x' in b else (b, 1); fr += list(range(int(a), int(b) + 1, int(st)))
            else: fr.append(int(part))
    ep = opt('--even', glow.replace('_glow.npz', '_even.npz')); EVEN = [(int(F), int(n), m.astype(np.float64)) for F, n, m in zip(*(np.load(ep)[k] for k in ('F', 'n', 'M')))] if ep != glow and os.path.exists(ep) else []      # steps of light that come from the renderer (stepmap.py): spread over 2 n frames
    if '--part' in argv: i, n = map(int, opt('--part').split('/')); fr = [f for f in fr if f // 2 % n == i % n]      # 1/4 ... 4/4. by the frame's own number: copies that started at different moments never take the same frame
    for f in fr:
        dst = f'{out}/{f:05d}.{ext}'; sp = f'{src}/{f:05d}.exr'
        if ('--keep' in argv and os.path.exists(dst)) or not os.path.exists(sp): continue
        T = [time.time()]; ib = oiio.ImageBuf(sp); names = list(ib.spec().channelnames); px = ib.get_pixels(oiio.FLOAT); g = lambda e: next(i for i, n in enumerate(names) if n.endswith(e)); ci = [g('Combined.R'), g('Combined.G'), g('Combined.B')]
        img = np.ascontiguousarray(px[..., ci]).astype(np.float32); np.nan_to_num(img, copy=False, nan=0, posinf=400, neginf=0); np.clip(img, 0, 2000, out=img); dist = depth(oiio, sp, ib, float(K.SEE[f])); del px, ib
        for F, n, m in EVEN:
            if F - n <= f < F + n: x = (f - F + n + .5) / (2 * n); even(img, m * (x * x * x * (x * (6 * x - 15) + 10) - (f >= F)))
        H, W = dist.shape; eye, q = CP[f].astype(np.float64), CQ[f].astype(np.float64); k = max(2, round(W / 640)); dlo = small(dist, k); sig = float(K.HAZE[f]) * hz; T.append(time.time())
        air = airlight(q, dlo, eye, P[:, f], E[:, f], C[:, f], sig); am = float(K.MOTES[f]) * mz; foc = float(FOC[f]); w2, h2 = W // 2, H // 2
        X, Y, Z, MX, MY, L, size, fx = mote_table(f, eye, q, CP, CQ, P[:, f], E[:, f], C[:, f], foc, w2, h2); mote = specks(w2, h2, X, Y, Z, MX, MY, L, size, am, foc, small(dist, 2), fx, W); T.append(time.time())
        lay_air(img, dist, air, dlo, mote, sig, np.array([K.FOG[c][f] for c in 'rgb'], np.float64) * fz); T.append(time.time())
        lv = []; a = img
        for s, wt in ((1.0, .34), (2.0, .24), (2.6, .18), (3.0, .13), (3.4, .11)): a = blur(half(a), s); lv.append((a, wt))
        acc = lv[-1][0] * np.float32(lv[-1][1])
        for a, wt in lv[-2::-1]: b = a * np.float32(wt); add_up(acc, b); acc = b
        M = K.wb_matrix(float(K.KELVIN[f]) + dk) * 2.0 ** (float(K.EV[f]) + ev) * float(K.FADE[f]); expose(img, acc, float(K.BLOOM[f]) * bz, M, K.VIGNETTE); T.append(time.time()); cpu.applyRGB(img); sk = float(K.SKIN[f]) * val('--skin', 1); T.append(time.time())
        if sk > 1e-3: tame(img, sk, 0.45, 0.3)
        o8 = finish(img, K.GRAIN * math.sqrt(W / 1280), f + 9000); T.append(time.time())
        o = oiio.ImageBuf(oiio.ImageSpec(W, H, 3, oiio.UINT8)); o.specmod().attribute('png:compressionLevel', 2)
        if ext == 'jpg': o.specmod().attribute('Compression', 'jpeg:97')
        o.set_pixels(oiio.ROI(0, W, 0, H, 0, 1, 0, 3), o8); tmp = dst.replace(f'.{ext}', f'.part.{ext}'); o.write(tmp); os.replace(tmp, dst); T.append(time.time()); print(f'GRADE {f} {T[-1] - T[0]:.1f}s ' + ' '.join(f'{n} {b - a:.2f}' for n, a, b in zip(('read', 'air', 'lay', 'bloom', 'agx', 'grain', 'write'), T, T[1:])), flush=True)


if __name__ == '__main__': main()
