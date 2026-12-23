"""How far the skin of the feet is pulled. Largest principal stretch of every small triangle of skin around foot and toes: 1 = as at rest, 1.25 = a quarter longer.   On the rented machine:
  python designb/stretch.py table                    bends one ankle and its toes by hand: which angles the skin bears
  python designb/stretch.py films [names] [jobs=8]   every baked giant (designb/moves), every moment, all four feet; prints the largest values and where they are
film=1: only the moments the film can show (0 to 25 s; a part is seen distance / 4 later)
soft=1: with the wider joints of footskin.py, soft=0: as the body file is.   part 7 sole, 10 foot and toes, 6 nail; the skin above the ankle counts up to .35 m higher."""
import json, math, os, pathlib, subprocess, sys, time
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(ROOT / "designb"), str(ROOT / "giant"), str(ROOT)]
a = dict(level="mid", jobs="1", step="1", soft="1", film="0"); a.update(x.split("=", 1) for x in sys.argv[1:] if "=" in x); arg = [x for x in sys.argv[1:] if "=" not in x]
import gait
from reacher import Reacher
R = Reacher(); b = R.rig.b; B_ = ROOT / "giant" / "cache" / f"body_{a['level']}.npz"; Z = dict(np.load(B_ if B_.exists() else ROOT / "designb" / "cache" / B_.name)); names = [str(n) for n in Z["bones"]]
if a["soft"] == "1": import footskin; Z["W"], Z["w"] = footskin.soft_feet(Z["V"], Z["W"], Z["w"], names, R)
class Foot:
    def __init__(s, q, up=.35):
        V, F, W, w, part = Z["V"].astype(float), Z["F"], Z["W"].astype(int), Z["w"].astype(float), Z["part"]; w = w / w.sum(1, keepdims=True); ank = np.array(b["lo" + q]["tail"]); own = (w * np.isin(W, [names.index(n + q) for n in ("lo", "foot", "toes")])).sum(1); near = (own > .5) & (V[:, 2] < ank[2] + up); T = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]]); T = T[near[T].all(1)]; keep = np.unique(T); m = np.full(len(V), -1); m[keep] = np.arange(len(keep)); s.T = m[T]; s.V = V[keep]; s.part = part[keep][s.T[:, 0]]
        e1, e2 = s.V[s.T[:, 1]] - s.V[s.T[:, 0]], s.V[s.T[:, 2]] - s.V[s.T[:, 0]]; n = np.cross(e1, e2); area = np.linalg.norm(n, axis=1) / 2; ok = area > 2e-6; s.T, s.part, e1, e2, n, s.area = s.T[ok], s.part[ok], e1[ok], e2[ok], n[ok], area[ok]; x = e1 / np.linalg.norm(e1, axis=1)[:, None]; y = np.cross(n / (2 * s.area[:, None]), x); A = np.stack([np.stack([(e1 * x).sum(1), (e2 * x).sum(1)], 1), np.stack([(e1 * y).sum(1), (e2 * y).sum(1)], 1)], 1); s.inv = np.linalg.inv(A)
        s.bones = sorted(set(W[keep][w[keep] > 1e-4].ravel().tolist())); D = np.zeros((len(keep), len(names))); np.add.at(D, (np.arange(len(keep))[:, None], W[keep]), w[keep]); D = D[:, s.bones]; s.P = (D[:, :, None] * np.c_[s.V, np.ones(len(keep))][:, None]).reshape(len(keep), -1); s.mid = s.V[s.T].mean(1); s.q = q
    def stretch(s, M):
        """M (T, bones, 3, 4) -> (T, triangles)."""
        B = M[:, s.bones].transpose(0, 1, 3, 2).reshape(len(M), -1, 3); A = np.einsum("nk,tkc->tnc", s.P, B, optimize=True); E = np.stack([A[:, s.T[:, 1]] - A[:, s.T[:, 0]], A[:, s.T[:, 2]] - A[:, s.T[:, 0]]], -1); E = np.einsum("tnci,nij->tncj", E, s.inv, optimize=True); C = np.einsum("tnci,tncj->tnij", E, E, optimize=True); tr, de = C[..., 0, 0] + C[..., 1, 1], C[..., 0, 0] * C[..., 1, 1] - C[..., 0, 1] ** 2; return np.sqrt(tr / 2 + np.sqrt(np.maximum(tr * tr / 4 - de, 0)))
def worst(v, area, share=.002):
    """The value that only `share` of the skin exceeds (area counts)."""
    o = np.argsort(-v); c = np.cumsum(area[o]); return float(v[o[np.searchsorted(c, share * c[-1])]])
if arg[0] == "table":
    for q in ("FL", "HL"):
        f = Foot(q); an, ba = np.array(b["lo" + q]["tail"]), np.array(b["foot" + q]["tail"]); print(f"{q}: {len(f.T)} triangles, bones {[names[i] for i in f.bones]}; rows: foot against shank (+ = folded back), columns: toes against foot (- = toes bent up); largest stretch / exceeded by 0.2 % of the skin / by 1 %")
        cols = (-40, -30, -20, -10, 0, 10, 20); print("        " + "".join(f"{c:>20}" for c in cols))
        for al in (-35, -25, -15, 0, 15, 25, 35, 45, 60, 75):
            r = []
            for be in cols:
                M = np.tile(np.eye(4)[:3], (len(names), 1, 1)); A = gait.about(gait.rot(gait.X, -al), an); B = A @ gait.about(gait.rot(gait.X, -be), ba); M[names.index("foot" + q)] = A[:3]; M[names.index("toes" + q)] = B[:3]; v = f.stretch(M[None])[0]; r.append(f"{v.max():6.2f} {worst(v, f.area):5.2f} {worst(v, f.area, .01):5.2f}  ")
                if be == 0 and al in (35, -25, 75): i = int(v.argmax()); where = f"   largest at {al}/0: {f.mid[i].round(2)} part {f.part[i]}"; r[-1] = r[-1]; print(where) if False else None
            print(f"{al:>6}  " + "".join(f"{x:>20}" for x in r))
elif int(a["jobs"]) > 1:
    n = arg[1:] or ["hero", "under", "left", "bank", "calf", "over1", "over2", "west"]; J = []
    for x in n:
        while len([j for j in J if j.poll() is None]) >= int(a["jobs"]): time.sleep(.1)
        J.append(subprocess.Popen([sys.executable, __file__, "films", x, f"level={a['level']}", f"step={a['step']}", f"soft={a['soft']}", f"film={a['film']}"]))
    sys.exit(max(j.wait() for j in J))
else:
    for n in arg[1:]:
        m = np.load(ROOT / "designb" / "moves" / f"{n}.npz"); st = int(a["step"]); M = m["M"][::st].astype(float) / float(m["size"]); te = m["te"][::st]; out = []
        if a["film"] == "1":
            sys.path[:0] = [str(ROOT / "take"), str(ROOT / "src")]; import path
            t = te + 10.0
            for _ in range(12): t = te + np.array([np.linalg.norm(p[:3] - path.eye(float(np.clip(q, -11.9, 25.9)))[0]) for p, q in zip(m["place"][::st], t)]) / 4
            k = (t >= -.5) & (t <= 25.5); M, te = M[k], te[k]; out.append(f"own times {te[0]:.1f} to {te[-1]:.1f}")
        for q in gait.FEET:
            f = Foot(q); top, w2, w10, at = [], [], [], []
            for i in range(0, len(M), 40): v = f.stretch(M[i:i + 40]); top.append(v.max(1)); at.append(v.argmax(1)); w2 += [worst(x, f.area) for x in v]; w10 += [worst(x, f.area, .01) for x in v]
            top, at, w2 = np.concatenate(top), np.concatenate(at), np.array(w2); i = int(top.argmax()); out.append(f"{q} {top[i]:.2f} at te {te[i]:.2f} (place {f.mid[at[i]].round(2)}, part {f.part[at[i]]}); beyond 0.2 % of the skin {w2.max():.2f} at {te[w2.argmax()]:.2f}, beyond 1 % {max(w10):.2f}; over 1.25 in {100 * np.mean(top > 1.25):.0f} % of the time")
        print(f"{n}:\n  " + "\n  ".join(out), flush=True)
