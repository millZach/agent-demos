"""mine.py [WORD…]      on the farm: my own runs, those that draw and those that wait: seconds since the start, part, frames, how many of them are there."""
import os, re, sys, time
W = sys.argv[1:]; H = "/root/work/wideopen"; R = {}
for p in os.listdir("/proc"):
    if not p.isdigit():
        continue
    try:
        a = open(f"/proc/{p}/cmdline").read().split("\0"); t = time.time() - os.stat(f"/proc/{p}").st_mtime; cwd = os.readlink(f"/proc/{p}/cwd")
    except OSError:
        continue
    if cwd != H or not any("render.py" in x for x in a) or "--" not in a:
        continue
    i = len(a) - 1 - a[::-1].index("--"); part, fr = a[i + 1], a[i + 2]; out = a[a.index("--out") + 1] if "--out" in a else ""; k = (part, fr, out); e = os.path.basename(a[0]); draws = e.startswith("blender") and not any(x.endswith("/gpu") for x in a[:3]); o = R.setdefault(k, [False, 0, []]); o[2].append(int(p))
    if draws:
        o[0] = True; o[1] = t
    elif not o[0]:
        o[1] = max(o[1], t)
for (part, fr, out), (d, t, P) in sorted(R.items(), key=lambda x: (not x[1][0], x[0])):
    if W and not any(w in f"{part} {fr} {out}" for w in W):
        continue
    m = re.match(r"(\d+)(?:-(\d+))?(?::(\d+))?$", fr); n = have = 0
    if m:
        F = range(int(m[1]), int(m[2] or m[1]) + 1, int(m[3] or 1)); n = len(F); have = sum(os.path.exists(f"{H}/{out}/{f:04d}.exr") or os.path.exists(f"{H}/{out}/{f:04d}.jpg") for f in F)
    print(f"{'draws' if d else 'waits'} {t:6.0f} s  {part:6s} {fr:14s} {have:3d} of {n:3d}  {out if not out.startswith('out/final/') else ''} pid {P[-1] if d else P[0]}")
