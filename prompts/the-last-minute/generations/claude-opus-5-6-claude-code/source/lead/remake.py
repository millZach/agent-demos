"""py/bin/python lead/remake.py [folder in out/] [jobs]    makes the small finished pictures (.jpg) again from raw ones (.exr) that were brought back from a backup. lead/final.py counts a picture as done only when both are there."""
import sys, os, glob, json, subprocess
from concurrent.futures import ThreadPoolExecutor
os.chdir('/root/work/lastminute'); d = 'out/' + (sys.argv[1] if len(sys.argv) > 1 else 'final'); n = int(sys.argv[2]) if len(sys.argv) > 2 else 20
if not os.path.exists('out/grade.json'): subprocess.run('blender -b --factory-startup -P lead/grade_table.py', shell=True, stdout=subprocess.DEVNULL)
G = json.load(open('out/grade.json')); T = [p for p in sorted(glob.glob(f'{d}/[0-9]*.exr')) if not os.path.exists(p[:-4] + '.jpg') and os.path.getsize(p) > 90000]
def one(p):
    f = int(os.path.basename(p)[:5]); ev, pw, sa = G[f]; q = p[:-4]
    r = subprocess.run(['py/bin/python', 'src/post.py', p, q + '.part.jpg', '--ev', str(ev), '--frame', str(f), '--power', f'{pw:.4f}', '--sat', f'{sa:.4f}'], capture_output=True, text=True)
    if r.returncode: return f'{p}: {r.stderr[-200:]}'
    os.replace(q + '.part.jpg', q + '.jpg')
with ThreadPoolExecutor(n) as ex: bad = [x for x in ex.map(one, T) if x]
print(f'[remake] {len(T) - len(bad)} of {len(T)} pictures made again', *bad[:5], sep='\n')
