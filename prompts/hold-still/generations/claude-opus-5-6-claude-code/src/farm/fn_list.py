"""fn_list.py <odd: 0|1> [most=110]   (farm, in lead/) the stretches of the final that are still missing -> fn.txt. A picture is there when it is finished (out/fnf) or drawn (out/fn). odd=0: only the even numbers count (film of 30 a second), odd=1: the ones in between. Both halves are drawn with the shutter of 60 a second."""
import sys, os, re
odd = int(sys.argv[1]); most = int(sys.argv[2]) if len(sys.argv) > 2 else 110
F = eval(re.search(r"^FAST = (\(\(.*?\)\))\s*#", open("src_f/roll.py").read(), re.M).group(1)); N = int(os.environ.get("N", 2700)); H = 3.2 if os.environ.get("HS_TOP") == "1" else 0.; old = lambda T: T if T <= 11.72 else max(11.72, T - H); fast = lambda n: any(a - 1e-6 <= old(n / 60) < b - 1e-6 for a, b in F)
ok = lambda n: os.path.exists(f"out/fnf/{n:06d}.jpg") or os.path.exists(f"out/fn/{n:06d}.json") and os.path.exists(f"out/fn/{n:06d}.exr") and os.path.getsize(f"out/fn/{n:06d}.exr") > 100000
G = [tuple(map(float, g.split("-"))) for g in os.environ.get("GO", "").split(",") if g]; go = lambda n: not G or any(a - 1e-6 <= n / 60 < b - 1e-6 for a, b in G); want = [n for n in range(odd, N, 2) if go(n)]; miss = [n for n in want if not ok(n)]; runs = []          # GO=0-8.85,18.7-34.2 : only these stretches (new seconds)
for n in miss:
    if runs and n - runs[-1][-1] == 2 and fast(n) == fast(runs[-1][0]) and len(runs[-1]) < most: runs[-1].append(n)
    else: runs.append([n])
P = []
for kind in (True, False):
    box = []
    for r in [r for r in runs if fast(r[0]) == kind]:
        if box and sum(map(len, box)) + len(r) > most: P.append(box); box = []
        box.append(r)
    if box: P.append(box)
P.sort(key=lambda b: -sum(map(len, b))); L = [",".join(f"{r[0] / 60:.4f}-{(r[-1] + 1) / 60:.4f}" for r in b) for b in P]
open("fn.txt", "w").write("".join(l + "\n" for l in L)); print(len(want) - len(miss), "there,", len(miss), "missing,", len(L), "programs"); print("\n".join(L))
