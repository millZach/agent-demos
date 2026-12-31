"""python3 mirror.py : makes cache/wallc/light/src (bench.py: src_<out>) = a copy of every live file of city, people, crowd2, film, common, signs; then puts my changes (patches.py) on copies of the newest live files"""
import os
import shutil
import sys

LIVE, MINE = "/root/worlds/src", globals().get("INTO", "/root/worlds/cache/wallc/light/src")
sys.path.insert(0, "/root/worlds/cache/wallc/light")
import patches
CH = globals().get("ONLY") or patches.CHANGES


def tree():
    """true copies, no links: what others put live during a run cannot reach into it. Only code and small tables; whatever is larger than 3 MB is named"""
    for d in ("city", "people", "common", "film", "crowd2", "signs", "birds"):
        if not os.path.isdir(f"{LIVE}/{d}"):
            continue
        os.makedirs(f"{MINE}/{d}", exist_ok=True)
        for f in os.listdir(f"{LIVE}/{d}"):
            p = f"{LIVE}/{d}/{f}"
            if not os.path.isfile(p):
                continue
            if os.path.getsize(p) > 3e6:
                print("mirror: large, only linked:", d, f, os.path.getsize(p) >> 20, "MB", flush=True)
                os.symlink(p, f"{MINE}/{d}/{f}")
            else:
                if (d, f) == ("common", "card.py"):                # word of the lead 16:52: the rules at the card are always the live ones, a link
                    os.symlink(p, f"{MINE}/{d}/{f}")
                    continue
                shutil.copy2(p, f"{MINE}/{d}/{f}")
                if f.endswith(".py"):                             # some modules put the live folder first in the search path when they are loaded: here they mean this copy
                    s = open(p).read()
                    q = "".join(l.replace('"/root/worlds/src"', f'"{MINE}"') if "sys.path" in l else l for l in s.splitlines(True))
                    if q != s:
                        open(f"{MINE}/{d}/{f}", "w").write(q)


def main():
    shutil.rmtree(MINE, ignore_errors=True)                       # only copies made by this script are in it
    tree()
    for path, changes in CH.items():
        s = open(f"{LIVE}/{path}").read()
        for old, new, *live in changes:                            # a third word: when it stands in the live file, the change is live already
            if new in s:                                         # the change is live already
                print("mirror: already live:", path, repr(new[:60]), flush=True)
                continue
            assert s.count(old) == 1, f"{path}: found {s.count(old)} times: {old[:80]}"
            s = s.replace(old, new)
        s = "".join(l.replace('"/root/worlds/src"', f'"{MINE}"') if "sys.path" in l else l for l in s.splitlines(True))
        p = f"{MINE}/{path}"
        if os.path.islink(p) or os.path.exists(p):
            os.remove(p)
        compile(s, path, "exec")
        with open(p, "w") as f:
            f.write(s)
    for path, src in patches.NEW.items():
        p = f"{MINE}/{path}"
        if os.path.islink(p) or os.path.exists(p):
            os.remove(p)
        shutil.copy(src, p)
    print("mirror ready:", *patches.CHANGES, *patches.NEW)


main()
