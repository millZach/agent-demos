"""fn_rest.py [lanes=10] [skip=47.4-48.2]   (farm, in lead/) EVERYTHING of the final that is still missing, even and odd, -> fn.txt, for the lanes of fn_lane.sh. Stretches get shorter towards the end (by the seconds their neighbours took), so that all lanes end together. Stretches with missing even pictures first. skip= even pictures another program is drawing now. Take out/fn/HOP away first."""
import sys, os, re, glob
A = dict(a.split("=") for a in sys.argv[1:] if "=" in a); lanes = int(A.get("lanes", 10)); a0, b0 = map(float, A.get("skip", "-2--1").rsplit("-", 1)) if "skip" in A else (-2, -1)
F = eval(re.search(r"^FAST = (\(\(.*?\)\))\s*#", open("src_f/roll.py").read(), re.M).group(1)); N = int(os.environ.get("N", 2892)); H = 3.2 if os.environ.get("HS_TOP") == "1" else 0.; old = lambda T: T if T <= 11.72 else max(11.72, T - H); fast = lambda n: any(a - 1e-6 <= old(n / 60) < b - 1e-6 for a, b in F)
ok = lambda n: os.path.exists(f"out/fnf/{n:06d}.jpg") or os.path.exists(f"out/fn/{n:06d}.json") and os.path.exists(f"out/fn/{n:06d}.exr") and os.path.getsize(f"out/fn/{n:06d}.exr") > 100000
C = {}
for f in glob.glob("logs/fn_[0-9]*.log"):
    for t, b, d in re.findall(r"^PIC ([\d.]+) .*?build ([\d.]+) s .*?draw ([\d.]+) s", open(f, errors="replace").read(), re.M): C[round(float(t) * 60)] = min(float(b) + float(d), 40.)
def cost(n):
    q = sorted(C[k] for k in range(n - 12, n + 13) if k in C); return q[len(q) // 2] if q else 15.
miss = [n for n in range(N) if not ok(n) and not (n % 2 == 0 and a0 * 60 - .1 <= n < b0 * 60)]; miss.sort(key=lambda n: (not any(m % 2 == 0 and not ok(m) and not (a0 * 60 - .1 <= m < b0 * 60) for m in (n - 1, n, n + 1)), n))
left = sum(map(cost, miss)); total = left; P = []; box = []; c = 0.; goal = max(200., left / (2.2 * lanes))
for n in miss:
    if box and (fast(n) != fast(box[-1]) or n < box[-1] or n - box[-1] > 300 or c >= goal or len(box) >= 95): P.append((box, c)); left -= c; box = []; c = 0.; goal = max(200., left / (2.2 * lanes))
    box.append(n); c += cost(n)
if box: P.append((box, c))
def runs(box):
    r = []
    for n in box:
        if r and 0 < n - r[-1][-1] <= 2: r[-1].append(n)
        else: r.append([n])
    return ",".join(f"{q[0] / 60:.4f}-{(q[-1] + 1) / 60:.4f}" for q in r)
open("fn.txt", "w").write("".join(runs(b) + "\n" for b, _ in P)); print(len(miss), "missing,", len(P), "stretches,", round(total / 60), "minutes of drawing in all,", round(total / 60 / lanes), "with", lanes, "lanes"); [print(runs(b), len(b), round(c)) for b, c in P]
