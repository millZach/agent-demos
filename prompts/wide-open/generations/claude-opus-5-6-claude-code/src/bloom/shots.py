"""Test pictures, several sets in one job, sets divided by a +
  tools/b light bloom/shots.py -- post 14.3,15.8 trees=2 fresh + up 24,27.9 trees=01234567 fresh sky room=roof + save
Set: name, times in seconds, then  w=960  spp=32  trees=2 (- for none, a = 10)  room=roof,frame,mats,things,growth  mq=rough  fresh (build in place, not from the asset; then also: sky joy floor trails)
bare (plain posts)  blur  people  from=x,y,z at=x,y,z fov=.. (look at something)   seq=n (n pictures from t on, step dt=.05).   save = build the whole asset and write it.   film = the assembled film, words as for src/render.py"""
import math, os, sys, time, traceback
sys.path[:0] = ["/root/work/wideopen/bloom", "/root/work/wideopen/src"]
import bpy
import numpy as np
import look, eyes, parts


def stand():
    """Bare posts and boards of the right size."""
    from nodes import S, material
    wood, n, put = material("stand wood"); g = n.node("ShaderNodeTexCoord"); P = S(n, g.outputs["Object"], "v"); f = n.noise(P * (14, 14, .8), 1, 5, .6); put(Base_Color=n.mix((.16, .085, .042), (.30, .17, .09), f), Roughness=.42)
    for k in range(8):
        a = math.radians(22.5 + 45 * k); bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=.108, depth=5.2, location=(4.4 * math.cos(a), 4.4 * math.sin(a), 2.6)); o = bpy.context.object; o.data.shade_smooth(); o.data.materials.append(wood)
    bpy.ops.mesh.primitive_circle_add(vertices=96, radius=7.4, fill_type="NGON"); bpy.context.object.data.materials.append(wood)


def shots(a):
    opt = dict(x.split("=", 1) for x in a if "=" in x); w = int(opt.get("w", 960)); times = [float(x) for x in a[1].split(",")]; t0 = time.time()
    if "seq" in opt: times = [times[0] + i * float(opt.get("dt", .05)) for i in range(int(opt["seq"]))]
    look.empty(); look.RANGE = (int(min(times) * 60) - 2, int(max(times) * 60) + 2); import api, build; F = [round(t * 60) for t in times]
    look.setup((w, round(w * 9 / 16)), int(opt.get("spp", 32)), blur="blur" in a); cam = look.camera(); room = [x for x in opt.get("room", "roof,frame,mats,things,growth").split(",") if x]
    if "bare" in a: stand()
    elif room: maloca = parts.get("maloca"); mh = maloca.load(opt.get("mq", "final"), parts=tuple(room)); [maloca.animate(mh, f, f) for f in F]
    if "people" in a:
        p = parts.get("people"); ph = p.load("final"); [p.animate(ph, f, f) for f in F]
    which = [int(x, 16) for x in opt.get("trees", "") if x != "-"]
    if "fresh" in a:
        M = build.mats.make(); C = build.group
        if which: build.trees(M, build.grow.groups(), which)
        if True:
            build.flight.build(M, C); [bpy.data.collections.remove(bpy.data.collections[x]) for x in ("bloom_sky", "bloom_joy") if x[6:] not in a]
        if "floor" in a: build.weave.build(M, C)
        if "trails" in a: build.threads.build(M, C)
        h = api.handle([c for c in bpy.data.collections if c.name.startswith("bloom_")])
    else: h = api.load(opt.get("q", "final"), **({"trees": which} if "trees" in opt else {}))
    river = parts.get("river"); [river.light(None, f, f) for f in F]; [api.animate(h, f, f) for f in F]; print(f"{a[0]}: loaded {time.time() - t0:.1f} s, memory {look.memory():.1f} GB", flush=True)
    for t, f in zip(times, F):
        e = eyes.eye(t)
        if "at" in opt:
            p, q = np.array([float(x) for x in opt["from"].split(",")]), np.array([float(x) for x in opt["at"].split(",")]); d = q - p; e = dict(m=eyes.matrix(p, math.degrees(math.atan2(d[0], d[1])), math.degrees(math.asin(d[2] / np.linalg.norm(d)))), hfov=float(opt.get("fov", 40)), focus=float(np.linalg.norm(d)), fstop=8)
        look.aim(cam, e); look.shoot(f"look/bloom/{a[0]}_{t:05.2f}.jpg", f)


def main():
    sets, cur = [], []
    for x in look.args() + ["+"]:
        if x == "+": sets.append(cur); cur = []
        else: cur.append(x)
    for s in sets:
        if not s: continue
        try:
            if s[0] == "save": import build; build.everything()
            elif s[0] == "film":                                             # the lead's assembled film in this same job:  film room 872,928 --res 960x540 --spp 24 --out look/bloom/room --force
                import runpy; keep = sys.argv; sys.argv = keep[:keep.index("--") + 1] + s[1:]; runpy.run_path("/root/work/wideopen/src/render.py", run_name="__main__"); sys.argv = keep
            else: shots(s)
        except Exception: traceback.print_exc(); print("FAILED", s, flush=True)


if __name__ == "__main__": main()
