"""take.py <part>: copies a finished part into the page and adds what only the viewer needs. Run on the cluster in web/."""
import json, math, os, shutil, sys
p = sys.argv[1]; src = f'/root/done/insideyou/{p}/'; dst = f'dist/parts/{p}/'; os.makedirs(dst, exist_ok=True); j = json.load(open(src + p + '.json'))
MITO_OUTSIDE = {'vdac', 'tom'}
if p == 'mito':
    CAP = {'mito.inner': [0.60, 0.49, 0.36], 'mito.outer': [0.64, 0.55, 0.42], 'mito.matrix': [0.115, 0.052, 0.030], 'mito.ims': [0.13, 0.075, 0.045]}
    for l in j['layers']:
        if l['name'] == 'mito.inner': l['colour'] = [0.50, 0.335, 0.265]; l['bump']['height_units'] *= 0.3
        if l['name'] == 'mito.outer': l['bump']['height_units'] *= 0.5
        l['cap_colour'] = CAP[l['name']]; l['recess'] = {'mito.matrix': 0.09, 'mito.ims': 0.05}.get(l['name'], 0)
    for i in j['instances']:
        i['look'] = {'wet': 0.6, 'glow': [c ** 0.6 * 0.75 for c in i['colour']], 'depth': 1.8}
        i['whole'] = i['name'] != 'nucleoid'; i.pop('tile', None)
        if i['name'] not in MITO_OUTSIDE: i['sunk'] = 0.09
    import numpy as np; from scipy.spatial.transform import Rotation as Ro                                                    # proteins of the cell fluid that gather around the outside, as in the Blender pictures
    for near, like in (('near_a', 'gdh'), ('near_b', 'mdh')):
        a = np.load(f'/root/work/insideyou/mito/out/p/{near}.npy'); a[:, :3] = np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1); a[:, 3:7] = (Ro.from_quat([-2 ** -.5, 0, 0, 2 ** -.5]) * Ro.from_quat(a[:, 3:7])).as_quat(); a.astype('<f4').tofile(dst + f'mito.{near}.bin')
        s = dict(next(i for i in j['instances'] if i['name'].split('.')[-1] == like), name=near, file=f'mito.{near}.bin', count=len(a)); s.pop('sunk', None); j['instances'].append(s)
if p == 'spine':
    for l in j['layers']:
        if l['cap'] == 'filling': l['recess'] = {'spine.mito_matrix': 0.04, 'spine.er_lumen': 0.05}.get(l['name'], 0.08); l['cap_colour'] = [c * 0.34 for c in l['colour']]; l['shrink'] = 0.012; l['look'] = {'packed': 0.085} if 'cytosol' in l['name'] else {}
    INSIDE = {'spine.vesicles', 'spine.actin', 'spine.camkii', 'spine.ribosomes', 'spine.aldolase', 'spine.calbindin'}
    for i in j['instances']:
        i['whole'] = i['name'] != 'spine.vesicles'; i['look'] = {'wet': 0.5, 'depth': 0.4}
        if i['name'] in INSIDE: i['sunk'] = 0.08
if p == 'membrane':
    j['slice_nm'] = 10                                     # the patch is only some tens of nm wide: a thinner slice, as in electron tomography
    for l in j['layers']: l['only_micro'] = True; l['em_grey'] = 0.80
    for i in j['instances']:
        i['whole'] = True; i['look'] = {'wet': 0.55, 'depth': 0.5}; n = i['name'].split('.')[1]                    # the stain sticks to the heads, not to the fatty tails
        i['em_grey'], i['inside_grey'] = (0.06, 0.80) if n.startswith('head') else (0.86, 0.80) if n.startswith('tail') or n == 'cholesterol' else (0.30, 0.95)
# the same cameras as the Blender pictures (z up, angle across the width of 16 to 10) in the page's terms (y up, angle from bottom to top)
Y = lambda q: [round(q[0], 4), round(q[2], 4), round(-q[1], 4)]
V = json.load(open(f'/root/work/insideyou/{p}/views.json')); V = V if isinstance(V, list) else [dict(name=k, **v) for k, v in V.items()]; NAMES = {'spine': ['whole', 'synapse', 'cut', 'cutclose', 'end'], 'membrane': ['whole', 'close', 'cut', 'cutclose']}.get(p, [v['name'] for v in V]); old = {v['name']: v for v in j['views']}
flat = next((v['cut'] for v in j['views'] if 'cut' in v), None); views = []
for n in NAMES:
    v = next(x for x in V if x['name'] == n); w = dict(name={'cutclose': 'cut, close', 'end': 'cut end'}.get(n, n), position=Y(v['position']), target=Y(v['target']), fov=round(math.degrees(2 * math.atan(math.tan(math.radians(v['fov'] / 2)) * 0.625)), 2))
    if isinstance(v.get('cut'), list): w['cut'] = dict(point=Y(v['cut'][0]), normal=Y(v['cut'][1]))
    elif v.get('dir') or n.startswith('cut'): w['cut'] = flat
    if v.get('hide') or old.get(n, {}).get('hide'): w['hide'] = v.get('hide') or old[n]['hide']
    views.append(w)
j['views'] = views; j['grit'] = {'mito': 0.16, 'spine': 0.20, 'membrane': 0.016}[p]      # grain of the cell fluid in the microscope view, in units
json.dump(j, open(dst + p + '.json', 'w'), separators=(',', ':'))
for f in os.listdir(src):
    if f.endswith('.bin'): shutil.copy(src + f, dst + f)
print(p, 'taken')
