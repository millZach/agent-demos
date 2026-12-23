"""Paints the wings scale by scale (about 100,000 on each side of each wing), like shingles from the margin inwards.
  python tools/farm.py --who butterfly --get "look/butterfly/map_*.jpg" -- "for j in Fu Fl Hu Hl; do py/bin/python butterfly/maps.py $j & done; wait; py/bin/python butterfly/maps.py atlas"      (four parts side by side, one thread each)
Writes butterfly/tex/: N_<F|H><u|l>.png (slope x, slope y, shade) and C_<FR|FL|HR|HL><u|l>.png (pigment, structural blue in the alpha), and atlas.png for the light versions."""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2, numba as nb, numpy as np
import wing as W

PX = 55.0                                   # pixels a millimetre
FRAME = {"F": (-1.0, -10.0, 68.5, 50.0), "H": (-5.5, -57.5, 57.5, 68.5)}      # x0, y0, width, height in mm
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tex"); os.makedirs(OUT, exist_ok=True)


@nb.njit(cache=True)
def paint(N, C, col, x, y, dx, dy, ln, wd, tilt, roll, dome, bright, cut, px):
    h, w = N.shape[:2]
    for i in range(len(x)):
        R = ln[i] * 1.05 + wd[i]; cx, cy = x[i] * px, y[i] * px; r = int(R * px) + 1; ux, uy = dx[i], dy[i]
        for v in range(max(0, int(cy) - r), min(h, int(cy) + r + 1)):
            for u in range(max(0, int(cx) - r), min(w, int(cx) + r + 1)):
                a, b = (u + .5) / px - x[i], (v + .5) / px - y[i]; l = a * ux + b * uy; c = a * uy - b * ux; t = l / ln[i]
                if t < 0 or t > 1:
                    continue
                half = .5 * wd[i] * min(1.0, .45 + 1.9 * t); k = c / half
                if abs(k) > 1:
                    continue
                if t > 1 - .20 * k * k * k * k - .06 * k * k - cut[i] * (.5 - .5 * np.cos(k * 9.4 + i)):
                    continue
                sx = dome[i] * k + roll[i]; sy = -tilt[i] * (1 - .5 * t); nx = sx * uy + sy * ux; ny = -sx * ux + sy * uy
                edge = 1 - .42 * max(0.0, abs(k) - .62) / .38 - .30 * max(0.0, .45 - t) / .45; rid = 1 + .07 * np.cos(c * 2 * 3.14159 * 26)
                N[v, u, 0] = min(255.0, max(0.0, 127.5 + 200 * nx)); N[v, u, 1] = min(255.0, max(0.0, 127.5 + 200 * ny)); N[v, u, 2] = min(255.0, 235 * edge * rid * bright[i])
                C[v, u, 0], C[v, u, 1], C[v, u, 2], C[v, u, 3] = col[i, 0], col[i, 1], col[i, 2], col[i, 3]


def srgb(x):
    x = np.clip(x, 0, 1); return np.where(x < .0031308, 12.92 * x, 1.055 * x ** (1 / 2.4) - .055)


def scatter(w, low):
    """Roots and directions of all scales of a wing, outermost first."""
    r = np.random.default_rng(w.seed + (500 if low else 0)); A, S = [], []; g = np.linspace(0, 1, 700); L = w.reach(g); row, gap = .150, .128
    for j in range(-4, int(L.max() / row)):
        s = 1 - j * row / L; ok = s > .012
        if ok.sum() < 4:
            continue
        p = w.P(g[ok], s[ok]); l = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; n = int(l[-1] / gap)
        if n < 1:
            continue
        x = (np.arange(n) + .5 * (j % 2) + r.uniform(-.17, .17, n)) * gap; a = np.interp(x, l, g[ok]); s = 1 - (j + r.uniform(-.22, .22, n)) * row / w.reach(a); o = r.permutation(n); A.append(a[o]); S.append(s[o])
    return np.concatenate(A), np.clip(np.concatenate(S), .005, 1.02), r


def run(kind, sd):
    x0, y0, bw, bh = FRAME[kind]; size = (int(bh * PX), int(bw * PX))
    for low in (sd == "l",):
        t0 = time.time(); base = W.Wing(kind + "R"); a, s, r = scatter(base, low); n = len(a); p = base.P(a, s); d = base.P(a, s + .004) - base.P(a, s - .004); d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9
        th = r.normal(0, .075, n); d = np.c_[d[:, 0] * np.cos(th) - d[:, 1] * np.sin(th), d[:, 0] * np.sin(th) + d[:, 1] * np.cos(th)]
        ln, wd = .285 * r.uniform(.88, 1.12, n), .165 * r.uniform(.86, 1.14, n); tilt, roll, dome = np.clip(r.normal(.13, .055, n), 0, .4), r.normal(0, .060, n), r.uniform(.05, .13, n); cut = (.10 if low else .035) * r.uniform(.3, 1.6, n); bright = r.uniform(.84, 1.07, n)
        for side in "RL":
            w = W.Wing(kind + side); rr = np.random.default_rng(w.seed + 600 + low)
            if low:
                rgb = w.under(a, np.minimum(s, 1)); blue = np.zeros(n); dots = blue
            else:
                rgb, b, dots = w.upper(a, np.minimum(s, 1)); hit = rr.uniform(0, 1, n) < b * 1.04; blue = np.where(hit, np.clip(.86 + rr.normal(0, .085, n) + .08 * W.fbm(p / 6, w.seed + 9), .4, 1), 0)
                near = rr.uniform(0, 1, n); hard = np.where(dots > .02, near < dots, False); rgb = np.where(hard[:, None], np.maximum(rgb, np.array([.72, .71, .66]) * np.minimum(1, rgb.max(1) / .5 + .25)[:, None]), np.where((dots > .02)[:, None], np.array([.0085, .0072, .0070]), rgb)); blue = np.where(hard, 0, blue)
            rgb = rgb * np.exp(rr.normal(0, .13, n))[:, None]; wear = W.fbm(p / 2.4, w.seed + 77) + .5 * W.fbm(p / .6, w.seed + 78) + .75 * W.step(.90, 1.0, s) - .15; gone = rr.uniform(0, 1, n) < np.clip((wear - .62) * 1.5, .003, .75)
            col = np.c_[srgb(rgb) * 255, blue * 255].astype(np.float32); N = np.zeros(size + (3,), np.float32); N[...] = (127.5, 127.5, 190); C = np.zeros(size + (4,), np.float32); C[...] = tuple(srgb(np.array([.050, .030, .018])) * 255) + (0,)
            keep = ~gone if side == "R" else ~gone
            paint(N, C, col[keep], p[keep, 0] - x0, p[keep, 1] - y0, d[keep, 0], d[keep, 1], ln[keep], wd[keep], tilt[keep], roll[keep], dome[keep], bright[keep], cut[keep], PX)
            if side == "R":
                cv2.imwrite(f"{OUT}/N_{kind}{sd}.png", np.clip(N, 0, 255).astype(np.uint8)[::-1, :, ::-1])
            c = np.clip(C, 0, 255).astype(np.uint8)[::-1]; cv2.imwrite(f"{OUT}/C_{kind}{side}{sd}.png", c[..., [2, 1, 0, 3]])
            if side == "R":
                lin = (C[..., :3] / 255) ** 2.2 * (N[..., 2:3] / 235); small = cv2.resize(np.dstack([lin, C[..., 3] / 255 * N[..., 2] / 235]).astype(np.float32), (1024, 1024), interpolation=cv2.INTER_AREA)
                np.save(f"{OUT}/tile_{kind}{sd}.npy", np.dstack([srgb(small[..., :3]), small[..., 3]]))
            look = C[::-1, :, :3].copy() * (N[::-1, :, 2:3] / 235); m = C[::-1, :, 3:] / 255 * (N[::-1, :, 2:3] / 235); look = look * (1 - m) + np.array([10, 90, 235]) * m
            cv2.imwrite(f"/root/work/wideopen/look/butterfly/map_{kind}{side}{sd}.jpg", np.clip(cv2.resize(look, None, fx=.3, fy=.3, interpolation=cv2.INTER_AREA)[..., ::-1], 0, 255).astype(np.uint8))
            if side == "R":
                cy, cx = (int(size[0] * .45), int(size[1] * .72)) if kind == "F" else (int(size[0] * .55), int(size[1] * .72)); cv2.imwrite(f"/root/work/wideopen/look/butterfly/map_close_{kind}{sd}.jpg", np.clip(look[cy:cy + 700, cx:cx + 700, ::-1], 0, 255).astype(np.uint8))
        print(kind, "under" if low else "upper", n, "scales", f"{time.time() - t0:.1f} s", size, flush=True)


if __name__ == "__main__":
    os.makedirs("/root/work/wideopen/look/butterfly", exist_ok=True); cv2.setNumThreads(1); job = sys.argv[1]
    if job != "atlas":
        run(job[0], job[1])
    else:    # top row fore wing, bottom row hind wing; left the blue side, right the brown side
        f = {k: np.load(f"{OUT}/tile_{k}.npy") for k in ("Fu", "Fl", "Hu", "Hl")}; at = np.zeros((2048, 2048, 4), np.float32); at[1024:, :1024], at[1024:, 1024:], at[:1024, :1024], at[:1024, 1024:] = f["Fu"], f["Fl"], f["Hu"], f["Hl"]
        at = (np.clip(at, 0, 1) * 255).astype(np.uint8)[::-1][..., [2, 1, 0, 3]]; cv2.imwrite(f"{OUT}/atlas.png", at); cv2.imwrite(f"{OUT}/atlas_1k.png", cv2.resize(at, (1024, 1024), interpolation=cv2.INTER_AREA)); print({k: round(os.path.getsize(f"{OUT}/{k}") / 1e6, 1) for k in sorted(os.listdir(OUT))})
