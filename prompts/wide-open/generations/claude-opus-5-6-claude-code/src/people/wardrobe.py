"""What everybody wears. Runs in py/bin/python: python people/wardrobe.py seat phase ...   writes people/cache/cloth_<seat>_<phase>.npz"""
import sys, time
import numpy as np
import core, cloth, cast
from body import solve, matrices, IX, pose_parts

H = .0105
WEAR = {
    5: [("skirt", dict(kind="skirt", leg=.98, flare=.10), dict(bend=2e-5, thick=.006)), ("blouse", dict(kind="top", ease=.034, sleeve=.60, hem=.045, neck=.074, scoop=.05, flare=.012), dict(bend=6e-5, thick=.009))],
    4: [("trousers", dict(kind="trousers", ease=.022, leg=.86), dict(bend=3e-5, thick=.005)), ("shirt", dict(kind="top", ease=.024, sleeve=.30, hem=.10, neck=.068, scoop=.02), dict(bend=5e-5, thick=.008))],
    6: [("trousers", dict(kind="trousers", ease=.020, leg=.95), dict(bend=3e-5, thick=.005)), ("tunic", dict(kind="top", ease=.026, sleeve=.72, hem=.26, neck=.066, scoop=.07, flare=.012), dict(bend=5e-5, thick=.008))],
    3: [("trousers", dict(kind="trousers", ease=.026, leg=.88, flare=.012), dict(bend=3e-5, thick=.005)), ("shirt", dict(kind="top", ease=.030, sleeve=.66, hem=.07, neck=.068, scoop=.05), dict(bend=5e-5, thick=.008))],
    7: [("trousers", dict(kind="trousers", ease=.020, leg=.93), dict(bend=3e-5, thick=.005)), ("shirt", dict(kind="top", ease=.026, sleeve=.60, hem=.12, neck=.070, scoop=.08), dict(bend=4e-5, thick=.008))],
    2: [("trousers", dict(kind="trousers", ease=.030, leg=.90, flare=.016), dict(bend=3e-5, thick=.005)), ("top", dict(kind="top", ease=.014, sleeve=0, hem=.05, neck=.082, scoop=.09), dict(bend=6e-5, thick=.008))],
    8: [("trousers", dict(kind="trousers", ease=.022, leg=.85), dict(bend=3e-5, thick=.005)), ("shirt", dict(kind="top", ease=.032, sleeve=.56, hem=.13, neck=.070, scoop=.07), dict(bend=4e-5, thick=.008))],
    9: [("trousers", dict(kind="trousers", ease=.020, leg=.95), dict(bend=3e-5, thick=.005)), ("tunic", dict(kind="top", ease=.026, sleeve=.70, hem=.24, neck=.068, scoop=.06, flare=.010), dict(bend=5e-5, thick=.008))],
}
WHEN = dict(sit=4.0, stand=60.0, end=67.0)


def cut(k, h=H):
    p = cast.person(k); out = []
    for name, a, b in WEAR[k]:
        V, F = cloth.garment(p, h=h, **a); out.append(dict(V=V, F=F, name=name, hold=V[:, 2] > V[:, 2].max() - .028 if a["kind"] != "top" else None, **b))
    return out


def extras(k, p, W, h, late=False):
    """Blankets and beads, laid on when everything else hangs."""
    more, ropes = [], []
    if k in (7, 6) and not late:
        V, F, R, top = cloth.shoulders_sheet(p, W, h * 1.05, *{7: (1.60, .92, 48), 6: (1.45, .74, 60)}[k], seed=k); more.append(dict(V=V, F=F, rest=R, name="blanket" if k == 7 else "shawl", bend=1.2e-5 if k == 7 else 5e-5, thick=.014, hold=top))
    if k in (9, 2) and not late:
        V, F, R = cloth.lap_sheet(p, W, h * 1.05, *{9: (1.0, .70), 2: (.85, .62)}[k]); more.append(dict(V=V, F=F, rest=R, name="blanket", bend=1.5e-5, thick=.013))
    if k == 5:
        for i, (d, n) in enumerate(((.10, 74), (.17, 92), (.25, 112))):
            ropes.append(dict(V=cloth.loop(p, W, d, n), name=f"beads{i}", thick=.0135))
    if k == 2:
        ropes.append(dict(V=cloth.loop(p, W, .06, 60), name="beads0", thick=.010))
    return more, ropes


def save(k, tag, C, **more):
    out = dict(more)
    for i, (name, a, b, F) in enumerate(C.parts):
        out.update({f"v{i}": C.X[a:b], f"f{i}": F, f"n{i}": name, f"r{i}": C.rest[i] , f"k{i}": np.zeros(b - a, int)})
    np.savez(f"people/cache/cloth_{k}_{tag}.npz", **out)


def moving(k, h, t0=57.6, t1=66.0, sub=6):
    """The late scene as one performance: standing, dancing, sitting down. Every second film-frame pair (30 a second) is kept."""
    p = cast.person(k); room = lambda t: cast.world(k, t); inv = np.linalg.inv(cast.place(k, t0)); W0 = matrices(solve(p, cast.pose(k, t0))); C, P, G = cloth.hang(p, W0, cut(k, h), h, log=f"{k} late", frames=50, settle=40, hold=True); m, r = extras(k, p, W0, h, True)
    if r:
        C = cloth.again(C, m, r, h); C = cloth.settle(C, P, G, W0, 40)
    if WEAR[k][-1][1].get("sleeve") == 0:                                  # a top without sleeves must not catch on the elbows
        P = P[~np.isin(P[:, 21].astype(int), [IX[b + S] for b in ("fore", "twist", "hand") for S in "RL"])]
    M = cast.place(k, t0); C.X = C.X @ M[:3, :3].T + M[:3, 3]; C.V = C.V @ M[:3, :3].T; n = int(round((t1 - t0) * 60)); Wp = room(t0); keepX, T = [], []; clk = time.time()
    for f in range(n + 1):
        t = t0 + f / 60; Wn = room(t); Q, H = pose_parts(P, G, Wn)
        if f % 6 == 0:
            Qo, _ = pose_parts(P, G, Wp); bw = cloth.waist(C, cloth.weights(Qo, C.X, .03)); d = cloth.nearest_parts(Qo, C.X, .05, 24)[2]; amt = np.where(C.pin, 1., .25 + .72 * np.exp(-(np.maximum(0, d - .008) / .030) ** 2))
        C.carry(Wp, Wn, bw, amt); C.look(Q, H, Wn); C.step(Q, H, sub=sub, drag=1.6, floor=cast.MAT, pins=cloth.held(C, Wn)); Wp = Wn
        if f % 2 == 0:
            keepX.append(C.X.astype(np.float32)); T.append(t)
    print(k, "moved", n, "frames in %.0f s" % (time.time() - clk), flush=True); save(k, "late", C, X=np.stack(keepX), T=np.array(T))


if __name__ == "__main__":
    k, phase = int(sys.argv[1]), sys.argv[2]; h = float(sys.argv[3]) if len(sys.argv) > 3 else (H if phase == "sit" else .0125); p = cast.person(k); t0 = time.time()
    if phase == "late":
        moving(k, h); sys.exit()
    W = matrices(solve(p, cast.pose(k, WHEN[phase]))); C, P, G = cloth.hang(p, W, cut(k, h), h, log=f"{k} {phase}"); m, r = extras(k, p, W, h)
    if m or r:
        C = cloth.again(C, m, r, h); C = cloth.settle(C, P, G, W, 90)
    save(k, phase, C); print(k, phase, C.n, "%.1f s" % (time.time() - t0), flush=True)
