"""Makes the runner from nothing, step by step.   python runner/make.py [from=wrap] [to=build] [jobs=20]        (farm, system Python; about 6 minutes)
wrap: one skin laid over the solid at 52 moments of the stride -> cache/wrap.npz;  dress: folds, scars, colours, coat -> cache/dress.npz, assets/runner_coat.npz;  build: assets/runner.blend, assets/runner_motion.npz;  scar: the torn clay -> assets/scar.npz, assets/runner_floor.npz (needs only gait.py)"""
import pathlib, subprocess, sys, time
ROOT = pathlib.Path(__file__).resolve().parent.parent; a = {"from": "wrap", "to": "build", "jobs": "20", "voxel": ".0105", "head": ".0060"}; a.update(q.split("=", 1) for q in sys.argv[1:] if "=" in q)
STEPS = [("wrap", ["python3", "runner/wrap.py", f"voxel={a['voxel']}", f"head={a['head']}", f"jobs={a['jobs']}"]), ("dress", ["python3", "runner/dress.py"]), ("build", ["python3", "tools/blend.py", "--need-gb", "1.5", "--who", "runner", "runner/build.py"]), ("scar", ["python3", "runner/scar_build.py"])]; names = [n for n, _ in STEPS]
for n, cmd in STEPS[names.index(a["from"]):names.index(a["to"]) + 1]:
    t = time.time(); r = subprocess.run(cmd, cwd=ROOT, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT); print(f"==== {n}: {time.time() - t:.0f} s, exit {r.returncode}\n" + "\n".join(r.stdout.splitlines()[-8:]), flush=True)
    if r.returncode: sys.exit(r.returncode)
print("made", flush=True)
