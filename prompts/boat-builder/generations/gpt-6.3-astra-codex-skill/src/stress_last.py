"""Extreme-pose test from the same geometry and materials, with a temporary third clip."""
import os,sys,bpy
os.chdir(os.path.dirname(os.path.abspath(__file__)))
p=os.path.abspath('tmp/diagnostic.glb')
def run(f,params):
    sys.argv=sys.argv[:sys.argv.index('--')+1]+params
    exec(compile(open(f).read(),f,'exec'),dict(__file__=os.path.abspath(f),__name__='__main__'))
run('make.py',['stress','save'])
bpy.ops.wm.read_factory_settings(use_empty=True)
run('mesh-wizard/scripts/clip_check.py',[p,'24'])
run('inspect_glb.py',[p,'contact','render','s1_45','s1_132','s2_37','s2_156','s3_12','s4_35','s5_170','s6_p25','s7_eye0','s8_eye25','s9_eye0','w5_t-75','w19_t78','w20_t78'])
