"""All boats, and all animals. The work is in boats_*.py."""
from boats_geo import *
import ctypes, gc, importlib, os, time
def build(W):
    mv = Movers(W)
    for m in ('boats_hull', 'boats_birds', 'boats_lake', 'boats_town'):
        if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), m + '.py')): t = time.time(); importlib.import_module(m).build(W, mv); print(f'  {m} {time.time() - t:.1f}s', flush=True)
    gc.collect()      # hand the building arrays back before the render starts
    try: ctypes.CDLL('libc.so.6').malloc_trim(0)
    except OSError: pass
