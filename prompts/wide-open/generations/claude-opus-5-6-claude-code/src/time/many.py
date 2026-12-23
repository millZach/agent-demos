"""Several of our scripts one after the other in ONE Blender run (one wait in the queue):  tools/b light time/many.py -- bake_sky.py +++ bench.py 2440 +++ shots.py "us|..." """
import sys, runpy, traceback
a = sys.argv[sys.argv.index("--") + 1:]; jobs, cur = [], []
for x in a + ["+++"]:
    if x == "+++": jobs.append(cur); cur = []
    else: cur.append(x)
for j in jobs:
    if not j: continue
    sys.argv = ["blender", "--"] + j[1:]; print("BENCH --- " + " ".join(j)[:100], flush=True)
    try: runpy.run_path("/root/work/wideopen/time/" + j[0], run_name="__main__")
    except SystemExit: pass
    except Exception: traceback.print_exc()
    m = [l.split()[1] for l in open('/proc/self/status') if l.startswith(('VmHWM', 'VmRSS'))]; print(f'BENCH memory: most {int(m[0]) / 1048576:.1f} GB, now {int(m[1]) / 1048576:.1f} GB', flush=True)
