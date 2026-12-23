"""Odd film frames whose raw pictures are all there (both parts where two overlap), as a list for src/finish.py:  PYTHONPATH=src python3 tools/odd.py rough2 0 6441"""
import os, sys
import film
n, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); R = f"/root/work/wideopen/out/{n}"
have = {p: set(os.listdir(f"{R}/{p}")) if os.path.isdir(f"{R}/{p}") else set() for p, _, _ in film.PARTS}
print(",".join(str(f) for f in range(a | 1, b + 1, 2) if all(f"{g:04d}.jpg" in have[p] for p, g in film.at(f))))
