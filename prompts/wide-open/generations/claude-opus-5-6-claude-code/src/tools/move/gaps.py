"""gaps.py LOG [N]     where does a render spend its time? Reads a log of `blender --log cycles --log-level debug`: the N longest silences with the line before and after, what Cycles says about its own steps, and the most memory it took on the card."""
import re, sys
L = open(sys.argv[1], encoding="utf8", errors="replace").read().splitlines(); N = int(sys.argv[2]) if len(sys.argv) > 2 else 14; T = []; last = 0.0
for i, l in enumerate(L):
    m = re.match(r"\s*(?:(\d+):)?(\d+):(\d+\.\d+)\s+(\S+)\s*\|", l)
    if m: last = int(m[1] or 0) * 3600 + int(m[2]) * 60 + float(m[3]); T.append((last, i))
cut = lambda s: re.sub(r"\s+", " ", s)[:170]
print("== longest silences")
for d, a, b in sorted(((T[k + 1][0] - T[k][0], T[k][1], T[k + 1][1]) for k in range(len(T) - 1)), reverse=True)[:N]:
    if d < .3: break
    between = [q for q in L[a + 1:b] if q.startswith("FRAME")]; print(f"{d:7.1f} s  after: {cut(L[a])}\n           then: {cut(L[b])}" + (f"\n        between: {between[0]}" if between else ""))
print("== Cycles about itself")
for l in L:
    m = re.search(r"((?:[A-Z][A-Za-z ]+)(?:time[a-z ]*|updated \d+ [a-z]+ in|synchronizing data|render time[^:]*)):?\s*([\d.e+-]+)", l)
    if m and re.fullmatch(r"[\d.e+-]+", m[2]) and float(m[2].rstrip(".")) > .5: print("   ", cut(l))
    if l.startswith(("FRAME", "LOADED")): print("  ", l[:120])
print("== memory"); [print("   ", cut(l)) for l in L if re.search(r"host memory|out of memory|falling back|shared|not enough|exceed", l, re.I)][:8]
P = [(float(m[1].replace(",", "")) * dict(B=1, K=2 ** 10, M=2 ** 20, G=2 ** 30)[m[2]], l) for l in L for m in re.finditer(r"(?:peak|Peak)[^\d]*([\d.,]+)\s*([BKMG])", l)]
if P: print("    peak:", cut(max(P)[1]))
