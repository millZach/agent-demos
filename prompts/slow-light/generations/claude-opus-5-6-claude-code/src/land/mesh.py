"""Turns the shape of the land into meshes for Blender, one point per picture pixel seen from the ledge. System Python.
  python land/mesh.py --px 1.0 [far] [near] [pillars] [rest]      writes tex/mesh_<name>_<px>.npz
px 1.0 is for the finished 1920-wide picture, 2.5 for quick looks."""
import argparse, math, sys, time
import numpy as np
from scipy.ndimage import gaussian_filter1d, gaussian_filter
import shape as S, noise as N, world, keep, thin
fbm, fbm3, smooth, FLOOR = N.fbm2, N.fbm3, S.smooth, S.FLOOR; ROOT = S.ROOT; F = 960.0
BONE, ASH, PLUM, RUST, PALE = (np.array(c) for c in ((.47, .385, .295), (.35, .315, .285), (.070, .056, .062), (.29, .150, .092), (.56, .49, .41))); SLATE, OCHRE = np.array((.200, .172, .168)), np.array((.43, .300, .190)); KIND = np.array([BONE, ASH, PLUM, RUST, PALE, SLATE, OCHRE]); WET = np.array([.40, .36, .33])
def mix(a, b, t): t = np.asarray(t)[..., None]; return a * (1 - t) + b * t
def normals(P):
    """Normals of a grid of points (rows, cols, 3)."""
    a, b = np.gradient(P, axis=0), np.gradient(P, axis=1); n = np.cross(b, a); n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9; return np.where(n[..., 2:3] < -.3, -n, n)
def rock(x, y, k, seed=0):
    """Colour and bulge of the bed at raw rock height k, with beds that swell, thin out and stain."""
    k = np.clip(k + .7 * fbm(x, y, 70., 4, 201) + .22 * fbm(x, y, 9., 3, 202), 0, S.TOP - 1); i = np.clip(np.searchsorted(S.RZ, k) - 1, 0, len(S.RK) - 1); f = (k - S.RZ[i]) / np.maximum(S.RZ[i + 1] - S.RZ[i], 1e-3); return KIND[S.RK[i]], S.RU[i], S.RF[i], f, i
def cold(x, y, th):
    """How much of last night's frost still lies in the open, by the height of the sun seen there."""
    return smooth((8.5 - th + 4 * fbm(x, y, 120., 4, 231) + 2.5 * fbm(x, y, 14., 3, 232)) / 5)
def damp(th): return smooth((th - 5) / 6) * smooth((20 - th) / 7) * .55
def dress(P, n, d):
    """Colour of every point of the land. Returns rgb, frost, wet."""
    x, y, z = P[..., 0], P[..., 1], P[..., 2]; r = np.hypot(x, y); k = z - FLOOR + d["dip"]; col, push, face, f, i = rock(x, y, k); nz = n[..., 2]; calm = smooth((r - 14) / 8) * smooth((150 - r) / 20) if y.min() < 60 and P.shape[0] > 40 else 0.0; nz = nz * (1 - calm) + gaussian_filter(nz, (1.5, 7.0)) * calm if np.ndim(calm) else nz; steep = smooth((.86 - nz) / .22); Q = P.reshape(-1, 3)
    streak = fbm3(Q, 7., 4, 211, .55, .10).reshape(x.shape); blot = fbm(x, y + z, 26., 5, 212); fine = fbm3(Q, 2.6, 4, 213, .6, 1.0).reshape(x.shape)
    cliff = col * (1 + .16 * blot + .20 * fine)[..., None]; cliff = mix(cliff, PLUM * 1.5, smooth((streak - .10) / .45) * .55); cliff = mix(cliff, RUST, smooth((-streak - .18) / .4) * .35)
    clay = BONE * (1 + .10 * fbm(x, y, 40., 5, 221) + .08 * fbm(x, y, 5., 4, 222))[..., None]; clay = mix(clay, ASH, smooth((fbm(x, y, 130., 4, 223) - .05) / .4) * .55); clay = mix(clay, col * 1.0, .30)
    if np.ndim(calm): cliff = mix(cliff, clay * np.array([.60, .56, .54]) * (1 + .22 * streak + .15 * fine)[..., None], calm * smooth((3.6 - k) / 1.2) * .92)      # low banks are cut into the same clay
    w = N.worley2(x + 1.6 * fbm(x, y, 9., 3, 224), y + 1.6 * fbm(x, y, 9., 3, 225), 9.5, 226, .85); edge = (w[..., 1] - w[..., 0]) / 2; ring = smooth((1.55 - edge) / .9) * smooth((.55 + fbm(x, y, 60., 3, 227)) / .35); stones = np.array([.115, .098, .092]); spk = fbm(x, y, 1.6, 2, 228) * np.clip(260 / np.maximum(r, 1), .15, 1)
    loose = smooth(d["scree"] / .4); top = mix(clay, stones * 1.3, np.clip(ring * (.62 + .9 * spk), 0, .92) * (1 - loose) * (r > 70)); heap = mix(mix(BONE * .92, ASH * .85, .5 + .5 * blot), col, .25) * (1 + .22 * fine + .18 * fbm(x, y, 3.5, 3, 229))[..., None]; v = np.clip(S.streak_at(x, y) + .30 * fine + .22 * fbm(x, y, 5.5, 5, 230, .62), 0, 1); heap = mix(heap, heap * np.array([.42, .38, .39]), smooth((v - .55) / .40) * .75); heap = mix(heap, RUST * 1.25, smooth((.40 - v) / .40) * .30); lump = N.blocks2(x, y, 1.5, 238, .95, .5, .85); heap = heap * (1 + .55 * (lump[..., 2] - .5) * (1 - .5 * smooth((r - 300) / 300)))[..., None] * (1 - .5 * np.exp(-lump[..., 3] / .10) * (1 - smooth((r - 160) / 160)))[..., None]; top = mix(top, heap, loose)
    bare = 1 - smooth(d["drawn"] / 1.5) * (r > 60) if "drawn" in d else 1.0; foot = np.max([smooth((k - lo + 6) / 2) * (k < lo + 1.5) for _, _, lo, hi in S.WALLS if hi - lo > 10], 0) * (r > 60); bare = bare * (1 - .85 * foot); c = mix(top, cliff, steep * (1 - loose * .8) * bare); th = world.seen_sun(P.reshape(-1, 3)).reshape(x.shape); cold = smooth((9.5 - th + 5 * fbm(x, y, 120., 4, 231) + 2.5 * fbm(x, y, 14., 3, 232)) / 6); frost = cold * smooth((n[..., 2] - .30 + .20 * fine) / .30) * (.94 - .25 * ring); c = mix(c, c * .55, smooth((th - 6) / 6) * smooth((19 - th) / 6) * .55 * (1 - steep * .5))      # the thaw leaves the ground wet
    wet = smooth((d["riverw"] + 5.5 - d["river"]) / 3.0) * (r < 178) * .85; c = mix(c, c * WET, wet)
    if y.min() < 160: fl = (d["ledge"] < -.2) * smooth((d["river"] - d["riverw"] + 1) / 3); tr = S.trail(x, y) * fl * (.62 + .5 * fbm(x, y, .7, 4, 236)); pr = S.prints(x, y)[..., 1] * fl; dk = np.clip(np.maximum(tr * .75, pr), 0, 1); c = mix(c, c * WET * .92, dk); wet = np.maximum(wet, .55 * dk)
    return np.clip(c, .01, .85), frost, wet
def spikes(z, px, tall=1.0):
    """Takes out thin upright splinters, where one column of points stands on a step and its neighbours do not."""
    from scipy.ndimage import grey_opening
    for w in (3, 2 * int(3 / px) + 3): o = grey_opening(z, size=(1, w)); z = np.where(z - o > tall, o, z)
    return z
def even(G, smear, px):
    """Where the rows of all distances jump sideways from one column to the next, the ground between them would be smeared into an upright streak: blend those columns into their neighbours."""
    from scipy.ndimage import maximum_filter1d
    L = np.log(G); jump = np.median(np.abs(np.diff(L, axis=1)), 0); jump = np.append(jump, jump[-1]); k = maximum_filter1d((jump > max(.006, 5 * np.median(jump))).astype(float), int(2 * smear * 3 / px) + 1, mode="nearest"); k = gaussian_filter1d(k, smear, mode="nearest"); print(f"   rows evened out over {(k > .1).mean() * 100:.0f} % of the width", flush=True); return np.exp(L * (1 - k) + gaussian_filter1d(L, smear * 3 / px, axis=1, mode="nearest") * k)
def together(a, rr, H=8.8):
    """The same rows for all directions. Rows that slide against each other from one column to the next skew the faces, and fine relief on skewed faces turns into upright strokes, which show as soon as we stand on the floor.
    How close they lie comes from both views, down from the ledge (H above the floor) and along the floor; only near a step they move together a little. Gives the running sum of rows for every direction."""
    dr = np.gradient(rr); d = np.maximum(rr - 29.5, 3.0); W = 1 / np.minimum((rr ** 2 + H * H) / (H * F), np.maximum((d * d + 7.6) / (2.75 * F), 2.6 * rr / F)) * dr; C = np.cumsum(W); print(f"   rows wanted for both views: {C[-1]:.0f}", flush=True)
    a = gaussian_filter(a, (4, 5), mode="nearest"); a = np.vstack([a[:1], a]); g = lambda v, n: gaussian_filter1d(v, n, axis=0, mode="nearest"); near_step = np.clip(a / (g(a, 190) + 1e-9), .5, 4) ** .7; c = np.cumsum(W[:, None] * near_step, 0); c *= C[-1] / c[-1]; c -= g(c - C[:, None], 300); c = np.maximum.accumulate(c, 0); c -= c[0]; return c / c[-1] + np.linspace(0, 1e-9, len(rr))[:, None]
def polar(r0, r1, az0, az1, px, rows, keep=1.0, seam=0, back=None, hf=None, smear=0, one=False):
    """Grid of points around the eye: columns are directions, rows walk outwards with even steps on the picture."""
    az = np.arange(math.radians(az0), math.radians(az1), px / F); few = az[::max(1, int(3 / px))]; m = 4600; rr = np.geomspace(r0, r1, m); A, R = np.meshgrid(few, rr); z = (hf(np.sin(A) * R, np.cos(A) * R) if hf else S.height(np.sin(A) * R, np.cos(A) * R, back=back)) - world.EYE[2]
    dr, dz = np.diff(R, axis=0), np.diff(z, axis=0); D = np.hypot(R, z)[1:]; e = np.arctan2(z, R)[1:]; seen = e >= np.maximum.accumulate(np.vstack([np.full((1, e.shape[1]), -9), e[:-1]]), 0) - .0012; a = np.abs(dz * R[1:] - dr * z[1:]) / D ** 2 * F + .03 * np.hypot(dr, dz) / D * F; w = np.where(seen, a, a * .10)
    w = gaussian_filter(w, (3, 2.2), mode="nearest"); c = np.vstack([np.zeros((1, w.shape[1])), np.cumsum(w, 0)]); print(f"   seen {np.median((a * seen).sum(0)):.0f}, path on the picture: middle {np.median(c[-1]):.0f}, most {c[-1].max():.0f} pixels for {rows} rows", flush=True); c = together(a, rr) if one else c / c[-1]
    u = np.linspace(0, 1, rows); G = np.stack([np.interp(u, c[:, j], rr) for j in range(len(few))], 1); G = even(G, smear, px) if smear else G; fr = np.interp(az, few, np.arange(len(few))); j0 = np.minimum(fr.astype(int), len(few) - 2); t = fr - j0; Rf = G[:, j0] * (1 - t) + G[:, j0 + 1] * t; A = np.broadcast_to(az, Rf.shape); return np.sin(A) * Rf, np.cos(A) * Rf
def save(name, px, P, c, frost, wet, **more):
    if name == "ledge":                                                                       # large squares on flat plates, every point kept at cracks and edges, see land/light.py
        import light; P, c, frost, wet, more = P[::-1], c[::-1], frost[::-1], wet[::-1], {k: v[::-1] for k, v in more.items()}; E, _ = thin.way(); way = np.full(P.shape[:2], 99., "f4")
        for e in (E if E is not None else np.array([[0, 0, 2.8]])): way = np.minimum(way, np.hypot(P[..., 0] - e[0], P[..., 1] - e[1]) if e[2] > 1.2 else 99.)
        sharp = thin.sharp(P) * (1 - .62 * smooth((way - 5) / 2.5)); d = light.squares(P, dict(col=c, frost=frost, wet=wet, **more), sharp, 1_450_000 / px ** 2); f = ROOT / "tex" / f"mesh_{name}_{px:g}.npz"; keep.savez(f, **d); print(f"{f.name}: {len(d['co'])} points, {len(d['quad'])} faces, {f.stat().st_size / 2**20:.0f} MB", flush=True); return
    if name != "rest": n = P.shape[0] * P.shape[1]; i, j = thin.grid(P); g = np.ix_(i, j); P, c, frost, wet, more = P[g], c[g], frost[g], wet[g], {k: v[g] for k, v in more.items()}; print(f"   the film sees {len(i) * len(j) / n * 100:.0f} % of {name}", flush=True)
    f = ROOT / "tex" / f"mesh_{name}_{px:g}.npz"; keep.savez(f, co=P.astype("f4"), col=c.astype("f4"), frost=frost.astype("f4"), wet=wet.astype("f4"), **more); print(f"{f.name}: {P.shape[0]} x {P.shape[1]} points, {f.stat().st_size / 2**20:.0f} MB", flush=True)
def push(P, d, amount=1.0):
    """Hard beds bulge, soft seams are eaten back: slide cliff points along the way the cliff faces."""
    n = normals(P); k = P[..., 2] - FLOOR + d["dip"]; _, u, face, f, i = rock(P[..., 0], P[..., 1], k); h = n[..., :2]; l = np.linalg.norm(h, axis=-1, keepdims=True); h = h / np.maximum(l, 1e-6); s = smooth((l[..., 0] - .75) / .2) * (d["scree"] < .3); Q = P.reshape(-1, 3); rough = fbm3(Q, 5., 5, 241, .55, 1.6).reshape(u.shape); r = np.hypot(P[..., 0], P[..., 1])
    a = s * amount * (u * (1 + .5 * rough) + .45 * rough * np.clip(r / 300, .3, 1.6)); P = P.copy(); P[..., :2] += h * a[..., None]; return P
def far(px):
    x, y = polar(100, 3350, -64, 64, px, int(800 / px), back=1.0, smear=5); z, d = S.height(x, y, True, back=1.0); z = spikes(z, px); P = np.stack([x, y, z], -1); n = normals(P); save("far", px, P, *dress(P, n, d))
def rubble(x, y, d):
    """Where stones collect: ring borders on level ground, river bars, the foot of walls."""
    w = N.worley2(x + 1.6 * fbm(x, y, 9., 3, 224), y + 1.6 * fbm(x, y, 9., 3, 225), 9.5, 226, .85); edge = (w[..., 1] - w[..., 0]) / 2; ring = smooth((1.5 - edge) / 1.1) * smooth((.62 + fbm(x, y, 40., 3, 227)) / .4); s = d["ledge"]; floor = smooth((-s - .3) / .5)
    bar = smooth((d["riverw"] + 6 - d["river"]) / 4); foot = smooth((4.5 + s) / 4) * floor; ring = ring * (1 - .9 * S.trail(x, y)); return np.clip(floor * np.maximum(np.maximum(ring, bar * .9), foot) + (1 - floor) * .10 * smooth((fbm(x, y, 2.6, 4, 233) - .1) / .3), 0, 1), edge
def ground(name, x, y, px):
    z, d = S.height(x, y, True, back=2.0); P = np.stack([x, y, z], -1); n = normals(P); c, fr, wet = dress(P, n, d); rb, _ = rubble(x, y, d); r = np.hypot(x - 4, y - 35) - S.pool_r(x, y); damp = smooth((1.6 - np.abs(r)) / 1.4) * .9; s = d["ledge"]; c = mix(c, BONE * .92, smooth((3.6 - np.hypot(r, 0)) / .6) * (s < 0)); wet = np.maximum(wet, damp); b, _, chip, gone = S.lip_rock(x, y, s, True); bare = np.where(s > .2, b, 0); top = s > 0; _, deep, tone, silt, rim = S.clay(x, y); deep = deep * (1 - b)
    t = (1 + .13 * tone + .11 * fbm(x, y, 1.3, 4, 241) + .10 * rim)[..., None]; k = c * t; k = mix(k, PALE * 1.02, np.clip(silt * .45 + smooth((fbm(x, y, 6.5, 5, 242) - .06) / .16) * .35, 0, .7)); k = mix(k, k * np.array([.66, .62, .60]), smooth((fbm(x, y, 9.5, 5, 243) - .10) / .14) * .6); k = mix(k, k * np.array([.20, .17, .15]), deep * .92); k = mix(k, RUST * 1.3, smooth((fbm(x, y, 14., 4, 244) - .20) / .2) * .30); c = np.where(top[..., None], np.clip(k, .01, .85), c)
    save(name, px, P, c, fr, wet, rubble=rb.astype("f4"), bare=bare.astype("f4"), chip=(chip * bare).astype("f4"), own=top.astype("f4"))
def near(px): x, y = polar(6.5, 118, -72, 72, px, int(1050 / px), one=True); ground("near", x, y, px)
def ledge(px):
    """The clay at our feet, finer than the rest because it fills the bottom of the picture."""
    st = .62 * px / F; e0, e1 = math.atan2(2.8, 14.5), math.radians(54); az = np.linspace(math.radians(-60), math.radians(60), int(2 * math.radians(60) / st / 9) * 9 + 1); el = np.linspace(e0, e1, int((e1 - e0) / st / 9) * 9 + 1)[::-1]; A, E = np.meshgrid(az, el); R = 2.8 / np.tan(E); ground("ledge", np.sin(A) * R, np.cos(A) * R, px)
def rest(px):
    """Rough land beside and behind us, only for shadows and bounced light."""
    a = np.radians(np.linspace(62, 298, 900)); r = np.geomspace(1.15, 3300, 190); A, R = np.meshgrid(a, r); x, y = np.sin(A) * R, np.cos(A) * R; z = S.height(x, y); rim = S.rim(x, y); z = np.where(R > 60, np.maximum(z, .8) * 1.0, z); z = np.where(rim > 2, np.maximum(z, rim), z); P = np.stack([x, y, z], -1); save("rest", px, P, np.broadcast_to(BONE, P.shape), np.zeros(x.shape), np.zeros(x.shape))
def pillar(px, X, Y, top, R, sd):
    """A stack of drums: the same beds as the cliffs, soft ones eaten to a waist."""
    d = math.hypot(X, Y); base = float(S.height(np.array([X]), np.array([Y]), loose=False)[0]) - 6; step = max(d / F * px, .05); nz, na = int((top + FLOOR - base) / step), int(2 * math.pi * R * 1.25 / step); zz = np.linspace(base, top + FLOOR, nz); a = np.linspace(0, 2 * math.pi, na, endpoint=False); A, Z = np.meshgrid(a, zz); k = Z - FLOOR; q = np.random.default_rng(sd)
    lean = np.array([q.uniform(-.05, .05), q.uniform(-.05, .03)]); u = (Z - base) / (top + FLOOR - base); cx, cy = X + lean[0] * (Z - base) + .10 * R * fbm(Z, 0 * Z + sd * 9.1, 45., 2, 261), Y + lean[1] * (Z - base) + .10 * R * fbm(Z, 0 * Z + sd * 5.3, 45., 2, 262)
    out = 1 + .20 * fbm(np.cos(A) * 1.3 + sd * 7, np.sin(A) * 1.3, 1.5, 3, 263); px0, py0 = X + np.cos(A) * R * out, Y + np.sin(A) * R * out; _, U, face, f, i = rock(px0 * 0 + X + 3 * np.cos(A), py0 * 0 + Y + 3 * np.sin(A), k); drum = q.uniform(-.10, .10, len(S.RK) + 1); hard = np.array([1.0, .93, .74, .66, 1.05])[S.RK[i]] + drum[i] * (S.RF[i] > 0)
    hard = gaussian_filter1d(hard, .28 / (step), axis=0, mode="nearest"); taper = 1.10 - .30 * u + .25 * np.exp(-u * 9); round_ = np.sqrt(np.clip(1 - ((np.clip(u, .965, 1) - .965) / .035) ** 2, 0, 1)); P = np.stack([px0, py0, Z], -1); L = R * .55; c = N.blocks2(A * R + 60 * sd + .35 * Z, Z, L, 264, .9, .15, .8); jag = (c[..., 2] - .5) * .16 + .10 * smooth(c[..., 3] / (.10 * L)) - .10; rough = fbm3(P.reshape(-1, 3), R * .5, 6, 265, .55, 1.3).reshape(A.shape) * .16
    rad = R * out * taper * (hard + jag + rough) * (.25 + .75 * round_); P = np.stack([cx + np.cos(A) * rad, cy + np.sin(A) * rad, Z], -1); n = normals(np.concatenate([P[:, -1:], P, P[:, :1]], 1))[:, 1:-1]; n = np.where((n[..., 0] * np.cos(A) + n[..., 1] * np.sin(A))[..., None] < -.2, -n, n); return P, n
def pillars(px):
    out = {}
    for j, (X, Y, top, R, sd) in enumerate(S.PILLARS):
        P, n = pillar(px, X, Y, top, R, sd); d = dict(dip=np.zeros(P.shape[:2]), scree=np.zeros(P.shape[:2]), river=np.full(P.shape[:2], 99.), riverw=np.zeros(P.shape[:2])); c, fr, w = dress(P, n, d); out[f"co{j}"], out[f"col{j}"], out[f"frost{j}"] = P.astype("f4"), c.astype("f4"), fr.astype("f4")
    f = ROOT / "tex" / f"mesh_pillars_{px:g}.npz"; keep.savez(f, n=len(S.PILLARS), **out); print(f"{f.name}: {sum(out[k].shape[0] * out[k].shape[1] for k in out if k.startswith('frost'))} points, {f.stat().st_size / 2**20:.0f} MB")
if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--px", type=float, default=2.5); a.add_argument("what", nargs="*", default=["far", "near", "ledge", "rest"]); a = a.parse_args(); t = time.time()
    for w in a.what or ["far", "near", "ledge", "rest"]: globals()[w](a.px); print(f"{w} {time.time() - t:.0f} s", flush=True)
