from analysis_glb import *
assert sorted(a['name'] for a in g['animations'])==['Hands','Walk']
assert all('bufferView' in i and 'uri' not in i for i in g['images'])
mesh=[(i,j,getmesh(i,j)) for i,m in enumerate(g['meshes']) for j in range(len(m['primitives']))]
for f,k,name in [(0,12,'open'),(20,32,'fist'),(40,52,'point'),(60,72,'relaxed')]:
    mt=bones('Hands',f)
    e=0
    for t in range(f+1,k+1):
        g2=bones('Hands',t)
        e=max(e,np.max(abs(mt-g2)))
    print(name,'frames',f+1,k+1,'matrix drift',e)
    assert e<.00001
    for l in 'LR':
        tips=[n+'3.'+l for n in ['Thumb','Index','Middle','Ring','Little']]
        print(l,'distal flexion',np.round([Rotation.from_matrix(mt[names.index(n),:3,:3]).magnitude()*180/np.pi for n in tips]).astype(int))
q=max(mesh,key=lambda it:len(it[2][0]))[2]
v,j,w,t=q
print('largest surface',len(v))
for side in 'LR':
    foot=np.where(np.isin(j[:,0],[names.index('Foot.'+side),names.index('Toe.'+side)]))[0]
    feet=[]
    for t in range(25):
        d=pose(q,bones('Walk',t))
        feet.append(d[foot])
    feet=np.array(feet);start=0 if side=='L' else 12
    feet=np.roll(feet[:-1],-start,axis=0)
    heel=feet[:14,:,2].max(axis=1)
    p=feet[3:8];a=p[0,:,2]>781
    err=np.diff(p[:,a,:],axis=0)-[0,18.6,0]
    print('Foot',side,'support error(mm)',np.round((784-heel)*2.24,3),'travel error(mm)',np.max(abs(err))*2.24)
    print('peak swing clearance(mm)',np.max(784-feet[:,:,2].max(axis=1))*2.24)
