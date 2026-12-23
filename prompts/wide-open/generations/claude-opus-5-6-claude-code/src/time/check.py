"""Does everything build, and where does it stand? No picture, no graphics card, 4 threads:
  blender -b --factory-startup -t 4 --python-exit-code 3 -P time/check.py -- vine,bud 2330,2360,2392        then: py/bin/python time/check.py look/time/check.npz  -> check.jpg (all of it: time/check.sh vine,bud 2330,2360)
It writes what our eyes see (camera space) to look/time/check.npz; the second call draws it as a plain drawing."""
import sys
import numpy as np


def draw(path):
    from PIL import Image, ImageDraw
    d = np.load(path, allow_pickle=True); fr = d["frames"]; W, H = 640, 360; cols = 3; sh = Image.new("RGB", (cols * W, H * -(-len(fr) // cols)))
    C = dict(PEOPLE=(255, 250, 120), leaf=(70, 150, 40), wf=(235, 110, 110), macaw=(50, 170, 190), tendril=(200, 160, 60), other=(60, 45, 40), bud=(240, 150, 170), sepal=(90, 140, 50), calyx=(90, 140, 50), core=(230, 140, 60), rope=(150, 125, 60), branch=(130, 110, 50), morpho=(60, 90, 230), fl=(70, 150, 40), us=(230, 180, 140), sprig=(240, 170, 150))
    pick = lambda n: next((c for k, c in C.items() if k in n), C["other"])
    for n, f in enumerate(fr):
        im = Image.new("RGB", (W, H), (60, 60, 110)); dr = ImageDraw.Draw(im); k = d[f"k{f}"]; items = []; pr = lambda p: (W / 2 + p[..., 0] / -p[..., 2] / k * W / 2, H / 2 - p[..., 1] / -p[..., 2] / k * W / 2)
        for name, v, q in d[f"m{f}"]:
            c = np.array(pick(name)); p = v[q]; ok = (p[..., 2] < -.2).all(1); p = p[ok]
            if not len(p): continue
            nn = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); nn /= np.linalg.norm(nn, axis=1)[:, None] + 1e-9; X, Y = pr(p); z = -p[..., 2].mean(1); s = .55 + .45 * np.abs(nn[:, 2]); inn = (X.max(1) > 0) & (X.min(1) < W) & (Y.max(1) > 0) & (Y.min(1) < H)
            items += [(z[i], list(zip(X[i], Y[i])), tuple((c * s[i]).astype(int))) for i in np.where(inn)[0]]
        for name, p, r in d[f"i{f}"]:
            if p[2] > -.2: continue
            x, y = pr(p); R = r / -p[2] / k * W / 2
            if -R < x < W + R and -R < y < H + R: items.append((-p[2], (x - R, y - R, x + R, y + R), pick(name)))
        for z, g, c in sorted(items, key=lambda a: -a[0]): dr.ellipse(g, fill=c) if isinstance(g, tuple) else dr.polygon(g, fill=c)
        dr.text((5, 3), str(f), fill=(255, 255, 255)); sh.paste(im, (n % cols * W, n // cols * H))
    sh.save(path[:-4] + ".jpg", quality=90); print(sh.size)


def main():
    sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/time"]
    import bpy, look, scene, tm_path, math, time
    a = look.args(); F = [int(x) for x in a[1].split(",")]; look.empty(); look.RANGE = (min(F), max(F)); t = time.time(); S = scene.build("rough", None if a[0] == "all" else a[0].split(",")); scene.animate(S, min(F), max(F), cam=False); print(f"built in {time.time() - t:.1f} s", flush=True); out = {"frames": np.array(F)}
    body = {}
    for f in F:
        t = time.time(); bpy.context.scene.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); e = tm_path.path(f / 60); M = np.linalg.inv(np.array(e["m"])); ms, ins, cnt = [], [], {}
        for i in dg.object_instances:
            o = i.object; n = o.name; W = M @ np.array(i.matrix_world)
            if o.type != "MESH" or not (n.startswith("time_") or i.is_instance): continue
            if not n.startswith("time_"): n = "PEOPLE " + n
            if not i.is_instance and len(o.data.vertices) > 9000 and "rope" not in n and "age" not in n:          # people and silk: a cloud of dots is enough
                me = o.data; v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3)[::max(1, len(me.vertices) // 2500)] @ W[:3, :3].T + W[:3, 3]; ins += [(n, p, .022) for p in v]; cnt[n] = 1; continue
            if n.startswith("PEOPLE"):
                if o.data.name not in body: v = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", v); v = v.reshape(-1, 3); body[o.data.name] = v[::max(1, len(v) // 260)]
                s = float(np.linalg.norm(W[:3, 0]))
                if s > .05 and W[2, 3] > -75: ins += [(n, p, .035 * s) for p in body[o.data.name] @ W[:3, :3].T + W[:3, 3]]
                continue
            if i.is_instance or n.startswith("time_us"):
                s = float(np.linalg.norm(W[:3, 0])); r = max(o.dimensions) if not i.is_instance else s * max(np.ptp(np.array(o.bound_box), axis=0)) * .33; cnt[n.rstrip("0123456789")] = cnt.get(n.rstrip("0123456789"), 0) + (r > .02); ins.append((n, W[:3, 3], r)) if r > .02 else None; continue
            me = o.data; v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3) @ W[:3, :3].T + W[:3, 3]; me.calc_loop_triangles(); q = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", q); assert np.isfinite(v).all(), n
            if len(q): ms.append((n, v.astype(np.float32), q.reshape(-1, 3)))
        for n, v, q in ms:          # large things that are not vine or tree: say what they are
            z = -v[:, 2]; ok = z > .3
            if ok.any() and not n.startswith(("time_rope", "time_branch")): x = v[ok, 0] / z[ok]; y = v[ok, 1] / z[ok]; inn = (np.abs(x) < .75) & (np.abs(y) < .42); big = f"{n} {inn.sum()} pts x {x[inn].min():.2f}..{x[inn].max():.2f} y {y[inn].min():.2f}..{y[inn].max():.2f} {z[ok][inn].min():.1f} m" if inn.any() else ""; (len(sys.argv) and big and not n.startswith("time_age") or (big and n[-2:] in ("29", "28"))) and print("   SEES", big, flush=True)
        warn = [f"{o.name}: {w.message}" for o in bpy.context.scene.objects for m in o.modifiers if m.type == "NODES" for w in getattr(m, "node_warnings", [])]
        kk = math.tan(math.radians(e["hfov"]) / 2); ins = [q for q in ins if q[1][2] < -.2 and abs(q[1][0]) < -q[1][2] * kk + q[2] and abs(q[1][1]) < -q[1][2] * kk * .5625 + q[2]]
        out[f"m{f}"] = np.array(ms + [None], dtype=object)[:-1]; out[f"i{f}"] = np.array(ins + [None], dtype=object)[:-1]; out[f"k{f}"] = math.tan(math.radians(e["hfov"]) / 2); print(f, f"{time.time() - t:.1f} s", "kinds seen:", len(cnt), "warnings:", warn[:4], flush=True)
    np.savez("/root/work/wideopen/look/time/check.npz", **out)


if __name__ == "__main__":
    draw(sys.argv[1]) if sys.argv[-1].endswith(".npz") else main()
