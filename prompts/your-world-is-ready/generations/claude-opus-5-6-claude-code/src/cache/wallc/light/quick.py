"""quick.py : film/run.py with wallc's light version of the square, from a tree of its own (cache/wallc/light/quick), nothing of it is live.
    STRICT=1 ./W -m 10 -t 6 cache/wallc/light/quick.py city 0.0 3.6333 1280x720 48 fps=30 q=move from=show_quick jpg          the same words as src/film/run.py
The tree is made once with   ./W -p -m 1 -t 2 cache/wallc/light/quicktree.py   = copy of the live files at that moment + patches.py. It says which state it is (quick/STATE).
Stops with code 7 when any module of city, people, common, film, crowd2 or signs came from the live folder."""
import os
import sys

TREE = "/root/worlds/cache/wallc/light/" + os.environ.get("QTREE", "quick")          # QTREE=livetry: the live folder as it will be after an exchange (golive1.py TRY)
sys.path.insert(0, TREE)
for k in [k for k in sys.modules if k.split(".")[0] in ("city", "people", "common", "film", "crowd2", "signs")]:
    del sys.modules[k]
print("QUICK tree:", open(TREE + "/STATE").read().strip() if os.path.exists(TREE + "/STATE") else TREE, flush=True)
s = open(TREE + "/film/run.py").read().rstrip()
assert s.endswith("main()")
R = {"__name__": "run", "__file__": TREE + "/film/run.py"}
exec(compile(s[:-6], TREE + "/film/run.py", "exec"), R)
_place = R["place"]


def place(*a):
    r = _place(*a)
    bad = sorted(k for k, m in list(sys.modules.items()) if k.split(".")[0] in ("city", "people", "common", "film", "crowd2", "signs") and str(getattr(m, "__file__", None) or "").startswith("/root/worlds/src/"))
    print("modules from the live folder:", bad or "none", flush=True)
    if bad:
        sys.stdout.flush()
        os._exit(7)
    if os.environ.get("TREE") != "1":                                         # the light tree loses single lamps by chance (the wall behind INK)
        import bpy
        for sc in bpy.data.scenes:
            sc.cycles.use_light_tree = False
    import bpy
    print("light tree:", [(sc.name, sc.cycles.use_light_tree) for sc in bpy.data.scenes], flush=True)
    return r


R["place"] = place
if os.environ.get("LONG"):                                                    # LONG=540: a whole clip in one process, turns at the main lock of up to so many seconds (card.py ends a process after 570)
    R["LIMIT"], R["TURN"] = 400, (70, min(int(os.environ["LONG"]), 540))
print("turns", R["TURN"], "pictures in one process", R["LIMIT"], flush=True)
R["main"]()
