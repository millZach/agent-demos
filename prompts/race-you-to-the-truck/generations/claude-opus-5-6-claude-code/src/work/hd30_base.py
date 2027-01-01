"""hd30_base.py -- who : face of its own on the shared body, all face shapes, teeth, tongue, eyes -> lib/hd30_{who}_base.npz (head frame: origin head joint, +y face, +x right, +z up)"""
import bpy, sys, os, json, glob, gzip, importlib, numpy as np
W = "/root/collie/"; WHO = sys.argv[sys.argv.index("--") + 1]; D = "/root/.config/blender/5.2/extensions/.user/user_default/mpfb/data/"; SYS = "/root/.config/blender/5.2/extensions/user_default/mpfb/data/targets/"
bpy.ops.wm.read_factory_settings(use_empty=True); import addon_utils; addon_utils.enable("bl_ext.user_default.mpfb", default_set=False)
P = "bl_ext.user_default.mpfb.services."; HS = importlib.import_module(P + "humanservice").HumanService; TS = importlib.import_module(P + "targetservice").TargetService
sys.path.insert(0, W + "work"); import hd30_face; FACE = hd30_face.FACE[WHO]
mac = json.load(open(W + "lib/hd30_%s_macro.json" % WHO)); mac.pop("tall"); b = HS.create_human(macro_detail_dict=dict(mac, race=dict(asian=0., caucasian=1., african=0.)), scale=.1)
rig = HS.add_builtin_rig(b, "default", import_weights=True); H0 = np.array(rig.data.bones["head"].head_local); N0 = np.array(rig.data.bones["neck01"].head_local); print("H0", H0, "N0", N0)
kb = b.data.shape_keys.key_blocks; n = len(b.data.vertices)
def co(k): a = np.empty(n * 3, np.float32); k.data.foreach_get("co", a); return a.reshape(-1, 3).astype(float)
base = co(kb[0]); V = base + sum(k.value * (co(k) - base) for k in kb[1:])
def tgt(f):
    t = (gzip.open(f, "rt") if f.endswith("gz") else open(f)).read().split("\n"); d = np.zeros((n, 3))
    for l in t:
        if l and l[0].isdigit(): q = l.split(); d[int(q[0])] = (float(q[1]), -float(q[3]), float(q[2]))
    return d * .1
def find(name):
    for r in (SYS, D + "targets/"):
        g = glob.glob(r + "*/" + name + ".target.gz") + glob.glob(r + "*/" + name + ".target") + glob.glob(r + "*/*/" + name + ".target*")
        if g: return g[0]
    raise SystemExit("no target " + name)
for name, w in FACE.items():
    if name.startswith("*"): V += w * (tgt(find("l-" + name[1:])) + tgt(find("r-" + name[1:])))
    else: V += w * tgt(find(name))
S = {}; sc = .97 if WHO == "woman" else 1.04
for f in sorted(glob.glob(D + "targets/faceunits/*.target*")) + sorted(glob.glob(D + "targets/visemes/*_[0-9][0-9].target*")): S[os.path.basename(f).split(".")[0]] = tgt(f) * sc
names = list(S); DL = np.stack([S[k] for k in names]); print(len(names), "shapes")
G = {g.index: g.name for g in b.vertex_groups}; bones = rig.data.bones; TB = {"neck01": .2, "neck02": .5, "neck03": .8}
def isface(nm):
    q = bones.get(nm)
    while q:
        if q.name == "head": return True
        q = q.parent
    return False
face = {g: isface(g) for g in G.values()}; T = np.zeros(n); body = np.zeros(n, bool); GR = {k: np.zeros(n, np.float32) for k in ("lips", "ears", "scalp")}
for v in b.data.vertices:
    s = t = 0
    for w in v.groups:
        g = G[w.group]
        if g == "body": body[v.index] = 1
        if g in GR: GR[g][v.index] = w.weight
        if g in bones: s += w.weight; t += w.weight * (1 if face[g] else TB.get(g, 0))
    T[v.index] = t / s if s else 0
F = np.array([list(p.vertices) if len(p.vertices) == 4 else list(p.vertices) + [-1] for p in b.data.polygons]); uvl = b.data.uv_layers[0].data; UV = [[tuple(uvl[l].uv) for l in p.loop_indices] for p in b.data.polygons]
R2 = np.hypot(V[:, 0], V[:, 1] - (N0[1] - .01)); keep = body & (V[:, 2] > N0[2] - .035) & ((R2 < .105) | (T > .7)); fk = [i for i, f in enumerate(F) if f[3] >= 0 and keep[f].all()]
turn = lambda p: (p - H0) * [-1, -1, 1]; dturn = lambda d: d * [-1, -1, 1]
def sub(faces, uvs, pos, deltas, extra, level):
    ids = np.unique(faces[faces >= 0]); m = -np.ones(n if pos.shape[0] == n else pos.shape[0], int); m[ids] = np.arange(len(ids)); me = bpy.data.meshes.new("s"); me.from_pydata(pos[ids].tolist(), [], [[int(m[q]) for q in f if q >= 0] for f in faces]); u = me.uv_layers.new(name="UVMap"); u.data.foreach_set("uv", np.array([c for f in uvs for c in f], np.float32).ravel()); me.shade_smooth()
    o = bpy.data.objects.new("s", me); bpy.context.scene.collection.objects.link(o)
    if level: q = o.modifiers.new("S", "SUBSURF"); q.levels = level; q.uv_smooth = "PRESERVE_BOUNDARIES"
    def ev(c):
        me.vertices.foreach_set("co", np.asarray(c, np.float32).ravel()); me.update(); bpy.context.view_layer.update(); return o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    e = ev(pos[ids]); get = lambda e: (lambda a: (e.vertices.foreach_get("co", a), a.reshape(-1, 3).copy())[1])(np.empty(len(e.vertices) * 3, np.float32)); V1 = get(e)
    lt = np.empty(len(e.polygons), int); e.polygons.foreach_get("loop_total", lt); lv = np.empty(len(e.loops), int); e.loops.foreach_get("vertex_index", lv); uv = np.empty(len(e.loops) * 2, np.float32); e.uv_layers[0].data.foreach_get("uv", uv)
    D1 = np.zeros((len(deltas), len(V1), 3), np.float32)
    for i, d in enumerate(deltas):
        if np.abs(d[ids]).max() > 1e-7: D1[i] = get(ev(pos[ids] + d[ids])) - V1
    E1 = [get(ev(np.stack([x[ids]] * 3, 1)))[:, 0] if level == 0 else get(ev(np.stack([x[ids], x[ids] * 0, x[ids] * 0], 1)))[:, 0] for x in extra]; bpy.data.objects.remove(o); return V1, lt, lv, uv.reshape(-1, 2), D1, E1
Vt = turn(V); Dt = dturn(DL); out = dict(names=np.array(names), H0=H0, N0=N0, neck=turn(N0))
v1, lt, lv, uv, d1, e1 = sub(F[fk], [UV[i] for i in fk], Vt, Dt, [T, GR["lips"], GR["ears"], GR["scalp"]], 1); print("skin", v1.shape, len(lt)); out.update(skin_v=v1, skin_lt=lt, skin_lv=lv, skin_uv=uv, skin_d=d1, skin_t=e1[0], skin_lips=e1[1], skin_ears=e1[2], skin_scalp=e1[3])
def clo(f):
    t = open(f).read().split("\n"); sc = np.ones(3); I, Wt, O = [], [], []; on = False; obj = None
    for l in t:
        q = l.split()
        if not q: continue
        if q[0] in ("x_scale", "y_scale", "z_scale"):
            i = "xyz".index(q[0][0]); a, c, dn = int(q[1]), int(q[2]), float(q[3]); ax = {0: 0, 1: 2, 2: 1}[i]; sc[i] = abs(V[a][ax] - V[c][ax]) / dn
        elif q[0] == "obj_file": obj = os.path.join(os.path.dirname(f), q[1])
        elif q[0] == "verts": on = True
        elif on and (q[0].lstrip("-").isdigit()):
            if len(q) == 1: I.append([int(q[0])] * 3); Wt.append([1, 0, 0]); O.append([0, 0, 0])
            elif len(q) >= 6: I.append([int(x) for x in q[:3]]); Wt.append([float(x) for x in q[3:6]]); O.append([float(x) for x in q[6:9]] if len(q) >= 9 else [0, 0, 0])
        elif on and not q[0].lstrip("-").replace(".", "").isdigit(): on = False
    I, Wt, O = np.array(I), np.array(Wt), np.array(O) * sc; O = np.stack([O[:, 0], -O[:, 2], O[:, 1]], 1); pos = (V[I] * Wt[..., None]).sum(1) + O; dl = (DL[:, I] * Wt[None, ..., None]).sum(2)
    vt, fc, fu = [], [], []
    for l in open(obj):
        q = l.split()
        if not q: continue
        if q[0] == "vt": vt.append((float(q[1]), float(q[2])))
        if q[0] == "f": c = [x.split("/") for x in q[1:]]; fc.append([int(x[0]) - 1 for x in c]); fu.append([vt[int(x[1]) - 1] if len(x) > 1 and x[1] else (0, 0) for x in c])
    return pos, dl, np.array([f + [-1] * (4 - len(f)) for f in fc]), fu
for nm, f, lev in (("eyes", "eyes/high-poly/high-poly.mhclo", 1), ("teeth", "teeth/%s/%s.mhclo" % (hd30_face.TEETH[WHO], hd30_face.TEETH[WHO]), 1), ("tongue", "tongue/tongue01/tongue01.mhclo", 1), ("lash", hd30_face.LASH, 0)):
    pos, dl, fc, fu = clo(D + f); v1, lt, lv, uv, d1, _ = sub(fc, fu, turn(pos), dturn(dl), [], lev); print(nm, v1.shape, v1.min(0), v1.max(0)); out.update({nm + "_v": v1, nm + "_lt": lt, nm + "_lv": lv, nm + "_uv": uv, nm + "_d": d1})
np.savez(W + "lib/hd30_%s_base.npz" % WHO, **out); print("head box", out["skin_v"].min(0), out["skin_v"].max(0), "MB", os.path.getsize(W + "lib/hd30_%s_base.npz" % WHO) / 1e6)
