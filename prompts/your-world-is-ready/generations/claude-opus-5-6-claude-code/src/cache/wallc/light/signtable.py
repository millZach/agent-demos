"""signtable.py <first picture> <last> [check] : numbers of all moving signs of the square for these pictures, off the card -> cache/wallc/light/signs/<state>/<first>_<last>.pkl (read by hang.play in my tree).
check: works some pictures out afresh, as play() did before, and compares with what the disk gives"""
import os, sys, time, pickle
os.environ["CITY_SKIP"] = "people"
TREE = "/root/worlds/cache/wallc/light/" + os.environ.get("QTREE", "quick")
sys.path.insert(0, TREE)
import bpy
a = sys.argv[sys.argv.index("--") + 1:]
n0, n1 = int(a[0]), int(a[1])
s = open(TREE + "/film/run.py").read().rstrip()
sys.argv = [sys.argv[0], "--", "city", "1280x720"]
R = {"__name__": "run", "__file__": TREE + "/film/run.py"}
exec(compile(s[:-6], TREE + "/film/run.py", "exec"), R)
from common import move
R["place"]("city", n0 / 60, "move", True)
from city import hang
print("SIGNS", len(hang.MOVING), "moving:", [(name, len(now)) for L, name, m, now in hang.MOVING], flush=True)


def fresh(q):
    r = {}
    for L, name, m, now in hang.MOVING:
        x = L.material(name, q / 60)
        r[name] = hang._numbers(x)
        bpy.data.materials.remove(x)
    return r


if a[2:] == ["check"]:
    bad = 0
    for k in (n0, (n0 + n1) // 2, n1):
        assert hang._ready(k), k
        new = fresh(k)
        for (L, name, m, now), row in zip(hang.MOVING, hang._table[k]):
            want = {b: v for b, v in new[name].items() if v != now.get(b)} if new[name].keys() == now.keys() else None
            bad += want != row
        print("SIGNS check picture", k, "different so far", bad, flush=True)
    print("SIGNS CHECK", "YES" if not bad else "NO", flush=True)
else:
    t = time.time(); D = {}
    for q in range(n0, n1 + 1):
        for name, new in fresh(q).items():
            base, P = D.setdefault(name, (new, {}))
            P[q] = (False, {b: v for b, v in new.items() if v != base[b]}) if new.keys() == base.keys() else (True, new)
        if q == n0 + 5:
            print("SIGNS", round((time.time() - t) / 6, 2), "s per picture", flush=True)
    d = f"/root/worlds/cache/wallc/light/signs/{hang.signs_state(hang.MOVING[0][0])}"
    os.makedirs(d, exist_ok=True)
    f = f"{d}/{n0:05d}_{n1:05d}.pkl"
    pickle.dump(D, open(f + ".part", "wb"), 4); os.replace(f + ".part", f)
    print("SIGNS WRITTEN", f, os.path.getsize(f) >> 10, "KB in", round(time.time() - t), "s", flush=True)
