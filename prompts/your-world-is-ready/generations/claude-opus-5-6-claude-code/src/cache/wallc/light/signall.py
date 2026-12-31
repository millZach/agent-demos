"""signall.py <first>-<last> ... [check <first>-<last> ...] : signtable.py for several ranges in ONE process (one place in the line instead of many). numbers of all moving signs of the square for these pictures, off the card -> cache/wallc/light/signs/<state>/<first>_<last>.pkl (read by hang.play in my tree).
check: works some pictures out afresh, as play() did before, and compares with what the disk gives"""
import os, sys, time, pickle
os.environ["CITY_SKIP"] = "people"
TREE = "/root/worlds/cache/wallc/light/" + os.environ.get("QTREE", "quick")
sys.path.insert(0, TREE)
import bpy
a = sys.argv[sys.argv.index("--") + 1:]
r = lambda q: [tuple(int(v) for v in x.split("-")) for x in q]
k = a.index("check") if "check" in a else len(a)
MAKE, CHECK = r(a[:k]), r(a[k + 1:])
n0 = (MAKE + CHECK)[0][0]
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



d = f"/root/worlds/cache/wallc/light/signs/{hang.signs_state(hang.MOVING[0][0])}"
os.makedirs(d, exist_ok=True)
for lo, hi in MAKE:
    f = f"{d}/{lo:05d}_{hi:05d}.pkl"
    if os.path.exists(f):
        print("SIGNS there already", f, flush=True); continue
    t = time.time(); D = {}
    for q in range(lo, hi + 1):
        for name, new in fresh(q).items():
            base, P = D.setdefault(name, (new, {}))
            P[q] = (False, {b: v for b, v in new.items() if v != base[b]}) if new.keys() == base.keys() else (True, new)
    pickle.dump(D, open(f + ".part", "wb"), 4); os.replace(f + ".part", f)
    print("SIGNS WRITTEN", f, os.path.getsize(f) >> 10, "KB in", round(time.time() - t), "s", flush=True)
for lo, hi in CHECK:
    f = f"{d}/{lo:05d}_{hi:05d}.pkl"
    for _ in range(60):                                              # another process may still be writing it
        if os.path.exists(f):
            break
        time.sleep(5)
    hang._disk.clear(); hang._table.clear()                          # read the files of the disk anew
    bad = 0
    for k in (lo, (lo + hi) // 2, hi):
        assert hang._ready(k), k
        new = fresh(k)
        for (L, name, m, now), row in zip(hang.MOVING, hang._table[k]):
            want = {b: v for b, v in new[name].items() if v != now.get(b)} if new[name].keys() == now.keys() else None
            bad += want != row
    print("SIGNS CHECK", lo, hi, "YES" if not bad else f"NO, {bad} different", flush=True)
