"""the big land: a valley between mountains that rivers have cut. Writes land.npz (coarse 30 m, fine 7.5 m). python3 -I land_make.py"""
import numpy as np, ctypes, os, sys, time
R = os.path.dirname(os.path.abspath(__file__)) + "/"; T0 = time.time()
so = R + "erode.so"
if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(R + "erode.c"):   # own name first, then put in place: several starts at once must not meet a half-written file
    os.system(f"gcc -O3 -march=native -fopenmp -shared -fPIC -o {so}.{os.getpid()} {R}erode.c -lm"); os.replace(f"{so}.{os.getpid()}", so)
C = ctypes.CDLL(so); P = np.ctypeslib.ndpointer; C.erode.argtypes = [P("f4"), P("f4"), P("u1"), ctypes.c_int, ctypes.c_int, ctypes.c_float, ctypes.c_int] + [ctypes.c_float] * 4 + [P("f4"), P("f4")]
rg = np.random.default_rng(11)
def smooth(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def noise(ny, nx, cell, seed, octs=5, pers=.5):
    """value noise with cubic steps, cell = size of the largest lump in grid points"""
    r = np.random.default_rng(seed); out = np.zeros((ny, nx), "f4"); a = 1.; tot = 0
    for o in range(octs):
        c = max(cell / 2 ** o, 2.); gy, gx = int(ny / c) + 4, int(nx / c) + 4; g = r.standard_normal((gy, gx)).astype("f4")
        y = np.arange(ny) / c; x = np.arange(nx) / c; iy, ix = y.astype(int), x.astype(int); fy, fx = y - iy, x - ix
        w = lambda f: np.stack([(1 - f) ** 3 / 6, (3 * f ** 3 - 6 * f ** 2 + 4) / 6, (-3 * f ** 3 + 3 * f ** 2 + 3 * f + 1) / 6, f ** 3 / 6]).astype("f4")
        wy, wx = w(fy), w(fx); q = sum(wx[k] * g[:, ix + k] for k in range(4)); out += a * sum(wy[k][:, None] * q[iy + k] for k in range(4)); tot += a * a; a *= pers
    return out / np.sqrt(tot) * 1.6
def axis(y):
    """x of the river's valley at y: it leads to the sun, a little to the left"""
    y = np.asarray(y, float); return -.20 * y - 120 * np.sin(y / 900) * np.exp(-(y / 9000) ** 2) + 420 * np.sin((y - 1500) / 2600) * smooth((y - 900) / 2500)
def river(y): y = np.asarray(y, float); return axis(y) + 95 * np.sin(y / 260 + .6) + 60 * np.sin(y / 121 + 2) + 150 * np.sin(y / 610) - 60
def half(y): return 620 + 160 * np.sin(np.asarray(y) / 1700 + 1.) + np.clip(np.asarray(y) - 4000, 0, 30000) * .035
def up(h, x0, y0, d, X0, Y0, D, nx, ny):
    """a grid read at finer points, smooth between them"""
    xi = np.clip((x0 + np.arange(nx) * d - X0) / D, 1, h.shape[1] - 3); yi = np.clip((y0 + np.arange(ny) * d - Y0) / D, 1, h.shape[0] - 3); ix, iy = xi.astype(int), yi.astype(int); fx, fy = (xi - ix).astype("f4"), (yi - iy).astype("f4")
    w = lambda f: np.stack([(-f ** 3 + 2 * f ** 2 - f) / 2, (3 * f ** 3 - 5 * f ** 2 + 2) / 2, (-3 * f ** 3 + 4 * f ** 2 + f) / 2, (f ** 3 - f ** 2) / 2]); wx, wy = w(fx), w(fy)
    q = sum(wx[k] * h[:, ix + k - 1] for k in range(4)); return sum(wy[k][:, None] * q[iy + k - 1] for k in range(4)).astype("f4")
def make(x0, y0, nx, ny, dx, it, dt, h=None, seed=3, K=.045):
    x = x0 + np.arange(nx) * dx; y = y0 + np.arange(ny) * dx; X = x[None]; Y = y[:, None]; f = dx / 30.
    S = lambda cell, sd, oc: up(noise(420, 420, cell / 120., sd, oc), x0, y0, dx, -24000., -9000., 120., nx, ny)     # the same lumps on every grid
    e = np.abs(X - axis(y)[:, None]) + S(2100, seed, 3) * 170 - half(y)[:, None]; big = S(7000, seed + 1, 4)
    U = smooth(e / 700) * (.55 + .9 * smooth(e / 5200)) * np.clip(1.05 + .55 * big, .3, 2.2) * (1 - .5 * smooth((Y - 24000) / 16000)); fix = (e < 0).astype("u1"); fix[-1] = fix[0] = 1; fix[:, 0] = fix[:, -1] = 1
    rock = np.clip(.95 + .42 * S(900, seed + 5, 3) + .55 * smooth(1 - np.abs(e - 350) / 900), .5, 2.2).astype("f4").copy(); rock = rock * (1 + .55 * (dx < 20)); base = np.broadcast_to((np.maximum(Y, 0) * .0012).astype("f4"), (ny, nx))
    if h is None: h = base + np.maximum(e, 0).astype("f4") * .05 + 60 * np.maximum(S(3000, seed + 9, 5), -1) * smooth(e / 900) + rg.random((ny, nx)).astype("f4") * 4
    h = np.where((e < 0) | (fix > 0) & (dx > 20), base, h).astype("f4").copy(); A = np.zeros((ny, nx), "f4"); C.erode(h, U.astype("f4").copy(), np.ascontiguousarray(fix), ny, nx, dx, it, dt, K, .42, 9. if dx > 20 else 1.6, (rock * (1 + 1.2 * (dx < 20)) * rg.uniform(.6, 1.45, (ny, nx))).astype("f4"), A); print(dx, "m", h.max(), round(time.time() - T0, 1), "s", flush=True)
    return h, A, e
if __name__ == "__main__":
    X0, Y0 = -23040., -8000.; h, A, e = make(X0, Y0, 384, 384, 120., 1100, 12.)
    h = up(h, X0, Y0, 60., X0, Y0, 120., 768, 768) + noise(768, 768, 8, 5, 3) * 10; h, A, e = make(X0, Y0, 768, 768, 60., 90, 7., h)
    h = up(h, X0, Y0, 30., X0, Y0, 60., 1536, 1536) + noise(1536, 1536, 8, 6, 3) * 6; h, A, e = make(X0, Y0, 1536, 1536, 30., 45, 4., h)
    x0, y0, nx, ny, d = -4200., -1500., 1120, 1320, 7.5                     # fine piece round the flight
    x_ = x0 + np.arange(nx) * d; y_ = y0 + np.arange(ny) * d; q = up(h, x0, y0, d, X0, Y0, 30., nx, ny); a_ = up(np.log10(A).astype("f4"), x0, y0, d, X0, Y0, 30., nx, ny)
    S = lambda cell, sd, oc: up(noise(420, 420, cell / 120., sd, oc), x0, y0, d, -24000., -9000., 120., nx, ny); e = np.abs(x_[None] - axis(y_)[:, None]) + S(2100, 3, 3) * 170 - half(y_)[:, None]
    wall = 430 * np.clip(.62 + .75 * S(1500, 41, 3), 0, 1.5) * smooth((e - 40 - 60 * S(400, 43, 3)) / 330) * (1 - .8 * smooth((a_ - 4.9) / 1.2)); lift = lambda e: 0
    q = q + wall + noise(ny, nx, 24, 77, 5) * 9 * smooth((e - 20) / 200); hf, Af, ef = make(x0, y0, nx, ny, d, 26, .8, q.astype("f4"), K=.014)
    np.savez(R + "land.npz", h=h, A=A, X0=X0, Y0=Y0, hf=hf, Af=Af, x0=x0, y0=y0, d=d); print("done", round(time.time() - T0, 1))
