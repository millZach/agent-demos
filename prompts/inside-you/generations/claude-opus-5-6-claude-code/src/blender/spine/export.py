"""Browser file. export.py <part> <level> <outdir>. Reads tmp/<level>/*.npz and tmp/inst/*.npz, layers.json; writes <part>.glb, .json, .bin (y up)."""
import sys, os, json, struct, subprocess, shutil, numpy as np
part, level, outdir = sys.argv[1:4]; HERE = f'/root/work/insideyou/{part}'; os.makedirs(outdir, exist_ok=True); L = json.load(open(f'{HERE}/layers.json'))
yup = lambda a: np.c_[a[:, 0], a[:, 2], -a[:, 1]]
blob, views, acc, meshes, nodes, mats, lay, ins = b'', [], [], [], [], [], [], []
def put(a, target):
    global blob; blob += b'\0' * (-len(blob) % 4); views.append(dict(buffer=0, byteOffset=len(blob), byteLength=a.nbytes, target=target)); blob += a.tobytes(); return len(views) - 1
def mesh(name, v, t, n, colour):
    v, n, t = yup(v).astype(np.float32), yup(n).astype(np.float32), t.astype(np.uint32); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9); i = len(acc)
    acc.extend([dict(bufferView=put(v, 34962), componentType=5126, count=len(v), type='VEC3', min=v.min(0).tolist(), max=v.max(0).tolist()), dict(bufferView=put(n, 34962), componentType=5126, count=len(n), type='VEC3'), dict(bufferView=put(t.ravel(), 34963), componentType=5125, count=t.size, type='SCALAR')])
    mats.append(dict(name=name, pbrMetallicRoughness=dict(baseColorFactor=[*colour, 1], metallicFactor=0, roughnessFactor=.38))); meshes.append(dict(name=name, primitives=[dict(attributes=dict(POSITION=i, NORMAL=i + 1), indices=i + 2, material=len(mats) - 1)])); nodes.append(dict(name=name, mesh=len(meshes) - 1))
FARF = f'{HERE}/tmp/mol/far.json'; FAR = json.load(open(FARF)) if os.path.exists(FARF) else {}
total = 0
for l in L['layers']:
    p = f'{HERE}/tmp/{level}/{l["name"]}.npz'
    if not os.path.exists(p): print('missing', p); continue
    d = np.load(p); mesh(f'{part}.{l["name"]}', d['v'], d['t'], d['n'], l['colour']); total += len(d['t']); lay.append(dict(l, name=f'{part}.{l["name"]}', triangles=len(d['t'])))
for l in L.get('instances', []):
    p, m = f'{HERE}/tmp/inst/{l["file"]}.npy', f'{HERE}/tmp/mol/{l["mesh"]}_web.npz'
    if not (os.path.exists(p) and os.path.exists(m)): print('missing', l['name']); continue
    a = np.load(p).astype(np.float32); d = np.load(m); mesh(f'{part}.{l["mesh"]}', d['v'], d['t'], d['n'], l['colour']) if not any(x['name'] == f'{part}.{l["mesh"]}' for x in meshes) else None
    b = np.c_[a[:, 0], a[:, 2], -a[:, 1], a[:, 3], a[:, 5], -a[:, 4], a[:, 6], a[:, 7]].astype('<f4'); f = f'{part}.{l["file"]}.bin'; b.tofile(f'{outdir}/{f}'); total += len(d['t'])
    far = {}
    if l['mesh'] in FAR:
        q = np.load(f'{HERE}/tmp/mol/{l["mesh"]}_far.npz'); far = dict(mesh_far=f'{part}.{l["mesh"]}_far', far_beyond_units=FAR[l['mesh']]['far_beyond_units'], triangles_far=len(q['t']))
        if not any(x['name'] == far['mesh_far'] for x in meshes): mesh(far['mesh_far'], q['v'], q['t'], q['n'], l['colour']); total += len(q['t'])
    ins.append(dict(l, **far, name=f'{part}.{l["name"]}', mesh=f'{part}.{l["mesh"]}', file=f, count=len(b), triangles=len(d['t'])))
for a, b in L.get('poses', {}).items():
    if not any(x['name'] == f'{part}.{b}' for x in meshes): d = np.load(f'{HERE}/tmp/mol/{b}_web.npz'); mesh(f'{part}.{b}', d['v'], d['t'], d['n'], next(i['colour'] for i in L['instances'] if i['mesh'] == a)); total += len(d['t'])
g = dict(asset=dict(version='2.0', generator='inside-you'), scene=0, scenes=[dict(nodes=list(range(len(nodes))))], nodes=nodes, meshes=meshes, materials=mats, accessors=acc, bufferViews=views, buffers=[dict(byteLength=len(blob))])
j = json.dumps(g).encode(); j += b' ' * (-len(j) % 4); blob += b'\0' * (-len(blob) % 4); raw = f'{HERE}/tmp/{part}_raw.glb'
open(raw, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(j) + len(blob)) + struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(blob), b'BIN\0') + blob)
vw = [dict(x, position=yup(np.array([x['position']]))[0].tolist(), target=yup(np.array([x['target']]))[0].tolist()) for x in L['views']]
for x in vw:
    if 'cut' in x: x['cut'] = {k: yup(np.array([w], float))[0].tolist() for k, w in x['cut'].items()}
json.dump(dict(part=part, nm_per_unit=L['nm_per_unit'], slice_nm=L.get('slice_nm', 50), up='y', poses={f'{part}.{a}': f'{part}.{b}' for a, b in L.get('poses', {}).items()}, layers=lay, instances=ins, views=vw, notes=L.get('notes', [])), open(f'{outdir}/{part}.json', 'w'), indent=1)
subprocess.check_call(['node', f'/root/work/insideyou/spine/pack.mjs', raw, f'{outdir}/{part}.glb']); print('triangles', total, 'glb MB', round(os.path.getsize(f'{outdir}/{part}.glb') / 1e6, 2), 'layers', len(lay), 'instances', sum(i['count'] for i in ins))
