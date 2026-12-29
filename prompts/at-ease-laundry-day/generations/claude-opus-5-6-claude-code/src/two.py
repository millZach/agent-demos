"""two.py <folder> <n> <first> <last> <split> [k = 2]: the next k pieces for one turn, n missing pictures each: one from the front, the others from <split> on, spread evenly over what is left there.
When one side is done, all pieces come from the other. Pieces never overlap; a piece that holds pictures already there is fine (they are skipped). STEP=1: every picture (60 a second)"""
import os, sys
d, n, a, b, s = sys.argv[1], *map(int, sys.argv[2:6]); k = int(sys.argv[6]) if len(sys.argv) > 6 else 2; S = int(os.environ.get('STEP', 2)); M = [g for g in range(a, b + 1, S) if not (os.path.exists(f'{d}/{g:05d}.png') and os.path.getsize(f'{d}/{g:05d}.png'))]
bad = {int(x) for x in open(d + '.bad').read().split()} if os.path.exists(d + '.bad') else set(); M = [g for g in M if g not in bad]          # pictures a program could not start with (batch.sh): left out, looked at by hand at the end
def far(n):                                                          # pictures of a second machine that draws from the far end: safe ones and the ones it is at (src/hub.sh keeps both lists fresh)
    try: return {int(x) for x in open(f'{os.path.dirname(os.path.abspath(__file__))}/../tmp/{n}_g4.txt').read().split()}
    except OSError: return set()
if d.endswith('f1440'): x = far('have'); M = [g for g in M if g not in x]; y = far('busy'); M = [g for g in M if g not in y] or M
def pick(L, k):
    if not L or k < 1: return []
    m = max(len(L) // k, n); return [L[i * m:i * m + n] for i in range(k) if L[i * m:i * m + n]]
A, B = [g for g in M if g < s], [g for g in M if g >= s]; i = (1 if A and B else k if A else 0); P = pick(A, i) + pick(B, k - i)
seam = lambda g: (g > 853) + (g > 1080)                              # day, dusk, night: one part of the clock per program (src/clock.py), else the scene is loaded twice
P = [[g for g in p if seam(g) == seam(p[0])] for p in P]
for p in P: print(p[0], p[-1], S)
