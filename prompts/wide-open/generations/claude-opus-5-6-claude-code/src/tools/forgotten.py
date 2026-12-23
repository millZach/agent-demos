"""forgotten.py      on the farm: pictures of the final that have no raw file and that no running batch and no run will draw."""
import os, re, sys
sys.path.insert(0, "/root/work/wideopen/src"); os.chdir("/root/work/wideopen"); import film
miss = {(p, f) for p, a, b in film.PARTS for f in range(a, b + 1) if not os.path.exists(f"out/final/{p}/{f:04d}.exr")}; cover = set(); B = []
for x in os.listdir("/proc"):
    if not x.isdigit(): continue
    try: c = open(f"/proc/{x}/cmdline").read().split("\0")
    except OSError: continue
    if ("tools/batch.py" in c or "src/render.py" in c) and os.readlink(f"/proc/{x}/cwd") != "/root/work/wideopen": continue      # another film with the same tool names
    if "tools/batch.py" in c and "final" in c and "--plan" not in c:
        g = lambda k, d: c[c.index(k) + 1] if k in c else d; a, b, st, part = int(g("--from", 0)), int(g("--to", 99999)), int(g("--step", 1)), g("--part", None); r = (1 if "--odd" in c else 0) if st == 2 else None; B.append((part, a, b, "odd" if r == 1 else "even" if r == 0 else "all"))
        for p, f in miss:
            if (part is None or p == part) and a <= f <= b and (r is None or f % 2 == r): cover.add((p, f))
    elif "src/render.py" in c and "--final" in c and "blender" in c[0] and "out/final/" in " ".join(c):
        i = c.index("src/render.py"); w = c[c.index("--", i) + 1:]; p = w[0]
        for y in w[1].split(","):
            m = re.match(r"(\d+)(?:-(\d+))?(?::(\d+))?$", y)
            if m: cover |= {(p, f) for f in range(int(m[1]), int(m[2] or m[1]) + 1, int(m[3] or 1))} & miss
print("batches:", sorted(B, key=str)); left = sorted(miss - cover); print(f"{len(miss)} missing, {len(left)} in no queue:", left[:60])
