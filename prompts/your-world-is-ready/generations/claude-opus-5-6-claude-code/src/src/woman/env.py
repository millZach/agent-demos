"""Libraries of our own (numba, scipy, skimage) in cache/woman/pylib. Import this first in every plain Python script:  from woman import env
Made once with: pip install --target /root/worlds/cache/woman/pylib numba scipy scikit-image"""
import os, sys
ROOT = "/root/worlds"
CACHE = ROOT + "/cache/woman"
os.environ.setdefault("NUMBA_CACHE_DIR", CACHE + "/nb")
os.environ.setdefault("NUMBA_NUM_THREADS", os.environ.get("OMP_NUM_THREADS", "4"))
if sys.version_info[:2] == (3, 12) and CACHE + "/pylib" not in sys.path:
    sys.path.insert(0, CACHE + "/pylib")
sys.path.insert(0, ROOT + "/src/woman/handkit") if ROOT + "/src/woman/handkit" not in sys.path else None


def save(path, **k):
    """np.savez, but the file appears in one piece: others (the kitchen) read it while we build"""
    import numpy as np
    t = f"{path}.{os.getpid()}.npz"; np.savez(t, **k); os.replace(t, path)
