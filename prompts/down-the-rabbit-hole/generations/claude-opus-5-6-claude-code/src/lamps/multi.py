"""bl src/lamps/multi.py shots.txt   many dark.py pictures in one Blender run. Each line: name<TAB>arguments"""
import sys, os, traceback
here = os.path.dirname(os.path.abspath(__file__)); src = open(here + '/dark.py').read(); lst = sys.argv[sys.argv.index('--') + 1]; base = sys.argv[:sys.argv.index('--') + 1]
for ln in open(lst).read().splitlines():
    if not ln.strip(): continue
    n, a = ln.split('|', 1)
    sys.argv = base + ['/root/work/alice/out/lamps/%s.png' % n.strip()] + a.split()
    try: exec(compile(src, 'dark.py', 'exec'), {'__name__': 'dark'})
    except Exception: traceback.print_exc(); print('rror in', n)
    sys.stdout.flush()
