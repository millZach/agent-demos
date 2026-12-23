"""Checks the story by numbers: what is in the picture when. System Python:  python take/beats.py"""
import math, pathlib, sys
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parent / "src")]; import path, plan, world, late, cast
def project(P, t, f=.5):
    """Places to picture coordinates (0..1 across, 0..1 down); nan behind us."""
    M = path.matrix(t); q = (np.atleast_2d(P) - M[:3, 3]) @ M[:3, :3]; z = -q[:, 2]; z = np.where(z > .02, z, np.nan); return np.stack([.5 + f * q[:, 0] / z, .5 - f * q[:, 1] / z * 16 / 9], 1)
floor = lambda x, y: np.where((np.asarray(y) < 9.5) & (np.asarray(y) < 6.8 + .55 * np.asarray(x)), 0.0, -6.0)
def giant(name="hero"):
    x, y, h = cast.place(name); a = math.radians(h); return lambda p: np.array([x + p[0] * math.cos(a) + p[1] * math.sin(a), y - p[0] * math.sin(a) + p[1] * math.cos(a), -6 + p[2]])
def mast_track(lift=plan.GIANT_LIFT, T=np.arange(-20, 26, .02)):
    """The tip of the hero's mast, from hanging to gripping the stalk, so that WE see it rise between lift[0] and lift[1]."""
    w = giant(); lo, hi = w((-.2, 3.4, 4.2)), w((-1.5, 1.55, 8.8)); mid = w((-.4, 3.2, 7.6)); E = path.eye(0)[0]; t0, t1 = lift[0] - np.linalg.norm(lo - E) / 4, lift[1] - np.linalg.norm(hi - E) / 4; k = path.smooth((T - t0) / (t1 - t0)); P = np.outer((1 - k) ** 2, lo) + np.outer(2 * k * (1 - k), mid) + np.outer(k * k, hi); return late.Track(T, P[:, None]), t0, t1, lo, hi
if __name__ == "__main__":
    tr, t0, t1, lo, hi = mast_track(); print("mast lifts in its own time", round(t0, 2), "to", round(t1, 2), "| tip low", lo.round(1), "high", hi.round(1), "| shadow low", late.shadow_place(lo, floor)[0].round(1), "high", late.shadow_place(hi, floor)[0].round(1))
    for t in np.arange(0, 16.1, .5):
        E = path.eye(t)[0]; a, b = tr.seen(t, E), tr.shadow(t, E, floor); S = late.shadow_place(tr.at(b), floor)[0]; u = lambda x: float(np.clip((x - t0) / (t1 - t0), 0, 1)); p, q = project(tr.at(a), t)[0], project(S, t)[0]; print(f"{t:5.1f}  mast up {u(a[0]):4.2f} at ({p[0]:5.2f},{p[1]:5.2f})    its shadow up {u(b[0]):4.2f} at ({q[0]:5.2f},{q[1]:5.2f})  {np.linalg.norm(S - E):4.1f} m off, lag {a[0] - b[0]:4.2f} s")
    X = plan.RUNNER; b = math.hypot(X["y"] - plan.STAND[1], 1.9); print("runner")
    for t in np.arange(15.2, 17, .1): E = path.eye(t)[0]; im = [X["x"] + X["v"] * (q - X["passes"]) for q in plan.runner_images(t, E)]; print(f"{t:5.2f} yaw {path.eye(t)[1]:5.1f}", [(round(x, 2), *project([(x, X["y"], -4.8)], t)[0].round(2)) for x in im])
