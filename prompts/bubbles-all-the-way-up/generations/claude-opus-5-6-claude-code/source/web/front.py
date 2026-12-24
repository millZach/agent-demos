"""When every point of the skin and of the water turns wet, and how the grains ride on the moving foam.   PYTHONPATH=lib py/bin/python web/front.py [still] [net] [ride]     (nothing = all three)
still -> out/web/tau.npz      film seconds for V and W of the still foam (out/wet_d.npz), for the sketch
net   -> out/web/tau_net.npz  the same for the moving foam (out/foam/net.npz, water_m.npz), by where its points are in still 1; ds = how far each point of the water lies from the line of its seam (mm): from that line it grows
ride  -> out/web/ride.npz     how far each grain has been carried from its place in still 1 (mm, growth of the whole foam taken out), at the moments cam.moment() begins and ends with"""
import os, sys, numpy as np, time
from scipy.spatial import cKDTree
from grains import arrival
import cam
t0 = time.time(); want = sys.argv[1:] or ["still", "net", "ride"]; say = lambda *a: print(*a, f"{time.time() - t0:.0f} s", flush=True)
def front(V, seam, W, out, line=False):
    s = V[seam].mean(1); tree = cKDTree(s); f = lambda P: np.minimum(tree.query(P.astype(np.float32), distance_upper_bound=1.5, workers=10)[0], 1.5); d = dict(V=arrival(V, f(V)), W=arrival(W, f(W)))
    if line:                                                   # exact distance to the nearest of the three nearest pieces of seam
        _, i = tree.query(W.astype(np.float32), k=3, workers=10); a, b = V[seam[:, 0]], V[seam[:, 1]]; m = np.full(len(W), 9.)
        for k in range(3): p, q = a[i[:, k]], b[i[:, k]]; e = q - p; u = np.clip(((W - p) * e).sum(1) / ((e * e).sum(1) + 1e-12), 0, 1); m = np.minimum(m, np.linalg.norm(W - p - e * u[:, None], axis=1))
        d["ds"] = m.astype(np.float16); say("distance to the seam line, mm:", np.percentile(m, [0, 5, 25, 50, 75, 95, 100]).round(3))
    np.savez(out, **{k: v if k == "ds" else v.astype(np.float32) for k, v in d.items()}); say(out, len(V), "points of film", len(W), "of water; wet between", np.percentile(d["V"], [0, 100]).round(2))
if "still" in want: z = np.load("out/wet_d.npz"); front(z["V"].astype(np.float64) * 1e3, z["seam"], z["W"].astype(np.float64) * 1e3, "out/web/tau.npz")
if "net" in want: z = np.load("out/foam/net.npz"); w = np.load("out/foam/water_m.npz"); front(z["V"].astype(np.float64), z["seam"], w["W"].astype(np.float64) * 1e3, "out/web/tau_net.npz", True)
if "ride" in want:
    from move import Foam, grown, CENTRE
    f = Foam(); P = np.load("out/web/grains.npz")["base"]; c = CENTRE * 1e3; T = [cam.moment(0), cam.JOIN]; b = f.bind(P * 1e-3); D = [((c + (f.carry(b, t) * 1e3 - c) / grown(t)) - P).astype(np.float16) for t in T]; np.savez("out/web/ride.npz", D0=D[0], D1=D[1], T=np.array(T)); say("ride", T, "moved by (mm) half, 99 %, most:", np.percentile(np.linalg.norm(D[0], axis=1), [50, 99, 100]).round(3), "between the two:", np.percentile(np.linalg.norm(D[1] - D[0], axis=1), [50, 99, 100]).round(3))
