"""hd30_fit.py: measured points of both heads for the builder of the faces -> lib/hd30_fit.npz (frame of H, metres, face at rest). venv python"""
import numpy as np, sys; sys.path.insert(0, "/root/collie/work"); from scipy.spatial import cKDTree, ConvexHull
L = "/root/collie/lib/"; NECK = {"woman": (0., -.0416, -.1162), "man": (0., -.0318, -.0988)}; O = {}
for w in ("woman", "man"):
    B = np.load(L + "hd30_%s_base.npz" % w); P = np.load(L + "hd30_%s_parts.npz" % w); h = np.load(L + "hd30_%s_helm.npz" % w); hr = np.load(L + "hd30_%s_hair.npz" % w); V = B["skin_v"].astype(float); T = cKDTree(V); lt, lv = B["skin_lt"], B["skin_lv"]; st = np.concatenate([[0], np.cumsum(lt)[:-1]]); q = lv[st[:, None] + np.arange(4)]; Nn = np.zeros_like(V); fn = np.cross(V[q[:, 2]] - V[q[:, 0]], V[q[:, 3]] - V[q[:, 1]]); [np.add.at(Nn, q[:, i], fn) for i in range(4)]; Nn /= np.linalg.norm(Nn, axis=1)[:, None] + 1e-12
    def put(n, a): O[w + "_" + n] = np.asarray(a, np.float32) if np.asarray(a).dtype.kind == "f" else np.asarray(a)
    e = B["eyes_v"].astype(float)
    for s, n in ((1, "r"), (-1, "l")): i = e[:, 0] * s > 0; c = (e[i].min(0) + e[i].max(0)) / 2; put("eye_" + n, c); put("eye_radius", np.ptp(e[i][:, 2]) / 2)
    ez = O[w + "_eye_r"][2]; mid = V[(np.abs(V[:, 0]) < .012) & (V[:, 2] < ez) & (V[:, 2] > ez - .06)]; tip = mid[mid[:, 1].argmax()]; put("nose_tip", tip)
    zz = np.linspace(tip[2] - .012, ez + .030, 40); pr = []
    for z in zz: c = V[(np.abs(V[:, 0]) < .004) & (np.abs(V[:, 2] - z) < .003)]; pr.append([0, c[:, 1].max() if len(c) else np.nan, z])
    put("nose_ridge", [a for a in pr if a[1] == a[1]]); pd = P["pads_v"].astype(float)
    for s, n in ((1, "r"), (-1, "l")): p = pd[pd[:, 0] * s > 0]; d, i = T.query(p); j = np.argsort(d)[:40]; put("nose_side_" + n, V[i[j]].mean(0)); put("nose_side_normal_" + n, Nn[i[j]].mean(0) / np.linalg.norm(Nn[i[j]].mean(0)))
    # straps: inner side of each band, from the helmet to the clip under the ear and on under the chin
    sv = P["strap_v"].astype(float); n1 = (len(sv) // 9 // 2) - 80; n1 //= 2; o = 0
    for s in ("r", "l"):
        for name, n in (("front", n1), ("back", n1), ("jaw", 80)): b = sv[o:o + 9 * n].reshape(9, n, 3); put("strap_%s_%s" % (name, s), (b[0] + b[6]) / 2); o += 9 * n
    assert o == len(sv); lips = V[B["skin_lips"] > .5]; put("mouth_r", lips[lips[:, 0].argmax()]); put("mouth_l", lips[lips[:, 0].argmin()]); put("lips_centre", lips.mean(0)); jaw = V[(np.abs(V[:, 0]) < .012) & (V[:, 1] > .05) & (V[:, 2] < lips[:, 2].mean() - .022)]; ct = jaw[jaw[:, 1].argmax()]; put("chin_front", ct); u = jaw[(jaw[:, 1] > ct[1] - .05)]; put("chin_under", u[u[:, 2].argmin()])
    for s, n in ((1, "r"), (-1, "l")):
        ea = V[(B["skin_ears"] > .5) & (V[:, 0] * s > 0)]; put("ear_centre_" + n, (ea.min(0) + ea.max(0)) / 2); hu = ConvexHull(ea[:, 1:]).vertices; put("ear_outline_" + n, ea[hu])
        c = V[(V[:, 0] * s > 0) & (V[:, 2] < ez - .008) & (V[:, 2] > lips[:, 2].mean()) & (V[:, 1] > ea[:, 1].max() + .008)]; put("cheek_widest_" + n, c[np.abs(c[:, 0]).argmax()])
    # helmet: lower inner edge all round and the inner surface as points with normals (nothing of the head may be nearer to the outside than these)
    hv, hq = h["v"].astype(float), h["q"]; hn = np.zeros_like(hv); f2 = np.cross(hv[hq[:, 2]] - hv[hq[:, 0]], hv[hq[:, 3]] - hv[hq[:, 1]]); [np.add.at(hn, hq[:, i], f2) for i in range(4)]; hn /= np.linalg.norm(hn, axis=1)[:, None] + 1e-12; cen = np.array([0, (hv[:, 1].min() + hv[:, 1].max()) / 2, .06]); inn = ((hv - cen) * hn).sum(1) < 0; rim = []
    an = np.arctan2(hv[:, 1] - cen[1], hv[:, 0])
    for a in np.linspace(-np.pi, np.pi, 72, endpoint=False):
        m = np.abs((an - a + np.pi) % (2 * np.pi) - np.pi) < .05; z0 = hv[m, 2].min(); m &= hv[:, 2] < z0 + .010; r = np.hypot(hv[m, 0], hv[m, 1] - cen[1]); i = np.argsort(r)[:6]; rim.append(hv[m][i].mean(0))
    put("helmet_rim", rim); si = np.flatnonzero(inn)[::max(1, inn.sum() // 6000)]; put("helmet_inside", hv[si]); put("helmet_inside_normal", hn[si])
    # hair line: lowest hair roots all round; and the skull under the hair, which the new skin should follow
    ro = hr["scalp_p"][:, 0].astype(float); a = np.arctan2(ro[:, 1] - cen[1], ro[:, 0]); hl = []
    for b in np.linspace(-np.pi, np.pi, 96, endpoint=False):
        m = np.abs((a - b + np.pi) % (2 * np.pi) - np.pi) < .05
        if m.sum() > 8: k = np.argsort(ro[m][:, 2])[:max(4, m.sum() // 60)]; hl.append(ro[m][k].mean(0))
    put("hair_line", hl); put("hair_roots", ro[::max(1, len(ro) // 5000)])
    N = np.array(NECK[w]); put("neck_base", N); loops, hs = [], [-.02, 0, .02, .035, .05]
    for z in hs:
        m = np.abs(V[:, 2] - N[2] - z) < .004; c = V[m]; c0 = np.array([0, (c[:, 1].min() + c[:, 1].max()) / 2]); b = np.arctan2(c[:, 1] - c0[1], c[:, 0]); lo = []
        for t in np.linspace(-np.pi, np.pi, 48, endpoint=False): d = np.abs((b - t + np.pi) % (2 * np.pi) - np.pi); i = np.argsort(d)[:5]; lo.append([*c[i, :2].mean(0), N[2] + z])
        loops.append(lo)
    put("neck_loops", loops); put("neck_loop_heights", hs); put("head_v", V); put("head_quads", q.astype(np.int32)); put("lens_v", P["lens_v"]); put("frame_v", P["frame_v"]); put("pads_v", P["pads_v"])
    # is the head inside the helmet, how much room
    hi = V[(V[:, 2] > np.interp(V[:, 1], h["rim_y"], h["rim_z"])) & (B["skin_ears"] < .2)]; d = cKDTree(hv).query(hi)[0]; print(w, "room between skin and helmet: smallest %.1f mm, middle %.1f mm" % (d.min() * 1000, np.median(d) * 1000))
np.savez(L + "hd30_fit.npz", **O)
for k, a in O.items():
    if k.startswith("woman_"): m = O["man_" + k[6:]]; print("%-22s %-14s woman %-30s man %s" % (k[6:], a.shape, (a * 1000).round(1).tolist() if a.size <= 3 else "", (m * 1000).round(1).tolist() if m.size <= 3 else ""))
