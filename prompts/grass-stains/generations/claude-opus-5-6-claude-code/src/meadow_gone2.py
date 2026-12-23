"""Lists the seeds that vanish in the picture above 5 cm. python src/meadow_gone2.py <cache>"""
import numpy as np, sys
sys.path.insert(0, "src"); import terrain
from meadow_steps import look, C
for f in range(560, 1438):
    z, d, k = look(f); y = np.load(f"{C}/burst/{f+1:04d}.npz")["id"]; g = k & ~np.isin(z["id"], y); p = z["p"][g].astype(float)
    if not g.any(): continue
    h = p[:, 2] - terrain.height(p[:, 0], p[:, 1])
    for a in np.nonzero(h > .05)[0][:3]:
        i = z["id"][g][a]; q = np.load(f"{C}/burst/{f-1:04d}.npz"); j = np.nonzero(q["id"] == i)[0]; print(f, i, p[a].round(2), h[a].round(3), z["fly"][g][a], "before", q["p"][j].round(2))
