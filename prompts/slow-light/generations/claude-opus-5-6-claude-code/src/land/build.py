"""Rebuild the land's meshes, the independent parts side by side.  python land/build.py --px 1.0 [names...]   names: far near ledge rest walls mountains water stones stars"""
import argparse, os, subprocess, sys, time, pathlib
R = pathlib.Path(__file__).resolve().parent; a = argparse.ArgumentParser(); a.add_argument("--px", default="2.5"); a.add_argument("names", nargs="*"); a = a.parse_args(); t = time.time(); env = dict(os.environ, NUMBA_NUM_THREADS=os.environ.get("SL_BUILD_THREADS", "6"), PYTHONWARNINGS="default")
job = {**{n: ["mesh.py", "--px", a.px, n] for n in ("far", "near", "ledge", "rest")}, "walls": ["cliffs.py", "--px", a.px], "mountains": ["mountains.py", "--px", a.px], "water": ["water.py", "--px", a.px], "stones": ["stones.py", "place"], "stars": ["stars.py"]}
names = a.names or [n for n in job if n != "stars"]; todo, run = list(names), {}; bad = 0
while todo or run:
    while todo and len(run) < int(os.environ.get("SL_BUILD_JOBS", 4)): n = todo.pop(0); run[n] = subprocess.Popen([sys.executable, str(R / job[n][0]), *job[n][1:]], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, **(dict(creationflags=0x4000) if os.name == "nt" else {}))
    for n in list(run):
        if run[n].poll() is not None: o = run.pop(n); s = o.stdout.read().strip().splitlines(); bad |= o.returncode; print(f"[{n}] {time.time() - t:.0f} s:", "\n".join(s[-12:]) if o.returncode else s[-1] if s else "", flush=True)
    time.sleep(.2)
if {"far", "near", "walls", "stones"} & set(names) and not bad: bad = subprocess.call([sys.executable, str(R / "stones.py"), "settle"], env=env)      # last of all: stones stay only where they stand
sys.exit(bad)
