"""People who stand, reach, lean or carry: pose on real ground, hands on real things, dressed with simulated cloth. Used by all folk_ scenes except the riders.
p = Person(spec, at=(x, y), az=compass the body faces)      spec: body={...Human arguments}, pose keys see stand(), dress keys see dress()"""
import numpy as np, math, bpy, time, os
import folk_human as H, folk_dress as DR, folk_wear as FW, folk_tack as TK, folk_lib as L, folk_mats as MT
from folk_human import unit, E, axang
from folk_tack import tree, near, cast

WAIST = -.070          # modern trousers sit on the hips, this much below the natural waist (m)
HAND = [n for n in ("hand", *(f"{f}_0{j}" for f in ("thumb", "index", "middle", "ring", "pinky") for j in (1, 2, 3)))]


def ground():
    import ground as G
    return G.height


class Person:
    def __init__(s, name, spec, at, az, scale=1.):
        s.name, s.spec, s.at = name, spec, np.array(at[:2], float); a = math.radians(az); f = np.array([math.sin(a), math.cos(a), 0]); s.M = np.stack([np.array([-f[1], f[0], 0]), -f, [0, 0, 1.]], 1); s.h = H.Human(**spec["body"]); s.s = s.h.k / .1; s.z0 = spec["floor"] if spec.get("floor") is not None else float(s.under()(*s.at)); s.P, s.st, s.say = [], {}, []
        nm = spec.get("shoes", "mindfront_shoes_biker_boots_male"); s.sho = DR.Wear(nm, s.h, .001, spec.get("shoefine", 1), (lambda v: v[:, 2] < spec.get("shaft", .125) * s.s), 0) if nm else None; s.sole = max(0., -s.sho.v[:, 2].min()) if nm else 0.
    def under(s):
        """height of what the person stands on at (x, y): the ground, or spec['support'] (roots, ledges)"""
        return s.spec.get("support") or ground()
    def w(s, p): return np.asarray(p, float) @ s.M.T + [*s.at, s.z0]
    def own(s, p): return (np.asarray(p, float) - [*s.at, s.z0]) @ s.M
    def gz(s, x, y):
        if s.spec.get("floor") is not None: return 0.
        p = np.array([x, y, 0]) @ s.M.T + [*s.at, 0]; return float(s.under()(p[0], p[1])) - s.z0

    def stand(s):
        """foot_l / foot_r = (x, y, toes out in degrees, heel lifted in degrees) of the ball of the foot; hip = (x, y) shift of the hips; bend = how far the knees give (m); lean, side, twist of the trunk; neck, head"""
        h, q_, k = s.h, s.spec, s.s; I = h.I; h.L = [np.eye(3)] * len(h.N); h.root = np.zeros(3); lean, side, tw = q_.get("lean", 2), q_.get("side", 0), q_.get("twist", 0); pl = q_.get("pelvis", lean * .35); h.set(pelvis=(pl, side * .35, tw * .25), spine_01=((lean - pl) * .3 + 1, side * .2, tw * .25), spine_02=((lean - pl) * .35, side * .2, tw * .25), spine_03=((lean - pl) * .35 - 1, side * .25, tw * .25)); A = {}; F = {}
        for q, sg in (("l", 1), ("r", -1)):
            x, y, yaw, heel = (*q_.get("foot_" + q, (sg * .115, 0, 9, 0)), 0, 0, 0)[:4]; x, y = x * k, y * k; i, j = I["foot_" + q], I["ball_" + q]; b = h.J[j] - h.J[i]; d = np.array([math.sin(math.radians(yaw)) * sg, -math.cos(math.radians(yaw)), 0]); r0 = unit(b * [1, 1, 0]); gb = s.gz(x, y); slope = (s.gz(x + d[0] * .08, y + d[1] * .08) - s.gz(x - d[0] * .16, y - d[1] * .16)) / .24
            f = unit(np.array([d[0], d[1], slope])); lx = unit(np.cross([0, 0, 1.], -f)); c = math.radians(heel); T1 = axang(np.cross(f, [0, 0, 1.]), -c); f = T1 @ f; up = np.cross(f, np.cross([0, 0, 1.], f)); up = unit(up); G = np.stack([f, np.cross(up, f), up], 1) @ np.stack([r0, np.cross([0, 0, 1.], r0), [0, 0, 1.]], 1).T; ball = np.array([x, y, gb + h.J[j][2] + s.sole + .001 + q_.get("fz_" + q, 0) * k]); A[q] = ball - G @ b; F[q] = G
        L12 = {q: np.linalg.norm(h.J[I["calf_" + q]] - h.J[I["thigh_" + q]]) + np.linalg.norm(h.J[I["foot_" + q]] - h.J[I["calf_" + q]]) for q in "lr"}; mid = (A["l"] + A["r"]) / 2; hx, hy = q_.get("hip", (0, 0)); hip = (h.P[I["thigh_l"]] + h.P[I["thigh_r"]]) / 2; h.root = np.array([mid[0] + hx * k, mid[1] + hy * k, 0]) - hip * [1, 1, 0]; h.fk(); z = 9
        for q in "lr": T = h.P[I["thigh_" + q]]; d2 = ((T - A[q])[:2] ** 2).sum(); z = min(z, A[q][2] + math.sqrt(max((.992 * L12[q]) ** 2 - d2, .01)) - T[2])
        rt = h.root.copy(); h.root = rt + [0, 0, z - q_.get("bend", .012) * k]; h.fk()
        if q_.get("seat") is not None: q_["hipz"] = q_["seat"] / k + .088
        if q_.get("hipz") is not None: h.root = rt + [0, 0, q_["hipz"] * k - (h.P[I["thigh_l"]][2] + h.P[I["thigh_r"]][2]) / 2 + h.root[2] - rt[2]]; h.fk()
        if q_.get("kneel"):                                            # hips sink until the knees rest on the ground
            lo_, hi_ = -.75 * k, 0.; r1 = h.root.copy()
            for _ in range(18):
                m_ = (lo_ + hi_) / 2; h.root = r1 + [0, 0, m_]; h.fk(); kz = []
                for q, sg in (("l", 1), ("r", -1)): h.limb("thigh_" + q, "calf_" + q, "foot_" + q, A[q], np.array(q_.get("knee_" + q, (sg * .22, -1., .1)), float), .9995); kz.append(h.P[I["calf_" + q]][2])
                if min(kz) > .060 * k: hi_ = m_
                else: lo_ = m_
            s.say.append("knees at %.3f" % min(kz))
        for q, sg in (("l", 1), ("r", -1)): h.limb("thigh_" + q, "calf_" + q, "foot_" + q, A[q], np.array(q_.get("knee_" + q, (sg * .22, -1., .1)), float), .9995); h.glob("foot_" + q, F[q]); c = q_.get("foot_" + q, (0, 0, 0, 0)); (h.set(**{"ball_" + q: (-min(c[3], 40) if len(c) > 3 else 0, 0, 0)}) if len(c) > 3 and c[3] else 0)
        n, hd = q_.get("neck", (0, 0, 0)), q_.get("head", (0, 0, 0)); h.set(neck_01=(-lean * .25 + n[0], n[1], n[2]), head=(-lean * .3 + hd[0], hd[1], hd[2]))
        for q, sg in (("l", 1), ("r", -1)): s.arm(q, sg)
        return s

    def arm(s, q, sg):
        h, k = s.h, s.s; I = h.I; a = s.spec.get("hand_" + q); sh = h.P[I["upperarm_" + q]]
        if a is None: a = dict(at=sh + np.array([sg * .07, -.05, -.50]) * k, fingers=(sg * .02, -.12, -1), palm=(-sg, .15, 0), curl=.32, pole=(sg * .35, 1, 0))
        elif not isinstance(a, dict): a = dict(at=a)
        else: a = dict(a)
        if "world" in a: a["at"] = s.own(a["world"])
        if "rel" in a: a["at"] = sh + np.array(a["rel"], float) * k
        if "clav" in a: h.set(**{"clavicle_" + q: a["clav"]})
        f = a.get("fingers"); at = np.array(a["at"], float)
        if f is None: f = unit(at - sh) * .8 + np.array([-sg * .3, 0, 0])
        h.limb("upperarm_" + q, "lowerarm_" + q, "hand_" + q, at, np.array(a.get("pole", (sg * .8, .6, -.6)), float)); h.hand(q, f, a.get("palm", (-sg * .6, .1, -.6)), .6); h.curl(q, a.get("curl", .35), a.get("thumb", .4)); s.say.append((q, "arm %.2f" % h.reach))

    def press(s, q, T, goal, spread=.0, tip=None, reach=.97, lift=.022):
        """lay the palm of hand q flat on a surface: T = tree of the surface in the world, goal = wished world point; takes the nearest place the arm can reach. Writes spec['hand_q']"""
        h, k = s.h, s.s; sg = 1 if q == "l" else -1; I = h.I; sh = s.w(h.P[I["upperarm_" + q]]); LA = (np.linalg.norm(h.J[I["lowerarm_" + q]] - h.J[I["upperarm_" + q]]) + np.linalg.norm(h.J[I["hand_" + q]] - h.J[I["lowerarm_" + q]])) * reach; g = unit(np.asarray(goal, float) - sh); best = None
        for a in np.radians(np.arange(-40, 41, 5)):
            for b in np.radians(np.arange(-60, 41, 5)):
                x = unit(np.cross(g, [0, 0, 1.])); d = unit(g * math.cos(a) * math.cos(b) + x * math.sin(a) + np.cross(x, g) * math.sin(b)); c, n = cast(T, sh, d, 1.4)
                if c is None: continue
                n = n if n @ d < 0 else -n; up = unit(np.array([0, 0, 1.]) - n * n[2] + (0 if tip is None else np.asarray(tip, float) * .8)); wr = c + n * lift - up * .085 * k; D = np.linalg.norm(wr - sh); e = max(0, D - LA) * 20 + (a * a + b * b)
                if best is None or e < best[0]: best = (e, wr, up, n, c, D)
        if best is None: s.say.append((q, "NOTHING to press")); return s
        e, wr, up, n, c, D = best
        if D - LA > .15: n = unit(-g * [1, 1, .3]); up = unit(np.array([0, 0, 1.]) - n * n[2]); wr = sh + g * LA * .97; c = wr      # surface out of reach: arm stretched towards it
        s.say.append((q, "press gap %.1f cm at height %.2f" % (max(0, D - LA) * 100, c[2] - s.z0))); s.spec["hand_" + q] = dict(world=wr, fingers=s.M.T @ (up - n * .12), palm=s.M.T @ -n, curl=(.10, .06, .08, .12), thumb=.05, pole=(sg * .8, .3, -.9)); s.arm(q, sg); return s


    def grip(s, q, point, axis, palm, curl=(.72, .74, .76, .78), pole=None):
        """hand q closes round a bar: point on the bar and its direction in the world, palm = where the palm looks (own frame)"""
        sg = 1 if q == "l" else -1; ax = unit(s.M.T @ np.asarray(axis, float)); p = unit(np.asarray(palm, float)); p = unit(p - ax * (p @ ax)); f = np.cross(ax, p) * sg; f = f if f @ np.array([-sg * .5, -.6, 0]) > 0 else -f; k = s.s; s.spec["hand_" + q] = dict(at=s.own(point) - f * .080 * k - p * .032 * k, fingers=f, palm=p, curl=curl, thumb=.6, pole=pole or (sg * .8, .6, -.6)); s.arm(q, sg); return s

    def cargo(s, w=.155, hh=.18):
        """big pockets on the outside of the thighs"""
        h, k = s.h, s.s; pa = h.sewn_t; v0, F0, new = pa.v, pa.F, h.trousers[0]; T = tree(v0, np.array([[f[0], f[i], f[i + 1]] for f in F0 for i in range(1, len(f) - 1)])); kz, tz = h.J[h.I["calf_l"]][2], h.J[h.I["thigh_l"]][2]; cy = (h.J[h.I["calf_l"]][1] + h.J[h.I["thigh_l"]][1]) / 2; top = kz + (tz - kz) * .56; P, FF, o = [], [], 0
        for sg in (1, -1):
            for flap in (0, 1):
                nx, nz = 13, 7 if flap else 13; L_ = .055 if flap else hh; G = np.zeros((nz, nx, 3))
                for i in range(nz):
                    for j in range(nx):
                        a, b = j / (nx - 1) * 2 - 1, i / (nz - 1); p, n = cast(T, (sg * .7, cy + a * (w / 2 + .003 * flap) * k, top + .004 * flap - b * L_ * k), (-sg, 0, 0)); e = min(1 - abs(a), 1 - b, 1 if flap else b); G[i, j] = p + n * ((.0075 if flap else .0055) * (e > .01) + .0004)
                P.append(G.reshape(-1, 3)); fl = np.cross(G[0, 1] - G[0, 0], G[1, 0] - G[0, 0])[0] * sg > 0; FF += [[x + o for x in (f if fl else f[::-1])] for i in range(nz - 1) for j in range(nx - 1) for f in [[i * nx + j, i * nx + j + 1, (i + 1) * nx + j + 1, (i + 1) * nx + j]]]; o += nx * nz
        s.P.append(("cargo", DR.ride_along(v0, F0, new, np.concatenate(P)), FF, "trousers", {}, None))

    # ------------------------------------------------------------------------------------------------ clothes
    def dress(s):
        h, o, k = s.h, s.spec, s.s; P, B = s.P, h.body(); hd = DR.head_box(h); hat = o.get("hat"); fr = hd[0][1] - .035 * k if hat else None; add = lambda n, v, F, m, at=None, uv=None: P.append((n, v, F, m, at or {}, uv)); bodyF = [h.b["F"][i] for i in h.b["body"]]
        fine = o.get("fine", 1); W_ = FW.shirt_trousers(h, [], {**dict(loose=.040, grow=.15, bend=.08, hem=.01, bag=.017, fine=fine, fine2=fine, grow2=.05, bend2=.12, pockets=2, waist=WAIST), **o.get("cut", {}), "rolled": o.get("rolled")}, s.name); (sv, sF), (pv, pF) = h.shirt, h.trousers; shoe = None
        if s.sho: shoe = h.skin(s.sho.v, s.sho.W); sx = s.sho.v[:, 0]; Ts = {q: tree(shoe, [f for f in s.sho.F if (sx[f[0]] > 0) == (q == "l")]) for q in "lr"}
        if s.sho and o.get("cut", {}).get("hem", .01) >= 0 and "skirt" not in o.get("cut", {}):                    # trouser legs stay outside the boots
            for q in "lr":
                a, b = h.P[h.I["calf_" + q]], h.P[h.I["foot_" + q]]; ax = unit(b - a); id_ = np.flatnonzero((np.linalg.norm(pv - b, axis=1) < .30 * k)); id_ = id_[(h.sewn_t.v[id_, 0] > 0) == (q == "l")]; t = (pv[id_] - b) @ ax; o_ = pv[id_] - b - t[:, None] * ax; r = np.linalg.norm(o_, axis=1); u = o_ / np.maximum(r, 1e-6)[:, None]; d = np.zeros(len(pv))
                for i, ti, ri, ui in zip(id_, t, r, u):
                    p, n = cast(Ts[q], b + ax * ti + ui * .35, -ui, .34)
                    if p is not None: d[i] = max(0, (p - b - ax * ti) @ ui + .008 - ri)
                e = np.array([(f[i], f[(i + 1) % len(f)]) for f in pF for i in range(len(f))]); e = np.r_[e, e[:, ::-1]]; cnt = np.maximum(np.bincount(e[:, 0], minlength=len(pv)), 1); d0 = d.copy()
                for it in range(8): d = np.maximum(d0, np.bincount(e[:, 0], d[e[:, 1]], len(pv)) / cnt)
                pv[id_] += u * d[id_][:, None]
        if o.get("cut", {}).get("tuck", 1) == 0:
            Tp = tree(pv, pF); q0 = h.sewn.v; i_ = np.flatnonzero((np.abs(q0[:, 0]) < .27 * k) & (q0[:, 2] < h.J[h.I["spine_02"]][2])); ax0, ax1 = h.P[h.I["pelvis"]], h.P[h.I["spine_02"]]; d_ = unit(ax1 - ax0); sv = sv.copy()
            for i in i_:
                c = ax0 + d_ * ((sv[i] - ax0) @ d_); u = sv[i] - c; r = np.linalg.norm(u); u = u / max(r, 1e-6); p, n = cast(Tp, c + u * .45, -u, .44)
                if p is not None: sv[i] = c + u * max(r, (p - c) @ u + .007)
            h.shirt = (sv, sF); W_[0] = (np.concatenate([sv, W_[0][0][len(sv):]]), W_[0][1])
        elif o.get("blouse", 1):                                               # shirt hangs a little over the belt, in uneven folds
            q0 = h.sewn.v; wz = h.J[h.I["spine_01"]][2] + (.015 + o.get("cut", {}).get("waist", WAIST)) * k; t = (q0[:, 2] - wz) / (.13 * k); m = (t > 0) & (t < 1) & (np.abs(q0[:, 0]) < .26 * k); ax0 = h.P[h.I["pelvis"]]; d_ = unit(h.P[h.I["spine_02"]] - ax0); c = ax0 + ((sv - ax0) @ d_)[:, None] * d_; u = unit(sv - c); th = np.arctan2(q0[:, 0], -q0[:, 1]); rr = np.random.default_rng(o.get("seed", 1)); ph = rr.uniform(0, 6.28, 4); wv = 1 + .45 * np.sin(5 * th + ph[0]) + .35 * np.sin(9 * th + ph[1]) + .25 * np.sin(14 * th + ph[2]); t = t.clip(0, 1); up_ = np.clip(t / .22, 0, 1); b_ = o.get("blouse", 1) * m; new = sv + u * (b_ * .017 * k * np.sin(np.pi * t ** .7) * wv.clip(.1, 2))[:, None] - d_ * (b_ * .042 * k * up_ * (1 - t) ** 1.3 * (.75 + .25 * wv.clip(0, 2)))[:, None]
            nv = W_[0][0].copy(); nv[:len(sv)] = new; ex = np.arange(len(sv), len(nv))
            if len(ex): nv[ex] = DR.ride_along(sv, sF, new, nv[ex])
            if hasattr(h, "buttons"): h.buttons = (DR.ride_along(sv, sF, new, h.buttons[0]), h.buttons[1])
            sv = new; h.shirt = (sv, sF); W_[0] = (nv, W_[0][1])
        ov = o.get("over"); va = {}
        if ov:                                                         # waistcoat or open jacket worn over the shirt: a mask on the same cloth, lifted a few millimetres
            q0, Ws = h.sewn.v, h.sewn.W; ar = Ws[:, [h.I[n + "_" + q] for n in ("upperarm", "lowerarm", "hand") for q in "lr"]].sum(1); nk = h.J[h.I["neck_01"]]; lowv = h.J[h.I["spine_02"]][2] + (.02 if ov == "vest" else -.30) * k; op = (.010 if ov == "vest" else .035) * k + np.maximum(q0[:, 2] - lowv, 0) * (.30 if ov == "vest" else .12); d = np.where(q0[:, 1] < h.J[h.I["spine_03"]][1], np.abs(q0[:, 0]) - op, .03); d = np.minimum(d, nk[2] - .012 * k - q0[:, 2] + 2 * np.maximum(q0[:, 1] - nk[1], 0)); d = np.minimum(d, (.45 - ar) * .10) if ov == "vest" else d; d = np.clip(d, -.03, .03); d = np.r_[d, np.full(len(W_[0][0]) - len(d), -.03)]; W_[0] = (W_[0][0] + H.normals(W_[0][0], W_[0][1]) * (np.clip(d / .008, 0, 1) * .0055 * k)[:, None], W_[0][1]); va = dict(over=d)          # distance from the edge in metres: the shader draws a clean line
        add("trousers", pv, pF, "trousers")
        if not o.get("bare"): add("shirt", *W_[0], "shirt", {**(dict(seam=h.seam) if len(getattr(h, "seam", [])) == len(W_[0][0]) else {}), **va}); add("button", *h.buttons, "shirt") if hasattr(h, "buttons") else 0
        if shoe is not None: add("shoes", shoe, s.sho.F, "shoe")
        vis = ["head", "neck_01", "spine_03"]; gl = o.get("gloves", "")
        for q in "lr":
            if q not in gl: vis += [n + "_" + q for n in HAND]
            if o.get("rolled") or q not in gl: vis += ["lowerarm_" + q]
            if o.get("tee"): vis += ["upperarm_" + q]
            if o.get("cut", {}).get("short") or "skirt" in o.get("cut", {}): vis += ["thigh_" + q, "calf_" + q, "foot_" + q] + ([] if s.sho else ["ball_" + q])
        if o.get("bare"): vis = [n for n in h.N if n != "Root"]; 
        u, F, uv = DR.body_part(h, vis); h.skin_u = u; z = h.v0[u, 2]; cut = h.J[h.I["lowerarm_l"]] + (h.J[h.I["hand_l"]] - h.J[h.I["lowerarm_l"]]) * ((o.get("rolled") or .9) - .12); cut = h.J[h.I["upperarm_l"]] + (h.J[h.I["lowerarm_l"]] - h.J[h.I["upperarm_l"]]) * .30 if o.get("tee") else cut; cu_ = o.get("cut", {}); legz = h.J[h.I["calf_l"]][2] + (cu_.get("short", cu_.get("skirt", 0)) + .06 + .10 * ("skirt" in cu_)) * k if cu_.get("short") or "skirt" in cu_ else -9; ok = (z < legz) & (z > (.075 * k if s.sho else -9)) & (np.abs(h.v0[u, 0]) < .3 * k) | (z > h.J[h.I["neck_01"]][2] - .085 * k) & (np.abs(h.v0[u, 0]) < .2 * k) | (np.abs(h.v0[u, 0]) > cut[0]); ok = ok | bool(o.get("bare")); j = [i for i, f in enumerate(F) if ok[f].all()]; st = np.r_[0, np.cumsum([len(f) for f in F])]; uv = np.concatenate([uv[st[i]:st[i + 1]] for i in j]); add("skin", B[u], [F[i] for i in j], "skin", dict(scalp=DR.soft(h, DR.scalp_mask(h, None, fr))[u] * o.get("scalp", 1), **(dict(zip(("flush", "stub"), DR.face_tone(h, u))) if o.get("shaved") else {})), uv); V, F, ir = DR.eyes(h, o.get("gaze", (0, 0))); add("eyes", V, F, "eyeball", dict(iris=ir))
        if gl:
            g = DR.Wear("toigo_gloves_short", h, .0012, 1, (lambda v: v[:, 0] > 0) if gl == "l" else (lambda v: v[:, 0] < 0) if gl == "r" else None, 1); add("gloves", h.skin(g.v, g.W), g.F, "glove")
        if o.get("belt", 1): s.belt(sv, sF, pv, pF, o.get("belt", 1))
        if o.get("braces"): s.braces()
        if o.get("cargo"): s.cargo()
        if hat: V, F, m, sd = DR.hang_on(getattr(DR, hat[0])(h, o.get("seed", 1), *hat[1:]), h, "head").get(); add("hat", V, F, m, dict(shade=sd))
        s.st = DR.face_strands(h, o.get("seed", 1), o.get("mous", 0), 1, o.get("hairs", 1.), 0, o.get("hair", .016), cut=hd[3] + .012 * k if hat else None, front=fr, beard=o.get("beard", 0)); s.S = (sv, sF, pv, pF); return s

    def belt(s, sv, sF, pv, pF, kind):
        h, k = s.h, s.s; i = h.I["pelvis"]; G, p0 = h.G[i], h.P[i]; wz = h.J[h.I["spine_01"]][2] + (.006 + s.spec.get("cut", {}).get("waist", WAIST)) * k; c = G @ (np.array([0, h.J[i][1], wz]) - h.J[i]) + p0; TT = tree(pv, pF), tree(sv, sF); th = np.arange(72) * 2 * np.pi / 72; R, N = [], []
        for t in th:
            d = G @ np.array([math.sin(t), -math.cos(t), 0]); r = 0
            for T_, zz in zip(TT[:1] if s.spec.get("blouse", 1) and s.spec.get("cut", {}).get("tuck", 1) else TT, ((-.016, 0, .016), (-.016, 0))):
                for dz in zz:
                    p, n = cast(T_, c + G @ np.array([0, 0, dz]), d, .32)
                    if p is not None: r = max(r, (p - c) @ d)
            R.append(r); N.append(d)
        R = np.array(R); R = np.where(R < .05, np.median(R), R)
        for _ in range(4): R = R * .5 + (np.roll(R, 1) + np.roll(R, -1)) * .25
        N = np.array(N); V, F = TK.ribbon(c + N * (R + .0010)[:, None], N, .034, .0026, True); s.P.append(("belt", V, F, "belt", {}, None)); b0 = c + N[0] * (R[0] + .009); q = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]]) * [.024, .020]; X, Z = G[:, 0], G[:, 2]; V = np.array([b0 + X * a + Z * b + N[0] * d for d in (-.003, .001) for a, b in q]); s.P.append(("buckle", V, [[3, 2, 1, 0], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]], "buckle", {}, None))

    def braces(s, w=.036):
        """suspenders crossed on the back, laid on the simulated shirt"""
        h, k = s.h, s.s; sw = h.sewn; v0, F0, new = sw.v, sw.F, h.shirt[0]; tri = np.array([[f[0], f[i], f[i + 1]] for f in F0 for i in range(1, len(f) - 1)]); T = tree(v0, tri); wz = h.J[h.I["spine_01"]][2] + (.02 + s.spec.get("cut", {}).get("waist", WAIST)) * k; top = h.J[h.I["upperarm_l"]][2] + .05 * k
        for sg in (1, -1):
            Q = []
            for t in np.linspace(0, 1, 16): p, n = cast(T, (sg * (.080 + .012 * t) * k, -.7, wz + (top - .03 * k - wz) * t), (0, 1, 0)); Q.append(p)
            for y in (-.04, 0., .04): p, n = cast(T, (sg * .096 * k, h.J[h.I["upperarm_l"]][1] + y * k, 3.), (0, 0, -1)); Q.append(p)
            for t in np.linspace(0, 1, 20): p, n = cast(T, (sg * (.090 - .155 * t) * k, .7, top - .05 * k + (wz - top + .05 * k) * t), (0, -1, 0)); Q.append(p)
            Q = np.array([q for q in Q if q is not None]); q = DR.ride_along(v0, F0, new, Q); q = TK.smooth(q, 70); Tn = tree(new, tri); N = np.zeros_like(q)
            for it in range(3): q[1:-1] = q[1:-1] * .4 + (q[:-2] + q[2:]) * .3
            for i in range(len(q)):
                c, n, d = near(Tn, q[i]); N[i] = n; g = (q[i] - c) @ n
                if g < .003: q[i] += n * (.003 - g)
            for it in range(3): N[1:-1] = unit(N[1:-1] + N[:-2] + N[2:])
            V, F = TK.ribbon(q, N, w, .0028); s.P.append(("braces", V, F, "braces", {}, None))

    def check(s):
        """how the soles stand: lowest point of each shoe against the ground"""
        B = [p for p in s.P if p[0] == "shoes"]; v = s.w(B[0][1] if B else s.h.body()[:13380]); g = v[:, 2] - (np.array([s.under()(*p) for p in v[:, :2]]) if s.spec.get("support") else ground()(v[:, 0], v[:, 1])) if s.spec.get("floor") is None else v[:, 2] - s.z0; x = s.own(v)[:, 0]; m = s.h.P[s.h.I["foot_l"]][0] / 2 + s.h.P[s.h.I["foot_r"]][0] / 2; s.say.append("soles l %.1f r %.1f mm" % (np.quantile(g[x > m], .004) * 1000, np.quantile(g[x <= m], .004) * 1000)); return s

    def put(s, col, mats):
        """everything as objects into the collection"""
        pre = s.name + "_"; bpy.context.scene.collection.children.link(col) if col.name not in bpy.context.scene.collection.children else 0; names = list(mats)
        for n, v, F, mm, at, uv in s.P:
            o = L.mesh(pre + n, s.w(v), F, [mats[mm]] if isinstance(mm, str) else [mats[i] for i in names], None if isinstance(mm, str) else [names.index(i) for i in mm], uv, at, col=col)
            if n in ("skin", "gloves", "shoes", "shirt", "trousers"): x = o.modifiers.new("s", "SUBSURF"); x.levels = 0; x.render_levels = 1
            if n in ("shirt", "trousers"): x = o.modifiers.new("t", "SOLIDIFY"); x.thickness = .0016; x.offset = 1
        for n, p in s.st.items(): L.curves(pre + "man_" + n, s.w(p.reshape(-1, 3)).reshape(p.shape), np.linspace(.00014, .00006, p.shape[1]), mats["hair"], col)
        return s
