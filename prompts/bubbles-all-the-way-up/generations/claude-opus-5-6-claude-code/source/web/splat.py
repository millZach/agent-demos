"""Draws the web of galaxies: every grain is laid down as exactly as much light as it sends, never smaller than a pixel, with the lens's own blur and the streak of the move. No noise, no graphics card.
  PYTHONPATH=lib py/bin/python web/splat.py <from s> <to s> [fps=60] [size=2560x1440] [every=1] [piece=1/2] [layer=all|front|back] [out=out/web/grains] [blur=.5]
Writes half-float EXR like src/render.py: light as exposed, see-through where nothing is. Needs out/web/grains.npz (web/grains.py)."""
import os, sys, time
sys.path.append("out/web/lib"); os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/web_numba")
import numpy as np, cv2, numba, OpenEXR
from numba import njit, prange
import cam, look
from cam import path

@njit(fastmath=True, cache=True, inline="always")
def soft(x, a, b):
    u = (x - a) / (b - a); u = 0. if u < 0 else 1. if u > 1 else u; return u * u * (3 - 2 * u)

@njit(fastmath=True, cache=True, inline="always")
def blob(I, lev, x, y, R, e0, e1, e2, cov):
    """a disc of light of radius R pixels with a soft edge. x, y in pixels of this level"""
    h, w = I.shape[0], I.shape[1]
    if R < 1.1:                                                        # a point: a small round bell, wider than a pixel, so it cannot sparkle when it wanders
        s = .62 + .28 * R * R; k = 1 / (2 * s * s); m = int(2.6 * s + 1); x0, x1, y0, y1 = int(np.floor(x)) - m, int(np.floor(x)) + m, int(np.floor(y)) - m, int(np.floor(y)) + m
        if x1 < 0 or y1 < 0 or x0 >= w or y0 >= h: return
        t = 0.
        for j in range(y0, y1 + 1):
            for i in range(x0, x1 + 1): t += np.exp(-((i + .5 - x) ** 2 + (j + .5 - y) ** 2) * k)
        t = 1 / t
        for j in range(max(y0, 0), min(y1 + 1, h)):
            for i in range(max(x0, 0), min(x1 + 1, w)): g = t * np.exp(-((i + .5 - x) ** 2 + (j + .5 - y) ** 2) * k); I[j, i, 0] += g * e0; I[j, i, 1] += g * e1; I[j, i, 2] += g * e2; I[j, i, 3] += g * cov
        return
    m = R + .5; x0, x1, y0, y1 = int(np.floor(x - m)), int(np.floor(x + m)), int(np.floor(y - m)), int(np.floor(y + m))
    if x1 < 0 or y1 < 0 or x0 >= w or y0 >= h: return
    t = 1 / (np.pi * (R * R + 1 / 12.))
    for j in range(max(y0, 0), min(y1 + 1, h)):
        for i in range(max(x0, 0), min(x1 + 1, w)):
            d = m - ((i + .5 - x) ** 2 + (j + .5 - y) ** 2) ** .5
            if d > 0: g = t * (d if d < 1 else 1.); I[j, i, 0] += g * e0; I[j, i, 1] += g * e1; I[j, i, 2] += g * e2; I[j, i, 3] += g * cov

@njit(fastmath=True, cache=True, inline="always")
def warp(p0, p1, p2, bul, amp):
    """the slow life of the foam: rooms that swell"""
    a, b, c = p0, p1, p2
    for k in range(bul.shape[0]):
        x, y, z = p0 - bul[k, 0], p1 - bul[k, 1], p2 - bul[k, 2]; q = (x * x + y * y + z * z) / (bul[k, 3] * bul[k, 3])
        if q < 6: g = amp[k] * np.exp(-q * .9); a += x * g; b += y * g; c += z * g
    return a, b, c

@njit(parallel=True, fastmath=True, cache=True)
def draw(L0, L1, L2, L3, base, off, drift, r, b, col, tau, kind, C0, C1, F, W, H, S, bul, amp0, amp1, side, NT, R0, R1, ride):
    """S = numbers of this moment, see frame()"""
    n = len(r); t, D, ap, size, lift, g0, g1, thick, dust, gain = S; w0, v0, w1, v1 = ride
    for c in prange(NT):
        for a in range(n * c // NT, n * (c + 1) // NT):
            kd = kind[a]; u = t - tau[a]
            if kd == 3:                                                # the finest: awake only while the skin closes
                on = (dust + (1 - dust) * soft(u, -1.05, -.35)) * (1 - soft(u, -.30, .04))
            else: on = 1 - soft(u + .07 * ((a * .6180339887) % 1. - .5), -.05, .08)          # each at its own moment: they go out one by one while the water closes round them
            if kd == 4: on *= .12 + .88 * g0                         # the loose ones thin out once they are part of the threads
            if on <= .002: continue
            ga, gb = g0, g1
            th = 1 + thick * g0 if kd != 4 else 1.02 - g0           # loose groups keep their shape until they fall into the threads
            if kd != 3: th *= 1 - .74 * soft(u, -.90, -.02)            # just before the water comes, a thread draws together to the line of the seam: there the water begins (web/soap/place.py, seam)
            q0, q1, q2 = base[a, 0], base[a, 1], base[a, 2]; o0, o1, o2 = off[a, 0] * th, off[a, 1] * th, off[a, 2] * th
            if kd == 3: ga = gb = 0.
            p0, p1, p2 = warp(q0 + drift[a, 0] * ga, q1 + drift[a, 1] * ga, q2 + drift[a, 2] * ga, bul, amp0); p0 += o0; p1 += o1; p2 += o2
            if w0 > 0: p0 += w0 * (R0[a, 0] + v0 * (R1[a, 0] - R0[a, 0])); p1 += w0 * (R0[a, 1] + v0 * (R1[a, 1] - R0[a, 1])); p2 += w0 * (R0[a, 2] + v0 * (R1[a, 2] - R0[a, 2]))          # carried along by the moving foam
            x, y, z = p0 - C0[0, 3], p1 - C0[1, 3], p2 - C0[2, 3]; Z = -(C0[0, 2] * x + C0[1, 2] * y + C0[2, 2] * z)
            if Z < .07 * D or (side == 1 and Z > D) or (side == 2 and Z <= D): continue
            X = (C0[0, 0] * x + C0[1, 0] * y + C0[2, 0] * z) / Z * F; Y = (C0[0, 1] * x + C0[1, 1] * y + C0[2, 1] * z) / Z * F
            coc = ap * abs(Z - D) / Z * W * .5; rp = r[a] * size * F / Z
            if abs(X) - coc - 2 * rp > W * .56 or abs(Y) - coc - 2 * rp > H * .58 + W * .02: continue
            p0, p1, p2 = warp(q0 + drift[a, 0] * gb, q1 + drift[a, 1] * gb, q2 + drift[a, 2] * gb, bul, amp1); p0 += o0; p1 += o1; p2 += o2
            if w1 > 0: p0 += w1 * (R0[a, 0] + v1 * (R1[a, 0] - R0[a, 0])); p1 += w1 * (R0[a, 1] + v1 * (R1[a, 1] - R0[a, 1])); p2 += w1 * (R0[a, 2] + v1 * (R1[a, 2] - R0[a, 2]))
            x, y, z = p0 - C1[0, 3], p1 - C1[1, 3], p2 - C1[2, 3]; Z1 = -(C1[0, 2] * x + C1[1, 2] * y + C1[2, 2] * z)
            if Z1 < .02 * D: continue
            X1 = (C1[0, 0] * x + C1[1, 0] * y + C1[2, 0] * z) / Z1 * F; Y1 = (C1[0, 1] * x + C1[1, 1] * y + C1[2, 1] * z) / Z1 * F
            near = soft(Z, .07 * D, .22 * D); e = gain * b[a] * on * near * 3.14159 * rp * rp * (max(Z / D, .3) ** lift)
            if kd == 3: e *= 1 + 1.9 * soft(u, -1.05, -.35)           # the sheets close into a skin
            R = (coc * coc + rp * rp) ** .5; cov = min(3.14159 * rp * rp, 3.14159 * R * R) * on * near; l = ((X1 - X) ** 2 + (Y1 - Y) ** 2) ** .5; m = 1 + int(l / max(.8, .4 * R)); m = min(m, 60)
            lv = 0 if R < 7 else 1 if R < 14 else 2 if R < 28 else 3; sc = 1. / (1 << lv); e *= sc * sc / m; cov *= sc * sc / m; e0, e1, e2 = e * col[a, 0], e * col[a, 1], e * col[a, 2]
            for k in range(m):
                f = (k + .5) / m; xx = (W * .5 + X + (X1 - X) * f) * sc; yy = (H * .5 - Y - (Y1 - Y) * f) * sc
                if lv == 0: blob(L0[c], 0, xx, yy, R, e0, e1, e2, cov)
                elif lv == 1: blob(L1[c], 1, xx, yy, R * sc, e0, e1, e2, cov)
                elif lv == 2: blob(L2[c], 2, xx, yy, R * sc, e0, e1, e2, cov)
                else: blob(L3[c], 3, xx, yy, min(R * sc, 60.), e0, e1, e2, cov)

@njit(parallel=True, fastmath=True, cache=True)
def add(A):
    """the threads' own pictures -> one"""
    O = np.zeros(A.shape[1:], np.float32)
    for j in prange(A.shape[1]):
        for c in range(A.shape[0]):
            for i in range(A.shape[2]):
                for k in range(4): O[j, i, k] += A[c, j, i, k]
    return O

class Web:
    def __init__(s, W, H, fps, blur=.5, file="out/web/grains.npz", nt=None, share=False, moving=False):
        """share: until 50.9 s part of the light is drawn by galaxy. moving: the grains ride on the moving foam (out/web/ride.npz, from web/front.py), as the soap of web/soap/place.py does; otherwise on the still one"""
        t_ = time.time(); z = np.load(file); s.W, s.H, s.fps, s.blur, s.share = W, H, fps, blur, share; s.nt = nt or numba.get_num_threads()
        for k in ("base", "off", "drift", "r", "b", "tau", "kind", "home"): setattr(s, k, z[k])
        s.R0 = s.R1 = np.zeros((1, 3), np.float32); s.moving = moving
        if moving: y = np.load("out/web/ride.npz"); s.R0, s.R1, s.T = y["D0"].astype(np.float32), y["D1"].astype(np.float32), y["T"]
        s.col = look.colour(z["w"]).astype(np.float32); s.bul = look.rooms()
        hh = lambda q: (s.nt, -(-H // q), -(-W // q), 4); s.L = [np.zeros(hh(q), np.float32) for q in (1, 2, 4, 8)]; print(f"{len(s.r)} grains, {time.time() - t_:.1f} s", flush=True)
    def frame(s, t, layer="all"):
        """-> picture, height x width x RGBA, light as exposed, premultiplied"""
        h = .5 * s.blur / s.fps; C0, D, _ = cam.foam_camera(t - h); C1, D1, _ = cam.foam_camera(t + h); C0[:3, 3] *= 1e3; C1[:3, 3] *= 1e3; D = (D + D1) * 500; w = cam.width(t) * 1e3
        F = path.lens(t) / 36 * s.W; S = np.array([t, D, cam.aperture(t), look.size(w), look.lift(t), look.gather(t - h), look.gather(t + h), look.wide(t), look.dust(t), look.light(t) * 2 ** look.exposure(t) * (look.mine(t) if s.share else 1.)])
        if S[9] <= 0: return np.zeros((s.H, s.W, 4), np.float32)         # galaxy still draws them all (look.mine)
        for L in s.L: L[:] = 0
        on = lambda x: (float(look.S(x, 51.0, 52.4)), (cam.moment(x) - s.T[0]) / (s.T[1] - s.T[0])) if s.moving else (0., 0.)          # until 51 s the web stands still, because galaxy draws the same grains; from 52.4 s on it is the foam's
        draw(*s.L, s.base, s.off, s.drift, s.r, s.b, s.col, s.tau, s.kind, C0, C1, F, s.W, s.H, S, s.bul, look.swell(t - h), look.swell(t + h), {"all": 0, "front": 1, "back": 2}[layer], s.nt, s.R0, s.R1, np.array([*on(t - h), *on(t + h)]))
        O = add(s.L[0])
        for q, L in zip((2, 4, 8), s.L[1:]): O += up(add(L), q, s.W, s.H)
        O[..., 3] = 1 - np.exp(-O[..., 3]); return O

def up(a, q, W, H):
    """picture that is q times coarser -> full size, exactly in place"""
    return cv2.resize(a, (a.shape[1] * q, a.shape[0] * q), interpolation=cv2.INTER_LINEAR)[:H, :W]

def save(f, I):
    """half-float RGBA, packed as Blender packs it (DWAA)"""
    os.makedirs(os.path.dirname(f), exist_ok=True); q = f[:-4] + f"_{os.getpid()}_part.exr"
    with OpenEXR.File({"compression": OpenEXR.DWAA_COMPRESSION, "type": OpenEXR.scanlineimage}, {"RGBA": np.ascontiguousarray(I.astype(np.float16))}) as x: x.write(q)
    os.replace(q, f)
def read(f):
    with OpenEXR.File(f) as x: c = x.channels(); return c["RGBA"].pixels.astype(np.float32) if "RGBA" in c else np.stack([c[k].pixels for k in "RGBA"], 2).astype(np.float32)

if __name__ == "__main__":
    t0, t1 = float(sys.argv[1]), float(sys.argv[2]); kw = dict(x.split("=", 1) for x in sys.argv[3:]); fps = int(kw.get("fps", 60)); W, H = map(int, kw.get("size", "2560x1440").split("x")); every = int(kw.get("every", 1)); i, n = map(int, kw.get("piece", "1/1").split("/")); layer = kw.get("layer", "all"); out = kw.get("out", "out/web/grains")
    fr = [f for f in range(round(t0 * fps), max(round(t1 * fps), round(t0 * fps) + 1)) if f % every == 0] or [round(t0 * fps)]; fr = fr[len(fr) * (i - 1) // n:len(fr) * i // n]; new = "again" in kw; fr = [f for f in fr if new or not os.path.exists(f"{out}/{f:05d}.exr")]
    if not fr: print("nothing left to draw"); sys.exit(0)
    web = Web(W, H, fps, float(kw.get("blur", .5)), moving=bool(int(kw.get("moving", 1))))
    for f in fr: t_ = time.time(); I = web.frame(f / fps, layer); save(f"{out}/{f:05d}.exr", I); print(f"FRAME {f} t {f / fps:.2f} {time.time() - t_:.1f} s, brightest {I[..., :3].max():.2f}, mean {I[..., :3].mean():.4f}", flush=True)
