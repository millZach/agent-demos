"""Several picture scripts one after the other in one job (one turn in the line): ./W -m 4 -t 4 src/signs/many.py p_top p_soda:fast ..."""
import subprocess
import sys
import time
import traceback

from signs import bl

for a in list(bl.ARGS):
    n, *o = a.split(":")
    bl.ARGS[:] = o
    bl.FAST = "fast" in o
    t = time.time()
    try:
        if n[:2] != "p_":                                                     # plain Python (art_*, labels, ribbons, sheetpy) as a child of this job
            print(n, *o, "exit", subprocess.run(["/usr/bin/python3", f"/root/worlds/src/signs/{n}.py", *o]).returncode, flush=True)
            continue
        exec(compile(open(f"/root/worlds/src/signs/{n}.py").read(), n, "exec"), {"__name__": "__main__"})
    except Exception:
        traceback.print_exc()
        print("BAD", n, flush=True)
    print(f"DONE {n} {time.time() - t:.0f} s", flush=True)
