"""Does anybody touch anybody on the road?  Plain python, a few seconds:  ./W -f -p -m 1 -t 1 src/city/roadcheck.py [old] [dt=.05]
Outlines of the real bodies from above, mirrors and wheels included, from -3.1 to 8.4 s (37.4 to 40.5 s of the film is -3.1 to 0).  car - car, car - delivery rider, car - people of the crowd, car - what stands about
(cache/city/standing.npy, points between .2 and 1.5 m high, written by roadstand.py). The rider goes as people/things.py lets them ride.
PEOPLE=<folder> in front: another folder with a people/ in it, for example cache/people/try. old: the list of people/cars.py without city/traffic.py"""
import functools, math, os, sys
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
PEOPLE = os.environ.get("PEOPLE", "/root/worlds/src")
sys.path[:0] = [os.environ.get("CITY", "/root/worlds/src/city"), PEOPLE, "/root/worlds/src"]
import numpy as np
from common import plan
print = functools.partial(print, flush=True)
src = open(PEOPLE + "/people/cars.py").read()
YEL = (.6, .3, .01)
CARS = dict(plan=plan, math=math, YEL=YEL)
exec("FLEET = [" + src[src.index("FLEET = [") + 9: src.index("\n]\n", src.index("FLEET = [")) + 2] + "\n" + src[src.index("def where(c, t):"): src.index("\n\n\n", src.index("def where(c, t):"))], CARS)
if "old" not in sys.argv:
    import traffic
    traffic.change(CARS)
    print("with", traffic.__file__)
FLEET, where = CARS["FLEET"], CARS["where"]
DT = next((float(a[3:]) for a in sys.argv if a.startswith("dt=")), .05)
T = np.arange(-3.1, 8.41, DT)
NEED = .30


def hull(P):
    a = np.linspace(0, 2 * np.pi, 97)[:-1]
    P = np.asarray(P, float)
    P = P[np.unique(np.argmax(P @ np.stack([np.cos(a), np.sin(a)]), 0))]                    # the outermost points in 96 directions
    c = P.mean(0)
    return P[np.argsort(np.arctan2(*(P - c).T[::-1]))]


OUT = {}
MIRROR = {"taxi": (.20, .80), "sedan": (.20, .68), "suv": (.20, .86), "van": (.24, 2.0), "bus": (.26, 6.0)}
for k in MIRROR:
    p = f"/root/worlds/cache/city/cars2/{k}.npz"
    d = np.load(p if os.path.exists(p) else f"/root/worlds/cache/people/cars/{k}.npz")
    hw = float(d["W"]) / 2
    OUT[k] = hull(np.concatenate([d["V"][:, :2], [(s * (hw + MIRROR[k][0]), MIRROR[k][1] + e) for s in (-1, 1) for e in (-.06, .06)]]))
OUT["rider"] = np.array([(-.36, -.95), (.36, -.95), (.36, .95), (-.36, .95)])


def put(kind, x, y, h):
    a = h - math.pi / 2
    return OUT[kind] @ np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]]) + (x, y)


def away(P, X):
    """distance of points X from the outline P, below 0 inside"""
    A, B = P, np.roll(P, -1, 0)
    d = B - A
    q = np.clip(((X[:, None] - A) * d).sum(2) / (d * d).sum(1), 0, 1)
    r = np.linalg.norm(X[:, None] - (A + q[..., None] * d), axis=2).min(1)
    n = np.stack([d[:, 1], -d[:, 0]], 1)
    return np.where((((X[:, None] - A) * n).sum(2) <= 0).all(1), -r, r)


def gap(P, Q):
    """distance of two outlines, below 0: how deep in each other"""
    best = -9
    for A, B in ((P, Q), (Q, P)):
        e = np.roll(A, -1, 0) - A
        n = np.stack([e[:, 1], -e[:, 0]], 1) / np.linalg.norm(e, axis=1)[:, None]
        best = max(best, ((B[None] - A[:, None]) * n[:, None]).sum(2).min(1).max())
    return best if best <= 0 else min(away(P, Q).min(), away(Q, P).min())


def tell(what, rows, need=NEED):
    bad = [r for r in rows if r[0] < need]
    print(f"\n{what}: {'OK' if not bad else str(len(bad)) + ' TOO NEAR'}, smallest gap {min(r[0] for r in rows):.2f} m" if rows else f"\n{what}: OK, nobody within 2 m")
    for g, a, b, t, x, y in sorted(rows)[:max(6, len(bad))]:
        print(f"  {g:6.2f} m  {a}  -  {b}  at {t:5.2f} s, place {x:.1f} {y:.1f}{'   <-----' if g < need else ''}")


r = plan.MARKS["rider"]
ride = open(PEOPLE + "/people/things.py").read()
RIDE = dict(plan=plan, math=math)
if "def lane_of(" in ride:                                                     # the rider's own clock and distance from the kerb
    exec(ride[ride.index("ASIDE = "): ride.index("\n\n\n", ride.index("def lane_of("))], RIDE)
    print("rider: brakes and keeps", RIDE["ASIDE"], "m more")
else:
    RIDE["lane_of"] = lambda r, t: plan.lane(r["lane"], r["x_at_0"] + r["speed"] * t)
NAME = [f"{i} {c[0]} {c[1]}" for i, c in enumerate(FLEET)] + ["delivery rider"]
W = np.array([[where(c, t)[:3] for t in T] for c in FLEET] + [[RIDE["lane_of"](r, t) for t in T]])
KIND = [c[0] for c in FLEET] + ["rider"]
H = [[put(k, *w) for w in ws] for k, ws in zip(KIND, W)]
N = len(H)
if __name__ == "__main__":
    R = []
    for i in range(N):
        for j in range(i):
            d = np.hypot(*(W[i, :, :2] - W[j, :, :2]).T)
            g = [(gap(H[i][k], H[j][k]), NAME[j], NAME[i], T[k], *W[i, k, :2]) for k in np.nonzero(d < 14)[0]]
            if g and min(g)[0] < 2:
                R.append(min(g))
    tell("CAR - CAR", R)
    p = "/root/worlds/cache/city/farcars.npy"
    if os.path.exists(p) and abs(DT - .1) < 1e-9:
        F = np.load(p)
        OUT["far"] = np.array([(-.9, -2.23), (.9, -2.23), (.9, 2.23), (-.9, 2.23)])
        R = []
        for a in range(len(F)):
            for b in list(range(N - 1)) + [N + c for c in range(a)]:
                w = W[b] if b < N else F[b - N]
                k = min(len(T), len(w), len(F[a]))
                d = np.hypot(*(F[a][:k, :2] - w[:k, :2]).T)
                if d.min() < 9:
                    q = int(d.argmin())
                    R.append((gap(put("far", *F[a][q]), put(KIND[b] if b < N else "far", *w[q])), NAME[b] if b < N else f"far car {b - N}", f"far car {a}", T[q], *F[a][q][:2]))
        tell(f"FAR CARS ({len(F)})", R)
    try:
        if "nopeople" in sys.argv:
            raise SystemError("not asked for")
        from people import crowd
        print("people from", crowd.__file__)
        L = crowd.PEOPLE + crowd.FAR
        X = np.array([[crowd.place(p, t)[:2] for t in T[::2]] for p in L])
        R = []
        for i in range(N):
            for k in range(0, len(T), 2):
                x = X[:, k // 2]
                m = np.nonzero(np.hypot(*(x - W[i, k, :2]).T) < 9)[0]
                if len(m):
                    g = away(H[i][k], x[m]) - .33                            # half a body
                    for q in np.nonzero(g < 1.2)[0]:
                        R.append((g[q], NAME[i], f"{m[q]} {L[m[q]]['id']} {L[m[q]]['kind']}", T[k], *x[m[q]]))
        best = {}
        for q in R:
            if q[1:3] not in best or q[0] < best[q[1:3]][0]:
                best[q[1:3]] = q
        tell(f"CAR - PEOPLE ({len(L)})", list(best.values()))
    except Exception as e:
        print("people cannot be asked:", type(e).__name__, e)
    p = os.environ.get("STAND", "/root/worlds/cache/city/standing.npy")
    if os.path.exists(p):
        S = np.load(p, allow_pickle=True).item()
        X, who = S["X"], S["who"]
        best = {}
        for i in range(N):
            w = W[i]
            m = (X[:, 0] > w[:, 0].min() - 8) & (X[:, 0] < w[:, 0].max() + 8) & (X[:, 1] > w[:, 1].min() - 8) & (X[:, 1] < w[:, 1].max() + 8)
            x, n = X[m], who[m]
            for k in range(0, len(T), 2):
                q = np.nonzero(np.hypot(*(x - W[i, k, :2]).T) < 8)[0]
                if len(q):
                    g = away(H[i][k], x[q])
                    q, g = q[g < 1.0], g[g < 1.0]
                    for o in np.unique(n[q]):                                # every thing for itself, not only the nearest
                        z = np.nonzero(n[q] == o)[0]
                        a = z[g[z].argmin()]
                        key = NAME[i], S["names"][o]
                        if KIND[i] == "rider" and key[1].startswith(("P_b01", "H_b01", "bike")):
                            continue                                         # the rider himself
                        if key not in best or g[a] < best[key][0]:
                            best[key] = (g[a], *key, T[k], *x[q[a]])
        tell("CAR - WHAT STANDS ABOUT", list(best.values()))
