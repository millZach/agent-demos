"""58 to 63.3 s: the stranger's arms, hands and head go with the beat (one side per beat), each part a little later than the one before it, and the hands open and close.
On top of the sway man.py gave him. Turns of whole parts round their joints, no simulation. Called at the end of sleeve.py:  dance(D, W, inner); tempo(D)   D = the arrays of man_late.npz, W = bones at D["T"].
Everything up to dance() lives in the time of the bake (137 beats a minute); tempo() then stretches body, cloth and head together to the beat of the music (clock.MUSIC)"""
import sys
sys.path[:0] = ["/root/work/wideopen/src"]
import numpy as np
import clock
from man import IX, MAN, smoothv, grid

SWING = dict(arm=11., fore=12.5, hand=17.)                                   # degrees to either side
rad = np.radians


def turn(X, piv, ax, ang):
    """every point (f, n, 3) round the line through piv (f, 3) along ax (f, 3) by its own angle (f, n)"""
    q = X - piv[:, None]; c, s = np.cos(ang)[..., None], np.sin(ang)[..., None]; a = np.broadcast_to(ax[:, None], q.shape); return piv[:, None] + q * c + np.cross(a, q) * s + a * (q * a).sum(2, keepdims=True) * (1 - c)


def fingers(Q, R, S, grip):
    """Q = hand in its own space, R = at rest: the four fingers bend at knuckle and middle joint. grip 0 open to 1"""
    J = lambda n: np.asarray(MAN.J[n + S], float); w = J("hand"); d = J("f2a") - w; d /= np.linalg.norm(d); y = np.array([0, 1., 0]); y = y - d * (y @ d); y /= np.linalg.norm(y); n = np.cross(d, y); n *= -np.sign(n[2]); axis = np.cross(d, n); best = np.full(len(R), 9.); wa, wb, pa, pb = np.zeros(len(R)), np.zeros(len(R)), np.zeros_like(R), np.zeros_like(R)
    for i in range(1, 5):
        a, m, c = [J(f"f{i}{q}") for q in "abc"]; g = (c - a) / np.linalg.norm(c - a); o = R - a; s = o @ g; r = np.linalg.norm(o - np.maximum(s, 0)[:, None] * g, axis=1); u = r < best; best = np.where(u, r, best); wa = np.where(u, smoothv(-.010, .012, s), wa); wb = np.where(u, smoothv(-.006, .008, s - np.linalg.norm(m - a)), wb); pa[u], pb[u] = a, m
    thumb = smoothv(.050, .043, (R - w) @ y)

    def bend(Q, P, ang):
        q = Q - P[None]; c, s = np.cos(ang)[..., None], np.sin(ang)[..., None]; return P[None] + q * c + np.cross(axis, q) * s + axis * (q @ axis)[..., None] * (1 - c)
    return bend(bend(Q, pb, rad(36.) * grip[:, None] * (wb * thumb)[None]), pa, rad(24.) * grip[:, None] * (wa * thumb)[None])


def dance(D, W, inner):
    """inner: from this point on a sleeve is its inside, which lies on the arm"""
    T, T6 = D["T"], D["T6"]; env = lambda t: np.array([clock.smoother(57.75, 58.45, x) * (1 - clock.smoother(62.65, 63.35, x)) for x in t]); b = lambda t, late: np.sin(np.pi * np.array([grid(x - late) for x in t])); bar2 = 2 * np.pi / (8 * clock.BEAT); k = env(T); slow = np.sin(bar2 * (T - 58.)); at = lambda bone, p: np.einsum("fij,j->fi", W[:, IX[bone], :3, :3], np.asarray(p, float)) + W[:, IX[bone], :3, 3]
    f = np.einsum("fij,j->fi", W[:, IX["chest"], :3, :3], np.array([0, 1., 0])); f /= np.linalg.norm(f, axis=1, keepdims=True)                                     # the way he faces; + round it is towards his right
    for S, x in (("R", 1.), ("L", -1.)):
        js, je, jw = MAN.J["arm" + S], MAN.J["fore" + S], MAN.J["hand" + S]; dn = (jw - je) / np.linalg.norm(jw - je); Js, Je, Jw = at("arm" + S, js), at("fore" + S, je), at("hand" + S, jw)
        aa = rad(k * (SWING["arm"] * b(T, .07) + x * 5.0 * slow)); af = rad(k * (SWING["fore"] * b(T, .15) - x * 4.0 * slow)); ah = rad(k * SWING["hand"] * b(T, .24)); grip = k * (.5 - .5 * np.cos(np.pi * (np.array([grid(v) for v in T]) + (.5 if S == "R" else 1.2)))) ** 1.3
        for n in ("hand" + S, "arm" + S, "sleeve" + S):
            X = D[n + "_x"].astype(np.float64) * 1e-4; R = D[n + "_r"].astype(float); wF = wH = np.zeros(len(R))
            if n[:4] == "hand":
                H = W[:, IX["hand" + S]]; X = np.einsum("fij,fnj->fni", H[:, :3, :3], fingers(np.einsum("fji,fnj->fni", H[:, :3, :3], X - H[:, None, :3, 3]), R, S, grip)) + H[:, None, :3, 3]
            if n[:6] == "sleeve":
                wS = np.where(np.arange(len(R)) >= inner, 1., smoothv(.0, .55, np.clip((1.47 - R[:, 2]) / .165, 0, 1)))
            else:
                wS, wF, wH = np.ones(len(R)), smoothv(-.030, .034, (R - je) @ dn), smoothv(-.014, .026, (R - jw) @ dn)
            if wH.any():
                X = turn(X, Jw, f, ah[:, None] * wH[None])
            if wF.any():
                X = turn(X, Je, f, af[:, None] * wF[None])
            X = turn(X, Js, f, aa[:, None] * wS[None]); D[n + "_x"] = np.clip(np.round(X * 1e4), -32767, 32767).astype(np.int16)
    # the head tips to the other side and nods on the beat, round a point in the neck
    k6 = env(T6); roll = rad(k6 * (-6.0 * b(T6, .11) + 2.0 * np.sin(bar2 * (T6 - 58.) + 1.))); nod = rad(k6 * 3.2 * np.cos(2 * np.pi * np.array([grid(v - .06) for v in T6]))); p = np.array([0, -.075, -.085])
    for part, w in (("head", 1.), ("neck", .4)):
        A = D[part].copy()
        for i in np.flatnonzero(k6 > 1e-4):
            c, s, e, g = np.cos(w * roll[i]), np.sin(w * roll[i]), np.cos(w * nod[i]), np.sin(w * nod[i]); Q = np.eye(4); Q[:3, :3] = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]) @ np.array([[1, 0, 0], [0, e, -g], [0, g, e]]); Q[:3, 3] = p - Q[:3, :3] @ p; A[i] = A[i] @ Q
        D[part] = A
    H = D["handR_x"].astype(np.float32).mean(1) * 1e-4; i = (T > 58.4) & (T < 62.6); print("dance: his right hand travels", np.round(np.ptp(H[i], 0), 2), "m", flush=True)


LOCK, FREE = 62.6, 63.6                                                     # up to LOCK he is on the beat; from FREE on (he sits down) film time and time of the bake are the same


def when(t):
    """which moment of the bake is shown at film time t"""
    r = clock.BEAT / clock.MUSIC; n = round(LOCK * (1 - r) / (2 * clock.BEAT)); s = lambda x: x * r + n * 2 * clock.BEAT; t = np.asarray(t, float); h = FREE - LOCK; u = np.clip((t - LOCK) / h, 0, 1); a = s(LOCK); mid = (2 * u ** 3 - 3 * u ** 2 + 1) * a + (u ** 3 - 2 * u ** 2 + u) * h * r + (3 * u ** 2 - 2 * u ** 3) * FREE + (u ** 3 - u ** 2) * h
    return np.where(t <= LOCK, s(t), np.where(t >= FREE, t, mid))


def tempo(D):
    """body, cloth, hands and head at the beat of the music"""
    def at(X, T, rate):
        u = np.clip((when(T) - T[0]) * rate, 0, len(T) - 1.000001); i = np.minimum(u.astype(int), len(T) - 2); f = (u - i).astype(np.float32); out = np.empty(X.shape, np.float32 if X.dtype == np.int16 else np.float64); W = [-.5 * f + f ** 2 - .5 * f ** 3, 1 - 2.5 * f ** 2 + 1.5 * f ** 3, .5 * f + 2 * f ** 2 - 1.5 * f ** 3, -.5 * f ** 2 + .5 * f ** 3]
        for j in range(len(T)):
            out[j] = sum(W[k][j] * X[min(max(i[j] + k - 1, 0), len(T) - 1)].astype(out.dtype) for k in range(4))
        return np.clip(np.round(out), -32767, 32767).astype(np.int16) if X.dtype == np.int16 else out
    w = when(D["T"]); assert w[0] >= D["T"][0] and (np.diff(w) > 0).all()
    for n in [n for n in D if n.endswith("_x")]:
        D[n] = at(D[n], D["T"], 30.)
    for n in ("head", "neck", "chest"):
        D[n] = at(D[n], D["T6"], 60.)
    x = D["chest"][:, 0, 3]; T = D["T6"]; on = (T > 58.3) & (T < 62.5); q = x[on] - np.polyval(np.polyfit(T[on], x[on], 2), T[on]); P = {b: round(float(abs(np.mean(q * np.exp(-1j * np.pi * T[on] * b / 60)) * 2) * 1000), 1) for b in (92, 102.75, 114, 125, 137)}; print("tempo: shows the bake from", round(float(w[0]), 2), "s on; sway of the chest in mm at so many beats a minute", P, flush=True)
