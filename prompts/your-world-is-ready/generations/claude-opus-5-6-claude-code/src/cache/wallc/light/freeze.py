"""freeze.py make | check : plain Python. THE FROZEN COPY OF THE SQUARE for the final.
make:  cache/wallc/light/quick -> cache/wallc/light/quick_final (code; common/card.py stays a link to the live rules at the card), and md5 of every file the square reads -> quick_final.md5
check: says which files are no longer what they were (quick against quick_final, and all the data)
Way back of the code: rsync -a --delete cache/wallc/light/quick_final/ cache/wallc/light/quick/   (only while nobody draws the square)"""
import glob, hashlib, os, shutil, sys, time
from concurrent.futures import ThreadPoolExecutor
os.chdir("/root/worlds")
W = "cache/wallc/light/"; Q, F, L = W + "quick", W + "quick_final", W + "quick_final.md5"
DATA = ["cache/people/A", "cache/people/cars", "cache/people/cloth", "cache/people/clips", "cache/crowd2/A", "cache/city", "cache/signs", "cache/clips", W + "signs"]
OUT = ("/try", "/logs", "/dev", "__pycache__", "/seen", "/A/before")
def md5(p):
    h = hashlib.md5()
    with open(p, "rb") as f:
        while b := f.read(1 << 22): h.update(b)
    return p, h.hexdigest()
def files():
    r = [W + "quick.py"] + [p for p in glob.glob("cache/pixel/earth_*.exr") if "_first" not in p] + glob.glob("cache/people/*.np[yz]")
    for d in [Q] + DATA:
        for a, D, fs in os.walk(d):
            D[:] = [x for x in D if not any((f"{a}/{x}").endswith(o) for o in OUT)]
            r += [f"{a}/{f}" for f in fs if not f.endswith((".pyc", ".part", ".tmp", ".log", ".md"))]
    return sorted(p for p in r if os.path.isfile(p) and p != Q + "/common/card.py")
def sums(P):
    with ThreadPoolExecutor(4) as X: return dict(X.map(md5, P))
t = time.time()
if sys.argv[1] == "size":
    for d in DATA:
        P = [p for p in files() if p.startswith(d + "/")]; print(d, len(P), "files", round(sum(map(os.path.getsize, P)) / 2**30, 2), "GB")
elif sys.argv[1] == "make":
    shutil.rmtree(F, ignore_errors=True); shutil.copytree(Q, F, symlinks=True, ignore=shutil.ignore_patterns("__pycache__"))
    S = sums(files())
    with open(L, "w") as f: f.writelines(f"{v}  {p}\n" for p, v in S.items())
    c = hashlib.md5("".join(v for p, v in S.items() if p.startswith(Q)).encode()).hexdigest()[:12]; a = hashlib.md5("".join(S.values()).encode()).hexdigest()[:12]
    print(f"FROZEN {len(S)} files, code {c}, all {a}, {time.time() - t:.0f} s,", open(F + "/STATE").read().strip())
else:
    old = dict(reversed(l.rstrip("\n").split("  ", 1)) for l in open(L)); S = sums([p for p in old if os.path.isfile(p)])
    bad = [p for p in old if S.get(p) != old[p]]
    new = [p for p in files() if p not in old and p.startswith((Q, W + "signs"))]
    print(f"FREEZE CHECK {'YES' if not bad and not new else 'NO'}: {len(old)} files, changed or gone {len(bad)}: {bad[:20]}, new code {new[:10]}, {time.time() - t:.0f} s")
