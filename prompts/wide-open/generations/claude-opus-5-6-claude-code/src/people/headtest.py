"""One head at full detail in clay: py/bin/python people/headtest.py seat"""
import sys, time
import numpy as np
import core, body, face, cast
for k in [int(x) for x in sys.argv[1].split(',')]:
    t = time.time(); print(k, 'start', time.strftime('%X'), flush=True); f = cast.person(k).face; m = face.marks(f); P = face.parts(f, 0); G = np.zeros((20, 5)); V, F = core.mesh(P, G, *core.bounds(P, .004), float(sys.argv[2]) if len(sys.argv) > 2 else .0014, 2); N = core.normals(V, F); V = face.asym(V + N * face.lines(V, f)[:, None], k); K = np.zeros(len(V), int)
    for x in (1, -1):
        v, q, kind, _ = face.eyeball(m, x); F = np.concatenate([F, q + len(V)]); V = np.concatenate([V, v]); K = np.concatenate([K, kind + 1])
    print(k, len(V), "%.1f s" % (time.time() - t)); np.savez(f"people/cache/head{k}.npz", v0=V, f0=F, k0=K)
