"""How near does everything that has a light copy come to the picture? For the table NEED in take/film.py: who comes nearer to the edge than MARGIN of the picture's width, directly or in the pool, must be there in full.
The real bodies, each point at its own late moment, every 2nd frame; nothing hides anything. System Python, on the farm, half a minute:   nice taskset -c 234-281 python take/margin.py
A number is the smallest distance to the edge of the picture in percent of its width (0: in the picture), and the second where that is."""
import os
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import pathlib, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
R = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(R), str(R / "src"), str(R / "take")]
import sections, path, plan
FPS = sections.FPS
MARGIN = 15.0; W = plan.WATER; POOL = (4.0, 35.0, 7.0); T = np.arange(1, sections.FRAMES + 1, 2 * sections.K); far = 999.0
def edge(P, t, wet=False):
    """Percent of the picture's width from its edge, the nearest of the points."""
    M = np.asarray(path.matrix(t)); E = M[:3, 3]; P = np.asarray(P, float).reshape(-1, 3)
    if wet: P = P[P[:, 2] > W + .02] * (1, 1, -1) + (0, 0, 2 * W); k = (W - E[2]) / np.minimum(P[:, 2] - E[2], -1e-3) if len(P) else np.zeros(0); H = E + k[:, None] * (P - E); P = P[np.hypot(H[:, 0] - POOL[0], H[:, 1] - POOL[1]) < POOL[2]]
    if not len(P): return far
    q = (P - E) @ M[:3, :3]; d = -q[:, 2]; q = q[d > .04]; d = d[d > .04]
    return far if not len(d) else float(np.maximum(np.maximum(np.abs(q[:, 0] / d) - 1, np.abs(q[:, 1] / d) - .5625), 0).min() * 50)
def giant(a):
    n, fr = a; from giant import api as G; g = G.load(n, light=True, make=False); o = []
    for f in fr:
        t = (f - 1) / FPS; E = path.eye(t)[0]; r = []
        for kind in ("seen", "mirror"):
            if kind == "mirror" and t < 9: r.append(far); continue
            m = G.moments(g, t, E, kind); P = [g.shape(m), g.ear("L", m), g.ear("R", m)] + (list(g.leaf.seen(g.lips(m) if hasattr(g, "lips") else m)) if getattr(g, "leaf", None) else []); r.append(edge(np.concatenate(P), t, kind == "mirror"))
        o.append((f, *r))
    return n, o
def us(a):
    """Our own body and hands from the bones, each as a thick stick; and our image in the water."""
    _, fr = a; import bones; B = bones.Bones(); N = bones.NAMES; rest = np.array([[np.array(bones.P.B[n][1]) * .01 + (np.array(bones.P.B[n][2]) - bones.P.B[n][1]) * .01 * u for u in (0, .33, .67, 1)] for n in N]); r = np.array([.05 if n.startswith(("hand", "f1", "f2", "t1", "t2", "f3")) else .17 if n.startswith(("hips", "spine", "chest", "clav")) else .10 for n in N]); ball = np.array([(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1)], float); ball /= np.maximum(np.linalg.norm(ball, axis=1, keepdims=True), 1)
    hand = lambda s: [i for i, n in enumerate(N) if n.endswith("_" + s) and n.startswith(("hand", "f1", "f2", "f3", "t1", "t2"))]; head = [i for i, n in enumerate(N) if any(q in n for q in ("head", "jaw", "neck", "lid", "eye", "halo", "lip", "ear", "throat"))]; body = [i for i in range(len(N)) if i not in head + hand("R") + hand("L")]; o = {k: [] for k in ("body", "hand_R", "hand_L", "image")}
    for f in fr:
        t = (f - 1) / FPS
        for what, sets in (("seen", dict(body=body, hand_R=hand("R"), hand_L=hand("L"))), ("mirror", dict(image=list(range(len(N)))))):
            if what == "mirror" and t < 15: o["image"].append((f, far, far)); continue
            M = B.at(B.moments(t, what)); P = np.einsum("bij,bkj->bki", M[:, :3, :3], rest) + M[:, None, :3, 3]; P = P[:, :, None] + ball * r[:, None, None, None]
            for k, i in sets.items(): v = edge(P[i], t, what == "mirror"); o[k].append((f, far, v) if what == "mirror" else (f, v, far))
    return list(o.items())
def runner(a):
    """The stretch of the runner that can be seen, as a box that is as long as it, at the moments both images show."""
    _, fr = a; o = []; Q = plan.RUNNER; box = np.array([(x, y, z) for x in np.linspace(-1.6, 2.4, 9) for y in (-.6, 0, .6) for z in (0, .6, 1.2, 1.8)])
    te = np.arange(8, 24, .004); X = Q["x"] + Q["v"] * (te - Q["passes"])
    for f in fr:
        t = (f - 1) / FPS; E = path.eye(t)[0]; g = te + np.linalg.norm(np.stack([X, np.full(len(X), Q["y"]), np.full(len(X), -5.2)], 1) - E, axis=1) / 4 - t; i = np.flatnonzero((g[1:] > 0) != (g[:-1] > 0)); o.append((f, min([edge(np.array([X[k], Q["y"], -5.95]) + box, t) for k in i], default=far), far))
    return "runner", o
if __name__ == "__main__":
    from giant import api as G
    names = list(G.cast.GIANTS); parts = [list(p) for p in np.array_split(T, 5)]; jobs = [(giant, (n, p)) for n in names for p in parts] + [(us, ("us", p)) for p in parts[:]] + [(runner, ("runner", list(T)))]; got = {}
    with ProcessPoolExecutor(46) as ex:
        for r in [ex.submit(f, a) for f, a in jobs]:
            v = r.result()
            for n, o in (v if isinstance(v, list) else [v]): got.setdefault(n, []).extend((int(f), a, b) for f, a, b in o)
    print("thing    " + "".join(f"{s:>22s}" for s in sections.SECTIONS) + "    must be in full (seconds)")
    for n, o in got.items():
        o = np.array(sorted(o)); line = []; near = np.minimum(o[:, 1], o[:, 2])
        for s, (a, b) in sections.SECTIONS.items(): k = (o[:, 0] >= a - 1) & (o[:, 0] <= b + 1); q = o[k]; i, j = q[:, 1].argmin(), q[:, 2].argmin(); say = lambda v, f, w: f"{w}{v:.0f}% {(f - 1) / FPS:.1f}s" if v < 60 else "-"; line.append(f"{say(q[i, 1], q[i, 0], '')} {say(q[j, 2], q[j, 0], 'pool ')}")
        on = near < MARGIN; e = np.diff(np.r_[0, on.astype(int), 0]); runs = [(round((o[i, 0] - 1) / FPS, 2), round((o[j - 1, 0] - 1) / FPS, 2)) for i, j in zip(np.flatnonzero(e > 0), np.flatnonzero(e < 0))]; print(f"{n:9s}" + "".join(f"{q:>22s}" for q in line) + f"    {runs}")
