import bpy,sys,numpy as np,os
from mathutils import Vector
root='/path/to/pilot'
os.chdir(root)
S=1.74/800
def read(skip,kind):
    sc=bpy.context.scene
    rig=next(o for o in sc.objects if o.type=='ARMATURE')
    rig.data.pose_position='POSE'
    obs=sorted((o for o in sc.objects if o.type=='MESH' and o.find_armature()==rig),key=lambda o:o.name)
    print(kind,'FPS',sc.render.fps,sc.frame_start,sc.frame_end,'Action',rig.animation_data.action.name,list(rig.animation_data.action.frame_range),'bones',len(rig.data.bones))
    print('shapes',[(k.name,k.value) for k in obs[0].data.shape_keys.key_blocks])
    print('maps',[(n.image.name,n.image.size[0],bool(n.image.packed_file)) for n in obs[0].data.materials[0].node_tree.nodes if n.type=='TEX_IMAGE'])
    print('triangles',sum(len(m.data.loop_triangles) for m in obs))
    mesh=obs[1]
    v=np.array([v.co for v in mesh.data.vertices])/S
    L=v[:,0]>0
    R=v[:,0]<0
    def getdata():
        dg=bpy.context.evaluated_depsgraph_get()
        mr=mesh.evaluated_get(dg)
        v=np.empty((len(mr.data.vertices),3),dtype='f')
        mr.data.vertices.foreach_get('co',v.reshape(-1))
        return v/S
    def evaluated():
        dg=bpy.context.evaluated_depsgraph_get()
        points=[]
        for o in obs:
            mr=o.evaluated_get(dg)
            v=np.empty((len(mr.data.vertices),3),dtype='f')
            mr.data.vertices.foreach_get('co',v.reshape(-1))
            points.append(v)
        return np.vstack(points)
    joints=[b.name for b in rig.pose.bones]
    jids=sorted(joints)
    feet=np.abs(v[:,0])>45
    contact=(v[:,2]<1)&feet
    toe=contact&(v[:,1]<-37)
    heel=contact&(v[:,1]>31)
    mid=contact&(v[:,1]<-51)
    rest=np.vstack([np.array([v.co for v in m.data.vertices]) for m in obs])
    coords=[]
    tracks=[]
    for t in range(33):
        sc.frame_set(t+skip)
        xyz=getdata()
        full=evaluated()
        assert np.isfinite(xyz).all()
        coords.append(full)
        tracks.append([[xyz[q&heel,2].min(),xyz[q&toe,2].min(),xyz[q&contact,2].min(),xyz[q&mid,1].mean(),xyz[q&mid,0].mean()] for q in (L,R)])
    tracks=np.asarray(tracks)
    for k in (0,1):
        f=np.roll(tracks[:32,k],16*k,axis=0)
        print('side',k,'flat contact variation Y X in mm',np.ptp(f[4:13,3]-np.arange(9)*16.25)*S*1000,np.ptp(f[4:13,4])*S*1000)
        print('ground min,max in mm',f[:20,2].min()*S*1000,f[:20,2].max()*S*1000,'swing clearance peak',f[20:,2].max()*S*1000)
        print('toe push drift in mm',np.ptp(f[12:20,3]-np.arange(8)*16.25)*S*1000)
    print('loop max vertex difference, mm',np.max(np.abs(coords[0]-coords[-1]))*1000)
    return rest,np.asarray(coords)
bpy.ops.wm.open_mainfile(filepath=root+'/final/pilot.blend')
a,ar=read(1,'BLEND')
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.render.fps=30
bpy.ops.import_scene.gltf(filepath=root+'/final/pilot.glb')
b,br=read(0,'GLB')
# compare positions across the entire walk, allowing for glTF vertex splits at seams
def index(q):return tuple(np.round(q,5))
p={}
for j,Q in enumerate(a):p.setdefault(index(Q),[]).append(j)
matching=np.array([(p[index(Q)][0],i) for i,Q in enumerate(b) if len(p.get(index(Q),[]))==1])
delta=np.linalg.norm(ar[:,matching[:,0]]-br[:,matching[:,1]],axis=-1)
print("matched",len(matching),"of",len(b),"exported vertices, RMS (mm)",np.sqrt(np.mean(delta**2))*1000,"maximum (mm)",delta.max()*1000)
