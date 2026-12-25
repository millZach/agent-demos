"""Hold Still: where does the snow lie beside the fallen limb? read from the distance in a drawn picture:  python src/lead_snowz.py out/t1/002100"""
import sys, json, math, os; P = sys.argv[1]; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, finish, air
a, m = finish.read(P + ".exr"); I = json.load(open(P + ".json")); st, dep = I["mist"]; d = st + m * dep; h, w = d.shape; f = I["lens"] / 36 * w; c, R = np.array(I["cam"]), np.array(I["rot"])
Y, X = np.mgrid[0:h, 0:w]; q = np.stack([(X - w / 2 + .5) / f, -(Y - h / 2 + .5) / f, -np.ones_like(X, float)], -1); W = c + (q * d[..., None]) @ R.T; ok = (d < 40) & (a.mean(-1) > np.percentile(a.mean(-1), 40))
for t, x, y, z, an, half, k in json.load(open("/root/work/holdstill/share/limb_hits.json")):
    e = np.array([math.cos(an), math.sin(an)]); o = np.array([-e[1], e[0]]); D = W[..., :2] - [x, y]; s = D @ e; p = D @ o
    for side in (-1, 1):
        g = ok & (abs(s) < half) & (side * p > .4) & (side * p < 1.); print(t, "side", side, "written z %.2f" % z, "seen", int(g.sum()), np.round(np.percentile(W[g][:, 2], [5, 25, 50, 75, 95]), 2) if g.sum() > 5 else "")
