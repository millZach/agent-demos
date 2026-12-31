"""stage.py (runs on render-box, plain python3): puts together what the second machine fetches.
    g4/pay/code/     copy of the code (src and the quick square) without notes, old folders and names of people, with g4/card_free.py in the place of common/card.py
    g4/pay/files_0 to files_7     the files of cache/ that are sent, in eight parts of the same size (rsync --files-from)
Prints one line of JSON: sizes. Called before the first fetch and again before every block (only=code: a second or two)."""
import fcntl
import json
import os
import re
import shutil
import sys

ROOT = "/root/worlds"
P = ROOT + "/g4/pay"
os.makedirs(P + "/code", exist_ok=True)
lock = open(P + "/lock", "a")
fcntl.flock(lock, fcntl.LOCK_EX)
WORDS = [w for w in open(ROOT + "/raw/pixel/private_words.txt").read().split() if w]                # the names to take out; the list itself lies where nothing is sent from
assert WORDS, "raw/pixel/private_words.txt is empty"
NAMES = re.compile(("\\b(" + "|".join(WORDS) + ")\\b").encode())
MAIL = re.compile(rb"[A-Za-z0-9_.+-]+@[A-Za-z0-9-]+\.(com|org|net|ai|dev)\b")
OUT = re.compile(r"^(logs?|old\w*|before\w*|dev|try\w*|tests?|walk_test|lead|tokens|sheets?|look|next|same|__pycache__|weigh|cost|bagshow|whatis|chk\w*|B|joins|rough|rough_\w+|aside|crash|numba|clip2|ta|tb)$")
SKIP = re.compile(r"\.(log|mp4|done|blend1|md|sh)$|^log|~$|\.tmp$|\.part$")
CODE_OUT = re.compile(r"^(older|rough|hello\w*|__pycache__|before\w*|old\w*|try\w*)$")


def code():
    want, n = {}, 0
    for top in ("src", "cache/wallc/light/quick", "cache/wallc/light/quick_final"):          # quick_final = the frozen copy the final draws from (QTREE)
        for d, D, F in os.walk(f"{ROOT}/{top}"):
            D[:] = [x for x in D if not CODE_OUT.match(x)]
            for f in F:
                if f.endswith((".md", ".pyc")):
                    continue
                want[os.path.relpath(f"{d}/{f}", ROOT)] = f"{d}/{f}"
    want["cache/wallc/light/quick.py"] = f"{ROOT}/cache/wallc/light/quick.py"
    for r, s in want.items():
        o = f"{P}/code/{r}"
        if r.endswith("common/card.py"):
            s = ROOT + "/g4/card_free.py"
        try:
            a = os.stat(s)
        except OSError:
            continue
        if os.path.exists(o) and abs(os.stat(o).st_mtime - a.st_mtime) < 1e-3:      # the copy carries the time of what it was made from
            continue
        os.makedirs(os.path.dirname(o), exist_ok=True)
        b = open(s, "rb").read()
        if r.endswith((".py", ".json", ".txt", ".csv")):
            b = MAIL.sub(b"mail", NAMES.sub(b"client", b))
        with open(o + ".new", "wb") as f:
            f.write(b)
        os.utime(o + ".new", ns=(a.st_atime_ns, a.st_mtime_ns))
        os.replace(o + ".new", o)
        n += 1
    for d, D, F in os.walk(P + "/code"):
        for f in F:
            if os.path.relpath(f"{d}/{f}", P + "/code") not in want:
                os.remove(f"{d}/{f}")
    return n, sum(os.path.getsize(f"{P}/code/{r}") for r in want if os.path.exists(f"{P}/code/{r}"))


def caches():
    L, only = [], [w for w in os.environ.get("G4_ONLY", "").split(",") if w]
    for d, D, F in os.walk(ROOT + "/cache"):
        r = os.path.relpath(d, ROOT)
        lib = "/pylib" in r                                         # Python libraries whole: numba, tests and so on are parts of them
        D[:] = sorted(x for x in D if (x != "__pycache__" if lib else not OUT.match(x)) and f"{r}/{x}" != "cache/wallc/light" and not (r == "cache" and only and x not in only and x != "clips"))
        if r == "cache" :
            continue
        for f in F:
            if (lib or not SKIP.search(f)) and "\n" not in f:
                try:
                    L.append((os.path.getsize(f"{d}/{f}"), f"{r}/{f}"))
                except OSError:
                    pass
    for name, X in (("files", L), ("first", [(s, f) for s, f in L if f.split("/")[1] in ("pixel", "silicon", "cosmos")])):      # first_*: what the three pictures for the comparison need
        part, size = [[] for _ in range(8)], [0] * 8
        for s, f in sorted(X, reverse=True):
            k = size.index(min(size))
            part[k].append(f)
            size[k] += s + 200000                                  # a small file costs time too
        for k in range(8):
            with open(f"{P}/{name}_{k}.new", "w") as f:
                f.write("\n".join(part[k]) + "\n")
            os.replace(f"{P}/{name}_{k}.new", f"{P}/{name}_{k}")
    by = {}
    for s, f in L:
        k = "/".join(f.split("/")[1:3 if f.count("/") > 2 else 2])
        by[k] = by.get(k, 0) + s
    return len(L), sum(s for s, _ in L), sorted(((round(s / 1e6), k) for k, s in by.items()), reverse=True)[:25]


n, size = code()
r = {"code_files_new": n, "code_MB": round(size / 1e6)}
if "only=code" not in sys.argv:
    k, s, by = caches()
    r.update(cache_files=k, cache_GB=round(s / 1e9, 2), largest=by)
print(json.dumps(r))
