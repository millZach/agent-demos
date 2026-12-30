"""Verify the illustrative stand pose and packed source before invoking the test camera."""
import sys,os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
p=os.path.abspath('tmp/diagnostic.glb')
base=os.getcwd()
def run(f,params):
    sys.argv=sys.argv[:sys.argv.index('--')+1]+params
    exec(compile(open(f).read(),f,'exec'),dict(__file__=os.path.abspath(f),__name__='__main__'))
run('make.py',['stress','save'])
run('inspect_glb.py',[p,'contact','even','render','body','body:90','body:180'])
run('inspect_glb.py',[p,'render','boots','heel:90','pants','tools','tools:180','shirt','shirt:180','game:155','body:20','h41_r0','h1_p0','h21_p0','palm','palm:180','h21_p120','h41_p35','w10_t85','w24_t-70'])
