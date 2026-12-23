"""python tools/move/drycopy.py FOLDER     makes the unpacked project in FOLDER run there: its .py files name FOLDER instead of /root/work/wideopen. Only for a test copy."""
import os, sys
to = os.path.abspath(sys.argv[1]).replace("\\", "/"); n = 0; assert not os.path.exists(f"{to}/.git") and "wo-" in to, "only for a test copy"
for r, ds, fs in os.walk(to):
    for f in fs:
        if not f.endswith(".py") or f in ("dry.py", "drycopy.py"): continue
        p = f"{r}/{f}"; s = open(p, encoding="utf8", newline="").read(); q = s.replace("/root/work/wideopen", to).replace(".startswith(\"/\")", f".startswith((\"/\", \"{to[:2]}\"))")
        if q != s: open(p, "w", encoding="utf8", newline="").write(q); n += 1
print(n, "files now name", to)
