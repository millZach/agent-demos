"""Quick grey pictures of the hands and the cup at any film time, processor only, a few seconds, no queue.
  py/bin/python hands/sketch.py out.jpg [WxH] t t ...      t = "66" through our eyes, "66:top" "66:front" "66:right" "66:back" "66:low" round the hands (cup or grab)"""
import math, os, sys
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")]
import numpy as np, numba as nb
from PIL import Image, ImageDraw
import dress, eyes, moves, skel

HERE = os.path.dirname(os.path.abspath(__file__)); SIZE = {"R": (1.0, 1.0), "L": (1.0, .985), "S": (1.065, 1.12)}; COL = {"R": (.80, .56, .42), "L": (.72, .52, .42), "S": (.55, .38, .28), "cup": (.35, .24, .17), "cloth": (.80, .76, .66), "lap": (.42, .48, .60), "tee": (.35, .45, .60)}


@nb.njit(fastmath=True)
def raster(P, F, C, w, h, Z, I):
    for a in range(len(F)):
        i, j, k = F[a]; x0, y0, z0 = P[i]; x1, y1, z1 = P[j]; x2, y2, z2 = P[k]
        if z0 < .01 or z1 < .01 or z2 < .01:
            continue
        ar = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(ar) < 1e-9:
            continue
        for y in range(max(0, int(min(y0, y1, y2))), min(h - 1, int(max(y0, y1, y2)) + 1) + 1):
            for x in range(max(0, int(min(x0, x1, x2))), min(w - 1, int(max(x0, x1, x2)) + 1) + 1):
                u = ((x1 - x) * (y2 - y) - (x2 - x) * (y1 - y)) / ar; v = ((x2 - x) * (y0 - y) - (x0 - x) * (y2 - y)) / ar; q = 1 - u - v
                if u < -1e-4 or v < -1e-4 or q < -1e-4:
                    continue
                z = u * z0 + v * z1 + q * z2
                if z < Z[y, x]:
                    Z[y, x] = z; I[y, x] = u * C[i] + v * C[j] + q * C[k]


def tris(f):
    return f.astype(np.int64) if f.shape[1] == 3 else np.concatenate([f[:, [0, 1, 2]], f[:, [0, 2, 3]]]).astype(np.int64)


def normals(v, f):
    n = np.zeros_like(v); c = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    for k in range(3):
        for a in range(3):
            n[:, a] += np.bincount(f[:, k], c[:, a], len(v))
    return n / (np.linalg.norm(n, axis=1)[:, None] + 1e-12)


class Man:
    def __init__(s, w):
        z = np.load(f"{HERE}/tex/{w}.npz"); s.w = w; s.H = skel.Hand(*SIZE[w]); R = s.H.rest(); s.inv = np.stack([np.linalg.inv(R[b]) for b in skel.BONES]); s.parts = [(z["v"], tris(z["f"]), z["wi"], z["wv"], COL[w])]
        for i in range(5):
            v = z[f"nail{i}_v"]; k = np.zeros((len(v), 5), int); k[:, 0] = skel.BONES.index(f"dp{i + 1}"); x = np.zeros((len(v), 5)); x[:, 0] = 1; s.parts.append((v, tris(z[f"nail{i}_f"]), k, x, (.95, .80, .72)))
        p, f, _, W = dress.tee() if w == "S" else dress.sleeve(2 if w == "R" else 6); k = np.zeros((len(p), 5), int); x = np.zeros((len(p), 5))
        for i, (b, a) in enumerate(W.items()):
            k[:, i] = skel.BONES.index(b); x[:, i] = a
        s.parts.append((p, tris(f), k, x, COL["tee" if w == "S" else "cloth"]))

    def at(s, d):
        r = s.w == "R"; m = d["hand"] if r else skel.mirror(d["hand"]); e = np.array([1, 1, 1] if r else [-1, 1, 1]); w = s.H.all(m, d["pose"], np.asarray(d["shoulder"]) * e, np.asarray(d["pole"]) * e); M = np.stack([w[b] for b in skel.BONES]) @ s.inv; out = []
        for v, f, wi, wv, c in s.parts:
            q = (M[wi] * wv[..., None, None]).sum(1); out.append((((np.einsum("nij,nj->ni", q[:, :3, :3], v) + q[:, :3, 3]) * e), f if r else f[:, ::-1], c))
        return out


def scene(t, men):
    g = []
    for w, fun in (("R", moves.right), ("L", moves.left), ("S", moves.stranger)):
        if w in men:
            g += men[w].at(fun(t))
    p, f, _, _ = dress.cup(); m = moves.cup(t); g.append((p @ m[:3, :3].T + m[:3, 3], tris(f), COL["cup"]))
    z = np.load(f"{HERE}/tex/lap.npz"); g.append((z["v"], tris(z["f"]), COL["lap"])); g.append((z["hv"], tris(z["hf"]), COL["cloth"])); return g


def draw(g, m, hfov, w, h):
    Z, I = np.full((h, w), 1e9), np.zeros((h, w, 3)) + (.12, .11, .10); inv = np.linalg.inv(m); k = w / 2 / math.tan(math.radians(hfov / 2)); L = skel.unit((-.5, .45, .8)); L2 = skel.unit((.8, .1, .1))
    for v, f, c in g:
        n = normals(v, f); q = v @ inv[:3, :3].T + inv[:3, 3]; d = -q[:, 2]; s = np.where(d > .01, d, 1); P = np.stack([w / 2 + q[:, 0] / s * k, h / 2 - q[:, 1] / s * k, d], 1); eye = skel.unit; vw = m[:3, 3] - v; vw /= np.linalg.norm(vw, axis=1)[:, None]; face = np.sign((n * vw).sum(1))[:, None]; n = n * face; b = .20 + .62 * np.clip(n @ L, 0, 1) + .25 * np.clip(n @ L2, 0, 1) + .15 * (n * vw).sum(1); raster(P, f, np.asarray(c)[None] * b[:, None], w, h, Z, I)
    return (np.clip(I, 0, 1) ** (1 / 1.6) * 255).astype(np.uint8)


def view(t, what):
    if not what:
        e = eyes.eye(t); return e["m"], e["hfov"]
    grab = 64.9 < t < 69.0; c = (moves.grabbed(t)[0] @ np.array([0, .085, 0, 1]))[:3] if grab else moves.cup(t)[:3, 3]; d = np.array(dict(top=(0, .02, .50), front=(0, .50, .06), right=(.50, .05, .06), left=(-.5, .05, .06), back=(0, -.50, .20), low=(0, -.04, -.50), over=(.25, -.35, .35))[what], float); at = c + d; f = skel.unit(c - at); up = (0, 1, 0) if abs(f[2]) > .85 else (0, 0, 1); r = skel.unit(np.cross(f, up)); m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = r, np.cross(r, f), -f, at; return m, 34


if __name__ == "__main__":
    out = sys.argv[1]; a = sys.argv[2:]; w, h = 800, 450
    if "x" in a[0] and a[0][0].isdigit():
        w, h = map(int, a.pop(0).split("x"))
    T = [x.split(":") for x in a]; men = {k: Man(k) for k in ("R", "L")}
    if any(64.4 < float(x[0]) < 70 for x in T):
        men["S"] = Man("S")
    ims = []; last = None
    for x in T:
        t = float(x[0]); what = x[1] if len(x) > 1 else ""
        if last != t:
            g = scene(t, men); last = t
        m, fov = view(t, what); im = Image.fromarray(draw(g, m, fov, w, h)); ImageDraw.Draw(im).text((6, 4), ":".join(x), fill=(255, 230, 120)); ims.append(im)
    cols = min(3, len(ims)); rows = -(-len(ims) // cols); s = Image.new("RGB", (w * cols, h * rows))
    for i, im in enumerate(ims):
        s.paste(im, (i % cols * w, i // cols * h))
    s.save(out, quality=90); print("sketch", out, len(ims))
