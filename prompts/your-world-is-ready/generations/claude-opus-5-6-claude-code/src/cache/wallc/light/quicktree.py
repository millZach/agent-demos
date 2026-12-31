"""quicktree.py : makes cache/wallc/light/quick anew (see quick.py), or the tree QTREE names"""
import hashlib, os, time
T = "/root/worlds/cache/wallc/light/" + os.environ.get("QTREE", "quick")
exec(compile(open("/root/worlds/cache/wallc/light/mirror.py").read(), "mirror.py", "exec"), {"__name__": "mirror", "INTO": T})
n, h = 0, hashlib.md5()
for d, _, F in sorted(os.walk(T)):
    for f in sorted(F):
        n += 1; h.update(open(f"{d}/{f}", "rb").read())
open(T + "/STATE", "w").write(f"made {time.strftime('%H:%M:%S', time.gmtime())} UTC, {n} files, {h.hexdigest()[:12]}\n")
print("QUICK", open(T + "/STATE").read())
