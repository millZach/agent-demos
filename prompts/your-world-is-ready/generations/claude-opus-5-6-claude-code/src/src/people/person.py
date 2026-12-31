"""Makes one person of cast.py: body, clothes, hair, things, and how all of it moves.
    ./W -p -m 3 -t 2 src/people/person.py id id ...  [plain]      plain = clothes only follow the bones (fast), else they wait for drape.py
cache/people/A/<id>.npz : q (faces), mat (per face), names, col, uv, lo, sc, X (F, n, 3) int16, v (m/s), loop, take0
"""
import glob
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))        # a test copy of the folder uses its own files
import numpy as np

from people import anim, body, props, wear
from people.mocap import J, JN, OUT, read, half, smooth, take
from people.props import ALL, HANGL, HANGR, WALK, part

LIVE = "/root/worlds/cache/people/A"
DIR = os.environ.get("PEOPLE_DIR", LIVE)              # another folder: bodies for a try, the film keeps the old ones
T0, T1 = 0.0, 11.3                        # seconds of the take that people who stand still are made for (film second = take - 3): the whole take
STEP = 3                                  # of them every third frame is stored, what lies between is mixed (20 a second, 4 mm at a fast foot)
PRE = 60                                  # frames of run-up for the cloth


SKIN, HAIR, TOP, UNDER, BOTTOM, SHOE, ON, THING = range(8)


def coarse(V, Q, pid, mat, cell):
    """fewer points for people far away: one point per small cube, faces between them. Works for every frame because points are only picked"""
    k = np.floor(V / cell[:, None]).astype(np.int64) + 512
    key = ((k[:, 0] * 2048 + k[:, 1]) * 2048 + k[:, 2]) * 512 + pid * 32 + mat
    u, inv = np.unique(key, return_inverse=True)
    c = np.stack([np.bincount(inv, V[:, i]) for i in range(3)], 1) / np.bincount(inv)[:, None]
    d = ((V - c[inv]) ** 2).sum(1)
    o = np.lexsort((d, inv))
    first = np.concatenate([[0], np.flatnonzero(np.diff(inv[o])) + 1])
    pick = o[first]
    q = inv[Q]
    r = []
    for a, b, c_ in ((0, 1, 2), (0, 2, 3)):
        r.append(q[:, [a, b, c_]])
    f = np.concatenate(r)
    m = np.concatenate([np.arange(len(Q))] * 2)
    ok = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])
    f, m = f[ok], m[ok]
    _, i = np.unique(np.sort(f, 1), axis=0, return_index=True)
    return pick.astype("i4"), np.concatenate([f[i], f[i][:, 2:]], 1).astype("i4"), m[i]


def pieces(q):
    """connected pieces of a list of faces: list of point numbers"""
    par = {int(v): int(v) for v in np.unique(q)}

    def f(a):
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a
    for r in q:
        for b in r[1:]:
            par[f(int(r[0]))] = f(int(b))
    out = {}
    for v in par:
        out.setdefault(f(v), []).append(v)
    return [np.array(sorted(v)) for v in out.values()]


def handles(rest, q, mat, names, pid):
    """points of the handles, cords and straps of bags: long, thin, not the ribs of an umbrella, not the piping round a case. In the simpler bodies they fell to pieces and bags hung in the air"""
    t = pid[q[:, 0]] == THING
    if not t.any():
        return np.zeros(0, int)
    q, m = q[t], mat[t]
    ar = np.linalg.norm(np.cross(rest[q[:, 2]] - rest[q[:, 0]], rest[q[:, 3]] - rest[q[:, 1]]), axis=1) / 2
    lab, r = np.full(len(rest), -1), []
    P = pieces(q)
    for k, p in enumerate(P):
        lab[p] = k
    full = np.bincount(lab[q[:, 0]], ar, minlength=len(P))
    of = np.zeros(len(P), int)
    of[lab[q[:, 0]]] = m
    for k, p in enumerate(P):
        e = np.sort(np.ptp(rest[p], 0))[::-1]
        n = names[of[k]]
        if e[0] > .09 and .02 < full[k] / e[0] < .10 and any(x in n for x in ("cord", "cotton", "leather", "web", "nylon", "canvas")) and not (e[2] < .025 and e[1] > .08):
            r.append(p)
    return np.concatenate(r) if r else np.zeros(0, int)


def whole(I, Q, M, q, mat, keep):
    """a simpler body (points I, faces Q, materials M) in which the points `keep` stand complete, as in the full body"""
    if not len(keep):
        return I, Q, M
    own = np.isin(I, keep)
    ok = ~own[Q].any(1)
    at = np.full(max(int(q.max()), int(I.max())) + 1, -1)
    at[keep] = len(I) + np.arange(len(keep))
    k = np.isin(q[:, 0], keep)
    return np.concatenate([I, keep]).astype("i4"), np.concatenate([Q[ok], at[q[k]]]).astype("i4"), np.concatenate([M[ok], mat[k]]).astype("i2")


def grey(c, k=1.0):
    return tuple(np.asarray(c, float) * k)


def motion(c):
    """clip dict of a person: a closed ring for walkers, a piece of the take for the others"""
    d, looped = recorded(c)
    if c["id"][0] in "nx" or c["id"] in ("h01", "h02"):                                            # the first crowd stays as it is
        d = dict(d)
        d["R"], n = anim.steady(d["R"], looped)
        w = c.get("alive")                                            # (recording, second, head, chest)
        if w and not looped:
            d["R"] = anim.livelier(d["R"], anim.steady(take(w[0], int(w[1] * 60), len(d["R"]))[0], False)[0], *w[2:])
        d["straight"] = not looped and c["id"][0] == "n" and (c.get("straight") or True)          # or (free, most) degrees for this one
        if c.get("sway") and not looped:                              # (recording, second, cm): the hips' way to the sides, taken from a second recording
            q = c["sway"]; Q, w_, o_ = take(q[0], int(q[1] * 60), len(d["R"])); h = Q[:, J["Hips"], :2, 0].mean(0); h = h / np.linalg.norm(h)
            y = smooth((w_[:, :2] @ h)[:, None], 41)[:, 0]; y = y - np.median(y); m = len(y); F_ = len(d["R"])
            if m < F_: y = y[np.abs((np.arange(F_) + m - 1) % (2 * m - 2) - (m - 1))]
            y = y / max(np.percentile(np.abs(y), 90), 1e-6); d["sway"] = np.tanh(y * .9) * q[2] / 100
        if n:
            print(f"   {n} jumps of single bones taken out of the recording", flush=True)
    if c.get("calm"):
        d = dict(d); d["calm"] = c["calm"]
    if c.get("close"):                                                # (upper arm, forearm, share of the swing): arms that swing far out stay by the body
        d = dict(d); d["close"] = c["close"]
    return d, looped


def recorded(c):
    n = c["clip"]
    if isinstance(n, str):
        return anim.clip("loop_" + n), True
    if n[0] == "ring":                                               # n frames that close: a short piece of a standing recording, there and back
        R, P, off = take(n[1], int(n[2] * 60), n[3])
        F = n[3]
        k = np.arange(F)
        w = np.clip((k - F * .6) / (F * .4), 0, 1)
        w = w * w * (3 - 2 * w)
        from people.mocap import mix
        R = mix(R, np.repeat(R[:1], F, 0), w)
        P = P * (1 - w[:, None]) + P[:1] * w[:, None]
        return dict(R=R, root=P, v=0.0, **{q: off[q] for q in ("LeftLeg", "RightLeg", "LeftFoot", "RightFoot", "LeftForeArm", "RightForeArm")}), True
    if n[0] == "go":
        return anim.start(n[1], n[2], n[3], n[4], T0, T1, PRE, *n[5:]), False
    name, sec = n                                                    # stands: (recording, second where it starts)
    a = int(sec * 60)
    R, P, off = take(name, a, int((T1 - T0) * 60) + PRE)
    need = int((T1 - T0) * 60) + PRE
    if len(R) < need:                                                # too short: there and back again
        k = np.arange(need)
        m = len(R) - 1
        k = np.abs((k + m) % (2 * m) - m)
        R, P = R[k], P[k]
    return dict(R=R, root=P, v=0.0, **{q: off[q] for q in ("LeftLeg", "RightLeg", "LeftFoot", "RightFoot", "LeftForeArm", "RightForeArm")}), False


def extra(M, p, S):
    """adds the three bones that are no bones"""
    F = len(M)
    E = np.zeros((F, 3, 3, 4))
    E[:, :, :, :3] = np.eye(3)
    k = .108 * p["H"] / .19
    for i, s in enumerate((-1, 1)):
        h = J[("Left" if s < 0 else "Right") + "Hand"]
        palm = S[h] + (props.rest_frame(s) * np.array([.090, 0, -.026])[:, None] * k).sum(0)
        q = np.einsum("fab,b->fa", M[:, h, :, :3], palm) + M[:, h, :, 3]
        E[:, i, :, 3] = q
        sw = q[:, 1] - np.einsum("fb,b->f", M[:, J["Hips"], 1, :3], S[J["Hips"]]) - M[:, J["Hips"], 1, 3]      # the hand against the hips: who walks off carries the bag along, it does not swing by the way he goes
        sw = sw - sw.mean()
        E[:, i, :, :3] = anim.axis((1, 0, 0), np.clip(np.degrees(np.roll(sw, 6) * .35), -12, 12))
    return np.concatenate([M, E], 1)


def rim(V, Q, thick):
    """turned-in edge: gives hems and cuffs a thickness. Returns indices so that it can be repeated for every frame"""
    n = len(V)
    E = np.concatenate([Q[:, [i, (i + 1) % 4]] for i in range(4)])
    E = E[E[:, 0] != E[:, 1]]
    key = np.sort(E, 1) @ np.array([n, 1])
    u, inv, cnt = np.unique(key, return_inverse=True, return_counts=True)
    B = E[cnt[inv] == 1]
    if not len(B):
        return np.zeros((0, 4), int), np.zeros(0, int)
    ids = np.unique(B)
    m = -np.ones(n, int)
    m[ids] = np.arange(len(ids))
    q = np.stack([B[:, 1], B[:, 0], n + m[B[:, 0]], n + m[B[:, 1]]], 1)
    return q, ids


def make(c, plain=True):
    if c.get("new"):                                                  # the second crowd: new heads, sewn clothes
        from crowd2 import join
        return join.make(c, plain)
    t0 = time.time()
    p = c["p"]
    p["seed"] = c.get("seed", abs(hash(c["id"])) % 1000 if False else sum(map(ord, c["id"])))
    p["skin"], p["browc"], p["beard"], p["lip"] = c["skin"], c.get("browc", c["hairc"]), c.get("beard", 0), c.get("lip", (.84, .58, .56))
    p["hair"] = c.get("hair")
    S = body.skeleton(p)
    clip, looped = motion(c)
    sit = c["sit"](p, len(clip["R"])) if c.get("sit") else None
    h_ = c.get("hold")
    if callable(h_):
        h_ = h_(len(clip["R"]))
    M, v = anim.solve(p, clip, looped, h_, c.get("lean", 0), None, c.get("head"), sit=sit, rest=c.get("rest"))
    if c.get("wind"):
        v = c["wind"]
    M = extra(M, p, S)
    parts, cloth = [], []
    skin = np.array(c["skin"])
    b_ = c["bottom"]

    def add(d, mat, col, th=0.0, alpha=0.0, cl=None, pid=0):
        q = part(d["V"], d["Q"], 0, mat, col, d.get("uv"), th, alpha, W=d["W"])
        q["cloth"] = cl
        q["pid"] = pid
        parts.append(q)
        return q
    V, Q, col, W, _ = body.head_mesh(p)
    cc = col.copy(); cc[:, :3] *= skin
    eye = col[:, 3] > .9
    cc[eye, :3] = col[eye, :3]
    add(dict(V=V, Q=Q, W=W), "skin", cc, pid=SKIN)
    for s in (-1, 1):
        kind = c.get("hands", ("relax", "relax"))[0 if s < 0 else 1]
        gl = c.get("gloves")
        V, Q, col, W = body.hand_mesh(p, s, kind if kind != "pocket" else "relax", .0018 if gl else 0)
        cc = col.copy(); cc[:, :3] *= np.array(gl) if gl else skin
        cc[:, 3] = 0
        if kind != "pocket":
            add(dict(V=V, Q=Q, W=W), "leather" if gl and np.mean(gl) < .05 else "knit" if gl else "skin", cc, pid=THING if gl else SKIN)
        V, Q, col, W = body.shoe_mesh(p, s, c["shoes"][0])
        base, sole = np.array(c["shoes"][1]), np.array(c["shoes"][2] if len(c["shoes"]) > 2 else (.012, .012, .012))
        k = col[:, 3:4]
        cc = np.concatenate([base * (1 - k) + sole * k, k], 1)
        if b_[0] != "tights":                                         # the shaft goes into the trousers
            f = S[J[("Left" if s < 0 else "Right") + "Foot"]]
            w = np.clip((V[:, 2] - .075) / .03, 0, 1)[:, None] * .30
            V = V - (V - np.array([f[0], f[1] - .012, 0])) * np.array([1, 1, 0]) * w
        add(dict(V=V, Q=Q, W=W), "leather" if c["shoes"][0] in ("dress", "high", "boot", "ankle") else "rubber" if c["shoes"][0] == "rubber" else "shoe", cc, pid=SHOE)
    b = c["bottom"]
    tp = c["top"]
    if b[0] == "tights":
        hm = (tp[2] if len(tp) > 2 else {}).get("hem", wear.TOPS[tp[0]]["hem"])
        if c.get("skirt"):
            hm = min(hm, c["skirt"][1].get("hem", .27))
        add(wear.tights(p, top=min(hm + .035, .60)), "tights", b[1], pid=BOTTOM)
    else:
        d = wear.bottom(p, b[0], **(b[2] if len(b) > 2 else {}))
        q = add(d, {"jeans": "denim", "slim": "denim"}.get(b[0], "cotton") if not (len(b) > 2 and b[2].get("mat")) else b[2]["mat"], b[1], .003, cl=d, pid=BOTTOM)
    if c.get("skirt"):
        s = c["skirt"]
        d = wear.skirt(p, **s[1])
        add(d, "wool", s[0], .003, cl=d, pid=BOTTOM)
    tp = c["top"]
    o = dict(tp[2]) if len(tp) > 2 else {}
    mat = o.pop("mat", {"puffer": "nylon", "lightdown": "nylon", "longpuffer": "nylon", "parka": "canvas", "raincoat": "rain", "leather": "leather", "jacket": "canvas", "sweater": "knit", "hoodie": "cotton",
                        "shirt": "cotton", "coat": "wool", "longcoat": "wool", "shortcoat": "wool", "chef": "cotton", "vest": "hivis"}[tp[0]])
    paint = o.pop("paint", None)
    if c.get("under"):                                              # what is seen under an open coat or a vest
        u = c["under"]
        d = wear.top(p, u[0], **(u[2] if len(u) > 2 else {}))
        add(d, "cotton" if u[0] != "sweater" else "knit", u[1], .003, cl=d, pid=UNDER)
    d = wear.top(p, tp[0], **o)
    cc = np.broadcast_to(np.array(tp[1], float), (len(d["V"]), 3)).copy()
    inner = getattr(paint, "inner", None)
    if paint and inner is None:
        cc = paint(d, p, cc)
    q = add(d, mat, cc, .006, cl=d, pid=TOP)
    if tp[0] in ("coat", "longcoat", "shortcoat", "raincoat", "jacket", "leather", "parka", "puffer", "lightdown", "longpuffer"):      # the shader draws shirt, lapels and closing edge here (stuff.mat)
        q["col"] = np.array(q["col"], float)
        q["col"][:, 3] = (d["V"][:, 1] > 0) & (d["g"] == 0)
    lap = np.array([*(np.minimum(inner, .42) if inner is not None else (0, 0, 0)), 1.0 if inner is not None else 0.0, .715 * p["H"] if inner is not None else .80 * p["H"]])
    if c.get("hair"):
        hats = [x[0] for x in c.get("on", []) if x[0] in ("beanie", "bobble", "slouch", "cap", "capback", "turban", "headscarf", "hood", "furhood")]
        h = wear.hairmass(p, c["hair"], p["seed"], hat="cap" if "cap" in hats else (hats[0] if hats else None))
        q = add(h, "hair", c["hairc"], pid=HAIR)
        q["hairmass"] = 1
    on = list(c.get("on", []))
    kinds_ = {x[0] for x in on}
    r_ = np.random.default_rng(p["seed"] + 77)
    if not kinds_ & {"scarf", "bigscarf", "hijab", "headscarf"}:           # something always fills the neck
        on.append(("collar", [(.60, .59, .56), (.012, .012, .014), (.13, .135, .14), (.02, .026, .05), (.30, .27, .22), (.012, .012, .014)][int(r_.integers(6))], "knit" if r_.random() < .5 else "cotton"))
    if tp[0] in ("coat", "longcoat", "shortcoat", "raincoat", "jacket", "leather") and not kinds_ & {"scarf", "bigscarf", "hood", "hoodback", "hijab"}:
        on.append(("turndown", np.array(tp[1]) * .92, mat))
    for hp in on:                                         # hats, scarves, hoods
        fit = hp[0] in ("collar", "turndown")
        if hp[0] == "turndown":
            h = wear.turndown(p, wear.neck_edge(p, d["V"]), (d["V"], body.normals(d["V"], d["Q"])), p["seed"])
        else:
            h = wear.headpiece(p, hp[0], seed=p["seed"], edge=wear.neck_edge(p, d["V"]) if fit else None)
        if fit:
            h = wear.follow(h, d, .8 if hp[0] == "collar" else 0)
        if hp[0] in ("scarf", "bigscarf"):
            h = wear.tails(p, h, d)
        cc = np.broadcast_to(np.array(hp[1], float), (len(h["V"]), 3)).copy()
        add(h, hp[2] if len(hp) > 2 else {"scarf": "knit", "bigscarf": "knit", "beanie": "knit", "bobble": "knit", "slouch": "knit", "cap": "cotton", "capback": "cotton", "turban": "cotton", "hijab": "cotton",
                                             "headscarf": "cotton", "hood": mat, "furhood": mat, "hoodback": mat, "phones": "plastic"}[hp[0]], cc, .004, pid=TOP if hp[0] in ("hood", "furhood", "hoodback", "turndown") else UNDER if hp[0] == "collar" else ON)
        if hp[0] == "bobble":
            pass
    for f in c.get("things", []):
        for q in f(p, c):
            q.setdefault("cloth", None)
            q.setdefault("pid", THING)
            parts.append(q)
    if plain:
        problem(c, p, S, M, v, looped, [q for q in parts if q["cloth"] is not None], parts)
        if os.path.exists(f"{DIR}/{c['id']}.npz"):                      # the finished person of before stays in use until the cloth is done
            print(f"{c['id']}: cut, {len(M)} frames, {time.time() - t0:.1f} s", flush=True)
            return
    # ---- all frames
    if not looped:                                                     # cloth has run at 60 a second, stored are fewer
        M = M[PRE::STEP]
    F = len(M)
    names = sorted({q["mat"] for q in parts})
    qs, ms, cs, us, Xs, ps, at = [], [], [], [], [], [], 0
    simmed = f"/root/worlds/cache/people/cloth/{c['id']}.npz"
    sim = np.load(simmed) if (not plain and os.path.exists(simmed)) else None
    k = 0
    todo = []
    for q in parts:
        X = anim.skin(q["V"], q["W"], M)
        if q["cloth"] is not None:
            if sim is not None and f"c{k}" in sim.files:
                Y = sim[f"c{k}"]                                         # drape.py keeps the same frames
                Y = Y.astype("f4") * float(sim[f"s{k}"]) + sim[f"o{k}"].astype("f4")
                if Y.shape != X.shape:
                    print(f"{c['id']}: cloth {k} is from an older cut, left out", flush=True)
                    Y = X
                X = Y
            todo.append(k)
            k += 1
        if q["pid"] == BOTTOM and q["cloth"] is not None:               # what the coat hides lies closer, so that nothing comes through
            hem = wear.TOPS[tp[0]]["hem"] * p["H"] if "hem" not in (tp[2] if len(tp) > 2 else {}) else tp[2]["hem"] * p["H"]
            w_ = np.clip((q["V"][:, 2] - hem - .02) / .05, 0, 1) * .014
            if q["cloth"].get("kind") == "skirt":                          # a skirt stands out more than legs do
                w_ = np.clip((q["V"][:, 2] - hem + .05) / .05, 0, 1) * .030
            if w_.any():
                X = X - np.stack([body.normals(X[f], q["Q"]) for f in range(F)]) * w_[None, :, None]
        if q["pid"] == UNDER and q["cloth"] is not None:                   # under an open coat only the front may be seen
            w_ = np.where((q["V"][:, 1] > .03) & (np.abs(q["V"][:, 0]) < .11), .002, .020)
            X = X - np.stack([body.normals(X[f], q["Q"]) for f in range(F)]) * w_[None, :, None]
        if q["cloth"] is not None and q["cloth"]["quilt"]:
            X = quilt(X, q, p)
        q2, ids = rim(q["V"], q["Q"], q["thick"]) if q["thick"] else (np.zeros((0, 4), int), np.zeros(0, int))
        cc, uv = q["col"], q["uv"]
        qq = q["Q"]
        if len(ids):
            N = np.stack([body.normals(X[f], q["Q"])[ids] for f in range(F)])
            E = X[:, ids] - N * q["thick"]
            X = np.concatenate([X, E], 1)
            qq = np.concatenate([qq, q2])
            cc = np.concatenate([cc, cc[ids] * np.array([.5, .5, .5, 1])])
            uv = np.concatenate([uv, uv[ids]])
        qs.append(qq + at); ms.append(np.full(len(qq), names.index(q["mat"]))); cs.append(cc); us.append(uv); Xs.append(X.astype("f4")); ps.append(np.full(X.shape[1], q["pid"]))
        at += X.shape[1]
    X = np.concatenate(Xs, 1)
    lo, hi = X.min((0, 1)), X.max((0, 1))
    sc = (hi - lo).max() / 65000
    os.makedirs(DIR, exist_ok=True)
    tmp = f"{DIR}/{c['id']}.tmp.npz"
    rest = np.concatenate([np.concatenate([q["V"], q["V"][rim(q["V"], q["Q"], 1)[1]]]) if q["thick"] else q["V"] for q in parts])
    ps, vm = np.concatenate(ps).astype("i4"), np.zeros(len(rest), "i4")
    QQ, MM = np.concatenate(qs), np.concatenate(ms)
    for a in range(4):
        vm[QQ[:, a]] = MM
    lods = {}
    for n_, (fine, wide) in ((1, (.014, .030)), (2, (.032, .060))):
        cell = np.where(np.isin(ps, (SKIN, HAIR, ON)), fine, wide)
        cell = np.where(ps == THING, fine * 1.4, cell)
        cell = np.where((ps == THING) & np.isin(vm, [k for k, x in enumerate(names) if x == "plastic"]), .0035, cell)          # shaft and handle of an umbrella stay whole at every distance
        i_, q_, m_ = coarse(rest, QQ, ps, vm, cell)
        lods[f"i{n_}"], lods[f"q{n_}"], lods[f"m{n_}"] = whole(i_, q_, MM[m_].astype("i2"), QQ, MM, handles(rest, QQ, MM, names, ps))
    xf = f"{c['id']}.{os.getpid()}.npy"                              # all frames in a file of their own: only the one that is drawn is read
    np.save(f"{DIR}/{xf}", np.round((X - lo) / sc - 32500).astype("i2"))
    np.savez(tmp, pid=ps.astype("i1"), **lods, q=np.concatenate(qs).astype("i4"), mat=np.concatenate(ms).astype("i2"), names=np.array(names), col=np.concatenate(cs).astype("f4"), uv=np.concatenate(us).astype("f4"),
             rest=rest.astype("f4"), lap=lap, lo=lo, sc=sc, xf=xf, frames=F, v=0.0 if c.get("wind") else v, loop=looped, take0=T0, H=p["H"], fps=60 if looped else 60 // STEP, way=(np.zeros((F, 2)) if looped else (M[:, 0, :2, :3] @ S[0] + M[:, 0, :2, 3])).astype("f4"))
    os.replace(tmp, f"{DIR}/{c['id']}.npz")
    clean(c['id'], xf)
    print(f"{c['id']}: {X.shape[1]} points ({len(lods['i1'])}, {len(lods['i2'])}), {F} frames, {v:.2f} m/s, {time.time() - t0:.1f} s", flush=True)


def problem(c, p, S, M, v, looped, cl, parts):
    """what the cloth simulation needs: nets, capsules of the body in the rest pose, straps that press from outside"""
    H = p["H"]
    B = body.body(p, .0025)
    for s, n in ((-1, "Left"), (1, "Right")):
        f = S[J[n + "Foot"]]
        k = H / 1.75
        B.add(n + "Foot", (f[0], f[1] - .045 * k, .040 * k), (f[0], f[1] + .10 * k, .030 * k), (.044 * k, .042 * k), (.048 * k, .034 * k), g=3 if s < 0 else 4)
        top = dict(sneaker=.0, boot=.09, high=.26, dress=-.01, rubber=.22, ankle=.05)[c["shoes"][0]]
        if top > 0:
            B.add(n + "Leg", (f[0], f[1] - .02, .06), (f[0], f[1] - .018, .10 + top), .046 * k, (.050 + .10 * max(top - .1, 0)) * k, g=3 if s < 0 else 4)
    b, p0, d, L, u, vv, r, g = B.arrays()
    out = dict(M=M.astype("f4"), v=v, looped=looped, bone=b, p0=p0, p1=p0 + d * L[:, None], u=u, w=vv, r=r, g=g, n=len(cl), H=H)
    ease = 0.0
    bo = c["bottom"]
    if bo[0] != "tights":
        ease = max(wear.BOTTOMS[bo[0]]["ease"][1:3]) * .8 + .009
    kinds = []
    for k, q in enumerate(cl):
        d_ = q["cloth"]
        kinds.append(q["pid"])
        out[f"V{k}"], out[f"Q{k}"], out[f"W{k}"], out[f"pin{k}"], out[f"g{k}"] = d_["V"].astype("f4"), d_["Q"].astype("i4"), q["W"].astype("f4"), d_["pin"].astype("f4"), d_["g"].astype("i4")
        top = q["pid"] == TOP
        out[f"o{k}"] = np.array([d_["stiff"], ease if q["pid"] in (TOP, UNDER) or d_["kind"] == "skirt" else 0.0, (.014 if c.get("under") else .002) if top else .0015, .006 * (d_["quilt"] > 0)])
    st = [np.zeros((0, 7))]
    for q in parts:                                                   # straps, backs of bags: points with an outward direction and a width
        if q.get("press") is not None:
            st.append(q["press"])
    out["press"] = np.concatenate(st).astype("f4")
    os.makedirs("/root/worlds/cache/people/cloth_in", exist_ok=True)
    np.savez(f"/root/worlds/cache/people/cloth_in/{c['id']}.npz", kinds=np.array(kinds), **out)


def quilt(X, q, p):
    """down jacket: cushions between the seams"""
    h = q["cloth"]["quilt"]
    v = q["uv"][:, 1]
    u = q["uv"][:, 0]
    s = np.where(v > 4, (v - 5) / h, v / h)
    ph = (s % 1)
    b = np.sqrt(np.clip(1 - (2 * ph - 1) ** 2, 0, 1))
    seed = np.floor(s)
    edge = np.exp(-(np.minimum(ph, 1 - ph) / .20) ** 2)                      # small gathers next to the seams, none across the cushion
    b = b * (1 + .05 * np.sin(u * 37 + seed * 4.1 + 2.2 * np.sin(u * 11 + seed * 1.7))) + edge * .10 * np.sin(u * 190 + seed * 2.7 + 2 * np.sin(u * 41 + seed))
    d = (b - .62) * h * .21
    q["col"][:, :3] *= (1 - .20 * np.exp(-(np.minimum(ph, 1 - ph) / .07) ** 2))[:, None]
    N = np.stack([body.normals(X[f], q["Q"]) for f in range(len(X))])
    return X + N * d[None, :, None]


def clean(i, keep):
    """frames of older builds of this person go"""
    for f in glob.glob(f"{DIR}/{i}.*.npy"):
        if os.path.basename(f) != keep:
            os.remove(f)


def path(i):
    D = DIR if i[0] != "x" else "/root/worlds/cache/crowd2/A"
    if D != LIVE and i[0] != "x" and not os.path.exists(f"{D}/{i}.npz"):      # a try folder holds only what is new
        D = LIVE
    return f"{D}/{i}.npz"      # the special ones are built by wallc


def load(i):
    D = os.path.dirname(path(i))
    with np.load(path(i)) as d:
        r = {k: d[k] for k in d.files}
    if "X" not in r:
        r["X"] = np.load(f"{D}/{r['xf']}", mmap_mode="r")
    r["frames"] = len(r["X"])
    r["id"] = i
    return r


def split_old():
    """files from before: frames out of the npz"""
    for f in sorted(glob.glob(f"{DIR}/*.npz")):
        with np.load(f) as d:
            if "X" not in d.files:
                continue
            r = {k: d[k] for k in d.files}
        i = os.path.basename(f)[:-4]
        X = r.pop("X")
        r["xf"], r["frames"] = f"{i}.0.npy", len(X)
        np.save(f"{DIR}/{r['xf']}", X)
        np.savez(f"{DIR}/tmp_{i}.npz", **r)
        os.replace(f"{DIR}/tmp_{i}.npz", f)
        clean(i, str(r["xf"]))


def curve(p0, p1, p2, p3, w):
    """between p1 and p2, smooth, and never beyond them: a foot that stands stays where it is until its step begins"""
    d0, d1, d2 = p1 - p0, p2 - p1, p3 - p2
    a0, a1, a2 = np.abs(d0), np.abs(d1), np.abs(d2)
    m1 = np.where(d0 * d1 > 0, np.sign(d1) * np.minimum(.5 * (a0 + a1), 3 * np.minimum(a0, a1)), 0)
    m2 = np.where(d1 * d2 > 0, np.sign(d1) * np.minimum(.5 * (a1 + a2), 3 * np.minimum(a1, a2)), 0)
    c2, c3 = 3 * d1 - 2 * m1 - m2, m1 + m2 - 2 * d1
    return p1 + w * (m1 + w * (c2 + w * c3)), m1 + w * (2 * c2 + 3 * w * c3)


def at_frame(A, f, pick=None):
    """f may lie between two stored frames"""
    n = A["frames"]
    a = int(np.floor(f))
    w = f - a
    g = lambda k: (A["X"][k % n] if pick is None else A["X"][k % n][pick]).astype("f4")
    X = g(a)
    if w > .02:
        X = X * (1 - w) + g(a + 1) * w
    return (X + 32500) * A["sc"] + A["lo"]


if __name__ == "__main__":
    from people import cast
    a = sys.argv[1:]
    plain = "plain" in a
    a = [x for x in a if x != "plain"]
    if a == ["split"]:
        split_old()
        sys.exit()
    if a and "/" in a[0]:                                               # part of all: 0/3
        k, n = map(int, a[0].split("/"))
        a = [c["id"] for c in cast.CAST][k::n]
    for i in a or [c["id"] for c in cast.CAST]:
        try:
            make(cast.BY[i], plain)
        except Exception as e:
            import traceback
            print("FAILED", i); traceback.print_exc()
