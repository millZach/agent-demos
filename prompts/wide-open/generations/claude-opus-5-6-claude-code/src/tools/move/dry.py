"""Does a part find everything it needs? Runs src/render.py as for the final, but draws nothing: builds the part, writes its keyframes and lets Blender work out the scene at every frame. Prints what was asked for and is not there.
  blender -b --factory-startup -t 4 --python-exit-code 3 -P tools/move/dry.py -- room 40-41 --film --final --out out/dry
Works on Windows too, in a test copy whose .py files name another folder instead of /root/work/wideopen (tools/move/drycopy.py makes one)."""
import builtins, os, sys, time
HERE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))).replace("\\", "/"); sys.path[:0] = [f"{HERE}/src", HERE]; os.chdir(HERE)
import bpy
MISS, READ = {}, set()
def watch(name, mod):
    old = getattr(mod, name)
    def f(p, *a, **k):
        r = old(p, *a, **k); q = str(p).replace("\\", "/")
        if not r and q.startswith(HERE): MISS[q[len(HERE) + 1:]] = MISS.get(q[len(HERE) + 1:], 0) + 1
        return r
    setattr(mod, name, f)
[watch(n, os.path) for n in ("exists", "isfile")]
def hook(ev, a):
    if ev == "open" and isinstance(a[0], str) and isinstance(a[1], (str, type(None))) and "r" in (a[1] or "r"):
        q = os.path.abspath(a[0]).replace("\\", "/")
        if q.startswith(HERE) and not q.endswith((".py", ".pyc")): READ.add(q[len(HERE) + 1:])
sys.addaudithook(hook)
import look, parts
if os.name == "nt":                                              # Windows: other slashes, no /proc, perhaps no card
    import ctypes, ctypes.wintypes as W
    class M(ctypes.Structure): _fields_ = [("cb", W.DWORD), ("n", W.DWORD)] + [(k, ctypes.c_size_t) for k in ("peak", "now", "a", "b", "c", "d", "page", "ppage")]
    def memory(what="VmHWM"):
        m = M(); m.cb = ctypes.sizeof(m); g = ctypes.windll.psapi.GetProcessMemoryInfo; g.argtypes = [W.HANDLE, ctypes.POINTER(M), W.DWORD]; k = ctypes.windll.kernel32.GetCurrentProcess; k.restype = W.HANDLE; g(k(), ctypes.byref(m), m.cb); return (m.peak if what == "VmHWM" else m.now) / 2 ** 30
    look.memory = memory; parts.HERE = parts.HERE.replace("\\", "/")
    def folder(m):
        f = getattr(m, "__file__", None)
        if not isinstance(f, str) or not f.replace("\\", "/").startswith(parts.HERE + "/"): return None
        d = f.replace("\\", "/")[len(parts.HERE) + 1:].split("/")[0]; return None if d in ("src", "py", "tools") else d
    parts._folder = folder
s = open(f"{HERE}/src/render.py", encoding="utf8").read(); a, b = s.index("tmp = f\"{out}/."), s.index("os.replace(tmp, f\"{out}/{f:04d}.{ext}\")"); s = s[:a] + "bpy.context.evaluated_depsgraph_get().update()" + s[b + len("os.replace(tmp, f\"{out}/{f:04d}.{ext}\")"):]
say = builtins.print; code = 0
try: exec(compile(s, "render.py", "exec"), dict(__name__="__main__", __file__=f"{HERE}/src/render.py"))
except SystemExit as e: code = e.code or 0
builtins.print = say; im = sorted({(i.filepath, os.path.exists(bpy.path.abspath(i.filepath))) for i in bpy.data.images if i.source in {"FILE", "SEQUENCE", "TILED"} and not i.packed_file and i.filepath})
L = []; n = 0                                                      # a lamp whose list of things it lights (or that shade it) is empty lights everything (found by Between Beats, 23 December)
for o in bpy.context.scene.objects:
    k = o.light_linking if o.type in ("LIGHT", "MESH") else None
    for w in ("receiver", "blocker") if k else ():
        c = getattr(k, w + "_collection"); n += c is not None
        if c is not None and not len(c.all_objects): L.append((o.name, w, c.name, round(o.data.energy, 3) if o.type == "LIGHT" else "mesh", "hidden" if o.hide_render else ""))
print(f"DRY LAMPS WITH AN EMPTY LIST (of {n}):", L)
print("DRY read:", " ".join(sorted(READ))); print("DRY pictures from files:", " ".join(p.replace("\\", "/").replace(HERE + "/", "") for p, ok in im if ok)); print("DRY PICTURES NOT THERE:", [p for p, ok in im if not ok]); print("DRY ASKED FOR, NOT THERE:", {k: v for k, v in sorted(MISS.items()) if not k.startswith("out/dry")}); print(f"DRY DONE code {code}, memory {look.memory():.1f} GB", flush=True); sys.exit(code)
