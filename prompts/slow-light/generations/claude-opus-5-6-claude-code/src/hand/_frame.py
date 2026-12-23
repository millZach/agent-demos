"""Which fingers stand in the picture at 23.5, 23.8 and 24.0 s, for many ways of laying a hand:  python hand/_frame.py R|L [n]
For every digit: how far (pixels, 1920 wide) it reaches into the picture from the nearest side, seen directly (d) and in the water (w); 0 = outside. Uses _lay.one for the lay itself, with a lean of the inner thumb towards the fingers."""
import json, math, os, sys, time
for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMBA_NUM_THREADS"): os.environ.setdefault(k, "1")
import numpy as np, importlib.util as U, pathlib
HERE = pathlib.Path(__file__).resolve().parent; q = U.spec_from_file_location("hand_rim", HERE / "rim.py"); RI = U.module_from_spec(q); sys.modules["hand_rim"] = RI; q.loader.exec_module(RI); HO, S, A = RI.HO, RI.S, RI.A
G = {}; TT = (23.5, 23.8, 24.0)
def start(side):
    sys.path[:0] = [str(RI.ROOT / "take"), str(RI.ROOT / "src")]; import path; G["cam"] = [np.array(path.matrix(t), float) for t in TT]; G["f"], G["t"], G["z"] = RI.flesh(side); G["s"] = HO.Stone(side, HO.which()[0]); G["side"] = side
def lay(c):
    side, touch, st = G["side"], G["t"], G["s"]; dx, dy, a, lean = c; sg = 1 if side == "R" else -1; e = RI._route()["right" if side == "R" else "left"]; START = dict(f1=(-10, 6, 6, 3), f2=(-10, 6, 6, 3), t1=(-14, 5, 4, lean), t2=(-14, 5, 4, 4)); W = np.eye(4); W[:3, 3] = RI.RIM; q = json.loads(json.dumps(RI.WISH[side])); q["hand"] = [e["inner"] + sg * dx, e["front"] - dy, -6.355]; q["point"] = [-sg * math.sin(math.radians(a)), math.cos(math.radians(a)), -.02]
    def arm(): I = {}; S.pose(I, **RI.values(RI.leaning(), sides=side, table_={side: q})); return I[side]
    for _ in range(2): w, pt, bk, how, left = HO.lay(touch, arm(), st, W); q["hand"] = [float(v) for v in w * .01 + RI.RIM]; q["point"], q["back"] = [float(v) for v in pt], [float(v) for v in bk]
    I = arm(); got = HO.close(touch, I, st, W, side, START); ang = got["angles"]; Rh, wr = HO.frame(I); put = lambda P: (((P - I["W0"]) @ Rh.T + wr) @ W[:3, :3].T + W[:3, 3] * 100) * .01; out = {}; low = 9; tips = {}; lie = {}
    for d in S.JOINTS:
        T = HO.turns(d, side, ang[d][:3], ang[d][3]); allP = []
        for k in range(3):
            P = touch.seg[d, k]
            for j in range(k, -1, -1): cc, R = T[j]; P = (P - cc) @ R.T + cc
            allP.append(put(P))
        tips[d] = allP[2].mean(0); lie[d] = float((st.at(allP[2] * 100) < .35).mean()); mid = float(np.sort(st.at(np.concatenate(allP[:2]) * 100))[:60].mean()); lie[d + "_mid"] = mid; P = np.concatenate(allP); low = min(low, P[:, 2].min()); r = []
        for cam in G["cam"]:
            for mir in (0, 1):
                Q = P.copy(); Q[:, 2] = np.where(mir, -13.0 - Q[:, 2], Q[:, 2]); q_ = (Q - cam[:3, 3]) @ cam[:3, :3]; z = -q_[:, 2]; ok = z > .02; px, py = 960 + 960 * q_[ok, 0] / z[ok], 540 - 960 * q_[ok, 1] / z[ok]; m = (py > -40) & (py < 1120); r.append(int((1920 - px[m]).max() if sg > 0 else px[m].max()) if m.any() else -999)
        out[d] = r
    wb = math.degrees(math.acos(np.clip(S.unit(wr - I["E"]) @ (Rh @ (S.Z_H * (A(1, 1, 1) if side == "R" else A(-1, 1, 1)))), -1, 1))); return c, out, dict(low=round(float(low), 3), wrist=round(wb), hard=round(float(np.abs(left).max()), 2), lie={d: round(v, 2) for d, v in lie.items()}, bend={d: [round(float(v)) for v in ang[d]] for d in ang}, palm=np.round(np.array(q["hand"]) + .08 * np.array(q["point"]), 3).tolist())
def one(c):
    try: return lay(c)
    except Exception as e: return c, None, repr(e)
def score(o, i):
    """Wanted: all tips and the middle of the long fingers on the stone; nothing of the hand in the picture at 24.0 (a finger is about 30 pixels thicker than these points); much of both long fingers in it at 23.5 and 23.8."""
    if o is None: return 99
    out = max(max(r[4], r[5]) for r in o.values()); L = i["lie"]; s = 3 * max(0, out + 45) / 40 + 5 * (max(0, .75 - L["f1"]) + max(0, .75 - L["f2"])) + 2 * (max(0, .5 - L["t1"]) + max(0, .5 - L["t2"])) + max(0, L["f1_mid"] - .2) + max(0, L["f2_mid"] - .2) + 6 * max(0, -6.489 - i["low"]) * 100 + .1 * max(0, i["wrist"] - 56)
    return s - .006 * min(max(o["f1"][0], 0), 350) - .006 * min(max(o["f2"][0], 0), 250) - .004 * min(max(o["f1"][2], 0), 250) - .004 * min(max(o["f2"][2], 0), 150)
if __name__ == "__main__":
    import multiprocessing as mp
    side, n = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 6; t = time.time(); R_ = side == "R"
    with mp.get_context("spawn").Pool(16, start, (side,)) as p:
        C = [(dx, dy, a, 3) for dx in (.10, .12, .14, .16, .18, .20) for dy in ((.23, .25, .27, .29, .31, .33, .35, .37)) for a in (-4, 2, 8, 14, 20, 26)]; got = sorted(p.imap_unordered(one, C, chunksize=4), key=lambda g: score(g[1], g[2])); best = [g[0] for g in got[:n]]
        more = sorted(p.imap_unordered(one, [(*c[:3], l) for c in best for l in (-30, -20, -10, 3, 12, 22, 32)], chunksize=2), key=lambda g: score(g[1], g[2]))
    print(side, len(C), "+", len(more), f"{time.time() - t:.0f} s   pixels into the picture, direct/water at 23.5  23.8  24.0"); seen = {}
    for c, o, i in more:
        k = c[:3]; seen[k] = seen.get(k, 0) + 1
        if seen[k] <= 2 and o: print(f"{score(o, i):6.2f}", c, {d: "/".join(map(str, r)) for d, r in o.items()}, i)
