"""The opening of the flower as a drawing and as numbers, on the laptop, no Blender: python worlds/opening.py [out.jpg] [first last step]
Colours = the rims; the light part of each petal = its window. Black and yellow ring = the petal we fly through."""
import math, os, re, sys
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [H + "/src", H + "/worlds"]
import cuts; cuts.stub()
import numpy as np, clock, flower as F, way
from clock import smooth, smoother
from PIL import Image, ImageDraw
src = open(H + "/worlds/scene.py", encoding="utf8").read(); get = lambda k: eval(re.search(rf"^{k} = (.+?)(?:\s+#.*)?$", src, re.M).group(1))
FLOW = get("FLOW"); BEGIN, THERE = eval(re.search(r"^BEGIN, THERE = (.+?)\s+#", src, re.M).group(1)); CROSS = way.ENTER[1] / 60; PL = F.petal_list()


def place(M, q):
    q = q @ np.asarray(M)[:3, :3].T + np.asarray(M)[:3, 3]; return np.stack([q[:, 0], -q[:, 2], q[:, 1]], 1)


def centre(p, t):
    a = max(F.shape_age(p["ring"], t), 0) * F.LATE[p["var"]]; return place(F.petal_matrix(p, t), F.sheet(np.array([0.]), np.array([.72]), a, 4 * p["ring"] + p["var"]))[0]


GATE = min([p for p in PL if p["ring"] == 6], key=lambda p: abs((math.degrees(2 * math.pi * p["i"] / F.N + F.turn(CROSS) + p["jit"][0]) - 84 + 180) % 360 - 180)); C1 = centre(GATE, CROSS); TURN = np.array([math.degrees(math.atan2(.12 * C1[0], 1)), math.degrees(math.atan2(.14 * C1[2], 1)), 0.])


def camera(t):
    a = np.array([.05 * math.sin(1.3 * t), -F.back(t), .04 * math.sin(1.7 * t + 1)]); ra = np.array([0, 0, 5 * smooth(42.0, 43.6, t)]); tau = CROSS - t; D = way.SPEED[1] / FLOW * tau + .83 * tau ** 2; y, p = np.radians(TURN[:2]); d = np.array([math.sin(y) * math.cos(p), math.cos(y) * math.cos(p), math.sin(p)]); k = smoother(CROSS - BEGIN, CROSS - THERE, t); g = centre(GATE, t) - d * D; return a * (1 - k) + g * k, ra * (1 - k) + TURN * k


def draw(t, W=640, H_=360):
    pos, (yaw, pit, rol) = camera(t); y, p, r = np.radians([yaw, pit, rol]); fw = np.array([math.sin(y) * math.cos(p), math.cos(y) * math.cos(p), math.sin(p)]); rt = np.array([math.cos(y), -math.sin(y), 0]); up = np.cross(rt, fw); rt, up = rt * math.cos(r) - up * math.sin(r), up * math.cos(r) + rt * math.sin(r); f = W / 2 / math.tan(math.radians((74 + 6 * smooth(43.2, 44.9, t)) / 2))
    im = Image.new("RGB", (W, H_), (12, 14, 30)); dr = ImageDraw.Draw(im); quads = []
    u, v = np.meshgrid(np.linspace(-1, 1, 9), np.linspace(.03, 1, 12)); u, v = u.ravel(), v.ravel(); idx = np.arange(108).reshape(12, 9); q = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4); qu, qv = u[q].mean(1), v[q].mean(1)

    def add(P, col, win):
        X = P - pos; z = X @ fw; ok = z > .02; zz = np.maximum(z, .02); sx, sy = W / 2 + f * (X @ rt) / zz, H_ / 2 - f * (X @ up) / zz; n = np.cross(P[q[:, 1]] - P[q[:, 0]], P[q[:, 3]] - P[q[:, 0]]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9; sh = .55 + .45 * np.abs(n @ np.array([.4, -.75, .52]))
        for i in range(len(q)):
            if ok[q[i]].all():
                c = np.array(col[1] if win and abs(qu[i]) < .72 and .3 < qv[i] < .93 else col[0]) * sh[i]; quads.append((z[q[i]].mean(), [(sx[j], sy[j]) for j in q[i]], tuple(int(255 * min(1, x)) for x in c)))
    for pt in PL:
        a = F.age(pt["ring"], t)
        if a < -.3 or F.reach(a) > 7:
            continue
        ti = F.TINT[F.RINGTINT[pt["ring"]]]; win = np.array([(.45, .75, .95), (.98, .75, .68), (.45, .35, .75)][(pt["ring"] + pt["i"] % 2) % 3]) * .5 + .5 * np.array(ti[1]) * .8; add(place(F.petal_matrix(pt, t), F.sheet(u, v, max(F.shape_age(pt["ring"], t), 0) * F.LATE[pt["var"]], 4 * pt["ring"] + pt["var"])), ((1, .9, 0) if pt is GATE else ti[0], win), a > .9)
    A, k = F.cover_pose(F.cover_time(t)); S = sum(np.interp(A, F.STAGES, np.eye(len(F.STAGES))[s]) * F.sheet(u, v, x, 77, True) for s, x in enumerate(F.STAGES)) * F.SC; q0 = F.sheet(np.array([0.0]), np.array([.60]), 3.0, 77, True)[0] * F.SC; c, s = math.cos(-.75 * k), math.sin(-.75 * k); X = np.stack([S[:, 0], c * S[:, 1] - s * S[:, 2], s * S[:, 1] + c * S[:, 2]], 1); X = np.stack([X[:, 1], -X[:, 0] + q0[0] - 1.3 * k, X[:, 2] + 1.16 - q0[2] - .3 * k], 1); add(np.stack([X[:, 0], -X[:, 2], X[:, 1]], 1), ((.97, .78, .76), (.97, .78, .76)), False)
    n = 24; th = np.linspace(0, 2 * math.pi, n + 1)[:-1]; P = np.stack([.26 * np.cos(th), np.full(n, -.17), .26 * np.sin(th)], 1); X = P - pos; z = X @ fw
    if z.min() > .02:
        quads.append((z.mean(), list(zip(W / 2 + f * (X @ rt) / z, H_ / 2 - f * (X @ up) / z)), (250, 190, 70)))
    for _, pts, c in sorted(quads, key=lambda k: -k[0]):
        dr.polygon(pts, fill=c)
    dr.text((8, 6), f"{t * 60:.0f}  {t:.2f} s", fill=(255, 255, 0)); return im


if __name__ == "__main__":
    A = sys.argv[1:]; fr = np.arange(2520, 2628); C = [camera(f / 60) for f in fr]; P = np.array([c[0] for c in C]); v = np.gradient(P, axis=0) * 60; a = np.gradient(v, axis=0) * 60; g = np.array([centre(GATE, f / 60) for f in fr]); D = np.linalg.norm(g - P, axis=1)
    print("frame  eyes at (x, y, z)        speed  m/s2   to the petal m, how fast m/s  half width of its window / half picture")
    for i in range(0, len(fr), 5):
        wd = .30 * 1.19 * .8 * F.reach(F.age(6, fr[i] / 60)) / F.reach(F.age(6, CROSS)); print(fr[i], np.round(P[i], 2), f"{np.linalg.norm(v[i]):6.2f} {np.linalg.norm(a[i]):6.1f}   {D[i]:.2f} {-np.gradient(D)[i] * 60:6.2f}   {wd / D[i] / .8:.2f}", " open:", " ".join(f"{o}:{F.unfold(o, fr[i] / 60):.2f}" for o in F.OPEN))
    if A:
        lo, hi, st = (int(x) for x in A[1:4]) if len(A) > 3 else (2522, 2626, 9); I = [draw(f / 60) for f in range(lo, hi + 1, st)]; n = 4; S = Image.new("RGB", (640 * n, 360 * math.ceil(len(I) / n)))
        for i, im in enumerate(I):
            S.paste(im, (640 * (i % n), 360 * (i // n)))
        S.save(A[0], quality=88)
