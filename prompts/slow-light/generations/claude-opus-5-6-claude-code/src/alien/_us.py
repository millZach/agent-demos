"""Our whole body in grey without a graphics card:  python alien/_us.py [cell]   -> look/alien/_us.jpg"""
import sys; from kit import *
from body import Body, EYES, to_hand, spread
from head import Head, eyeballs
def main():
    h = float(sys.argv[1]) if len(sys.argv) > 1 else .9; t = time.time(); B = spread(Body()); print(f"plan {time.time() - t:.0f} s", flush=True)
    def size(P): R = P * A(1, 1, 1); R[:, 0] = np.abs(R[:, 0]); q = to_hand(R); return np.where((q[:, 2] > -50) & (np.abs(q[:, 0]) < 17) & (np.abs(q[:, 1]) < 14), h / 2, h)
    V, Q = mesh(B.field, A(-118, -45, -2), A(118, 34, 282), h / 2, size=size, lmax=5, rounds=4, say="body"); c = (.36, .33, .30); L = [(V, Q, c)]; z = np.load(CACHE / "kept_head.npz"); L.append((z["v"] + EYES, z["q"], c)); H = Head()
    for e in H.halo: v, q, _ = e.sheet(.8); L.append((v + EYES, q, c))
    L += [(v + EYES, f, k) for v, f, k in eyeballs()]; np.savez(CACHE / "us_new.npz", n=len(L), **{f"v{i}": a[0].astype("f4") for i, a in enumerate(L)}, **{f"q{i}": a[1].astype("i4") for i, a in enumerate(L)}, **{f"c{i}": np.broadcast_to(np.asarray(a[2], "f4"), a[0].shape) for i, a in enumerate(L)}); import os; os.replace(CACHE / "us_new.npz", CACHE / "us_clay.npz"); S = Scene(L, ground=0, amb=.7); pics, lab = [], []; sun = (-.45, -.55, .62)
    for n, e, tg, f, s in (("side", (900, -12, 165), (0, -12, 165), 21, (.6, .55, .62)), ("three-quarter", (560, 700, 250), (0, -10, 160), 21, (-.55, .55, .62)), ("front", (0, 900, 170), (0, -10, 160), 21, (-.7, .5, .6)), ("back three-quarter", (-520, -740, 230), (0, -10, 160), 21, (-.75, -.2, .6)),
        ("shoulder", (150, 330, 235), (10, -12, 203), 24, (-.6, .5, .62)), ("shoulder from behind", (150, -350, 240), (10, -18, 200), 24, (-.6, -.5, .62)), ("arm and elbow, outside", (330, 60, 200), (42, -16, 185), 24, (.3, .7, .6)), ("trunk side", (330, 40, 185), (0, -16, 172), 32, (.3, .7, .6))): pics.append(S.view(persp(e, tg, f), 700, 1050, sun=s, bg=(.10, .12, .16))); lab.append(n)
    sheet(str(ROOT / "look/alien/_us.jpg"), pics, 4, lab); print(f"{time.time() - t:.0f} s")
if __name__ == "__main__": main()          # the worker processes import this file too
