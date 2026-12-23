"""bash folk/py legs.py who_kind ...    is the shin still inside its trouser leg? For each phase the share of the rings of cloth (knee to hem) that no longer go round the bone, right and left"""
import sys
import numpy as np, crew
from fbody import IX
for a in sys.argv[1:]:
    who, kind = a.split("-")[0].split("_"); D = np.load(f"/root/work/wideopen/folk/cache/{a}.npz")
    if "c_trousers_v" not in D.files:
        continue
    p = crew.person(who); s = 1.66 / p.H; V = D["c_trousers_v"].astype(float) / s; R = D["c_trousers_rest"].astype(float); R = R / (1 if R[:, 2].max() < p.H * .8 else 1); J = p.J; out = {"R": [], "L": []}
    for S in "RL":
        a_, b_ = J["shank" + S], J["foot" + S]; side = np.sign(a_[0]); lo = R[:, 2].min(); sel = (np.sign(R[:, 0]) == side) & (R[:, 2] < a_[2]); bins = np.floor((R[:, 2] - lo) / .02).astype(int)
        ax = lambda z: a_ + (b_ - a_) * np.clip((a_[2] - z) / (a_[2] - b_[2]), 0, 1)
        rings = []
        for q in np.unique(bins[sel]):
            i = np.where(sel & (bins == q))[0]
            if len(i) > 20:
                z = R[i, 2].mean(); c = ax(z); o = i[np.argsort(np.arctan2(R[i, 1] - c[1], R[i, 0] - c[0]))]; rings.append((o, c))
        for k in range(V.shape[0]):
            W = crew.bones(who, kind, k / V.shape[0])[IX["shank" + S]]; bad = 0
            I = np.linalg.inv(W)
            for o, c in rings:
                X = V[k][o] @ I[:3, :3].T + I[:3, 3]; t = (X[:, 2].mean() - a_[2]) / (b_[2] - a_[2])
                if not 0 < t < .97:
                    continue
                c2 = ax(X[:, 2].mean()); an = np.unwrap(np.r_[np.arctan2(X[:, 1] - c2[1], X[:, 0] - c2[0]), np.arctan2(X[0, 1] - c2[1], X[0, 0] - c2[0])]); bad += abs(an[-1] - an[0]) < 4
            out[S].append(round(100 * bad / max(1, len(rings))))
    print(f"{a:12s} R {out['R']}  L {out['L']}")
