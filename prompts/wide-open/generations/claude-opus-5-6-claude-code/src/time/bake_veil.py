"""The light between the ten people: every line of the body (arms, sides, front and back of the shirt, legs, hair, face) drawn on through all ages without a gap. One line swept along the row = one long sheet of silk.
  python tools/farm.py --who time -- py/bin/python time/bake_veil.py      writes assets/time/veil.npz: lines (places along the row, lines, points, 3) in the space of the figure that stands there"""
import os, sys, time
HERE = "/root/work/wideopen"; sys.path[:0] = [f"{HERE}/people"]
import numpy as np
from body import solve, matrices, IX
sys.path.append(f"{HERE}/time")
from bake_us_plan import N, age
from us_pose import person, pose

STEP, M = .2, 15


def lines(p, W):
    J, u = p.J, p.u; at = lambda b, x: W[IX[b]][:3, :3] @ np.asarray(x, float) + W[IX[b]][:3, 3]; out = {}
    for S, x in (("R", 1), ("L", -1)):
        a, e, h = J["arm" + S], J["fore" + S], J["hand" + S]; d = (h - a) / np.linalg.norm(h - a); up = np.array([x * .64, 0, .77]); low = -up * .055 * u; tip = h + d * .17 * p.hand
        out["arm" + S] = [at("chest", a + up * .03 * u), at("arm" + S, (a + e) / 2 + up * .035 * u), at("fore" + S, e + up * .03 * u), at("fore" + S, (e + h) / 2 + up * .02 * u), at("hand" + S, h), at("hand" + S, h + d * .09 * p.hand), at("hand" + S, tip)]
        out["sleeve" + S] = [at("chest", a + low * 2.0 + [-x * .02 * u, 0, -.05 * u]), at("arm" + S, (a + e) / 2 + low * 1.4), at("fore" + S, e + low * 1.5), at("fore" + S, (e + h) / 2 + low * 1.4), at("fore" + S, h + low * .9 - d * .05 * u)]
        t, k, f = J["thigh" + S], J["shank" + S], J["foot" + S]; out["leg" + S] = [at("hips", t + [x * .07 * u, 0, .08 * u]), at("thigh" + S, (t + k) / 2 + [x * .05 * u, .03 * u, 0]), at("shank" + S, k + [x * .04 * u, .04 * u, 0]), at("shank" + S, (k + f) / 2 + [x * .04 * u, 0, 0]), at("foot" + S, f + [x * .03 * u, 0, 0]), at("toe" + S, J["toe" + S] + [0, .05 * u, 0])]
        out["calf" + S] = [at("hips", t + [x * .03 * u, -.10 * u, .02 * u]), at("thigh" + S, (t + k) / 2 + [0, -.07 * u, 0]), at("shank" + S, k + [0, -.06 * u, 0]), at("shank" + S, (k + f) / 2 + [0, -.07 * u, 0]), at("shank" + S, f + [0, -.06 * u, .05 * u])]
        s = J["spine"]; c = J["chest"]; out["side" + S] = [at("chest", a + [-x * .05 * u, 0, .035 * u]), at("chest", c + [x * .165 * p.wx, 0, .02 * u]), at("spine", s + [x * .16 * p.wx, 0, .02 * u]), at("hips", J["hips"] + [x * .185 * p.wx, 0, -.06 * u]), at("hips", J["hips"] + [x * .205 * p.wx, -.03 * u, -.18 * u])]
    c, s, h, n = J["chest"], J["spine"], J["hips"], J["neck"]
    out["front"] = [at("neck", n + [0, .06 * u, 0]), at("chest", c + [0, .16 * p.wy, .04 * u]), at("spine", s + [0, .15 * p.wy, .02 * u]), at("hips", h + [0, .17 * p.wy, -.05 * u]), at("hips", h + [0, .18 * p.wy, -.18 * u])]; out["back"] = [at("neck", n + [0, -.07 * u, .02 * u]), at("chest", c + [0, -.13 * p.wy, .04 * u]), at("spine", s + [0, -.13 * p.wy, .02 * u]), at("hips", h + [0, -.17 * p.wy, -.05 * u]), at("hips", h + [0, -.24 * p.wy, -.20 * u])]
    q = p.hc; k = p.hs; out["hair"] = [at("head", q + np.array(v) * k) for v in ((0, .095, .065), (0, .06, .115), (0, -.02, .135), (0, -.10, .095), (0, -.125, .01), (0, -.12, -.07))]; out["hairR"] = [at("head", q + np.array(v) * k) for v in ((.03, .08, .08), (.075, .02, .085), (.10, -.02, .03), (.105, -.03, -.03), (.09, -.04, -.10))]; out["hairL"] = [at("head", q + np.array(v) * k) for v in ((-.03, .08, .08), (-.075, .02, .085), (-.10, -.02, .03), (-.105, -.03, -.03), (-.09, -.04, -.10))]; out["face"] = [at("head", q + np.array(v) * k) for v in ((0, .088, .06), (0, .098, .02), (0, .110, -.02), (0, .10, -.06), (0, .08, -.10), (0, .02, -.12))]; return out


def smooth(K):
    """A smooth line of M points through a few."""
    K = np.array(K); t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(K, axis=0), axis=1))]; t /= t[-1]; x = np.linspace(0, 1, M); m = np.gradient(K, t, axis=0); i = np.clip(np.searchsorted(t, x, side="right") - 1, 0, len(t) - 2); h = (t[i + 1] - t[i])[:, None]; s = ((x - t[i]) / h[:, 0])[:, None]; return (2 * s**3 - 3 * s**2 + 1) * K[i] + (s**3 - 2 * s**2 + s) * h * m[i] + (3 * s**2 - 2 * s**3) * K[i + 1] + (s**3 - s**2) * h * m[i + 1]


if __name__ == "__main__":
    t0 = time.time(); I = np.arange(0, N - 1 + STEP / 2, STEP); out, names = [], None
    for i in I: p = person(age(i)); W = matrices(solve(p, pose(p, i))); L = lines(p, W); names = names or list(L); out.append(np.stack([smooth(L[k]) for k in names]))
    os.makedirs(f"{HERE}/assets/time", exist_ok=True); np.savez(f"{HERE}/assets/time/veil.npz", i=I.astype("f4"), lines=np.stack(out).astype("f4"), names=np.array(names)); print("veil", np.stack(out).shape, f"{time.time() - t0:.0f} s", flush=True)
