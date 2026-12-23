"""todo.py      on the farm: what is left of the final in hours of one place, every missing picture as long as its neighbours took (times of the newest log), 60 s of loading for each run that waits."""
import glob, os, re, sys, collections, time
sys.path.insert(0, "/root/work/wideopen/src"); import film
H = "/root/work/wideopen"; T = {}
for q in sorted(glob.glob(f"{H}/logs/final/*.log"), key=os.path.getmtime):
    p = os.path.basename(q).split("-")[0]
    for m in re.finditer(r"^FRAME (\d+) (?:\(own [\d.]+\) )?([\d.]+) s", open(q, errors="replace").read(), re.M):
        T[p, int(m[1])] = float(m[2])
S, N = collections.Counter(), collections.Counter(); slow = []
for p, a, b in film.PARTS:
    k = f"{p} {a}"
    for f in range(a, b + 1):
        if os.path.exists(f"{H}/out/final/{p}/{f:04d}.exr"):
            continue
        v = [T[p, f + d] for d in (-2, -1, 0, 1, 2) if (p, f + d) in T] or [T[p, f + d] for d in range(-12, 13) if (p, f + d) in T] or [30.0]; t = sum(v) / len(v); S[k] += t; N[k] += 1; slow.append((t, p, f))
for k in S:
    print(f"{k:12s} {N[k]:5d} pictures {S[k] / 3600:6.1f} h")
R = 0
for p, w in ((p, x) for p in glob.glob(f"{H}/logs/final_*.txt") for x in open(p, errors="replace").read().strip().splitlines()[-1:]):
    m = re.search(r"waiting (\d+)", w); R += int(m[1]) if m and "DONE" not in w and time.time() - os.path.getmtime(p) < 300 else 0
t = sum(S.values()) / 3600; l = R * 60 / 3600; print(f"together {sum(N.values())} pictures {t:.1f} h of drawing + {l:.1f} h of loading ({R} runs wait) = {t + l:.1f} h of one place: with 8 places {(t + l) / 8:.1f} h, 12 {(t + l) / 12:.1f} h, 16 {(t + l) / 16:.1f} h, 20 {(t + l) / 20:.1f} h"); slow.sort(reverse=True); print("slowest:", ", ".join(f"{p} {f} {t:.0f} s" for t, p, f in slow[:6]))
