"""Does anything jump between neighbouring frames? Every giant, its shadow on the ground (and the hero's leaf) over the whole film, 30 frames a second, as points of a picture 1920 wide.   python giant/try_smooth.py [from=0 to=25]
jump = how far a point is from where its two neighbours in time say it should be (second difference), only points that are in the picture. The camera stands still for this measure, so only the animal's own movement counts."""
import os, sys, pathlib
os.environ["NUMBA_NUM_THREADS"] = "2"; os.environ["SL_THREADS"] = "2"
import multiprocessing as mp, numpy as np
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(ROOT / "giant"), str(ROOT), str(ROOT / "src"), str(ROOT / "take")]
if os.environ.get("SL_TAKE"): sys.path[:0] = [str(ROOT / os.environ["SL_TAKE"] / q) for q in ("take", "src")]          # another path of the eye: SL_TAKE=take/next
import path, world
from giant import api as G
a = dict([("from", "0"), ("to", "25")]); a.update(x.split("=", 1) for x in sys.argv[1:] if "=" in x); FR = np.arange(int(float(a["from"]) * 30), int(float(a["to"]) * 30) + 1); L = -np.array(world.to_sun(), float); L /= np.linalg.norm(L)
def look(P, t): M = path.matrix(t).astype(float); q = (P - M[:3, 3]) @ M[:3, :3]; z = -q[:, 2]; x, y = 960 + 960 * q[:, 0] / np.maximum(z, .1), 540 - 960 * q[:, 1] / np.maximum(z, .1); return z, (z > .2) & (x > -40) & (x < 1960) & (y > -40) & (y < 1120)
def one(n):
    out = []; g = G.Giant(n, light=True); names = [str(b) for b in g.bones]; main = np.array(g.W)[np.arange(len(g.W)), np.argmax(g.w, 1)]; ground = float(np.median(g.mv.place[:, 2]))
    for kind in a.get("kind", "seen,shadow").split(","):
        P, R, B = [], [], []
        for f in FR:
            t = f / 30.0; E = np.asarray(path.eye(t)[0], float); T = G.moments(g, t, E, kind); V = g.shape(T); V = np.concatenate([V, g.ear("L", T), g.ear("R", T)] + ([np.concatenate(g.leaf.seen(g.lips(T)))] if g.leaf else [])).astype(float)
            if kind == "shadow": V = V + L * ((ground - V[:, 2]) / L[2])[:, None]
            P = (P + [V])[-3:]
            if len(P) < 3: continue
            z, ok = look(P[1], t - 1 / 30); 
            if not ok.any(): continue
            ok = ok & (np.abs(P[1][:, 2]) < 30); j = np.linalg.norm(P[2] - 2 * P[1] + P[0], axis=1) * 960 / np.maximum(z, 1.0) * ok; s = np.linalg.norm(P[2] - P[0], axis=1) / 2 * 30 * ok; k = int(j.argmax()); R.append((f - 1, j[k], np.percentile(j[ok], 99), s.max(), k)); nn = len(main) + sum(len(g.ears[q]['V']) for q in 'LR'); B.append((f - 1, j[:nn].max(), int(j[:nn].argmax())))
        if g.leaf and B: b_ = np.array(B); b_ = b_[np.argsort(-b_[:, 1])[:6]]; out.append(f"{n:6} {kind:6} without the leaf, largest: " + "; ".join(f"{u[0] / 30:.2f} s {u[1]:.1f}" for u in b_))
        if not R: out.append(f"{n:6} {kind:6} never in the picture"); continue
        R = np.array(R); nb = len(main); ne = [len(g.ears[q]["V"]) for q in "LR"]; name = lambda k: names[main[k]] if k < nb else "earL" if k < nb + ne[0] else "earR" if k < nb + sum(ne) else "leaf" if k < nb + sum(ne) + len(g.leaf.P0) else "strip"
        med = np.array([np.median(R[max(i - 6, 0):i + 7, 1]) for i in range(len(R))]); bad = np.argsort(-(R[:, 1] - med))[:5]; out.append(f"{n:6} {kind:6} in the picture {len(R)} frames; jump: middle {np.median(R[:, 1]):.2f}, largest {R[:, 1].max():.2f} at {R[R[:, 1].argmax(), 0] / 30:.2f} s; fastest {R[:, 3].max():.1f} m/s at {R[R[:, 3].argmax(), 0] / 30:.2f} s | stands out most: " + "; ".join(f"{R[i, 0] / 30:.2f} s {R[i, 1]:.1f} (around {med[i]:.1f}) {name(int(R[i, 4]))}" for i in bad))
    return "\n".join(out)
if __name__ == "__main__":
    with mp.get_context("fork").Pool(8) as p:
        for r in p.imap_unordered(one, a.get("who", "hero,under,left,bank,calf,over1,over2,west").split(",")): print(r, flush=True)
