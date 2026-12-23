"""back.py [seconds]      on the farm: my batches' runs that still stand in the machine's line go to its end (they are ended there, tools/batch.py queues them again without counting a try), so what I started last comes first.
Only runs of mine into out/final that have waited longer than [seconds] (default 5); nothing that draws is touched, no other project either."""
import os, signal, sys, time
D = "/root/share/gpu/want"; n = 0; least = float(sys.argv[1]) if len(sys.argv) > 1 else 5
for x in os.listdir(D):
    try: t, who = open(f"{D}/{x}").read().split()[:2]; c = open(f"/proc/{x}/cmdline").read().replace("\0", " ")
    except (OSError, ValueError): continue
    if who == "wideopen" and "out/final/" in c and time.time() - float(t) > least and "/gpu blender" in c: os.kill(int(x), signal.SIGTERM); n += 1
print(n, "runs to the end of the line")
