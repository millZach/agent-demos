"""rd30_slim.py: ordinary shoulders and arms instead of a bodybuilder's (run after rd30_base.py and rd30_wsm.py; keeps the first shape as *_raw, can be run again)"""
import numpy as np
ss = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
for who in ("woman", "man"):
    w = who == "woman"; f = "/root/collie/lib/rd30_body_%s.npz" % who; z = dict(np.load(f)); bn = [str(b) for b in z["bones"]]; ix = {b: i for i, b in enumerate(bn)}
    for k in ("v", "head", "tail"): z.setdefault(k + "_raw", z[k].copy())
    v, h, t = [z[k + "_raw"].astype(float).copy() for k in ("v", "head", "tail")]; W = z["W"]; S = lambda *q: W[:, [i for i, b in enumerate(bn) if b.startswith(q)]].sum(1); J = lambda b: h[ix[b]].copy(); zp, zs = J("pelvis")[2], J("upperarm01.R")[2]; dl, dep, wid = (.017, .95, .97) if w else (.038, .90, .935)
    arm = S("upperarm", "lowerarm", "wrist", "meta", "finger")
    # thinner arms: round their own bone
    for q in "RL":
        A, E, Wr = J("upperarm01." + q), J("lowerarm01." + q), J("wrist." + q); m = S("upperarm01." + q, "upperarm02." + q)
        for a, b, wt, ks in ((A, E, m, ((-.35, 0, .3, 1.0, 1.3), (.90, .80, .86, .90, .92) if not w else (.94, .86, .90, .93, .95))), (E, Wr, S("lowerarm01." + q, "lowerarm02." + q), ((-.3, 0, .4, .8, 1.0), (.92, .90, .90, .95, 1.0)))):
            d = b - a; L = np.linalg.norm(d); d /= L; s = (v - a) @ d; c = a + s[:, None] * d; k = np.interp(s / L, *ks); k = 1 - (1 - k) * np.clip(wt, 0, 1); v = c + (v - c) * k[:, None]
    # chest a little flatter and narrower, arms moved in towards the neck
    def move(p):
        p = p.copy(); up = ss(p[:, 2], zp + .10, zp + .30) * (1 - ss(p[:, 2], zs + .06, zs + .10)); y0 = J("spine02")[1]; trunk = 1 - ss(np.abs(p[:, 0]), .15, .24); p[:, 1] = y0 + (p[:, 1] - y0) * (1 - (1 - dep) * up * trunk); x = np.abs(p[:, 0]); hi = ss(p[:, 2], zs - .22, zs - .06); far = ss(x, .16 if w else .18, .26); g = np.maximum(up * (1 - far), far); p[:, 0] -= np.sign(p[:, 0]) * np.maximum(dl * ss(x, .035, .15) * np.maximum(hi, far) , (1 - wid) * x * up * (1 - far)); return p
    v, h, t = move(v), move(h), move(t); z["v"], z["head"], z["tail"] = [a.astype(np.float32) for a in (v, h, t)]; np.savez(f, **z); print(who, "shoulder joint x", h[ix["upperarm01.R"]][0].round(3), "widest at the shoulders", 2 * np.abs(v[np.abs(v[:, 2] - zs + .03) < .03, 0]).max().round(3))
