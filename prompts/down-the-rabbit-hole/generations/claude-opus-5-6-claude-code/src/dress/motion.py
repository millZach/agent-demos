"""how the simulated cloth moves. motion.py <sim name> [first last]"""
import sys, json, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import common as C
n = sys.argv[1]; p = '%s/sim_%s.npy' % (C.CACHE, n); inf0 = json.load(open(p.replace('.npy', '.json'))); inf = inf0['ranges']; P = np.load(p if os.path.exists(p) else p + '.part.npy', mmap_mode='r')
done = 0
while done < len(P) and np.any(P[done, :50]) and np.any(P[done, -50:]): done += 10
done = min(done, len(P)) - (10 if done < len(P) else 0); a = int(sys.argv[2]) if len(sys.argv) > 2 else 0; b = min(int(sys.argv[3]) if len(sys.argv) > 3 else done, done)
print('frames ready', done)
X = {k: np.array(P[a:b:2, o:o + nv * nu]).reshape(-1, nv, nu, 3) for k, (o, nv, nu) in inf.items()}
for k, x in X.items():
    v = np.linalg.norm(np.diff(x, axis=0), axis=-1) * 30 / inf0.get('skip', 1); h = x[:, -1]
    print('%-6s hem speed cm/s mean %.1f p99 %.1f | all max %.1f | hem z lowest %.3f highest %.3f' % (k, v[:, -1].mean() * 100, np.percentile(v[:, -1], 99) * 100, v.max() * 100, h[..., 2].min(), h[..., 2].max()))
    # worst stretch down the cloth
    d = np.linalg.norm(np.diff(x[::10], axis=1), axis=-1).sum(1); print('       length down the cloth %.3f..%.3f cut %.3f' % (d.min(), d.max(), C.LAYERS[k]['L']))
for i in range(0, b - a, 60):
    h = X['skirt'][i // 2, -1]; pt = X['petti'][i // 2, -1]; fr = h[(np.abs(h[:, 0]) < .12) & (h[:, 1] < 0)]; an = np.degrees(np.arctan2(-fr[:, 1], -fr[:, 2]))
    t = (a + i) * inf0.get('skip', 1) / 60; bo = []
    for s in 'LR':
        M = C.leg_frames(s, t)[1]; q = M[:3, :3] @ np.array([0, 0, -C.SHIN]) + M[:3, 3]; bo.append(np.degrees(np.arctan2(-q[1], -q[2])))
    print('f%4d front hem angle %.1f..%.1f  ankles %.1f %.1f  hem z %.3f..%.3f petti top %.3f' % (a + i, an.min(), an.max(), *bo, h[:, 2].min(), h[:, 2].max(), pt[:, 2].max()))
