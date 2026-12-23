"""meter_log.py <run> : the brightness measured on 2026-12-23 00:47 (141 small pictures), kept as numbers, because the drum part looks the same in every run -> cache/<run>/meter_00000.npy.
Measure again with scene.py meter=1 when the light or the camera changes, then this file is not needed."""
import sys, numpy as np
L = [-3.4, -2.3, -2.6, -2.6, -2.8, -2.7, -2.8, -2.6, -3.2, -3.7, -3.7, -3.9, -3.8, -3.9, -3.5, -2.9, -3.0, -2.9, -2.9, -3.5, -3.5]
f = np.arange(len(L)) * 120.; g = np.arange(0, 2341, 15.); y = np.interp(g, f, L) * np.log(2); np.save(f'/root/work/ball/cache/{sys.argv[1]}/meter_00000.npy', np.c_[g, y, np.exp(y)]); print('brightness points', len(g))
