"""Membrane proteins of the patch. proteins.py <name ...>. Out: tmp/mol/<name>_web/_fine.npz, <name>_atoms.npy (z = 0 middle of the membrane, unit 1 A), <name>_sugar.npy"""
import sys; sys.path.insert(0, '/root/work/insideyou/spine')
import molecule as M; from molecule import *
M.OUT = '/root/work/insideyou/membrane/tmp/mol'; os.makedirs(M.OUT, exist_ok=True); names = sys.argv[1:]
def sugars(i):
    P = []
    for ch in opm(i)[0]:
        for r in ch:
            if r.name == 'NAG': P.append(np.mean([a.pos.tolist() for a in r], axis=0))
    return np.array(P).reshape(-1, 3)
def bare(i, chains=None): st = opm(i); return atoms(st, chains)[0]
def chains(i): return {c.name: (len(c), c[0].name) for c in opm(i)[0]}
def gaba():
    X = bare('6huo'); return X[X[:, 2] < 85]                                  # the helper antibody lies above the outer domain
L = dict(pmca=('6a69', 8500, 9000), nav16=('8gz1', 10000, 14000), bk_open=('6v38', 11500, 18000), bk_closed=('6v3g', 11500, 18000), pump_na=('7e1z', 9000, 9000), pump_k=('7e20', 9000, 9000), ampar_open=('5weo', 11500, 16000), ampar_closed=('5wek', 11500, 16000), eaat=('8ctc', 8000, 9000), gabaa=('6huo', 9500, 12000), mglur1=('7dge', 9500, 11000), cav21=('7vfs', 12000, 18000))
for n in names:
    if n == 'spectrin': X = principal(atoms(cif('1U4Q'), ['A'])[0]); save(n, X, 2000, 16000, 1.8, 1.4); np.save(f'{M.OUT}/{n}_atoms.npy', X); continue
    if n == 'actin': X = actin(); save(n, X, 6000, 60000, 2.2, 1.4); np.save(f'{M.OUT}/{n}_atoms.npy', X); continue
    if n in ('cytosol_large', 'cytosol_small'): X = principal(atoms(cif('1XFB', '1') if n == 'cytosol_large' else cif('2G9B'))[0]); save(n, X, *((3000, 20000, 2.2, 1.4) if n == 'cytosol_large' else (1200, 6000, 1.8, 1.4))); continue
    i, a, b = L[n]; X = onto('8X90', '7vfs', 'A', 'A') if n == 'cav21' else gaba() if n == 'gabaa' else bare(i); s = sugars(i); print(n, chains(i), 'sugars', len(s)); save(n, X, a, b * 4, 1.55, 1.3); np.save(f'{M.OUT}/{n}_atoms.npy', X.astype(np.float32)); np.save(f'{M.OUT}/{n}_sugar.npy', s)
