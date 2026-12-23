"""My four worlds joined by their gates, seen along the way we fly. For looking only; the real flight is in worlds/.
  tools/b worlds2/w2fly.py -- 2838,2850,2860 --res 960x540 --spp 24 [--worlds 45] [--blur] [--out look/worlds2/fly]"""
import sys; sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/worlds2"]
import argparse, os, time
p = argparse.ArgumentParser(); p.add_argument("frames"); p.add_argument("--res", default="960x540"); p.add_argument("--spp", type=int, default=24); p.add_argument("--worlds", default="4567"); p.add_argument("--blur", action="store_true"); p.add_argument("--out", default="look/worlds2/fly"); p.add_argument("--fov", type=float, default=80)
import bpy, look
from kit import *
import api, eyes
a = p.parse_args(look.args()); fr = []
for b in a.frames.split(","):
    r, _, st = b.partition(":"); lo, _, hi = r.partition("-"); fr += range(int(lo), int(hi or lo) + 1, int(st or 1))
t0 = time.time(); look.empty(); ns = [int(c) for c in a.worlds]; H = {n: api.build(n, "final") for n in ns}
for n in ns:
    wkit.put(n, H[n]["col"])
bpy.context.view_layer.update()
if 7 in ns:
    wkit.PLACE[8] = (-500, -500, -500); H[8] = api.gold(); wkit.put(8, H[8]["col"]); bpy.context.view_layer.update()       # the gold behind the last gate
for n in ns:
    for o in H[n]["gates"]:
        if n + 1 in H:
            wkit.aim_window(o, wkit.jump(wkit.at(n, wkit.pose(H[n]["path"][-1], *H[n]["exit"])), wkit.at(n + 1, wkit.pose((0, 0, 0)))))
s = look.setup(tuple(map(int, a.res.split("x"))), a.spp, blur=a.blur); cam = look.camera(); curve = {}
for n in ns:
    P = np.array(H[n]["path"], float); u = np.linspace(0, len(P) - 1, 400); k = np.clip(u.astype(int), 0, len(P) - 2); f = (u - k)[:, None]; Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); p0, p1, p2, p3 = Q[k], Q[k + 1], Q[k + 2], Q[k + 3]
    c = .5 * (2 * p1 + (p2 - p0) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f ** 2 + (3 * p1 - p0 - 3 * p2 + p3) * f ** 3); curve[n] = c, np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]); print(f"world {n}: way {curve[n][1][-1]:.2f} m, wanted {way.length(n):.2f}")


def pose_at(f):
    if 8 in H and f > way.ENTER[8]:
        return 8, wkit.at(8, wkit.pose((0, (f - way.ENTER[8]) / 60 * way.SPEED[8], 0)))
    n = max([n for n in ns if f >= way.ENTER[n]] or [ns[0]]); c, L = curve[n]; s_ = way.gone(n, f) / way.length(n) * L[-1]; q = np.array([np.interp(s_, L, c[:, i]) for i in range(3)]); q[1] += s_ - np.clip(s_, 0, L[-1]); return n, wkit.at(n, wkit.pose(q))


for f in fr:
    t1 = time.time()
    n, m = pose_at(f); [api.animate(H[k], k, f, f) for k in ns if k < 8]; e = np.array(m @ mathutils.Matrix.Rotation(math.pi / 2, 4, "X")); look.aim(cam, dict(m=e, hfov=a.fov)); look.shoot(f"{a.out}{f}.jpg", f); print(f"FLIGHT {f}: {time.time() - t1:.1f} s, memory {look.memory():.1f} GB", flush=True)
print(f"FLIGHT {len(fr)} pictures, {time.time() - t0:.0f} s, memory {look.memory():.1f} GB")
