"""verify.py [blend] [json]: drops rays on every shelf in the json and measures the clear height above it; checks names, sizes and origins"""
import bpy,sys,json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
bl=a[0] if a else 'assets/joinery.blend'; J=json.load(open(a[1] if len(a)>1 else 'assets/joinery.json'))
bpy.ops.wm.open_mainfile(filepath='/root/work/alice/'+bl); bad=0
for A in J:
    c=bpy.data.collections.get(A['name'])
    if not c: print('MISSING',A['name']); bad+=1; continue
    V=[];F=[]
    for o in c.all_objects:
        if o.type!='MESH': print('odd object',o.name,o.type)
        n=len(V); m=o.matrix_world; V+=[m@v.co for v in o.data.vertices]; F+=[tuple(i+n for i in p.vertices) for p in o.data.polygons]
    names={o.name for o in c.all_objects}; mv=[m['object'] for m in A['moving'] if m['object'] not in names]
    if mv: print(A['name'],'moving parts missing',mv); bad+=1
    b=BVHTree.FromPolygons(V,F); ymax=max(v.y for v in V); zmin=min(v.z for v in V)
    if ymax>.002 or abs(zmin)>.012: print(A['name'],'origin: ymax %.4f zmin %.4f'%(ymax,zmin))
    for k,s in enumerate(A['shelves']):
        dz=[];cl=[]
        for i in range(9):
            for j in range(4):
                x=s['x0']+(s['x1']-s['x0'])*(i+.5)/9; y=s['y_front']+(s['y_back']-s['y_front'])*(j+.5)/4
                z0=s['z']+s.get('slope',0)*x
                h=b.ray_cast(Vector((x,y,z0+.02)),Vector((0,0,-1)),.06)
                dz.append(h[0].z-z0 if h[0] else -9)
                u=b.ray_cast(Vector((x,y,z0+.012)),Vector((0,0,1)),3); c_=u[3]+.012 if u[0] else 9
                for q in s.get('blocked',[]):
                    if q['x0']-.002<x<q['x1']+.002: c_=c_-q['clear_h']+s['clear_h']
                cl.append(c_)
        w=min(dz) if min(dz)>-9 else 'MISS x%d'%sum(d==-9 for d in dz); f=''
        if isinstance(w,str) or w<-.007 or max(dz)>.007: f=' <-- height'
        if min(cl)<s['clear_h']-.001: f+=' <-- clear only %.3f'%min(cl)
        if f: bad+=1; print(A['name'],'shelf',k,'z',s['z'],'dz',w if isinstance(w,str) else '%.4f..%.4f'%(w,max(dz)),'clear_h',s['clear_h'],f)
print('VERIFIED',len(J),'assets, problems',bad)
