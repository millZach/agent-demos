"""Which pictures of the film are missing.   python3 tools/gaps.py out/sk [fps=30] [wait=minutes] [only=room,star]
Exit code 0 = nothing is missing. wait= looks again every 10 s until nothing is missing or the minutes are over."""
import sys, time
from need import NEED, frames, there, words
a = [x for x in sys.argv[1:] if '=' not in x]; o = dict(x.split('=') for x in sys.argv[1:] if '=' in x)
fps = int(o.get('fps', 30)); only = o.get('only', '').split(',') if o.get('only') else NEED; end = time.time() + 60 * float(o.get('wait', 0))
while True:
    miss = {n: m for n in NEED if n in only for m in [sorted(set(frames(n, fps)) - there(a[0], n))] if m}
    if not miss or time.time() >= end: break
    time.sleep(10)
print(time.strftime('%H:%M:%S'), 'nothing is missing' if not miss else '\n'.join(f'{n}: {len(m)} missing  {words(m)[:220]}' for n, m in miss.items()))
sys.exit(bool(miss))
