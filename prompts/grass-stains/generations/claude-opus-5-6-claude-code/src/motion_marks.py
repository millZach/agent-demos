"""stamps_robot.npy, events.json, contacts.npz from the finished movement."""
import numpy as np, json
from motion_lib import *
def build(M, inf, out):
    I = S.INDEX; rows = []; ev = []; M4 = M[::SUB]; vel = np.gradient(M[:, :, :, 3], axis=0) * HZ
    pv = M[:, 0, :, 3]
    for k in inf["plants"]:                                                      # footprints
        s = k["s"]; on = max(k["on"], 0); f = int(np.ceil(on * 30)); R0, p0 = k["R0"], k["p0"]; c = p0 + R0 @ np.array([0, .07, -.075]); y = R0[:, 1]; i = min(int(on * HZ), NT - 2); sp = np.linalg.norm(vel[i, 0]); d = vel[i, 0, :2]; sp2 = np.linalg.norm(d); d = d / max(sp2, 1e-6) * min(sp2 / 6, 1)
        if f > 1439: continue
        for q in (.45, .8, 1.0): rows.append((min(f + int(3 * (q - .45)), 1439), c[0], c[1], np.arctan2(-y[0], y[1]), .135 + .012 * sp, .052 + .004 * sp, d[0], d[1], q * min(.7 + .05 * sp, 1)))
        if on > .05: hit = np.linalg.norm(vel[max(i - 3, 0), I["foot_" + s]]); ev.append(dict(t=round(on, 3), kind="footfall", part="foot_" + s, speed=round(float(np.linalg.norm(vel[i, 0]) * .35 + abs(vel[max(i - 2, 0), 0, 2]) * .65), 2), x=float(c[0]), y=float(c[1]), z=float(c[2])))
    # swinging feet and legs brushing the grass, and the body in the fall / lying / sitting
    body = [p for p in BIG if p.split("_")[0] not in ("neck",)]
    tp, tq, tn, td, tv = [], [], [], [], []
    for p in body:
        P, r, loc = cap_points(M4, p, 3); h = TR.height(P[..., 0], P[..., 1]); gap = P[..., 2] - h - r; fr = np.arange(len(M4)); t = fr / 30; V = np.gradient(P, axis=0) * 30; m0 = (t > 19.0) & (t < 41.2)
        for c in range(len(CAPS[p])):
            j = slice(3 * c, 3 * c + 3); a, b = P[:, 3 * c], P[:, 3 * c + 2]; g = gap[:, j].min(1); mid = (a + b) / 2; ax = b - a; ln = np.linalg.norm(ax[:, :2], axis=1); st = np.clip(1 - g / .17, 0, 1) * m0; vm = V[:, 3 * c + 1, :2]; sp = np.linalg.norm(vm, axis=1); last = None
            for f in np.where(st > .12)[0]:
                key = (mid[f, 0], mid[f, 1], st[f])
                if last is not None and abs(key[0] - last[0]) + abs(key[1] - last[1]) < .025 and st[f] < last[2] + .12: continue
                last = key; d = vm[f] / max(sp[f], 1e-6) * min(sp[f] / 4, 1); rows.append((f, mid[f, 0], mid[f, 1], np.arctan2(-ax[f, 0], ax[f, 1]) if ln[f] > .03 else 0., ln[f] / 2 + r[3 * c], r[3 * c] * 1.05, d[0], d[1], st[f]))
        # hard contacts with the soil
        P2, r2, loc2 = cap_points(M, p, 5); N = TR.normal(P2[..., 0], P2[..., 1]); gp = (P2[..., 2] - TR.height(P2[..., 0], P2[..., 1])) * N[..., 2] - r2; V2 = np.gradient(P2, axis=0) * HZ; tt = TT[:, None]; vn = np.sum(V2 * N, -1); vt = np.linalg.norm(V2 - vn[..., None] * N, axis=-1); hitm = (gp < .006) & (tt > 19.0) & (tt < 40.6) & ((vt > .25) | (vn < -.25))
        i, q = np.where(hitm); A = M[i, I[p]]; w = P2[i, q] - N[i, q] * r2[q][:, None]; lo = ap(tr(A[:, :, :3]), w - A[:, :, 3]); tp += [I[p]] * len(i); tq.append(lo); tn.append(ap(tr(A[:, :, :3]), N[i, q])); td.append(np.stack([TT[i], vt[i, q], -vn[i, q], np.clip(-gp[i, q], 0, .05)], -1)); tv.append(ap(tr(A[:, :, :3]), V2[i, q] - vn[i, q][:, None] * N[i, q]))
        # sound: a part arriving at the soil
        g1 = gp.min(1); e = np.where((g1[1:] < .004) & (g1[:-1] >= .004) & (TT[1:] > 19.0) & (TT[1:] < 41.2))[0]; last = -9
        if p.split("_")[0] in ("foot", "toes") : e = [x for x in e if TT[x] < 29]
        for x in e:
            if TT[x] - last < .12: continue
            c = int(gp[x + 1].argmin()); v = float(-vn[max(x - 2, 0):x + 2, c].min())
            if v < .25: continue
            last = TT[x]; ev.append(dict(t=round(float(TT[x]), 3), kind="hit" if TT[x] < 23 else "hand" if p.startswith("hand") else "settle", part=p, speed=round(v, 2), x=float(P2[x, c, 0]), y=float(P2[x, c, 1]), z=float(P2[x, c, 2])))
    h = lambda t, p: [float(v) for v in M[int(t * HZ), I[p], :, 3]]
    def add(t, kind, part, speed): x = h(t, part); ev.append(dict(t=t, kind=kind, part=part, speed=speed, x=x[0], y=x[1], z=x[2]))
    add(19.0, "trip", "foot_R", 7.0); add(28.35, "push_up", "chest", .5); add(29.4, "sit_up", "chest", .8); add(30.4, "seated", "pelvis", .3)
    for i in range(4): add(round(34.25 + i * .32, 2), "rub_knee", "index3_R", .3)
    for i in range(4): add(round(35.6 + i * .29, 2), "rub_fingers", "index3_R", .1)
    add(32.6, "touch_knee", "index3_R", .1); add(39.5, "again", "head", 0); add(40.1, "hand", "hand_L", .8); add(41.6, "brush_phone", "chest", 1.9)
    ev.sort(key=lambda e: e["t"]); json.dump(ev, open(f"{out}/events.json", "w"), indent=0)
    rows = np.array(sorted(rows), np.float32); np.save(f"{out}/stamps_robot.npy", rows)
    A = np.array(tp, np.int32); Q, N, X, TV = np.concatenate(tq), np.concatenate(tn), np.concatenate(td), np.concatenate(tv)
    np.savez_compressed(f"{out}/contacts.npz", part=A, parts=np.array(S.PARTS), point=Q.astype(np.float32), normal=N.astype(np.float32), slide=TV.astype(np.float32), t=X[:, 0].astype(np.float32), v_slide=X[:, 1].astype(np.float32), v_hit=X[:, 2].astype(np.float32), depth=X[:, 3].astype(np.float32), smear=np.array([.006, .042, -.030]), smear_part="shin_R")
    from collections import Counter
    n = Counter(S.PARTS[a] for a in A); kr = (A == I["shin_R"]) & (Q[:, 2] > -.09); kl = (A == I["shin_L"]) & (Q[:, 2] > -.09)
    print("stamps", len(rows), "events", len(ev), dict(Counter(e["kind"] for e in ev))); print("contact samples", dict(n)); print("knee scrape samples right", int(kr.sum()), "path m", round(float(X[kr, 1].sum() / HZ), 2), "left", int(kl.sum()), "path m", round(float(X[kl, 1].sum() / HZ), 2), "front of right knee", int((Q[kr, 1] > .015).sum()))
