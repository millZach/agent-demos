"""Seconds a picture for odd frames against their even neighbours, with the hour each was drawn: does a card with four jobs give more pictures an hour than one with three?"""
import glob, os, re, collections, statistics as st
H = "/root/work/wideopen"; T = {}
for q in glob.glob(f"{H}/logs/final/*.log"):
    part = os.path.basename(q).split("-")[0]
    for m in re.finditer(r"^FRAME (\d+) (?:\(own [\d.]+\) )?([\d.]+) s", open(q, errors="replace").read(), re.M):
        T[part, int(m[1])] = float(m[2])
W = {}
for (p, f) in T:
    x = f"{H}/out/final/{p}/{f:04d}.exr"
    if os.path.exists(x):
        W[p, f] = os.path.getmtime(x) % 86400 / 3600
R = collections.defaultdict(list)
for (p, f), h in W.items():
    if f % 2 and (p, f - 1) in W and (p, f + 1) in W:
        a, b = T[p, f], (T[p, f - 1] + T[p, f + 1]) / 2; h0 = (W[p, f - 1] + W[p, f + 1]) / 2; R[p, "even before 14:44" if h0 < 14.73 else "even after 14:44"].append((a, b, h, h0))
for k, v in sorted(R.items()):
    print(f"{k[0]:7s} {k[1]:17s} {len(v):4d} odd pictures: {st.median(x[0] for x in v):6.1f} s (drawn {min(x[2] for x in v):.1f} to {max(x[2] for x in v):.1f} h), even neighbours {st.median(x[1] for x in v):6.1f} s (drawn {min(x[3] for x in v):.1f} to {max(x[3] for x in v):.1f} h), median ratio {st.median(x[0] / x[1] for x in v):.2f}")
