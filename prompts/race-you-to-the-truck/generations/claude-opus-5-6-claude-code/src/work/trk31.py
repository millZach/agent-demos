"""trk31.py: the pickup with its tailgate down, strongly magnified, for film pictures F0..F1 (24 a second), drawn from the same scene and camera as the rough film (scene.py).
FPS=48 F0=.. F1=.. K=which N=of how many  blender -b -P trk31.py -- --size 1280x704 --spp 48 --foge .2 --open --noown
-> raw/t25c (with truck), raw/t25b (same place without it), raw/t25a (its outline), cache/t25_K.json (window and movement of every picture)"""
import os, json
_src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "scene.py")).read().split('if __name__ == "__main__":')[0]
exec(compile(_src, "scene.py", "exec"))
F0, F1, K, N = (int(os.environ[x]) for x in ("F0", "F1", "K", "N")); R = "/root/collie/raw/"; TAG = os.environ.get("TAG", "t28"); WAN = float(os.environ.get("WAN", 640)); t0 = time.time()
for q in "cbai": os.makedirs(R + TAG + q, exist_ok=True)
TR = [o for o in bpy.data.objects if o.name.startswith("Pickup") and not o.hide_render]; print("BUILT, truck parts", len(TR), [o.name for o in TR][:40], flush=True)
LF, BF, TF = (float(os.environ.get(k, d)) for k, d in (("LF", 2.6), ("BF", 3.5), ("TF", 2.4))); BX, BZ = float(os.environ.get("BX", 1.25)), float(os.environ.get("BZ", .15))          # lighter: inside of the bed, blanket, red edge of the tailgate
IN = [o for o in TR if (o.material_slots and o.material_slots[0].material and o.material_slots[0].material.name.startswith("truckliner")) or any(w_ in o.name for w_ in ("blanket", "box", "strap", "rope", "leaves", "needles", "crumbs", "cable", "hook", "pockets"))]
print("INSIDE", sorted(o.name[7:] for o in IN), "| OUTSIDE", sorted(o.name[7:] for o in TR if o not in IN), flush=True)
def lighter(o, k, top):
    a_ = o.data.color_attributes.get("col")
    if a_ is None: print("no colour", o.name); return
    v_ = np.zeros(len(a_.data) * 4, np.float32); a_.data.foreach_get("color", v_); v_ = v_.reshape(-1, 4); m_ = v_[:, :3]; g_ = m_.mean(1, keepdims=True); n_ = g_ + (m_ - g_) * .6 if k > 2 else m_; v_[:, :3] = np.minimum(n_ * k, top); a_.data.foreach_set("color", v_.ravel()); o.data.update()
for o in TR:
    nm = o.name[7:]
    if nm.startswith("blanket"):
        lighter(o, BF, .80); n_ = len(o.data.vertices); p_ = np.zeros(n_ * 3, np.float32); o.data.vertices.foreach_get("co", p_); p_ = p_.reshape(-1, 3); c_ = (p_.min(0) + p_.max(0)) / 2; f_ = np.percentile(p_[:, 2], 2); print("blanket", np.round(p_.min(0), 2), np.round(p_.max(0), 2), "floor", round(float(f_), 3))
        u_, w_ = (p_[:, 0] - c_[0]) / (np.ptp(p_[:, 0]) / 2), (p_[:, 1] - c_[1]) / (np.ptp(p_[:, 1]) / 2); hill = np.clip(1 - (u_ ** 2 + w_ ** 2) / 1.15, 0, 1) ** .8 * (1 + .28 * np.sin(5.1 * u_ + 1.3) + .18 * np.sin(8.7 * u_ - 2.1 + 3 * w_)); BL_ = (o, p_.copy(), c_, float(f_), hill)          # a dog blanket thrown in a heap
    elif nm == "tailgate": lighter(o, TF, .5)
    elif o in IN and o.material_slots[0].material.name.startswith("truckliner"): lighter(o, LF * (1.7 if nm.startswith(("wall", "well", "tailgate inside", "floor")) else 1.0), .34)
    elif nm.startswith("box lid"): lighter(o, 4., .3)
    elif nm.startswith("box"): lighter(o, .8, .3)
def heap(f):
    o, p, c_, f_, hill = BL_; k = 1 - float(C.smooth((f - 926) / 14)); q = p.copy(); q[:, 0] = c_[0] + (p[:, 0] - c_[0]) * (1 + (BX - 1) * k); q[:, 2] = f_ + (p[:, 2] - f_) * (1 + .25 * k) + BZ * hill * (k + .15 * (1 - k)); o.data.vertices.foreach_set("co", q.astype(np.float32).ravel()); o.data.update()
heap(800)
PT = np.concatenate([np.array([list(o.matrix_world @ v.co) for v in list(o.data.vertices)[::max(1, len(o.data.vertices) // 300)]]) for o in TR])
REF = [T @ Vector(p) for p in ((-.8, 0, .7), (.8, 0, .7), (0, 3.5, 1.7))]
def proj(P, i, W=1280., H=704.):
    m = np.array(C.cam_rot[i]); q = (np.asarray(P, float) - np.array(C.cam_pos[i])) @ m; z = -q[:, 2]; s = float(C.lens[i]) / 36 * W; return np.c_[W / 2 + q[:, 0] / z * s, H / 2 - q[:, 1] / z * s], z
sc2 = bpy.data.scenes.new("Outline"); [sc2.collection.objects.link(o) for o in TR]; sc2.collection.objects.link(cam); sc2.camera = cam
r2 = sc2.render; r2.engine = "CYCLES"; r2.film_transparent = True; r2.image_settings.file_format = "PNG"; r2.image_settings.color_mode = "RGBA"; r2.resolution_percentage = 100; r2.use_persistent_data = True; sc2.cycles.samples = 24; sc2.cycles.use_denoising = False; sc2.cycles.device = c.device; sc2.cycles.max_bounces = 0
r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGB"; J = {}
fr = [k for k in list(range(F0, F1 + 1, int(os.environ.get("KS", 2))))[K::N] if not os.path.exists(R + TAG + "i/%04d.png" % k)]
def window(f):
    i = f; p, z = proj(PT, i); a, b = p.min(0), p.max(0); w = b[0] - a[0]; h = b[1] - a[1]; zm = [x for x in (2, 3, 4, 6, 8, 12, 16) if x * w <= WAN] or [2]; zm = zm[-1]; W, H = 1280 * zm, 704 * zm
    x0, x1 = max(0, int((a[0] - .75 * w - 6) * zm)), min(W, int((b[0] + .75 * w + 6) * zm)); y0, y1 = max(0, int((a[1] - .55 * h - 6) * zm)), min(H, int((b[1] + .75 * h + 6) * zm))
    mv = [proj([list(v) for v in REF], j)[0].tolist() for j in (i - 1, i, i + 1)]; J[f] = dict(z=zm, box=[x0, y0, x1, y1], truck=[*a.tolist(), *b.tolist()], ref=mv, dist=float(z.min())); return zm, x0, y0, x1, y1
def border(rr, w): zm, x0, y0, x1, y1 = w; W, H = 1280 * zm, 704 * zm; rr.resolution_x, rr.resolution_y = W, H; rr.use_border = rr.use_crop_to_border = True; e = .01; rr.border_min_x, rr.border_max_x, rr.border_min_y, rr.border_max_y = (x0 + e) / W, (x1 + e) / W, (H - y1 + e) / H, (H - y0 + e) / H
for f in fr: w = window(f); state(f); heap(f / 2); border(r, w); r.filepath = R + TAG + "c/%04d.png" % f; bpy.ops.render.render(write_still=True)
print("WITH %.1f s" % (time.time() - t0), flush=True)
for o in TR: o.hide_render = True
for f in fr: w = window(f); state(f); border(r, w); r.filepath = R + TAG + "b/%04d.png" % f; bpy.ops.render.render(write_still=True)
print("WITHOUT %.1f s" % (time.time() - t0), flush=True)
for o in TR: o.hide_render = False
for f in fr: w = window(f); state(f); heap(f / 2); border(r2, w); r2.filepath = R + TAG + "a/%04d.png" % f; bpy.ops.render.render(write_still=True, scene="Outline")
for o in TR: o.is_holdout = o not in IN
for f in fr: w = window(f); state(f); heap(f / 2); border(r2, w); r2.filepath = R + TAG + "i/%04d.png" % f; bpy.ops.render.render(write_still=True, scene="Outline")
json.dump(J, open("/root/collie/cache/%s_%d.json" % (TAG, K), "w")); print("DONE %.1f s" % (time.time() - t0), flush=True)
