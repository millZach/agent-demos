import json
rig.data.pose_position='POSE'
# inspect vertices at ground, tracking specific lugs
ob=objs[1]
def extract(group):
    ids=set(k.index for k in ob.vertex_groups if k.name in group)
    return np.array([v.index for v in ob.data.vertices if any(g.group in ids for g in v.groups)])
def points(ob):
    obj=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    v=np.empty(3*len(obj.data.vertices),np.float32)
    obj.data.vertices.foreach_get('co',v)
    return v.reshape(-1,3)/SCALE
def surface(tag):
    ids=extract([tag+s for s in [tag] for tag in ('Foot','Toe','Shin')])
    a=np.array([ob.data.vertices[int(i)].co for i in ids])/SCALE
    sole=ids[(a[:,2]<4.)]
    heel=ids[(a[:,2]<4.) & (a[:,1]>35)]
    ball=ids[(a[:,2]<4.) & (a[:,1]<-40)]
    return ids,sole,heel,ball
L=surface('.L')
R=surface('.R')
for f in range(1,34):
    scene.frame_set(f)
    xx=points(ob)
    low,sole,heel,ball=L
    anchor=np.array(rig.pose.bones['Foot.L'].head)/SCALE
    pelvis=np.array(rig.pose.bones['Hips'].head)/SCALE
    print('QA %2d'%f,'ankle',np.round(anchor,2),'heel %.3f ball %.3f lowest %.3f'%tuple(float(xx[i,2].min()) for i in (heel,ball,low)), 'travel',round(float(xx[ball,1].mean()-16.25*(f-1)),3),'hip',np.round(pelvis,1))
