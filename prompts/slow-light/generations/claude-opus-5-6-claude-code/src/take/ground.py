"""The ground under our feet, read from the land itself.  System Python, on the farm:  python take/ground.py
Writes take/ground.npz   heights on a 5 cm grid for the feet (path.ground reads it)
       tex/take_floor.npz  a patch of floor along our way, only for scenes without walk/'s own floor and gap
       tex/take_side.npz   the ledge further to the right than land/ made it (we turn 17 degrees to our own hand): python take/ground.py side makes only this one."""
import os; os.environ.setdefault("NUMBA_NUM_THREADS", "24")
import pathlib, sys, time
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(ROOT / "src"), str(ROOT / "land"), str(ROOT / "walk")]
import shape as S, mesh as M, noise as N, plan
fbm = N.fbm2; smooth = S.smooth
def side():
    """The clay at our feet from 60 to 80 degrees right of the start, with the same step and the same recipe as land/mesh.py's ledge."""
    import math
    keep_, got = M.save, {}; M.save = lambda name, px, P, c, frost, wet, **more: got.update(co=P.astype("f4"), col=c.astype("f4"), frost=frost.astype("f4"), wet=wet.astype("f4"), **more); az = np.arange(math.radians(-60), math.radians(60), .62 / M.F); az = np.arange(az[-1], math.radians(80), .62 / M.F); el = np.arange(math.atan2(2.8, 14.5), math.radians(62), .62 / M.F)[::-1]; A, E = np.meshgrid(az, el); R = 2.8 / np.tan(E); M.ground("side", np.sin(A) * R, np.cos(A) * R, 1.0); M.save = keep_; np.savez(ROOT / "tex" / "take_side.npz", **got); print("side", got["co"].shape)
def heights(x, y): return S.height(x, y, True)                                          # holds the real gap and trail of walk/ since 22 December, 15:13
if __name__ == "__main__":
    side()
    if "side" in sys.argv: sys.exit()
    t = time.time(); dx = .05; xs, ys = np.arange(-3.0, 7.0, dx), np.arange(-2.5, 31.5, dx); X, Y = np.meshgrid(xs, ys); z, d = heights(X, Y)
    import cv2
    f = ROOT / "take" / "ground.npz"; np.savez(f, at=np.array([xs[0], ys[0], dx]), z=cv2.GaussianBlur(z.astype("f4"), (0, 0), 1.6)); print("feet", z.shape, f"{time.time() - t:.0f} s"); g = lambda x, y, z=z, a=xs[0], b=ys[0], d_=dx: float(z[int((y - b) / d_), int((x - a) / d_)])
    for p in plan.WAY: print("  way", p, "ground", round(g(*p[:2]), 2))
    xs, ys = np.arange(-42, 46, .06), np.arange(-1.7, 1.71, .05); X, Y = np.meshgrid(xs, ys); G, _ = S.height(X, plan.RUNNER["y"] + Y, True); w = plan.SCAR_WIDE / 2 * (1 + .35 * fbm(X, 0 * Y, 2.2, 3, 803)); r = w - np.abs(Y); n1, n2, n3 = fbm(X, Y, 1.4, 4, 801), fbm(X, Y, .42, 4, 802), fbm(X, Y, .11, 3, 804); b = N.blocks2(X, Y, .30, 805, .9, .5)          # a grey stand-in: a trench of thrown-up clods between two ragged walls
    z = np.where(r > 0, .03 - .05 * smooth(r / .5) + .13 * np.maximum(b[..., 2] - .35, 0) * smooth(b[..., 3] / .05) + .07 * n2 + .02 * n3 + .05 * n1, -.25) + np.where(r > -.25, .15 * np.exp(-(r / .16) ** 2) * (1 + 1.2 * n2 + .6 * n1), 0); np.savez(ROOT / "tex" / "take_scar.npz", co=np.stack([X, plan.RUNNER["y"] + Y, G + z], -1).astype("f4")); print("scar", z.shape, f"{time.time() - t:.0f} s")
    px = .045; xs, ys = np.arange(-9, 12, px), np.arange(5.0, 26.5, px); X, Y = np.meshgrid(xs, ys); z, d = heights(X, Y); P = np.stack([X, Y, z], -1); n = M.normals(P); c, fr, wet = M.dress(P, n, d); rb, _ = M.rubble(X, Y, d); s = d["ledge"]; top = (s > 0) & (z > -.3); b, _, chip, _ = S.lip_rock(X, Y, s, True); bare = np.where(top, b, 0)
    np.savez(ROOT / "tex" / "take_floor.npz", co=P.astype("f4"), col=c.astype("f4"), frost=fr.astype("f4"), wet=wet.astype("f4"), rubble=rb.astype("f4"), bare=bare.astype("f4"), chip=(chip * bare).astype("f4"), own=top.astype("f4")); print("floor", z.shape, f"{time.time() - t:.0f} s")
    print("the rim, heights in cm below the floor (-5.95): rows y 28.6 .. 31.0, columns x 1.8 .. 4.4")
    for y in np.arange(28.6, 31.01, .2): print(f"  {y:5.1f} ", " ".join(f"{(g(x, y) + 5.95) * 100:5.0f}" for x in np.arange(1.8, 4.41, .2)))
