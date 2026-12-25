"""flames that burn on to 56 s and never run backwards: after the 215 made pictures a stretch of them repeats, its end faded over 12 pictures into its start. repeats are hard links"""
import openvdb, numpy as np, os, glob
W = "/root/work/christmas/w_desert/wisps/"; [os.remove(f) for f in glob.glob(W+"f_*.vdb") if int(f[-8:-4]) > 215]
def rd(i):
    o = []
    for nm in ("flame", "temperature"): g = openvdb.read(f"{W}f_{i:04d}.vdb", nm); A = np.zeros((76, 76, 100), np.float32); g.copyToArray(A); o.append(A); tr = g.transform
    return o, tr
D = {i: rd(i) for i in range(50, 216)}; K = 12; best = min(((sum(float(((D[b-j][0][0]-D[a-j][0][0])**2).sum()) for j in (0, 4, 8)), a, b) for a in range(64, 100) for b in range(180, 216))); _, a, b = best; print("== repeat", a, "to", b, "difference", round(best[0], 1), "against neighbours 8 apart", round(sum(float(((D[b-j][0][0]-D[b-j-8][0][0])**2).sum()) for j in (0, 4, 8)), 1))
for j in range(K):                                                                                           # picture b-K+1+j leans towards a-K+1+j
    w = (j+1)/(K+1); w = w*w*(3-2*w); (f0, t0), tr = D[b-K+1+j]; (f1, t1), _ = D[a-K+1+j]; F = f0*(1-w)+f1*w; T = (t0*f0*(1-w)+t1*f1*w)/(F+1e-5); gr = []
    for nm, X in (("flame", F), ("temperature", np.where(F > .01, T, 0))): g = openvdb.FloatGrid(); g.copyFromArray(X, tolerance=.004); g.name = nm; g.transform = tr; g.gridClass = openvdb.GridClass.FOG_VOLUME; gr.append(g)
    openvdb.write(f"{W}m_{b-K+1+j:04d}.vdb", grids=gr)
for j in range(K): os.replace(f"{W}m_{b-K+1+j:04d}.vdb", f"{W}f_{b-K+1+j:04d}.vdb")
n = 2600
for i in range(b+1, n+1):
    q = f"{W}f_{i:04d}.vdb"; s = a+1 + (i-b-1) % (b-a)
    if os.path.exists(q): os.remove(q)
    os.link(f"{W}f_{s:04d}.vdb", q)
print("== files", len(glob.glob(W+"f_*.vdb")))
