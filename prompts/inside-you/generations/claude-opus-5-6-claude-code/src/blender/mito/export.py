"""Browser files. python export.py <mesh dir> <prot dir> <place dir or -> <out dir>    Blender z up becomes glTF y up: (x, y, z) -> (x, z, -y)."""
import os; os.environ.setdefault('OPENBLAS_NUM_THREADS', '2')
import sys, json, subprocess, numpy as np
MD, PD, PL, OUT = sys.argv[1:5]; HERE = os.path.dirname(os.path.abspath(__file__)); os.makedirs(OUT, exist_ok=True); T = 'tmp/pack'; os.makedirs(T, exist_ok=True)
yup = lambda v: np.c_[v[:, 0], v[:, 2], -v[:, 1]]
from scipy.spatial.transform import Rotation as Ro
QR = Ro.from_quat([-2 ** -.5, 0, 0, 2 ** -.5])                   # the same turn as yup
S = lambda c: [round(x, 3) for x in c]
LAYERS = [dict(name='mito.ims', order=0, cap='fluid', colour=S((.36, .27, .21)), em_grey=.80, note='Space between the membranes and inside the cristae. Simple closed hull just inside the outer membrane; it CONTAINS matrix and inner membrane. Draw its cap first, the caps of the other layers cover it.'),
  dict(name='mito.matrix', order=1, cap='protein', colour=S((.40, .19, .10)), em_grey=.50, note='Filling. Its surface lies 0.8 nm inside the inner membrane.'),
  dict(name='mito.inner', order=2, cap='membrane', colour=S((.55, .30, .25)), em_grey=.16, note='One continuous membrane, 7 nm thick, with all cristae. Outer and inner face in one closed mesh.'),
  dict(name='mito.outer', order=3, cap='membrane', colour=S((.62, .52, .39)), em_grey=.18, note='7 nm thick, closed, outer and inner face.')]
BUMP = {'mito.outer': dict(type='fbm', scale_per_unit=14, height_units=.012, octaves=5), 'mito.inner': dict(type='fbm', scale_per_unit=16, height_units=.010, octaves=5), 'mito.matrix': dict(type='fbm', scale_per_unit=9, height_units=.05, octaves=5), 'mito.ims': dict(type='fbm', scale_per_unit=12, height_units=.03, octaves=4)}
MAT = {'mito.outer': (.62, .52, .39), 'mito.inner': (.55, .30, .25), 'mito.matrix': (.34, .15, .09), 'mito.ims': (.36, .27, .21)}
PROT = {   # mesh: (place file, colour, text, em)
 'atp_stator': ('atp', (.58, .36, .15), 'ATP synthase, standing part'), 'atp_rotor': ('atp', (.72, .62, .48), 'ATP synthase, turning part'), 'respirasome': ('respirasome', (.42, .20, .15), 'Respiratory complexes I, III and IV joined together'),
 'complex2': ('complex2', (.50, .28, .18), 'Respiratory complex II'), 'vdac': ('vdac', (.56, .44, .30), 'Pore of the outer membrane (VDAC)'), 'tom': ('tom', (.50, .36, .28), 'Import channel of the outer membrane (TOM)'),
 'ribosome': ('ribosome', (.36, .27, .24), 'Mitochondrial ribosome'), 'pdc': ('pdc', (.50, .33, .20), 'Core of the pyruvate dehydrogenase complex'), 'hsp60': ('hsp60', (.55, .42, .30), 'Folding chamber (HSP60 with HSP10)'), 'gdh': ('gdh', (.48, .30, .20), 'Glutamate dehydrogenase'),
 'fumarase': ('fumarase', (.52, .33, .24), 'Fumarase'), 'citsyn': ('citsyn', (.45, .26, .18), 'Citrate synthase'), 'aconitase': ('aconitase', (.40, .22, .15), 'Aconitase'), 'mdh': ('mdh', (.56, .38, .26), 'Malate dehydrogenase'), 'cytc': ('cytc', (.45, .14, .10), 'Cytochrome c'),
 'nucleoid': ('nucleoid', (.44, .42, .40), 'Mitochondrial DNA, folded with its packing protein'), 'granule': ('granule', (.10, .085, .075), 'Calcium phosphate granule')}
man = []
def add(name, v, n, f, col, up=yup):
    b = '%s/%s' % (T, name); np.round(up(v) * 8192).astype(np.float32).__truediv__(8192).astype(np.float32).tofile(b + '.v'); up(n).astype(np.float32).tofile(b + '.n'); f.astype(np.uint32).tofile(b + '.f'); man.append(dict(name=name, file=b, colour=S(col), tris=len(f)))
for l in LAYERS:
    d = np.load('%s/%s.npz' % (MD, l['name'].split('.')[1])); add(l['name'], d['v'], d['n'], d['f'], MAT[l['name']]); l['triangles'] = len(d['f']); l['bump'] = BUMP[l['name']]
inst = []
if PL != '-':
    for m, (file, col, text) in PROT.items():
        if not os.path.exists('%s/%s.npz' % (PD, m)) or not os.path.exists('%s/%s.npy' % (PL, file)): print('missing', m); continue
        d = np.load('%s/%s.npz' % (PD, m)); add('mito.' + m, d['v'], d['n'], d['f'], col, lambda x: x); a = np.load('%s/%s.npy' % (PL, file)); b = a.copy(); b[:, :3] = yup(a[:, :3]); b[:, 3:7] = (QR * Ro.from_quat(a[:, 3:7])).as_quat(); fn = 'mito.%s.bin' % file; b.astype('<f4').tofile(OUT + '/' + fn)
        big = dict(respirasome=.003, ribosome=.004, pdc=.004, hsp60=.004, nucleoid=.004, granule=.004, atp_stator=.003, atp_rotor=.003, complex2=.003, vdac=.003, tom=.003, cytc=.010, mdh=.009, aconitase=.009)
        em = dict(granule=.03, ribosome=.22, nucleoid=.42, respirasome=.24, atp_stator=.30, atp_rotor=.30, complex2=.26, vdac=.22, tom=.22, pdc=.34, hsp60=.36, cytc=.62); ins = .80 if m == 'cytc' else .95 if m in ('vdac', 'tom') else .50
        e = dict(name=m, title=text, mesh='mito.' + m, file=fn, count=len(b), stride_bytes=32, colour=S(col), triangles=len(d['f']), em_grey=em.get(m, .40), inside_grey=ins, shake=big.get(m, .006)); inst.append(e)
        if os.path.exists('%s/%s_far.npz' % (PD, m)): q = np.load('%s/%s_far.npz' % (PD, m)); add('mito.' + m + '_far', q['v'], q['n'], q['f'], col, lambda x: x); e.update(mesh_far='mito.' + m + '_far', triangles_far=len(q['f']), far_beyond_units=round(float(np.ptp(d['v'], axis=0).max()) * 40, 1))
        if m == 'atp_rotor': e.update(spin=1.0, spin_axis=[0, 0, 1], spin_real_per_second=100, spin_note='Own z axis, positive while making ATP. 100 turns a second in life, shown 100 times slower.')
V = json.load(open(HERE + '/views.json')) if os.path.exists(HERE + '/views.json') else []
yy = lambda p: [round(p[0], 3), round(p[2], 3), round(-p[1], 3)]
json.dump(dict(part='mito', nm_per_unit=100, up='y', slice_nm=40, cap_recess_units=dict(matrix=.09, ims=.05), cap_recess_note='Cut the soft fillings this much lower than the membranes and the cristae edges stand proud, as in the Blender pictures.', layers=LAYERS, instances=inst, instance_note='Rows of 8 little-endian float32: x y z, qx qy qz qw, scale. mesh_far is the same molecule with about a tenth of the triangles, for distances over far_beyond_units. Random order: draw only the first N for a thinner crowd. The two atp meshes share one file. nucleoid and granule are matrix contents.',
  bump_note='Normals come from the exact distance field. Finer membrane grain is procedural: fbm noise in object space, scale_per_unit = noise cells per unit, height in units.',
  views=[dict(name=v['name'], position=yy(v['position']), target=yy(v['target']), fov=v['fov'], **({'cut': dict(point=yy(v['cut'][0]), normal=yy(v['cut'][1]))} if v.get('cut') else {}), **({'hide': v['hide']} if v.get('hide') else {})) for v in V]), open(OUT + '/mito.json', 'w'), indent=1)
json.dump(man, open(T + '/man.json', 'w')); print(subprocess.run(['node', HERE + '/pack.mjs', T + '/man.json', OUT + '/mito.glb'], capture_output=True, text=True)); print('triangles', sum(m['tris'] for m in man)); print('\n'.join('%s %.2f MB' % (f, os.path.getsize(OUT + '/' + f) / 1e6) for f in sorted(os.listdir(OUT)) if os.path.isfile(OUT + '/' + f)))
