"""A whole film, or any part of it, in pieces that can be stopped and started again.

    python3 film/run.py --out out/preview --step 2 --res 1920x1080 --samples 64 [--from 0 --to 3600] [--jobs 8]
                        [--piece 90] [--develop 12] [--threads 10] [--tar <folder>] [--list]

Frames that are there already are left alone, so running it again picks up what is missing. Every piece is one Blender
through a `gpu <command>` job queue and holds only frames that need the same parts built. --develop runs that many CPU
Blenders that finish the pictures as they come. --tar packs each finished piece there.
"""
import argparse
import os
import subprocess
import sys
import tarfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import stage  # noqa: E402

p = argparse.ArgumentParser()
p.add_argument('--out', required=True)
p.add_argument('--from', dest='first', type=int, default=0)
p.add_argument('--to', type=int, default=stage.FRAMES)
p.add_argument('--step', type=int, default=1)
p.add_argument('--res', default='2560x1440')
p.add_argument('--samples', type=int, default=96)
p.add_argument('--threshold', type=float, default=0.02)
p.add_argument('--jobs', type=int, default=8)
p.add_argument('--piece', type=int, default=90)
p.add_argument('--develop', type=int, default=12)
p.add_argument('--threads', type=int, default=10)
p.add_argument('--tar', default='')
p.add_argument('--ranges', default='', help='0-2366,3306-3540 instead of --from and --to; with --odd the frames between those of --step 2')
p.add_argument('--odd', action='store_true')
p.add_argument('--list', action='store_true')
a = p.parse_args()
ranges = [tuple(map(int, r.split('-'))) for r in a.ranges.split(',')] if a.ranges else [(a.first, a.to)]
PICTURES = [q for lo, hi in ranges for q in stage.pictures(lo + a.odd, hi, a.step)]
out = Path(a.out).resolve()
(out / 'logs').mkdir(parents=True, exist_ok=True)


ENV = dict(os.environ, WHO='pelican', OPENBLAS_NUM_THREADS='6', OMP_NUM_THREADS='6')


def missing(name, ends=('.json', '.png')):
    return not any((out / (name + e)).exists() for e in ends)


def cost(need):
    """Of one picture, day room = 1: the open air takes about twice as long."""
    return 2.0 if 'outside' in need else 0.5 if 'world' in need else 1.0


def pieces():
    """Runs of pictures that need the same parts, a scrap joined to a neighbour that carries (almost) the same, long
    ones cut. One of the two sides of a dissolve, or the page and the night behind it, never share a piece."""
    for what in 'day', 'A', 'B', 'C':
        runs = []
        for f, w, name in PICTURES:
            if w != what:
                continue
            need = frozenset(stage.needs(f / stage.FPS, w))
            if runs and runs[-1][0] == need:
                runs[-1][1].append((f, name))
            else:
                runs.append([need, [(f, name)]])
        k = 0
        while k < len(runs):
            around = [j for j in (k - 1, k + 1) if 0 <= j < len(runs)]
            j = min(around, key=lambda j: len(runs[j][0] ^ runs[k][0]), default=None)
            if len(runs[k][1]) < a.piece // 3 and j is not None and len(runs[j][0] ^ runs[k][0]) <= 2:
                lo, hi = min(j, k), max(j, k)
                runs[lo:hi + 1] = [[runs[lo][0] | runs[hi][0], runs[lo][1] + runs[hi][1]]]
                k = max(0, lo - 1)
            else:
                k += 1
        for need, items in runs:
            parts = max(1, round(len(items) * cost(need) / a.piece), -(-len(items) // 100))      # never over 100 in one Blender: glass has gone black after about 170
            for i in range(parts):
                cut = items[len(items) * i // parts:len(items) * (i + 1) // parts]
                if cut:
                    yield what, need, cut


todo = sorted(pieces(), key=lambda j: (j[0] != 'day', -len(j[2]) * cost(j[1])))     # the longest first, so that no card is left alone at the end
if a.list:
    for what, need, items in sorted(todo, key=lambda j: (j[2][0][0], j[0])):
        print('%-3s %5d-%5d  %3d pictures, %3d to do  %s' % (what, items[0][0], items[-1][0], len(items),
              sum(missing(n) for _, n in items), ' '.join(sorted(need))))
    print('%d pieces, %d pictures' % (len(todo), sum(len(i) for _, _, i in todo)))
    sys.exit()
(out / 'STOP').unlink(missing_ok=True)
clock, lock, count = time.time(), threading.Lock(), [0, sum(missing(n) for _, _, i in todo for _, n in i)]


def one(job):
    what, need, items = job
    log = out / 'logs' / ('%s-%05d.log' % (what, items[0][0]))
    first = [q for q in items if missing(q[1])]
    for attempt in range(3):
        left = [q for q in first if missing(q[1])]
        if not left:
            break
        cmd = ['gpu', 'blender', '-b', '--factory-startup', '-t', str(a.threads), '--python-exit-code', '1', '--python',
               str(HERE / 'build.py'), '--', '--frames', ','.join(str(f) for f, _ in left), '--what', what,
               '--outdir', str(out), '--res', a.res, '--samples', str(a.samples), '--threshold', str(a.threshold)]
        with open(log, 'a') as fh:
            subprocess.run(cmd, stdout=fh, stderr=subprocess.STDOUT, env=ENV)
    bad = [n for _, n in first if missing(n)]
    with lock:
        count[0] += len(first) - len(bad)
        print('%6.0f s  %s %05d-%05d %s  %d of %d pictures' % (time.time() - clock, what, items[0][0], items[-1][0],
              'FAILED %s, see %s' % (bad[:4], log) if bad else 'ok', count[0], count[1]), flush=True)
    if a.tar and not bad:
        pack(what, [n for _, n in items])


def pack(what, pics):
    for _ in range(600):                                    # its pictures are still being finished
        if not any(missing(n, ('.png',)) for n in pics):
            break
        time.sleep(3)
    else:
        return print('NOT PACKED', pics[0], flush=True)
    part = out / ('frames-%s-%s-%s.tar' % (what, pics[0], pics[-1]))
    with tarfile.open(part, 'w') as t:
        for n in pics:
            t.add(out / (n + '.png'), n + '.png')
    Path(a.tar).mkdir(parents=True, exist_ok=True)
    subprocess.run(['mv', str(part), a.tar + '/'])


workers = [subprocess.Popen(['blender', '-b', '--factory-startup', '-t', '2', '--python', str(HERE / 'develop.py'), '--',
                             str(out), '--share', '%d/%d' % (i, a.develop), '--watch'],
                            stdout=open(out / 'logs' / ('develop-%02d.log' % i), 'a'), stderr=subprocess.STDOUT, env=ENV)
           for i in range(a.develop)]
with ThreadPoolExecutor(a.jobs) as pool:
    list(pool.map(one, [j for j in todo if a.tar or any(missing(n) for _, n in j[2])]))
(out / 'STOP').touch()
for w in workers:
    w.wait()
short = [n for _, _, n in PICTURES if missing(n, ('.png',))]
print('DONE in %.0f s, %d pictures missing %s' % (time.time() - clock, len(short), short[:10]), flush=True)
sys.exit(1 if short else 0)
