"""Fast, geometry-only sightline validation."""
import os
exec(compile(open('cinema.py',encoding='utf-8-sig').read().replace("stage('perform')",""),'cinema.py','exec'),globals())
dg=bpy.context.evaluated_depsgraph_get()
for p in [(-37.49,-.793,1.102),(-34.,0,.75),(-32,0,.75),(-30,0,.75),(-27,0,.75),(-22,0,.75),(-4.,0,1.5),(.0,0,1.98),(.0,0,2.4)]:
    print('checking',p)
    for look in [(0,0,1),(1,0,.05),sunvec,(0,1,.32),(0,-1,.32)]:
        hit,pos,no,i,o,matr=scene.ray_cast(dg,p,look)
        print(tuple(look),o.name if hit else '-',tuple(round(u,1) for u in pos),i)

