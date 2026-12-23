import sys; sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/worlds2"]
import look
from kit import *
import api, crowd
crowd.add = lambda *a, **k: []
look.empty(); W = api.build(5, "rough")["W"]
xs = np.arange(-6, 6.1, .5); print("LV      " + "".join(f"{x:6.1f}" for x in xs))
for y in np.arange(8, 17.1, .5): print(f"LV {y:5.1f}" + "".join(f"{float(W.level(x, y)):6.2f}" for x in xs))
