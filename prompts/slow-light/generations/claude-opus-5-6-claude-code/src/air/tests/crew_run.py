"""Quick check without Blender: every path is finite, slower than light where it should be, and where the near ones are on screen."""
import sys, time; sys.path[:0] = ["air", "src"]
import numpy as np, flight as L, crew as W
t0 = time.time(); D, P, K, V, M, O, U = W.Hoops(), W.Pairs(), W.Kites(), W.Veils(), W.Mites(), W.Loose(), W.Dust(); print(f"made in {time.time() - t0:.1f} s")
for n, g in (("hoops", D), ("pairs", P), ("kites", K), ("veils", V), ("loose", O)):
    sp = []
    for t in np.arange(-2, 25, .5): tau = np.full(g.n, t); sp.append(np.linalg.norm((g.pos(tau + .01) - g.pos(tau - .01)) / .02, axis=1))
    sp = np.array(sp); print(n, g.n, "fastest", sp.max(0).round(2)[:12], "middle", round(float(np.median(sp)), 2))
for t in np.arange(0, 7, .5):
    e = L.eye_at(t)[0]; row = []
    for n, g in (("hoop", D), ("pair", P)):
        ta = L.seen(g.pos, t, e, g.n); p = g.pos(ta); x, y, z = L.screen(p, t)
        for i in range(g.n):
            if z[i] > 0 and -100 < x[i] < 2020 and -100 < y[i] < 1180 and (n == "hoop" or i % 2 == 0): row.append(f"{n}{i}({x[i]:.0f},{y[i]:.0f},{np.linalg.norm(p[i] - e):.1f}m)")
    print(f"{t:.1f}", " ".join(row))
print("links", len(V.links))
