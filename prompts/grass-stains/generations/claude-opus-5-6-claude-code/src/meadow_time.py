"""Where the time of a frame goes, from Blender's own log (LOG=1 bash src/meadow_shots.sh ...).  python src/meadow_time.py x.log"""
import re, sys
from collections import defaultdict
seg, prev, D, C, S = "start", None, defaultdict(float), defaultdict(int), []
def show():
    g = sum(v for k, v in D.items() if k.startswith(("Buffer allocate: optix", "Using fast to trace"))); print(f"   shapes built {C['b']}, about {g:.1f} s for them; " + ", ".join(S)); D.clear(); C.clear(); S.clear()
for l in open(sys.argv[1], encoding="utf8", errors="replace"):
    if l.startswith("frame"): print(l.strip()); show(); prev = None; continue
    m = re.match(r"(?:(\d+):)?(\d+):(\d+\.\d+)\s+(\S+)\s+\| ?(.*)", l)
    if not m: continue
    t = int(m[1] or 0) * 3600 + int(m[2]) * 60 + float(m[3]); k = re.sub(r"[\d.,]+", "#", m[5])[:46]; C["b"] += "optix blas" in l
    if prev is not None: D[k] += t - prev
    prev = t
    for a, b in (("Total time spent synchronizing data", "handing over"), ("Total render time", "Cycles in all"), ("without synchronization", "drawing itself")):
        if a in l: S.append(f"{b} {float(m[5].split()[-1 if 'seconds' not in m[5] else -2]):.1f} s")
