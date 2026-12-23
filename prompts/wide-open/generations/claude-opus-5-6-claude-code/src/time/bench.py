"""Where the seconds of a frame go: the same frame again and again, one thing switched off each time.
  tools/b light time/bench.py -- frame [WxH] [spp]"""
import sys, time
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/time"]
import bpy, look, tm_path, scene
a = look.args(); f = int(a[0]); W, H = map(int, (a[1] if len(a) > 1 else "1280x720").split("x")); spp = int(a[2]) if len(a) > 2 else 16
look.empty(); look.RANGE = (f, f + 1); S_ = scene.build("final"); s = look.setup((W, H), spp); cam = look.camera(); scene.animate(S_, f, f, cam=False); s.frame_set(f); look.aim(cam, tm_path.path(f / 60)); c = s.cycles; w = s.world
def shot(name):
    t = time.time(); s.render.filepath = "/tmp/time_bench.png"; bpy.ops.render.render(write_still=False); print(f"BENCH {f} {name:34s} {time.time() - t:6.1f} s", flush=True)
print("BENCH bounces", c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, "transparent", c.transparent_max_bounces, "light tree", c.use_light_tree, "adaptive", c.use_adaptive_sampling, c.adaptive_threshold)
shot("first (with loading)"); shot("as it is")
def off(obs):
    k = [o for o in obs if not o.hide_render]
    for o in k: o.hide_render = True
    return k
def group(name, test):
    k = off([o for o in bpy.context.scene.objects if test(o)]); 
    if k: shot(f"without {name} ({len(k)})")
    for o in k: o.hide_render = False
t0 = w.node_tree; bg = [n for n in t0.nodes if n.type == "BACKGROUND"][0]; ln = bg.inputs[0].links[0]; src = ln.from_socket; t0.links.remove(ln); bg.inputs[0].default_value = (.02, .025, .05, 1); shot("plain sky"); t0.links.new(src, bg.inputs[0])
for nm, pre in (("gas", "time_gas"), ("ropes and branches", ("time_rope", "time_branch")), ("golden core", "time_core"), ("people", "time_people"), ("jaguars", "time_jaguar"), ("macaws", "time_macaw"), ("whales", "time_whale"), ("leaves", "time_leaf_cloud"), ("flowers", "time_flower_cloud"), ("bud", "time_bud"), ("our row", "time_us"), ("butterflies", "time_ribbon"), ("star flower", "time_last_flower"), ("tree sprigs", "time_twigs"), ("tree bark", "time_age"), ("curls", "time_hair"), ("stars", "time_stars")): group(nm, lambda o, p=pre: o.name.startswith(p))
sss = []
for m in bpy.data.materials:
    if m.use_nodes:
        for n in m.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED":
                i = n.inputs["Subsurface Weight"]
                if i.links: sss.append((m.node_tree, i, i.links[0].from_socket, None)); m.node_tree.links.remove(i.links[0]); i.default_value = 0
                elif i.default_value > 0: sss.append((m.node_tree, i, None, i.default_value)); i.default_value = 0
shot(f"no subsurface ({len(sss)})")
for t, i, so, v in sss:
    if so: t.links.new(so, i)
    else: i.default_value = v
b = c.transparent_max_bounces; c.transparent_max_bounces = 8; shot("transparent bounces 8"); c.transparent_max_bounces = b; b = c.max_bounces; c.max_bounces = 4; shot("bounces 4"); c.max_bounces = b
