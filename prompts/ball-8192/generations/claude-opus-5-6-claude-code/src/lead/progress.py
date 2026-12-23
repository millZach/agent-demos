# lead/progress.py <folder in shots> <from> <to> <step>: how many pictures are there per stretch, and how many came in the last five minutes. One listing, no picture is opened.
import sys, os, re, time
d, a, b, s = '/root/work/ball/shots/' + sys.argv[1], *map(int, sys.argv[2:5])
have = {}
for e in os.scandir(d):
    m = re.search(r'(\d+)\.(jpg|png)$', e.name)
    if m and 'tmp' not in e.name: have[int(m[1])] = e.stat().st_mtime
now = time.time(); want = [f for f in range(a, b, s)]; left = [f for f in want if f not in have]
new = sum(now - have[f] < 300 for f in want if f in have)
print(time.strftime('%H:%M:%S UTC', time.gmtime()), '| have', len(want) - len(left), 'of', len(want), '| missing', len(left), '| last 5 min', new, '| at this speed', f'{len(left) / new * 5:.0f} min' if new else '?')
run = []
for f in left:
    if run and f - run[-1][1] <= 2 * s: run[-1][1] = f; run[-1][2] += 1
    else: run.append([f, f, 1])
print('gaps:', ', '.join(f'{x}-{y} ({n})' for x, y, n in run[:24]))
