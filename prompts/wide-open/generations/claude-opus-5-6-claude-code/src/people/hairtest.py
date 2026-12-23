"""py/bin/python people/hairtest.py seat ...   head with colours and hair to people/cache/hair<seat>.npz"""
import sys, time
import numpy as np
import cast, hair
STYLE = {5: "long", 4: "coil", 6: "bun", 3: "bob", 7: "old", 2: "crop", 8: "messy", 9: "grey bob"}
if __name__ == "__main__":
    for k in map(int, sys.argv[1:]):
        t = time.time(); p = cast.person(k); H = hair.grow(p, STYLE[k])
        out = {}
        for i, (n, (S, r, c)) in enumerate(H.items()):
            out.update({f"s{i}": ((S - p.hc) / p.hs).astype(np.float32), f"r{i}": (r / p.hs).astype(np.float32), f"c{i}": c.astype(np.float32), f"n{i}": n})
        print(k, {n: len(x[0]) for n, x in H.items()}, "%.1f s" % (time.time() - t), flush=True); np.savez(f"people/cache/hair{k}.npz", **out)
