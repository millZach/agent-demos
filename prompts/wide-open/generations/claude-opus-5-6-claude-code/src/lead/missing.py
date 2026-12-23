"""Which raw pictures of a version are missing: python3 lead/missing.py rough2 [step] [ext]      (film frames)"""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")); import film
n = sys.argv[1]; st = int(sys.argv[2]) if len(sys.argv) > 2 else 2; ext = sys.argv[3] if len(sys.argv) > 3 else "jpg"; H = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "out", n); tot = 0
for p, a, b in film.PARTS:
    m = [f for f in range(a, b + 1) if f % st == 0 and not os.path.exists(f"{H}/{p}/{f:04d}.{ext}")]; tot += len(m); r = []
    for f in m:
        if r and f - r[-1][1] == st: r[-1][1] = f
        else: r.append([f, f])
    print(p, f"{a}-{b}:", len(m), "missing", " ".join(f"{x}-{y}" for x, y in r[:12]))
print("all together", tot)
