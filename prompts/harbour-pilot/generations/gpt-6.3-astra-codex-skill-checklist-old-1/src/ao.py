# Ambient occlusion in rest pose. Sample the surface and project the result 
# into the shared atlas. Fine relief is baked separately by build.py.
from mathutils.bvhtree import BVHTree
_,sceneData,atlas=pickle.load(open('work/patterns.bin','rb'))
coords=[];firstPoly={}
triangles=[]
for obj in scene.objects:
    if obj.type!='MESH':continue
    start=len(coords);firstPoly[obj.name]=len(triangles)
    coords.extend([v.co.copy() for v in obj.data.vertices])
    triangles.extend([tuple(v+start for v in f.vertices) for f in obj.data.polygons])
tree=BVHTree.FromPolygons(coords,triangles)
hemis=[]
for i in range(64):
    phi=i*2.39996323
    r=math.sqrt((i+.5)/64)
    hemis.append(Vector((r*cos(phi),r*sin(phi),math.sqrt(1-r*r))))
weights={'coat1':.9,'coat-1':.9,'wool':.85,'denim':.51,'topline':.58,'boot':.72,'sleeve':.78,'palm':.47,'dorsum':.47,'cuffs':.62,'portrait':.58,'rib':.49,'rope':.35,'iris':.28,'lapel':.39,'scarf':.39}
occ={}
hiVis={}
for obj in scene.objects:
    if obj.type!='MESH':continue
    d=sceneData[obj.name]
    me=obj.data
    vis=np.ones(len(me.vertices),'f')
    usage=set()
    for f,(mat,uv) in zip(d['faces'],d['uv']):
        if mat in weights:usage.update(f)
    for i in usage:
        vert=me.vertices[i]
        n=vert.normal
        if n.length<.01:continue
        b=n.to_track_quat('Z','Y')
        point=vert.co+n*.00033
        radius=.021 if vert.co.z>1.56 else .042
        val=0.
        for ray in hemis:
            _,_,hit,distance=tree.ray_cast(point,b@ray,radius)
            if distance is not None:val+=(1-distance/radius)**2
        vis[i]=1.-val/64
    occ[obj.name]=vis
    print('Visibility',obj.name,len(usage),np.mean(vis[list(usage)]),flush=True)
    # Sample a denser intermediate surface so contact around rivets and
    # along thin welts stays local to the geometry casting the shadow.
    hiVis[obj.name]=subs={}
    for idx,(f,(m,uv)) in enumerate(zip(d['faces'],d['uv'])):
        if m not in ('coat-1','coat1','wool','sleeve','boot','topline','lapel','cuffs') or len(f)!=4:continue
        P=[me.vertices[i].co.copy() for i in f];N=[me.vertices[i].normal.copy() for i in f]
        step=5 if m in ('coat-1','coat1') else 3
        size=step+1
        sub=np.zeros((size,size),'f')
        radius=.034
        for i in range(size):
            q=i/step
            p0,p1=P[0].lerp(P[1],q),P[3].lerp(P[2],q)
            n0,n1=N[0].lerp(N[1],q),N[3].lerp(N[2],q)
            for j in range(size):
                t=j/step
                n=n0.lerp(n1,t).normalized()
                point=p0.lerp(p1,t)+n*.00041
                b=n.to_track_quat('Z','Y')
                val=0.
                for ray in hemis[::2]:
                    _,_,hit,distance=tree.ray_cast(point,b@ray,radius)
                    if distance is not None and hit!=firstPoly[obj.name]+idx:val+=(1-distance/radius)**2
                sub[i,j]=1.-val/32
        subs[idx]=sub
pickle.dump((occ,weights,hiVis),open('work/occlusion.bin','wb'))
