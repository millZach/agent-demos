"""Colours of skin, point by point, and the small relief of hands. Linear colours."""
import numpy as np
from core import noise, noise3
import core, face
from face import G as g_, ss

TONE = {5: (.365, .195, .115), 4: (.165, .084, .050), 6: (.455, .262, .170), 3: (.530, .335, .222), 7: (.545, .315, .232), 2: (.125, .064, .040), 8: (.585, .375, .280), 9: (.370, .208, .130)}
LIP = {5: (.225, .072, .056), 4: (.118, .040, .035), 6: (.35, .102, .088), 3: (.41, .115, .102), 7: (.38, .140, .118), 2: (.100, .032, .029), 8: (.41, .145, .122), 9: (.28, .090, .076)}


def patchy(X, seed, a=.06):
    return 1 + a * noise(X / .022, seed) + a * .7 * noise(X / .007, seed + 1) + a * .45 * noise(X / .0026, seed + 2)


def head(X, p, crease):
    """X: rest points in head space. crease: how far a wrinkle pushed in (metres)."""
    f = p.face; m = face.marks(f); k = p.seed; base = np.array(TONE[k]); C = np.repeat(base[None], len(X), 0); ax = np.abs(X); red = .9 * g_(ax, (.040, .068, -.018), (.018, .03, .018)) + .50 * g_(X, m["nose"], (.013, .02, .013)) + .55 * g_(X, (0, .09, -.084), .016) + .9 * ss(.066, .076, ax[:, 0]) * (X[:, 1] < .02) * (np.abs(X[:, 2]) < .04); pale = base.mean(); red = red[:, None] * (.35 + .65 * min(1, pale / .3)); C = C * (1 - red) + C * np.array([1.12, .76, .72]) * red
    e = np.exp(-(((ax - np.array([m["eye"][0], .078, .0165])) / (.021, .025, .0125)) ** 2).sum(1)); C *= (1 - .24 * e)[:, None] * np.array([1.02, 1, 1.02]); C *= (1 - np.clip(crease / .0014, 0, 1) * .26)[:, None]
    rim = np.abs(np.hypot((ax[:, 0] - m["eye"][0]) / m["half"], (X[:, 2] - m["eye"][2] - .0004) / (m["open"] + .0015)) - 1.0); lid = np.exp(-(rim / .16) ** 2) * (X[:, 1] > .064) * np.where(X[:, 2] > m["eye"][2], 1., .45); C *= (1 - .62 * lid)[:, None]
    u = np.clip(X[:, 0] / m["mw"], -1.3, 1.3); line = m["mz"] + m["mc"] * u * u; t = np.maximum(0, 1 - np.minimum(1, np.abs(u) / 1.02) ** 2) ** .55; old = min(1, max(0, (p.age - 45) / 40)); L = f["lips"] * (1 + .12 * f["female"]) * (1 - .38 * old) * (1 - .15 * f["smile"]); up = (.0078 * L + .0006 * np.exp(-((np.abs(u) - .2) / .14) ** 2)) * t + m["gap"] + .0006; lo = .0100 * L * t + m["gap"] + .0006; dz = X[:, 2] - line; q = np.where(dz > 0, dz / up, -dz / lo); lip = ss(1.12, .86, q) * (np.abs(u) < 1.02) * (X[:, 1] > .068); C = C * (1 - lip)[:, None] + np.array(LIP[k]) * lip[:, None] * np.where(dz > 0, .86, 1.0)[:, None]
    deep = ss(m["my"] - .012, m["my"] - .022, X[:, 1] + m["mb"] * u * u) * (np.abs(X[:, 0]) < .030) * (np.abs(X[:, 2] - m["mz"]) < .016); C = C * (1 - deep)[:, None] + np.array([.13, .022, .020]) * deep[:, None]
    if k in (4, 8, 7) :                                                              # shadow of a shaved beard
        b = ss(-.020, -.040, X[:, 2] + .25 * ax[:, 0] - .010) * ss(-.010, .020, X[:, 1]) * ss(-.125, -.105, X[:, 2]) * (1 - lip); b = b * {4: .30, 8: .16, 7: .10}[k] * (1 + .5 * noise(X / .0016, 77)); C = C * (1 - b[:, None] * np.array([.75, .62, .50]))
    if k == 8:
        fr = ss(.52, .70, noise(X / .0034, 31) * .7 + .5 * noise(X / .0016, 32)) * np.clip(red[:, 0] * 1.4 + .35 * ss(.02, .06, X[:, 1]), 0, 1); C = C * (1 - fr[:, None] * np.array([.30, .48, .60]))
    if old > .3:
        sp = ss(.55, .72, noise(X / .0075, 41) * .8 + .35 * noise(X / .003, 42)) * .5 * old * (X[:, 2] > -.03); C = C * (1 - sp[:, None] * np.array([.35, .45, .5]))
    sc = ss(-.004, .006, _edge(X)); return C * patchy(X, k)[:, None], lip, sc


def _edge(X):
    from hair import edge
    return edge(X)


def limb(X, p, extra=None):
    """X: rest points in the world."""
    base = np.array(TONE[p.seed]); C = np.repeat(base[None], len(X), 0); u = p.u; C *= (1 + .10 * noise(X / .06, p.seed + 7))[:, None]; pale = base.mean()
    for S in "RL":
        d = p.J["hand" + S] - p.J["fore" + S]; d = d / np.linalg.norm(d); q = (X - p.J["hand" + S]) / p.hand; up = p.inhand(S, (0, 0, 1)) - p.inhand(S, (0, 0, 0)); up = up / np.linalg.norm(up); a, w, h = q @ d, q[:, 1], q @ up; on = (np.linalg.norm(q, axis=1) < .24) * ss(-.045, .012, a + .010 * noise(X / .010, 9))
        palm = on * ss(-.001, -.008, h + .12 * np.maximum(0, a - .09)); C = np.where(palm[:, None] > 0, C * (1 - palm)[:, None] + (C * .45 + np.array([.46, .25, .18]) * (.35 + .65 * min(1, pale / .25))) * palm[:, None], C)
        for i in range(5):
            for j in range(3):
                r = np.linalg.norm(X - p.J[f"f{i}{'abc'[j]}{S}"] - up * .007 * p.hand, axis=1) / p.hand; k = np.exp(-(r / .0095) ** 2) * .30; C *= 1 - k[:, None] * np.array([.35, .60, .60])
        for i in range(5):                                                         # nails
            c, e, W = nail(p, S, i); on = nailmask(X, c, e, W); C = C * (1 - on)[:, None] + (C * .35 + np.array([.55, .33, .27]) * (.45 + .55 * min(1, pale / .25))) * on[:, None]
        r = np.linalg.norm(X - p.J["fore" + S] + (0, .03 * u, 0), axis=1); C *= (1 - .18 * np.exp(-(r / (.035 * u)) ** 2))[:, None]
        z = X[:, 2]; foot = (z < p.J["foot" + S][2] + .02 * u); sole = foot * ss(.010 * u, .002 * u, z); C *= (1 - .15 * foot)[:, None]; C = C * (1 - sole)[:, None] + (C * .5 + np.array([.36, .21, .15]) * .5) * sole[:, None]
    return C * patchy(X, p.seed, .075)[:, None]


def nail(p, S, i):
    import body
    J = [p.inhand(S, q) for q in body.fingers(i)]; ax = J[3] - J[2]; L = np.linalg.norm(ax); ax = ax / L; up = p.inhand(S, (0, 0, 1)) - p.inhand(S, (0, 0, 0)); up = up / np.linalg.norm(up)
    if i == 0:
        w0 = np.cross(ax, up); up = up * .55 + np.array([0, 1., 0]) * .8
    up = up - ax * (up @ ax); up /= np.linalg.norm(up); w = np.cross(ax, up); size = np.array([[.0062, .0076], [.0050, .0063], [.0054, .0067], [.0050, .0062], [.0041, .0050]][i]) * p.hand * (1 - .04 * p.fem); return J[2] + ax * L * .98 + up * .0052 * p.hand, (w, ax, up), size


def nailmask(X, c, e, size):
    q = X - c; a, b, h = q @ e[0], q @ e[1], q @ e[2]; r = (np.abs(a) / size[0]) ** 3 + (np.abs(b) / size[1]) ** 3; return ss(1.15, .85, r) * (h > -.004 * size[0] / .005)


def relief(X, N, p):
    """Moves points of arms, hands and feet along the normal: nails, creases over the joints, veins on old hands."""
    D = np.zeros(len(X)); old = min(1, max(0, (p.age - 40) / 35))
    for S in "RL":
        up = p.inhand(S, (0, 0, 1)) - p.inhand(S, (0, 0, 0)); up /= np.linalg.norm(up); d = p.J["hand" + S] - p.J["fore" + S]; d /= np.linalg.norm(d)
        for i in range(5):
            c, e, W = nail(p, S, i); D += .00035 * nailmask(X, c, e, W * .98) - .00045 * np.maximum(0, nailmask(X, c, e, W * 1.22) - nailmask(X, c, e, W * 1.02))
            for j in (1, 2):
                q = X - p.J[f"f{i}{'abc'[j]}{S}"]; a, h, r = q @ d, q @ up, np.linalg.norm(q, axis=1); near = np.exp(-(r / (.012 * p.hand)) ** 4)
                for o in (-.0032, 0, .0032):
                    D -= near * (.00022 + .0004 * old) * np.exp(-((a - o * p.hand) / (.0008 * p.hand)) ** 2) * np.where(h > 0, 1., .7 if abs(o) < 1e-6 else 0)
        q = (X - p.J["hand" + S]) / p.hand; a, w, h = q @ d, q[:, 1], q @ up; back = ss(.002, .006, h) * ss(-.09, .0, a) * ss(.098, .075, a) * (np.linalg.norm(q, axis=1) < .16)
        v = np.stack([a / .020, w / .0085 + .8 * noise(q / .03, 5), h * 0], 1); vein = np.exp(-(noise(v, p.seed + 50) / .10) ** 2); D += back * vein * (.0002 + .0010 * old + .0004 * (p.fem < .5)) * p.hand; D += back * .00025 * old * noise(q / .0035, 9)
    return D
