# Serial validation. All jobs share this wrapper's deadline and memory cap.
import sys,os,gc,runpy,bpy
os.chdir(os.path.dirname(os.path.abspath(__file__)))
args=sys.argv[sys.argv.index('--')+1:]
def run(script,argv):
 print('BEGIN:',script,argv,flush=True)
 sys.argv=['blender','--']+argv
 runpy.run_path(os.path.abspath(script),run_name='__main__')
 gc.collect()
def clip(path,steps,action=None):
 run('~/.agents/skills/blender-game-assets/scripts/clip_check.py',[os.path.abspath(path),str(steps)]+([action] if action else []))
qa='qa' in args
if 'build' in args:run('build.py',['qa'] if qa else [])
if 'eval' in args:run('evaluate.py',['qa'] if qa else [])
if 'clip' in args:clip('final/kite.glb',48 if 'dense' in args else 24)
if qa:clip('work/qa.glb',8,'Exercise')
if 'beauty' in args:run('beauty.py',['more'] if 'more' in args else [])
if 'verify' in args:
 run('evaluate.py',[])
 run('verify_blend.py',[])
