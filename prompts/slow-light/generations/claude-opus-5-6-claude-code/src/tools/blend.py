"""Runs a Blender script of this project without a window, with the settings the scripts expect.
  python tools/blend.py [--gpu] [--sec N] [--blend file.blend] script.py -- arguments of the script
A short stand-in written for this archive. The one used for the film also queued the jobs of all builders on the machines it was made on,
so --who, --what and --need-gb are still taken, and ignored. Blender is looked for on the path; BLENDER=/path/to/blender names another one.
Exit code 3 means that the Python script failed."""
import argparse, os, pathlib, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument("--who"); p.add_argument("--what"); p.add_argument("--need-gb", type=float); p.add_argument("--gpu", action="store_true"); p.add_argument("--sec", type=int); p.add_argument("--blend"); p.add_argument("script"); p.add_argument("rest", nargs=argparse.REMAINDER)
a = p.parse_args(); rest = a.rest[1:] if a.rest[:1] == ["--"] else a.rest
threads = os.environ.get("SL_THREADS") or str(min(16, os.cpu_count() or 8))
env = dict(os.environ, SL_DEVICE="GPU" if a.gpu else "CPU", SL_THREADS=threads, PYTHONPATH=os.pathsep.join(q for q in (str(ROOT / "src"), os.environ.get("PYTHONPATH")) if q))
cmd = [os.environ.get("BLENDER", "blender"), "-b", "-t", threads] + ([a.blend] if a.blend else []) + ["--factory-startup", "--python-use-system-env", "--python-exit-code", "3", "--python", a.script, "--"] + rest
try: sys.exit(subprocess.run(cmd, env=env, timeout=a.sec).returncode)
except subprocess.TimeoutExpired: sys.exit(f"stopped after {a.sec} s")
