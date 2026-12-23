"""Puts everything about one hand into one file for Blender:  python hand/pack.py R|L   reads hand/lab, writes assets/hand_<side>.npz
Places in the hand frame in cm (the right-hand frame for both; the left hand is mirrored when it is posed)."""
from sculpt import *
import solver as SV, cord as CD
ROOT = CACHE.parent.parent; H2 = np.float16
def run(side="R"):
    t = time.time(); z = np.load(CACHE / f"sculpt_{side}.npz"); p = np.load(CACHE / f"paint_{side}.npz"); c = np.load(CACHE / f"coat_{side}.npz"); F = A(1 if side == "R" else -1, 1, 1); V = z["v"].astype(float); rest = SV.from_hand(V) * F; d = {}
    d.update({"skin/v": z["v"], "skin/n": z["n0"].astype(H2), "skin/q": z["q"], "skin/twist": z["twist"], "skin/wrist": z["wrist"], "skin/who": z["who"].astype("i1"), "skin/joint": z["joint_w"].astype(H2), "digits": z["digits"], "skin/at_rest": rest.astype("f4")}); d.update({f"skin/at_{k}": p[k].astype("f4") for k in ("skin", "mark", "own", "prints")})
    for k in [k for k in z.files if k[:2] in ("i_", "a_")]: d[k] = z[k] if k[0] == "i" else z[k].astype(H2)
    P, Q, W, U, G = [], [], [], [], []; o = 0
    for i, k in enumerate(z["digits"]): v, q = z[f"nail_{k}/v"], z[f"nail_{k}/q"]; P.append(v); Q.append(q + o); W.append(z[f"nail_{k}/w"]); U.append(z[f"nail_{k}/u"]); G.append(np.full(len(v), i, "i1")); o += len(v)
    v, w, u = np.concatenate(P), np.concatenate(W), np.concatenate(U); dirt = np.clip(smooth(.22, .02, w) * .9 + smooth(.80, 1.0, np.abs(u)) * .75 * smooth(1, .5, w) + .22 * smooth(.1, .6, fbm(v.astype(float), 1.9, 7, 3)), 0, 1); d.update({"nails/v": v, "nails/q": np.concatenate(Q), "nails/who": np.concatenate(G), "nails/at_nail": np.stack([w, u, dirt], 1).astype("f4"), "nails/at_rest": (SV.from_hand(v.astype(float)) * F).astype("f4")})
    n = len(c["tri"]); rng = np.random.default_rng(8); K = c["u"].shape[1]; d.update({"coat/tri": c["tri"], "coat/u": c["u"].astype(H2), "coat/v": c["v"].astype(H2), "coat/h": c["h"].astype(H2)})
    taper = np.interp(np.linspace(0, 1, K), [0, .55, 1], [1, .85, .22]); d["coat/radius"] = (c["rad"][:, None] * taper).astype(H2); d["coat/pale"] = np.clip(c["dust"] * .42 - .05, 0, 1).astype(H2); d["coat/age"] = c["tone"].astype(H2); d["coat/pick"] = rng.random(n).astype(H2)
    if side == "R":
        k = np.load(CACHE / "cord.npz"); d["slide"] = k["slide"]; d["knot"], d["out"] = k["knot"], k["out"]; d["fuzz/v"] = k["fuzz"]
        for q in ("cord", "beads", "ring", "tails"): d[f"{q}/v"], d[f"{q}/q"] = k[f"{q}/v"], k[f"{q}/q"]; d[f"{q}/at_thread"] = k[f"{q}/thread"]; d[f"{q}/at_rest"] = (SV.from_hand(k[f"{q}/v"][1].astype(float))).astype("f4")
    f = ROOT / "assets" / f"hand_{side}.npz"; g = f.with_name(f".{f.name}.tmp.npz"); np.savez(g, **d); g.replace(f); print(f"{side}: {f.stat().st_size / 1e6:.0f} MB, {n:,} hairs, {time.time() - t:.0f} s")
if __name__ == "__main__": import sys; run(sys.argv[1])
