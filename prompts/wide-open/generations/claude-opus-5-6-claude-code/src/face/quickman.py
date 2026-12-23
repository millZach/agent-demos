"""The stranger's whole performance as plain pictures, on the processor.   py/bin/python face/quickman.py 3.4,3.9,4.2 film,front [width] [tag]
film = through the film's camera, front = from 2.4 m in front of him, side = from his right"""
import math, sys
HERE = "/root/work/wideopen"; sys.path[:0] = [f"{HERE}/face", f"{HERE}/src"]
import numpy as np
from PIL import Image
import types
for m in ("bpy", "mathutils", "look", "build"):
    sys.modules[m] = types.ModuleType(m)                                      # manbody without Blender: only its times and matrices
sys.modules["build"].G = sys.modules["build"].material = None
import acting, eyes, quick, folds, manbody

T = [float(x) for x in sys.argv[1].split(",")]; views = sys.argv[2].split(","); w = int(sys.argv[3]); h = w * 9 // 16; tag = sys.argv[4]; D = np.load(f"{HERE}/out/face/stranger.npz"); names = [str(x) for x in D["keys"]]; V0 = D["skin_v"].astype(float) / 1000; K = D["skin_k"]; F = D["skin_f"].astype(np.int64); step = 1
def nodm(deg):
    a = -math.radians(deg); c, s = math.cos(a), math.sin(a); R = np.eye(4); R[1:3, 1:3] = [[c, -s], [s, c]]; p = np.array([0, -.075, -.085]); R[:3, 3] = p - R[:3, :3] @ p; return R


body = {}; out = []; COL = dict(shirt=(.17, .26, .36), sleeveR=(.17, .26, .36), sleeveL=(.17, .26, .36), trousers=(.20, .15, .11), blanket=(.5, .42, .31)); skin = (.45, .25, .165)
z = V0[:, 2] + .30 * np.minimum(0, V0[:, 1] + 40e-3); ss = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1)); dn = ss((-.062 - z) / .062); ch = ss((-.122 - z) / .055); W = (1 - dn, dn * (1 - ch), dn * ch)
for t in T:
    s = "sit" if t < 45 else "late"
    if s not in body:
        q = np.load(f"{HERE}/out/face/man_{s}.npz"); d = manbody.data(s); body[s] = {k: q[k] for k in q.files} | {k: d[k] for k in ("T", "T6", "head", "neck", "chest")}
    B = body[s]; i = min(len(B["T"]) - 1, max(0, round((t - B["T"][0]) * 30))); j = min(len(B["T6"]) - 1, max(0, round((t - B["T6"][0]) * 60))); M = [B[k][j] for k in ("head", "neck", "chest")]; nd = acting.nod(t); M = [M[0] @ nodm(nd), M[1] @ nodm(.4 * nd), M[2]]; v = acting.face("stranger", t); V = V0 + sum(v[k] * K[names.index(k)].astype(float) for k in v if k in names) / 1000
    put = lambda P, w3: sum(w3[k][:, None] * (P @ M[k][:3, :3].T + M[k][:3, 3]) for k in range(3)); S = put(V, W); L = np.array([[-.5, -.6, .5], [.3, -.2, .8]]); L = L / np.linalg.norm(L, axis=1)[:, None]
    parts = [(S, F, skin)] + [(B[f"{n}_x"][i] * 1e-4 + np.array(manbody.MOVED[s]), B[f"{n}_f"].astype(np.int64), COL.get(str(n), skin)) for n in B["names"] if str(n) != "bust"]
    if s == "late":
        k = [str(n) for n in B["names"] if str(n) != "bust"].index("shirt") + 1; X2, F2 = folds.finer(parts[k][0][None].astype("f4"), parts[k][1]); R2 = folds.finer(B["shirt_r"][None].astype("f4"), B["shirt_f"])[0][0]; parts[k] = (folds.shirt(X2, F2, R2, B["T"][[i]], *folds.poses(B, np.array([i])), folds.finer(np.stack([folds.rims(B["shirt_r"], B["shirt_f"])[1]] * 3, 1)[None], B["shirt_f"])[0][0][:, 0])[0].astype(float), F2, parts[k][2])
    parts = [(p, np.concatenate([f, f[:, 2:]], 1) if f.shape[1] == 3 else f, c) for p, f, c in parts]; H = M[0][:3, 3]; fw = M[2][:3, 1] * [1, 1, 0]; fw /= np.linalg.norm(fw)
    for view in views:
        if view == "film":
            e = eyes.eye(t); m = np.array(e["m"], float); p, r, u, f, fov = m[:3, 3], m[:3, 0], m[:3, 1], -m[:3, 2], e["hfov"]
        else:
            d = fw if view == "front" else np.array([fw[1], -fw[0], 0]); at = H + [0, 0, -.35]; p = at + d * 2.4 + [0, 0, .15]; f = (at - p) / np.linalg.norm(at - p); r = np.cross(f, [0, 0, 1.]); r /= np.linalg.norm(r); u = np.cross(r, f); fov = 46
        A = np.stack([r, u, f]); k = w / 2 / math.tan(math.radians(fov) / 2); proj = lambda q: (lambda e: np.stack([w / 2 + k * e[..., 0] / np.maximum(e[..., 2], .02), h / 2 - k * e[..., 1] / np.maximum(e[..., 2], .02), e[..., 2]], -1))((q - p) @ A.T); img = np.zeros((h, w, 3)) + .06; zb = np.full((h, w), 99.)
        for P, f4, c in parts:
            N = quick.normals(P, f4); sh = .16 + .7 * np.clip(N @ L[0], 0, 1) + .3 * np.clip(N @ L[1], 0, 1) + .25 * np.abs(N @ f); quick.tris(proj(P), sh, np.tile(c, (len(P), 1)), f4, img, zb)
        for n in ("m_up_teeth", "m_low_teeth"):
            q = D[n + "_v"].astype(float) / 1000
            if "low" in n:
                hg = D["hinge"] / 1000; e = q - hg; jw = math.radians(10 * v.get("jaw", 0)); q = np.stack([q[:, 0], hg[1] + e[:, 1] * math.cos(jw) + e[:, 2] * math.sin(jw), hg[2] - e[:, 1] * math.sin(jw) + e[:, 2] * math.cos(jw)], 1)
            quick.tris(proj(q @ M[0][:3, :3].T + H), np.ones(len(q)), np.tile((.7, .65, .55), (len(q), 1)), D[n + "_f"].astype(np.int64), img, zb)
        b = D["ball_v"].astype(float) / 1000; rad = np.hypot(b[:, 0], b[:, 2])
        for i2 in range(2):
            o = D["eyes"][i2] / 1000; g = np.linalg.inv(M[0]) @ np.append(acting.target(t), 1); g = g[:3] - o; a1, a2 = math.atan2(-g[0], g[1]), math.atan2(g[2], math.hypot(g[0], g[1])); R = np.array([[math.cos(a1), -math.sin(a1), 0], [math.sin(a1), math.cos(a1), 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, math.cos(a2), -math.sin(a2)], [0, math.sin(a2), math.cos(a2)]]); cc = np.where((rad[:, None] < .0058) & (b[:, 1:2] > 0), [.05, .03, .02], [.8, .77, .72]); quick.tris(proj((b @ R.T + o) @ M[0][:3, :3].T + H), np.ones(len(b)), cc, D["ball_f"].astype(np.int64), img, zb)
        for kind, c in (("beard", (.2, .14, .10)), ("hair", (.12, .085, .06)), ("brows", (.05, .03, .02))):
            P = D[f"h_{kind}_p"].astype(float)[::2] / 1000; at_ = D[f"h_{kind}_i"][::2]; P = P + (V[at_] - V0[at_])[:, None]; w3 = [np.repeat(x[at_], P.shape[1]) for x in W]; P = put(P.reshape(-1, 3), w3).reshape(P.shape); quick.lines(proj(P), np.ones(P.shape[:2]), np.array(c), img, zb, .5)
        out.append(Image.fromarray((np.clip(img * 1.3, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)))
n = len(views) * (2 if len(T) > 3 else 1); r = (len(out) + n - 1) // n; S = Image.new("RGB", (w * n, h * r)); [S.paste(q, (i % n * w, i // n * h)) for i, q in enumerate(out)]; S.save(f"{HERE}/look/face/quickman{tag}.jpg", quality=90)
