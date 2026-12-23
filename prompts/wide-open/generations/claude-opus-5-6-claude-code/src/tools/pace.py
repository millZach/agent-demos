"""Seconds a frame and memory of the final, per part and stretch, from logs/final: py/bin/python tools/pace.py [folder]"""
import collections, glob, os, re, sys
d = sys.argv[1] if len(sys.argv) > 1 else "logs/final"; R = collections.defaultdict(list); load = collections.defaultdict(list)
for p in glob.glob(f"{d}/*.log"):
    part = os.path.basename(p).split("-")[0]; t = open(p, errors="replace").read()
    for m in re.finditer(r"^FRAME (\d+) \(own ([\d.]+)\) ([\d.]+) s, memory ([\d.]+) GB", t, re.M): R[part].append((int(m[1]), float(m[2]), float(m[3]), float(m[4])))
    for m in re.finditer(r"^LOADED ([\d.]+) s", t, re.M): load[part].append(float(m[1]))
n = s = 0
for part, L in sorted(R.items()):
    L.sort(); n += len(L); s += sum(x[2] for x in L); print(f"{part}: {len(L)} frames, {sum(x[2] for x in L) / len(L):.1f} s a frame, loads {sum(load[part]) / max(1, len(load[part])):.0f} s ({len(load[part])} runs), memory up to {max(x[3] for x in L):.1f} GB")
    b = collections.defaultdict(list)
    for f, o, t, m in L: b[f // 60].append((t, m))
    print("   film second: seconds a frame  ", "  ".join(f"{k}: {sum(x[0] for x in v) / len(v):.0f}" for k, v in sorted(b.items())))
print(f"all: {n} frames, {s / max(1, n):.1f} s a frame, {s / 3600:.2f} slot-hours of pictures + {sum(map(sum, load.values())) / 3600:.2f} of loading")
