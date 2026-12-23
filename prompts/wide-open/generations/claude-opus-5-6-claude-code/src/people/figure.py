"""One whole person of any age, for the `time` builder. Runs in py/bin/python (numba), not inside Blender: make them there, save .npz, load in Blender.
    from figure import figure
    V, F, part = figure(age=34, pose=.25, seed=0)
V (n, 3) metres, faces +y, right hand at +x, floor z = 0, body over x = y = 0. F (m, 4) quads. part per point: 0 skin, 1 hair, 2 shirt, 3 trousers, 4 eyeballs.
age 1 to 90. pose = phase of the walk, 0 to 1 (0 = right heel lands, .5 = left heel lands); below 1.15 years pose is a crawl. Smooth in age and pose, so neighbours in a row flow.
seed 0 = us (curls to the jaw, cream shirt). Other seeds: other builds and faces."""
import math, sys, time
import numpy as np
import core, body, face
from core import ball, rod, part, rot
from body import Person, solve, matrices, pose_parts, IX


def walk(p, ph, crawl=0.):
    """Pose of a walk at phase ph for a person p."""
    c, old = p.child, min(1, max(0, (p.age - 60) / 30)); L = p.H * p.t["leg"]; toddler = min(1, max(0, (3.2 - p.age) / 2)); step = (.30 - .11 * toddler - .12 * old) * L * .92; wide = (.070 + .055 * toddler) * p.u / max(.5, p.u) * (.5 + .5 * p.u) ; pose = dict(abs=True); an = p.J["footR"][2]; dip = 0
    for S, x, s in (("R", 1, 0.), ("L", -1, .5)):
        q = (ph + s) % 1
        if q < .60:                                                 # on the ground: from ahead to behind
            k = q / .60; y = step * (1 - 2 * k); lift = 0.; pitch = 16 * max(0, 1 - k / .16) - 34 * max(0, (k - .62) / .38) ** 1.6
        else:
            k = (q - .60) / .40; y = -step + 2 * step * (k * k * (3 - 2 * k)); lift = math.sin(math.pi * k) ** 1.0 * (.085 + .03 * toddler - .05 * old) * L; pitch = -34 * (1 - k) ** 1.5 + 16 * k ** 2
        pitch *= (1 - .55 * toddler) * (1 - .5 * old); up = max(0, -pitch) / 34 * .075 * p.fl / .262 * 1.05; r = math.radians(pitch); pose["foot" + S] = (x * wide, y - .02 * p.u, an + lift + up + max(0, pitch) / 16 * .012 * p.u); pose["toe" + S] = (x * (.12 + .2 * toddler), math.cos(r), math.sin(r)); pose["sole" + S] = (0, -math.sin(r), math.cos(r)); pose["knee" + S] = (x * (.12 + .25 * toddler), 1, 0); pose["toes" + S] = max(0, -pitch) * .8
    sway = math.sin(2 * math.pi * (ph + .05)); reach = np.linalg.norm(p.J["shankR"] - p.J["thighR"]) + np.linalg.norm(p.J["footR"] - p.J["shankR"]); reach *= .994 - .035 * toddler - .030 * old; tops = []
    for S, s_ in (("R", 0.), ("L", .5)):
        q = (ph + s_) % 1; f = pose["foot" + S]; w = 1 if q < .56 else 0 if .64 < q < .96 else (.64 - q) / .08 if q <= .64 else (q - .96) / .04; tops.append((f[2] + math.sqrt(reach ** 2 - (f[1] - .0) ** 2 - (abs(f[0]) - .088 * p.wx) ** 2) + (1 - w) * .3 * L))
    k = .03 * L; hz = -k * math.log(sum(math.exp(-z / k) for z in tops)) + k * .25; pose["hips"] = (.018 * sway * p.u * (1 + toddler), 0, min(hz, min(tops))); sw = math.cos(2 * math.pi * ph)
    pose["tilt"] = (4 + 5 * old + 3 * toddler, -2.5 * sway, 6 * sw * (1 - .5 * old)); pose["spine"] = (1 + 6 * old, 2.5 * sway, -13 * sw * (1 - .5 * old)); pose["look"] = (0, 4 - 6 * old, 0)
    for S, x, s in (("R", 1, 1), ("L", -1, -1)):
        a = -s * sw * (24 - 8 * old) + 4; r = math.radians(a); A = p.al * .55; hang = np.array([x * .16, math.sin(r) + .16, -math.cos(r)]); up = np.array([x * .66, .30, .46]); v = hang * (1 - .80 * toddler) + up * .80 * toddler; v = v / np.linalg.norm(v); bend = (.93 - .02 * old - .10 * toddler + .0 * s)
        w = np.array([x * .175 * p.wx, -.018 * p.wy + 0.0, 0]); sh = p.J["arm" + S] + np.array([0, 0, pose["hips"][2] - p.J["hips"][2] - .02 * p.u - .045 * old * p.u]) + np.array([0, .12 * old * p.u + .03 * p.u, 0]); pose["hand" + S] = tuple(sh + v * A * bend); pose["elbow" + S] = (x * .35, -1, -.2); f = v + np.array([0, .15, 0]); pose["fingers" + S] = tuple(f); pose["palm" + S] = (-x, .1 + .8 * toddler, -.1 - .3 * toddler); pose["curl" + S] = (.2, .28, .32, .36, .40)
    return pose


def crawling(p, ph):
    u = p.u; an = p.J["footR"][2]; L = p.H * p.t["leg"]; th = np.linalg.norm(p.J["shankR"] - p.J["thighR"]); pose = dict(abs=True, hips=(0, -.16 * u, th + .055 * u), tilt=(78, 0, 3 * math.sin(2 * math.pi * ph)), spine=(-14, 0, -4 * math.sin(2 * math.pi * ph)), look=(0, 12, 3 * math.sin(2 * math.pi * ph)))
    for S, x, s in (("R", 1, 0.), ("L", -1, .5)):
        c = math.cos(2 * math.pi * (ph + s)); lift = max(0, math.sin(2 * math.pi * (ph + s))); y = -.16 * u + .085 * u * c; pose["foot" + S] = (x * .10 * u, y - .30 * u, .045 * u + .02 * u * lift); pose["knee" + S] = (x * .15, 1, -1.6); pose["toe" + S] = (x * .1, -1, .15); pose["sole" + S] = (0, .15, 1)
        c = math.cos(2 * math.pi * (ph + s + .5)); lift = max(0, math.sin(2 * math.pi * (ph + s + .5))); pose["hand" + S] = (x * .17 * u, .50 * u + .085 * u * c, .035 * u + .05 * u * lift); pose["elbow" + S] = (x * .6, -1, 0); pose["fingers" + S] = (x * .1, 1, -.05); pose["palm" + S] = (0, 0, -1); pose["curl" + S] = (.1, .12, .12, .14, .16); pose["shrug"] = (6, 6)
    return pose


def dress(p, P, seated=False):
    """Shirt and trousers as looser parts over the body parts, with clean ends. Returns two part lists."""
    u = p.u; shirt, trous = [], []; ix = IX; J = p.J; hz = J["thighR"][2]; wx, wy = p.wx, p.wy; TOR = (ix["hips"], ix["spine"], ix["spine2"], ix["chest"])
    for q in P[P[:, 20] % 2 == 0]:
        b, g = int(q[21]), int(q[19])
        if b in TOR and g == 0:
            r = q.copy(); r[12:18] += .015 * u; r[18] = .06 * u; shirt.append(r)
            if b == ix["hips"]:
                t = q.copy(); t[12:18] += .008 * u; t[18] = .04 * u; trous.append(t)
        elif b in (ix["armR"], ix["armL"], ix["foreR"], ix["foreL"]):
            r = q.copy(); r[12:18] += .012 * u; r[18] = .03 * u; shirt.append(r)
        elif b in (ix["thighR"], ix["thighL"], ix["shankR"], ix["shankL"]):
            t = q.copy(); t[12:18] += (.014 if b in (ix["thighR"], ix["thighL"]) else .021) * u; t[18] = .04 * u; trous.append(t)
            if not seated and b in (ix["thighR"], ix["thighL"]) and q[2] > hz - .25 * u:
                r = q.copy(); r[12:18] += .024 * u; r[18] = .05 * u; shirt.append(r)
    hem = hz - .10 * p.st * (1 - .4 * p.child); X, Y = (1, 0, 0), (0, 1, 0); shirt.append(part((0, -.012 * wy, hz + .10 * p.st), (0, -.008 * wy, hem - .02 * u), X, Y, (.168 * wx * (1 + .05 * p.fem), .128 * wy), (.178 * wx * (1 + .05 * p.fem), .138 * wy), .03 * u, .05 * u, 0, 0, ix["hips"]))
    shirt.append(part((0, 0, hem), (0, 0, hem - .5 * u), X, Y, (.4 * u, .4 * u), (.4 * u, .4 * u), .004 * u, .006 * u, 0, 1, ix["hips"])); c = J["neck"] + (0, .012 * u, .012 * u); shirt.append(part(c, c + (0, .014 * u, .10 * u), X, Y, (.068 * p.hs * (.5 + .5 * wx / u), .066 * p.hs), None, .035 * u, .006 * u, 0, 1, ix["chest"]))
    for S, q, x in (("R", 1, 1), ("L", 2, -1)):
        shirt.append(part((0, 0, hem), (0, 0, hem - .5 * u), X, Y, (.4 * u, .4 * u), (.4 * u, .4 * u), .004 * u, .006 * u, q + 2, 1, ix["hips"])); e, w = J["fore" + S], J["hand" + S]; d = w - e; shirt.append(rod(e + d * .46, w + d * .2, .10 * u, side=Y, k=.006 * u, g=q, cut=1, bone=ix["fore" + S], cap=.004 * u)); a, t = J["foot" + S], J["toe" + S]; k = J["shank" + S]; trous.append(rod(k + (a - k) * .93, a + (a - k) * .3, .15 * u, side=Y, k=.006 * u, g=q + 2, cut=1, bone=ix["shank" + S], cap=.004 * u))
    if seated:
        shirt = [q for q in shirt if not (q[21] == ix["hips"] and (q[20] > 0 or q[5] < hem))]
    srt = lambda L: (lambda A: A[np.argsort(A[:, 19], kind="stable")])(np.array(L)); return srt(shirt), srt(trous)


def us_hair(p):
    """Hair: a cap with soft curls to the jaw (head space, then moved)."""
    r = np.random.default_rng(p.seed + 40); age = p.age; long = float(np.interp(age, [1, 2.5, 5, 12, 60, 90], [.05, .35, .7, 1, 1, .8])); w = p.face["wide"]; cc = 1 + .10 * p.child; out = [ball((0, -.006, .050 * cc), ((.0790 + .009 * long) * w * (1 + .04 * p.child), .1000 + .009 * long, (.0860 + .012 * long) * cc), k=.01, bone=ix_head), ball((0, -.040, .018), (.070 * w, .062, .055), k=.02, bone=ix_head)]
    n = 60; k = np.arange(n) + .5; ph = np.arccos(1 - 1.30 * k / n); th = math.pi * (1 + 5 ** .5) * k
    for i in range(n):
        d = np.array([math.sin(ph[i]) * math.cos(th[i]), math.sin(ph[i]) * math.sin(th[i]), math.cos(ph[i])]); c = np.array([0, -.006, .046]) + d * ((.0765 + .008 * long) * w, .096 + .008 * long, .087 + .010 * long) * cc
        if c[1] > .050 and c[2] < .085 or c[2] < -.03:
            continue
        j = r.normal(0, 1, 3); low = max(0, 1 - max(0, d[2]) * 1.15); tip = c + np.array([d[0] * .010, d[1] * .006 - .002, -.006 - .062 * long * low]) + j * .0035; mid = (c + tip) / 2 + d * .006 * long + r.normal(0, .003, 3); ra = .009 + .008 * long
        if abs(tip[0]) < .045 and tip[1] > .055:
            continue
        out.append(rod(c - d * .002, mid, ra, k=.012, bone=ix_head)); out.append(rod(mid, tip, ra, ra * .55, k=.012, bone=ix_head))
    out.append(ball((0, .085, .012 * cc + .008), (.056 * w, .050, .064), k=.010, cut=1, bone=ix_head))
    H = np.array(out); H[:, 0:3] = H[:, 0:3] * p.hs + p.hc; H[:, 3:6] = H[:, 3:6] * p.hs + p.hc; H[:, 12:19] *= p.hs; H[:, 21:23] = ix_head; return H


ix_head = IX["head"]


def ball_mesh(c, r, n=10, m=7):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False); b = np.linspace(.12, np.pi - .12, m); A, Bb = np.meshgrid(a, b); V = np.stack([np.sin(Bb) * np.cos(A), np.cos(Bb), np.sin(Bb) * np.sin(A)], -1).reshape(-1, 3) * r + c; i = np.arange(n); F = [np.stack([j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i], 1) for j in range(m - 1)]; return V, np.concatenate(F)


def make(p, pose, points=8000, clothes=True, hair=True, seated=False):
    W = matrices(solve(p, pose)); P, Gr = p.parts(fine=False, hands="simple"); Q, H = pose_parts(P, Gr, W); area = 1.75 * (p.H / 1.74) ** 2 * p.t["girth"] ** .5; h = math.sqrt(area / points) * 1.55; out = []
    def cut(V, F, part_, m):
        V, F, u = core.keep(V, F, m); out.append((V, F, np.full(len(V), part_)))
    base = lambda B: W[IX[B]]
    inv = lambda V, B: (V - base(B)[:3, 3]) @ base(B)[:3, :3]                   # back to the rest pose of one bone
    lo, hi = core.bounds(Q, h * 2, lambda q: (q[:, 21] == IX["head"])); V, F = core.mesh(Q, H, lo - (0, 0, .06 * p.u), hi, .0098 * p.hs * (8000 / points) ** .5, 2); r = inv(V, "head"); cut(V, F, 0, (r[:, 2] > p.hc[2] - .125 * p.hs))
    fc = face.marks(p.face)
    for x in (1, -1):
        c = fc["eye"] * (x, 1, 1 - .0 * p.child); V, F = ball_mesh(c * p.hs + p.hc, fc["er"] * p.hs); V = V @ base("head")[:3, :3].T + base("head")[:3, 3]; cut(V, F, 4, np.ones(len(V), bool))
    k = (8000 / points) ** .5
    for S in "RL":
        lo, hi = core.bounds(Q, h, lambda q: np.isin(q[:, 21], [IX[f"f{i}{j}{S}"] for i in range(5) for j in "abc"] + [IX["hand" + S]])); V, F = core.mesh(Q, H, lo, hi, .0076 * p.hand * p.t["girth"] ** .3 * k, 1); r = inv(V, "hand" + S); d = p.J["hand" + S] - p.J["fore" + S]; d = d / np.linalg.norm(d); w = np.linalg.norm(r - p.J["hand" + S], axis=1); cut(V, F, 0, ((r - p.J["hand" + S]) @ d > -.024 * p.u) & (w < .24 * p.al))
        lo, hi = core.bounds(Q, h, lambda q: np.isin(q[:, 21], [IX["foot" + S], IX["toe" + S]])); V, F = core.mesh(Q, H, lo, hi + (0, 0, .05 * p.u), .0112 * p.u * k, 1); r = inv(V, "foot" + S); cut(V, F, 0, (r[:, 2] < p.J["foot" + S][2] + .055 * p.u) & (np.abs(r[:, 0] - p.J["foot" + S][0]) < .09 * p.u) & (np.abs(r[:, 1] - p.J["foot" + S][1]) < .25 * p.u))
    lo, hi = core.bounds(Q, h * 2); every = lambda V: np.ones(len(V), bool)
    if clothes:
        sh, tr = dress(p, P, seated); a, _ = pose_parts(sh, Gr, W); b, _ = pose_parts(tr, Gr, W); G2 = H.copy(); G2[1:5, 0] = .06 * p.u
        V, F = core.mesh(a, G2, lo, hi, h, 2); cut(V, F, 2, every(V)); V, F = core.mesh(b, G2, lo - (0, 0, .02), hi, h, 2); cut(V, F, 3, every(V) if seated else inv(V, "hips")[:, 2] < p.J["thighR"][2] + .04 * p.st)
        V, F = core.mesh(Q, H, lo, hi, h * .72, 1); ok = np.zeros(len(V), bool)
        for S in "RL":
            f = inv(V, "fore" + S); d = p.J["hand" + S] - p.J["fore" + S]; L = np.linalg.norm(d); t = (f - p.J["fore" + S]) @ d / L; ok |= (np.linalg.norm(f - p.J["fore" + S] - np.outer(t, d / L), axis=1) < .07 * p.g) & (t > L * .36) & (t < L * 1.07)
            f = inv(V, "shank" + S); near = np.linalg.norm((f - p.J["foot" + S]) * (1, 1, .55), axis=1) < .12 * p.u; ok |= near & (f[:, 2] > p.J["foot" + S][2] + .03 * p.u)
        ch = inv(V, "chest"); ok |= (np.linalg.norm(ch - (p.J["neck"] + (0, .015 * p.u, .04 * p.u)), axis=1) < .095 * p.u); cut(V, F, 0, ok)
    else:
        V, F = core.mesh(Q, H, lo, hi, h * .8, 2); cut(V, F, 0, every(V))
    if hair:
        a, _ = pose_parts(us_hair(p), Gr, W); lo, hi = core.bounds(a, h); V, F = core.mesh(a, H, lo, hi, .0125 * p.hs * k, 1); cut(V, F, 1, every(V))
    n = np.cumsum([0] + [len(o[0]) for o in out]); return np.concatenate([o[0] for o in out]), np.concatenate([o[1] + n[i] for i, o in enumerate(out)]), np.concatenate([o[2] for o in out])


def person(age, seed=0):
    if seed == 0:
        return Person(age, female=.45, seed=0, nose_w=1.05, lips=1.12, smile=float(np.interp(age, [1, 4, 60, 85], [.5, .5, .65, 1])), gap=float(np.interp(age, [1, 60, 85], [1.2, 1.2, 2.0])))
    r = np.random.default_rng(seed); return Person(age, female=float(r.random() < .5), fat=r.uniform(-.5, 1), muscle=r.uniform(0, 1), seed=seed, wide=r.uniform(.94, 1.06), jaw=r.uniform(.92, 1.1), nose_w=r.uniform(.88, 1.25), nose_l=r.uniform(.9, 1.3), nose_h=r.uniform(.8, 1.2), lips=r.uniform(.8, 1.3), smile=.5)


def figure(age, pose=0., seed=0, points=8000):
    p = person(age, seed); q = min(1, max(0, (1.45 - age) / .30))                 # 1 = crawls, 0 = walks
    if q >= 1:
        ps = crawling(p, pose)
    else:
        ps = walk(p, pose)
    V, F, k = make(p, ps, points); return V, F, k


if __name__ == "__main__":
    out = {}; t = time.time()
    for i, (a, ph) in enumerate([(1, .1), (1.6, .3), (3, .1), (6, .8), (10, .05), (15, .55), (24, .05), (34, .3), (48, .55), (62, .05), (76, .55), (90, .1)]):
        V, F, k = figure(a, ph); out[f"v{i}"], out[f"f{i}"], out[f"k{i}"] = V, F, k; print(a, len(V), len(F), "height %.2f" % np.ptp(V[:, 2]), "low %.3f" % V[:, 2].min(), "%.1f s" % (time.time() - t), flush=True)
    np.savez("people/cache/line.npz", **out)
