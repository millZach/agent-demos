"""Is any single picture, or any whole run of pictures, of a drawn stretch broken (dark, noisy, something missing) although no error was written? Compares every raw picture with the one before and the one after it.
  cd /root/work/beats && py/bin/python tools/neighbors.py [blood 590 665] [--raw out/final] [--jobs 40] [--from 17:59:00 --to 18:08:00] [--all]        no place: every place of the film as far as it is drawn. --from/--to (machine time, today): lists the pictures finished in that window. --all: lists every picture
light, noise: brightness and finest grain against the mean of the two neighbours in percent. tile: the same for the worst of 16 x 9 tiles. only: how much of the picture (percent) shows something that neither neighbour has. step, blob: how much of the next picture (percent, strongest spot of 255) is not explained by motion: a run that lacks something shows it at its first and last picture.
ODD: a value lies far outside what the 7 pictures before and after have (so a fast stretch is judged by itself)."""
import argparse, os, sys, time
from multiprocessing import Pool
import cv2
import numpy as np
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(HERE); sys.path.insert(0, "src"); import film
p = argparse.ArgumentParser(); p.add_argument("place", nargs="?"); p.add_argument("a", type=int, nargs="?", default=0); p.add_argument("b", type=int, nargs="?", default=2999); p.add_argument("--raw", default="out/final"); p.add_argument("--jobs", type=int, default=40); p.add_argument("--from", dest="t0"); p.add_argument("--to", dest="t1"); p.add_argument("--all", action="store_true"); a = p.parse_args()
path = lambda n, f: f"{a.raw}/{n}/{f:04d}.exr"; CHUNK = 8; W, H = 960, 540; NAMES = ("light", "tile", "noise", "only", "step", "blob"); FLOOR = np.array([.25, 2.5, 1.5, .08, .25, 1.6])


def load(n, f):
    if not os.path.exists(path(n, f)):
        return None
    x = film.read(path(n, f)); l = np.minimum(x[..., :3] @ np.array([.2126, .7152, .0722], np.float32), 4); y = np.ascontiguousarray(np.maximum(x[..., :3], 0).astype(np.float32)); film.tone().applyRGB(y); y = np.clip(y, 0, 1) * 255 * np.clip(x[..., 3:], 0, 1); g = y.mean(-1); s = cv2.resize(y, (W, H), interpolation=cv2.INTER_AREA)
    return dict(x=s, g=np.clip(s.mean(-1), 0, 255).astype(np.uint8), l=float(l.mean()), t=cv2.resize(l, (16, 9), interpolation=cv2.INTER_AREA), n=float(np.mean(np.abs(g - cv2.GaussianBlur(g, (0, 0), 1.0)))))


def chunk(job):
    cv2.setNumThreads(1); n, fr = job; P = {f: load(n, f) for f in range(fr[0] - 1, fr[-1] + 2)}; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); flow = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); R = []
    for f in fr:
        c, q = P[f], [P[k] for k in (f - 1, f + 1)]; r = [np.nan] * 6; D = []
        for o in q:
            if o is None:
                D.append(None); continue
            v = flow.calc(c["g"], o["g"], None); d = c["x"] - cv2.remap(o["x"], xx + v[..., 0], yy + v[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); d[:12] = d[-12:] = 0; d[:, :12] = d[:, -12:] = 0; D.append(d)
        if D[0] is not None and D[1] is not None:
            m = lambda k: (q[0][k] + q[1][k]) / 2; k = np.where(np.sign(D[0]) == np.sign(D[1]), np.minimum(np.abs(D[0]), np.abs(D[1])), 0).max(-1)
            r[:4] = 100 * (c["l"] / (m("l") + 1e-5) - 1), 100 * float(np.abs((c["t"] + .004) / (m("t") + .004) - 1).max()), 100 * (c["n"] / (m("n") + 1e-3) - 1), 100 * float((cv2.GaussianBlur(k, (0, 0), 1.0) > 6).mean())
        if D[1] is not None:
            k = np.abs(D[1]).max(-1); r[4:] = 100 * float((cv2.GaussianBlur(k, (0, 0), 1.0) > 6).mean()), float(cv2.GaussianBlur(k, (0, 0), 5).max())
        R.append((f, r))
    return n, R


def judge(n, R):
    F = np.array([f for f, _ in R]); V = np.array([r for _, r in R]); Z = np.zeros_like(V)
    for i, f in enumerate(F):
        near = V[(np.abs(F - f) <= 7) & (F != f)]
        for c in range(6):
            u = near[:, c][~np.isnan(near[:, c])]
            if len(u) >= 5 and not np.isnan(V[i, c]):
                mid = np.median(u); Z[i, c] = (V[i, c] - mid) / (1.48 * np.median(np.abs(u - mid)) + FLOOR[c] + .12 * abs(mid))
    Z[:, [1, 3, 4, 5]] = np.maximum(Z[:, [1, 3, 4, 5]], 0); bad = np.abs(Z).max(1) > 5; when = lambda f: time.strftime("%H:%M:%S", time.localtime(os.path.getmtime(path(n, f)))); k = 0
    for i, f in enumerate(F):
        w = bool(a.t0) and a.t0 <= when(f) <= (a.t1 or "24")
        if w or bad[i] or a.all:
            k += 1; print(f"{n:6} {f:5} " + " ".join(f"{NAMES[c]} {V[i, c]:6.2f}" for c in range(6)) + f"   {when(f)}{'  *' if w else ''}{'   ODD: ' + ', '.join(NAMES[c] for c in range(6) if abs(Z[i, c]) > 5) if bad[i] else ''}")
    gaps = [int(f) for f in F if not os.path.exists(path(n, f + 1)) and f < max(F)]; print(f"{n}: {len(F)} pictures, {F.min()} to {F.max()}, odd: {[int(f) for f in F[bad]] or 'none'}{f', gaps after {gaps[:12]}' if gaps else ''}", flush=True)


if __name__ == "__main__":
    want = [(a.place, a.a, a.b)] if a.place else [(n, x, y) for n, x, y in film.PLACES] + [("person", film.RETURN, 2999)]; jobs = []; got = {}
    for n, x, y in want:
        fr = [f for f in range(x, y + 1) if os.path.exists(path(n, f))]; run = []
        for f in fr:
            if run and (f != run[-1] + 1 or len(run) == CHUNK):
                jobs.append((n, run)); run = []
            run.append(f)
        if run:
            jobs.append((n, run))
    with Pool(a.jobs) as pool:
        for n, R in pool.imap(chunk, jobs):
            got.setdefault((n, "back" if n == "person" and R[0][0] >= film.RETURN else ""), []).extend(R)
    for (n, _), R in got.items():
        judge(n, sorted(R))
