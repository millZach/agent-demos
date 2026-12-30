"""Build, start a clean scene, reimport and examine in the same allocated slot."""
import sys,os
base=os.path.dirname(os.path.abspath(__file__));os.chdir(base)
args=sys.argv[sys.argv.index('--')+1:]
def run(f,params):
    sys.argv=sys.argv[:sys.argv.index('--')+1]+params
    exec(compile(open(f).read(),f,'exec'),dict(__file__=os.path.abspath(f),__name__='__main__'))
diag='stress' in args
run('make.py',[*(['stress'] if diag else []),'save',*(['merged'] if 'merged' in args else [])])
asset='tmp/diagnostic.glb' if diag else 'final/woman.glb'
if 'native' in args:run('verify.py',[])
if 'clip' in args:run('mesh-wizard/scripts/clip_check.py',[os.path.abspath(asset),'24'])
if 'native' in args:
    run('inspect_glb.py',[asset,'even','render','body','body:90','body:180'])
    os.makedirs('checks/even',exist_ok=True)
    for n in ('body','body_90','body_180'):os.replace('checks/'+n+'.png','checks/even/'+n+'.png')
if 'render' in args or 'contact' in args:run('inspect_glb.py',[asset]+args)
