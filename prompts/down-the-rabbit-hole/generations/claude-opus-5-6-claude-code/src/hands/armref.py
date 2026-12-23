"""Freeze the arms: what the finished sleeves were simulated on (cache/sleeves/m_*.npz, read from assets/hands.blend of 22:53) goes into cache/hands/arms_ref.npz."""
import numpy as np
S = '/root/work/alice/cache/sleeves/m_%s.npz'; D = {}
for c in ('reach_up', 'take_jar', 'drift', 'brace', 'rest'):
    m = np.load(S % c)
    for s in 'RL': D[c + s] = m['M' + s]
    f = D[c + 'R'][:, 2, :3, 1]; h = D[c + 'R'][:, 3, :3, 1]; print(c, D[c + 'R'].shape)
np.savez('/root/work/alice/cache/hands/arms_ref.npz', **D)
for s in 'RL':
    m = D['brace' + s]
    for i in (47, 60, 77, 119): print('brace', s, i, 'forearm dir', m[i, 2, :3, 1].round(2), 'hand dir', m[i, 3, :3, 1].round(2), 'back', m[i, 3, :3, 2].round(2), 'wrist', m[i, 3, :3, 3].round(3), 'angle %.0f' % np.degrees(np.arccos(m[i, 2, :3, 1] @ m[i, 3, :3, 1])))
