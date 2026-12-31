"""Several steps in one start, because the line for the machine is long:  ./W -p -m 2 -t 3 src/woman/job.py cloth:up:.0065 hair:up head:up body:up solve:push finish:up tile"""
import sys, time, traceback
sys.path.insert(0, "/root/worlds/src")
from woman import env
for w in sys.argv[1:]:
    a = w.split(":"); t0 = time.time()
    try:
        if a[0] == "cloth":
            from woman import cloth, finish; kw = dict(x.split("=") for x in a[3:] if "=" in x); tag = kw.pop("tag", ""); cloth.run(a[1], float(a[2]), log=True, tag=tag, **{k: float(v) for k, v in kw.items()}); finish.make(a[1], tag=tag)
        elif a[0] == "take":                                            # take:push:.0052:7.3,7.4,7.6 : the cloth while the lid goes down
            from woman import cloth, finish
            for q in cloth.run(a[1], float(a[2]), play=[float(x) for x in a[3].split(",")]): finish.make(a[1], tag=f"_{q:.2f}")
            finish.make(a[1])
        elif a[0] == "finish": from woman import finish; finish.make(a[1])
        elif a[0] == "hair": from woman import hair; hair.make(a[1])
        elif a[0] == "head": from woman import head; head.save(a[1])
        elif a[0] == "body": from woman import body; body.save(a[1])
        elif a[0] == "solve": from woman import solve, pose; solve.main([a[1]]); pose._S = None
        elif a[0] == "tile": from woman import tile; tile.make()
    except Exception: traceback.print_exc()
    print(f"-- {w} {time.time() - t0:.0f} s", flush=True)
