"""the climbers' way up the bark: blender -b -P src/folk_climbway.py -- <folder with folk_climb.blend and gait files> <folder for the new gait files> [1,2]   adds the table P_climb (src/folk_climb.py bake_way)"""
import sys, os, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import bpy, folk_climb as C
a, b, *k = sys.argv[sys.argv.index("--") + 1:]; t = time.time(); cols = {}
for n in (1, 2):
    with bpy.data.libraries.load(f"{a}/folk_climb.blend") as (x, y): y.collections = [f"folk_climb_{n}"]
    c = y.collections[0]; cols[n] = {q: [float(v) for v in c[q]] for q in ("rz", "rb", "at")}
for n in map(int, (k[0] if k else "1,2").split(",")): C.bake_way(n, cols[n], f"{a}/folk_climb_{n}_gait.npz", f"{b}/.new_{n}.npz"); os.replace(f"{b}/.new_{n}.npz", f"{b}/folk_climb_{n}_gait.npz"); print("BAKED", n, round(time.time() - t, 1), "s", flush=True)
