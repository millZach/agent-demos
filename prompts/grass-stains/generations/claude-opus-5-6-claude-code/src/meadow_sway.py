"""Does any plant jump there and back? Numbers only, no card.  blender -b --factory-startup -t 2 --python src/meadow_sway.py -- <first> <last> [plants per layer]
Follows real points of the plants (the highest one and the outermost ones of the drawn mesh) through neighbouring frames, for every layer. back = how far the middle one of three frames sticks out against both neighbours; second = largest |a - 2b + c|; own = the whole way it covers in this time. Plants that the robot or a foot touches in these frames are counted apart."""
import bpy, sys, os, time, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import meadow as M, meadow_field as field
a = sys.argv[sys.argv.index("--") + 1:]; F = range(int(a[0]), int(a[1]) + 1); K = int(a[2]) if len(a) > 2 else 400
cam = field.rough_camera(M.CACHE); M.build(bpy.context.scene, cam, F, "final", ("grass", "clocks")); B = M.G["breeze"]; g = np.random.default_rng(5); T0 = time.time(); S = []
for e in M.G["layers"]:
    L = e["L"]; lib = e["lib"]; ob = list(lib.c.objects)
    if lib.name == "crumb": continue
    v = np.ones(L.n, bool)
    for f in (F[0], F[len(F) // 2], F[-1]): v &= M.seen(L.x, L.y, L.z, cam[0][f], cam[1][f], 0)
    k = np.nonzero(v)[0]
    if not len(k): continue
    k = np.sort(g.choice(k, min(K, len(k)), replace=False)); P = []          # six points of every shape in every bend: the same vertices in all of them
    for q in range(len(lib.first)):
        n0, st = lib.first[q][:2]; w = np.empty(len(ob[n0].data.vertices) * 3, np.float32); ob[n0].data.vertices.foreach_get("co", w); w = w.reshape(-1, 3); top = np.argsort(-w[:, 2])[:max(len(w) // 3, 1)]; pick = np.concatenate([top[:1], g.choice(top, 5)]); P.append((n0, pick))
    pts = np.zeros((len(ob), 6, 3))
    for q, (n0, pick) in enumerate(P):
        n1 = P[q + 1][0] if q + 1 < len(P) else len(ob)
        for n in range(n0, n1): w = np.empty(len(ob[n].data.vertices) * 3, np.float32); ob[n].data.vertices.foreach_get("co", w); pts[n] = w.reshape(-1, 3)[pick]
    S.append((e, k, M.Sub(L, k), pts, []))
for f in F:
    B.go(f); M.G["uphill"] = 0.0
    for e, k, s, pts, out in S:
        if hasattr(M, "pose"): i, m, _ = M.pose(e, s, k, f)
        else: i, kx, ky, hz, _ = M.bend_state(s, k, e["lib"], B, e["press"], f, e["flutter"]); m = M.matrices(s, kx, ky, hz)
        out.append(np.einsum("npi,nij->npj", pts[i], m[:, :3, :3]) + m[:, None, 3, :3])
print(f"SWAY frames {F[0]} to {F[-1]}, {time.time() - T0:.0f} s. In cm; px = at 2560 wide, that far away")
lens = 2560 / 36 * float(np.median(np.load(M.CACHE + "/camera.npz")["lens"][F[0]:F[-1] + 1])) if "lens" in np.load(M.CACHE + "/camera.npz").files else 2560 * .72
for e, k, s, pts, out in S:
    X = np.array(out); d1 = np.diff(X, axis=0); p, q = d1[:-1], d1[1:]; back = np.maximum(-(p * q).sum(-1), 0) / np.maximum(np.maximum(np.linalg.norm(p, axis=-1), np.linalg.norm(q, axis=-1)), 1e-9); sec = np.linalg.norm(q - p, axis=-1); own = np.linalg.norm(X.max(0) - X.min(0), axis=-1).max(1)
    touch = np.zeros(len(k), bool)
    if e["press"] is not None and hasattr(e["press"], "any"): pr = e["press"]; touch |= ((pr.f0[k] >= F[0] - 2) & (pr.f0[k] <= F[-1] + 1)) | ((pr.f1[k] >= F[0] - 2) & (pr.f1[k] <= F[-1] + 1))
    if M.G["legs"].P is not None: C = M.G["legs"].P[max(F[0] - 12, 0):F[-1] + 2].reshape(-1, 3); touch |= np.array([((C[:, 0] - x) ** 2 + (C[:, 1] - y) ** 2).min() < .32 ** 2 for x, y in zip(s.x, s.y)])
    b = back.max((0, 2)) * 100; c = sec.max((0, 2)) * 100; near = np.min([np.hypot(s.x - cam[0][f][0], s.y - cam[0][f][1]) for f in F[::5]], 0).clip(.3); px = b / 100 / near * lens; u = ~touch
    if u.any(): w = np.nonzero(u)[0][b[u].argmax()]; print(f"SWAY {e['cloud'].o.name:12s} {int(u.sum()):4d} free: back max {b[u].max():5.2f}, 99 % {np.percentile(b[u], 99):5.2f}, half {np.median(b[u]):5.2f} | second max {c[u].max():5.2f}, half {np.median(c[u]):5.2f} | own way half {np.median(own[u]) * 100:5.1f} | over 1 cm: {int((b[u] > 1).sum())} | back in px max {px[u].max():5.1f}, 99 % {np.percentile(px[u], 99):4.1f} | worst at frame {F[0] + 1 + back[:, w].max(1).argmax()}" + (f" | {int(touch.sum())} touched: back max {b[touch].max():5.2f}, 99 % {np.percentile(b[touch], 99):5.2f}" if touch.any() else ""), flush=True)
# pieces of the film are drawn by different Blenders: does one that starts at the last frame put every plant where one that came all the way puts it?
B.frame = None; B.go(F[-1]); w = 0
for e, k, s, pts, out in S:
    if hasattr(M, "pose"): i, m, _ = M.pose(e, s, k, F[-1]); w = max(w, np.linalg.norm(np.einsum("npi,nij->npj", pts[i], m[:, :3, :3]) + m[:, None, 3, :3] - out[-1], axis=-1).max() * 100)
print(f"SWAY a piece starting at frame {F[-1]} differs from one that came from frame {F[0]} by at most {w:.4f} cm")
