"""left.py [HH:MM]      on the farm: how much of the final is left, by part, with the seconds a picture has really taken since HH:MM (farm clock); parts without any yet take the figure of tools/batch.py"""
import collections, glob, os, re, sys, time
sys.path.insert(0, "src"); import film
since = time.mktime(time.strptime(time.strftime("%Y-%m-%d ") + sys.argv[1], "%Y-%m-%d %H:%M")) if len(sys.argv) > 1 else 0
GUESS = dict(room=22, space=14, time=10, worlds=20, eye=20); have = collections.defaultdict(list)
for d, pat in (("logs/final", "*.log"), ("logs/first", "*.txt")):
    for p in glob.glob(f"{d}/{pat}"):
        part = os.path.basename(p).split("-")[0]
        for m in re.finditer(r"^FRAME (\d+) \(own [\d.]+\) ([\d.]+) s", open(p, errors="replace").read(), re.M):
            e = f"out/{d.split('/')[1]}/{part}/{int(m[1]):04d}.exr"
            if os.path.exists(e) and os.path.getmtime(e) > since: have[part, int(m[1]) // 60].append(float(m[2]))
tot = 0; n = 0
for part, a, b in film.PARTS:
    fr = [f for f in range(a, b + 1) if not os.path.exists(f"out/final/{part}/{f:04d}.exr")]; all_ = [x for (p, s), v in have.items() if p == part for x in v]; mean = sum(all_) / len(all_) if all_ else GUESS[part]; near = lambda f: next((sum(v) / len(v) for k in range(0, 4) for v in (have.get((part, f // 60 - k)), have.get((part, f // 60 + k))) if v), mean)
    s = sum(near(f) for f in fr) + len(fr) / 26 * 35; tot += s; n += len(fr); print(f"{part:7s} {a:4d} to {b:4d}: {len(fr):4d} pictures left, {s / max(1, len(fr)):5.1f} s each with loading ({len(all_)} measured), {s / 3600:5.1f} slot-hours")
print(f"together {n} pictures, {tot / 3600:.1f} slot-hours: with 8 places {tot / 3600 / 8:.1f} h, 12 {tot / 3600 / 12:.1f} h, 20 {tot / 3600 / 20:.1f} h")
