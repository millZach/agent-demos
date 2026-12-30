"""Check the next iteration of the piecework test export, without changing the delivery."""
import sys,os,bpy
os.chdir(os.path.dirname(os.path.abspath(__file__)))
p=os.path.abspath('tmp/diagnostic.glb')
def run(f,params):
    sys.argv=sys.argv[:sys.argv.index('--')+1]+params
    exec(compile(open(f).read(),f,'exec'),dict(__file__=os.path.abspath(f),__name__='__main__'))
run('make.py',['stress','save'])
bpy.ops.wm.read_factory_settings(use_empty=True)
run('mesh-wizard/scripts/clip_check.py',[p,'24'])
run('inspect_glb.py',[p,'contact','even','render','body','body:90','body:180'])
run('inspect_glb.py',[p,'render','face','head:45','head:90','hair:180','bust:20','palm','palm:180','arm','h1_p0','h21_r0','h41_p0','h61_p0','s1_60','s2_38','s3_40','s4_200','s5_160','s6_p25','s7_eye0','s8_eye25','s9_eye0','w1_0','w13_0','w1_90','w13_90','w8_t-90','w22_t85','tools:180','tools','shirt:180','shirt','boots','heel:90','pants','h21_p0','h41_r0','h21_p120','game:155','body:20'])
