"""How fast we turn, all through the film. python lead/speed.py room      (laptop or farm, numpy only)      py/bin/python lead/speed.py all   on the farm
Prints for every .2 s the fastest turn of the view (degrees a second) and how hard it starts and stops (degrees a second, per second), so that nothing jerks."""
import importlib.util, math, os, sys
import numpy as np
H = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path[:0] = [H + "/src"]
import eyes


def mod(folder, name):
    sys.path[:0] = [f"{H}/{folder}"]; s = importlib.util.spec_from_file_location(f"{folder}_{name}", f"{H}/{folder}/{name}.py"); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def rows(name):
    R = lambda e: np.array(e["m"], float)[:3, :3]
    if name == "room": return [(0, 29.3, lambda t: R(eyes.eye(t))), (58.6, 72.33, lambda t: R(eyes.eye(t)))]
    if name == "space": m = mod("space", "sppath"); return [(28.35, 35.03, lambda t: R(m.eye(t)))]
    if name == "time": m = mod("time", "tm_path"); return [(35.03, 42.03, lambda t: R(m.path(t)))]
    if name == "eye":
        m = mod("eye", "path")
        def g(t):
            c = m.camera(t); c = c["m"] if isinstance(c, dict) else c[0] if isinstance(c, (tuple, list)) else c; return np.array(c, float)[:3, :3]
        return [(49.05, 58.58, g)]
    if name == "worlds": m = mod("worlds", "way"); return [(42.03, 49.05, lambda t: R(m.eye(t)))]


for n in (("room", "space", "time", "worlds", "eye") if sys.argv[1] == "all" else sys.argv[1].split(",")):
    try:
        for a, b, f in rows(n):
            T = np.arange(a, b, 1 / 60); M = np.array([f(t) for t in T]); D = np.einsum("nji,njk->nik", M[:-1], M[1:]); w = np.degrees(np.arccos(np.clip((np.trace(D, axis1=1, axis2=2) - 1) / 2, -1, 1))) * 60; acc = np.abs(np.gradient(w)) * 60
            print(f"== {n} {a} to {b}: fastest {w.max():.0f} deg/s at {T[w.argmax()]:.2f} s")
            hot = w > (float(sys.argv[2]) if len(sys.argv) > 2 else 60); k = 0
            while k < len(w):
                if hot[k]:
                    j = k
                    while j < len(w) and hot[j]: j += 1
                    print(f"   {T[k]:6.2f} to {T[min(j, len(T) - 1)]:6.2f} s: up to {w[k:j].max():4.0f} deg/s, turns {w[k:j].sum() / 60:4.0f} deg, hardest start {acc[k:j].max():.0f}"); k = j
                else: k += 1
    except Exception as e:
        print("==", n, "failed:", type(e).__name__, str(e)[:200])
