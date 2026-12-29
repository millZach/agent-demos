import numpy as np, json
d = np.load('/path/to/gecko/work/mesh.npz'); P, N = d['P'], d['N']; C = {'eye': (.9, .45, .08), 'lid': (.62, .62, .3), 'mouth': (.6, .15, .15), 'tongue': (.9, .4, .4), 'lip': (.45, .25, .2)}; p, n, c = [], [], []
for f, q in zip(d['F'], d['fpart']):
    f = [x for x in f if x >= 0]; col = next((v for k, v in C.items() if str(q).startswith(k)), (.3, .42, .15))
    for t in [(f[0], f[i], f[i + 1]) for i in range(1, len(f) - 1)]:
        for i in t: p += [P[i][0], P[i][2], -P[i][1]]; n += [N[i][0], N[i][2], -N[i][1]]; c += col
json.dump(dict(p=np.round(p, 5).tolist(), n=np.round(n, 3).tolist(), c=c), open('/path/to/gecko/tools/mesh.json', 'w'))
