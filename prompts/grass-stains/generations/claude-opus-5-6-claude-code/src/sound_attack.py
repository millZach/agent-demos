"""is the attack of every slice in the bank where the mix thinks it is? (attack against the loudest 5 ms, ms)"""
from sound_lib import *
B = np.load(HOME + "bank.npz")
for k in ("body", "thump", "knock", "body_wood", "shoe", "walk", "twang", "flap", "tick"):
    d = []
    for i in range(99):
        if f"{k}/{i}" not in B.files: break
        x = B[f"{k}/{i}"]; e = rms(x, .005); a = int(B[f"at/{k}/{i}"]); first = int(np.argmax(e > .5 * e[a:a + int(.12 * SR)].max())); d.append((first - a) / SR * 1000)
    print(f"{k:10s} n {len(d):3d}  half of full strength reached after: middle {np.median(d):5.1f} ms, range {min(d):6.1f} .. {max(d):5.1f};  more than 25 ms off: {[i for i, v in enumerate(d) if abs(v) > 25]}")
