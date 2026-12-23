"""Laughing heads from the head kit of `face` (headkit/): one per person, with teeth, eyes, brows, lashes, beard and three painted maps.
  py/bin/python folk/heads.py ama yara ... [fine=1.9] [map=768]     -> folk/cache/head_<who>.npz, folk/tex/<who>_colour.png, _relief.png, _mask.png
All points are in the person's standing rest pose, metres (fbody space). The laugh is in the mesh already."""
import os, sys, time
HERE = "/root/work/wideopen"; sys.path[:0] = [f"{HERE}/folk/headkit", f"{HERE}/folk"]
import numpy as np
import cv2
import shape, muscles, inside, paint, hair as hairs
import fcore, crew
from fcore import smin

g = lambda a, s: np.exp(-(a / s) ** 2)
ss = muscles.ss


KID = .23                                                    # how much shorter the lower face of a small child is


def child(p, k):
    """a child's head: big round skull, small face low down, round cheeks, short jaw. k = 1 at about four years, .6 at nine"""
    p = p.copy(); x, y, z = p.T.copy(); p[:, 2] = np.where(z < 0, z * (1 - KID * k), z * (1 + .07 * k)); up = ss(10, 60, z); p[:, 0] *= 1 + .065 * k * up + .055 * k * g(z + 34, 24) - .07 * k * g(z + 95, 20); p[:, 1] += 5.0 * k * g(z - 58, 26) * ss(-40, 10, y)
    p[:, 1] -= 3.4 * k * g(z - 20, 9) * ss(-10, 8, y); p[:, 1] += (3.7 * g(x - 33, 15) * g(z + 34, 17) - 4.5 * g(z + 98, 14) * ss(-10, 5, y)) * k; p[:, 0] += 3.0 * k * g(x - 44, 14) * g(z + 36, 18); return p


def form(p, wide=0., jaw=0., chin=0., cheek=0., brow=0., long=0., full=0., eyes=0., hollow=0., fore=0.):
    """a few plain words for faces, each about -1 to 1"""
    p = p.copy(); x, y, z = p.T.copy(); f = ss(-20, 5, y); p[:, 0] *= 1 + .045 * wide * g(z, 60) + .075 * jaw * g(z + 80, 30); p[:, 2] = np.where(z < 0, z * (1 + .055 * long), z * (1 + .02 * long)); p[:, 1] += 3.2 * chin * g(z + 98, 13) * g(x, 22) + 2.6 * brow * g(z - 20, 9) * g(x - 14, 26) + 3.0 * fore * g(z - 50, 20) * f
    p[:, 1] += 2.8 * cheek * g(z + 14, 12) * g(x - 42, 14); p[:, 0] += 2.2 * cheek * g(z + 14, 13) * g(x - 48, 14); p[:, 1] += (4.0 * full - 2.6 * hollow) * g(z + 46, 20) * g(x - 38, 15); p[:, 0] += (6.0 * full - 3.0 * hollow) * g(z + 58, 26) * g(x - 48, 16) * (x > 5); p[:, 2] -= 3.0 * full * g(z + 112, 14) * (x < 40); p[:, 1] -= 1.5 * eyes * g(z, 9) * g(x - 31, 14); return p


# form of the head, numbers of the features, colours (linear light that comes back), numbers of the skin: old, sun, tone r g b, freckles, dry lips
T = lambda **k: k
FACE = {
    "ama": T(f=T(wide=.2, cheek=.7, jaw=-.25, fore=.4, full=.15), d=T(nw=1.24, nb=-1.2, full=1.25, hu=9.8, hl=12.0, eu=4.6, el=5.2, tilt=1.4), tone=(.150, .068, .037), lip=(.215, .068, .058), old=.05, sun=.1, frk=.0, brow=1.0, iris=(.032, .013, .007)),
    "yara": T(f=T(wide=.35, cheek=.9, jaw=-.1, chin=-.2, eyes=-.5), d=T(nw=1.06, nb=-1.6, full=1.0, hu=8.4, hl=10.4, eu=5.4, el=5.2, tilt=2.4, hood=.6), tone=(.420, .230, .135), lip=(.44, .15, .12), old=.18, sun=.3, frk=.25, brow=.9, iris=(.040, .017, .008)),
    "rosa": T(f=T(wide=.6, cheek=.6, jaw=.5, full=.9, chin=-.2), d=T(nw=1.30, nb=-.6, full=1.25, hu=9.2, hl=11.6, eu=5.2, el=5.2, tilt=.8, hood=.7, lines=.7, neck=51.), tone=(.140, .067, .041), lip=(.195, .064, .053), old=.75, sun=.2, frk=.0, brow=.8, iris=(.028, .012, .007)),
    "tomas": T(f=T(wide=.3, jaw=.55, chin=.6, brow=.8, cheek=.3), d=T(nw=1.12, nl=1.6, nb=1.4, full=.75, hu=5.8, hl=8.0, eu=6.2, el=5.7, tilt=.2, hood=.4, lines=.75, neck=56., adam=2.6), tone=(.455, .245, .150), lip=(.42, .16, .125), old=.55, sun=.8, frk=.5, brow=1.05, iris=(.020, .009, .005)),
    "opa": T(f=T(wide=.2, jaw=.3, chin=.5, brow=.6, cheek=.5, hollow=.35, long=.2), d=T(nw=1.18, nl=3.0, nb=1.8, full=.5, hu=4.4, hl=6.2, eu=4.8, el=4.9, tilt=-.8, hood=1.4, lines=1.35, neck=54., adam=3.0, ear=1.16), tone=(.520, .290, .200), lip=(.44, .19, .155), old=1.0, sun=1.0, frk=1.0, brow=1.4, iris=(.09, .15, .19)),
    "kito": T(f=T(wide=-.2, jaw=.2, chin=.5, cheek=.7, long=.6, hollow=.5, fore=.3), d=T(nw=1.22, nl=.6, nb=.4, full=1.1, hu=8.8, hl=10.6, eu=5.1, el=5.2, tilt=1.4, neck=53., adam=2.6), tone=(.215, .102, .056), lip=(.265, .090, .072), old=.05, sun=.2, frk=.0, brow=1.1, iris=(.034, .014, .007)),
    "mila": T(kid=.62, f=T(cheek=.2, full=.1, chin=.2), d=T(nw=.86, nl=-4.6, nb=-2.0, full=.95, hu=6.6, hl=8.4, eu=6.2, el=5.9, tilt=1.2, hood=.2, lines=.0, neck=37., W=23.0), tone=(.560, .325, .215), lip=(.54, .20, .165), old=.0, sun=.5, frk=.8, brow=.75, iris=(.10, .13, .055)),
    "beni": T(kid=.92, f=T(cheek=.1, full=.5, wide=.2), d=T(nw=.90, nl=-6.6, nb=-3.2, full=1.0, hu=6.4, hl=8.0, eu=5.6, el=6.2, tilt=1.4, hood=.4, lines=.0, neck=36., W=22.0), tone=(.330, .170, .098), lip=(.40, .130, .105), old=.0, sun=.2, frk=.0, brow=.8, iris=(.034, .014, .007)),
    "lumi": T(kid=1.05, f=T(cheek=.0, full=.95, wide=.2), d=T(nw=.82, nl=-7.2, nb=-3.4, full=1.0, hu=6.2, hl=7.6, eu=6.4, el=6.2, tilt=.9, hood=.2, lines=.0, neck=35., W=21.5), tone=(.350, .178, .102), lip=(.42, .125, .100), old=.0, sun=.2, frk=.0, brow=1.1, iris=(.030, .012, .006)),
}
_US = dict(lip=(.46, .155, .130), sun=.35, iris=(.052, .022, .009))
FACE.update({
    "us6": T(kid=.84, f=T(cheek=.2, full=.35, wide=.05), d=T(nw=.90, nl=-5.6, nb=-2.4, hu=6.9, hl=8.6, eu=5.3, el=5.9, tilt=1.1, hood=.3, lines=.0, neck=36., W=22.4), tone=(.500, .262, .155), old=.0, frk=.8, brow=.85, **_US),
    "us14": T(kid=.30, f=T(cheek=.15, full=.18), d=T(nw=.95, nl=-2.2, nb=-1.0, hu=7.9, hl=9.6, eu=4.8, el=5.5, hood=.45, lines=.05, neck=41., W=24.2), tone=(.485, .250, .146), old=.03, frk=.9, brow=1.0, **_US),
    "us30": T(f=T(), d=T(adam=.5), tone=(.475, .245, .142), old=.18, frk=.95, brow=1.1, **_US),
    "us75": T(f=T(hollow=.35, jaw=.15, long=.1, cheek=.25), d=T(nw=1.12, nl=2.3, nb=.6, full=.72, hu=6.2, hl=8.0, eu=3.85, el=4.6, tilt=.2, hood=2.0, lines=1.2, neck=48., adam=1.2, ear=1.12), tone=(.470, .245, .150), lip=(.40, .165, .135), old=1.0, sun=.8, frk=1.0, brow=1.0, iris=(.052, .024, .011)),
})
BASE = dict(W=25.0, gap=4.4, lipz=-68.6, lipy=27.4, hu=8.3, hl=10.0, full=1.0, eu=4.25, el=5.15, tilt=1.0, nw=1.0, nl=0.0, nb=0.0, neck=46.0, adam=1.0, hood=.6, lines=.35, ear=1.0)
LAUGH = dict(ama=dict(close=0, smile_r=1.10, smile_l=1.05, teeth=.85, jaw=1.15, squint=.40, brow_r=.30, brow_l=.25), yara=dict(close=0, smile_r=1.08, smile_l=1.12, teeth=.80, jaw=.85, squint=.45, brow_r=.15, brow_l=.2), rosa=dict(close=0, smile_r=1.12, smile_l=1.12, teeth=.8, jaw=1.35, squint=.6, brow_r=.25, brow_l=.3),
             tomas=dict(close=0, smile_r=1.08, smile_l=1.02, teeth=.95, jaw=1.05, squint=.5, brow_r=.2, brow_l=.1), opa=dict(close=0, smile_r=1.1, smile_l=1.15, teeth=.95, jaw=1.45, squint=.65, brow_r=.45, brow_l=.5), kito=dict(close=0, smile_r=1.12, smile_l=1.08, teeth=.9, jaw=1.0, squint=.35, brow_r=.25, brow_l=.3),
             mila=dict(close=0, smile_r=1.08, smile_l=1.05, teeth=.9, jaw=1.0, squint=.30, brow_r=.4, brow_l=.35), beni=dict(close=0, smile_r=1.05, smile_l=1.1, teeth=.8, jaw=1.45, squint=.3, brow_r=.5, brow_l=.45), lumi=dict(close=0, smile_r=1.05, smile_l=1.0, teeth=.8, jaw=1.25, squint=.3, brow_r=.4, brow_l=.4))


for _w in LAUGH.values():                                     # a laugh, not a shout: corners higher, mouth less wide open
    _w["jaw"] *= .70; _w["smile_r"] *= 1.20; _w["smile_l"] *= 1.20; _w["squint"] *= .28      # eyes stay open: from far away narrow ones look shut
for _k, _v in dict(yara=.04, mila=.02, kito=.04, rosa=.07, tomas=.03, lumi=.02, opa=.08).items():      # seen from a little above in full sun these looked asleep
    LAUGH[_k]["squint"] = _v
for _w in (LAUGH[k] for k in ("mila", "beni", "lumi")):              # round cheeks fold hard when they are pushed too far
    _w["smile_r"] *= .84; _w["smile_l"] *= .84
LAUGH.update(us6=dict(close=0, smile_r=1.28, smile_l=1.32, teeth=.85, jaw=.85, squint=.05, brow_r=.52, brow_l=.46), us14=dict(close=0, smile_r=1.36, smile_l=1.26, teeth=.9, jaw=.42, squint=.05, brow_r=.38, brow_l=.42), us30=dict(close=0, smile_r=1.36, smile_l=1.30, teeth=.9, jaw=.60, squint=.07, brow_r=.36, brow_l=.32), us75=dict(close=0, smile_r=1.36, smile_l=1.33, teeth=.88, jaw=.74, squint=.17, brow_r=.44, brow_l=.46))
SIDE = lambda who: 0 if who.startswith("us") else int(sum(map(ord, who)) % 2)      # which half of the face is the fuller one; ours never changes


def make(who):
    q = FACE[who]; h = shape.Head(); h.who = "us"; p = shape.points(shape.US)
    if "kid" in q:
        p = child(p, q["kid"])
    p = form(p, **q["f"]); d = {**BASE, **q["d"]}; k = q.get("kid", 0); d["lipz"] = d["lipz"] * (1 - (KID - .02) * k); d["lipy"] += .5 * k; h.points = p; h.p = d; h.a = np.array([d[n] for n in shape.N]); h.table = shape.table(p); return h


def gridlines(lo, hi, zones, coarse=4.4, grow=.13):
    """grid lines, close together in the zones (from, to, step) and wider away from them"""
    v = [lo]
    while v[-1] < hi:
        x = v[-1]; v.append(x + min([coarse] + [st + grow * max(a - x - st, x - b, 0) for a, b, st in zones]))
    return np.array(v)


def swing(P, deg):
    return muscles.swing(P, deg)


def front(Q, f, val, y=-46.):
    """nothing of the mouth may come out at the back of the neck"""
    Q = np.asarray(Q, float); f = np.asarray(f); ok = (Q[f][..., 1] > y).all(1); f = f[ok]; u = np.zeros(len(Q), bool); u[f.ravel()] = True; new = np.cumsum(u) - 1; v = np.asarray(val); return Q[u], new[f], (v[u] if v.ndim and len(v) == len(u) else np.zeros(u.sum()))


def build(who, fine=1.9, size=768):
    t0 = time.time(); q = FACE[who]; h = make(who); m = SIDE(who); per = crew.person(who); e_ = fine * 1.22; X = gridlines(-140, 140, [(-50, 50, fine), (-98, -66, e_), (66, 98, e_)]); Y = gridlines(-172, 48, [(-2, 46, fine), (-114, -58, e_)]); Z = gridlines(-208, 128, [(-84, 18, fine)])
    F = shape.fill(X, Y, Z, h.table, h.a, m); P, f = shape.nets(F, X, Y, Z); P, f = shape.biggest(P, f); A = shape.neighbours(len(P), f); w = np.asarray(A.sum(1)).ravel()[:, None]; e = .05
    for it in range(3):
        G = np.stack([(shape.at(P + np.eye(3)[i] * e, h.table, h.a, m) - shape.at(P - np.eye(3)[i] * e, h.table, h.a, m)) / (2 * e) for i in range(3)], 1); G2 = np.maximum((G ** 2).sum(1), .2); P = P - np.clip(shape.at(P, h.table, h.a, m) / G2, -.8, .8)[:, None] * G
        if it < 2:
            L = A @ P / w - P; n = G / np.sqrt(G2)[:, None]; P = P + .5 * (L - (L * n).sum(1)[:, None] * n)
    S = shape.to_sym(P, m); face = LAUGH[who]; mv = lambda Q: muscles.pose(Q, h.a, face) - Q; say = lambda x: print(f"  {who} {time.time() - t0:5.1f} s {x}", flush=True); say(f"form {len(P)} points")
    V = P + mv(S)
    # ---- maps
    hl = hairs.hairline(S, "us"); hl = hl * (1. if who != "opa" else ss(.0, -.5, 0) if False else 1.); bw = np.maximum(hairs.browmask(S, "us")[0], hairs.browmask(S * (-1, 1, 1), "us")[0]) * (1 - hl); beard = {"tomas": 1., "opa": 1.}.get(who, 0) * hairs.beardmask(S, h); n = size; tri = np.concatenate([f[:, [0, 1, 2]], f[:, [0, 2, 3]]]); co = paint.corners(S, f); UV = np.concatenate([co[:, [0, 1, 2]], co[:, [0, 2, 3]]]); Pm = np.full((n, n, 3), -999., np.float32); B = np.zeros((n, n, 2), np.float32); zb = np.zeros((n, n), np.float32)
    bare = {"opa": .12}.get(who, .62); paint.raster(UV, tri, S.astype("f4"), np.stack([np.clip(hl * bare + .8 * beard, 0, 1), bw * q["brow"]], 1).astype("f4"), n, Pm, B, zb)
    fr = paint.freckles(Pm, 5 + m, 640 if q["old"] < .5 else 1500, .75, .3) if q["frk"] else np.zeros((n, n), np.float32); R, C, M = (np.zeros((n, n, 3), np.float32) for _ in range(3)); k = (q["old"], q["sun"], *q["tone"], q["frk"], .5); paint.paint(Pm.astype("f8"), B, h.a, k, fr, R, C, M); hole = zb <= 0; C[hole] = q["tone"]; M[hole] = (.5, 0, .3)
    # lips, wet edges and the light of the skin belong to this person, not to the one the paint was mixed for
    yy = Pm[..., 1]; ax = np.abs(Pm[..., 0]).ravel().astype(float); mo = np.array(muscles._mouth(ax, h.a)); zz = Pm[..., 2].ravel(); ub, lb, yl = mo[:, 3], mo[:, 4], mo[:, 5]; red = ss(-.8, .8, ub - zz) * ss(-.9, .9, zz - lb) * ss(h.a[0] + 1, h.a[0] - 1.5, ax) * (yy.ravel() > yl - 6) ; red = red.reshape(n, n, 1) * (Pm[..., :1] > -900); lum = (C / np.maximum(C.mean(), 1e-3)).mean(2, keepdims=True); lum = np.clip(1 + .35 * (C.mean(2, keepdims=True) / max(1e-3, np.mean((.46, .155, .13))) - 1), .75, 1.25); C = C * (1 - .85 * red) + np.array(q["lip"], np.float32) * lum * .85 * red
    dark = 1 - min(1., np.mean(q["tone"]) / .28)
    if dark > 0:                                              # the pink of lids and nose is far weaker in dark skin
        near = C / np.maximum(np.array(q["tone"], np.float32), 1e-3); lim = 1.35 + .5 * (1 - dark); ex = np.maximum(near.max(2, keepdims=True) / lim, 1); keep = (yy[..., None] > yl.reshape(n, n, 1) - 6.5); C = np.where(keep & (red < .3), C / (1 + (ex - 1) * dark), C)
    old = max(0., (q["old"] - .4) / .6); folds = 0 * hl[0] + np.zeros((n, n))
    if old:                                                   # a life of laughing: folds round the mouth, one outside the other, and light that stays out of every line
        xx, zz2 = np.abs(Pm[..., 0]), Pm[..., 2]; wob = .8 * np.sin(zz2 * .31 + (Pm[..., 0] > 0) * 2.)
        for off, dep, top_, end in ((0, .62, -44, -90), (7.5, .50, -40, -86), (15., .36, -34, -78), (22., .22, -30, -70)):
            folds += dep * np.exp(-((xx - (35.5 + off - .0055 * (zz2 + 60) ** 2 + wob)) / 1.25) ** 2) * ss(end - 6, end + 6, zz2) * ss(top_ + 5, top_ - 7, zz2) * (Pm[..., 1] > -30)
        folds *= old; C = C * (1 - np.clip((folds - (R[..., 0] + .55 * R[..., 1]) - .03) * .75, 0, .42) * old)[..., None]
    C = np.clip(C, 0, 1); C = np.where(C < .0031308, C * 12.92, 1.055 * C ** (1 / 2.4) - .055); lines = R[..., 0] + .55 * R[..., 1] * (.35 + .65 * q["old"]) + .25 * R[..., 2] - folds; os.makedirs(f"{HERE}/folk/tex", exist_ok=True)
    cv2.imwrite(f"{HERE}/folk/tex/{who}_colour.png", (C * 255 + .5).astype(np.uint8)[::-1, :, ::-1]); cv2.imwrite(f"{HERE}/folk/tex/{who}_relief.png", (np.clip(lines / 2 + .5, 0, 1) * 65535).astype(np.uint16)[::-1]); cv2.imwrite(f"{HERE}/folk/tex/{who}_mask.png", (M * 255 + .5).astype(np.uint8)[::-1, :, ::-1]); say("maps")
    # ---- everything else in the head
    D = {}; N = hairs.normals(S, f); W = lambda Q: shape.to_world(Q.reshape(-1, 3), m).reshape(Q.shape); r = np.random.default_rng(5); sets = {}
    b = hairs.brows(h, "stranger" if q["brow"] > 1.2 else "us", S, f, N); Bp, Br = b["P"], b["r"] * np.ones(b["P"].shape[:2]); more = 1 if (Bp[:, 0, 0] > 0).sum() > len(Bp) / 2 else -1; Bp, Br = Bp[Bp[:, 0, 0] * more > 0], Br[Bp[:, 0, 0] * more > 0]; p1, p2 = (r.random((2, len(Bp))) < min(.95, .80 * q["brow"])); sets["brows"] = (np.concatenate([Bp[p1], Bp[p2] * (-1, 1, 1)]), np.concatenate([Br[p1], Br[p2]]) * 1.7); l = hairs.lashes(h, "us"); pick = r.random(len(l["P"])) < .55; sets["lashes"] = (l["P"][pick][:, ::2], l["r"][pick][:, ::2] * 1.8)
    if who in ("tomas", "opa"):
        b = hairs.beard(h, S, f, N, n=5200 if who == "opa" else 4200); Q = b["P"]; long = {"tomas": 1.5, "opa": 3.6}[who]; dlt = Q - Q[:, :1]; low = ss(-60, -95, Q[:, 0, 2])[:, None, None]; Q = Q[:, :1] + dlt * long * (.55 + .45 * low); sets["beard"] = (Q, b["r"] * 1.5)
    for n_, (Q, rr) in sets.items():
        Q = Q + mv(Q.reshape(-1, 3)).reshape(Q.shape) * 0 + (mv(Q[:, 0])[:, None]); D[f"h_{n_}"] = (W(Q), rr * np.ones(Q.shape[:2]))
    parts = []; jaw = 10 * face["jaw"]
    for up in (True, False):
        for nm, Q, fc, val in inside.jaw(up, h.a):
            Q = np.asarray(Q, float) * ([1, 1, 1] if "kid" not in q else [.90, .97, 1]) + ([0, 0, 0] if "kid" not in q else [0, .5, 0])
            if nm == "gum":
                continue
            Q, fc, val = front(Q, fc, val)
            parts.append((nm, W(Q if up else swing(Q, jaw)), fc, val))
    Q, fc = inside.tongue(h.a); Q, fc, _ = front(Q, fc, np.zeros(len(Q))); parts.append(("tongue", W(swing(Q, jaw)), fc, np.zeros(len(Q)))); s = 1.
    ball_, _ = inside.ball(60, 28); pick = np.r_[np.arange(0, 44, 5), np.arange(44, 60, 2), 59]; ball_ = ball_.reshape(60, 28, 3)[pick].reshape(-1, 3); bf = inside.grid(len(pick), 28, True)[:, ::-1]; eyes = shape.to_world([[shape.EX, 0, 0], [-shape.EX, 0, 0]], m); say("inside")
    # ---- into the standing body: eyes of the kit where the eyes of the body are, one size with its skull
    sc = per.hs / 1000 * .985; off = per.hc + per.hs * np.array([0, .0700, .0172]); to = lambda Q: np.asarray(Q, float) * sc + off; V = to(V); rest = to(S)
    # the neck melts into the neck of the body: near its lower end the skin moves onto the body's own surface
    Pb, Gb = per.parts(head=False, fine=False, hands="simple"); Pb = Pb[(Pb[:, 19] == 0)]; z = S[:, 2]; k = 1 - (KID - .02) * q.get("kid", 0); w = ss(-118 * k, -165 * k, z); on = w > 0; Y = V[on].copy(); clk = 0
    for _ in range(6):
        gr = fcore.grad(Pb, Gb, Y, .002); Y -= gr[:, :3] * np.clip(gr[:, 3:], -.02, .02)
    V[on] += (Y - V[on]) * w[on, None]
    for _ in range(3):
        a = np.asarray(A @ V) / np.asarray(A.sum(1)); zone = (ss(-112 * k, -125 * k, z) * ss(-190 * k, -150 * k, z))[:, None]; V = V + (a - V) * .6 * zone
    keep = z > -176 * k; fk = f[keep[f].all(1)]; used = np.zeros(len(V), bool); used[fk.ravel()] = True; new = np.cumsum(used) - 1; ck = co[keep[f].all(1)]
    D2 = dict(v=V[used], f=new[fk], uv=ck, rest=rest[used], sym=S[used], n=np.array([len(parts)]), scalp=hl[used], ball_v=np.concatenate([to(ball_ + eyes[0]), to(ball_ + eyes[1])]), ball_f=np.concatenate([bf, bf + len(ball_)]), ball_o=np.concatenate([ball_, ball_]), hs=per.hs, iris=np.array(q["iris"]))
    for i, (nm, Q, fc, val) in enumerate(parts):
        D2.update({f"p{i}_v": to(Q), f"p{i}_f": fc, f"p{i}_t": val, f"p{i}_n": nm})
    for n_, (Q, rr) in D.items():
        D2.update({f"{n_}_p": to(Q), f"{n_}_r": rr * sc})
    os.makedirs(f"{HERE}/folk/cache", exist_ok=True); np.savez(f"{HERE}/folk/cache/head_{who}.npz", **D2); np.savez(f"{HERE}/folk/cache/headform_{who}.npz", table=h.table, a=h.a, m=m, sc=sc, off=off); say(f"saved {used.sum()} points, " + " ".join(f"{x[3]}" for x in []) + str({n_: len(Q) for n_, (Q, _) in D.items()})); return D2


def show(who, D):
    """points, faces and colours for a quick look"""
    im = cv2.imread(f"{HERE}/folk/tex/{who}_colour.png")[..., ::-1] / 255.; n = im.shape[0]; fu = np.zeros((len(D["v"]), 2)); fu[D["f"].ravel()] = D["uv"].reshape(-1, 2); C = im[np.clip(((1 - fu[:, 1]) * n).astype(int), 0, n - 1), (fu[:, 0] % 1 * n).astype(int) % n] ** 2.2; V, F, K, o = [D["v"]], [D["f"]], [C], len(D["v"])
    b = D["ball_o"]; rad = np.hypot(b[:, 0], b[:, 2]); V.append(D["ball_v"]); F.append(D["ball_f"] + o); K.append(np.where((rad[:, None] < 2.6) & (b[:, 1:2] > 0), .004, np.where((rad[:, None] < 6.0) & (b[:, 1:2] > 0), D["iris"], (.62, .58, .54)))); o += len(b)
    for i in range(int(D["n"][0])):
        v = D[f"p{i}_v"]; V.append(v); F.append(D[f"p{i}_f"] + o); K.append(np.tile((.72, .68, .60) if str(D[f"p{i}_n"]) == "teeth" else (.40, .13, .12), (len(v), 1))); o += len(v)
    return np.concatenate(V), np.concatenate(F), np.concatenate(K)


if __name__ == "__main__":
    import quick
    a = [x for x in sys.argv[1:] if "=" not in x]; k = dict(x.split("=") for x in sys.argv[1:] if "=" in x); it = []
    for who in a:
        D = build(who, float(k.get("fine", 1.9)), int(k.get("map", 768))); V, F, C = show(who, D); c = crew.person(who).hc; hr = [(D[f"h_{n}_p"], (.02, .014, .010) if who != "opa" or n == "lashes" else (.55, .53, .50)) for n in ("brows", "lashes", "beard") if f"h_{n}_p" in D]
        for y in (0, 35, 80):
            it.append(dict(V=V - c, F=F, C=C, hair=[(S - c, col) for S, col in hr], yaw=y, box=(-.125, -.150, .125, .150)))
    quick.sheet(f"{HERE}/look/folk/heads_{k.get('tag', a[0])}.jpg", it, 3 if len(a) == 1 else 6, 330, 396, far=2.2)
