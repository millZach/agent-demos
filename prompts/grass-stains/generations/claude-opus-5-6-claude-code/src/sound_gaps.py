"""what fills the gaps between steps: level of every stem in the quietest fifth of the 20 ms blocks, above 200 Hz   (python src/sound_gaps.py a-b ...)"""
import sys
from sound_lib import *
from concurrent.futures import ThreadPoolExecutor as TP
K = ("wind", "grass_wind", "place", "robot_feet", "robot_grass", "robot_wood_cord", "fall", "robot_close", "friend_feet", "friend_cloth_hand"); k = SR // 50
def e(p): x = read(p); x = hp(x.mean(1) if x.ndim > 1 else x, 200); return (x[:len(x) // k * k].reshape(-1, k) ** 2).mean(1)
with TP(6) as ex: m, *S = ex.map(e, [HOME + "mix.wav"] + [HOME + f"stems/{n}.wav" for n in K])
print(" " * 18 + "   ".join(f"{a:>12s} gap/peak" for a in sys.argv[1:]))
for n, s in zip(("mix",) + K, [m] + S):
    r = []
    for a in sys.argv[1:]: a, b = (int(float(v) * 50) for v in a.split("-")); q = m[a:b]; lo, hi = q <= np.percentile(q, 20), q >= np.percentile(q, 92); r.append(f"{10*np.log10(s[a:b][lo].mean()+1e-10):12.1f} {10*np.log10(s[a:b][hi].mean()+1e-10):8.1f}")
    print(f"{n:18s}" + "   ".join(r))
