"""Which drops light up on which beat: only those the camera really sees (counted in pixels, see VIS in shot_filmd.py), big ones first and spread over the whole picture. Writes order_v1.npz"""
import numpy as np, math, clock as CK
SHOW = [0, 1, 2, 4, 8, 16, 32, 64, 110, 150, 180, 220, 270, 360, 99999]; FIXED = {1: [1], 2: [4, 3]}
def choose(rest, r1, C0, cam_at, count, path):
    """count: beat -> visible pixels of every drop at 1920x1080"""
    N = len(rest); q = np.random.default_rng(5); alive = r1 > 0; done = np.zeros(N, bool); order = [0]; done[0] = True; d0 = np.linalg.norm(rest - C0, axis=1)
    for k in range(1, 15):
        n = 2 ** (k - 1); v = cam_at(CK.BEATS[k] + .15); e = v[:3]; d = v[3:6] - e; d = d / np.linalg.norm(d); r = np.cross(d, [0, 0, 1.]); r /= np.linalg.norm(r); u = np.cross(r, d); z = np.maximum((rest - e) @ d, 1e-3); p = np.stack([(rest - e) @ r, -(rest - e) @ u], 1) * math.exp(v[6]) / 36 * 960 / z[:, None]
        c = count[k]; size = np.sqrt(c / 4 / math.pi); edge = 40 if k < 6 else 4; m = (c >= (30 if k < 6 else 8 if k < 9 else 2)) & alive & ~done & (np.abs(p[:, 0]) < 480 - edge) & (np.abs(p[:, 1]) < 270 - edge); i = np.nonzero(m)[0]; quota = min(n, SHOW[k], len(i)); pick = list(FIXED.get(k, [])); val = (np.minimum(size[i], 26) if k < 8 else size[i] ** .35) * q.uniform(.6 if k < 8 else .1, 1.4, len(i)) * (np.where(d0[i] < .13, 1., .25) if k < 6 else 1.)      # the first ones stand where the lens is sharp
        if not pick and k < 9:      # one after the other, away from what already shines
            D = math.sqrt(960 * 420 * .5 / (2 * n)); lit = np.nonzero(done)[0]; near = np.min(np.linalg.norm(p[i][:, None] - p[lit][None], axis=2), axis=1)
            for _ in range(quota): j = int(np.argmax(val * np.minimum(near / D, 1) ** 1.5)); pick.append(i[j]); near = np.minimum(near, np.linalg.norm(p[i] - p[i[j]], axis=1)); val[j] = -1
        elif not pick: pick = list(i[np.argsort(-val)][:quota]) if k < 14 else list(i)
        pick = pick[:n]
        if len(pick) < n:
            keep = np.r_[pick, i if k < 14 else []].astype(int); o = np.setdiff1d(np.nonzero(~done & (alive | (k == 14)))[0], keep); o = o if len(o) >= n - len(pick) else np.setdiff1d(np.nonzero(~done)[0], pick); pick += list(q.permutation(o)[:n - len(pick)])
        assert len(pick) == n; pick = np.array(pick); pick = pick if k in FIXED else pick[np.argsort(d0[pick])]; done[pick] = True; order += list(pick)
        print(f"beat {k+1:2d} {CK.BEATS[k]:5.2f}s new {n:5d} seen {int((c[pick] > 1).sum()):4d} of {len(i):4d}, light in the picture {c[pick].sum()/20736:.2f} %", [(int(j), int(p[j, 0] + 480), int(p[j, 1] + 270), round(float(size[j]), 1)) for j in pick[:8]] if k < 6 else "", flush=True)
    assert len(set(order)) == N; np.savez(path, order=np.array(order), first=np.array([0, 1, 3, 2, 4, 5, 3, 0, 1, 4, 0, 5, 3, 1, 4, 2])); return np.array(order)
def swell(rest, r0, r1, order):
    """the later and smaller ones swell up to one and a half times when they wake, as dew does, but never into a neighbour"""
    from scipy.spatial import cKDTree
    WT = np.zeros(len(r1)); WT[order] = CK.wake_times(); f = np.interp(WT, CK.BEATS, [0, 0, 0, 0, 0, 0, 0, .15, .30, .40, .50, .55, .55, .60, .60]) * (r1 > 0); i = np.nonzero(r1 > 0)[0]
    for a_, b_ in i[cKDTree(rest[i]).query_pairs(.034, output_type="ndarray")]:
        g_ = np.linalg.norm(rest[a_] - rest[b_]) / (r0[a_] + r0[b_]) - 1.06
        if g_ < max(f[a_], f[b_]): f[a_] = min(f[a_], max(g_, 0.)); f[b_] = min(f[b_], max(g_, 0.))
    return f
if __name__ == "__main__":
    import sketch2 as S; C = np.load("count_v1.npz")["count"]; o = choose(S.rest, S.r1, S.C0, S.cam_at, C, "order_v1.npz"); z = dict(np.load("order_v1.npz")); z["swell"] = swell(S.rest, S.r0, S.r1, o); np.savez("order_v1.npz", **z)
