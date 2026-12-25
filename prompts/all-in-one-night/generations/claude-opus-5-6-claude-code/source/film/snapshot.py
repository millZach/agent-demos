"""freeze everything the film needs into one folder, so that all pieces of a run read the same version while the builders go on.
blender -b --factory-startup -P snapshot.py -- --to /abs/folder
later, for worlds that were not ready:  .. -- --to /abs/folder --add carousel,desert   (outside files first, scene file last; a world that is already in the copy is refused: running pieces would show two versions)
<folder>/ mirrors /root/work/christmas/: the scene files (hard links; Blender always replaces a file when it saves), common/ and film.py (copies), and COPIES of every outside file the scenes name: pictures, picture and flame sequences, mesh caches. Ends with an error if one is missing or changed while it was copied."""
import bpy, os, sys, re, time, shutil, glob, hashlib
W = "/root/work/christmas/"; D = os.path.join(os.path.abspath(sys.argv[sys.argv.index("--to") + 1]), ""); ADD = sys.argv[sys.argv.index("--add") + 1].split(",") if "--add" in sys.argv else []; T = D if ADD else D.rstrip("/") + ".part/"
if not ADD: shutil.rmtree(T, ignore_errors=True); os.makedirs(T)
PARTS = ["tree/tree.blend", "tree/lights.blend", "valley/valley.blend", "valley/snowfall.blend", "valley/clumps.blend", "film/extras.blend", "star/star.blend", "ridge/ridge.blend"] + [f"w_{w}/world.blend" for w in ("ice", "harbour", "ginger", "desert", "train", "balloon", "lagoon", "workshop", "carousel", "moon")]
if ADD: PARTS = [f"w_{w}/world.blend" for w in ADD]; had = [b for b in PARTS if os.path.exists(T + b)]
if ADD and had: print("NOT ADDED, already in the copy:", had); sys.exit(5)
A = sys.argv[sys.argv.index("--") + 1:]; STRICT = "--strict" in A; SWAP = [x.split("=") for x in A[A.index("--swap") + 1].split(",")] if "--swap" in A else []          # --strict: stop when a world is not complete; --swap w_desert/fire_b=w_desert/fire_c: read the second under the name of the first
def quiet(p, s=12):
    while time.time() - os.path.getmtime(p) < s: time.sleep(2)
def names():
    """outside files of the open scene: (what, path as written, sequence?)"""
    for i in bpy.data.images:
        if i.source in ("FILE", "SEQUENCE", "MOVIE", "TILED") and i.filepath and i.filepath != "<builtin>" and not i.packed_file and not len(i.packed_files) and i.users: yield i.name, i.filepath, i.source != "FILE"
    for v in bpy.data.volumes: yield v.name, v.filepath, v.is_sequence
    for c in bpy.data.cache_files: yield c.name, c.filepath, c.is_sequence
    for o in bpy.data.objects:
        for m in o.modifiers:
            if getattr(m, "filepath", ""): yield f"{o.name} {m.name}", m.filepath, False
stamp = {}; same = {}; bad = []; size = 0; out_ = []
def real(p):
    for x, y in SWAP:
        if not os.path.exists(W + x) and p.startswith(W + x + "/"): return W + y + p[len(W + x):]
    return p
def take(p, name=None):
    global size
    if p in stamp: return
    quiet(p, 6); t = os.path.getmtime(p); q = T + os.path.relpath(name or p, W); os.makedirs(os.path.dirname(q), exist_ok=True); stamp[p] = t; n = os.stat(p); n = (n.st_dev, n.st_ino)
    if n in same: os.path.exists(q) and os.remove(q); os.link(same[n], q)          # the same file under many names (desert/wisps) stays one file
    else: shutil.copy2(p, q); same[n] = q; size += os.path.getsize(p)
for b in PARTS:
    p = W + b
    if not os.path.exists(p): print("not there yet:", b); continue
    quiet(p); q = T + b; os.makedirs(os.path.dirname(q), exist_ok=True); os.path.exists(q + ".wait") and os.remove(q + ".wait"); os.link(p, q + ".wait"); bpy.ops.wm.open_mainfile(filepath=p, load_ui=False); n0 = len(stamp); bad0 = bad; bad = []
    if bpy.data.libraries: bad.append(f"{b}: linked libraries {[l.filepath for l in bpy.data.libraries]}")
    for what, f, seq in names():
        a = os.path.normpath(bpy.path.abspath(f))
        if not a.startswith(W): bad.append(f"{b}: {what} is outside the project: {a}"); continue
        if seq: r_ = real(a); F = sorted(os.path.dirname(a) + "/" + os.path.basename(x) for x in glob.glob(re.sub(r"(\d+|<UDIM>)(\.[A-Za-z]+)$", lambda m: "*" + m.group(2), r_)))
        else: F = [a] if os.path.exists(real(a)) else []
        if not F: bad.append(f"{b}: {what} is missing: {a}")
        for x in F: take(real(x), x)
    if bad and b.startswith("w_") and not STRICT: out_.append(b); print("LEFT OUT, a stand-in will be drawn:", b, *bad[:4], sep="\n    ", flush=True); os.remove(q + ".wait"); bad = []
    elif not bad: os.rename(q + ".wait", q)
    bad = bad0 + bad
    print(f"{b}: {len(stamp) - n0} outside files", flush=True)
if ADD: print("ADDED" if not bad and not out_ else "NOT ADDED", D, PARTS, len(stamp), "copied files", size >> 20, "MB", *bad, flush=True); sys.exit(5 if bad or out_ else 0)
for x in glob.glob(W + "common/*.py") + [W + "film/film.py", W + "film/shift.py", W + "film/extras.npz"]: take(x)
bad += [f"changed while it was copied: {p}" for p, t in stamp.items() if os.path.getmtime(p) != t]
if bad: print("SNAPSHOT NOT MADE", *bad, sep="\n  "); shutil.rmtree(T, ignore_errors=True); sys.exit(5)
shutil.rmtree(D, ignore_errors=True); os.rename(T, D); print("SNAPSHOT", D, len(stamp), "copied files", size >> 20, "MB", "left out:", out_, flush=True)
