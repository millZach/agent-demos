"""The design sheet of the standing puller: four clay pictures in look/design/B.jpg.   python designb/sheet.py
Options: only=side,quarter,head,feed   voxel=.05   w=1600   out=look/design/B.jpg   ss=2"""
import math, os, pathlib, subprocess, sys, time
os.environ.setdefault("SL_THREADS", "12"); os.environ["NUMBA_NUM_THREADS"] = os.environ["SL_THREADS"]
import cv2, numpy as np
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / "designb"))
import quick
from sculpt import Sculpt, V3, unit, rot, spline, normals
from puller import Puller, pose, stalk, FAN_R
a = dict(only="side,quarter,head,feed", voxel=".05", w="1600", out="look/design/B.jpg", ss="2", cols="2"); a.update(x.split("=", 1) for x in sys.argv[1:]); W = int(a["w"]); HGT = W * 9 // 16

def sun_for(cam, left=48, up=36):
    """The sun behind the viewer, to the left."""
    f = cam["R"][2] * (1, 1, 0); f = unit(f); r = cam["R"][0]; l, u = math.radians(left), math.radians(up); return unit((-f * math.cos(l) - r * math.sin(l)) * math.cos(u) + V3(0, 0, math.sin(u)))
def move(m, turn=0, at=(0, 0, 0), size=1.0): return (m[0] * size @ rot((0, 0, 1), turn).T + np.asarray(at, float), *m[1:])
def person(at, turn=0):
    """Our own animal, 3 m tall, as a plain upright figure on its real joints: for size only."""
    s = Sculpt(); s.tube([(0, -.16, 1.32), (0, -.14, 1.62), (0, -.13, 1.95), (0, -.10, 2.18)], [.15, .15, .19, .10], [.12, .12, .14, .08], k=.05, n=12); s.tube([(0, -.10, 2.15), (0, -.03, 2.42), (0, .0, 2.66)], [.075, .055, .06], k=.08, n=8)
    s.ball((0, .02, 2.80), (.095, .13, .12), k=.05); s.tube([(0, .08, 2.79), (0, .22, 2.68), (0, .33, 2.58)], [.075, .045, .03], k=.05, n=8)
    for g in (1, -1):
        s.tube([(g * .11, -.18, 1.41), (g * .13, -.03, .86), (g * .13, -.26, .37), (g * .135, -.12, .07)], [.105, .07, .045, .05], k=.05); s.tube([(g * .135, -.13, .05), (g * .14, .12, .04)], [.06, .07], [.04, .03], k=.04)
        s.tube([(g * .19, -.15, 2.10), (g * .33, -.20, 1.62), (g * .30, .05, 1.16), (g * .30, .10, .98)], [.07, .05, .036, .05], k=.05); [s.tube([(g * .30 + o, .10, .98), (g * .30 + o * 1.7, .14, .98 - l)], [.016, .012], k=.02) for o, l in ((-.045, .16), (-.016, .28), (.016, .28), (.045, .16))]
    V, F = s.mesh(.022); out = [(V, F, .30)]
    for g in (1, -1):
        t = np.linspace(-1.9, 1.9, 90); r = np.linspace(.05, 1, 6)[:, None]; R = .31 * (1 - .13 * np.abs(np.sin(t * 5.0))); P = V3(g * .10, -.03, 2.80) + (r * R * np.cos(t))[..., None] * V3(g * .93, -.36, 0) + (r * R * np.sin(t))[..., None] * V3(0, 0, 1); n = V3(g * .36, .93, 0) * .008; V = np.concatenate([(P + n).reshape(-1, 3), (P - n).reshape(-1, 3)]); k = np.arange(540).reshape(6, 90); f = np.stack([k[:-1, :-1], k[:-1, 1:], k[1:, 1:], k[1:, :-1]], -1).reshape(-1, 4); F = np.concatenate([f, f[:, ::-1] + 540]); N = normals(V, F); F = F if (N[:540] @ n).mean() > 0 else F[:, ::-1]; out.append((V, F, .24))
    return [move(m, turn, at) for m in out]
def sail():
    """The 12 m plant in its hands: bent stalk, one broad pleated leaf, and the strip it has just torn off, on its way into the mouth."""
    S = stalk(200); s = Sculpt(); s.tube(S[::6], np.interp(np.linspace(0, 1, len(S[::6])), [0, .6, 1], [.17, .13, .04]), n=40); V, F = s.mesh(.035); out = [(V, F, .13)]; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(S, axis=0), axis=1))]; L /= L[-1]
    n, m = 70, 61; q = np.linspace(0, 1, n); C = np.stack([np.interp(.70 + .30 * q, L, S[:, i]) for i in range(3)], 1); T = unit(np.gradient(C, axis=0)); b = unit(np.cross(np.cross(T, V3(.12, 1, 0)), T)); nn = np.cross(b, T); wd = 1.25 * np.sin(np.pi * np.clip(q * .95 + .04, 0, 1)) ** .75 * (1 - .30 * q); u = np.linspace(-1, 1, m); droop = np.abs(u) ** 1.6
    P = C[:, None] + b[:, None] * (wd[:, None] * u)[..., None] - T[:, None] * (wd[:, None] * droop * .55)[..., None] + nn[:, None] * (.05 * np.sin(u * 24) + .25 * droop * wd[:, None])[..., None]; torn = 1 - .55 * np.exp(-((q - .10) / .07) ** 2); P[:, m // 2:] = C[:, None] + (P[:, m // 2:] - C[:, None]) * torn[:, None, None]
    out.append(shell(P, .012, .085)); return out
def shell(P, t, grey):
    n, m = P.shape[:2]; du, dv = np.gradient(P, axis=1), np.gradient(P, axis=0); N = unit(np.cross(dv, du)); V = np.concatenate([(P + N * t).reshape(-1, 3), (P - N * t).reshape(-1, 3)]); k = np.arange(n * m).reshape(n, m); f = np.stack([k[:-1, :-1], k[:-1, 1:], k[1:, 1:], k[1:, :-1]], -1).reshape(-1, 4); F = np.concatenate([f, f[:, ::-1] + n * m]); q = normals(V, F); return V, (F if (q[:n * m] * N.reshape(-1, 3)).sum() > 0 else F[:, ::-1]), grey
def strip(A):
    """The torn ribbon from the leaf to the mouth."""
    e = A.hd(0, 1.60, -.27); S = stalk(200); i = int(.735 * 200); top = S[i] + V3(.10, .55, .05); C = spline([top, (top + e) / 2 + V3(.05, .28, .12), e + V3(0, .03, .04), e + V3(-.32, 0, -.10), e + V3(-.46, .02, -.62)], 40); T = unit(np.gradient(C, axis=0)); b = unit(np.cross(T, A.hv(.9, .2, .3))); w = np.interp(np.linspace(0, 1, 40), [0, .5, .7, 1], [.30, .16, .13, .20]); u = np.linspace(-1, 1, 9); return shell(C[:, None] + b[:, None] * (w[:, None] * u)[..., None], .012, .085)
def shot(kind):
    t0 = time.time(); vx = float(a["voxel"]); ss = int(a["ss"]); aim = lambda A, x, f, u: A.HF * 0 + A.hv(1, 0, 0) * x + A.hv(0, 1, 0) * f + A.hv(0, 0, 1) * u
    if kind == "side": A = Puller(pose("fours")); M = A.meshes(vx) + person((0, 6.5, 0), 180); c = quick.camera((62, .75, 5.0), (0, .75, 2.9), 137, W, HGT)
    elif kind == "quarter": A = Puller(pose("fours")); M = A.meshes(vx) + person((4.0, -1.9, 0), -40); c = quick.camera((11.6, 13.8, 8.4), (.3, .1, 2.55), 54, W, HGT)
    elif kind == "head": A = Puller(pose("fours")); h = A.hd(0, .85, .05); M = A.meshes(.020, box=(h, 2.4)); c = quick.camera(h + aim(A, 3.1, 5.2, .9), h + aim(A, .16, -.14, .02), 46, W, HGT)
    else: A = Puller(pose("feed")); M = A.meshes(vx); print("height %.2f, over the fans %.2f" % (M[0][0][:, 2].max(), max(m[0][:, 2].max() for m in M)), "tail tip", A.P.at("tail4", (0, -4.55, .76)).round(2)); M = M + sail() + [strip(A)] + person((2.6, -3.6, 0), -50); c = quick.camera((18.9, 6.6, 7.6), (0, .55, 5.55), 34, W, HGT)
    im = quick.picture(M, c, sun=sun_for(c), ss=ss, sky=48, sun_power=1.40, sky_power=.42, back=(.42, .45, .49), floor=.17, size=2200); print(f"{kind}: {time.time() - t0:.1f} s", flush=True); return im
NAMES = dict(side="B  the standing puller, 5 m at the shoulder, beside our own 3 m animal", quarter="from the front, slightly above", head="the head", feed="the moment of the film: 9 m tall, pulling a 12 m sail down")
def name(im, s): im = im.copy(); cv2.putText(im, s, (int(W * .015), int(W * .026)), cv2.FONT_HERSHEY_SIMPLEX, W / 1600 * .8, (25, 25, 25), max(1, W // 900), cv2.LINE_AA); return im
if __name__ == "__main__":
    k = a["only"].split(",")
    if len(k) == 1: quick.save(ROOT / a["out"], name(shot(k[0]), NAMES[k[0]]), 95)
    else:                                                 # every picture in its own process, three threads each, all at the same time
        part = lambda x: a["out"].replace(".jpg", f"_{x}.png"); env = dict(os.environ, SL_THREADS="3", NUMBA_NUM_THREADS="3"); run = [subprocess.Popen([sys.executable, __file__] + [f"{q}={v}" for q, v in a.items() if q not in ("only", "out")] + [f"only={x}", f"out={part(x)}"], env=env) for x in k]
        assert not any([r.wait() for r in run]); quick.save(ROOT / a["out"], quick.sheet([cv2.imread(str(ROOT / part(x)))[..., ::-1] for x in k], int(a["cols"])), 92); [(ROOT / part(x)).unlink() for x in k]
