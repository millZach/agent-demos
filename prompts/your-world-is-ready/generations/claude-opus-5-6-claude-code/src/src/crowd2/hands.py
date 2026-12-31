"""Hands of the crowd: the sculpted hand of the woman (src/woman/handkit) in four builds, coarse, closed round things until every finger touches.
  hand_mesh(p, side, kind, glove) -> pieces in the rest pose of the body, bound to the hand bone.   Works in Blender and plain Python (numpy only).
  HOLD[kind] = (middle, direction) of the thing in the hand, in the axes of the wrist: along the fingers, towards the thumb, out of the back of the hand; metres for a 1.75 m person (hold(p, kind) gives them for p)
  build once:  ./W -p -m 2 -t 3 src/crowd2/hands.py build        (cache/crowd2/hand/*.npz)"""
import math, os, sys
sys.path.insert(0, "/root/worlds/src/woman/handkit"); sys.path.insert(0, "/root/worlds/src")
import numpy as np
import skel
from people import body
from people.mocap import J, JN
DIR = "/root/worlds/cache/crowd2/hand"; ARM = body.ARM
LONG = 187.0                                                                     # wrist to tip of the middle finger, mm at size 1
FR = {1: 9.8, 2: 8.2, 3: 8.4, 4: 7.8, 5: 6.8}                                       # half thickness of the fingers, mm at size 1


def cyl(c, a, R):
    c, a = np.array(c, float), np.array(a, float) / np.linalg.norm(a)
    def f(P): q = P - c; return np.linalg.norm(q - (q @ a)[:, None] * a, axis=1) - R
    return f


def box(c, half, r=3.):
    c, h = np.array(c, float), np.array(half, float) - r
    def f(P): q = np.abs(P - c) - h; return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - r
    return f


# kind: solid in the axes of this hand (mm: x away from the thumb, y to the tips, z back), start pose of the thumb, how far a finger may close, HOLD in the axes of the wrist
def th(flex, spread, twist, pp=12, dp=14): return {"mc1": (flex, spread, twist), "pp1": (pp, 0, 0), "dp1": (dp, 0, 0)}


KIND = dict(
    relaxed=dict(pose={**th(4, -4, 0, 14, 16), "pp2": (20, 4, 0), "mp2": (28, 0, 0), "dp2": (12, 0, 0), "pp3": (26, 0, 0), "mp3": (33, 0, 0), "dp3": (15, 0, 0), "pp4": (31, -3, 0), "mp4": (36, 0, 0), "dp4": (17, 0, 0), "pp5": (34, -9, 0), "mp5": (36, 0, 0), "dp5": (18, 0, 0)}),
    flat=dict(pose={**th(0, 6, 0, 6, 6), "pp2": (8, 3, 0), "mp2": (10, 0, 0), "dp2": (5, 0, 0), "pp3": (8, 0, 0), "mp3": (11, 0, 0), "dp3": (5, 0, 0), "pp4": (10, -2, 0), "mp4": (12, 0, 0), "dp4": (6, 0, 0), "pp5": (12, -7, 0), "mp5": (12, 0, 0), "dp5": (6, 0, 0)}),
    phone=dict(solid=box((-12, 80, -28), (74, 36, 4.2)), limit=(62, 78, 45), thumb=th(8, -8, -18, 18, 14), hold=((.080, .012, -.028), (0, 1, 0))),
    photo=dict(solid=box((-20, 92, -26), (74, 36, 4.2)), limit=(46, 60, 38), thumb=th(6, -6, -14, 12, 10), hold=((.092, .020, -.026), (0, 1, 0))),
    pole=dict(solid=cyl((0, 82, -27), (1, .10, 0), 9.5), limit=(82, 96, 55), thumb=th(14, -14, -26, 26, 30), hold=((.082, .0, -.027), (-.10, 1, 0))),
    strap=dict(solid=cyl((0, 86, -24), (1, .05, 0), 7.), limit=(82, 98, 58), thumb=th(12, -12, -24, 26, 34), hold=((.086, .0, -.024), (-.05, 1, 0))),
    cup=dict(solid=cyl((0, 78, -56), (1, 0, 0), 38.), limit=(55, 58, 34), thumb=th(4, 6, -20, 10, 8), hold=((.078, .0, -.056), (0, 1, 0))),
    child=dict(solid=cyl((4, 84, -30), (.94, .3, 0), 15.), limit=(70, 74, 40), thumb=th(10, -8, -22, 20, 22), hold=((.084, -.004, -.030), (-.3, .94, 0))),
    bite=dict(solid=cyl((-14, 108, -34), (1, 0, .2), 13.), limit=(66, 66, 34), thumb=th(12, -14, -24, 18, 14), hold=((.108, .014, -.034), (0, 1, .2))),
    typing=dict(pose={**th(8, 0, -10, 18, 16), "pp2": (22, 3, 0), "mp2": (44, 0, 0), "dp2": (18, 0, 0), "pp3": (26, 0, 0), "mp3": (48, 0, 0), "dp3": (20, 0, 0), "pp4": (30, -2, 0), "mp4": (52, 0, 0), "dp4": (22, 0, 0), "pp5": (32, -7, 0), "mp5": (50, 0, 0), "dp5": (22, 0, 0)}),
)
KIND["fist"] = dict(solid=cyl((0, 84, -20), (1, .05, 0), 4.), limit=(84, 100, 60), thumb=th(14, -14, -26, 30, 36), hold=((.084, 0, -.020), (0, 1, 0)))
SAME = dict(relax="relaxed", grip="pole", hold="relaxed", glove="relaxed", pocket="relaxed", point="relaxed", bag="strap", none="relaxed")
HOLD = {k: tuple(np.array(a, float) for a in v["hold"]) for k, v in KIND.items() if "hold" in v}


def kin(p):
    """which of the four builds, and its scale to this body"""
    k = "K" if p["H"] < 1.5 else "WR" if p["sex"] > .5 else "S" if p.get("age", 30) > 58 or p.get("w", 0) > .75 else "R"; return k


def scale(p): return .108 * p["H"] / (LONG * 1e-3) * (1 - .035 * p["sex"]) * (1.04 if p["H"] < 1.5 else 1.0)
def hold(p, kind): k = SAME.get(kind, kind); s = .108 * p["H"] / .189 * (1 - .035 * p["sex"]); return (HOLD[k][0] * s, HOLD[k][1] / np.linalg.norm(HOLD[k][1])) if k in HOLD else None


def close(kind):
    """fingers close joint by joint until they touch the solid (all at size 1, mm)"""
    K = KIND[kind]
    if "pose" in K: return K["pose"], {}
    H = skel.Hand(1.0, 1.0); D = K["solid"]; pose = dict(skel.REST); pose.update(K["thumb"]); gap = {}
    def reach(i, names, only=None):
        F = H.fingers(pose); P, R = [], []
        for n in names:
            L = H.length[n] * 1e3 - (5 if n[0] == "d" else 0)
            for u in np.linspace(.12, 1, 7): P.append((F[n] @ [0, u * L * 1e-3, 0, 1])[:3] * 1e3 + F[n][:3, 2] * -1.0); R.append(FR[i] * (1.0 if n[0] == "p" else .92 if n[0] == "m" else .84))
        return (D(np.array(P)) - np.array(R)).min()
    for i in (2, 3, 4, 5):
        sp = {2: 3, 3: 0, 4: -2, 5: -6}[i]; pose[f"pp{i}"], pose[f"mp{i}"], pose[f"dp{i}"] = (-16 if i == 5 else 0, sp, 0), (6, 0, 0), (3, 0, 0)
        for j, (n, rest) in enumerate(((f"pp{i}", ("pp",)), (f"mp{i}", ("mp",)), (f"dp{i}", ("dp",)))):
            a = pose[n][0]; follow = [f"{q}{i}" for q in ("pp", "mp", "dp")][j:]
            while a < K["limit"][j]:
                pose[n] = (a + 1.5, pose[n][1], 0)
                if reach(i, follow[:1] if j < 2 and not (i == 5 and kind in ("phone", "photo")) else follow) < .4: pose[n] = (a, pose[n][1], 0); break
                a += 1.5
        gap[i] = round(float(reach(i, [f"{q}{i}" for q in ("pp", "mp", "dp")])), 1)
    # thumb: of all turns, spreads and bends the one that lays its pad on the thing, clear of the palm and of the fingers
    f0, s0, t0 = K["thumb"]["mc1"]; best = None; FF = H.fingers(pose); seg = [(FF[f"{q}{i}"][:3, 3] * 1e3, (FF[f"{q}{i}"] @ [0, H.length[f"{q}{i}"], 0, 1])[:3] * 1e3, FR[i] * w) for i in (2, 3, 4) for q, w in (("pp", 1), ("mp", .92), ("dp", .84))]; base = H.mount["mc1"]; J_ = lambda r: np.block([[r, np.zeros((3, 1))], [np.zeros((1, 3)), np.ones((1, 1))]]); u = np.linspace(.15, 1, 6)
    Sa, Sb, Sr = (np.array([q[k] for q in seg]) for k in range(3)); sd = Sb - Sa; ll = (sd * sd).sum(1)
    for t in range(-70, 31, 10):
        for sp in range(-40, 31, 7):
            for f in range(-10, 47, 7):
                m = base @ J_(skel.joint(f, sp, t))
                for g in (2, 14, 28, 42):
                    pp = m @ H.mount["pp1"] @ J_(skel.joint(g, 0, 0)); dp = pp @ H.mount["dp1"] @ J_(skel.joint(g * .9, 0, 0)); A = np.array([(q @ [0, x * (H.length[n] - (.005 if n == "dp1" else 0)), 0, 1])[:3] * 1e3 for q, n in ((m, "mc1"), (pp, "pp1"), (dp, "dp1")) for x in u]); r = np.repeat([10.5, 9.6, 8.6], 6); d = D(A) - r; w = A[:, None] - Sa; k = np.clip((w * sd).sum(-1) / ll, 0, 1); near = (np.linalg.norm(w - k[..., None] * sd, axis=-1) - Sr - r[:, None])[4:].min(); pad = A[-3]; e = .6; gr = np.array([D((pad + e * q)[None])[0] - D((pad - e * q)[None])[0] for q in np.eye(3)]); gr /= max(np.linalg.norm(gr), 1e-6)
                        # touching, not inside, pad towards the thing, not inside the other fingers, near the easy pose
                    e = abs(d[12:].min() - .3) + 5 * max(0, -d.min() - .3) + 5 * max(0, -near - .5) + 5 * (1 - gr @ dp[:3, 2]) + .03 * abs(f - f0) + .035 * abs(sp - s0) + .025 * abs(t - t0) + .03 * abs(g - 16)
                    if best is None or e < best[0]: best = (e, dict(mc1=(f, sp, t), pp1=(g, 0, 0), dp1=(round(g * .9), 0, 0)), round(float(d[12:].min()), 1), round(float(d.min()), 1), round(float(near), 1))
    pose.update(best[1]); gap["thumb"] = best[2:]; return pose, gap


def grip(kind):
    """the closed pose, worked out once (json)"""
    import json
    if ("g", kind) not in _c:
        f = f"{DIR}/grip_{kind}.json"
        if not os.path.exists(f): _c["g", kind] = close(kind); os.makedirs(DIR, exist_ok=True); json.dump([{k: [float(x) for x in v] for k, v in _c["g", kind][0].items()}, {str(k): v for k, v in _c["g", kind][1].items()}], open(f, "w"))
        else: _c["g", kind] = json.load(open(f))
    return _c["g", kind]


_c = {}


def shape(build, kind):
    """points of a right hand in its own axes (metres at its own size), closed as asked"""
    if (build, kind) in _c: return _c[build, kind]
    f = f"{DIR}/{build}.npz"
    if ("raw", build) not in _c: d = np.load(f); _c["raw", build] = {k: d[k] for k in d.files}
    d = _c["raw", build]; pose, gap = grip(kind); H = skel.Hand(float(d["size"]), 1.0); rest = H.rest(); F = H.fingers(pose); F["fore2"] = rest["fore2"]; F["fore"] = rest["fore"]; F["upper"] = rest["upper"]; M = np.stack([F[b] @ np.linalg.inv(rest[b]) for b in skel.BONES]); v = np.c_[d["v"], np.ones(len(d["v"]))].astype(float); o = np.zeros((len(v), 3))
    for q in range(d["wi"].shape[1]): o += d["wv"][:, q, None] * np.einsum("nij,nj->ni", M[d["wi"][:, q]][:, :3], v)
    _c[build, kind] = o, d, gap; return _c[build, kind]


def hand_mesh(p, side, kind="relaxed", glove=None):
    """side -1 left, +1 right. glove: None, or a colour (dark = leather, else knitted), or (colour, "knit" | "leather")"""
    from crowd2 import heads
    b = kin(p); k = SAME.get(kind, kind); k = k if k in KIND else "relaxed"; X, d, gap = shape(b, k); s = scale(p) / float(d["size"]); S = body.skeleton(p); w = S[J["RightHand"]]; dr, fw, bk = np.array([math.cos(ARM), 0, -math.sin(ARM)]), np.array([0, 1., 0]), np.array([math.sin(ARM), 0, math.cos(ARM)]); V = X * s; Q = d["f"]; mat, tint = "hands_skin", "skin"; back = d["back"]
    if glove:
        kindg = glove[1] if isinstance(glove, tuple) and isinstance(glove[1], str) else None; c = np.array(glove[0] if kindg else glove if np.size(glove) == 3 else (.03, .03, .035), float); mat = "hands_" + (kindg or ("leather" if c.mean() < .05 else "knit")); tint = None; N = body.normals(V, Q); V = V + N * (.0011 if mat.endswith("leather") else .0019); col = np.tile(c, (len(V), 1))
    else:
        m = heads.measures(p["head"]) if p.get("head") in heads.WHO else dict(melanin=.2, blood=1.); mel = p.get("melanin", m["melanin"]); own = heads.tone(mel, m["blood"]); col = np.tile(own, (len(V), 1)); palm = (1 - back)[:, None]; light = heads.tone(min(mel, .34)) * (.55 + .45 * (1 - mel)); col = col * (1 - palm * .75) + (light if mel > .3 else own * [1.04, .97, .97]) * palm * .75; r = d["red"][:, None]; col = col * (1 + r * (1 - .5 * mel) * np.array([.05, -.17, -.14])); n = d["nail"][:, None]; col = col * (1 - .5 * n) + .5 * n * (own * .55 + np.array([.26, .15, .12]) * (1.1 - .6 * mel))
    V = -V[:, :1] * fw + V[:, 1:2] * dr + V[:, 2:] * bk + w; W = np.zeros((len(V), len(JN))); t = np.clip((X[:, 1] * s + .034) / .034, 0, 1); n = "Left" if side < 0 else "Right"; W[:, J[n + "Hand"]], W[:, J[n + "ForeArm"]] = t, 1 - t
    if side < 0: V = V * [-1, 1, 1]; Q = Q[:, ::-1]
    return [dict(V=V, Q=Q, mat=mat, col=np.c_[np.clip(col, .002, 1), .15 * np.ones(len(V))], W=W, tint=tint, gap=gap)]


def build(which=("R", "WR", "S", "K"), h=3.2):
    from woman import env
    import sculpt
    os.makedirs(DIR + "/raw", exist_ok=True); sculpt.OUT = DIR + "/raw"
    for b in which:
        s = sculpt.WHO[b]["size"]; sculpt.make(b, h * s); d = dict(np.load(f"{DIR}/raw/{b}.npz")); V, Q = d["v"], d["f"]; c = V[Q].mean(1); keep = c[:, 1] > -.050; u, k = np.unique(Q[keep], return_inverse=True); kn = np.zeros(len(V)); H = skel.Hand(s, 1.0).rest()
        for n in [f"{a}{i}" for a in ("pp", "mp", "dp") for i in (2, 3, 4, 5)] + ["dp1"]: kn = np.maximum(kn, np.exp(-(np.linalg.norm(V - H[n][:3, 3] - H[n][:3, 2] * .007, axis=1) / .0085) ** 2))
        nail = np.zeros(len(V))
        for i in range(5):
            q = d[f"nail{i}_v"] @ H[f"dp{i + 1}"][:3, :3].T + H[f"dp{i + 1}"][:3, 3]; from scipy.spatial import cKDTree
            nail = np.maximum(nail, np.clip(1.5 - cKDTree(q).query(V)[0] / .0016, 0, 1))
        tip = np.isin(d["wi"][np.arange(len(V)), d["wv"].argmax(1)], [i for i, n in enumerate(skel.BONES) if n[:2] == "dp"]) * .5; env.save(f"{DIR}/{b}.npz", v=V[u], f=k.reshape(-1, 4).astype("i4"), wi=d["wi"][u], wv=d["wv"][u], back=np.clip(d["m1"][u, 0], 0, 1), red=np.clip(kn + tip, 0, 1)[u], nail=nail[u], size=np.array(s)); os.remove(f"{DIR}/raw/{b}.npz"); print(b, len(u), "points", flush=True)


def _skin():
    from crowd2 import heads
    m = heads.MATS["heads_skin"](); m.name = "hands_skin"; return m


def _glove(name, rough, sheen, knit):
    def f():
        from kitmats import G
        g = G(name); c = g.node("ShaderNodeAttribute", attribute_name="col").outputs["Color"]; mm = g.v("SCALE", g.node("ShaderNodeAttribute", attribute_name="rest").outputs["Vector"], scale=1000.0); n = g.noise(mm, .35 if knit else .8, 3); return g.done(g.principled(Base_Color=g.mix(n, g.v("SCALE", c, scale=.75), g.v("SCALE", c, scale=1.3)), Roughness=rough, Sheen_Weight=sheen, Normal=g.bump(g.mul(n, .0009 if knit else .0004), strength=.8)).outputs[0])
    return f


MATS = {"hands_skin": _skin, "hands_leather": _glove("hands_leather", .42, .0, False), "hands_knit": _glove("hands_knit", .95, .5, True)}

if __name__ == "__main__":
    if sys.argv[1:2] == ["build"]: build(sys.argv[2:] or ("R", "WR", "S", "K"))
    for k in ([x for x in sys.argv[2:] if x in KIND] or KIND) if sys.argv[1:2] == ["grips"] else ():
        if os.path.exists(f"{DIR}/grip_{k}.json"): os.remove(f"{DIR}/grip_{k}.json")
        pose, gap = grip(k); print(f"{k:8}", "mm between finger and thing:", gap, " bend", {n: [round(x) for x in pose[n]] if n == "mc1" else round(pose[n][0]) for n in ("pp2", "mp2", "dp2", "pp4", "mp4", "mc1", "pp1")}, flush=True)
