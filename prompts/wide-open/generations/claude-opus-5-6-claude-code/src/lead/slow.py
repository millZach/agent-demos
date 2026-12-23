"""slow.py -- <part> <film frame> [WxH] [samples]      which things make the tracing of a picture slow? Draws the picture small with the final's blur, once with everything and then without one family of objects after the other; then goes into the family that costs most.
On the farm:  WHO=wideopen gpu blender -b --factory-startup -t 12 -P lead/slow.py -- room 5920"""
import sys, time, re, math, collections
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen"]
import bpy, look, parts, film
w = sys.argv[sys.argv.index("--") + 1:]; part, f = w[0], int(w[1]); res = tuple(int(x) for x in (w[2] if len(w) > 2 else "960x540").split("x")); spp = int(w[3]) if len(w) > 3 else 12
u = film.own(part, f); lo, hi = math.floor(u), math.ceil(u); look.empty(); look.RANGE = (lo, hi); p = parts.get(part, "scene"); S = p.build("final"); s = look.setup(res, spp, blur=True, exr=True); look.SHOTS = [u]; p.animate(S, lo, hi)
s.render.motion_blur_shutter = .5 * film.rate(f); s.cycles.use_adaptive_sampling = False; s.cycles.use_denoising = False; s.render.use_persistent_data = False; s.frame_set(lo, subframe=u - lo); s.render.filepath = "/tmp/wo_slow.exr"
say = lambda *a: print(*a, flush=True)


def go():
    t = time.time(); bpy.ops.render.render(write_still=False); return time.time() - t


O = [o for o in s.objects if not o.hide_render and o.type in ("MESH", "CURVES", "CURVE", "POINTCLOUD", "VOLUME")]
go(); full = go(); s.cycles.samples = 1; bare = go(); s.cycles.samples = spp; say(f"SLOW {part} {f}: everything {full:.1f} s, of that {bare:.1f} s before and with the first sample; so {(full - bare) / max(1, spp - 1):.2f} s a sample at {res[0]}x{res[1]}")
s.render.use_motion_blur = False; n = go(); s.render.use_motion_blur = True; say(f"  without any blur {n:.1f} s")


def without(fam):
    r = []
    for k, os_ in fam.items():
        for o in os_: o.hide_render = True
        t = go()
        for o in os_: o.hide_render = False
        r.append((t, k, len(os_))); say(f"  without {k:28s} ({len(os_):4d} objects) {t:6.1f} s")
    return sorted(r)


def family(L, key):
    d = collections.defaultdict(list)
    for o in L: d[key(o)].append(o)
    return d


A = family(O, lambda o: re.split(r"[_ .\d]", o.name)[0]); r = without(A); worst = r[0][1]; say(f"WORST family {worst}: {full:.1f} -> {r[0][0]:.1f} s")
B = family(A[worst], lambda o: "_".join(re.split(r"[_ .]", o.name)[:2])); B = B if len(B) <= 26 else family(A[worst], lambda o: "_".join(re.split(r"[_ .\d]", o.name)[:2])); r = without(B); say(f"WORST in it {r[0][1]}: {full:.1f} -> {r[0][0]:.1f} s, objects {[o.name for o in B[r[0][1]]][:12]}")
if len(B[r[0][1]]) > 1 and len(B[r[0][1]]) <= 14: r = without({o.name: [o] for o in B[r[0][1]]}); say(f"WORST object {r[0][1]}: {full:.1f} -> {r[0][0]:.1f} s")
say("SLOW DONE")
