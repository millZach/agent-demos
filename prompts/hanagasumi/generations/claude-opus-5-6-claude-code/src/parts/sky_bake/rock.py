"""Distance outside the rim of the main rock (negative inside), 4 m cells, for sea.c. python3 rock.py out.raw"""
import sys, os, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')); import layout as L
from scipy.ndimage import distance_transform_edt as edt
x = -800 + 4.0 * np.arange(400); X, Y = np.meshgrid(x, x); i = L.edge(X, Y) > 0; (edt(~i) * 4 - edt(i) * 4).astype('f4').tofile(sys.argv[1])
