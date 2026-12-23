"""slow2.py -- <part> <film frame> [calm film frame] [WxH] [samples]      whose blur makes the tracing of a picture slow? The time between two samples (not the loading), and before and after every test the picture as it is, because others use the card too.
On the farm:  WHO=wideopen gpu env LD_PRELOAD=/root/work/wideopen/tools/bundle/bundle.so blender -b --factory-startup -t 12 -P lead/slow2.py -- room 5940 5954"""
import sys, time, re, math, collections
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen"]
import bpy, look, parts, film
w = sys.argv[sys.argv.index("--") + 1:]; part, f = w[0], int(w[1]); calm = int(w[2]) if len(w) > 2 else f; res = tuple(int(x) for x in (w[3] if len(w) > 3 else "800x450").split("x")); spp = int(w[4]) if len(w) > 4 else 24
U = {x: film.own(part, x) for x in (f, calm)}; lo, hi = math.floor(min(U.values())), math.ceil(max(U.values())); look.empty(); look.RANGE = (lo, hi); p = parts.get(part, "scene"); S = p.build("final"); s = look.setup(res, spp, blur=True, exr=True); look.SHOTS = sorted(U.values()); p.animate(S, lo, hi)
s.cycles.use_adaptive_sampling = False; s.cycles.use_denoising = False; s.render.use_persistent_data = False; s.render.filepath = "/tmp/wo_slow2.exr"; say = lambda *a: print(*a, flush=True); T = {}


def note(*a):
    for x in a:
        m = re.search(r"Sample (\d+)/", x) if isinstance(x, str) else None
        if m: T.setdefault(int(m[1]), time.time())


bpy.app.handlers.render_stats.append(note)


def at(x): u = U[x]; s.render.motion_blur_shutter = .5 * film.rate(x); s.frame_set(math.floor(u), subframe=u - math.floor(u))


def go():
    """seconds of 100 samples"""
    T.clear(); t = time.time(); bpy.ops.render.render(write_still=False); all_ = time.time() - t; k = sorted(T)
    return (100 * (T[k[-1]] - T[k[0]]) / max(1, k[-1] - k[0]) if len(k) > 1 else -1, all_)


O = [o for o in s.objects if not o.hide_render and o.type in ("MESH", "CURVES", "CURVE", "POINTCLOUD", "VOLUME")]
at(calm); go(); c = go(); at(f); go(); b = go(); say(f"SLOW2 {part} {f}: {b[0]:.1f} s for 100 samples at {res[0]}x{res[1]} (whole {b[1]:.1f} s); the calm {calm}: {c[0]:.1f} s ({c[1]:.1f}); samples seen {sorted(T)[:3]}..{sorted(T)[-2:]}")


def still(L):
    global b
    old = [(o, o.cycles.use_motion_blur) for o in L]
    for o in L: o.cycles.use_motion_blur = False
    a = go()
    for o, v in old: o.cycles.use_motion_blur = v
    n = go(); m = (b[0] + n[0]) / 2; b = n; return a[0] / m, a[0], m


def test(name, L): r = still(L); say(f"  {name:34s} ({len(L):4d} objects) without blur: x {r[0]:.2f}   ({r[1]:.1f} against {r[2]:.1f})"); return r[0]


def family(L, key):
    d = collections.defaultdict(list)
    for o in L: d[key(o)].append(o)
    return d


s.render.use_motion_blur = False; a = go(); s.render.use_motion_blur = True; n = go(); say(f"  no blur at all: x {2 * a[0] / (b[0] + n[0]):.2f}   ({a[0]:.1f} against {b[0]:.1f} and {n[0]:.1f})"); b = n
test("everything", O)
A = family(O, lambda o: re.split(r"[_ .\d]", o.name)[0]); r = sorted((test(k, v), k) for k, v in A.items()); worst = r[0][1]; say(f"WORST family {worst} x {r[0][0]:.2f}")
B = family(A[worst], lambda o: "_".join(re.split(r"[_ .]", o.name)[:2])); B = B if len(B) <= 16 else family(A[worst], lambda o: "_".join(re.split(r"[_ .\d]", o.name)[:2]))
r = sorted((test(k, v), k) for k, v in B.items()); say(f"WORST in it {r[0][1]} x {r[0][0]:.2f}: {[o.name for o in B[r[0][1]]][:12]}"); say("SLOW2 DONE")
