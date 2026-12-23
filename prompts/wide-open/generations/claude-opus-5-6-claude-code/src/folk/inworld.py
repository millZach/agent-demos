"""The people in the real worlds, without changing the worlds' files: the same test pictures as theirs, with folk/api.py in place of worlds/folk.py.
tools/b light folk/inworld.py -- 1 way:0.3,0.65 960x540 32 tag       worlds 1 to 3 (arguments of worlds/test_world.py; pictures in look/worlds/<tag>/, copied to look/folk/<tag>_*.jpg)
tools/b light folk/inworld.py -- 5:abc --res 960x540 --spp 32        worlds 5 and 7 (arguments of worlds2/shots.py)"""
import sys, os, runpy, glob, shutil, time
H = "/root/work/wideopen"; sys.path[:0] = [f"{H}/src"]
import parts
A = sys.argv[sys.argv.index("--") + 1:]; F = parts.get("folk"); t0 = time.time()
if ":" not in A[0]:
    sys.path.insert(1, f"{H}/worlds"); sys.modules["folk_real"] = F._m
    import importlib.util; sp = importlib.util.spec_from_file_location("folk", f"{H}/worlds/folk.py"); old = importlib.util.module_from_spec(sp); sys.modules["folk"] = old; sp.loader.exec_module(old)
    for k in ("person", "person_keys", "face"):
        setattr(old, k, getattr(F, k))
    runpy.run_path(f"{H}/worlds/test_world.py", run_name="__main__"); tag = A[4]
    for f in glob.glob(f"{H}/look/worlds/{tag}/*.jpg"):
        shutil.copy(f, f"{H}/look/folk/{tag}_{os.path.basename(f)}")
else:
    parts._got["worlds", "folk"] = F; F._m.__dict__.setdefault("_m", F._m)
    try:
        runpy.run_path(f"{H}/worlds2/shots.py", run_name="__main__")
    except SystemExit:
        pass
    for d in ("look/worlds2", "look/world5", "look/world7"):
        for f in glob.glob(f"{H}/{d}/**/*.jpg", recursive=True):
            if os.path.getmtime(f) > t0:
                shutil.copy(f, f"{H}/look/folk/w2_{os.path.basename(f)}"); print("COPIED", f)
