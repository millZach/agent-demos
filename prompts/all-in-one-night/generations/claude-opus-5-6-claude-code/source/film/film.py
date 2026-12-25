"""draw any film frames. blender -b --factory-startup -t 8 --python-exit-code 3 -P film.py -- --frames 0:240:2[,300:360:2] --w 640 --samples 16 --out /abs/folder --blur 0 --parts all --fmt png8
--parts all or a comma list of tree,lights,valley,snowfall,clumps,worlds,extras,star,ridge ; --fmt png8 | png16 | exr ; --max N pictures per process ; --root /folder/ reads the scene files from a frozen copy ; --glow strength (0 = off) ; --order coarse | film ; --save file.blend writes the assembled scene instead of drawing
Stops before the first picture if an image or cache file of a loaded part is missing. Pictures that exist are skipped; every picture is written under a temporary name and then renamed."""
import sys, os, time, subprocess, mathutils; _r = sys.argv[sys.argv.index("--root") + 1] if "--root" in sys.argv else ""
sys.path.insert(0, _r + "/common" if os.path.exists(_r + "/common/kit.py") else "/root/work/christmas/common"); import kit; from kit import *      # a frozen copy brings its own law and kit
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from shift import shift, everything
W = "/root/work/christmas/"; HERE = W + "film/"; T0 = time.time()
a = args(frames="0:240:2", w="640", samples="16", out=HERE + "tmp/try", blur="0", parts="all", fmt="png8", max="100000", save="", noise=".02", name="film", stand="", root=W, glow=".5", glowon="CPU", order="coarse", trim="1")
SRC = os.path.join(os.path.abspath(a["root"]), "")          # where the scene files are read: the project folder, or a frozen copy of it
ALL = "tree,lights,valley,snowfall,clumps,worlds,extras,star,ridge"; PARTS = (ALL if a["parts"] == "all" else a["parts"]).split(","); OUT = os.path.abspath(a["out"]); os.makedirs(OUT, exist_ok=True); EXT = "exr" if a["fmt"] == "exr" else "png"
FR = sorted({f for p in a["frames"].split(",") for f in (range(*[int(x) for x in p.split(":")]) if ":" in p else [int(p)]) if 0 <= f < NF}); path = lambda f: f"{OUT}/{a['name']}_{f:04d}.{EXT}"
def ram(what):
    m = dict(l.split(":") for l in open("/proc/self/status") if l.startswith("Vm") or l.startswith("Rss")); g = lambda k: int(m[k].split()[0]) / 1048576; print(f"MEMORY {what}: now {g('VmRSS'):.2f} GB (own {g('RssAnon'):.2f}), most so far {g('VmHWM'):.2f} GB", flush=True)
todo = [f for f in FR if not os.path.exists(path(f))][:int(a["max"])]
if not todo and not a["save"]: print("nothing to do", len(FR)); sys.exit(0)
w = int(a["w"]); h = w * 9 // 16; s = clean(); film_camera(s, w, h, sorted({f + d for f in todo for d in (-1, 0, 1)})); moonlight(s); root = s.collection
def settled(p): return os.path.exists(p) and time.time() - os.path.getmtime(p) > 10
def seen(X, r, f, m=.15):
    x, y, d = project(f, X)
    if d < .3: return False
    q = r / d * LENS / SENSOR * 2560; m = m * 1440; return -q - m < x < 2560 + q + m and -q - m < y < 1440 + q + m
def near(k, f): return f < T_STAR * 60 and np.linalg.norm(GLOBES[k] - camera(f)[0]) < 30          # on the way out, once the star is lit, all ten are picture cards: no change on screen, wherever the pieces are cut
real = [any(near(k, f) and seen(GLOBES[k], 1.1, f) for f in FR) for k in range(NW)]          # over the whole piece, not only what is left: a repeated start must load the same globes, or their light flickers between even and odd pictures
star = max(FR) >= (T_ON[-1] + 1) * 60; used = []
ridge = any(f >= (T_BOTTOM + .5) * 60 and camera(f)[0][1] < -127 for f in FR)      # behind the camera until then, and costs about 7 s a picture
_bring = kit.bring
def bring(blend, name):
    """kit.bring, and what was built with the old clock (moon, star, ridge: law.SHIFT) runs that many pictures later"""
    k = blend.split("/")[-2]; k = k[2:] if k.startswith("w_") else k; n = SHIFT.get(k, 0) if name in ("WORLD", "STAR", "RIDGE") else 0; before = everything(); c = _bring(blend, name)
    if n: print("LATER", k, n, "pictures", shift(everything() - before, n), flush=True)
    return c
kit.bring = bring                                        # place_world uses it too
def fetch(p, n):
    if p in a["stand"].split(","): return None
    b = {"tree": "tree/tree.blend", "lights": "tree/lights.blend", "valley": "valley/valley.blend", "snowfall": "valley/snowfall.blend", "clumps": "valley/clumps.blend", "extras": "film/extras.blend", "star": "star/star.blend", "ridge": "ridge/ridge.blend"}[p]
    for _ in range(3):
        if not os.path.exists(SRC + b): return None
        if settled(SRC + b):
            try: c = bring(SRC + b, n); root.children.link(c); used.append(p); ram(p); return c
            except Exception as e: print("could not read", b, e, flush=True); return None
        time.sleep(6)
# ---- outside
if "tree" in PARTS: fetch("tree", "TREE")
if "lights" in PARTS: fetch("lights", "LIGHTS")
if "snowfall" in PARTS: fetch("snowfall", "SNOWFALL")
if "clumps" in PARTS and any(T_STAR * 60 <= f <= (T_BOTTOM + 2) * 60 for f in FR): fetch("clumps", "CLUMPS")          # snow that slides off the boughs when the light arrives
if "valley" in PARTS and fetch("valley", "VALLEY"):
    with bpy.data.libraries.load(SRC + "valley/valley.blend") as (x, y): y.worlds = ["valley night"]
    s.world = y.worlds[0]
# ---- the extra globes, and room for them in the needles, bulbs and cable
EX = None
if "extras" in PARTS and fetch("extras", "EXTRAS"): EX = np.load(SRC + "film/extras.npz")["C"]
def away(P, r):
    ok = np.ones(len(P), bool)
    for c in EX: ok &= ((P - c) ** 2).sum(1) > r * r
    return ok
def thin(o, reach, r):
    """keep only the points of an instancer mesh whose copy stays out of the extra globes"""
    m = o.data; n = len(m.vertices); P = np.zeros(n * 3, np.float32); m.vertices.foreach_get("co", P); P = P.reshape(-1, 3); A = {}
    for t in m.attributes:
        if t.domain == "POINT" and t.name != "position" and t.name[0] != ".": k = "vector" if t.data_type == "FLOAT_VECTOR" else "value"; v = np.zeros(n * (3 if k == "vector" else 1), np.int32 if t.data_type == "INT" else np.float32); t.data.foreach_get(k, v); A[t.name] = (t.data_type, k, v.reshape(n, -1))
    e = A["rot"][2]; sz = A["size"][2][:, 0]; cy, sy, cz, sz_ = np.cos(e[:, 1]), np.sin(e[:, 1]), np.cos(e[:, 2]), np.sin(e[:, 2]); X = np.stack([cz * cy, sz_ * cy, -sy], 1); ok = np.ones(n, bool)     # x axis of an XYZ euler
    for u in reach: ok &= away(P + X * (sz * u)[:, None], r)
    q = bpy.data.meshes.new(m.name + " thin"); q.vertices.add(int(ok.sum())); q.vertices.foreach_set("co", P[ok].ravel())
    for nm, (ty, k, v) in A.items(): q.attributes.new(nm, ty, "POINT").data.foreach_set(k, v[ok].ravel())
    o.data = q; return n - int(ok.sum())
if EX is not None:
    r = []
    if "tree" in used: r.append(thin(bpy.data.objects["tree sprays"], (.1, .45, .85), 1.08))
    if "lights" in used:
        r.append(thin(bpy.data.objects["bulbs"], (0,), .98)); import bmesh; m = bpy.data.objects["cable"].data; P = np.zeros(len(m.vertices) * 3, np.float32); m.vertices.foreach_get("co", P); ix = np.nonzero(~away(P.reshape(-1, 3), .93))[0]; b = bmesh.new(); b.from_mesh(m); b.verts.ensure_lookup_table(); bmesh.ops.delete(b, geom=[b.verts[i] for i in ix], context="VERTS"); b.to_mesh(m); b.free()
    print("made room: sprays, bulbs", r, flush=True); ram("room")
# ---- worlds: the real ones when the camera is near, their pictures otherwise
def standin(k):
    c = coll("STANDIN " + WORLDS[k]); e = globe_shell("globe " + WORLDS[k], c, GLOBES[k]); n = N("glow " + WORLDS[k]); st = n("Value"); m = n.out(n("Emission", None, Color=COL[WORLDS[k]], Strength=n.math("MULTIPLY", st.outputs[0], n.ramp(n("TexNoise", None, Vector=n("TexCoord").outputs["Object"], Scale=3.0, Detail=5).outputs[0], [(.3, .25), (.7, 1.0)]))))
    key(st.outputs[0], "default_value", [(T_ON[k], .04), (T_ON[k] + .3, 1.3)]); b = ball("glow " + WORLDS[k], .42, c, m); b.parent = e; l = lamp("KEYLIGHT stand " + WORLDS[k], c, (0, -.1, .5), 0, COL[WORLDS[k]], .05); l.parent = e; key(l.data, "energy", [(T_ON[k], 0.0), (T_ON[k] + .3, 18.0)])
    fl = ball("floor " + WORLDS[k], .785, c, pbr("floor " + WORLDS[k], (.55, .58, .62), .8)); me = fl.data; import bmesh; b = bmesh.new(); b.from_mesh(me); bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=(0, 0, -.35), plane_no=(0, 0, 1), clear_outer=True); bmesh.ops.holes_fill(b, edges=[x for x in b.edges if x.is_boundary]); b.to_mesh(me); b.free(); fl.parent = e
if "worlds" in PARTS:
    for k in range(NW):
        q = SRC + f"w_{WORLDS[k]}/world.blend"
        if real[k]:
            if settled(q) and WORLDS[k] not in a["stand"].split(","):
                try: place_world(k, q, coll("AT " + WORLDS[k])); used.append(WORLDS[k]); ram(WORLDS[k]); continue
                except Exception as e: print("could not read", q, e, flush=True)
            standin(k); used.append("standin:" + WORLDS[k])
    if not any(real):                                    # far away: glass with a picture inside
        for p in ("SEVEN",):
            if os.path.exists(SRC + "film/extras.blend"): root.children.link(bring(SRC + "film/extras.blend", "SEVEN")); used.append("ten cards")
            else: [standin(k) for k in range(NW)]
# ---- star and ridge
def star_stand():
    c = coll("STAR STANDIN"); V = []; F = []; n = 10
    for z in (0,): V += [(math.sin(i * math.pi / 5) * (STAR_R if i % 2 == 0 else .86), 0, math.cos(i * math.pi / 5) * (STAR_R if i % 2 == 0 else .86)) for i in range(n)]
    V += [(0, -.62, 0), (0, .62, 0)]; F = [((i + 1) % n, i, n) for i in range(n)] + [(i, (i + 1) % n, n + 1) for i in range(n)]
    g = N("star glass"); fr = g("Fresnel", None, IOR=1.4).outputs[0]; v = g("Value"); st = v.outputs[0]; key(st, "default_value", [(T_CLICK, .015), (T_STAR, .3), (T_STAR + 1.4, 5.0)])
    m = g.out(g("MixShader", None, Fac=fr, i1=g("AddShader", None, i0=g("BsdfTransparent", None, Color=(.85, .88, .90)), i1=g("Emission", None, Color=(1, .74, .42), Strength=st)), i2=g("BsdfGlossy", None, Roughness=.05))); o = mesh("star", V, F, c, m, False); o.location = STAR
    br = brass("star brass"); [tube(f"seam {i}", [STAR + V[i], STAR + V[j]], .022, c, br, 8) for i in range(n) for j in ((i + 1) % n, n)]
    l = lamp("star light", c, tuple(STAR), 0, WARM, .8); key(l.data, "energy", [(T_CLICK, 0), (T_STAR, 200), (T_STAR + 1.4, 5000)])
def trim(c, X):
    """pictures on small things of a part keep only the pixels this piece can show (in memory, the files stay): twice the height of the thing on the screen when the camera is nearest, never under 128"""
    dm = min(np.linalg.norm(np.asarray(X) - camera(f)[0]) for f in FR) - 1.3          # over the whole piece, so that a repeated start decides the same
    if dm < 20: return          # near by it would save little, and changed pictures stay in memory a second time
    for o in c.all_objects:
        for m in o.modifiers:
            if m.type == "SUBSURF": m.render_levels = m.levels = 0
    q = LENS / SENSOR * 2560 / max(dm, 1); need = {}; n0 = n1 = 0
    def pics(t, seen_):
        for n in t.nodes if t else ():
            if n.type == "TEX_IMAGE" and n.image: yield n.image
            elif n.type == "GROUP" and n.node_tree and n.node_tree not in seen_: seen_.add(n.node_tree); yield from pics(n.node_tree, seen_)
    for o in c.all_objects:
        if o.type != "MESH": continue
        b = np.array([o.matrix_world @ mathutils.Vector(v) for v in o.bound_box]); px = np.linalg.norm(b.max(0) - b.min(0)) * q
        for m in {x.material for x in o.material_slots if x.material}:
            for i in pics(m.node_tree, set()): need[i] = max(need.get(i, 0), 1024 if m.name.startswith("tx ") else 2 * px)          # "tx": planks and stone that repeat
    for i, p in need.items():
        if i.source != "FILE" or not i.size[0]: continue
        k = max(i.size); b = i.size[0] * i.size[1] * (16 if i.is_float else 4) / 2**20; n0 += b; w_ = k
        while w_ / 2 >= max(p, 128): w_ //= 2
        if w_ < k: i.scale(max(1, i.size[0] * w_ // k), max(1, i.size[1] * w_ // k)); b = b * (w_ / k) ** 2
        n1 += b
    print("TRIM", c.name, "nearest %.1f m, pictures %.0f MB, now %.0f MB" % (dm, n0, n1), flush=True)
if star and "star" in PARTS:
    c = fetch("star", "STAR")
    if c:
        if a["trim"] == "1": bpy.context.view_layer.update(); trim(c, STAR)
        e = bpy.data.objects.new("at star", None); root.objects.link(e); e.location = STAR
        for o in c.all_objects:
            if o.parent is None: o.parent = e
    else: star_stand(); used.append("standin:star")
if ridge and "ridge" in PARTS and not fetch("ridge", "RIDGE"):
    c = coll("RIDGE STANDIN"); dk = pbr("dark coat", (.10, .008, .006), .8); br = pbr("deer", (.05, .03, .018), .8); used.append("standin:ridge")
    ball("body", .42, c, dk).location = FIGURE + (0, 0, 1.75); ball("head", .17, c, dk).location = FIGURE + (0, 0, 2.38)
    for i in range(8): x = FIGURE[0] + (.6 if i % 2 else -.6); y = -144.3 + 2.75 * (i // 2); o = ball(f"deer {i}", .5, c, br, 24, 16); o.location = (x, y, float(ground(x, y)) + 1.15); o.scale = (.42, 1.2, .5)
# ---- lens blur (lead, 16:02): none before 53.5 s; focus 14 m at f/2.8, faded in 53.5 to 55; between 55.7 and 57.2 the focus moves to Santa's back and stays there
d = s.camera.data; ease = lambda x: (lambda u: u * u * (3 - 2 * u))(float(np.clip(x, 0, 1))); BACK = FIGURE + (0, 0, 1.9)
if max(todo) >= 53.5 * 60:
    d.dof.use_dof = True
    for f in todo:
        q = f / 60; p, _ = camera(f); v = ease((q - 53.5) / 1.5); u = ease((q - 55.7) / 1.5); d.dof.focus_distance = 1 / ((1 - u) / 14 + u / np.linalg.norm(BACK - p))
        d.dof.aperture_fstop = 1 / max(v / 2.8, 1 / 128); d.dof.keyframe_insert("focus_distance", frame=f); d.dof.keyframe_insert("aperture_fstop", frame=f)          # the opening itself is eased
# ---- a subdivision modifier is worked out inside Cycles and took 4 GB and 26 s for three small camels: bake it into the mesh, or warn when the mesh moves by itself
for o in list(bpy.data.objects):
    sb = [m for m in o.modifiers if m.type == "SUBSURF" and m.show_render]
    if o.type != "MESH" or not sb or not o.users_scene: continue
    if len(o.modifiers) > 1 or o.data.shape_keys or (o.data.animation_data and o.data.animation_data.action): print("WARNING, may need much memory: subdivision modifier on", o.name, [m.type for m in o.modifiers], flush=True); continue
    sb[0].levels = sb[0].render_levels; bpy.context.view_layer.update(); q = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()), preserve_all_data_layers=True, depsgraph=bpy.context.evaluated_depsgraph_get()); o.modifiers.clear(); o.data = q; print("subdivision baked into", o.name, len(q.polygons), "faces", flush=True)
# ---- outside files: a frozen copy holds them all; whatever a scene names in the project folder is read from the copy, and nothing else is allowed
FROZEN = os.path.normpath(SRC) != os.path.normpath(W); lost = []
def back(name, p, seq=False):
    q = os.path.normpath(bpy.path.abspath(p))
    if FROZEN and not q.startswith(SRC): q = SRC + os.path.relpath(q, W) if q.startswith(W) else q
    if FROZEN and not q.startswith(SRC): lost.append(f"{name}: outside the frozen copy: {q}")
    elif not os.path.exists(q) and not (seq and os.path.isdir(os.path.dirname(q)) and os.listdir(os.path.dirname(q))): lost.append(f"{name}: missing: {q}")
    return q
for q in bpy.data.images:
    if q.users and q.source in ("FILE", "SEQUENCE", "MOVIE", "TILED") and q.filepath and q.filepath != "<builtin>" and not q.packed_file and not len(q.packed_files):
        n = back(q.name, q.filepath, q.source != "FILE")
        if n != q.filepath: q.filepath = n
for q in list(bpy.data.volumes) + list(bpy.data.cache_files):
    n = back(q.name, q.filepath, q.is_sequence)
    if n != q.filepath: q.filepath = n
for o in bpy.data.objects:
    for m in o.modifiers:
        if getattr(m, "filepath", ""): m.filepath = back(f"{o.name} {m.name}", m.filepath)
if lost: print("NOTHING DRAWN,", len(lost), "outside files are not where they should be:", *lost[:20], sep="\n  ", flush=True); sys.exit(4)          # no pink picture ever
e = bpy.data.objects.get("snow follows")          # the box of falling snow goes where today's camera law goes (the flakes stand in the world, only the box moves)
if e:
    e.animation_data_clear()
    for f in sorted({f + d_ for f in todo for d_ in (-1, 0, 1)}): e.location = camera(f)[0]; e.keyframe_insert("location", frame=f)
cycles(s, int(a["samples"]), a["blur"] == "1", noise=float(a["noise"])); s.cycles.volume_biased = bool(ridge); i = s.render.image_settings
if float(a["glow"]): glow(s, float(a["glow"])); s.render.compositor_device = a["glowon"]
if a["fmt"] == "exr": i.file_format = "OPEN_EXR"; i.color_depth = "16"; i.exr_codec = "DWAA"
else: i.file_format = "PNG"; i.color_depth = "16" if a["fmt"] == "png16" else "8"; i.compression = 15
s.render.use_file_extension = False; print("BUILT", round(time.time() - T0, 1), "s", used, "frames", min(todo), max(todo), len(todo), flush=True)
ram("built")
if a["save"]: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a["save"])); sys.exit(0)
slow = sorted({f"{m.name} ({n.type})" for m in bpy.data.materials if m.use_nodes and m.users for t in [m.node_tree] + [n.node_tree for n in m.node_tree.nodes if n.type == "GROUP" and n.node_tree] for n in t.nodes if n.type in ("AMBIENT_OCCLUSION", "BEVEL")})
if slow: print("WARNING, slow start: Ambient Occlusion or Bevel node in", len(slow), "materials:", *slow, sep="\n  ", flush=True)
if a["order"] == "coarse":                                # every 16th picture first, then the 8ths between them ...: the film can be watched early, movie.sh holds what is missing
    ix = {f: i for i, f in enumerate(FR)}; todo.sort(key=lambda f: (-min(4, (ix[f] & -ix[f]).bit_length() - 1 if ix[f] else 4), f))
def card():
    try: return sum(int(l.split(",")[1]) for l in subprocess.run(["nvidia-smi", "--query-compute-apps=pid,used_memory", "--format=csv,noheader,nounits"], capture_output=True, text=True).stdout.splitlines() if int(l.split(",")[0]) == os.getpid())
    except Exception: return -1
for n, f in enumerate(todo):
    if os.path.exists(path(f)): continue
    t = time.time(); s.frame_set(f); ts = time.time() - t; (ram("first frame_set") if n == 0 else None); tmp = f"{OUT}/.{a['name']}_{f:04d}.{os.getpid()}.tmp"; s.render.filepath = tmp; bpy.ops.render.render(write_still=True); os.replace(tmp, path(f)); (ram(f"after picture {n + 1}") if n in (0, 1, 4) or n == len(todo) - 1 else None); print("DREW", f, round(time.time() - t, 2), "s (scene", round(ts, 2), ")", (str(card()) + " MB") if n in (0, len(todo) - 1) or len(todo) < 20 else "", flush=True)
print("DONE", len(todo), round(time.time() - T0, 1), "s")
