from mathutils.bvhtree import BVHTree
import random
allv=[];allf=[]
for mo in allmeshes:
    me=mo.data;me.calc_loop_triangles()
    base=len(allv)
    allv.extend([v.co for v in me.vertices])
    allf.extend([[int(j)+base for j in t.vertices] for t in me.loop_triangles])
world=BVHTree.FromPolygons(allv,allf,all_triangles=True)
rng=random.Random(834)
dirs=[]
for a in range(40):
    z=(a+.5)/40
    u=math.sqrt(1-z);ang=2.39996322973*a
    dirs.append(Vector((u*math.cos(ang),u*math.sin(ang),math.sqrt(z))))
ao={}
z=Vector((0,0,1))
for mo in allmeshes:
    print('Occlusion',mo.name,flush=True)
    me=mo.data
    av=[]
    for vert in me.vertices:
        d=vert.normal
        reach=.046 if mo.name.startswith(('01','02','06')) else .09
        origin=vert.co+d*.00031
        r=z.rotation_difference(d)@Quaternion(z,rng.random()*6.28)
        amount=0.
        for dc in dirs:
            p,_,_,length=world.ray_cast(origin,r@dc,reach)
            if p is not None:amount+=(1-length/reach)**1.9
        av.append(1-.59*amount/len(dirs))
    field=np.asarray(av,'f')
    for idx,(group,ii) in charts.items():
        if group==mo.name:ao[idx]=field[ii]
pickle.dump(ao,open('work/ao.bin','wb'))

