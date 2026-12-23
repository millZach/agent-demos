"""Where do single bright points on the first closed petal come from? One scene, one light at a time off, no denoiser. WORLDS_ONLY=9 WORLDS_SMALL=1 tools/b light worlds/speck.py -- 2533"""
import os, sys
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen", "/root/work/wideopen/worlds"]
import bpy, numpy as np, look, parts
f = int(look.args()[0]); look.empty(); look.RANGE = (f, f); part = parts.get("worlds", "scene"); S = part.build("final"); s = look.setup((1280, 720), 64, blur=True, exr=True, denoise=False); part.animate(S, f, f); s.cycles.use_adaptive_sampling = False; s.frame_set(f); s.cycles.seed = f
L = [o for o in bpy.data.objects if o.type == "LIGHT"]; print("lights", [(o.name, round(o.data.energy)) for o in L][:40]); base = {o.name: o.data.energy for o in L}; tm = [m for m in bpy.data.materials if m.name.startswith("worlds_")]; print("materials", [m.name for m in tm])


def shot(tag):
    p = f"/root/work/wideopen/out/speck_{tag}.exr"; s.render.filepath = p; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(p); a = np.empty(1280 * 720 * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); a = a.reshape(720, 1280, 4)[..., :3]; c = a[20:330, 200:1080].mean(2); med = np.median(c); hot = c > med * 1.8; print(f"{tag:14s} middle {med:.3f} mean {c.mean():.3f} points over 1.8 x: {hot.sum():5d}  brightest {np.sort(c.ravel())[-5:].round(1)}", flush=True)


def still(o): o.data.animation_data_clear()


shot("all"); s.cycles.sample_clamp_direct = 2; shot("direct_2"); s.cycles.sample_clamp_direct = 0
for o in L: still(o)
for name in ("worlds_heart",):
    for o in L: o.data.energy = 0 if o.name == name else base[o.name]
    shot("no_heart")
for o in L: o.data.energy = base[o.name] if not o.name.startswith(("worlds1_", "worlds2_", "worlds3_", "worlds4_", "worlds5_", "worlds6_", "worlds7_", "worlds8_")) else 0
shot("no_far_suns")
for o in L: o.data.energy = base[o.name]
for o in bpy.data.objects:
    if o.name.startswith(("worlds_p", "worlds_ring")): o.visible_diffuse = False
shot("no_petals_dif")
for o in S.fl.heart if hasattr(S, "fl") else []: o.visible_diffuse = False
