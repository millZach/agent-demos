"""bl build.py [--only a,b] [--out file]   builds the family into assets/joinery.blend and joinery.json.
With --only the named pieces are rebuilt and written to a test file, the deliverable is left alone."""
import bpy, sys, os, json, time, traceback, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jlib as J, jmat
R = '/root/work/alice/assets/'
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
opt = lambda n, d=None: argv[argv.index(n) + 1] if n in argv else d
only = opt('--only'); out = opt('--out', R + 'joinery.blend' if not only else '/root/work/alice/tmp/joinery_test.blend')
bpy.ops.wm.read_factory_settings(use_empty=True)
ALL = {}
for m in ('pantry', 'library', 'oak'):
    try: ALL.update(__import__(m).ALL)
    except ModuleNotFoundError: print('no', m)
todo = [k for k in ALL if not only or k in only.split(',')]
info = []
for k in todo:
    t = time.time()
    try:
        J.seed(zlib.crc32(k.encode())); import pantry; pantry.U = J.R
        A = ALL[k](); t1 = time.time(); i = J.finish(A, jmat.get); i['built'] = True; info.append(i)
        print('BUILT %-16s %.3f x %.3f x %.3f tris %6d parts %2d  model %.1fs ao %.1fs' % (k, i['w'], i['d'], i['h'], i['tris'], len(A.parts), t1 - t, time.time() - t1), flush=True)
    except Exception: traceback.print_exc(); print('FAILED', k, flush=True); bad = True
tmp = out + '.tmp.blend'
if globals().get('bad'): print('NOT PUBLISHED, a piece failed', flush=True); sys.exit(1)
bpy.ops.wm.save_as_mainfile(filepath=tmp, compress=False, relative_remap=False); os.replace(tmp, out)
if not only:
    js = R + 'joinery.json'
    if '--fresh' not in argv:
        old = json.load(open(js)); have = {i['name'] for i in info}
        info += [dict(o, built=False, note='NOT BUILT YET, planned size. ' + o['note'].replace('NOT BUILT YET, planned size. ', '')) for o in old if o['name'] not in have]
    json.dump(info, open(js + '.tmp', 'w'), indent=1); os.replace(js + '.tmp', js)
print('SAVED', out, len(info))
