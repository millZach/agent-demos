import sys; sys.argv = ['clocks.py', 'none']
src = open('/root/work/alice/src/sound/clocks.py', encoding='utf8').read(); exec(src[:src.index('def crossings')])
for k in KIND.values():
    for j, S in enumerate(ticks(k)):
        d = [first(np.c_[x, x]) / 48 - 3 for x in S]; d6 = [first(np.c_[x, x], .62) / 48 - 3 for x in S]
        print(k, SRC[k][j][0], len(S), 'late>8ms at 30%:', sum(q > 8 for q in d), ' at 62%:', sum(q > 8 for q in d6), np.round(sorted(d)[-3:], 1))
