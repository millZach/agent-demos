import os,sys
os.chdir('/path/to/build')
def read(name):
    src=name+'.py';exec(compile(open(src).read(),src,'exec'),globals())
args=sys.argv[sys.argv.index('--')+1:]
read('geom')
read('head')
for name in ['clothes','legs','arms','gear']:
    if os.path.isfile(name+'.py') and 'head' not in args:read(name)
objs=[b.make() for b in groups.values()]
print('Triangles',sum(len(f)-2 for g in groups.values() for f in g.faces))
if os.path.exists('rig.py') and 'head' not in args:read('rig')
read('studio')
if 'audit' in args:read('audit')
if 'diag' in args:read('diag')
if 'dist' in args:read('distances')
if 'gaitcheck' in args:read('gait_check')
if 'export' in args:read('export')
