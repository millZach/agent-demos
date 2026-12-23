"""Numbers only: clouds that flash past us. For every cloud card: in how many frames is it in the picture near us, and how strongly?   python space/check_flash.py [A B]   (fade between A and B frames before we reach it; 0 1 = without)
Prints cards that shine for one to four frames only."""
import sys
sys.argv = sys.argv[:1] + ["-"] + sys.argv[1:]; exec(open("space/check_clouds.py").read().split('if __name__')[0])
A, B_ = (float(v) for v in (sys.argv[2:4] or (0, .01))); sm = lambda a, b, x: (lambda k: k * k * (3 - 2 * k))(np.clip((x - a) / (b - a), 0, 1)); p, z, am, far, late = (got[k] for k in ("p", "z", "amount", "far", "late")); am = np.array(am); W = []; FR = range(1980, 2120)
for f in FR:
    t = f / 60; e = P.eye(t); m = e["m"]; c = m[:3, 3]; pace = np.linalg.norm(P.eye(t + 1 / 120)["m"][:3, 3] - P.eye(t - 1 / 120)["m"][:3, 3]); d = np.linalg.norm(p - c, axis=1); fast = sm(33.0, 33.4, t) * (1 - sm(34.55, 34.95, t)); up = S.smooth(33.25, 34.5, t)
    near = sm(.22 + .20 * fast, 1 + 1.1 * fast, d / z) * sm(far * .5 - .01, far, d) * (1 - late * (1 - up)); near = near * (sm(A * pace, B_ * pace, d) if B_ > .1 else 1)
    q = (p - c) @ m[:3, :3]; dep = -q[:, 2]; k = 1 / math.tan(math.radians(e["hfov"]) / 2); x, y, r = k * q[:, 0] / np.maximum(dep, .01), k * q[:, 1] / np.maximum(dep, .01), k * z / np.maximum(d, .01) * .8
    # part of the picture it covers, roughly
    ox = np.clip(np.minimum(1, x + r) - np.maximum(-1, x - r), 0, 2); oy = np.clip(np.minimum(.5625, y + r) - np.maximum(-.5625, y - r), 0, 1.125); cover = np.where(dep > 0, ox * oy / 2.25, 0); W.append(am * near * cover)
W = np.array(W); W[:, d * 0 > 1] = 0; out = []
for i in range(W.shape[1]):
    v = W[:, i]; pk = v.max()
    if pk < .002: continue
    n = int((v > pk * .3).sum()); out.append((pk, n, FR[int(v.argmax())], i))
print("fade", A, B_, "| cards seen", len(out), "| light of all (sum of peaks) %.2f" % sum(o[0] for o in out), "| flashes of 1 to 4 frames:", sum(1 for o in out if o[1] <= 4), "their light %.3f" % sum(o[0] for o in out if o[1] <= 4), "| 5 to 8:", sum(1 for o in out if 4 < o[1] <= 8))
if "-v" in sys.argv or B_ < .1:
    for pk, n, f, i in sorted([o for o in out if o[1] <= 4], reverse=True)[:16]: print(f"  card {i} {TEX[got['w'][i]][:-4]} size {z[i]:.0f}: {n} frames round {f}, strength {pk:.3f}")
